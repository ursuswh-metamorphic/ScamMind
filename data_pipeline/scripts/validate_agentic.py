"""Validate public per-ID decisions and private certificate/source bindings."""
import collections
import hashlib
import json
import sqlite3
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from data_pipeline.config import ROOT
from data_pipeline.storage import unpack
from data_pipeline.annotation.agentic.config import load
from data_pipeline.annotation.agentic.permissions import read_clearances,clearance_digest,blockers
from data_pipeline.annotation.agentic.privacy import certified_snapshot
from data_pipeline.annotation.agentic.privacy_manifest import load_snapshots

cfg=load();base=ROOT/'data_pipeline';summary=json.loads((base/'results/agentic_privacy_preparation.json').read_text('utf-8'))
allowed={'sample_id','source','split','source_payload_sha256','redacted_payload_sha256','processing_class','blockers','pii_spans','source_rationale_scope','training_approved'}
seen=set();classes=collections.Counter()
for shard in summary['shards']:
    path=(base/shard['path']).resolve();assert path.is_relative_to((base/'manifests/agentic_processing_rights').resolve())
    body=path.read_bytes();assert hashlib.sha256(body).hexdigest()==shard['sha256']
    rows=[json.loads(line) for line in body.decode('utf-8').splitlines()]
    assert len(rows)==shard['records']
    for r in rows:
        assert set(r)==allowed and r['sample_id'] not in seen and len(r['sample_id'])==64
        assert len(r['source_payload_sha256'])==len(r['redacted_payload_sha256'])==64 and not r['training_approved']
        seen.add(r['sample_id']);classes[(r['source'],r['processing_class'])]+=1
assert len(seen)==summary['records']==208677
original_ids=set()
for path in (base/'manifests/candidates').glob('*.jsonl'):
    original_ids.update(json.loads(line)['sample_id'] for line in path.read_text('utf-8').splitlines())
assert original_ids==seen,'Missing or invented source IDs'
snapshots=load_snapshots(cfg);grants=read_clearances(cfg)
active=json.loads((base/'private/active_run.json').read_text('utf-8'));assert active['fingerprint']==summary['source_fingerprint']
db=sqlite3.connect(active['database'])
for sid,r in snapshots.items():
    raw=unpack(db.execute('SELECT payload FROM records WHERE id=?',(sid,)).fetchone()[0])
    assert clearance_digest(raw)==grants[sid]['source_payload_sha256']
    assert all(r[k]==raw[k] for k in ['sample_id','family_id','source_dataset','source_revision','split'])
    assert certified_snapshot(r) and not blockers(r,cfg,True,grants,'calibration')
    assert grants[sid]['payload_sha256']==clearance_digest(r) and r['split']=='train'
    assert r['normalized_label'] is None and not r['supervision_mask']['next_utterance']
db.close()
result={'status':'PASS','public_sample_ids':len(seen),'manifest_shards_verified':len(summary['shards']),
        'private_certificates_source_bound':len(snapshots),'source_id_coverage_exact':True,
        'training_approved':0,'human_verified':0,'privacy_scope':'Finite closed grammar only; no general NER or human clearance claim'}
(base/'results/agentic_validation.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
print(json.dumps(result,indent=2))
