from acquire import ROOT
import zipfile,json,pathlib,hashlib
p=ROOT.parent/'CSID.zip';z=zipfile.ZipFile(p)
print('CSID sha256',hashlib.sha256(p.read_bytes()).hexdigest())
print('ZIP',[(x.filename,x.file_size) for x in z.infolist()][:50])
for key in ['DS01','DB03','DB04','DT01','DT02','DT03','DS02_repo']:
 p=ROOT/'raw'/key/'_metadata.json'
 if not p.exists():continue
 m=json.loads(p.read_text('utf-8'));print('\n',key,[(x['path'],x.get('size')) for x in m['files']][:300])
 for f in (ROOT/'raw'/key).rglob('*'):
  if f.is_file() and ('readme' in f.name.lower() or 'license' in f.name.lower()):print(f.relative_to(ROOT),f.read_text('utf-8',errors='replace')[:18000])
