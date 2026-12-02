"""Audit existing canonical observations without changing raw data or boundaries."""
import collections
import gzip
import hashlib
import json
import sqlite3
import statistics
import sys
import time
from contextlib import closing
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from data_pipeline.config import norm,digest
from data_pipeline.storage import unpack
from data_pipeline.quality.cleaning import VERSION,assess
from data_pipeline.schemas.training_contract import VERSION as CONTRACT_VERSION


def main():
    started=time.monotonic();active=json.loads((ROOT/'data_pipeline/private/active_run.json').read_text('utf-8'))
    rows=[];groups=collections.defaultdict(list);families=collections.defaultdict(set)
    with closing(sqlite3.connect(Path(active['database']).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        for payload, in db.execute('SELECT payload FROM records ORDER BY id'):
            r=unpack(payload);a=assess(r);source=r['source_dataset']
            text=norm('\n'.join(t['speaker']+': '+t['text'] for t in r['conversation']))
            key=(source,digest(text));families[(source,r['family_id'])].add(r['split'])
            item={'sample_id':r['sample_id'],'source':source,'family_id':r['family_id'],'split':r['split'],
                'source_label_not_gold':r['original_label'],'turns':len(r['conversation']),
                'words':sum(len(t['text'].split()) for t in r['conversation']),**a}
            rows.append(item);groups[key].append(item)
    cross=collections.Counter();duplicates=collections.Counter()
    for (source,key),rs in groups.items():
        if len({r['split'] for r in rs})>1:
            cross[source]+=1
            for r in rs:r['status']='QUARANTINED';r['flags']=sorted(set(r['flags']+['CROSS_SPLIT_CONTEXT_LEAKAGE']))
        elif len(rs)>1:
            keeper=min(rs,key=lambda r:({'CLEAN':0,'REPAIRABLE':1,'QUARANTINED':2}[r['status']],r['sample_id']))
            for r in rs:
                if r is not keeper:
                    duplicates[source]+=1;r['status']='QUARANTINED';r['flags']=sorted(set(r['flags']+['DUPLICATE_NORMALIZED_OBSERVATION']))
    counts={};index={}
    target=ROOT/'data_pipeline/private/data_cleaning_statuses.jsonl.gz'
    with gzip.open(target,'wt',encoding='utf-8',newline='\n') as f:
        for r in rows:
            f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
            index[r['sample_id']]={'status':r['status'],'flags':r['flags']}
    for source in ['CSID','ICFD','ViScamDial']:
        rs=[r for r in rows if r['source']==source]
        counts[source]={'before':len(rs),'states':dict(collections.Counter(r['status'] for r in rs)),
            'automatically_repaired':0,'raw_records_changed':0,'reasons_nonexclusive':dict(collections.Counter(x for r in rs for x in r['flags'])),
            'source_label_distribution_not_gold':dict(collections.Counter(str(r['source_label_not_gold']) for r in rs)),
            'families':sum(s==source for s,f in families),'cross_split_family_groups':sum(s==source and len(v)>1 for (s,f),v in families.items()),
            'cross_split_context_groups':cross[source],'duplicate_observations_quarantined':duplicates[source],
            'lengths':{'turns_min_median_max':[min(r['turns'] for r in rs),statistics.median(r['turns'] for r in rs),max(r['turns'] for r in rs)],
                'words_min_median_max':[min(r['words'] for r in rs),statistics.median(r['words'] for r in rs),max(r['words'] for r in rs)]},
            'clean_by_split':dict(collections.Counter(r['split'] for r in rs if r['status']=='CLEAN'))}
    benchmark=json.loads((ROOT/'data_pipeline/results/throughput_benchmark.json').read_text('utf-8'))
    path=ROOT/'data_pipeline/private/agentic/checkpoints.sqlite'
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        benchmark_states=collections.Counter();reviewed_failures=[]
        for sid,result in db.execute('SELECT sid,result FROM tasks WHERE run=?',(benchmark['run_id'],)):
            benchmark_states[index[sid]['status']]+=1
            if result:
                a=json.loads(result);q=a.get('qa_review')
                if q and q['grounding']!='supported':reviewed_failures.append({'sample_id':sid,'qa_grounding':q['grounding'],**index[sid]})
    result={'status':'DETERMINISTIC_AUDIT_COMPLETE_NOT_HUMAN_QA','version':VERSION,'training_contract_version':CONTRACT_VERSION,
        'source_fingerprint':active['fingerprint'],'records':len(rows),'datasets':counts,
        'benchmark_run':benchmark['run_id'],'benchmark_cleaning_states':dict(benchmark_states),'benchmark_qa_failure_cleaning':reviewed_failures,
        'private_statuses':'data_pipeline/private/data_cleaning_statuses.jsonl.gz',
        'private_statuses_sha256':hashlib.sha256(target.read_bytes()).hexdigest(),
        'repairs_performed':0,'raw_data_unchanged':True,'turn_ids_unchanged':True,'model_calls':0,'training_approved':0,
        'wall_seconds':round(time.monotonic()-started,3),
        'limits':['CLEAN means deterministic structural rules passed, not semantic truth, training rights or human verification.',
            'REPAIRABLE requires review; repeated pressure is not automatically removed.',
            'Internal notes, multi-session markers, temporal failures and leakage are quarantined rather than arbitrarily repaired.',
            'No future scenario or utterance is used to repair a prefix or change a label.']}
    (ROOT/'data_pipeline/results/data_cleaning_results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['# Data cleaning — P1','',f"Read-only deterministic audit: {len(rows):,} observations. Contract: {CONTRACT_VERSION}.",'',
        '| Dataset | Before | CLEAN | REPAIRABLE | QUARANTINED | Repaired | Families | Cross-split context groups |',
        '|---|---:|---:|---:|---:|---:|---:|---:|']
    for source,c in counts.items():
        s=c['states'];lines.append(f"| {source} | {c['before']:,} | {s.get('CLEAN',0):,} | {s.get('REPAIRABLE',0):,} | {s.get('QUARANTINED',0):,} | 0 | {c['families']:,} | {c['cross_split_context_groups']} |")
    lines+=['','Raw/canonical records and turn IDs remain unchanged. Every private per-ID record has status, reasons and an explicit identity mapping; no automatic repair or label/rationale/evidence remap was fabricated.',
        '',f"Existing 200 benchmark observations: {dict(benchmark_states)}. Original inference/QA remains immutable; these are additional cleaning diagnostics, not a re-run.",
        '', 'Rules detect empty/unknown turns, invalid time/boundaries, unresolved families, repeated adjacent blocks, high duplicate-turn ratios, internal/system logs, session restarts, post-closure restarts and exact normalized context leakage/duplication. Evidence checks inspect existing turn IDs only. Ambiguous repetition is REPAIRABLE because it may be genuine pressure; logs/multi-session contamination are QUARANTINED.',
        '', 'CLEAN is not a training or semantic approval. CSID opaque speaker segmentation remains reviewable. No thresholds are claimed calibrated; human audit is needed for false positives/negatives. Label/length distributions, exclusions and split counts are in [data_cleaning_results.json](../results/data_cleaning_results.json).',
        '', 'Follow [TRAINING_CONTRACT.md](TRAINING_CONTRACT.md) for every downstream use. No closed-grammar privacy filter was restored; real PII remains local-only. No model call, training, bulk translation or new dialogue generation occurred.']
    (ROOT/'data_pipeline/reports/DATA_CLEANING_REPORT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps({'status':result['status'],'datasets':{s:c['states'] for s,c in counts.items()},'benchmark':dict(benchmark_states),'wall_seconds':result['wall_seconds']},indent=2))
    return result


if __name__=='__main__':main()
