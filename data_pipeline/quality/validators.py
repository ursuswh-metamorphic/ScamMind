def eligible(record,config):
    if record.get('annotation_origin') in ['AI_PROPOSED','AI_REVIEWED']:
        return False  # Separate, permissioned human adjudication/import is required.
    g=config['quality_gates']
    return bool(record['split']=='train' and 'detection' in record['metadata'].get('approved_tasks',[]) and record['license_status'] in g['training_licenses'] and record['privacy_status'] in g['privacy_statuses'] and record['verification_status'] in g['verification_statuses'] and record['normalized_label'] in ['scam','non_scam'] and record['label_status'] not in ['ABSTAIN','CONFLICT','REVIEW_REQUIRED'] and not any(f in record['quality_flags'] for f in ['INVALID_TIMESTAMP','INVALID_SOURCE_TIMESTAMP','UNORDERED_SOURCE','EMPTY_OBSERVATION','EVIDENCE_ID_NOT_FOUND','EVIDENCE_OUTSIDE_BOUNDARY']))
def review_allowed(record,config):return bool(config['quality_gates']['review_permissions'].get(record['source_dataset'],False))

def temporal_flag(flag):
    return any(part in flag for part in ['TIMESTAMP','UNORDERED','FUTURE']) or flag in ['ANNOTATION_AFTER_CALL','EMPTY_OBSERVATION']
