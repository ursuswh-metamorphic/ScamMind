import re
from data_pipeline.alignment.evidence import check
from data_pipeline.config import norm,digest
def assess(record,config):
    gates=config['quality_gates'];r=record['rationale'] or '';flags=check(record)
    if not r.strip():flags.append('EMPTY_RATIONALE')
    if any(norm(p) in norm(r) for p in gates['generic_patterns']):flags.append('GENERIC_RATIONALE_TEMPLATE')
    if any(p.casefold() in r.casefold() for p in gates['unsupported_metadata_patterns']):flags.append('UNSUPPORTED_HIDDEN_METADATA_REFERENCE')
    if record['annotation_granularity'] not in ['prefix','conversation']:flags.append('INVALID_ANNOTATION_GRANULARITY')
    if len(r.split())>gates['max_rationale_words']:flags.append('CONCISENESS_REVIEW')
    observed=' '.join(t['text'] for t in record['conversation'])
    future=record['metadata'].pop('_future_text',None)
    if future and r:
        def grams(s):
            w=norm(s).split();return {' '.join(w[i:i+3]) for i in range(len(w)-2)}
        if grams(r)&(grams(future)-grams(observed)):flags.append('POSSIBLE_FUTURE_INFORMATION')
    record['metadata']['rationale_hash']=digest(norm(re.sub(r'^At\s+[\d.]+s:\s*','',r))) if r else None
    # No semantic correctness or evidence selection is inferred by this function.
    return sorted(set(flags))
