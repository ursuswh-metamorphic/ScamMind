import collections
import json
import random


def drift_audit(store, run_id, cfg):
    manifest, tasks, _, events, batches = store.snapshot(run_id)
    done = [b['id'] for b in batches if b['state'] == 'DONE']
    every = cfg['quality']['drift_every_batches']
    previous = max((json.loads(e['detail'])['completed_batches'] for e in events if e['kind'] == 'DRIFT_AUDIT'), default=0)
    if len(done) - previous < every:
        return None
    # Compare matched source/weak-label strata; composition changes are reported separately.
    groups = collections.defaultdict(lambda: [[], []])
    midpoint = max(1, len(done) // 2)
    for t in tasks:
        if t['result'] and t['batch'] in done:
            r, p = json.loads(t['record']), json.loads(t['result'])
            group = (r['source_dataset'], r['candidate_label'] or 'unknown')
            groups[group][int(done.index(t['batch']) >= midpoint)].append(p)
    signals = []
    for key, (a, b) in groups.items():
        if not a or not b:
            continue
        ca = collections.Counter(x['proposal']['label_assessment'] for x in a)
        cb = collections.Counter(x['proposal']['label_assessment'] for x in b)
        tv = sum(abs(ca[k] / len(a) - cb[k] / len(b)) for k in ca.keys() | cb.keys()) / 2
        def rate(rows, test):
            return sum(test(x) for x in rows) / len(rows)
        differences = {
            'label_total_variation': tv,
            'needs_review_delta': abs(rate(a, lambda x: x['state'] == 'HUMAN_REVIEW') - rate(b, lambda x: x['state'] == 'HUMAN_REVIEW')),
            'unsupported_delta': abs(rate(a, lambda x: bool(x['review']['unsupported_claims'])) - rate(b, lambda x: bool(x['review']['unsupported_claims']))),
            'grounding_delta': abs(rate(a, lambda x: x['review']['rationale_grounding'] == 'accept') - rate(b, lambda x: x['review']['rationale_grounding'] == 'accept')),
            'evidence_nonempty_delta': abs(rate(a, lambda x: bool(x['proposal']['evidence_turn_ids'])) - rate(b, lambda x: bool(x['proposal']['evidence_turn_ids']))),
        }
        if tv > cfg['quality']['drift_total_variation'] or any(v > cfg['quality']['drift_rate_delta'] for k, v in differences.items() if k != 'label_total_variation'):
            signals.append({'source': key[0], 'weak_label_stratum': key[1], **differences})
    audit = {'completed_batches': len(done), 'signals': signals, 'semantic_correctness_verified': False,
             'status': 'PAUSE_FOR_REVIEW' if signals else 'NO_DRIFT_SIGNAL_IN_MATCHED_STRATA'}
    store.event(run_id, 'DRIFT_AUDIT', audit, pause=bool(signals))
    return audit


def audit_sample(store, run_id, cfg):
    _, tasks, _, _, _ = store.snapshot(run_id)
    buckets = collections.defaultdict(list)
    must = set()
    for t in tasks:
        r = json.loads(t['record'])
        if t['state'] == 'HUMAN_REVIEW':
            must.add(t['sid'])
        if t['result']:
            p = json.loads(t['result'])['proposal']
            key = (r['source_dataset'], p['label_assessment'], len(r['conversation']) // 10,
                   bool(p['evidence_turn_ids']), r['language'])
            buckets[key].append(t['sid'])
    rng = random.Random(cfg['seed'])
    target = max(cfg['quality']['audit_minimum'], int(len(tasks) * cfg['quality']['audit_fraction']))
    for rs in buckets.values():
        rng.shuffle(rs)
    selected = set(must)
    while len(selected) < min(target, len(tasks)) and any(buckets.values()):
        for k in sorted(buckets):
            if buckets[k]:
                selected.add(buckets[k].pop())
    return {'sample_ids': sorted(selected), 'human_audit_performed': False, 'all_needs_review_included': True}
