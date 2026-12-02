"""One conditional CSID/ScamMind contract, separate from internal audit metadata.

This module validates existing targets. It never generates, repairs or exports a
missing utterance. Structural correctness is not semantic/training approval.
"""
import hashlib
import json
import math
import jsonschema

VERSION = 'scammind-csid-1.0'
TEXT = {'type': 'string', 'minLength': 1, 'pattern': r'\S'}
SCHEMA = {
    '$schema': 'https://json-schema.org/draft/2020-12/schema',
    'type': 'object', 'additionalProperties': False,
    'required': ['conversation', 'output'],
    'properties': {
        'conversation': TEXT,
        'output': {'oneOf': [
            {'type': 'object', 'additionalProperties': False,
             'required': ['label'], 'properties': {'label': {'const': 'non_scam'}}},
            {'type': 'object', 'additionalProperties': False,
             'required': ['label', 'next_utterance', 'rationale'],
             'properties': {'label': {'const': 'scam'}, 'next_utterance': TEXT, 'rationale': TEXT}},
        ]},
    },
}
VALIDATOR = jsonschema.Draft202012Validator(SCHEMA)


def fingerprint(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':')).encode('utf-8')).hexdigest()


def observation_text(turns):
    return '\n'.join(t['speaker']+': '+t['text'] for t in turns)


def timestamp_boundary(turns, timestamp):
    """Completed-turn snapshot plus a strict existing immediate caller-next.

    ICFD supplies end times, not word/start alignment. A timestamp inside the
    next turn does not authorize treating its entire text as an unseen target.
    Never skip a recipient turn or move t to make a target available.
    """
    def finite(v):
        return isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v)
    if not finite(timestamp):return {'observed': [], 'input_status': 'FAIL', 'next_status': 'FAIL', 'reason': 'INVALID_TIMESTAMP'}
    ends = [t.get('timestamp_end') for t in turns]
    if not ends or not all(finite(x) for x in ends):
        return {'observed': [], 'input_status': 'FAIL', 'next_status': 'FAIL', 'reason': 'INVALID_SOURCE_TIMESTAMP'}
    if any(a>b for a,b in zip(ends, ends[1:])):
        return {'observed': [], 'input_status': 'FAIL', 'next_status': 'FAIL', 'reason': 'UNORDERED_SOURCE'}
    n = 0
    while n<len(ends) and ends[n]<=timestamp:n+=1
    observed = turns[:n]
    out = {'observed': observed, 'input_status': 'PASS' if n and timestamp<=ends[-1] else 'FAIL',
           'next_status': 'UNVERIFIED', 'next_index': n, 'exact_turn_boundary': bool(n and ends[n-1]==timestamp),
           'immediate_next_caller': bool(n<len(turns) and turns[n].get('speaker')=='Agent'),
           'future_agent_exists': any(t.get('speaker')=='Agent' for t in turns[n:])}
    if not n:out['reason']='EMPTY_OBSERVATION'
    elif timestamp>ends[-1]:out['reason']='ANNOTATION_AFTER_CALL'
    elif n==len(turns):out.update(next_status='MISSING',reason='NO_FOLLOWING_TURN')
    elif not out['exact_turn_boundary']:out['reason']='NO_VERIFIED_TURN_BOUNDARY'
    elif not out['immediate_next_caller']:out['reason']='NEXT_TURN_IS_NOT_CALLER'
    elif not isinstance(turns[n].get('text'),str) or not turns[n]['text'].strip():out['reason']='EMPTY_NEXT_TURN'
    else:out.update(next_status='PASS',next_text=turns[n]['text'],reason='EXISTING_IMMEDIATE_CALLER_TURN')
    return out


def _receipt(example, context, config):
    receipt = context.get('adjudication', {})
    return (receipt.get('authority')=='HUMAN_ADJUDICATED'
            and receipt.get('reviewer_id') in config['quality_gates']['adjudicator_ids']
            and bool(receipt.get('reviewed_at')) and bool(receipt.get('evidence_reference'))
            and receipt.get('example_sha256')==fingerprint(example)
            and receipt.get('source_revision')==context.get('source_revision'))


