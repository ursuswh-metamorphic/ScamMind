"""Canonical schema excludes generative next-utterance targets by design."""
import jsonschema
FIELDS=['schema_version','sample_id','source_dataset','source_revision','source_record_id','source_conversation_id','family_id','lineage_confidence','language','country_context','conversation','speaker_roles','observation_boundary','original_label','normalized_label','rationale','evidence_turn_ids','annotation_origin','annotation_granularity','supervision_mask','quality_flags','verification_status','license_status','privacy_status','split','source_reference','transformation_history','label_status','candidate_label','metadata']
SCHEMA={'type':'object','additionalProperties':False,'required':FIELDS,'properties':{k:{} for k in FIELDS}}
for k in FIELDS:
    if k not in ['conversation','speaker_roles','observation_boundary','original_label','normalized_label','rationale','evidence_turn_ids','supervision_mask','quality_flags','transformation_history','candidate_label','metadata']:SCHEMA['properties'][k]={'type':'string'}
SCHEMA['properties'].update({
 'source_dataset':{'enum':['CSID','ICFD','ViScamDial']},
 'conversation':{'type':'array','items':{'type':'object','additionalProperties':False,'required':['turn_id','speaker','text'],'properties':{'turn_id':{'type':'integer','minimum':0},'speaker':{'type':'string'},'text':{'type':'string'}}}},
 'speaker_roles':{'type':'array','items':{'type':'string'}},
 'observation_boundary':{'type':'object','additionalProperties':False,'required':['turn_count','timestamp'],'properties':{'turn_count':{'type':'integer','minimum':0},'timestamp':{'type':['number','null']}}},
 'normalized_label':{'enum':[None,'scam','non_scam']},'candidate_label':{'enum':[None,'scam','non_scam']},
 'label_status':{'enum':['SCAM_CANDIDATE','NON_SCAM_CANDIDATE','ABSTAIN','CONFLICT','REVIEW_REQUIRED']},
 'rationale':{'type':['string','null']},'evidence_turn_ids':{'type':'array','items':{'type':'integer','minimum':0},'uniqueItems':True},
 'supervision_mask':{'type':'object','additionalProperties':False,'required':['detection','rationale','next_utterance'],'properties':{k:{'type':'boolean'} for k in ['detection','rationale','next_utterance']}},
 'quality_flags':{'type':'array','items':{'type':'string'},'uniqueItems':True},'transformation_history':{'type':'array','items':{'type':'string'}},'metadata':{'type':'object'},
 'split':{'enum':['train','validation','test','cross_domain','quarantine']}})
VALIDATOR=jsonschema.Draft202012Validator(SCHEMA)
def validate(record):
    VALIDATOR.validate(record)
    ids=[t['turn_id'] for t in record['conversation']]
    if ids!=list(range(len(ids))):raise ValueError('Non-contiguous or duplicate turn IDs')
    if record['observation_boundary']['turn_count']!=len(ids):raise ValueError('Boundary/context mismatch')
    if not record['source_revision'] or not record['source_reference']:raise ValueError('Missing source traceability')
    if record['supervision_mask']['next_utterance']:raise ValueError('Generative target preparation is blocked in this phase')
    return record
