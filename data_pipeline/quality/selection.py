import random
from collections import Counter,defaultdict
from data_pipeline.quality.validators import eligible
from data_pipeline.lineage.duplicate_checks import grams,jaccard
def quality(r):return int(bool(r['evidence_turn_ids']))*2+int(bool(r['rationale']))-len(r['quality_flags'])
def select(records,config,strategy):
    cfg=config['sampling'];eligible_rows=[r for r in records if eligible(r,config)];rng=random.Random(config['seed']);rng.shuffle(eligible_rows)
    def stratum(r):
        derived={**r,'length_bucket':len(r['conversation'])//5,'observation_stage':r['metadata'].get('observation_stage','unknown'),'annotation_quality_tier':r['verification_status'],'evidence_available':bool(r['evidence_turn_ids'])}
        return tuple(str(derived.get(k)) for k in cfg['strata'])
    buckets=defaultdict(list)
    for r in eligible_rows:buckets[stratum(r)].append(r)
    if strategy not in cfg['strategies']:raise ValueError('Unsupported strategy')
    for rs in buckets.values():
        if strategy!='random_stratified':rs.sort(key=quality,reverse=True)
    ordered=[]
    while any(buckets.values()):
        for k in sorted(buckets):
            if buckets[k]:ordered.append(buckets[k].pop(0))
    selected=[];reasons=[];budget=Counter();signatures=[]
    for r in ordered:
        key=(r['source_dataset'],r['family_id']);reason='SELECTED'
        signature=grams(' '.join(t['text'] for t in r['conversation']),cfg['diversity_ngram'])
        if budget[key]>=cfg['per_family_budget']:reason='FAMILY_BUDGET'
        elif len(selected)>=cfg['max_selected']:reason='GLOBAL_BUDGET'
        elif strategy=='quality_diversity' and any(jaccard(signature,g)>=cfg['diversity_threshold'] for g in signatures):reason='NEAR_DUPLICATE_REVIEW_THRESHOLD'
        if reason=='SELECTED':selected.append(r);budget[key]+=1;signatures.append(signature)
        reasons.append({'sample_id':r['sample_id'],'strategy':strategy,'reason':reason})
    return selected,reasons
