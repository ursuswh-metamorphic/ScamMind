"""Check canonical/cardinality and safe candidate hashes across a real cached rerun."""
import sys,json,sqlite3,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from data_pipeline.config import ROOT,load
from data_pipeline.pipeline import run
cfg=load();base=ROOT/'data_pipeline'
def snapshot():
    summary=json.loads((base/'results/run_summary.json').read_text('utf-8'));index=json.loads((base/'manifests/candidate_pools.json').read_text('utf-8'));active=json.loads((ROOT/cfg['private_dir']/'active_run.json').read_text())
    db=sqlite3.connect(active['database']);total,unique=db.execute('SELECT COUNT(*),COUNT(DISTINCT id) FROM records').fetchone();checkpoints=db.execute('SELECT COUNT(*) FROM checkpoints').fetchone()[0];db.close()
    return {'fingerprint':summary['fingerprint'],'records':total,'unique_ids':unique,'checkpoints':checkpoints,'candidate_shard_hashes':[p['sha256'] for p in index['shards']],'counts':{k:v['canonical_candidates'] for k,v in summary['metrics'].items()}}
before=snapshot();started=time.monotonic();run();after=snapshot()
assert before==after,'Cached run changed canonical cardinality or candidate content'
assert after['records']==after['unique_ids'] and after['checkpoints']==len(cfg['datasets'])
result={'status':'PASS','records':after['records'],'unique_ids':after['unique_ids'],'source_checkpoints_reused':after['checkpoints'],'candidate_shards_unchanged':len(after['candidate_shard_hashes']),'resume_seconds':round(time.monotonic()-started,3),'scope':'Same source/config/core-code fingerprint; counts and candidate shard content unchanged'}
(base/'results/resume_validation.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
