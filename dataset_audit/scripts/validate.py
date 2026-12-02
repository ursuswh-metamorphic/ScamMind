from common import *
import ast
def main():
 for p in (ROOT/'scripts').glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
 required=['README.md','configs/audit_config.yaml','manifests/dataset_inventory.json','manifests/source_lineage.json','manifests/checksums.csv','manifests/license_manifest.csv']
 required += ['results/'+n+'.csv' for n in ['dataset_statistics','schema_mapping','task_compatibility','quality_scores','duplicate_analysis','leakage_analysis','dataset_scores','stage_suitability','final_selection']]
 required += ['figures/'+n+'.png' for n in ['dataset_volume','class_distribution','conversation_length','annotation_completeness','task_compatibility_heatmap','duplicate_heatmap','dataset_quality_ranking','stage_suitability_heatmap']]
 required += ['reports/'+n+'.md' for n in ['DATASET_AUDIT_REPORT','SCHEMA_ANALYSIS','DATA_QUALITY_REPORT','LICENSE_AND_PRIVACY','FINAL_DATASET_SELECTION']]
 for rel in required:assert (ROOT/rel).is_file() and (ROOT/rel).stat().st_size>0,rel
 st=list(csv.DictReader((ROOT/'results/dataset_statistics.csv').open(encoding='utf-8-sig')))
 for r in st:
  assert int(r['scam'])+int(r['non_scam'])+int(r['unknown'])==int(r['records']),r['component']
  assert int(r['complete_csid_shape_records'])<=int(r['records'])
 csid={r['component']:int(r['records']) for r in st if r['dataset']=='DS01'}
 assert csid=={'task_SA_train.json':18169,'task_SA_dev.json':2271,'task_SA_test.json':2272},csid
 assert hashlib.sha256((ROOT.parent/'CSID.zip').read_bytes()).hexdigest()=='8c7972579723767ac79e3fd0b0b42c62ba35d3272f961edf41af7f4b97053d62'
 samples=list(csv.DictReader((ROOT/'results/sample_manifest.csv').open(encoding='utf-8-sig')))
 assert all(v<=200 for v in Counter(r['dataset'] for r in samples).values())
 final=(ROOT/'reports/FINAL_DATASET_SELECTION.md').read_text('utf-8')
 assert all(f'Table {i}' in final for i in range(1,7))
 assert 'Minimum viable' in final and 'Recommended' in final and 'Extended' in final
 print('PASS: required artifacts, syntax, class totals, CSID split counts/hash, sample caps, six final tables and three plans')
 dump('results/validation.json',{'status':'PASS','checks':'artifact completeness, script syntax, exact class arithmetic, CSID split counts/hash, seeded sample cap, final table/plan coverage','limitations':'Does not verify labels, expert scores, licenses or independent conversations'})
if __name__=='__main__':main()
