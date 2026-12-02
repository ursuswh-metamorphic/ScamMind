from common import *
import random
def sample(rs,limit=200):
 # Group known lineage; where original IDs absent normalized text proxy only.
 groups={}
 for r in rs:
  key=(r['family'],r['entity_id']) if r['entity_id'] else ('TEXT_PROXY',r['normalized_hash'])
  groups.setdefault(key,r)
 strata=defaultdict(list)
 lengths=sorted(r['char_length'] for r in groups.values())
 bounds=[lengths[int((len(lengths)-1)*q)] for q in [.25,.5,.75]] if lengths else []
 for r in groups.values():strata[(r['label'],r['source'],sum(r['char_length']>b for b in bounds))].append(r)
 rng=random.Random(42)
 for v in strata.values():rng.shuffle(v)
 selected=[];keys=sorted(strata)
 while keys and len(selected)<limit:
  rng.shuffle(keys)
  for key in keys:
   if strata[key] and len(selected)<limit:selected.append(strata[key].pop())
  keys=[k for k in keys if strata[k]]
 return selected
def score(rs,k):
 n=len(rs)
 if not n:return []
 # Observable structural proxies only; never claim human verification.
 rates={'Speaker consistency':sum(r['speaker_proxy'] for r in rs)/n,'Annotation correctness':None,'Linguistic naturalness':None,'Conversation coherence':None,'Label correctness':None,'Rationale grounding':None,'Conversation completeness':None,'Cultural authenticity':None,'Scenario diversity':None,'Synthetic repetition':None}
 return [{'dataset':k,'criterion':criterion,'score_0_5':round(5*v,2) if v is not None else 'N/A','basis':'PRELIMINARY_STRUCTURE_PROXY' if v is not None else 'NOT_EXPERT_REVIEWED','sample_size':n,'evidence':'sample_manifest.csv; two explicit speaker values do not verify identity consistency' if v is not None else 'Requires local expert review; source labels and generation plans are not ground-truth validation'} for criterion,v in rates.items()]
