from common import *
NAMES={'DS01':'CSID','DS02':'ICFD-31k','DB01':'CSID-VN (planned)','DB02':'ICFD-VN (planned)','DB03':'Vietnamese Scam Scenario','DB04':'shaw/scambench-training','DT01':'ViScamDial','DT02':'adamtc/scam_dialogues','DT03':'PhoFraudDetect','REF01':'Shouninger/ScamBench'}
COMP={'DS01':('DERIVABLE','DIRECT','DIRECT'),'DS02':('UNVERIFIED','UNVERIFIED','UNVERIFIED'),'DB01':('UNVERIFIED',)*3,'DB02':('UNVERIFIED',)*3,'DB03':('PARTIAL','PARTIAL','PARTIAL'),'DB04':('NEEDS_ANNOTATION','UNAVAILABLE','PARTIAL'),'DT01':('DERIVABLE','DERIVABLE','PARTIAL'),'DT02':('DIRECT','PARTIAL','PARTIAL'),'DT03':('DERIVABLE','PARTIAL','NEEDS_ANNOTATION'),'REF01':('UNVERIFIED',)*3}
STAGES={'DS01':(5,4,1,2),'DS02':(3,3,1,1),'DB01':(1,5,3,0),'DB02':(1,3,2,0),'DB03':(1,3,2,0),'DB04':(1,1,1,0),'DT01':(1,2,3,1),'DT02':(1,2,3,1),'DT03':(1,1,2,0),'REF01':(0,0,0,2)}
DECISIONS={'DS01':'QUARANTINE','DS02':'QUARANTINE','DB01':'QUARANTINE','DB02':'QUARANTINE','DB03':'QUARANTINE','DB04':'REJECTED','DT01':'QUARANTINE','DT02':'PARTIAL_TASK','DT03':'QUARANTINE','REF01':'REFERENCE_ONLY'}
REASONS={'DS01':'Conditional CORE Stage 1; unresolved dataset license, archive provenance and original-call split grouping','DS02':'Full release gated; 20 public examples only; defensive-use restrictions; no automatic gate acceptance','DB01':'Not created; prioritize after CSID rights and source grouping resolved','DB02':'Not created; defer until ICFD access and incremental value proven','DB03':'Exact shared source files with DT01; upstream and translation rights unresolved; no independent test','DB04':'Defense-action/agent-safety task mismatch; response_text is defensive agent response, not scammer next utterance','DT01':'Anonymous peer-review-only release; public subset is not full corpus; plans not grounded prefix rationales','DT02':'Conditional detection and full-dialogue explanation only; 3840 synthetic records, prefix rationale and caller role need review','DT03':'No dataset license; expansion/augmentation reuse source families; source and derived indices have different namespaces','REF01':'Gated CC-BY-NC; annotation reference only, not independent Vietnamese test'}
def run(stats,rs):
 compat=[];scores=[];stage=[];selection=[];licenses=[]
 for k,name in NAMES.items():
  items=[x for x in rs if x['dataset']==k];n=len(items)
  # DT01 core subset is distinguished from all borrowed/translated artifacts.
  core=[x for x in items if x['component'].startswith('Data Generate_subset_200/')] if k=='DT01' else items
  full=sum(x['complete_csid_shape_records'] for x in stats if x['dataset']==k)
  comp=COMP[k];compat.append({'dataset':k,'name':name,'detection':comp[0],'next_utterance':comp[1],'rationale':comp[2],'complete_source_shape_records':full,'human_verified_full_samples':'UNVERIFIED','evidence':'results/dataset_statistics.csv + reports/SCHEMA_ANALYSIS.md','scope':'Full release UNVERIFIED; examples separate' if k=='DS02' else 'DT01 core only; borrowed components separate' if k=='DT01' else 'local files'})
  licensegate='FAIL' if k=='DT01' else 'PASS_DECLARED_APACHE_NOT_CHAIN_VERIFIED' if k=='DT02' else 'UNRESOLVED'
  if k in ['DS02','REF01']:licensegate='UNRESOLVED_ACCESS_AND_USE_SCOPE'
  # Bounds are conservative evidence bounds, not empirical performance or an artificial ranking.
  taskpoints={'DIRECT':(.75,1),'DERIVABLE':(.6,.9),'PARTIAL':(0,.5),'NEEDS_ANNOTATION':(0,0),'UNAVAILABLE':(0,0),'UNVERIFIED':(0,1)}
  low=sum(w*taskpoints[c][0] for w,c in zip([8,9,8],comp));high=sum(w*taskpoints[c][1] for w,c in zip([8,9,8],comp))
  if not core:low=0;high=25
  scores.append({'dataset':k,'technical_score':'N/A','evidence_bound_100':f'{low:.1f}-{high+75:.1f}','task_compatibility_lower_25':round(low,2),'task_compatibility_upper_25':round(high,2),'annotation_quality_20':'N/A','structure_15':'N/A','target_relevance_15':'N/A','diversity_10':'N/A','usable_volume_5':'N/A','provenance_5':'N/A','preprocessing_5':'N/A','method':'Status multipliers DIRECT .75..1, DERIVABLE .6...9, PARTIAL 0...5; other unmeasured criteria 0..weight. Not a point estimate.','evidence':REASONS[k]})
  stage.append({'dataset':k,**dict(zip(['source_suitability','bridge_suitability','target_suitability','evaluation_suitability'],STAGES[k])),'scale':'0-5 PRELIMINARY_EDITORIAL; conditional on gates','evidence':REASONS[k]})
  selection.append({'dataset':k,'name':name,'decision':DECISIONS[k],'license_gate':'FAIL' if k=='DT01' else 'UNRESOLVED','license_gate_detail':licensegate,'availability_gate':'FAIL' if k in ['DB01','DB02'] else 'UNRESOLVED' if k in ['DS02','REF01'] else 'PASS','ground_truth_gate':'UNRESOLVED','leakage_gate':'UNRESOLVED','privacy_gate':'UNRESOLVED','provenance_gate':'UNRESOLVED','task_gate':'FAIL' if k=='DB04' else 'UNRESOLVED' if k!='DS01' else 'PASS','task_gate_detail':'PASS structural only; not semantic verification' if k=='DS01' else REASONS[k],'approved_training_samples':0,'conditional_role':REASONS[k]})
  meta=read(ROOT/'raw'/k/'_metadata.json') if (ROOT/'raw'/k/'_metadata.json').exists() else {}
  declared=meta.get('metadata',{}).get('cardData',{}).get('license','NO_DATASET_LICENSE_FOUND')
  licenses.append({'dataset':k,'declared_license':declared,'internal_research':'REVIEW_ONLY' if k=='DT01' else 'DEFENSIVE_RESEARCH_ONLY' if k=='DS02' else 'ALLOWED_BY_DECLARED_LICENSE_PENDING_LINEAGE' if k=='DT02' else 'UNRESOLVED','hackathon_prototype':'NOT_GRANTED' if k=='DT01' else 'UNRESOLVED','public_model_release':'UNRESOLVED','commercial_deployment':'WRITTEN_PERMISSION_REQUIRED' if k=='DS02' else 'NOT_GRANTED' if k in ['DT01','REF01'] else 'UNRESOLVED','redistribution':'NOT_GRANTED' if k=='DT01' else 'UNRESOLVED','derivatives':'UNRESOLVED','training_permission':'NOT_GRANTED' if k=='DT01' else 'UNRESOLVED','attribution':'ICFD paper/repository citation' if k=='DS02' else 'Retain license/attribution where applicable','evidence':REASONS[k]})
 lp=ROOT/'results/leakage_analysis.csv'
 if lp.exists():
  affected={r['dataset'] for r in csv.DictReader(lp.open(encoding='utf-8-sig'))}
  for row in selection:
   if row['dataset'] in affected:row['leakage_gate']='FAIL';row['conditional_role']+='; observed cross-split exact text collisions: quarantine current splits and regroup source families'
 table('results/task_compatibility.csv',compat);table('results/dataset_scores.csv',scores);table('results/stage_suitability.csv',stage);table('results/final_selection.csv',selection);table('manifests/license_manifest.csv',licenses)
if __name__=='__main__':
 raise SystemExit('Run run_audit.py to score measured source data')
