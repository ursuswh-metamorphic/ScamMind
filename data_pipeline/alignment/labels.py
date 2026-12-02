def align(record,config):
    original=record['original_label'];mapping=config['label_mapping'].get(record['source_dataset'],{});candidate=mapping.get(str(original))
    record['candidate_label']=candidate;record['normalized_label']=None
    flags=record['quality_flags'];meta=record['metadata']
    if not candidate:status='ABSTAIN'
    elif any(f in flags for f in ['INVALID_TIMESTAMP','INVALID_SOURCE_TIMESTAMP','UNORDERED_SOURCE','EMPTY_OBSERVATION']):status='ABSTAIN'
    elif 'LABEL_SOURCE_CONFLICT' in flags:status='CONFLICT'
    elif record['source_dataset']=='ICFD':
        final=meta.get('source_final_label');case=meta.get('case_type','').replace('_',' ').casefold()
        conflict=(original=='YES' and final=='NO') or (case in ['clear normal','ambiguous but ultimately normal'] and final=='YES') or (case in ['clear fraud','subtle fraud'] and final=='NO')
        if conflict:status='CONFLICT';flags.append('LABEL_SOURCE_CONFLICT')
        elif original=='NO' and final=='YES':status='ABSTAIN';flags.append('EARLY_NO_NOT_CONFIRMED_BENIGN')
        elif config['label_mapping']['icfd_require_human_semantic_review']:status='REVIEW_REQUIRED';flags.append('POLICY_TO_SCAM_SEMANTICS_UNVERIFIED')
        else:status='SCAM_CANDIDATE' if candidate=='scam' else 'NON_SCAM_CANDIDATE'
    else:status='SCAM_CANDIDATE' if candidate=='scam' else 'NON_SCAM_CANDIDATE'
    record['label_status']=status
    return record
