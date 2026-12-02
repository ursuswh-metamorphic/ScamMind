"""Strict internal responses, deliberately separate from external CSID output."""
def obj(properties):
    return {'type': 'object', 'properties': properties, 'required': list(properties), 'additionalProperties': False}


TEXT = {'type': 'string'}
BOOL = {'type': 'boolean'}
IDS = {'type': 'array', 'items': {'type': 'integer'}}
JUDGEMENT = {'type': 'string', 'enum': ['accept', 'reject', 'uncertain']}
LABEL = {'type': 'string', 'enum': ['scam', 'non_scam', 'insufficient_evidence', 'label_conflict']}
CLAIM = obj({'claim': TEXT, 'evidence_turn_ids': IDS})
PROPOSAL = obj({
    'sample_id': TEXT, 'label_assessment': LABEL, 'evidence_turn_ids': IDS,
    'rationale_proposal': {'type': ['string', 'null']},
    'decision': {'type': 'string', 'enum': ['KEEP_ORIGINAL', 'REVIEW_REQUIRED', 'PROPOSE_CORRECTION', 'REJECT_UNSUPPORTED']},
    'needs_review': BOOL, 'annotator_id': TEXT, 'rubric_version': TEXT,
    'model_id': TEXT, 'claims': {'type': 'array', 'items': CLAIM},
})
REVIEW = obj({
    'sample_id': TEXT, 'independent_label': LABEL, 'evidence_turn_ids': IDS,
    'label_supported': JUDGEMENT, 'evidence_adequacy': JUDGEMENT,
    'rationale_grounding': JUDGEMENT, 'temporal_grounding': JUDGEMENT,
    'claims_semantically_agree': JUDGEMENT, 'original_rationale_grounding': JUDGEMENT,
    'unsupported_claims': {'type': 'array', 'items': TEXT},
    'future_information': JUDGEMENT, 'needs_review': BOOL,
    'selected_annotator': {'type': 'string', 'enum': ['A', 'B', 'ABSTAIN']},
})


def batch_schema(kind):
    return obj({'items': {'type': 'array', 'items': PROPOSAL if kind == 'annotate' else REVIEW}})
