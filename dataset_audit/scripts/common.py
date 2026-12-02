import pathlib,sys,json,csv,re,hashlib,unicodedata,zipfile,zlib
from collections import Counter,defaultdict
ROOT=pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'.deps'))
def dump(path,data):
 p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
def table(path,rows,fields=None):
 p=ROOT/path;p.parent.mkdir(parents=True,exist_ok=True)
 fields=fields or list(dict.fromkeys(k for r in rows for k in r))
 with p.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)
def sha(s):return hashlib.sha256(s.encode('utf-8')).hexdigest()
def norm(s):return re.sub(r'\s+',' ',unicodedata.normalize('NFKC',s).casefold()).strip()
def textof(r):return zlib.decompress(r['compressed_text']).decode('utf-8') if 'compressed_text' in r else r['text']
def read(p):return json.loads(p.read_text('utf-8-sig'))
def load_units():
 z=zipfile.ZipFile(ROOT.parent/'CSID.zip')
 for n in z.namelist():yield 'DS01',n,[(k,r) for k,r in json.loads(z.read(n)).items()]
 for k in ['DB03','DT01','DT02','DT03','DS02_repo']:
  for p in sorted((ROOT/'raw'/k).rglob('*')):
   rel=p.relative_to(ROOT/'raw'/k).as_posix()
   if p.suffix not in ('.json','.csv') or p.name.startswith('_') or 'manifest' in rel or 'report' in rel:continue
   if k=='DS02_repo' and 'source_conversations/' not in rel:continue
   try:
    if p.suffix=='.csv':rows=list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
    else:
     d=read(p);rows=d if isinstance(d,list) else [d]
    yield k,rel,[(str(i),r) for i,r in enumerate(rows)]
   except (ValueError,UnicodeError) as e:yield k,rel,[]
 import pyarrow.parquet as pq
 for p in sorted((ROOT/'raw'/'DB04'/'data').rglob('*.parquet')):
  offset=0
  for batchno,b in enumerate(pq.ParquetFile(p).iter_batches(batch_size=256)):
   rows=b.to_pylist()
   yield 'DB04',p.relative_to(ROOT/'raw'/'DB04').as_posix()+f'#batch={batchno}',[(str(offset+i),r) for i,r in enumerate(rows)]
   offset+=len(rows)
def mapped(v):
 s=str(v).strip().lower()
 return 'scam' if s in ['1','true','scam','vishing','yes'] else 'non_scam' if s in ['0','false','non_scam','non_vishing','no','legit','harmless','non-scam'] else 'unknown'
def adapt(k,p,idx,r):
 out=r.get('output');out=out if isinstance(out,dict) else {}
 label=mapped(out.get('label',r.get('label',r.get('Label',r.get('labels',r.get('outcome',r.get('final_verdict')))))))
 seq=r.get('history',r.get('transcript',r.get('turns',r.get('dialogue'))))
 if k=='DB04':
  seq=r.get('messages');seq=json.loads(seq) if isinstance(seq,str) else seq
  label='unknown' # defense trigger includes policy violations unrelated to scam
 if isinstance(seq,list):
  turns=[{'role':str(t.get('role',t.get('speaker','unknown'))),'text':str(t.get('text',t.get('content',t.get('utterance',''))))} if isinstance(t,dict) else {'role':'unknown','text':str(t)} for t in seq]
  text='\n'.join(t['role']+': '+t['text'] for t in turns)
 else:
  text=str(r.get('conversation',r.get('dialogue_vietnamese',r.get('dialogue',r.get('Hoi_thoai_mo_rong',r.get('Hội thoại',''))))));turns=[]
  # Explicit boundaries only; no inference of criminal speaker from A/B.
  matches=list(re.finditer(r'(?:^|\n|\s)(A|B|Agent|Customer|Caller|Listener|Người gọi|Khách hàng|Nhân viên|Kẻ lừa đảo|Nạn nhân)\s*:',text,re.I))
  if len(matches)>1:turns=[{'role':m.group(1).casefold(),'text':text[m.end():matches[j+1].start() if j+1<len(matches) else len(text)]} for j,m in enumerate(matches)]
 rationale=out.get('rationale','')
 if k=='DT02':rationale=r.get('output','')
 if k=='DS02_repo':rationale=r.get('final_slow_thinking_rationale','')
 if k=='DB04':rationale=r.get('explanation','')
 if k in ['DB03','DT01'] and 'thinking' in r:rationale=r['thinking']
 next_text=out.get('next_utterance','')
 entityid=r.get('conversation_id',r.get('session_id',r.get('dialogue_id',r.get('_id',r.get('id')))))
 family=p
 if k=='DT03':
  entityid=r.get('Original_Index',idx);family='PhoFraudDetect_original'
 elif k in ['DB03','DT01'] and ('Translation&Localization/' in p or k=='DB03'):
  family=p.replace('Translation&Localization/','').replace('localization/','').replace('translate/','').replace('raw/','').replace('_translate','')
 if k=='DS01':entityid=None # record key is not a verified original-call ID
 pairs=0
 if k=='DT01' and p.startswith('Data Generate_subset_200/') and label=='scam':pairs=sum(t['role']=='caller' for t in turns[1:])
 # Agent is source-defined calling agent; all predictions below remain candidate pairs pending role/prefix annotation validation.
 if k=='DS02_repo' and label=='scam':pairs=sum(t['role']=='Agent' for t in turns[1:])
 return {'dataset':k,'component':p,'record':idx,'record_ref':f'{k}:{p}#{idx}','text':text,'turns':turns,'label':label,'rationale':str(rationale or ''),'next':str(next_text or ''),'candidate_next_pairs':pairs,'entity_id':str(entityid) if entityid is not None else None,'family':family,'scenario':str(r.get('scenario_category',r.get('type',r.get('Loại lừa đảo','')))),'source':str(r.get('source_dataset',r.get('source',family))),'raw':r}
