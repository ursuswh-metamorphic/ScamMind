from acquire import *
from common import table
import re
def one(repo):
 try:
  m=json.loads(fetch('https://huggingface.co/api/datasets/'+repo));dest=ROOT/'raw'/'DB04_component_metadata'/repo.replace('/','__')
  save(dest/'metadata.json',json.dumps(m,ensure_ascii=False).encode('utf-8'))
  return {'component':repo,'revision':m.get('sha'),'declared_license':json.dumps(m.get('cardData',{}).get('license')),'access':'GATED' if m.get('gated') else 'PUBLIC_METADATA','status':'DECLARED_ONLY; copied lineage/derivative rights UNRESOLVED','source_url':'https://huggingface.co/datasets/'+repo}
 except Exception as e:return {'component':repo,'status':'UNVERIFIED','access':str(e),'source_url':'https://huggingface.co/datasets/'+repo}
text=(ROOT/'raw'/'DB04'/'README.md').read_text('utf-8');section=text.split('### HuggingFace Source Datasets')[1].split('###')[0]
repos=sorted(set(re.findall(r'`([\w.-]+/[\w.-]+)`',section)))
with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:rows=list(pool.map(one,repos))
table('manifests/scambench_component_licenses.csv',rows)
print('Component metadata checked',len(rows),'unverified',sum(r['status']=='UNVERIFIED' for r in rows))
