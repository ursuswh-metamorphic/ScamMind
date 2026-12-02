"""Review saved benchmark proposals with Jev, with explicit opt-in and budget.

Default prepares exact payloads locally. --run never annotates or invokes Codex.
Uses the existing private SQLite Store for reservations, attempts and resume.
"""
import argparse
import collections
import concurrent.futures
import hashlib
import json
import math
import random
import sqlite3
import statistics
import sys
import threading
import time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from data_pipeline.annotation.agentic.config import load,hash_json,code_fingerprint
from data_pipeline.annotation.agentic.checkpoint import Store
from data_pipeline.annotation.agentic.jev_backend import settings,JevBackend
from data_pipeline.annotation.agentic.jev_quality import questions,state,route
from data_pipeline.annotation.agentic.permissions import blockers
from data_pipeline.annotation.agentic.rights import certify_synthetic_records
from data_pipeline.annotation.agentic.provider import ProviderError
from data_pipeline.schemas.training_contract import VERSION

PRICE=0.042  # documented USD/M input; estimated cost, not observed account debit
BENCHMARK='f581989b5682ed6f88c4f02987ca0fffce5b2a2b1b2a91fcf4863b40ca435ba8'


def prepare(cfg,jev):
    path=Path(cfg['_private'])/'checkpoints.sqlite'
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        manifest=json.loads(db.execute('SELECT manifest FROM runs WHERE id=?',(BENCHMARK,)).fetchone()[0])
        rows=[(json.loads(r),json.loads(a)) for r,a in db.execute('SELECT record,result FROM tasks WHERE run=? ORDER BY sid',(BENCHMARK,))]
    if len(rows)!=200 or len({r['family_id'] for r,a in rows})!=200:raise ValueError('Benchmark coverage/family mismatch')
    certify_synthetic_records(cfg,[r for r,a in rows])
    why=collections.Counter(x for r,a in rows for x in blockers(r,cfg,True,{},'quality_diagnostics'))
    if why:raise ValueError('Jev outbound eligibility failed: '+str(dict(why)))
    q=questions();payloads=[{'model':jev.model,'state':state(r,a['proposal']),'questions':q} for r,a in rows]
    sizes=[len(json.dumps(p,ensure_ascii=False,separators=(',',':')).encode()) for p in payloads]
    # Conservative byte upper estimate for context sizing only, not tokenization
    # or a billing claim. Standard 64k request / 32k per-question limits remain.
    if max(sizes)>64000:raise ValueError('Request requires explicit context review')
    summary={'benchmark_run_id':BENCHMARK,'samples':len(rows),'source_fingerprint':manifest['source_fingerprint'],
        'source_rubric_hash':manifest['rubric_hash'],'judge_rubric_version':cfg['rubric_version'],'judge_rubric_hash':cfg['_rubric_hash'],
        'training_contract_version':VERSION,'requested_model':jev.model,'model_is_alias':True,
        'criteria':list(q),'questions_per_request':len(q),'requests_without_retries':len(rows),'max_workers':jev.concurrency,
        'payload_bytes_sum':sum(sizes),'largest_payload_bytes':max(sizes),'payloads_sha256':hash_json(payloads),
        'documented_price_usd_per_million_input':PRICE,'observed_account_price_usd':None,
        'conservative_byte_based_input_cost_estimate_usd':sum(sizes)*PRICE/1e6,
        'context_ceiling_reservation_per_call_tokens':64000,'new_codex_calls':0,
        'condition':'Requires JEV_ENABLED=true and explicit --budget-usd approval. No data dispatched during preparation.',
        'methodological_limit':'Legacy Codex proposals/QA use rubric 1.0; Jev applies V2 criteria. Cross-rubric agreement is descriptive, not a controlled quality gain.'}
    private=Path(cfg['_private']);(private/'jev_evaluation_plan.json').write_text(json.dumps({'summary':summary,
        'records':[r for r,a in rows],'annotations':[a for r,a in rows],'payloads':payloads},ensure_ascii=False),encoding='utf-8')
    (ROOT/'data_pipeline/results/jev_evaluation_preflight.json').write_text(json.dumps(summary,indent=2),encoding='utf-8')
    return summary,rows,payloads


