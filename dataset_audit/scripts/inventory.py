from common import *
def run():
 files=[];inv=[]
 for p in sorted((ROOT/'raw').rglob('*')):
  if not p.is_file():continue
  h=hashlib.sha256()
  with p.open('rb') as f:
   for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
  files.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':h.hexdigest(),'format':p.suffix})
 p=ROOT.parent/'CSID.zip';files.append({'path':'../CSID.zip','bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest(),'format':'.zip'})
 table('manifests/checksums.csv',files)
 for k in ['DS01','DS02','DB01','DB02','DB03','DB04','DT01','DT02','DT03','REF01']:
  p=ROOT/'raw'/k/'_metadata.json';m=read(p) if p.exists() else {}
  inv.append({'dataset_id':k,'source':m.get('repo'),'revision':m.get('revision'),'version':'revision-pinned; local CSID version unknown' if k=='DS01' else 'revision-pinned' if m else 'NOT_CREATED','access':'LOCAL_ZIP_VERIFIED' if k=='DS01' else 'GATED_UNVERIFIED' if k in ['DS02','REF01'] else 'PLANNED_NOT_CREATED' if k in ['DB01','DB02'] else 'PUBLIC_AUDIT_ONLY','files':[x for x in files if x['path'].startswith('raw/'+k+'/')],'license':m.get('metadata',{}).get('cardData',{}).get('license',m.get('metadata',{}).get('license'))})
 for row in inv:
  k=row['dataset_id']; row['official_source_url']=('https://github.com/' if k in ['DS01','DB03','DT01','DT03'] else 'https://huggingface.co/datasets/')+str(row['source']) if row['source'] else None
  row['paper_url']={'DS01':'https://aclanthology.org/2026.eacl-industry.2/','DS02':'https://ijcai.org/proceedings/2026/786'}.get(k)
  row['language']={'DS01':'ko','DS02':'en/Hinglish','DB01':'vi planned','DB02':'vi planned','DB03':'vi/en/zh source variants','DB04':'14 languages','DT01':'vi plus source variants','DT02':'vi','DT03':'vi','REF01':'en'}[k]
  row['country_domain']={'DS01':'Korea; phone scams plus legitimate calls','DS02':'India; synthetic finance and services','DB01':'Vietnam planned','DB02':'Vietnam planned','DB03':'China/international translated and localized; Vietnam scenarios','DB04':'Global; agent safety / defense actions','DT01':'Vietnam synthetic + borrowed translations + claimed real sample','DT02':'Vietnamese language; foreign-context synthetic dialogues','DT03':'Vietnamese fraud scenarios + expansion','REF01':'English scam messages'}[k]
  row['origin']={'DS01':'Real source transcripts reported by paper; prefix labels/rationales source-provided; ZIP provenance unverified','DS02':'Synthetic source and annotations; 20 public example sources audited separately','DB01':'Not created','DB02':'Not created','DB03':'Translated/localized + synthetic + original upstream data','DB04':'Mixed source/augmented/synthetic; reasoning source field','DT01':'200 synthetic + 63 claimed real + borrowed translated/localized components','DT02':'Synthetic per card; annotation method unknown','DT03':'Original provenance unclear; open-weight Llama expansion via API; augmentation code','REF01':'Real messages + human/LLM-assisted annotations per card; raw gated'}[k]
  if k=='DS01':row['archive_revision']='UNKNOWN';row['repository_revision_scope']='Referenced policingai repository only; not a verified CSID ZIP release'
 dump('manifests/dataset_inventory.json',inv)
 # Git blob equality is exact lineage evidence independent of language similarity.
 trees={}
 for k in ['DB03','DT01']:
  trees[k]={x['path'].replace('Translation&Localization/',''):x for x in read(ROOT/'raw'/k/'_metadata.json')['files']}
 shared=[{'left':'DB03:'+p,'right':'DT01:Translation&Localization/'+p,'git_blob_sha':x['sha'],'relation':'identical_blob'} for p,x in trees['DB03'].items() if p in trees['DT01'] and x.get('sha')==trees['DT01'][p].get('sha')]
 dump('manifests/source_lineage.json',{'verified_identical_files':shared,'rules':['CSID conv_N is record ID, not verified original call ID','PhoFraudDetect: Original_Index links expansion; aug rows may be corrupted','Translate/localize group by corpus + source id, never id alone','DB04 source_dataset is lineage metadata, not proof of unchanged source record'],'unverified':['CSID original calls across splits','DS02 full release prefixes across splits','DB04 component-source record links','cross-language semantic matches without shared source id']})
if __name__=='__main__':run()
