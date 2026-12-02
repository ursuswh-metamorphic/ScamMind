class LocalTranslationProvider:
    """Implement locally when approved. No provider/API is invoked by ETSA."""
    def translate(self,text,source_language,target_language):raise NotImplementedError('No translation provider configured or authorized')
def check(source,target):
    flags=[]
    if len(source['conversation'])!=len(target.get('conversation',[])):flags.append('TURN_COUNT_MISMATCH')
    if source['family_id']!=target.get('family_id'):flags.append('FAMILY_MISMATCH')
    if source['split']!=target.get('split'):flags.append('SPLIT_MISMATCH')
    if source['normalized_label']!=target.get('normalized_label'):flags.append('LABEL_MISMATCH')
    if source['evidence_turn_ids']!=target.get('evidence_turn_ids'):flags.append('EVIDENCE_ALIGNMENT_MISMATCH')
    if [t['speaker'] for t in source['conversation']]!=[t['speaker'] for t in target.get('conversation',[])]:flags.append('SPEAKER_ALIGNMENT_MISMATCH')
    return {'structural_flags':flags,'semantic_consistency':'BILINGUAL_HUMAN_REVIEW_REQUIRED','translation_quality_score':None,'label_correctness_verified':False}
