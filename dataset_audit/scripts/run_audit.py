from common import *
import inventory,schema_audit,data_profiling,quality_sampling,duplication_audit
import pickle,gc
def main():
 inventory.run();allrows=[];stats=[];schemas=[];errors=[]
 for k,p,rows in load_units():
  schemas.extend(schema_audit.audit(k,p,rows))
  rs=[adapt(k,p,i,r) for i,r in rows]
  stats.append(data_profiling.profile(k,p,rs))
  # Keep only fields required downstream; release large generation plans and nested copies.
  for r in rs:
   r['char_length']=len(r['text']);r['exact_hash']=sha(r['text']);r['normalized_hash']=sha(norm(r['text']))
   r['speaker_proxy']=bool(r['turns']) and len(set(t['role'] for t in r['turns']))>=2
   r['compressed_text']=zlib.compress(r.pop('text').encode('utf-8'))
   r['raw']={};r['rationale']='PRESENT' if r['rationale'] else '';r['next']='PRESENT' if r['next'] else ''
   r['turns']=[]
   r['dataset']=sys.intern(r['dataset']);r['component']=sys.intern(r['component']);r['family']=sys.intern(r['family']);r['source']=sys.intern(r['source']);r['scenario']=sys.intern(r['scenario'])
  allrows.extend(rs)
  print(k,p,len(rs),flush=True)
  if not rows:errors.append({'dataset':k,'component':p,'status':'EMPTY_OR_INVALID'})
  del rows,rs
  gc.collect()
 table('results/dataset_statistics.csv',stats);table('results/schema_mapping.csv',schemas)
 table('results/invalid_files.csv',errors,['dataset','component','status'])
 sampled=[];quality=[]
 for k in sorted(set(r['dataset'] for r in allrows)):
  s=quality_sampling.sample([r for r in allrows if r['dataset']==k]);sampled.extend(s);quality.extend(quality_sampling.score(s,k))
 table('results/sample_manifest.csv',[{'dataset':r['dataset'],'component':r['component'],'record':r['record'],'record_ref':r['record_ref'],'label':r['label'],'source':r['source'],'characters':r['char_length'],'group_basis':'KNOWN_ID' if r['entity_id'] else 'TEXT_PROXY_NOT_VERIFIED_INDEPENDENT','seed':42} for r in sampled])
 table('results/quality_scores.csv',quality)
 # Sensitive text stays local under ignored private/, never serialized to public reports.
 dump('private/sample_review.json',[{'record_ref':r['record_ref'],'conversation':textof(r),'rationale_available':bool(r['rationale']),'source_label':r['label']} for r in sampled])
 dup=duplication_audit.run(allrows,sampled);dump('results/run_summary.json',{'local_records_across_all_versions':len(allrows),'sampled_records':len(sampled),'duplication':dup,'all_counts':'exact local counts; NOT independent conversation totals'})
 import scoring
 scoring.run(stats,allrows)
 print(json.dumps({'units':len(stats),'records':len(allrows),'duplication':dup},indent=2))
if __name__=='__main__':main()
