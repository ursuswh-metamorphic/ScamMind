from common import *
def flatten(r,prefix=''):
 for k,v in r.items():
  p=prefix+k
  yield p,v
  if isinstance(v,dict):yield from flatten(v,p+'.')
  elif isinstance(v,list):
   for x in v:
    if isinstance(x,dict):yield from flatten(x,p+'[].')
def audit(k,component,rows):
 fields=defaultdict(lambda:{'present':0,'empty':0,'types':Counter(),'values':Counter()})
 for _,r in rows:
  current=defaultdict(list)
  for p,v in flatten(r):current[p].append(v)
  for p,vs in current.items():
   f=fields[p];f['present']+=1;f['empty']+=all(v is None or v=='' or v==[] or v=={} for v in vs)
   for v in vs:
    f['types'][type(v).__name__]+=1
    if not isinstance(v,(dict,list)) and len(str(v))<100:f['values'][str(v)]+=1
 result=[]
 safe={'label','output.label','source','vishing','role','dialogue[].role','history[].role','transcript[].speaker','Label','language','outcome','final_verdict','source_pool','reasoning_source','decision_class','Variant'}
 for p,f in fields.items():
  result.append({'dataset':k,'component':component,'field':p,'types':json.dumps(f['types']),'records':len(rows),'present':f['present'],'missing_rate':1-f['present']/len(rows),'empty_present':f['empty'],'short_scalar_distinct_observed':len(f['values']),'categorical_values':json.dumps(f['values'],ensure_ascii=False) if p in safe and len(f['values'])<=50 else 'WITHHELD_OR_NOT_CATEGORICAL','description':'Nested list field' if '[]' in p else 'Source field; see schema report','annotation_source':'source-provided; not re-annotated'})
 return result
