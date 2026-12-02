from copy import deepcopy


def overlap(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 1.0


def resolve(record, a, b, review, cfg, arbitration=None):
    issues = []
    if a['needs_review'] or a['label_assessment'] not in ['scam', 'non_scam']:
        issues.append('ANNOTATOR_UNCERTAIN')
    if b is not None:
        if a['label_assessment'] != b['label_assessment']:
            issues.append('LABEL_DISAGREEMENT')
        if b['needs_review']:
            issues.append('B_ANNOTATOR_UNCERTAIN')
        if overlap(a['evidence_turn_ids'], b['evidence_turn_ids']) < cfg['quality']['evidence_jaccard']:
            issues.append('EVIDENCE_DISAGREEMENT')
    checks = ['label_supported', 'evidence_adequacy', 'rationale_grounding',
              'temporal_grounding', 'claims_semantically_agree', 'future_information']
    if any(review[k] == 'reject' for k in checks) or review['unsupported_claims']:
        issues.append('SEMANTIC_REVIEW_REJECTED')
    if any(review[k] == 'uncertain' for k in checks) or review['needs_review']:
        issues.append('SEMANTIC_REVIEW_UNCERTAIN')
    if review['independent_label'] != a['label_assessment']:
        issues.append('REVIEWER_LABEL_DISAGREEMENT')
    selected = a
    if arbitration is not None:
        # Preserve the original disagreement even when an arbiter chooses a proposal.
        if arbitration['selected_annotator'] == 'B' and b is not None:
            selected = b
        if arbitration['selected_annotator'] == 'ABSTAIN' or arbitration['needs_review'] or any(arbitration[k] != 'accept' for k in checks):
            issues.append('ARBITER_ABSTAIN_OR_UNSUPPORTED')
        elif arbitration['independent_label'] != selected['label_assessment']:
            issues.append('ARBITER_LABEL_MISMATCH')
        # AI arbitration is assistance; high-risk/disputed samples still need human audit.
        issues.append('ARBITRATED_REQUIRES_HUMAN_AUDIT')
    proposal = deepcopy(selected)
    proposal['annotator_id'] = selected['annotator_id']
    if issues:
        proposal['decision'] = 'REVIEW_REQUIRED'
        proposal['needs_review'] = True
    elif proposal['label_assessment'] == record['candidate_label'] and (
            proposal['label_assessment'] == 'non_scam' or review['original_rationale_grounding'] == 'accept'):
        proposal['decision'] = 'KEEP_ORIGINAL'
    elif record['rationale'] and review['original_rationale_grounding'] == 'reject':
        proposal['decision'] = 'REJECT_UNSUPPORTED'
    else:
        proposal['decision'] = 'PROPOSE_CORRECTION'
    return {'sample_id': record['sample_id'], 'source_dataset': record['source_dataset'],
            'family_id': record['family_id'], 'split': record['split'],
            'proposal': proposal, 'review': review, 'arbitration': arbitration,
            'disagreements': sorted(set(issues)), 'annotation_origin': 'AI_REVIEWED',
            'verification_status': 'AI_REVIEWED_NOT_HUMAN_VERIFIED',
            'state': 'HUMAN_REVIEW' if issues else 'ACCEPTED_PROPOSAL',
            'training_approved': False}
