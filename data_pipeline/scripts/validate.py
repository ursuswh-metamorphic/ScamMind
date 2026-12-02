import sys,json,sqlite3,hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from data_pipeline.config import ROOT,load
from data_pipeline.schemas.canonical import validate
from data_pipeline.storage import unpack
cfg=load();base=ROOT/'data_pipeline';summary=json.loads((base/'results/run_summary.json').read_text());active=json.loads((ROOT/cfg['private_dir']/'active_run.json').read_text());counts={};families={};checked=0
with sqlite3.connect(active['database']) as db:
    for payload, in db.execute('SELECT payload FROM records ORDER BY rowid'):
        r=unpack(payload);checked+=1;counts[r['source_dataset']]=counts.get(r['source_dataset'],0)+1
        if counts[r['source_dataset']]<=200:validate(r)
        key=(r['source_dataset'],r['family_id']);families.setdefault(key,set()).add(r['split'])
        assert r['normalized_label'] is None and not r['supervision_mask']['next_utterance']
        assert '_future_text' not in r['metadata']
assert all(len(v)==1 for v in families.values())
assert counts=={k:v['canonical_candidates'] for k,v in summary['metrics'].items()}
assert summary['approved_records']==0 and summary['generative_targets_exported']==0
assert summary['metrics']['ViScamDial']['canonical_candidates']==770
assert summary['metrics']['ViScamDial']['pilot']==0
for name in ['ETSA_METHOD_DESIGN','CSID_LINEAGE_RECOVERY_V3','ICFD_TEMPORAL_ALIGNMENT','LABEL_ALIGNMENT_REPORT','RATIONALE_QUALITY_REPORT','VISCAMDIAL_PREPARATION','DATA_SELECTION_REPORT','BRIDGE_CONSTRUCTION_PLAN','FINAL_DATA_READINESS']:assert (base/'reports'/f'{name}.md').is_file()
for letter in 'ABCDEFG':assert (base/'results'/f'table_{letter}.csv').is_file()
assert len(list((base/'figures').glob('*.png')))==9
index=json.loads((base/'manifests/candidate_pools.json').read_text('utf-8'));public_ids=set();allowed={'sample_id','source','conversation_id_hash','family_id','split','label_status','verification_status','license_status','privacy_status','pools','selection_reason'}
for shard in index['shards']:
    path=(base/shard['path']).resolve();assert path.is_relative_to((base/'manifests/candidates').resolve())
    body=path.read_bytes();assert hashlib.sha256(body).hexdigest()==shard['sha256']
    rows=0
    for line in body.decode('utf-8').splitlines():
        r=json.loads(line);assert set(r)==allowed,'Unexpected field in public metadata shard'
        assert len(r['sample_id'])==64 and len(r['conversation_id_hash'])==64
        assert r['sample_id'] not in public_ids;public_ids.add(r['sample_id']);rows+=1
    assert rows==shard['records']
assert len(public_ids)==checked==index['records']
result={'status':'PASS','canonical_records_checked':checked,'schema_validation':'All during ingestion; independent revalidation up to 200 per source','known_family_disjoint':True,'normalized_gold_labels':0,'generative_targets':0,'approved_training':0,'limits':'No semantic correctness/rights/PII clearance inferred'}
result['public_candidate_metadata_records_checked']=len(public_ids);result['public_candidate_shards_hash_verified']=len(index['shards'])
(base/'results/validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
