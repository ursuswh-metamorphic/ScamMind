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
    state = connection(private, fingerprint)
    if state is None:
        return []
    database, pointer = state
    auditfile = Path(private) / 'agentic' / (pointer['run_id'] + '.audit.json')
    audit_ids = set(json.loads(auditfile.read_text('utf-8'))['sample_ids']) if auditfile.exists() else set()
    out = []
    with closing(sqlite3.connect(database)) as db:
        for sid, status, encoded in db.execute('SELECT sid,state,record FROM tasks WHERE run=? ORDER BY sid', (pointer['run_id'],)):
            r = json.loads(encoded)
            if (status == 'HUMAN_REVIEW' or sid in audit_ids) and r['split'] == 'train' and config['quality_gates']['review_permissions'].get(r['source_dataset'], False):
                out.append({'sample_id': sid, 'source': r['source_dataset'], 'double_annotation': status == 'HUMAN_REVIEW',
                            'redaction_review_required': True, 'agentic_proposal_available': True})
    return out


def proposal(private, fingerprint, sid):
    state = connection(private, fingerprint)
    if state is None:
        return {'proposal': None, 'status': 'NO_CURRENT_DATASET_PROPOSALS'}
    database, pointer = state
    with closing(sqlite3.connect(database)) as db:
        row = db.execute('SELECT result,state FROM tasks WHERE run=? AND sid=?', (pointer['run_id'], sid)).fetchone()
    if not row or not row[0]:
        return {'proposal': None, 'status': 'NO_VALIDATED_PROPOSAL_REVIEW_SOURCE_MANUALLY'}
    result = json.loads(row[0])
    def clean(value):
        if isinstance(value, str):return redact(value)
        if isinstance(value, list):return [clean(v) for v in value]
        if isinstance(value, dict):return {k: clean(v) for k, v in value.items()}
        return value
    return {'proposal': clean(result['proposal']), 'review': clean(result['review']),
            'arbitration': clean(result['arbitration']), 'disagreements': result['disagreements'],
            'verification_status': 'AI_REVIEWED_NOT_HUMAN_VERIFIED', 'training_approved': False,
            'rubric_hash': pointer['rubric_hash']}
