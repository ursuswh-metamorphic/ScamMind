def check(record):
    existing={t['turn_id'] for t in record['conversation']};boundary=record['observation_boundary']['turn_count'];flags=[]
    for i in record['evidence_turn_ids']:
        if i not in existing:flags.append('EVIDENCE_ID_NOT_FOUND')
        if i>=boundary:flags.append('EVIDENCE_OUTSIDE_BOUNDARY')
    if record['rationale'] and not record['evidence_turn_ids']:flags.append('EVIDENCE_ANNOTATION_REQUIRED')
    return flags
