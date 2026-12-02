import collections
import json
from pathlib import Path
from data_pipeline.annotation.review_queue import agreement
from .config import code_fingerprint


def metrics(store, run_id, cfg):
    manifest, tasks, calls, events, batches = store.snapshot(run_id)
    outputs = [json.loads(t['result']) for t in tasks if t['result']]
    # A/B drafts live in successful, validated calls; never infer agreement from final consensus.
    drafts = {}
    for call in calls:
        if call['state'] == 'SUCCEEDED' and call['stage'] in ['A', 'B']:
            for p in json.loads(call['result'])['items']:
                drafts.setdefault(p['sample_id'], {})[call['stage']] = p
    pairs = [(p['A'], p['B']) for p in drafts.values() if 'A' in p and 'B' in p]
    human_style = [({'label': a['label_assessment'], 'criteria': {}}, {'label': b['label_assessment'], 'criteria': {}}) for a, b in pairs]
    kappa = agreement(human_style, [])['cohens_kappa']
    from .consensus import overlap
    labels = collections.Counter(a['label_assessment'] for a, _ in pairs)
    class_distribution_allows = (len(labels) >= 2 and min(labels.values()) >= cfg['calibration']['min_per_class_for_kappa'])
    invalid = [c for c in calls if c['error'] in ['INVALID_JSON', 'INVALID_SCHEMA', 'INVALID_EVIDENCE', 'MISSING_STRUCTURED_OUTPUT']]
    valid = sum(c['state'] == 'SUCCEEDED' for c in calls)
    observed_usages = [json.loads(c['usage']) for c in calls if c['usage']]
    observed_tokens = sum(u.get('input_tokens', 0) + u.get('output_tokens', 0) for u in observed_usages)
    semantic = [x['review'] for x in outputs]
    sources = {}
    from .arbiter import disputed_ids
    for t in tasks:
        r = json.loads(t['record'])
        source = 'FIXTURE' if manifest['phase'] == 'smoke' else r['source_dataset']
        v = sources.setdefault(source, {'selected': 0, 'processed': 0, 'original_accepted': 0, 'ai_proposals': 0,
                                        'conflicts': 0, 'needs_review': 0, 'human_verified': 0})
        v['selected'] += 1
        if t['result']:
            result = json.loads(t['result'])
            p = result['proposal']
            v['processed'] += 1
            v['ai_proposals'] += 1
            v['original_accepted'] += p['decision'] == 'KEEP_ORIGINAL' and t['state'] == 'ACCEPTED_PROPOSAL'
            v['conflicts'] += bool(disputed_ids([result]))
        v['needs_review'] += t['state'] == 'HUMAN_REVIEW'
    n = len(pairs)
    out = {'run_id': run_id, 'phase': manifest['phase'], 'strategy': manifest['strategy'],
           'source_fingerprint': manifest['source_fingerprint'],
           'rubric_hash': manifest['rubric_hash'], 'rubric_version': manifest['rubric_version'],
           'selected': len(tasks), 'processed': len(outputs), 'sources': sources,
           'states': dict(collections.Counter(t['state'] for t in tasks)),
           'label_agreement': sum(a['label_assessment'] == b['label_assessment'] for a, b in pairs) / n if n else None,
           'cohens_kappa': kappa if class_distribution_allows else None,
           'kappa_distribution_allows': class_distribution_allows,
           'paired_annotations': n,
           'mean_evidence_jaccard': sum(overlap(a['evidence_turn_ids'], b['evidence_turn_ids']) for a, b in pairs) / n if n else None,
           'ai_reviewer_grounding_accept_rate': sum(r['rationale_grounding'] == 'accept' for r in semantic) / len(semantic) if semantic else None,
           'unsupported_claim_flag_rate': sum(bool(r['unsupported_claims']) for r in semantic) / len(semantic) if semantic else None,
           'future_information_flag_rate': sum(r['future_information'] == 'reject' for r in semantic) / len(semantic) if semantic else None,
           'rationale_correctness_human': None, 'grounding_quality_human': None,
           'json_schema_validity': valid / (valid + len(invalid)) if valid + len(invalid) else None,
           'evidence_boundary_failures': sum(c['error'] == 'INVALID_EVIDENCE' for c in calls),
           'provider_calls': len(calls), 'known_actual_tokens': observed_tokens,
           'unknown_usage_attempts': sum(not c['usage'] for c in calls),
           'reserved_or_observed_tokens_charged': sum(c['charge'] for c in calls),
           'provider_runtime_seconds': round(sum(c['seconds'] or 0 for c in calls), 3),
           'cost_usd': None, 'cost_note': 'ChatGPT-managed CLI; no API fallback or inferred dollar price',
           'independence': 'Independent ephemeral runs of the same configured model; not independent model knowledge or human truth',
           'model_ids_observed': sorted({c['model'] for c in calls if c['model']}),
           'model_identity_note': 'codex:cli-default is a configured alias, not a verified backend model ID when CLI omits it',
           'errors': dict(collections.Counter(c['error'] for c in calls if c['error'])),
           'all_batches_terminal': all(b['state'] in ['DONE', 'HUMAN_REVIEW'] for b in batches),
           'training_approved': 0}
    target = cfg['calibration']
    out['calibration_budget_coverage'] = {source: {'selected': v['selected'], 'target': target['budgets'].get(source, 0)}
                                          for source, v in sources.items() if source != 'FIXTURE'}
    sufficient_budget = bool(out['calibration_budget_coverage']) and all(
        v['target'] > 0 and v['selected'] >= v['target'] for v in out['calibration_budget_coverage'].values())
    out['engineering_targets_met'] = bool(manifest['phase'] == 'calibration' and len(tasks) > 0
        and sufficient_budget
        and len(outputs) == len(tasks) and n == len(tasks)
        and out['label_agreement'] >= target['label_agreement']
        and (not class_distribution_allows or (kappa is not None and kappa >= target['kappa']))
        and out['json_schema_validity'] == target['json_validity'] and out['evidence_boundary_failures'] == 0
        and sum(t['state'] == 'HUMAN_REVIEW' for t in tasks) / len(tasks) <= target['max_needs_review_rate']
        and not out['errors'])
    out['production_authorized'] = False  # A frozen, lead-reviewed multi-round record is additionally required.
    return out


