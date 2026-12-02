import json,sqlite3
from collections import defaultdict
from data_pipeline.config import ROOT,load
from data_pipeline.annotation.review_queue import agreement
def analyze(config_path=None):
    cfg=load(config_path);path=ROOT/cfg['private_dir']/'annotations.sqlite';items=defaultdict(list);adjudications=0
    if path.exists():
        with sqlite3.connect(path) as db:
            for kind,payload in db.execute('SELECT kind,payload FROM reviews'):
                a=json.loads(payload)
                if kind=='rationale_review':items[a['sample_id']].append(a)
                elif kind=='adjudication':adjudications+=1
    pairs=[tuple(sorted(v,key=lambda a:a['reviewer'])[:2]) for v in items.values() if len(v)>=2 and len({a.get('observation_hash') for a in v})==1]
    out=agreement(pairs,cfg['quality_gates']['review_criteria']);out['review_count']=sum(len(v) for v in items.values());out['adjudications']=adjudications;out['disagreement_sample_ids']=[x['sample_id'] for x,y in pairs if x['label']!=y['label'] or x['criteria']!=y['criteria']]
    path=ROOT/'data_pipeline/results/annotation_agreement.json';path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(out,indent=2),encoding='utf-8');return out
if __name__=='__main__':print(json.dumps(analyze(),indent=2))
