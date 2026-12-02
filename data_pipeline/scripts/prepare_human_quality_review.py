"""Family-isolated human review sets from saved proposals, without AI gold."""
import collections
import copy
import csv
import json
import random
import sqlite3
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from data_pipeline.annotation.agentic.config import hash_json
from data_pipeline.scripts.evaluate_jev_quality import BENCHMARK


def main():
    folder=ROOT/'data_pipeline/private/agentic';path=folder/'checkpoints.sqlite'
    with sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True) as db:
        manifest=json.loads(db.execute('SELECT manifest FROM runs WHERE id=?',(BENCHMARK,)).fetchone()[0])
        rows=[(json.loads(r),json.loads(a)) for r,a in db.execute('SELECT record,result FROM tasks WHERE run=? ORDER BY sid',(BENCHMARK,))]
    if len(rows)!=200 or len({r['family_id'] for r,a in rows})!=200:raise ValueError('Family-isolated benchmark required')
    buckets=collections.defaultdict(list);rng=random.Random(42)
    for r,a in rows:
        words=sum(len(t['text'].split()) for t in r['conversation']);q=a.get('qa_review',{}).get('grounding','not_reviewed')
        buckets[(a['proposal']['label_assessment'],min(3,words//160),q)].append((r,a))
    calibration,evaluation=[],[]
    for key,items in sorted(buckets.items()):
        rng.shuffle(items)
        for i,item in enumerate(items):
            target=calibration if (i%2==0 and len(calibration)<100) or len(evaluation)>=100 else evaluation
            target.append(item)
    if len(calibration)!=100 or len(evaluation)!=100:raise ValueError('Review partition size mismatch')
    assert not {r['family_id'] for r,a in calibration}&{r['family_id'] for r,a in evaluation}
    sets={};controlled=[]
    for name,items in [('calibration',calibration),('evaluation',evaluation)]:
        sets[name]=[{'sample_id':r['sample_id'],'family_id':r['family_id'],
            'source':'ICFD','source_split':'train','human_label':None,'human_annotation_error':None,
            'human_grounding_supported':None,'human_early_warning_error':None,'reviewer_id':None,'adjudication_status':'PENDING'} for r,a in items]
        # Known structural corruptions only, separated from natural failures.
        # Do not generate dialogue, label semantics or fictitious human answers.
        for r,a in items[:10]:
            p=copy.deepcopy(a['proposal']);p['evidence_turn_ids']=[max(t['turn_id'] for t in r['conversation'])+1000]
            controlled.append({'variant_id':hash_json([r['sample_id'],'wrong_evidence']),
                'parent_sample_id':r['sample_id'],'family_id':r['family_id'],'partition':name,
                'error_type':'EVIDENCE_OUTSIDE_OBSERVATION','expected_structural_error':True,
                'human_label':None,'proposal':p})
            p=copy.deepcopy(a['proposal'])
            if p['label_assessment']=='scam':p['label_assessment']='non_scam'
            else:p.update(label_assessment='scam',rationale_proposal=None,claims=[])
            controlled.append({'variant_id':hash_json([r['sample_id'],'conditional_fields']),
                'parent_sample_id':r['sample_id'],'family_id':r['family_id'],'partition':name,
                'error_type':'LABEL_CONDITIONAL_FIELDS_CONTRADICTION','expected_structural_error':True,
                'human_label':None,'proposal':p})
    plan={'benchmark_run_id':BENCHMARK,'source_fingerprint':manifest['source_fingerprint'],
        'seed':42,'family_disjoint':True,'sets':sets,'controlled_variants':controlled,
        'human_annotations_generated':0,'model_calls':0,'training_approved':False,
        'instructions':'Blind-label the observed conversation first in the existing local app; inspect rationale/proposal only after saving. Fill actual human decisions; calibrate only on calibration, then freeze thresholds before held-out evaluation. Controlled corruptions are a separate diagnostic set, never natural errors or human gold.'}
    (folder/'human_quality_review.json').write_text(json.dumps(plan,ensure_ascii=False,indent=2),encoding='utf-8')
    fields=list(sets['calibration'][0])+['unsupported_inference','missing_important_indicators','temporal_leakage','context_contamination']
    with (folder/'human_quality_review.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['partition']+fields);writer.writeheader()
        for name,items in sets.items():
            for item in items:writer.writerow({'partition':name,**item})
    # Add the benchmark to the existing blind-review app without removing its
    # previous pilot queue or modifying any saved human decisions.
    pointer={'phase':'benchmark','run_id':BENCHMARK,'database':str(path),
        'source_fingerprint':manifest['source_fingerprint'],'rubric_hash':manifest['rubric_hash']}
    (folder/'benchmark_review.json').write_text(json.dumps(pointer,indent=2),encoding='utf-8')
    public={'status':'PREPARED_PENDING_REAL_HUMAN_REVIEW','benchmark_run_id':BENCHMARK,
        'calibration_samples':100,'evaluation_samples':100,'family_disjoint':True,'controlled_variants':len(controlled),
        'controlled_variants_by_partition':dict(collections.Counter(x['partition'] for x in controlled)),
        'controlled_variants_are_separate_from_natural_errors':True,'human_labels_available':0,
        'private_review_csv':'data_pipeline/private/agentic/human_quality_review.csv',
        'private_review_manifest':'data_pipeline/private/agentic/human_quality_review.json',
        'review_set_sha256':hash_json({k:[r['sample_id'] for r in v] for k,v in sets.items()}),
        'training_approved':0,'model_calls':0,
        'targets_not_results':{'label_agreement':.9,'error_detection_recall':.9,'false_acceptance_rate':.05}}
    (ROOT/'data_pipeline/results/human_quality_review_preparation.json').write_text(json.dumps(public,indent=2),encoding='utf-8')
    print(json.dumps(public,indent=2))


if __name__=='__main__':main()
