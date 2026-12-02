"""Resume from completed profiling outputs without rerunning schema/quality work."""
from common import *
import duplication_audit,quality_sampling,scoring,gc
allrows=[]
for k,p,rows in load_units():
 for i,raw in rows:
  r=adapt(k,p,i,raw);r['char_length']=len(r['text']);r['exact_hash']=sha(r['text']);r['normalized_hash']=sha(norm(r['text']));r['speaker_proxy']=bool(r['turns']) and len(set(t['role'] for t in r['turns']))>=2
  r['compressed_text']=zlib.compress(r.pop('text').encode('utf-8'));r['turns']=[];r['raw']={};r['rationale']=bool(r['rationale']);r['next']=bool(r['next'])
  for field in ['dataset','component','family','source','scenario']:r[field]=sys.intern(r[field])
  allrows.append(r)
 del rows
 if len(allrows)%10000<300:print('loaded',len(allrows),flush=True)
sampled=[]
for k in sorted(set(r['dataset'] for r in allrows)):sampled.extend(quality_sampling.sample([r for r in allrows if r['dataset']==k]))
dup=duplication_audit.run(allrows,sampled)
stats=list(csv.DictReader((ROOT/'results/dataset_statistics.csv').open(encoding='utf-8-sig')))
for r in stats:r['complete_csid_shape_records']=int(r['complete_csid_shape_records'])
scoring.run(stats,allrows)
dump('results/run_summary.json',{'local_records_across_all_versions':len(allrows),'sampled_records':len(sampled),'duplication':dup,'all_counts':'exact local counts; NOT independent conversation totals'})
print(json.dumps(dup),flush=True)