def freeze(store, run_ids, cfg, lead_decision):
    if len(set(run_ids)) < cfg['calibration']['minimum_rounds']:
        raise ValueError('More independent calibration rounds are required')
    if not lead_decision.get('decision_reference') or lead_decision.get('rubric_hash') != cfg['_rubric_hash']:
        raise ValueError('Lead decision must reference the exact frozen rubric')
    if lead_decision.get('label_definitions_changed') is not False or lead_decision.get('unresolved_boundary_cases') is not False:
        raise ValueError('Rubric is not stable')
    checked = [metrics(store, rid, cfg) for rid in run_ids]
    if not all(m['engineering_targets_met'] and m['rubric_hash'] == cfg['_rubric_hash'] for m in checked):
        raise ValueError('Real, permitted calibration has not passed')
    manifests = [store.snapshot(rid)[0] for rid in run_ids]
    if len({m['round'] for m in manifests}) != len(run_ids) or len({m['source_fingerprint'] for m in manifests}) != 1:
        raise ValueError('Calibration rounds are not distinct or source snapshots differ')
    if len({m['provider'] for m in manifests}) != 1 or any(m['code_hash'] != code_fingerprint() for m in manifests):
        raise ValueError('Calibration provider or implementation changed')
    data = {'rubric_hash': cfg['_rubric_hash'], 'run_ids': run_ids, 'source_fingerprint': manifests[0]['source_fingerprint'],
            'provider': manifests[0]['provider'], 'code_hash': code_fingerprint(),
            'config_fingerprint': cfg['_fingerprint'], 'lead_decision': lead_decision}
    data['calibrated_sources'] = sorted(set.intersection(*(set(m['sources']) for m in checked)))
    if not data['calibrated_sources']:
        raise ValueError('No source completed every required calibration round')
    path = Path(cfg['_private']) / 'frozen_rubric.json'
    path.write_text(json.dumps(data, indent=2), encoding='utf-8')
    for rid in run_ids:
        store.event(rid, 'RUBRIC_FROZEN', {'decision_reference': lead_decision['decision_reference'], 'rubric_hash': cfg['_rubric_hash']})
    return data


def require_frozen(store, cfg, source_fingerprint, provider):
    path = Path(cfg['_private']) / 'frozen_rubric.json'
    if not path.exists():
        raise ValueError('Production blocked: no stable, permitted calibration')
    frozen = json.loads(path.read_text('utf-8'))
    if (frozen['rubric_hash'] != cfg['_rubric_hash'] or frozen['source_fingerprint'] != source_fingerprint
            or frozen['provider'] != provider or frozen['config_fingerprint'] != cfg['_fingerprint']
            or frozen.get('code_hash') != code_fingerprint()):
        raise ValueError('Frozen calibration does not match this production run')
    if not all(metrics(store, rid, cfg)['engineering_targets_met'] for rid in frozen['run_ids']):
        raise ValueError('Calibration checkpoints no longer pass')
    return frozen
