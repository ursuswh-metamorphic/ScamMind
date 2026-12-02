"""Replay existing live results with inference disabled to prove zero duplicate calls."""
import json
import sys
import time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from data_pipeline.annotation.agentic.config import load, code_fingerprint
from data_pipeline.annotation.agentic.checkpoint import Store
from data_pipeline.annotation.agentic.codex_backend import CodexBackend
from data_pipeline.annotation.agentic.fixtures import records
from data_pipeline.annotation.agentic.batch_runner import run
from data_pipeline.annotation.agentic.reporting import write_public, reports

cfg=load();private=Path(cfg['_private']);active=json.loads((private/'active.json').read_text('utf-8'))
store=Store(private/'checkpoints.sqlite');manifest,tasks,calls,_,_=store.snapshot(active['run_id'])
assert manifest['phase'] in ['smoke','calibration'] and manifest['provider'].startswith('codex:')
assert manifest['code_hash']==code_fingerprint() and manifest['config_fingerprint']==cfg['_fingerprint']
assert all(t['state'] in ['ACCEPTED_PROPOSAL','HUMAN_REVIEW','REJECTED'] for t in tasks)
class NoInferenceReplay:
    external=True
    identity=manifest['provider']
    def infer(self,*args):raise AssertionError('Replay must never invoke inference')
by_id={t['sid']:json.loads(t['record']) for t in tasks}
source=[by_id[sid] for sid in manifest['sample_ids']]
started=time.monotonic();summary=run(source,cfg,NoInferenceReplay(),manifest['phase'],manifest['source_fingerprint'],manifest['round'])
after=store.snapshot(summary['run_id'])
assert summary['run_id']==active['run_id'] and len(after[2])==len(calls)
out={'status':'PASS','run_id':summary['run_id'],'records':len(tasks),'additional_provider_calls':0,
     'resume_seconds':round(time.monotonic()-started,3),'scope':'Existing live '+manifest['phase']+', unchanged source/rubric/config/core code; inference-disabled replay'}
write_public('agentic_resume_validation.json',out)
if manifest['phase']=='smoke':reports(cfg,smoke=summary)
else:write_public('agentic_latest_dataset_run.json',summary);reports(cfg)
print(json.dumps(out,indent=2))