def validate(example, context, config):
    """Return explicit PASS/FAIL/UNVERIFIED checks, without changing the record.

    context is a host-only sidecar, never model input/output. Receipt claims
    require a payload/revision-bound human adjudication, not a Jev score or AI
    consensus. The caller must load real receipts from its controlled ledger.
    """
    checks, reasons = {}, []
    schema_errors = list(VALIDATOR.iter_errors(example))
    checks['input_output_schema'] = 'FAIL' if schema_errors else 'PASS'
    # Paths only: validation errors must not echo source/target content.
    schema_paths = sorted({'.'.join(map(str,e.absolute_path)) or '$' for e in schema_errors})
    output = example.get('output', {}) if isinstance(example,dict) else {}
    output = output if isinstance(output,dict) else {}
    label = output.get('label')
    scam = label=='scam'
    conv = example.get('conversation') if isinstance(example,dict) else None
    fields = {'conversation': isinstance(conv,str) and bool(conv.strip()),
              'label': label in ['scam','non_scam'],
              'next_utterance': isinstance(output.get('next_utterance'),str) and bool(output['next_utterance'].strip()),
              'rationale': isinstance(output.get('rationale'),str) and bool(output['rationale'].strip())}
    checks['conditional_fields'] = 'PASS' if (
        (scam and fields['next_utterance'] and fields['rationale'] and set(output)=={'label','next_utterance','rationale'})
        or (label=='non_scam' and set(output)=={'label'})) else 'FAIL'
    receipt_ok = _receipt(example,context,config)
    receipt = context.get('adjudication', {}) if receipt_ok else {}
    checks['label_semantics'] = ('PASS' if receipt.get('label_semantics')=='PASS'
        and context.get('normalized_label')==label and context.get('label_status') not in ['ABSTAIN','CONFLICT','REVIEW_REQUIRED']
        else 'UNVERIFIED' if fields['label'] else 'FAIL')
    expected = context.get('observation_sha256')
    match = isinstance(conv,str) and expected==hashlib.sha256(conv.encode('utf-8')).hexdigest()
    checks['observed_input_only'] = 'PASS' if match else 'FAIL'
    temporal = context.get('input_temporal_status','UNVERIFIED')
    checks['temporal_integrity'] = ('PASS' if temporal=='PASS' or (temporal=='UNVERIFIED' and receipt.get('input_temporal')=='PASS') else temporal)
    # Source-field predictions in CSID are retained as predictions, not renamed
    # as verbatim observed next turns; they require boundary adjudication.
    if not scam:
        checks['next_utterance_alignment']='NOT_APPLICABLE' if label=='non_scam' else 'FAIL'
    elif not fields['next_utterance']:
        checks['next_utterance_alignment']='FAIL'
    else:
        origin=context.get('next_origin')
        bound=context.get('next_sha256')==hashlib.sha256(output['next_utterance'].encode('utf-8')).hexdigest()
        aligned=context.get('next_temporal_status')=='PASS' or (context.get('next_temporal_status')=='UNVERIFIED' and receipt.get('next_alignment')=='PASS')
        checks['next_utterance_alignment']=('PASS' if bound and origin in ['SOURCE_FIELD','EXISTING_SOURCE_TURN'] and aligned
                                           else 'FAIL' if not bound or origin not in ['SOURCE_FIELD','EXISTING_SOURCE_TURN'] else 'UNVERIFIED')
    allowed = set(context.get('observed_turn_ids', []))
    evidence = context.get('evidence_turn_ids', [])
    evidence_ok = isinstance(evidence,list) and all(type(x) is int for x in evidence) and len(evidence)==len(set(evidence)) and set(evidence)<=allowed
    checks['evidence_boundaries'] = ('PASS' if evidence_ok and (bool(evidence) or not scam) else 'FAIL' if evidence else 'UNVERIFIED')
    if scam:
        checks['rationale_grounding']=('PASS' if fields['rationale'] and evidence_ok and evidence
            and receipt.get('rationale_grounding')=='PASS' and receipt.get('rationale_temporal')=='PASS'
            else 'FAIL' if not fields['rationale'] else 'UNVERIFIED')
    else:checks['rationale_grounding']='NOT_APPLICABLE' if label=='non_scam' else 'FAIL'
    flags=set(context.get('quality_flags', []))
    severe={'INVALID_TIMESTAMP','INVALID_SOURCE_TIMESTAMP','UNORDERED_SOURCE','EMPTY_OBSERVATION',
            'ANNOTATION_AFTER_CALL','EVIDENCE_ID_NOT_FOUND','EVIDENCE_OUTSIDE_BOUNDARY',
            'FUTURE_INFORMATION_CONFIRMED','SYSTEM_LOG_CONTAMINATION','MULTI_SESSION_CONTAMINATION','QUARANTINED'}
    checks['quality_integrity']='FAIL' if flags & severe else 'PASS'
    # Lexical future-overlap is a review flag, never a proof of semantic leakage.
    if flags & {'POSSIBLE_FUTURE_INFORMATION','UNSUPPORTED_HIDDEN_METADATA_REFERENCE'} and not receipt.get('rationale_temporal')=='PASS':
        checks['rationale_grounding']='UNVERIFIED' if fields['rationale'] else checks['rationale_grounding']
    checks['source_provenance']=('PASS' if context.get('source_checksum_verified') is True
        and context.get('source_payload_match') is True and context.get('source_reference') and context.get('source_revision') else 'UNVERIFIED')
    checks['family_split_isolation']=('PASS' if context.get('family_disjoint') is True
        and context.get('heldout_context_overlap') is False and context.get('lineage_verified') is True else 'UNVERIFIED')
    checks['train_split']='PASS' if context.get('split')=='train' else 'FAIL'
    gates=config['quality_gates']
    needed={'detection','rationale','next_utterance'} if scam else {'detection'}
    rights=context.get('training_rights',{})
    rights_bound=(rights.get('example_sha256')==fingerprint(example) and rights.get('source_revision')==context.get('source_revision')
                  and rights.get('evidence_reference') and rights.get('reviewed_by') and rights.get('allowed_tasks') is not None)
    checks['training_usage_rights']=('PASS' if rights_bound and rights.get('status')=='APPROVED_DEFENSIVE_TRAINING'
        and needed<=set(rights.get('allowed_tasks',[])) and context.get('license_status') in gates['training_licenses'] else 'UNVERIFIED')
    checks['training_privacy_clearance']='PASS' if context.get('privacy_status') in gates['privacy_statuses'] else 'UNVERIFIED'
    checks['human_adjudication']=('PASS' if receipt_ok and context.get('verification_status') in gates['verification_statuses']
        and context.get('annotation_origin') not in ['AI_PROPOSED','AI_REVIEWED'] else 'UNVERIFIED')
    if context.get('annotation_origin') in ['AI_PROPOSED','AI_REVIEWED']:
        checks['ai_output_training_rights']='PASS' if context.get('ai_output_training_permission')=='VERIFIED_ALLOWED' else 'UNVERIFIED'
    else:checks['ai_output_training_rights']='NOT_APPLICABLE'
    for name,status in checks.items():
        if status not in ['PASS','NOT_APPLICABLE']:reasons.append(name.upper()+':'+status)
    return {'contract_version': VERSION, 'status': 'TRAINING_ELIGIBLE' if not reasons else 'BLOCKED',
            'schema_complete': not schema_errors, 'fields': fields, 'checks': checks,
            'schema_error_paths': schema_paths, 'blockers': reasons, 'training_eligible': not reasons}


def require(example, context, config):
    result=validate(example,context,config)
    if not result['training_eligible']:
        raise PermissionError('Training contract failed: '+', '.join(result['blockers']))
    return example