def run(cfg,jev,summary,rows,payloads,budget_usd):
    if not jev.enabled:raise ProviderError('JEV_DISABLED')
    if not jev.key:raise ProviderError('JEV_KEY_MISSING')
    if not math.isfinite(budget_usd) or budget_usd<=0:raise ValueError('Positive explicit trial budget required')
    cfg['runtime'].update(max_calls=600,token_budget=int(budget_usd*1e6/PRICE),token_reservation_per_call=64000,lease_seconds=600)
    cfg['provider']['max_retries']=jev.retries
    manifest={**summary,'phase':'jev_quality','trial_budget_usd':budget_usd,'budget_price_basis':'documented estimate; account debit unknown',
        'code_fingerprint':code_fingerprint(),'driver_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    rid=hash_json(manifest);store=Store(Path(cfg['_private'])/'checkpoints.sqlite')
    store.initialize(rid,manifest,[[r] for r,a in rows])
    lookup={r['sample_id']:(a,p) for (r,a),p in zip(rows,payloads)}
    stop=threading.Event();backend=JevBackend(jev);t0=time.monotonic()

    def worker(i):
        owner='jev-'+str(i)
        while not stop.is_set():
            claim=store.claim(rid,owner,600)
            if not claim:return
            bid,records=claim;r=records[0];a,p=lookup[r['sample_id']]
            cached=store.cached(rid,bid,'jev')
            response=None;error_category=None
            if cached:
                response=cached
            else:
                for retry in range(jev.retries+1):
                    attempt=None
                    try:
                        attempt=store.reserve(rid,bid,'jev',owner,cfg)
                        result=backend.judge(p['state'],p['questions'],budget_authorized=True)
                        store.finish_call(rid,bid,'jev',attempt,result=result);response=result.payload;break
                    except ProviderError as error:
                        if attempt is not None:store.finish_call(rid,bid,'jev',attempt,error=error)
                        error_category=error.category
                        if error.category not in ['RATE_LIMIT','TRANSIENT'] or retry==jev.retries:
                            if error.category in ['AUTH_REQUIRED','JEV_FORBIDDEN','BUDGET_LIMIT']:stop.set()
                            break
                        if getattr(error,'retry_after',2)>60:
                            # Do not retry earlier than the server permits or
                            # hold a worker past this bounded retry window.
                            break
                        stop.wait(min(60,max(2**retry,getattr(error,'retry_after',2))))
            if response:
                routing=route(r,a['proposal'],response['answers'])
                store.finish(rid,bid,owner,[{'sample_id':r['sample_id'],'state':'HUMAN_REVIEW',
                    'proposal':a['proposal'],'review':None,'arbitration':None,'disagreements':routing['reasons'],
                    'jev':response,'quality_routing':routing,'training_approved':False,'annotation_origin':'AI_PROPOSED'}])
            else:store.fail(rid,bid,owner,error_category or 'NO_JEV_OUTPUT')
    with concurrent.futures.ThreadPoolExecutor(max_workers=jev.concurrency) as pool:
        for future in concurrent.futures.as_completed([pool.submit(worker,i) for i in range(jev.concurrency)]):future.result()
    wall=time.monotonic()-t0
    _,tasks,calls,events,batches=store.snapshot(rid)
    evaluated=[json.loads(t['result']) for t in tasks if t['result']]
    known=[json.loads(c['usage']) for c in calls if c['usage']]
    inputs=sum(u['input_tokens'] for u in known);outputs=sum(u['output_tokens'] for u in known)
    latencies=sorted(c['seconds'] for c in calls if c['seconds'] is not None)
    unknown=sum(not c['usage'] for c in calls)
    comparisons=[];audits={r['sample_id']:a.get('qa_review') for r,a in rows}
    for item in evaluated:
        old=audits[item['sample_id']];answers=item['jev']['answers']
        if old:comparisons.append({'sample_id':item['sample_id'],'codex_qa_label':old['independent_label'],
            'codex_qa_grounding':old['grounding'],'jev_label':answers['label_correctness']['choice'],
            'jev_grounding_score':answers['rationale_grounding']['score'],
            'label_agreement':old['independent_label']==answers['label_correctness']['choice'],
            'human_gold':False})
    per=inputs/len(evaluated) if evaluated else None
    summary_out={'status':'BENCHMARK_COMPLETE_NOT_QUALITY_VALIDATED' if len(evaluated)==200 else 'PARTIAL_BENCHMARK',
        'run_id':rid,'preflight':summary,'requested':200,'completed':len(evaluated),'unfinished':200-len(evaluated),
        'wall_seconds':round(wall,6),'throughput_per_hour':len(evaluated)/wall*3600,
        'latency_p50_seconds':statistics.median(latencies) if latencies else None,
        'latency_p95_seconds':latencies[max(0,math.ceil(.95*len(latencies))-1)] if latencies else None,
        'api_calls':len(calls),'retries':sum(c['attempt']>0 for c in calls),'errors':dict(collections.Counter(c['error'] for c in calls if c['error'])),
        'input_tokens':inputs,'output_tokens':outputs,'unknown_usage_calls':unknown,
        'estimated_cost_usd_known_usage':inputs*PRICE/1e6,'observed_provider_charge_usd':None,
        'trial_budget_usd':budget_usd,'cost_basis':'Published input-token price; actual account credit debit unavailable. Output tokens free per docs.',
        'cost_estimates':{str(n):{'input_tokens':round(per*n) if per and not unknown else None,
            'estimated_usd':per*n*PRICE/1e6 if per and not unknown else None} for n in [6172,15000,30000,50000]},
        'models_observed':sorted({c['model'] for c in calls if c['model']}),
        'routes':dict(collections.Counter(x['quality_routing']['decision'] for x in evaluated)),
        'codex_single_label_agreement':sum(x['jev']['answers']['label_correctness']['choice']==x['proposal']['label_assessment'] for x in evaluated)/len(evaluated) if evaluated else None,
        'codex_qa_comparison':comparisons,'human_verified':0,'training_approved':0,'new_codex_calls':0,
        'quality_metrics':{'cohens_kappa':None,'error_detection_precision':None,'error_detection_recall':None,'error_detection_f1':None,
            'false_acceptance_rate':None,'false_rejection_rate':None,'evidence_grounding_accuracy':None,
            'early_warning_error_detection':None,'decision_calibration':None,
            'reason':'Independent human calibration/evaluation labels not yet supplied; AI QA is not gold.'},
        'ablation':{'A':'Existing Codex single, rubric 1.0','B':'20 saved Codex QA, rubric 1.0',
            'C':'Measured Jev review on saved outputs; V2 criteria','D':'NOT_RUN; selective refinement implemented as bounded routing only'},
        'probabilities_calibrated':False,'thresholds_calibrated':False}
    (ROOT/'data_pipeline/results/jev_evaluation_results.json').write_text(json.dumps(summary_out,indent=2),encoding='utf-8')
    (Path(cfg['_private'])/'jev_latest.json').write_text(json.dumps({'run_id':rid,'database':str(store.path)}),encoding='utf-8')
    print(json.dumps({k:v for k,v in summary_out.items() if k not in ['preflight','codex_qa_comparison']},indent=2),flush=True)
    return summary_out


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',action='store_true');parser.add_argument('--budget-usd',type=float)
    args=parser.parse_args();cfg=load();jev=settings(ROOT/'.env')
    summary,rows,payloads=prepare(cfg,jev)
    print(json.dumps(summary,indent=2),flush=True)
    if args.run:
        if args.budget_usd is None:parser.error('--run requires an explicitly approved --budget-usd')
        run(cfg,jev,summary,rows,payloads,args.budget_usd)


if __name__=='__main__':main()
