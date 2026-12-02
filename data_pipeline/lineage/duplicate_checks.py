from data_pipeline.config import norm
def grams(text,n):
    words=norm(text).split();return {' '.join(words[i:i+n]) for i in range(max(0,len(words)-n+1))}
def jaccard(a,b):return len(a&b)/len(a|b) if a|b else 0.0
def overlap(records):
    from collections import defaultdict
    exact=defaultdict(set);normalized=defaultdict(set);ids=defaultdict(set)
    for r in records:
        text='\n'.join(t['text'] for t in r['conversation']);exact[text].add(r['split']);normalized[norm(text)].add(r['split']);ids[(r['source_dataset'],r['source_conversation_id'])].add(r['split'])
    return {'exact_cross_split_groups':sum(len(v)>1 for v in exact.values()),'normalized_cross_split_groups':sum(len(v)>1 for v in normalized.values()),'source_id_cross_split_groups':sum(len(v)>1 for v in ids.values())}
