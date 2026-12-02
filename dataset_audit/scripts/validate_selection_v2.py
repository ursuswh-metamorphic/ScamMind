"""Validate proposal against prior measured leakage edges and immutable source data."""
from common import *
import ast
def main():
    required=['reports/ICFD_FULL_AUDIT.md','reports/CSID_LEAKAGE_REMEDIATION.md','reports/BRIDGE_DATASET_DECISION.md','reports/FINAL_DATASET_SELECTION_V2.md','manifests/csid_conversation_groups.json','manifests/selected_dataset_manifest.json','results/strict_csid_compatibility.csv','results/final_training_recipe.csv','results/dataset_selection_decisions.csv']
    for name in required:assert (ROOT/name).is_file() and (ROOT/name).stat().st_size,name
    for p in (ROOT/'scripts').glob('*.py'):ast.parse(p.read_text('utf-8'),filename=str(p))
    m=read(ROOT/'manifests/csid_conversation_groups.json');groups=m['families'];refs={};files=defaultdict(set);caseparts=defaultdict(set)
    for g in groups:
        assert g['records']==len(g['record_refs'])
        assert sum(g['labels'].values())==g['records']
        if not g['source_file_hash_ids']:assert g['proposed_split']=='quarantine'
        for ref in g['record_refs']:
            assert ref not in refs;refs[ref]=(g['family_id'],g['proposed_split'])
        for f in g['source_file_hash_ids']:files[f].add(g['proposed_split'])
        for c in g['source_case_hash_ids']:caseparts[c].add(g['proposed_split'])
    assert len(refs)==22712
    assert all(len(s)==1 for s in files.values())
    prefix=list(csv.DictReader((ROOT/'results/prefix_leakage_candidates.csv').open(encoding='utf-8-sig')))
    assert len(prefix)==12046
    for row in prefix:assert refs[row['left']][0]==refs[row['right']][0],row
    # Recheck normalized hash families from V1 independently of V2 grouping implementation.
    old=read(ROOT/'manifests/record_disposition.json');checked_hash_groups=0
    for g in old['exact_normalized_groups']:
        cs=[ref for ref in g['records'] if ref.startswith('DS01:')]
        if len(cs)>1:
            assert len({refs[ref][0] for ref in cs})==1;checked_hash_groups+=1
    assert hashlib.sha256((ROOT.parent/'CSID.zip').read_bytes()).hexdigest()==m['summary']['raw_sha256']
    decisions=list(csv.DictReader((ROOT/'results/dataset_selection_decisions.csv').open(encoding='utf-8-sig')))
    assert {r['dataset'] for r in decisions}=={'DS01','DS02','DB01','DB02','DB03','DB04','DT01','DT02','DT03','REF01'}
    assert all(r['compatibility_group'] in 'ABCDE' for r in decisions)
    assert all(r['training_approval'] in ['APPROVED','BLOCKED','PENDING_VERIFICATION'] for r in decisions)
    assert all(int(r['approved_full_task_samples'])==0 for r in decisions)
    sel=read(ROOT/'manifests/selected_dataset_manifest.json')
    assert sel['current_approved_full_task_samples']==0 and not sel['dataset_selection_complete']
    assert sel['task_contract']['scam_output_fields']==['label','next_utterance','rationale']
    assert sel['task_contract']['non_scam_output_fields']==['label']
    assert not any(sel[k] for k in ['training_authorized','normalization_performed','translation_performed','ground_truth_generated'])
    assert read(ROOT/'results/bridge_lineage_v2_summary.json')['independent_incremental_families_from_mirrored_DT01_components']==0
    # Block accidental export of conversation text or credentials from new safe manifests.
    forbidden={'conversation','rationale','next_utterance','text','dialogue','token','access_token','api_key','authorization','password'}
    def check(value):
        if isinstance(value,dict):
            for k,v in value.items():assert k.casefold() not in forbidden,k;check(v)
        elif isinstance(value,list):
            for v in value:check(v)
    for path in ['manifests/csid_conversation_groups.json','manifests/bridge_source_families_v2.json','results/icfd_access_v2.json']:check(read(ROOT/path))
    result={'status':'PASS','covered_csid_records':len(refs),'family_count':len(groups),'prior_prefix_pairs_same_family_verified':len(prefix),'prior_normalized_duplicate_groups_same_family_verified':checked_hash_groups,'source_file_ids_split_disjoint_verified':len(files),'source_case_ids_cross_partition_candidates':sum(len(v)>1 for v in caseparts.values()),'raw_csid_hash_unchanged':True,'required_v2_artifacts':len(required),'strict_decisions':len(decisions),'approved_training_samples':0,'scope':'Known evidence invariants only; not complete semantic independence, license approval or full ICFD audit'}
    dump('results/selection_v2_validation.json',result);print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
