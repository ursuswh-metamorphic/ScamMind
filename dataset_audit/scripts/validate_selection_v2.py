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
    fullchecks={}
    if (ROOT/'results/icfd_full_profile_v2.json').exists():
        import sqlite3,random
        p=read(ROOT/'results/icfd_full_profile_v2.json');access=read(ROOT/'results/icfd_access_v2.json')
        assert access['authentication']=='LOGGED_IN' and access['release_summary_access']=='GRANTED'
        assert p['source_total']==sum(p['source_counts'].values())==31000
        assert p['streaming_total']==sum(p['streaming_counts'].values())==1111071
        assert p['source_counts_match_release_summary'] and p['streaming_counts_match_release_summary']
        hashes=list(csv.DictReader((ROOT/'manifests/icfd_full_checksums_v2.csv').open(encoding='utf-8-sig')))
        assert len(hashes)==83 and all(r['manifest_hash_match']=='True' and r['manifest_bytes_match']=='True' for r in hashes)
        splitcandidates=list(csv.DictReader((ROOT/'results/icfd_task_candidates_by_split_v2.csv').open(encoding='utf-8-sig')))
        assert sum(int(r['strict_positive_unique_prefixes']) for r in splitcandidates)==p['candidates']['strict_positive_distinct_observed_prefixes']
        assert sum(int(r['benign_negative_unique_prefixes']) for r in splitcandidates)==p['candidates']['benign_negative_distinct_prefixes']
        assert sum(p['rationale_skeleton_counts'].values())==p['streaming_total']
        assert sel['full_icfd_audit_complete'] and sel['technical_selection_locked']
        assert next(r for r in decisions if r['dataset']=='DS02')['compatibility_group']=='C'
        db=sqlite3.connect(ROOT/'private/icfd_full_audit_v2.sqlite')
        uids=[r[0] for r in db.execute('SELECT DISTINCT uid FROM chunks WHERE strict_positive=1 ORDER BY uid')];rng=random.Random(42);rng.shuffle(uids);checked=0
        for uid in uids[:200]:
            n,targethash,label,source_label,prefixok=db.execute('SELECT nturns,target_hash,label,source_label,prefix_ok FROM chunks WHERE uid=? AND strict_positive=1 LIMIT 1',(uid,)).fetchone()
            source=json.loads(zlib.decompress(db.execute('SELECT payload FROM src WHERE uid=?',(uid,)).fetchone()[0]))
            assert source['ordered'] and source['transcript'][n]['speaker']=='Agent'
            assert sha(norm(source['transcript'][n]['text']))==targethash
            assert label==source_label=='YES' and prefixok==1;checked+=1
        db.close();fullchecks={'icfd_full_source_records':p['source_total'],'icfd_full_streaming_chunks':p['streaming_total'],'icfd_shards_hash_verified':83,'independent_candidate_role_target_checks':checked,'icfd_exact_cross_split_identity_matches':p['leakage']['conversation_uid_cross_chunk_splits'],'limits':'Role/target identity checks are not expert rationale/label validation'}
    # Block accidental export of conversation text or credentials from new safe manifests.
    forbidden={'conversation','rationale','next_utterance','text','dialogue','token','access_token','api_key','authorization','password'}
    def check(value):
        if isinstance(value,dict):
            for k,v in value.items():assert k.casefold() not in forbidden,k;check(v)
        elif isinstance(value,list):
            for v in value:check(v)
    for path in ['manifests/csid_conversation_groups.json','manifests/bridge_source_families_v2.json','results/icfd_access_v2.json']:check(read(ROOT/path))
    result={'status':'PASS','covered_csid_records':len(refs),'family_count':len(groups),'prior_prefix_pairs_same_family_verified':len(prefix),'prior_normalized_duplicate_groups_same_family_verified':checked_hash_groups,'source_file_ids_split_disjoint_verified':len(files),'source_case_ids_cross_partition_candidates':sum(len(v)>1 for v in caseparts.values()),'raw_csid_hash_unchanged':True,'required_v2_artifacts':len(required),'strict_decisions':len(decisions),'approved_training_samples':0,'scope':'Known evidence invariants only; not complete semantic independence, license approval or full ICFD audit'}
    result.update(fullchecks)
    if fullchecks:result['scope']='Full ICFD file/hash/count audit plus known CSID grouping invariants; not expert semantic grounding, license approval or complete cross-lingual independence'
    dump('results/selection_v2_validation.json',result);print(json.dumps(result,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
