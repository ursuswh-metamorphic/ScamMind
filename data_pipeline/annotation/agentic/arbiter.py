"""Choose the subset eligible for arbitration; never force a label."""
def disputed_ids(results):
    substantive = {'LABEL_DISAGREEMENT','EVIDENCE_DISAGREEMENT','REVIEWER_LABEL_DISAGREEMENT','SEMANTIC_REVIEW_REJECTED'}
    return {r['sample_id'] for r in results if substantive.intersection(r['disagreements'])}
