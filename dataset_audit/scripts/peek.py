from acquire import ROOT
import json,zipfile,collections
def shape(v,depth=0):
 if depth>3:return type(v).__name__
 if isinstance(v,dict):return {k:shape(x,depth+1) for k,x in list(v.items())[:30]}
 if isinstance(v,list):return {'list_len':len(v),'first':shape(v[0],depth+1) if v else None}
 return type(v).__name__
z=zipfile.ZipFile(ROOT.parent/'CSID.zip')
for name in z.namelist():
 d=json.loads(z.read(name));print(name,shape(d));
 if isinstance(d,dict):print('keys',list(d)[:4])
for k in ['DB03','DT01','DT02','DT03','DS02_repo']:
 seen=set()
 for p in (ROOT/'raw'/k).rglob('*'):
  if p.suffix not in ['.json','.csv'] or p.name.startswith('_') or 'manifest' in p.name:continue
  group=str(p.parent.relative_to(ROOT/'raw'/k))
  if k=='DT01' and group=='Data Generate_subset_200' and group in seen:continue
  if k=='DS02_repo' and group in seen:continue
  seen.add(group)
  try:
   if p.suffix=='.json':d=json.loads(p.read_text('utf-8-sig'));print(k,str(p.relative_to(ROOT/'raw'/k)),shape(d))
   else:
    import csv
    with p.open(encoding='utf-8-sig',newline='') as f:r=csv.DictReader(f);print(k,p.name,r.fieldnames,shape(next(r)))
  except Exception as e:print('INVALID',k,p.name,str(e)[:80])
