"""Run harmless fixtures and retain aggregate test evidence only."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
suite = unittest.defaultTestLoader.discover(str(ROOT / 'data_pipeline/tests'))
result = unittest.TextTestRunner(verbosity=2).run(suite)
out = ROOT / 'data_pipeline/results/test_results.json'
out.parent.mkdir(parents=True, exist_ok=True)
out.write_text(json.dumps({
    'status': 'PASS' if result.wasSuccessful() else 'FAIL',
    'tests_run': result.testsRun,
    'failures': len(result.failures),
    'errors': len(result.errors),
    'skipped': len(result.skipped),
    'scope': 'Harmless fixtures, loopback HTTP workflow and deterministic gates; no human annotations',
}, indent=2), encoding='utf-8')
sys.exit(0 if result.wasSuccessful() else 1)
