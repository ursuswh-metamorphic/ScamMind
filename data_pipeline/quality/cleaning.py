"""Deterministic observed-context diagnostics; never silently delete speech."""
import re
from data_pipeline.config import norm

VERSION='observed-cleaning-1.0'
LOG=re.compile(r'^(?:internal note|system update|session initialized|initializing session|call initialized|'
    r'initializing call|pending transfers list|logged out successfully|logging out|'
    r'next task|next login detected|new customer interaction|end of tasks|case closed)\b',re.I)
SESSION=re.compile(r'\b(?:new customer interaction|initializing (?:a )?(?:new )?(?:session|call)|next login detected)\b',re.I)
GREETING=re.compile(r'^(?:hello|hi|namaste|xin chào|alo)\b',re.I)
CLOSING=re.compile(r'\b(?:goodbye|bye|have a (?:good|great) day|tạm biệt|chào tạm biệt)\b',re.I)
BAD_TIME={'INVALID_TIMESTAMP','INVALID_SOURCE_TIMESTAMP','UNORDERED_SOURCE','EMPTY_OBSERVATION','ANNOTATION_AFTER_CALL'}


def assess(record):
    turns=record['conversation'];flags=[];quarantine=False
    existing=set(record.get('quality_flags',[]))
    if not turns or existing & BAD_TIME:
        flags.append('INVALID_OBSERVATION_OR_TEMPORAL_BOUNDARY');quarantine=True
    if any(not isinstance(t.get('text'),str) or not t['text'].strip() for t in turns):
        flags.append('EMPTY_TURN');quarantine=True
    if any(t.get('speaker')=='unknown' for t in turns):
        flags.append('UNKNOWN_SPEAKER_ROLE');quarantine=True
    if 'ORIGINAL_CALL_LINEAGE_UNRESOLVED' in existing or record.get('split')=='quarantine':
        flags.append('UNRESOLVED_SOURCE_FAMILY');quarantine=True
    ids=[t.get('turn_id') for t in turns]
    if ids!=list(range(len(ids))) or record['observation_boundary']['turn_count']!=len(turns):
        flags.append('INVALID_TURN_ID_OR_BOUNDARY');quarantine=True
    evidence=record.get('evidence_turn_ids',[])
    if len(evidence)!=len(set(evidence)) or not set(evidence)<=set(ids):
        flags.append('EVIDENCE_OUTSIDE_OBSERVED_CONTEXT');quarantine=True
    # Unsegmented CSID stays unsegmented; splitting lines here does not infer roles.
    if 'SPEAKER_SEGMENTATION_UNVERIFIED' in existing:flags.append('SPEAKER_SEGMENTATION_REVIEW')
    log_ids=[t['turn_id'] for t in turns if LOG.search(t['text'].strip())]
    if log_ids:
        flags.append('SYSTEM_LOG_CONTAMINATION');quarantine=True
    session_ids=[t['turn_id'] for t in turns if SESSION.search(t['text'])]
    if session_ids:
        flags.append('MULTI_SESSION_CONTAMINATION');quarantine=True
    seq=[(t['speaker'],norm(t['text'])) for t in turns]
    repeated=[]
    # Three adjacent repeats of a multi-turn block are a review signal. No cut
    # is applied: repetition may be real pressure and must remain auditable.
    for width in range(2,min(12,len(seq)//3)+1):
        for start in range(len(seq)-3*width+1):
            block=seq[start:start+width]
            if block==seq[start+width:start+2*width]==seq[start+2*width:start+3*width]:
                repeated=[start,width,3];break
        if repeated:break
    if repeated:flags.append('REPEATED_BLOCK_REVIEW')
    duplicate_ratio=1-len(set(seq))/len(seq) if seq else 0
    if len(seq)>=12 and duplicate_ratio>=0.5:flags.append('HIGH_REPEATED_TURN_RATIO_REVIEW')
    # A later greeting after a two-speaker farewell may indicate another call;
    # ambiguous continuation is reviewable rather than automatically sliced.
    restart=[]
    for i in range(2,len(turns)):
        if GREETING.search(turns[i]['text'].strip()) and any(CLOSING.search(t['text']) for t in turns[:i-1]):restart.append(i)
    if restart:flags.append('POST_CLOSURE_RESTART_REVIEW')
    state='QUARANTINED' if quarantine else 'REPAIRABLE' if flags else 'CLEAN'
    return {'version':VERSION,'status':state,'flags':sorted(set(flags)),
        'system_log_turn_ids':log_ids,'session_marker_turn_ids':session_ids,
        'repeated_block_start_width_repetitions':repeated,'duplicate_turn_ratio':round(duplicate_ratio,6),
        'restart_turn_ids':restart,'repair_performed':False,
        'turn_mapping':'IDENTITY_NO_TURNS_CHANGED','observed_turn_count':len(turns)}
