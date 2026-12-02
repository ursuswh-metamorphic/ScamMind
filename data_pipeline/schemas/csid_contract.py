def serialize(record,config,task='detection',contract_context=None):
    from data_pipeline.quality.validators import eligible
    if not eligible(record,config):raise PermissionError('Training gates not passed')
    if task=='full' and record['normalized_label']=='scam':raise PermissionError('Generative scam-utterance exports are blocked')
    out={'label':record['normalized_label']}
    if task=='rationale' and record['normalized_label']=='scam':
        if 'rationale' not in record['metadata'].get('approved_tasks',[]):raise PermissionError('Rationale purpose not approved')
        if not record['rationale'] or not record['evidence_turn_ids']:raise ValueError('Missing verified rationale/evidence')
        out['rationale']=record['rationale']
    if task not in ['full','detection','rationale']:raise ValueError('Unknown export purpose')
    example={'conversation':'\n'.join(t['speaker']+': '+t['text'] for t in record['conversation']),'output':out}
    if task=='full':
        from .training_contract import require
        require(example,contract_context or {},config)
    # Detection/rationale auxiliaries do not claim full-contract completeness.
    return example
