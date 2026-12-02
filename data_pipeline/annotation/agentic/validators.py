import json
import jsonschema
from .permissions import privacy_flags


def strict_json(text):
    def pairs(items):
        out = {}
        for k, v in items:
            if k in out:
                raise ValueError('Duplicate JSON key')
            out[k] = v
        return out
    return json.loads(text, object_pairs_hook=pairs)


def validate_batch(payload, schema, records, kind, cfg):
    jsonschema.Draft202012Validator(schema).validate(payload)
    expected = {r['sample_id']: r for r in records}
    ids = [p['sample_id'] for p in payload['items']]
    if len(ids) != len(set(ids)) or set(ids) != set(expected):
        raise ValueError('Duplicate, missing or invented sample IDs')
    for p in payload['items']:
        r = expected[p['sample_id']]
        allowed = {t['turn_id'] for t in r['conversation']}
        evidence = p['evidence_turn_ids']
        if len(evidence) != len(set(evidence)) or not set(evidence) <= allowed:
            raise ValueError('Invalid evidence boundary')
        if privacy_flags(json.dumps(p, ensure_ascii=False)):
            raise ValueError('Possible privacy leakage in proposal')
        if kind == 'annotate':
            if p['rubric_version'] != cfg['rubric_version']:
                raise ValueError('Rubric identity mismatch')
            if p['label_assessment'] in ['insufficient_evidence', 'label_conflict'] and not p['needs_review']:
                raise ValueError('Abstention must require review')
            if p['label_assessment'] == 'non_scam' and (p['rationale_proposal'] is not None or p['claims']):
                raise ValueError('Non-scam remains label-only')
            if p['label_assessment'] == 'scam' and (not evidence or not p['rationale_proposal'] or not p['claims']):
                raise ValueError('Scam proposal requires grounded defensive explanation')
            if len((p['rationale_proposal'] or '').split()) > cfg['quality']['max_rationale_words']:
                raise ValueError('Rationale exceeds configured bound')
            for claim in p['claims']:
                if not claim['claim'].strip() or not claim['evidence_turn_ids'] or not set(claim['evidence_turn_ids']) <= set(evidence):
                    raise ValueError('Claim evidence is missing or inconsistent')
    return {p['sample_id']: p for p in payload['items']}
