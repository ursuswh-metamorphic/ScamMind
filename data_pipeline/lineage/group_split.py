import random
from collections import defaultdict,Counter
def assign(records,ratios,seed):
    groups=defaultdict(list)
    for r in records:groups[r['family_id']].append(r)
    labels=defaultdict(list)
    for fid,rs in sorted(groups.items()):labels[tuple(sorted(set(r['candidate_label'] or 'unknown' for r in rs)))].append((fid,rs))
    out={};rng=random.Random(seed)
    for _,gs in sorted(labels.items()):
        rng.shuffle(gs);gs.sort(key=lambda x:len(x[1]),reverse=True);total=sum(len(rs) for _,rs in gs);counts=Counter()
        for fid,rs in gs:
            s=max(ratios,key=lambda s:ratios[s]*total-counts[s]);counts[s]+=len(rs);out[fid]=s
    return out
def disjoint(records):
    families=defaultdict(set)
    for r in records:families[(r['source_dataset'],r['family_id'])].add(r['split'])
    return all(len(s)==1 for s in families.values())
