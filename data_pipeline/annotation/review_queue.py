import re,random
from collections import defaultdict
from data_pipeline.quality.validators import review_allowed
def redact(text):
    text=re.sub(r'https?://\S+','[URL]',text)
    text=re.sub(r'[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}','[EMAIL]',text)
    text=re.sub(r'(?<!\w)\+?\d(?:[\d\s().-]{5,}\d)(?!\w)','[NUMBER]',text)
    # Best effort only; names/addresses require a human redaction check before labeling.
    return text
def pilot(records,config):
    rng=random.Random(config['seed']);buckets=defaultdict(list)
    for r in records:
        if review_allowed(r,config) and r['split']=='train' and r['conversation']:buckets[r['source_dataset']].append(r)
    selected=[]
    for source,rs in sorted(buckets.items()):
        rng.shuffle(rs);families=set();count=0
        for r in rs:
            if r['family_id'] in families:continue
            families.add(r['family_id']);selected.append({'sample_id':r['sample_id'],'source':source,'double_annotation':count<int(config['sampling']['pilot_per_source']*config['sampling']['double_annotation_fraction']),'redaction_review_required':True});count+=1
            if count>=config['sampling']['pilot_per_source']:break
    return selected
def agreement(pairs,criteria):
    from collections import Counter
    if not pairs:return {'n':0,'cohens_kappa':None,'criterion_agreement':{c:None for c in criteria},'status':'NO_HUMAN_ANNOTATIONS'}
    a=Counter(x[0]['label'] for x in pairs);b=Counter(x[1]['label'] for x in pairs);n=len(pairs);po=sum(x['label']==y['label'] for x,y in pairs)/n;pe=sum(a[k]*b[k] for k in a.keys()|b.keys())/n**2
    rates={}
    for c in criteria:
        known=[(x['criteria'][c],y['criteria'][c]) for x,y in pairs if c in x['criteria'] and c in y['criteria']]
        rates[c]=sum(x==y for x,y in known)/len(known) if known else None
    return {'n':n,'cohens_kappa':(po-pe)/(1-pe) if pe<1 else None,'criterion_agreement':rates,'status':'OBSERVED_REVIEWER_AGREEMENT_NOT_VALIDITY_PROOF'}
