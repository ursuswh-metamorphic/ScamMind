"""Compute quality only from real completed adjudications, never AI substitutes."""
import csv
import json
import math
import sqlite3
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))


def ratio(a,b):return a/b if b else None


def confusion(truth,prediction):
    tp=sum(t and p for t,p in zip(truth,prediction));fp=sum(not t and p for t,p in zip(truth,prediction))
    fn=sum(t and not p for t,p in zip(truth,prediction));tn=sum(not t and not p for t,p in zip(truth,prediction))
    precision=ratio(tp,tp+fp);recall=ratio(tp,tp+fn)
    return {'tp':tp,'fp':fp,'fn':fn,'tn':tn,'precision':precision,'recall':recall,
        'f1':(2*precision*recall/(precision+recall) if precision+recall else 0.0) if precision is not None and recall is not None else None,
        'false_acceptance_among_accepted':ratio(fn,fn+tn),'missed_error_rate':ratio(fn,fn+tp),
        'false_rejection_among_correct':ratio(fp,fp+tn)}


def error_score(answers):
    return max([1-answers[k]['score']/2 for k in ['evidence_support','rationale_grounding','early_warning_usefulness']]
        +[answers[k]['noul'] for k in ['unsupported_inference','missing_important_indicators','temporal_leakage','context_contamination']])


def main():
    private=ROOT/'data_pipeline/private/agentic';path=private/'human_quality_review.csv'
    with path.open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    completed=[r for r in rows if r['adjudication_status']=='ADJUDICATED']
    for r in completed:
        if r['reviewer_id']!='adjudicator' or r['human_label'] not in ['scam','non_scam','insufficient_evidence'] or r['human_annotation_error'].lower() not in ['true','false']:
            raise ValueError('Completed rows require actual authorized human adjudication and error judgment')
    split={k:[r for r in completed if r['partition']==k] for k in ['calibration','evaluation']}
    if {r['family_id'] for r in split['calibration']}&{r['family_id'] for r in split['evaluation']}:raise ValueError('Family leakage')
    result={'status':'PENDING_REAL_HUMAN_ADJUDICATION','completed_human_rows':len(completed),
        'counts':{k:len(v) for k,v in split.items()},'metrics':None,'thresholds_human_calibrated':False,
        'quality_goals_achieved':False,'controlled_corruptions_mixed_with_natural_errors':False,
        'limits':'CSV completion is a real human workflow; this script never fills answers. Require >=20 calibration and >=20 evaluation judgments with both errors and non-errors before calibration. AI agreement is not human accuracy.'}
    if all(len(split[k])>=20 and len({r['human_annotation_error'].lower() for r in split[k]})==2 for k in split):
        latest=json.loads((private/'jev_latest.json').read_text('utf-8'));dbpath=Path(latest['database']).resolve()
        if dbpath!=(private/'checkpoints.sqlite').resolve():raise ValueError('Unexpected decision database')
        with sqlite3.connect(dbpath.as_uri()+'?mode=ro',uri=True) as db:
            outputs={sid:json.loads(encoded) for sid,encoded in db.execute('SELECT sid,result FROM tasks WHERE run=? AND result IS NOT NULL',(latest['run_id'],))}
        cal=split['calibration'];ev=split['evaluation']
        thresholds=sorted({0.0,1.0,*[error_score(outputs[r['sample_id']]['jev']['answers']) for r in cal]})
        candidates=[]
        for t in thresholds:
            m=confusion([r['human_annotation_error'].lower()=='true' for r in cal],
                [error_score(outputs[r['sample_id']]['jev']['answers'])>=t for r in cal])
            candidates.append((t,m))
        qualified=[x for x in candidates if x[1]['recall'] is not None and x[1]['recall']>=.9 and x[1]['false_acceptance_among_accepted'] is not None and x[1]['false_acceptance_among_accepted']<=.05]
        if qualified:
            threshold,calibration=max(qualified,key=lambda x:(x[1]['f1'] or 0,x[0]))
            evaluation=confusion([r['human_annotation_error'].lower()=='true' for r in ev],
                [error_score(outputs[r['sample_id']]['jev']['answers'])>=threshold for r in ev])
            label_agreement=sum(outputs[r['sample_id']]['jev']['answers']['label_correctness']['choice']==r['human_label'] for r in ev)/len(ev)
            result.update(status='MEASURED_HUMAN_EVALUATION_REQUIRES_LEAD_REVIEW',metrics={'label_agreement':label_agreement,
                'calibration':calibration,'evaluation':evaluation},candidate_error_threshold=threshold,
                thresholds_fit_on='calibration_only',evaluation_used_for_threshold_selection=False)
            # Never silently activate thresholds in the runtime from a CSV alone.
    (ROOT/'data_pipeline/results/human_quality_metrics.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    print(json.dumps(result,indent=2))
    return result


if __name__=='__main__':main()
