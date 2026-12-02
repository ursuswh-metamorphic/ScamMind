"""SQLite transactions fence batch owners and reserve budget before provider calls."""
import collections
import json
import sqlite3
import time
from contextlib import contextmanager
from pathlib import Path
from .provider import ProviderError


class Store:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.db() as db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS runs(id TEXT PRIMARY KEY, manifest TEXT, status TEXT);
                CREATE TABLE IF NOT EXISTS batches(run TEXT, id TEXT, state TEXT, owner TEXT,
                    lease REAL, PRIMARY KEY(run,id));
                CREATE TABLE IF NOT EXISTS tasks(run TEXT, sid TEXT, batch TEXT, state TEXT,
                    record TEXT, result TEXT, PRIMARY KEY(run,sid));
                CREATE TABLE IF NOT EXISTS calls(run TEXT, batch TEXT, stage TEXT, attempt INTEGER,
                    state TEXT, charge INTEGER, usage TEXT, result TEXT, model TEXT, seconds REAL,
                    error TEXT, PRIMARY KEY(run,batch,stage,attempt));
                CREATE TABLE IF NOT EXISTS events(run TEXT, batch TEXT, kind TEXT, detail TEXT);
            ''')

    @contextmanager
    def db(self):
        db = sqlite3.connect(self.path, timeout=30)
        db.row_factory = sqlite3.Row
        try:
            db.execute('PRAGMA journal_mode=DELETE')
            db.execute('BEGIN IMMEDIATE')
            yield db
            db.commit()
        except BaseException:
            db.rollback()
            raise
        finally:
            db.close()

    def initialize(self, run_id, manifest, batches):
        with self.db() as db:
            old = db.execute('SELECT manifest FROM runs WHERE id=?', (run_id,)).fetchone()
            encoded = json.dumps(manifest, sort_keys=True)
            if old:
                if old[0] != encoded:
                    raise ValueError('Immutable run manifest changed')
                return
            ids = [r['sample_id'] for rs in batches for r in rs]
            if len(ids) != len(set(ids)):
                raise ValueError('Duplicate source IDs')
            db.execute('INSERT INTO runs VALUES (?,?,?)', (run_id, encoded, 'READY'))
            for i, rs in enumerate(batches):
                bid = str(i).zfill(5)
                db.execute('INSERT INTO batches VALUES (?,?,?,?,?)', (run_id, bid, 'PENDING', None, 0))
                for r in rs:
                    db.execute('INSERT INTO tasks VALUES (?,?,?,?,?,?)',
                               (run_id, r['sample_id'], bid, 'PENDING', json.dumps(r, ensure_ascii=False), None))

    def claim(self, run_id, owner, lease_seconds):
        with self.db() as db:
            if db.execute('SELECT status FROM runs WHERE id=?', (run_id,)).fetchone()[0] == 'PAUSED_DRIFT':
                return None
            # A crashed in-flight call has unknown usage; do not duplicate it on resume.
            expired = db.execute("SELECT id FROM batches WHERE run=? AND state NOT IN ('DONE','HUMAN_REVIEW','PENDING') AND lease<?", (run_id, time.time())).fetchall()
            for row in expired:
                bid = row[0]
                unknown = db.execute("SELECT 1 FROM calls WHERE run=? AND batch=? AND state='RUNNING'", (run_id, bid)).fetchone()
                if unknown:
                    db.execute("UPDATE calls SET state='UNKNOWN',error='INTERRUPTED_USAGE_UNKNOWN' WHERE run=? AND batch=? AND state='RUNNING'", (run_id, bid))
                    db.execute("UPDATE batches SET state='HUMAN_REVIEW',owner=NULL WHERE run=? AND id=?", (run_id, bid))
                    db.execute("UPDATE tasks SET state='HUMAN_REVIEW' WHERE run=? AND batch=?", (run_id, bid))
                else:
                    db.execute("UPDATE batches SET state='PENDING',owner=NULL WHERE run=? AND id=?", (run_id, bid))
            row = db.execute("SELECT id FROM batches WHERE run=? AND state='PENDING' ORDER BY id LIMIT 1", (run_id,)).fetchone()
            if not row:
                return None
            bid = row[0]
            db.execute("UPDATE batches SET state='ANNOTATING',owner=?,lease=? WHERE run=? AND id=?",
                       (owner, time.time() + lease_seconds, run_id, bid))
            db.execute("UPDATE tasks SET state='ANNOTATING' WHERE run=? AND batch=?", (run_id, bid))
            return bid, [json.loads(x[0]) for x in db.execute('SELECT record FROM tasks WHERE run=? AND batch=? ORDER BY sid', (run_id, bid))]

    def transition(self, run_id, bid, owner, state, lease_seconds):
        with self.db() as db:
            self.fence(db, run_id, bid, owner)
            db.execute('UPDATE batches SET state=?,lease=? WHERE run=? AND id=?', (state, time.time() + lease_seconds, run_id, bid))
            db.execute('UPDATE tasks SET state=? WHERE run=? AND batch=?', (state, run_id, bid))

    @staticmethod
    def fence(db, run_id, bid, owner):
        row = db.execute('SELECT owner,lease FROM batches WHERE run=? AND id=?', (run_id, bid)).fetchone()
        if not row or row[0] != owner or row[1] < time.time():
            raise ProviderError('BATCH_OWNERSHIP_LOST')

    def cached(self, run_id, bid, stage):
        with self.db() as db:
            rows = db.execute('SELECT * FROM calls WHERE run=? AND batch=? AND stage=? ORDER BY attempt DESC', (run_id, bid, stage)).fetchall()
        if rows and rows[0]['state'] == 'SUCCEEDED':
            return json.loads(rows[0]['result'])
        if any(r['state'] in ['RUNNING', 'UNKNOWN'] for r in rows):
            raise ProviderError('PRIOR_CALL_USAGE_UNKNOWN')
        return None

    def reserve(self, run_id, bid, stage, owner, cfg):
        runtime = cfg['runtime']
        with self.db() as db:
            self.fence(db, run_id, bid, owner)
            used = db.execute('SELECT COUNT(*),COALESCE(SUM(charge),0) FROM calls WHERE run=?', (run_id,)).fetchone()
            reservation = runtime['token_reservation_per_call']
            if used[0] >= runtime['max_calls'] or used[1] + reservation > runtime['token_budget']:
                raise ProviderError('BUDGET_LIMIT')
            n = db.execute('SELECT COUNT(*) FROM calls WHERE run=? AND batch=? AND stage=?', (run_id, bid, stage)).fetchone()[0]
            if n > cfg['provider']['max_retries']:
                raise ProviderError('RETRY_LIMIT')
            db.execute('INSERT INTO calls VALUES (?,?,?,?,?,?,?,?,?,?,?)',
                       (run_id, bid, stage, n, 'RUNNING', reservation, None, None, None, None, None))
            return n

    def finish_call(self, run_id, bid, stage, attempt, result=None, error=None):
        usage = result.usage if result else getattr(error, 'usage', None)
        charge = None
        if usage is not None and all(isinstance(usage.get(k), int) and usage[k] >= 0 for k in ['input_tokens', 'output_tokens']):
            charge = usage['input_tokens'] + usage['output_tokens']
        with self.db() as db:
            db.execute('UPDATE calls SET state=?,charge=COALESCE(?,charge),usage=?,result=?,model=?,seconds=?,error=? WHERE run=? AND batch=? AND stage=? AND attempt=?',
                       ('SUCCEEDED' if result else 'FAILED', charge, json.dumps(usage) if usage is not None else None,
                        json.dumps(result.payload, ensure_ascii=False) if result else None,
                        result.model_id if result else None, result.seconds if result else None,
                        error.category if error else None, run_id, bid, stage, attempt))

    def finish(self, run_id, bid, owner, results):
        with self.db() as db:
            self.fence(db, run_id, bid, owner)
            ids = {r[0] for r in db.execute('SELECT sid FROM tasks WHERE run=? AND batch=?', (run_id, bid))}
            if len(results) != len(ids) or {r['sample_id'] for r in results} != ids:
                raise ValueError('Atomic merge rejected duplicate/missing results')
            for result in results:
                state = result['state']
                if state not in ['ACCEPTED_PROPOSAL', 'HUMAN_REVIEW', 'REJECTED']:
                    raise ValueError('Invalid terminal state')
                db.execute('UPDATE tasks SET state=?,result=? WHERE run=? AND sid=?',
                           (state, json.dumps(result, ensure_ascii=False), run_id, result['sample_id']))
            db.execute("UPDATE batches SET state='DONE',owner=NULL WHERE run=? AND id=?", (run_id, bid))

    def fail(self, run_id, bid, owner, category):
        with self.db() as db:
            self.fence(db, run_id, bid, owner)
            db.execute("UPDATE tasks SET state='HUMAN_REVIEW' WHERE run=? AND batch=?", (run_id, bid))
            db.execute("UPDATE batches SET state='HUMAN_REVIEW',owner=NULL WHERE run=? AND id=?", (run_id, bid))
            db.execute('INSERT INTO events VALUES (?,?,?,?)', (run_id, bid, 'BATCH_BLOCKED', category))

    def event(self, run_id, kind, detail, pause=False):
        with self.db() as db:
            db.execute('INSERT INTO events VALUES (?,?,?,?)', (run_id, '', kind, json.dumps(detail)))
            if pause:
                db.execute("UPDATE runs SET status='PAUSED_DRIFT' WHERE id=?", (run_id,))
                for row in db.execute("SELECT sid,result FROM tasks WHERE run=? AND state='ACCEPTED_PROPOSAL'", (run_id,)).fetchall():
                    result = json.loads(row['result'])
                    result['state'] = 'HUMAN_REVIEW'
                    result['proposal'].update(needs_review=True,decision='REVIEW_REQUIRED')
                    result['disagreements'] = sorted(set(result['disagreements'] + ['DRIFT_AUDIT_REQUIRED']))
                    db.execute("UPDATE tasks SET state='HUMAN_REVIEW',result=? WHERE run=? AND sid=?",
                               (json.dumps(result,ensure_ascii=False),run_id,row['sid']))

    def invalidate_rubric(self, current_hash):
        with self.db() as db:
            for run in db.execute('SELECT id,manifest FROM runs').fetchall():
                if json.loads(run['manifest']).get('rubric_hash') == current_hash:
                    continue
                rows = db.execute("SELECT sid,result FROM tasks WHERE run=? AND state='ACCEPTED_PROPOSAL'", (run['id'],)).fetchall()
                for row in rows:
                    result = json.loads(row['result'])
                    result['state'] = 'HUMAN_REVIEW'
                    result['proposal']['needs_review'] = True
                    result['proposal']['decision'] = 'REVIEW_REQUIRED'
                    result['disagreements'] = sorted(set(result['disagreements'] + ['RUBRIC_CHANGED']))
                    db.execute("UPDATE tasks SET state='HUMAN_REVIEW',result=? WHERE run=? AND sid=?",
                               (json.dumps(result, ensure_ascii=False), run['id'], row['sid']))
                if rows:
                    db.execute('INSERT INTO events VALUES (?,?,?,?)', (run['id'], '', 'RUBRIC_CHANGED', json.dumps({'reopened': len(rows), 'new_hash': current_hash})))

    def snapshot(self, run_id):
        with self.db() as db:
            manifest = json.loads(db.execute('SELECT manifest FROM runs WHERE id=?', (run_id,)).fetchone()[0])
            tasks = [dict(x) for x in db.execute('SELECT * FROM tasks WHERE run=? ORDER BY sid', (run_id,))]
            calls = [dict(x) for x in db.execute('SELECT * FROM calls WHERE run=? ORDER BY batch,stage,attempt', (run_id,))]
            events = [dict(x) for x in db.execute('SELECT kind,detail FROM events WHERE run=?', (run_id,))]
            batches = [dict(x) for x in db.execute('SELECT * FROM batches WHERE run=? ORDER BY id', (run_id,))]
        return manifest, tasks, calls, events, batches
