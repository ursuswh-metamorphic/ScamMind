"""Select train families before any model call, with bounded stratified reservoirs."""
import collections
import json
import random
import sqlite3
from contextlib import closing
from pathlib import Path
from data_pipeline.config import ROOT
from data_pipeline.storage import unpack
from .config import hash_json
from .permissions import blockers, read_clearances


def priority(r):
    flags = set(r['quality_flags'])
    return (4 * ('LABEL_SOURCE_CONFLICT' in flags) + 3 * ('POSSIBLE_FUTURE_INFORMATION' in flags)
            + 2 * bool(flags & {'DUPLICATE_RATIONALE_REVIEW', 'GENERIC_RATIONALE_TEMPLATE'})
            + ('SPEAKER_SEGMENTATION_UNVERIFIED' in flags))


def stratum(r):
    return (r['source_dataset'], r['candidate_label'] or 'unknown',
            min(3, len(r['conversation']) // 10), r['metadata'].get('observation_stage', 'unknown'),
            tuple(sorted(set(r['quality_flags']) & {'LABEL_SOURCE_CONFLICT', 'POSSIBLE_FUTURE_INFORMATION',
                'DUPLICATE_RATIONALE_REVIEW', 'GENERIC_RATIONALE_TEMPLATE', 'SPEAKER_SEGMENTATION_UNVERIFIED'})))


def select_rows(rows, budgets, seed):
    buckets = collections.defaultdict(list)
    rng = random.Random(seed)
    for r in rows:
        buckets[stratum(r)].append(r)
    for rs in buckets.values():
        rng.shuffle(rs)
        rs.sort(key=priority, reverse=True)
    chosen, families, counts = [], set(), collections.Counter()
    while any(buckets.values()):
        for key in sorted(buckets):
            if not buckets[key]:
                continue
            r = buckets[key].pop(0)
            family = (r['source_dataset'], r['family_id'])
            if family in families or counts[r['source_dataset']] >= budgets.get(r['source_dataset'], 0):
                continue
            families.add(family)
            counts[r['source_dataset']] += 1
            chosen.append(r)
    return chosen


def prepare(cfg, external=False, phase='calibration', excluded_families=()):
    """Select locally without privacy manifests; check egress only after selection."""
    from .rights import certify_synthetic_records
    from data_pipeline.config import norm
    active = json.loads((ROOT/'data_pipeline/private/active_run.json').read_text('utf-8'))
    rng = random.Random(cfg['seed'])
    reservoirs, seen, contexts = collections.defaultdict(list), collections.Counter(), set()
    heldout, heldout_families = set(), set()
    stats = {s: {'canonical_candidates': 0, 'eligible': 0, 'selected': 0, 'blockers': collections.Counter()}
             for s in cfg['calibration']['budgets']}
    with closing(sqlite3.connect(Path(active['database']).resolve().as_uri()+'?mode=ro', uri=True)) as db:
        for payload, in db.execute('SELECT payload FROM records'):
            r = unpack(payload)
            if r['split'] != 'train':
                heldout.add((r['source_dataset'], hash_json([(t['speaker'], norm(t['text'])) for t in r['conversation']])))
                heldout_families.add((r['source_dataset'], r['family_id']))
        for payload, in db.execute('SELECT payload FROM records ORDER BY id'):
            r = unpack(payload)
            entry = stats[r['source_dataset']]
            entry['canonical_candidates'] += 1
            why = blockers(r, cfg, False, {}, phase)
            if (r['source_dataset'], r['family_id']) in excluded_families:
                why.append('CALIBRATION_FAMILY_RESERVED')
            if why:
                entry['blockers'].update(why)
                continue
            key = (r['source_dataset'], hash_json([(t['speaker'], norm(t['text'])) for t in r['conversation']]))
            if key in heldout or (r['source_dataset'], r['family_id']) in heldout_families:
                entry['blockers']['HELDOUT_OBSERVATION_OR_FAMILY'] += 1
                continue
            if key in contexts:
                entry['blockers']['DUPLICATE_OBSERVATION'] += 1
                continue
            contexts.add(key)
            entry['eligible'] += 1
            key = stratum(r)
            seen[key] += 1
            cap = cfg['calibration']['budgets'][r['source_dataset']] * 2
            pool = reservoirs[key]
            if len(pool) < cap:
                pool.append(r)
            else:
                j = rng.randrange(seen[key])
                if j < cap:
                    pool[j] = r
    selected = select_rows([r for pool in reservoirs.values() for r in pool], cfg['calibration']['budgets'], cfg['seed'])
    if phase == 'production':
        selected = selected[:cfg['runtime']['production_records']]
    if external:
        synthetic = [r for r in selected if cfg['permissions'][r['source_dataset']].get('external_processing') == 'verified_synthetic_release']
        if synthetic:
            certify_synthetic_records(cfg, synthetic)
        clearances = read_clearances(cfg)
        allowed = []
        for r in selected:
            why = blockers(r, cfg, True, clearances, phase)
            if why:
                stats[r['source_dataset']]['blockers'].update(why)
            else:
                allowed.append(r)
        selected = allowed
    for r in selected:
        stats[r['source_dataset']]['selected'] += 1
    for entry in stats.values():
        entry['blockers'] = dict(entry['blockers'])
        entry['status'] = 'READY_FOR_CALIBRATION' if entry['selected'] else 'BLOCKED'
    return selected, {'source_fingerprint': active['fingerprint'], 'sources': stats,
                      'eligibility_scope': 'LOCAL_PERMISSION_QUALITY_DEDUP; outbound rechecked separately',
                      'selection_digest': hash_json([r['sample_id'] for r in selected]),
                      'phase': phase, 'external_provider': external, 'seed': cfg['seed']}
