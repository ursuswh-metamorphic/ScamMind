"""Read-only canonical scan; public per-ID decisions, private redacted snapshots."""
import collections
import hashlib
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from data_pipeline.config import ROOT
from data_pipeline.storage import unpack
from .permissions import clearance_digest
from .privacy import snapshot, POLICY_VERSION
from .rights import review, verified_scope


def prepare_privacy(cfg):
    rights=review(cfg)
    active=json.loads((ROOT/'data_pipeline/private/active_run.json').read_text('utf-8'))
    private=Path(cfg['_private']);private.mkdir(parents=True,exist_ok=True)
    folder=ROOT/'data_pipeline/manifests/agentic_processing_rights';folder.mkdir(exist_ok=True)
    summary={source:{'records':0,'automatic_review_eligible':0,'redacted_records':0,
                    'pii_span_counts':collections.Counter(),'classes':collections.Counter()}
             for source in cfg['calibration']['budgets']}
    grants=[];rows=[];shards=[];eligible_file=private/'redacted_snapshots.jsonl'
    scopes={source:verified_scope(cfg,source) and cfg['permissions'][source].get('external_processing')=='conditional_verified_terms' for source in summary}
    def flush():
        if not rows:return
        name='part_'+str(len(shards)).zfill(4)+'.jsonl'
        body=''.join(json.dumps(r,separators=(',',':'))+'\n' for r in rows).encode('utf-8')
        (folder/name).write_bytes(body)
        shards.append({'path':'manifests/agentic_processing_rights/'+name,'records':len(rows),'sha256':hashlib.sha256(body).hexdigest()})
        rows.clear()
    with closing(sqlite3.connect(active['database'])) as db,eligible_file.open('w',encoding='utf-8',newline='\n') as snapshots,(private/'redaction_events.jsonl').open('w',encoding='utf-8',newline='\n') as log:
        for index,(payload,) in enumerate(db.execute('SELECT payload FROM records ORDER BY rowid'),1):
            original=unpack(payload);r,events,privacy_safe=snapshot(original);source=r['source_dataset'];stats=summary[source]
            stats['records']+=1;stats['redacted_records']+=bool(events)
            stats['pii_span_counts'].update(e['category'] for e in events)
            why=[]
            if not scopes[source]:why.append('SOURCE_RIGHTS_NOT_PERMITTED_FOR_EXTERNAL_REVIEW')
            if r['split']!='train':why.append('NOT_TRAIN_FAMILY')
            if not r['conversation'] or any(f in r['quality_flags'] for f in ['INVALID_TIMESTAMP','INVALID_SOURCE_TIMESTAMP','UNORDERED_SOURCE']):why.append('TEMPORAL_CONTEXT_NOT_VALID')
            if not privacy_safe:why.append('FREE_TEXT_ENTITY_REVIEW_NOT_COMPLETE')
            eligible=not why
            kind=('AUTOMATED_DEIDENTIFIED_REVIEW_ELIGIBLE' if eligible else
                  'SOURCE_RIGHTS_BLOCKED' if not scopes[source] else
                  'HOLDOUT_NOT_FOR_CALIBRATION' if r['split']!='train' else
                  'TEMPORAL_CONTEXT_BLOCKED' if 'TEMPORAL_CONTEXT_NOT_VALID' in why else
                  'REDACTED_STILL_REQUIRES_ENTITY_REVIEW' if events else 'ENTITY_REVIEW_REQUIRED')
            stats['classes'][kind]+=1
            source_hash=clearance_digest(original);sanitized_hash=clearance_digest(r)
            if events:log.write(json.dumps({'sample_id':r['sample_id'],'source_payload_sha256':source_hash,'events':events},separators=(',',':'))+'\n')
            rows.append({'sample_id':r['sample_id'],'source':source,'split':r['split'],
                'source_payload_sha256':source_hash,'redacted_payload_sha256':sanitized_hash,
                'processing_class':kind,'blockers':why,'pii_spans':len(events),
                'source_rationale_scope':'WITHHELD_FOR_PRIVACY' if r['metadata'].get('source_rationale_withheld_for_privacy') else 'PRESERVED_AFTER_REDACTION',
                'training_approved':False})
            if eligible:
                stats['automatic_review_eligible']+=1
                snapshots.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
                grants.append({'sample_id':r['sample_id'],'provider':'codex','status':'AUTOMATED_CLOSED_CONTEXT_CLEARED',
                    'payload_sha256':sanitized_hash,'source_payload_sha256':source_hash,'policy_version':POLICY_VERSION,
                    'policy_sha256':r['metadata']['privacy_policy_sha256'],
                    'source_fingerprint':active['fingerprint'],'evidence_reference':'Published ICFD defensive scope + strict finite greeting grammar; user requested verified deidentified Codex review',
                    'allowed_tasks':['blind_label_review','defensive_rationale_proposal'],
                    'human_verified':False,'training_approved':False})
            if len(rows)==10000:flush()
            if index%40000==0:print('privacy manifest progress',index,flush=True)
    flush()
    (private/'automatic_clearances.json').write_text(json.dumps({'records':grants,'policy_version':POLICY_VERSION,'source_fingerprint':active['fingerprint']},indent=2),encoding='utf-8')
    for stats in summary.values():
        stats['pii_span_counts']=dict(stats['pii_span_counts']);stats['classes']=dict(stats['classes'])
    result={'source_fingerprint':active['fingerprint'],'policy_version':POLICY_VERSION,'sources':summary,
            'records':sum(v['records'] for v in summary.values()),'shards':shards,
            'limitation':'Automatic certification covers only closed-grammar low-information observed contexts. Other text needs entity/PII review; regex redaction is not general PII-free proof. Original rationale is withheld unless a finite safe template matches. No human verification or training approval.'}
    (ROOT/'data_pipeline/results/agentic_privacy_preparation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result


def load_snapshots(cfg):
    path=Path(cfg['_private'])/'redacted_snapshots.jsonl'
    if not path.exists():return {}
    rows=[json.loads(line) for line in path.read_text('utf-8').splitlines()]
    if len(rows)!=len({r['sample_id'] for r in rows}):raise ValueError('Duplicate sanitized snapshot IDs')
    return {r['sample_id']:r for r in rows}
