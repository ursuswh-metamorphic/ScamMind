"""Deterministic test double. Not an inference result or dataset calibration."""
import json
import re
from .fixtures import records
from .provider import ProviderError, Result


class FixtureBackend:
    external = False
    testing = True
    identity = 'fixture-test-double-v1'

    def __init__(self):
        self.calls = 0

    def infer(self, prompt, schema):
        self.calls += 1
        data = json.loads(prompt.rsplit('\n', 1)[-1])['untrusted_observations']
        if not {r['sample_id'] for r in data} <= {r['sample_id'] for r in records()}:
            raise ProviderError('FIXTURE_BACKEND_REFUSES_DATASET')
        annotate = 'label_assessment' in schema['properties']['items']['items']['properties']
        items = []
        for r in data:
            if annotate:
                p = {'sample_id': r['sample_id'], 'label_assessment': 'non_scam', 'evidence_turn_ids': [0],
                     'rationale_proposal': None, 'decision': 'REVIEW_REQUIRED', 'needs_review': False,
                     'annotator_id': 'A', 'rubric_version': re.search(r'Rubric version: ([^\n]+)',prompt).group(1), 'model_id': self.identity, 'claims': []}
            else:
                p = {'sample_id': r['sample_id'], 'independent_label': 'non_scam', 'evidence_turn_ids': [0],
                     **{k: 'accept' for k in ['label_supported', 'evidence_adequacy', 'rationale_grounding',
                        'temporal_grounding', 'claims_semantically_agree', 'original_rationale_grounding', 'future_information']},
                     'unsupported_claims': [], 'needs_review': False, 'selected_annotator': 'A'}
            items.append(p)
        return Result({'items': items}, {'input_tokens': 10, 'output_tokens': 10}, self.identity, 0,
                      {'test_double_usage_not_provider_usage': True})
