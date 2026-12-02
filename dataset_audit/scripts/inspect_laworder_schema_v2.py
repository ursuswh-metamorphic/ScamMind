from common import ROOT,dump,norm,sha
import zipfile,json,gc
from csid_lineage_v2 import missing
z=zipfile.ZipFile(ROOT/'raw'/'DS01_source'/'LawAndOrder_Dataset.zip');rows=[]
for p in z.namelist():
 if not p.endswith('.json') or not any(x in p for x in ['Scenario Completion/','Intention Interpretation/','Scenario Detection/']):continue
 d=json.loads(z.read(p));vs=list(d.values()) if isinstance(d,dict) else d
 row={'path':p,'records':len(vs),'field_names':sorted(set(k for r in vs for k in r)),'types_first':{k:type(v).__name__ for k,v in vs[0].items()},'nonempty_file':sum(not missing(r.get('file')) for r in vs),'nonempty_case':sum(not missing(r.get('case')) for r in vs),'unique_file_ids':len(set(str(r.get('file')) for r in vs if not missing(r.get('file')))),'unique_case_ids':len(set(str(r.get('case')) for r in vs if not missing(r.get('case'))))}
 rows.append(row);print(row,flush=True);del d,vs;gc.collect()
dump('results/laworder_schema_v2.json',rows)
