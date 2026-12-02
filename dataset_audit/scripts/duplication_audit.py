from common import *
from itertools import combinations
def run(rs,sampled):
 out=[];leaks=[];groups=[]
 for mode,func in [('exact',lambda x:x),('normalized',norm)]:
  idx=defaultdict(list)
  for r in rs:
   if r['char_length']:idx[r['exact_hash'] if mode=='exact' else r['normalized_hash']].append(r)
  counts=Counter();affected=defaultdict(set)
  for h,v in idx.items():
   if len(v)<2:continue
   units=defaultdict(list)
   for r in v:units[r['dataset']].append(r)
   for a,b in combinations(sorted(units),2):
    counts[(a,b)]+=1;affected[(a,b)].update(r['record_ref'] for r in units[a]+units[b])
   for a,items in units.items():
    if len(items)>1:counts[(a,a)]+=len(items)-1
   splitunits={(r['dataset'],r['component'].split('#batch=')[0]) for r in v if r['dataset'] in ['DS01','DB04']}
   for a,b in combinations(sorted(splitunits),2):
    if a[0]==b[0]:leaks.append({'dataset':a[0],'left':a[1],'right':b[1],'method':mode,'hash':h,'group_records':len(v),'status':'QUARANTINE_GROUP'})
   if mode=='normalized':groups.append({'group_hash':h,'records':[r['record_ref'] for r in v],'recommendation':'KEEP_ONE_PER_TRAINING_LINEAGE; QUARANTINE_IF_SPLIT_CROSSING'})
  for (a,b),n in counts.items():out.append({'left':a,'right':b,'method':mode,'count':n,'unit':'duplicate_excess' if a==b else 'shared_text_hashes','scope':'ALL_LOCAL_RECORDS','threshold':1})
 # MinHash proposal; exact Jaccard verification. Sampled, not population duplicate rate.
 from local_minhash import MinHash,MinHashLSH
 lsh=MinHashLSH(threshold=.65,num_perm=64);cache={};near=[]
 for i,r in enumerate(sampled):
  words=norm(textof(r)).split();grams=set(' '.join(words[j:j+5]) for j in range(len(words)-4))
  if not grams:continue
  m=MinHash(num_perm=64,seed=42)
  for g in grams:m.update(g.encode('utf-8'))
  for key in lsh.query(m):
   old,gs=cache[key];jac=len(grams&gs)/len(grams|gs)
   if jac>=.8 and r['normalized_hash']!=old['normalized_hash']:near.append({'left':old['record_ref'],'right':r['record_ref'],'jaccard':jac,'method':'word5_minHash64_then_exact_Jaccard','threshold':.8,'status':'CANDIDATE_REVIEW_REQUIRED'})
  key=str(i);lsh.insert(key,m);cache[key]=(r,grams)
 table('results/near_duplicate_candidates.csv',near,['left','right','jaccard','method','threshold','status'])
 # Long observed-prefix containment candidates, CSID all splits, within shared 120-char opening.
 buckets=defaultdict(list)
 for r in rs:
  if r['dataset']=='DS01' and r['char_length']>=200:buckets[norm(textof(r))[:120]].append(r)
 prefix=[]
 for v in buckets.values():
  for a,b in combinations(v,2):
   if a['component']==b['component']:continue
   x,y=norm(textof(a)),norm(textof(b))
   if min(len(x),len(y))>=200 and x!=y and (x.startswith(y) or y.startswith(x)):prefix.append({'dataset':'DS01','left':a['record_ref'],'right':b['record_ref'],'method':'normalized_prefix_containment_min200','status':'POSSIBLE_SAME_CALL_QUARANTINE'})
 table('results/prefix_leakage_candidates.csv',prefix,['dataset','left','right','method','status'])
 table('results/duplicate_analysis.csv',out,['left','right','method','count','unit','scope','threshold'])
 table('results/leakage_analysis.csv',leaks,['dataset','left','right','method','hash','group_records','status'])
 dump('manifests/record_disposition.json',{'exact_normalized_groups':groups,'near_duplicate_action':'REVIEW_NOT_AUTO_DELETE','raw_data_modified':False,'unresolved':'No exact/hash match does not prove cross-lingual independence; full gated DS02 and REF01 unavailable'})
 return {'hash_duplicate_groups':len(groups),'split_hash_collisions':len(leaks),'near_sample_candidates':len(near),'csid_cross_split_prefix_candidates':len(prefix)}
