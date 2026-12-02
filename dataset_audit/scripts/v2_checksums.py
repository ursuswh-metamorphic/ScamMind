from common import *
files=[]
for base in [ROOT/'raw'/'DS01_source',ROOT/'raw'/'papers']:
    for p in sorted(base.rglob('*')):
        if not p.is_file():continue
        h=hashlib.sha256()
        with p.open('rb') as f:
            for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
        files.append({'path':p.relative_to(ROOT).as_posix(),'bytes':p.stat().st_size,'sha256':h.hexdigest()})
table('manifests/v2_acquisition_checksums.csv',files)
print('V2 source acquisition checksums',len(files))
