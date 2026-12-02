import hashlib
import json
from pathlib import Path
import yaml
from data_pipeline.config import ROOT


def hash_json(value):
    return hashlib.sha256(json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':')).encode()).hexdigest()


def code_fingerprint():
    core = ['arbiter','batch_runner','calibration','checkpoint','codex_backend','config','consensus',
            'fixtures','permissions','privacy','privacy_manifest','rights','prompts','provider','quality_control','schemas','selection','validators']
    hashes={name: hashlib.sha256((Path(__file__).parent / (name + '.py')).read_bytes()).hexdigest() for name in core}
    for relative in ['quality/cleaning.py','schemas/training_contract.py','annotation/agentic/jev_backend.py','annotation/agentic/jev_quality.py','annotation/agentic/refinement.py']:
        hashes[relative]=hashlib.sha256((ROOT/'data_pipeline'/relative).read_bytes()).hexdigest()
    return hash_json(hashes)


def load(path=None):
    path = Path(path or ROOT / 'data_pipeline/annotation/configs/annotation.yaml').resolve()
    cfg = yaml.safe_load(path.read_text('utf-8'))
    cfg['_path'] = str(path)
    cfg['_rubric'] = (ROOT / cfg['rubric']).read_text('utf-8')
    cfg['_rubric_hash'] = hashlib.sha256(cfg['_rubric'].encode()).hexdigest()
    r = cfg['runtime']
    if not 1 <= r['workers'] <= 8 or not 1 <= r['batch_size'] <= 25:
        raise ValueError('This bounded implementation supports 1–8 workers, batches up to 25')
    if r['lease_seconds'] <= cfg['provider']['timeout_seconds'] or not 0 <= cfg['provider']['max_retries'] <= 2:
        raise ValueError('Lease must outlive one call; retries capped at two')
    if min(r['max_calls'], r['token_budget'], r['token_reservation_per_call'], r['max_batch_chars']) <= 0:
        raise ValueError('Budgets must be positive')
    if r['mode'] not in ['single_reviewer', 'dual_arbiter']:
        raise ValueError('Unknown annotation strategy')
    private = (ROOT / cfg['private_dir']).resolve()
    if not private.is_relative_to((ROOT / 'data_pipeline/private').resolve()):
        raise ValueError('Sensitive state must stay in ignored ETSA private directory')
    cfg['_private'] = str(private)
    cfg['_fingerprint'] = hash_json({k: v for k, v in cfg.items() if not k.startswith('_')} | {'rubric_hash': cfg['_rubric_hash']})
    return cfg
