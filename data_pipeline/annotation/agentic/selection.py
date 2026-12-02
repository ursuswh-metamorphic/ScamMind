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
from .permissions import clearance_digest
from .privacy_manifest import load_snapshots
from .rights import verified_scope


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


def prepare(cfg, external=True, phase='calibration', excluded_families=()):
    active = json.loads((ROOT / 'data_pipeline/private/active_run.json').read_text('utf-8'))
    clearances = read_clearances(cfg)
    cfg['_verified_scopes']={source:verified_scope(cfg,source) for source in cfg['calibration']['budgets']}
    snapshots=load_snapshots(cfg) if external else {}
    # Once privacy preparation is complete, inspect only the certified source IDs.
    # The full per-ID rights manifest already accounts for blocked records.
    privacy_path=ROOT/'data_pipeline/results/agentic_privacy_preparation.json'
    if external and snapshots and privacy_path.exists() and all(g.get('status')=='AUTOMATED_CLOSED_CONTEXT_CLEARED' for g in clearances.values()):
        privacy=json.loads(privacy_path.read_text('utf-8'))
        if privacy['source_fingerprint']==active['fingerprint']:
            stats={source:{'canonical_candidates':v['records'],'eligible':0,'selected':0,
                   'blockers':{k:n for k,n in v['classes'].items() if k!='AUTOMATED_DEIDENTIFIED_REVIEW_ELIGIBLE'}}
                   for source,v in privacy['sources'].items()}
            permitted=[]
            with closing(sqlite3.connect(active['database'])) as db:
                for sid,candidate in sorted(snapshots.items()):
                    row=db.execute('SELECT payload FROM records WHERE id=?',(sid,)).fetchone()
                    if not row:continue
                    original=unpack(row[0]);grant=clearances.get(sid,{})
                    if (grant.get('source_payload_sha256')!=clearance_digest(original)
                            or grant.get('source_fingerprint')!=active['fingerprint']
                            or any(candidate[k]!=original[k] for k in ['sample_id','source_dataset','family_id','split','source_revision'])):continue
                    why=blockers(candidate,cfg,True,clearances,'calibration')
                    if (candidate['source_dataset'],candidate['family_id']) in excluded_families:why.append('CALIBRATION_FAMILY_RESERVED')
                    if why:
                        for reason in why:stats[candidate['source_dataset']]['blockers'][reason]=stats[candidate['source_dataset']]['blockers'].get(reason,0)+1
                    else:
                        permitted.append(candidate);stats[candidate['source_dataset']]['eligible']+=1
            selected=select_rows(permitted,cfg['calibration']['budgets'],cfg['seed'])
            if phase=='production':selected=selected[:cfg['runtime']['production_records']]
            for r in selected:stats[r['source_dataset']]['selected']+=1
            for v in stats.values():v['status']='READY_FOR_CALIBRATION' if v['selected'] else 'BLOCKED'
            return selected,{'source_fingerprint':active['fingerprint'],'sources':stats,
                'selection_digest':hash_json([r['sample_id'] for r in selected]),'phase':phase,
                'external_provider':True,'seed':cfg['seed'],
                'blocker_counting':'Completed privacy-class counts plus revalidation failures; overlapping reasons may occur',
                'source_records_revalidated':len(snapshots)}
    rng = random.Random(cfg['seed'])
    reservoirs, seen = collections.defaultdict(list), collections.Counter()
    stats = {s: {'canonical_candidates': 0, 'eligible': 0, 'selected': 0, 'blockers': collections.Counter()}
             for s in cfg['calibration']['budgets']}
    with closing(sqlite3.connect(active['database'])) as db:
        for payload, in db.execute('SELECT payload FROM records ORDER BY id'):
            r = unpack(payload)
            grant=clearances.get(r['sample_id'],{})
            if grant.get('status')=='AUTOMATED_CLOSED_CONTEXT_CLEARED' and r['sample_id'] in snapshots:
                candidate=snapshots[r['sample_id']]
                if (grant.get('source_payload_sha256')==clearance_digest(r)
                        and grant.get('source_fingerprint')==active['fingerprint']
                        and all(candidate[k]==r[k] for k in ['sample_id','source_dataset','family_id','split','source_revision'])):
                    r=candidate
            entry = stats[r['source_dataset']]
            entry['canonical_candidates'] += 1
            why = blockers(r, cfg, external, clearances, 'calibration')
            if (r['source_dataset'], r['family_id']) in excluded_families:
                why.append('CALIBRATION_FAMILY_RESERVED')
            if why:
                entry['blockers'].update(why)
                continue
            entry['eligible'] += 1
            key = stratum(r)
            seen[key] += 1
            # Reservoir per stratum: rare/conflict cases are not buried by duplicate prefixes.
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
    for r in selected:
        stats[r['source_dataset']]['selected'] += 1
    for entry in stats.values():
        entry['blockers'] = dict(entry['blockers'])
        entry['status'] = 'READY_FOR_CALIBRATION' if entry['selected'] else 'BLOCKED'
    return selected, {'source_fingerprint': active['fingerprint'], 'sources': stats,
                      'selection_digest': hash_json([r['sample_id'] for r in selected]),
                      'phase': phase, 'external_provider': external, 'seed': cfg['seed']}
