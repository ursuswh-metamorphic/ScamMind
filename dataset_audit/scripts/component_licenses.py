from acquire import *
from common import table,dump
def main():
 repos=['ConvLab/dailydialog','BothBosu/multi-agent-scam-conversation','JimmyMa99/TeleAntiFraud']
 rows=[]
 for repo in repos:
  dest=ROOT/'raw'/'upstream_metadata'/repo.replace('/','__')
  try:
   meta=json.loads(fetch('https://huggingface.co/api/datasets/'+repo));rev=meta['sha'];save(dest/'metadata.json',json.dumps(meta,ensure_ascii=False,indent=2).encode('utf-8'))
   for f in meta.get('siblings',[]):
    p=f['rfilename']
    if 'readme' in p.lower() or 'license' in p.lower():
     try:save(dest/p,fetch(f'https://huggingface.co/datasets/{repo}/resolve/{rev}/{urllib.parse.quote(p)}'))
     except Exception:pass
   rows.append({'component':repo,'revision':rev,'declared_license':json.dumps(meta.get('cardData',{}).get('license')),'source_url':'https://huggingface.co/datasets/'+repo,'copied_version_identity':'UNVERIFIED','translation_rights':'UNRESOLVED','local_license':'UNRESOLVED','commercial':'NC_RESTRICTION' if repo=='ConvLab/dailydialog' else 'UNRESOLVED','note':'Upstream public-release terms do not establish identity/rights of copied translated snapshot'})
  except Exception as e:rows.append({'component':repo,'error':str(e),'status':'UNVERIFIED'})
 table('manifests/component_license_manifest.csv',rows)
 print(json.dumps(rows,ensure_ascii=False))
if __name__=='__main__':main()
