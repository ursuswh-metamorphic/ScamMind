import concurrent.futures
import hashlib
import json
import threading
import time
import uuid
from pathlib import Path
from .arbiter import disputed_ids
from .calibration import metrics, require_frozen
from .checkpoint import Store
from .config import hash_json, code_fingerprint
from .consensus import resolve
from .permissions import blockers, read_clearances
from .prompts import build
from .provider import ProviderError
from .quality_control import drift_audit, audit_sample
from .schemas import batch_schema
from .validators import validate_batch
from .rights import verified_scope


def make_batches(records, cfg):
    batches, batch, chars = [], [], 0
    for r in records:
        size = len(json.dumps(r['conversation'], ensure_ascii=False))
        if size > cfg['runtime']['max_batch_chars']:
            raise ValueError('One context exceeds configured budget; no silent truncation')
        if batch and (len(batch) >= cfg['runtime']['batch_size'] or chars + size > cfg['runtime']['max_batch_chars']):
            batches.append(batch)
            batch, chars = [], 0
        batch.append(r)
        chars += size
    if batch:
        batches.append(batch)
    return batches


def run(records, cfg, provider, phase='calibration', source_fingerprint='', round_number=1):
    if phase not in ['smoke', 'calibration', 'production']:
        raise ValueError('Unknown phase')
    if getattr(provider, 'testing', False) and phase != 'smoke':
        raise ValueError('Test doubles cannot calibrate datasets or unlock production')
    clearances = read_clearances(cfg) if provider.external else {}
    cfg['_verified_scopes']={source:verified_scope(cfg,source) for source in cfg['calibration']['budgets']}
    for r in records:
        why = blockers(r, cfg, provider.external, clearances, phase)
        if why:
            raise PermissionError('Record blocked before inference: ' + ','.join(why))
    private = Path(cfg['_private'])
    store = Store(private / 'checkpoints.sqlite')
    store.invalidate_rubric(cfg['_rubric_hash'])
    if phase == 'production':
        frozen = require_frozen(store, cfg, source_fingerprint, provider.identity)
        if any(r['source_dataset'] not in frozen.get('calibrated_sources', []) for r in records):
            raise ValueError('Source has not completed required calibration rounds')
        used = {(json.loads(t['record'])['source_dataset'], json.loads(t['record'])['family_id'])
                for rid in frozen['run_ids'] for t in store.snapshot(rid)[1]}
        if any((r['source_dataset'], r['family_id']) in used for r in records):
            raise ValueError('Production selection overlaps calibration families')
        if len(records) > cfg['runtime']['production_records']:
            raise ValueError('Production record budget exceeded')
    strategy = 'dual_arbiter' if phase in ['calibration', 'smoke'] else cfg['runtime']['mode']
    if cfg.get('_strategy_override'):
        strategy = cfg['_strategy_override']  # Fixtures/tests only; no calibration target bypass.
        if phase != 'smoke':
            raise ValueError('Strategy override is smoke-only')
    codehash = code_fingerprint()
    manifest = {'phase': phase, 'strategy': strategy, 'round': round_number,
                'source_fingerprint': source_fingerprint, 'config_fingerprint': cfg['_fingerprint'],
                'rubric_hash': cfg['_rubric_hash'], 'rubric_version': cfg['rubric_version'],
                'provider': provider.identity, 'code_hash': codehash,
                'source_snapshot_hash': hash_json(records), 'sample_ids': [r['sample_id'] for r in records]}
    run_id = hash_json(manifest)
    store.initialize(run_id, manifest, make_batches(records, cfg))
    stop = threading.Event()
    audit_lock = threading.Lock()

    def call(bid, owner, rows, stage, drafts=None):
        cached = store.cached(run_id, bid, stage)
        kind = 'annotate' if stage in ['A', 'B'] else 'review'
        schema = batch_schema(kind)
        if cached is not None:
            return validate_batch(cached, schema, rows, kind, cfg)
        for _ in range(cfg['provider']['max_retries'] + 1):
            if stop.is_set():
                raise ProviderError('RUN_STOPPED')
            store.transition(run_id, bid, owner, 'ANNOTATING' if kind == 'annotate' else 'REVIEWING', cfg['runtime']['lease_seconds'])
            attempt = store.reserve(run_id, bid, stage, owner, cfg)
            result = None
            try:
                result = provider.infer(build(cfg, rows, stage, drafts), schema)
                store.transition(run_id, bid, owner, 'VALIDATING', cfg['runtime']['lease_seconds'])
                byid = validate_batch(result.payload, schema, rows, kind, cfg)
                if kind == 'annotate':
                    for p in result.payload['items']:
                        p['annotator_id'], p['model_id'] = stage, result.model_id
                store.finish_call(run_id, bid, stage, attempt, result=result)
                # Observed token use can exceed a reservation; stop new calls, report the overrun honestly.
                if result.usage and result.usage.get('input_tokens', 0) + result.usage.get('output_tokens', 0) > cfg['runtime']['token_reservation_per_call']:
                    store.event(run_id, 'TOKEN_RESERVATION_OVERRUN', {'batch': bid, 'stage': stage})
                    stop.set()
                return byid
            except ProviderError as error:
                store.finish_call(run_id, bid, stage, attempt, error=error)
                if error.category not in ['RATE_LIMIT', 'TRANSIENT'] or attempt >= cfg['provider']['max_retries']:
                    if error.category in ['USAGE_LIMIT', 'AUTH_REQUIRED', 'MODEL_UNAVAILABLE', 'TIMEOUT_USAGE_UNKNOWN']:
                        stop.set()
                    raise
                time.sleep(min(20, cfg['provider']['backoff_seconds'] * 2 ** attempt))
            except (ValueError, __import__('jsonschema').ValidationError) as error:
                category = 'INVALID_EVIDENCE' if 'evidence' in str(error).lower() else 'INVALID_SCHEMA'
                wrapped = ProviderError(category, result.usage if result else None)
                store.finish_call(run_id, bid, stage, attempt, error=wrapped)
                raise wrapped
        raise ProviderError('RETRY_LIMIT')

    def worker():
        owner = uuid.uuid4().hex
        while not stop.is_set():
            claimed = store.claim(run_id, owner, cfg['runtime']['lease_seconds'])
            if claimed is None:
                return
            bid, rows = claimed
            try:
                a = call(bid, owner, rows, 'A')
                # B receives no A output, source rationale, source label, or metadata.
                b = call(bid, owner, rows, 'B') if strategy == 'dual_arbiter' or any('LABEL_SOURCE_CONFLICT' in r['quality_flags'] or 'POSSIBLE_FUTURE_INFORMATION' in r['quality_flags'] for r in rows) else None
                drafts = {r['sample_id']: {'A': a[r['sample_id']], **({'B': b[r['sample_id']]} if b else {})} for r in rows}
                review = call(bid, owner, rows, 'review', drafts)
                results = [resolve(r, a[r['sample_id']], b[r['sample_id']] if b else None, review[r['sample_id']], cfg) for r in rows]
                disputes = disputed_ids(results)
                if disputes:
                    disputed_rows = [r for r in rows if r['sample_id'] in disputes]
                    arbitration = call(bid, owner, disputed_rows, 'arbiter', {sid: {**drafts[sid], 'review': review[sid]} for sid in disputes})
                    results = [resolve(r, a[r['sample_id']], b[r['sample_id']] if b else None, review[r['sample_id']], cfg,
                                       arbitration.get(r['sample_id'])) for r in rows]
                store.finish(run_id, bid, owner, results)
                with audit_lock:
                    audit = drift_audit(store, run_id, cfg)
                    if audit and audit['signals']:
                        stop.set()
            except ProviderError as error:
                try:
                    store.fail(run_id, bid, owner, error.category)
                except ProviderError:
                    pass  # A new owner fences this worker; never overwrite its state.
                if error.category in ['BUDGET_LIMIT', 'USAGE_LIMIT', 'AUTH_REQUIRED', 'MODEL_UNAVAILABLE']:
                    stop.set()

    with concurrent.futures.ThreadPoolExecutor(max_workers=cfg['runtime']['workers']) as pool:
        futures = [pool.submit(worker) for _ in range(cfg['runtime']['workers'])]
        for f in futures:
            f.result()
    summary = metrics(store, run_id, cfg)
    (private / (run_id + '.summary.json')).write_text(json.dumps(summary, indent=2), encoding='utf-8')
    (private / (run_id + '.audit.json')).write_text(json.dumps(audit_sample(store, run_id, cfg), indent=2), encoding='utf-8')
    # Pointer is private; human review integration rejects smoke and stale ETSA fingerprints.
    (private / 'active.json').write_text(json.dumps({'run_id': run_id, 'database': str(store.path), 'phase': phase,
        'source_fingerprint': source_fingerprint, 'rubric_hash': cfg['_rubric_hash']}), encoding='utf-8')
    return summary
