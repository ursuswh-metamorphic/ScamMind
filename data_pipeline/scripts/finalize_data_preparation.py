"""Reconcile saved local evidence into reports; no inference or invented gold."""
import collections
import copy
import json
import sqlite3
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from data_pipeline.annotation.agentic.config import load
from data_pipeline.annotation.agentic.validators import validate_batch
from data_pipeline.annotation.agentic.schemas import batch_schema


def main():
    base=ROOT/'data_pipeline';private=base/'private/agentic'
    result=json.loads((base/'results/jev_evaluation_results.json').read_text('utf-8'))
    with sqlite3.connect((private/'checkpoints.sqlite').resolve().as_uri()+'?mode=ro',uri=True) as db:
        items=[json.loads(r) for r, in db.execute('SELECT result FROM tasks WHERE run=? AND result IS NOT NULL',(result['run_id'],))]
        calls=db.execute('SELECT usage,model,state FROM calls WHERE run=?',(result['run_id'],)).fetchall()
        original={sid:(json.loads(r),json.loads(a)) for sid,r,a in db.execute('SELECT sid,record,result FROM tasks WHERE run=?',(result['preflight']['benchmark_run_id'],))}
    assert len(items)==200 and len(calls)==200 and all(c[2]=='SUCCEEDED' for c in calls)
    assert sum(json.loads(c[0])['input_tokens'] for c in calls)==result['input_tokens']
    pairs=[(r['proposal']['label_assessment'],r['jev']['answers']['label_correctness']['choice']) for r in items]
    left=collections.Counter(a for a,b in pairs);right=collections.Counter(b for a,b in pairs)
    observed=sum(a==b for a,b in pairs)/len(pairs);expected=sum(left[k]*right[k] for k in left.keys()|right.keys())/len(pairs)**2
    result['intermodel_label_comparison']={'codex_counts':dict(left),'jev_counts':dict(right),
        'cohens_kappa':(observed-expected)/(1-expected) if expected<1 and len(left)>1 and len(right)>1 else None,
        'agreement':observed,'not_human_accuracy':True}
    qa=result['codex_qa_comparison'];result['codex_qa_label_agreement']=sum(r['codex_qa_label']==r['jev_label'] for r in qa)/len(qa)
    cases=[]
    for r in items:
        if r['sample_id'].startswith(('299aef49fd3d','67fe05be0386','e831f3800f4e')):
            a=r['jev']['answers'];cases.append({'sample_id':r['sample_id'],'codex_label':r['proposal']['label_assessment'],
                'jev_label':a['label_correctness']['choice'],'evidence_score':a['evidence_support']['score'],
                'grounding_score':a['rationale_grounding']['score'],'unsupported':a['unsupported_inference']['noul'],
                'missing_indicators':a['missing_important_indicators']['noul'],'temporal':a['temporal_leakage']['noul'],
                'contamination':a['context_contamination']['noul'],'route':r['quality_routing']['decision']})
    result['observed_failure_cases']=cases
    result['criterion_summaries']={}
    for key in items[0]['jev']['answers']:
        vals=[r['jev']['answers'][key] for r in items]
        if vals[0]['type']=='noul':result['criterion_summaries'][key]={'mean':sum(v['noul'] for v in vals)/len(vals),'signals_at_unvalidated_0_5':sum(v['noul']>=.5 for v in vals)}
        elif vals[0]['type']=='score':result['criterion_summaries'][key]={'mean':sum(v['score'] for v in vals)/len(vals),'score_below_2':sum(v['score']<2 for v in vals)}
    (base/'results/jev_evaluation_results.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    plan=json.loads((private/'human_quality_review.json').read_text('utf-8'));cfg=load();detected=collections.Counter()
    for variant in plan['controlled_variants']:
        record,source=original[variant['parent_sample_id']];testcfg=copy.deepcopy(cfg)
        testcfg['rubric_version']=source['proposal']['rubric_version']
        try:validate_batch({'items':[variant['proposal']]},batch_schema('annotate'),[record],'annotate',testcfg)
        except (ValueError,__import__('jsonschema').ValidationError):detected[variant['error_type']]+=1
    controlled={'status':'LOCAL_STRUCTURAL_CHECK_ONLY_NOT_JEV_MEASUREMENT','variants':len(plan['controlled_variants']),
        'detected_by_existing_validator':dict(detected),'live_jev_calls':0,'mixed_with_natural_errors':False,'human_labels_created':0}
    (base/'results/controlled_error_validation.json').write_text(json.dumps(controlled,indent=2),encoding='utf-8')
    cleaning=json.loads((base/'results/data_cleaning_results.json').read_text('utf-8'))
    contract=json.loads((base/'results/training_contract_validation.json').read_text('utf-8'))
    human=json.loads((base/'results/human_quality_metrics.json').read_text('utf-8'))
    assert contract['source_fingerprint']==cleaning['source_fingerprint']==result['preflight']['source_fingerprint']
    text=f'''# Jev evaluation — actual saved-proposal benchmark

**200/200 completed; quality not human-validated.** Run: `{result['run_id']}`. Source: `{result['preflight']['benchmark_run_id']}`.

| Measurement | Actual result |
|---|---:|
| Wall time | {result['wall_seconds']:.3f} s |
| Throughput | {result['throughput_per_hour']:.2f} samples/hour |
| Latency p50 / p95 | {result['latency_p50_seconds']} / {result['latency_p95_seconds']} s |
| API calls / retries / errors | {result['api_calls']} / {result['retries']} / {sum(result['errors'].values())} |
| Input / output tokens | {result['input_tokens']:,} / {result['output_tokens']:,} |
| Cost/sample at published input price | ${result['estimated_cost_usd_known_usage']/200:.8f} |
| Total estimated charge | ${result['estimated_cost_usd_known_usage']:.8f} |
| User-approved trial budget | ${result['trial_budget_usd']:.2f} |
| Returned model | {', '.join(result['models_observed'])} |
| Jev–Codex label agreement | {observed:.2%} |
| Inter-model Cohen kappa | {result['intermodel_label_comparison']['cohens_kappa']:.4f} |
| Jev–saved Codex QA label agreement (20) | {result['codex_qa_label_agreement']:.2%} |

Charges are calculated from observed token usage and the [published price](https://docs.typesafe.ai/models), not an account invoice/credit debit. Output tokens are free per documentation. No usage was unknown. No Codex calls, rationale generation, dialogue generation or training occurred. Exact typed decisions, model and usage are checkpointed privately; public JSON contains metadata only.

Label distributions: Codex `{dict(left)}`; Jev `{dict(right)}`. Jev moved many assessments away from non_scam. This may reflect stronger early-risk caution or over-warning; human labels are required to decide. Legacy Codex and its QA used rubric 1.0; Jev used V2 criteria. Agreement/kappa are descriptive, not accuracy or controlled improvement.

## Failure cases and limitations

- `299aef49fd3d…`: saved QA marked outside-knowledge grounding unsupported. Jev retained scam, evidence 1.71/2, grounding 1.92/2 and unsupported-inference 0.35. A provisional 0.5 Noul screen alone would miss that unsupported-inference issue. Do not claim robust detection from this case.
- `67fe05be0386…`: joined sessions/internal logs. Jev contamination 0.94, evidence 1.19/2, grounding 1.26/2; routed HUMAN_REVIEW. This is consistent with deterministic contamination diagnostics, not a human accuracy measurement.
- `e831f3800f4e…`: original non_scam, saved reviewer insufficient_evidence, Jev scam. Evidence 0.04/2, grounding 0.02/2, missing indicators 0.95; HUMAN_REVIEW. The three-way disagreement requires adjudication, not an automatic label correction.

No temporal-leakage Noul reached the unvalidated 0.5 screen on this run. Repetition, cross-session evidence, and qualified inference must be checked with controlled and natural human-reviewed errors rather than assuming one criterion covers them.

Routing: `{result['routes']}`. These are provisional conservative queues. Score responses are continuous; all were below the perfect score 2, so the initial screen is deliberately strict and is not a calibrated production threshold. No PASS is enabled. Refinement is checkpointed and capped at two defensive-rationale/evidence rounds; it was not executed during this existing-annotation evaluation. Reaching HUMAN_REVIEW never promotes a record to training.

## Human calibration and ablation

Prepared 100 calibration and 100 evaluation source families, disjoint, plus 40 separate controlled annotation corruptions (wrong evidence IDs or conditional-field contradictions). Existing validators detected {sum(detected.values())}/40 controlled structural errors locally; these are not live Jev error-detection results. Raw dialogue was not modified. The review CSV contains blank human fields; no human gold was invented.

Human status: `{human['status']}`. Error precision/recall/F1, false acceptance/rejection, grounding accuracy, early-warning detection and probability calibration are unavailable. The metric script requires real authorized adjudications with errors and non-errors in both partitions; threshold candidates use calibration only, and evaluation stays held out. Runtime thresholds still require a reviewed calibration artifact. Stated goals (90% agreement/recall, 5% false acceptance) are targets, not achieved results.

A: existing Codex single; B: 20 existing Codex QA; C: this actual Jev review; D: NOT_RUN (selective refinement implementation only). Different rubrics and missing human truth prevent claiming C/D is superior. Recommended next configuration is Codex + Jev as a review aid, with deterministic integrity gates and human adjudication; no large-scale auto-acceptance yet.

## Review-only cost projections

| Samples | Estimated Jev input tokens | Estimated Jev cost |
|---|---:|---:|
'''
    for n,c in result['cost_estimates'].items():text+=f"| {int(n):,} | {c['input_tokens']:,} | ${c['estimated_usd']:.6f} |\n"
    text+='\nThese projections assume the same workload, questions, model and price; exclude Codex/refinement, human review and future retries. See [jev_evaluation_results.json](../results/jev_evaluation_results.json).\n'
    (base/'reports/JEV_EVALUATION_REPORT.md').write_text(text,encoding='utf-8')
    ready={'P0':'AUTHENTICATION_AND_LIVE_TRIAL_COMPLETE','P0.5':'FULL_CONTRACT_AUDIT_COMPLETE_TRAINING_BLOCKED',
        'P1':'DETERMINISTIC_CLEANING_AUDIT_COMPLETE_NO_AUTOMATIC_REPAIRS','P2':'RUBRIC_V2_IMPLEMENTED_NOT_HUMAN_CALIBRATED',
        'P3':'PROVIDER_JUDGE_ROUTING_REFINEMENT_IMPLEMENTED_MOCK_TESTED_LIVE_JUDGE_BENCHMARK_COMPLETE',
        'P4':'JEV_200_COMPLETE_HUMAN_CALIBRATION_AND_HELDOUT_EVALUATION_PENDING',
        'large_scale_annotation_authorized':False,'training_approved':0,'human_verified':0,
        'clean_observations':{s:m['states'].get('CLEAN',0) for s,m in cleaning['datasets'].items()},
        'full_contract_eligible':{s:m['counts']['fully_training_eligible'] for s,m in contract['datasets'].items()},
        'actual_jev_samples':200,'actual_jev_wall_seconds':result['wall_seconds'],
        'quality_validated':False,'provider_cost_is_estimate_not_invoice':True,
        'blockers':['Independent human labels and adjudication for family-isolated calibration/evaluation',
            'Empirically calibrated quality thresholds and analysis of false acceptance/rejection',
            'CSID original-call/target provenance and training-purpose rights',
            'ICFD prefix semantics/grounding, strict next-target scope and AI-output training rights',
            'ViScamDial project/training permission and 672 missing prefix rationales'],
        'review_app':'http://127.0.0.1:8765','private_human_review_csv':'data_pipeline/private/agentic/human_quality_review.csv'}
    (base/'results/final_preparation_readiness.json').write_text(json.dumps(ready,indent=2),encoding='utf-8')
    lines=['# Final preparation readiness','', 'Implementation, actual benchmark and human quality validation are separate statuses.','',
        '| Stage | Status |','|---|---|']+[f'| {k} | {v} |' for k,v in ready.items() if k.startswith('P')]
    lines+=['',f"Clean observations: {ready['clean_observations']}. Full-contract eligible: {ready['full_contract_eligible']}.",
        '', 'Jev authentication and the 200-record benchmark are real. Jev–Codex agreement is 66%, inter-model kappa 0.5102; this does not establish human correctness. Known misses/disagreements and cost/throughput are in [JEV_EVALUATION_REPORT.md](JEV_EVALUATION_REPORT.md).',
        '', 'Large-scale annotation and training are not ready. Human calibration/evaluation has zero completed adjudications; no quality goals or calibrated confidence are claimed. Raw sources, old proposals and review decisions remain intact. No training, bulk translation or new scam dialogue was performed.',
        '', 'The existing [local review app](http://127.0.0.1:8765) includes the benchmark and prior queues. Blind-label first, then inspect saved source/AI rationale and Jev decisions. The private review CSV identifies 100 calibration and 100 evaluation families; its human fields are blank.',
        '', 'Blockers:']+['- '+x for x in ready['blockers']]
    (base/'reports/FINAL_PREPARATION_READINESS.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'status':'REPORTS_RECONCILED_FROM_SAVED_EVIDENCE','jev_samples':len(items),'controlled_checks':controlled,'human_quality_validated':False,'training_approved':0},indent=2))


if __name__=='__main__':main()
