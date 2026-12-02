import argparse
import json
from pathlib import Path
from data_pipeline.config import ROOT
from .batch_runner import run
from .calibration import freeze, require_frozen
from .checkpoint import Store
from .codex_backend import CodexBackend
from .config import load
from .fixtures import records
from .fixture_backend import FixtureBackend
from .reporting import reports, write_public
from .selection import prepare


def main():
    p = argparse.ArgumentParser(description='Private defensive AI proposals; no training export')
    p.add_argument('command', choices=['doctor', 'privacy-prepare', 'prepare', 'smoke', 'calibrate', 'production', 'freeze', 'report'])
    p.add_argument('--config')
    p.add_argument('--fixture-provider', action='store_true', help='Smoke test double only, not model inference')
    p.add_argument('--round', type=int, default=1)
    p.add_argument('--run-ids', nargs='+')
    p.add_argument('--lead-decision')
    a = p.parse_args()
    cfg = load(a.config)
    if a.fixture_provider and a.command != 'smoke':
        p.error('Fixture provider is smoke-only')
    if a.command=='privacy-prepare':
        from .privacy_manifest import prepare_privacy
        out=prepare_privacy(cfg)
    elif a.command == 'doctor':
        out = CodexBackend(cfg).doctor();reports(cfg, doctor=out)
    elif a.command in ['prepare', 'calibrate', 'production']:
        excluded = set()
        if a.command == 'production':
            active = json.loads((ROOT / 'data_pipeline/private/active_run.json').read_text('utf-8'))
            store = Store(Path(cfg['_private']) / 'checkpoints.sqlite')
            frozen = require_frozen(store, cfg, active['fingerprint'], CodexBackend(cfg).identity)
            excluded = {(json.loads(t['record'])['source_dataset'], json.loads(t['record'])['family_id'])
                        for rid in frozen['run_ids'] for t in store.snapshot(rid)[1]}
        selected, plan = prepare(cfg, external=a.command != 'prepare', phase='production' if a.command == 'production' else 'calibration', excluded_families=excluded)
        private = Path(cfg['_private']);private.mkdir(parents=True, exist_ok=True)
        (private / 'calibration_records.json').write_text(json.dumps(selected, ensure_ascii=False), encoding='utf-8')
        reports(cfg, plan=plan)
        out = plan
        if selected and a.command != 'prepare':
            provider=CodexBackend(cfg)
            doctor=provider.doctor()
            if not doctor['chatgpt_login'] or not doctor['structured_output_supported']:
                p.error('Dataset inference requires current ChatGPT-managed CLI auth and JSON Schema support; no paid API fallback')
            out = run(selected, cfg, provider, 'calibration' if a.command == 'calibrate' else 'production', plan['source_fingerprint'], a.round)
            write_public('agentic_latest_dataset_run.json', out)
            reports(cfg, plan=plan)
        elif not selected:
            out['status'] = 'BLOCKED_NO_PERMITTED_PAYLOADS'
    elif a.command == 'smoke':
        provider = FixtureBackend() if a.fixture_provider else CodexBackend(cfg)
        if not a.fixture_provider:
            doctor = provider.doctor()
            if not doctor['chatgpt_login'] or not doctor['structured_output_supported']:
                p.error('Valid ChatGPT CLI login and structured output required; no API fallback')
        out = run(records(), cfg, provider, 'smoke', 'harmless-fixtures-only', a.round)
        if a.fixture_provider:
            write_public('agentic_fixture_smoke.json', out)
        else:
            doctor['model_available'] = bool(out['processed'])
            doctor['model_ids_observed'] = out['model_ids_observed']
            reports(cfg, smoke=out, doctor=doctor)
    elif a.command == 'freeze':
        if not a.run_ids or not a.lead_decision:
            p.error('Freeze requires actual calibration run IDs and lead decision file')
        out = freeze(Store(Path(cfg['_private']) / 'checkpoints.sqlite'), a.run_ids, cfg,
                     json.loads(Path(a.lead_decision).read_text('utf-8')))
    else:
        reports(cfg);out = {'reports_updated': True}
    print(json.dumps(out, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
