"""Read private proposals in the existing blind-review UI, never in model input."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from data_pipeline.annotation.review_queue import redact


def connection(private, fingerprint):
    folder = Path(private) / 'agentic'
    path = folder / 'active.json'
    if not path.exists():
        return None
    pointer = json.loads(path.read_text('utf-8'))
    if pointer['phase'] == 'smoke' or pointer['source_fingerprint'] != fingerprint:
        return None
    database = Path(pointer['database']).resolve()
    if database != (folder / 'checkpoints.sqlite').resolve() or not database.exists():
        raise ValueError('Invalid private proposal database')
    return database, pointer


def queue(private, fingerprint, config):
    out = {}
    for database,pointer in connections(private,fingerprint):
        auditfile = Path(private) / 'agentic' / (pointer['run_id'] + '.audit.json')
        audit_ids = set(json.loads(auditfile.read_text('utf-8'))['sample_ids']) if auditfile.exists() else set()
        with closing(sqlite3.connect(database.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            for sid, status, encoded in db.execute('SELECT sid,state,record FROM tasks WHERE run=? ORDER BY sid', (pointer['run_id'],)):
                r = json.loads(encoded)
                if (status == 'HUMAN_REVIEW' or sid in audit_ids) and r['split'] == 'train' and config['quality_gates']['review_permissions'].get(r['source_dataset'], False):
                    out[sid]={'sample_id': sid, 'source': r['source_dataset'], 'double_annotation': status == 'HUMAN_REVIEW',
                              'redaction_review_required': True, 'agentic_proposal_available': True}
    return list(out.values())


def connections(private,fingerprint):
    states=[]
    first=connection(private,fingerprint)
    if first:states.append(first)
    folder=Path(private)/'agentic';path=folder/'benchmark_review.json'
    if path.exists():
        pointer=json.loads(path.read_text('utf-8'));database=Path(pointer['database']).resolve()
        if database!=(folder/'checkpoints.sqlite').resolve():raise ValueError('Invalid benchmark database')
        if pointer.get('phase')=='benchmark' and pointer.get('source_fingerprint')==fingerprint and database.exists():
            if not any(p['run_id']==pointer['run_id'] for db,p in states):states.append((database,pointer))
    return states


def proposal(private, fingerprint, sid):
    states = connections(private, fingerprint)
    if not states:
        return {'proposal': None, 'status': 'NO_CURRENT_DATASET_PROPOSALS'}
    row=None
    for database,pointer in reversed(states):
        with closing(sqlite3.connect(database.resolve().as_uri()+'?mode=ro',uri=True)) as db:
            row = db.execute('SELECT result,state FROM tasks WHERE run=? AND sid=?', (pointer['run_id'], sid)).fetchone()
        if row:break
    if not row or not row[0]:
        return {'proposal': None, 'status': 'NO_VALIDATED_PROPOSAL_REVIEW_SOURCE_MANUALLY'}
    result = json.loads(row[0])
    jev_review=None
    latest=Path(private)/'agentic/jev_latest.json'
    if latest.exists():
        reference=json.loads(latest.read_text('utf-8'))
        target=Path(reference['database']).resolve()
        if target!=(Path(private)/'agentic/checkpoints.sqlite').resolve():raise ValueError('Invalid Jev database')
        with closing(sqlite3.connect(target.as_uri()+'?mode=ro',uri=True)) as db:
            meta=db.execute('SELECT manifest FROM runs WHERE id=?',(reference['run_id'],)).fetchone()
            if meta and json.loads(meta[0]).get('benchmark_run_id')==pointer['run_id']:
                item=db.execute('SELECT result FROM tasks WHERE run=? AND sid=?',(reference['run_id'],sid)).fetchone()
                if item and item[0]:
                    saved=json.loads(item[0]);jev_review={'decisions':saved.get('jev'),'routing':saved.get('quality_routing')}
    def clean(value):
        if isinstance(value, str):return redact(value)
        if isinstance(value, list):return [clean(v) for v in value]
        if isinstance(value, dict):return {k: clean(v) for k, v in value.items()}
        return value
    return {'proposal': clean(result['proposal']), 'review': clean(result.get('review')),
            'arbitration': clean(result.get('arbitration')), 'qa_review':clean(result.get('qa_review')),
            'jev_review':clean(jev_review),
            'disagreements': result['disagreements'],
            'verification_status': 'AI_REVIEWED_NOT_HUMAN_VERIFIED', 'training_approved': False,
            'rubric_hash': pointer['rubric_hash']}
