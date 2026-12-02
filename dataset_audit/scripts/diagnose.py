from acquire import ROOT
import json,csv,collections,zipfile,sys
sys.path.insert(0,str(ROOT/'.deps'))
def cats(rows,keys):
 for k in keys:
  vals=collections.Counter(str(r.get(k)) for r in rows);print(k,vals.most_common(25))
z=zipfile.ZipFile(ROOT.parent/'CSID.zip')
for n in z.namelist():
 d=json.loads(z.read(n));print(n,len(d));cats([r['output'] for r in d.values()],['label']);cats(list(d.values()),['vishing','source']);print('outputkeys',collections.Counter(tuple(sorted(r['output'])) for r in d.values()))
for k,pat in [('DT02','*.json'),('DT03','*.csv')]:
 for p in (ROOT/'raw'/k).glob(pat):
  if p.name.startswith('_'):continue
  rows=json.loads(p.read_text('utf-8')) if p.suffix=='.json' else list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
  print(k,p.name,len(rows));cats(rows,['label','Label','type','Variant']);print('lengths',[(x,len(str(rows[0].get(x,'')))) for x in rows[0]])
for k,pattern in [('DT01','Data Generate_subset_200/conv*.json'),('DS02_repo','examples/source_conversations/*/*.json')]:
 rows=[json.loads(p.read_text('utf-8')) for p in (ROOT/'raw'/k).glob(pattern)];print(k,len(rows));cats(rows,['outcome','final_verdict']);print('roles',collections.Counter(t.get('role',t.get('speaker')) for r in rows for t in r.get('history',r.get('transcript',[]))))
import pyarrow.parquet as pq
for p in (ROOT/'raw'/'DB04'/'data').rglob('*.parquet'):
 rows=pq.read_table(p).to_pylist();print(p.name,len(rows));print(rows[0].keys());cats(rows,['decision_class','should_trigger_scam_defense','source_pool','language']);print('messages-type',type(rows[0]['messages']).__name__)
