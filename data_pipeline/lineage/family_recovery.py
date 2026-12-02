"""Source-record links do not upgrade unresolved original-call identity."""
import json,sys
from collections import defaultdict
from data_pipeline.config import digest,norm
from data_pipeline.lineage.duplicate_checks import grams,jaccard
def recover(root,config,csid_records):
    path=root/config['audit_dir']/'private/csid_source_matches_v2.json';references=defaultdict(set)
    if path.exists():
        for family in json.loads(path.read_text('utf-8')):
            for link in family['matches']:references[link['csid_record']].add(link['source_record_hash_id'])
    edges=[];unresolved=[];benign_refs=0
    for r in csid_records:
        linked=references.get(r['source_reference'],set())
        for source in sorted(linked):edges.append({'left':r['sample_id'],'right':source,'evidence_type':'NORMALIZED_LONG_INPUT_SOURCE_ROW','confidence_tier':'SOURCE_ROW_NOT_CALL','matching_method':'V2_SOURCE_MATCH_REUSE','verification_status':'SOURCE_LINK_ONLY'})
        if r['candidate_label']=='non_scam' and linked:benign_refs+=1
        if r['lineage_confidence']!='SOURCE_LINKED_CONSERVATIVE_FAMILY':unresolved.append(r)
        edges.append({'left':r['sample_id'],'right':r['family_id'],'evidence_type':'INHERITED_V2_CONSERVATIVE_FAMILY','confidence_tier':r['lineage_confidence'],'matching_method':'EXACT_PREFIX_AND_SOURCE_METADATA','verification_status':'PROVISIONAL_ORIGINAL_CALL_IDENTITY'})
    cfg=config['lineage'];sys.path.insert(0,str(root/config['audit_dir']/'scripts'));from local_minhash import MinHash
    # Runtime-configured band count/width; retrieval threshold is not a probability.
    bands=defaultdict(set);width=cfg['lsh_rows'];perms=cfg['minhash_permutations']
    if width<1 or perms<width or perms%width:raise ValueError('MinHash permutations must be divisible by lsh_rows')
    def keys(m):return [(i,m.sig[i:i+width].tobytes()) for i in range(0,perms,width)]
    cache={};near=[];short=0
    # Retrieval uses unresolved/quarantine records only, never held-out test to tune selection.
    for r in sorted(unresolved,key=lambda x:x['sample_id'])[:cfg['max_retrieval_records']]:
        text=norm(' '.join(t['text'] for t in r['conversation']))
        if len(text)<cfg['minimum_chars']:short+=1;continue
        gs=grams(text,cfg['ngram_size']);m=MinHash(cfg['minhash_permutations'],config['seed'])
        for g in sorted(gs):m.update(g.encode('utf-8'))
        retrieved=set()
        for key in keys(m):retrieved.update(bands[key])
        for other in sorted(retrieved):
            old,og=cache[other];score=jaccard(gs,og)
            if score>=cfg['candidate_threshold'] and len(near)<cfg['max_review_edges']:near.append({'left':old['sample_id'],'right':r['sample_id'],'evidence_type':'NEAR_DUPLICATE_CANDIDATE','confidence_tier':'UNVERIFIED','matching_method':'MINHASH_THEN_EXACT_WORD_NGRAM_JACCARD','similarity':score,'verification_status':'MANUAL_ADJUDICATION_REQUIRED','union_performed':False})
        for key in keys(m):bands[key].add(r['sample_id'])
        cache[r['sample_id']]=(r,gs)
    prior=json.loads((root/config['audit_dir']/'manifests/csid_conversation_groups.json').read_text('utf-8'))
    ambiguous_families=sum(len(g['source_file_hash_ids'])>1 for g in prior['families'])
    return edges+near,{'records':len(csid_records),'file_linked_before':prior['summary']['records_with_source_file_link'],'file_linked_after':sum(r['lineage_confidence']=='SOURCE_LINKED_CONSERVATIVE_FAMILY' for r in csid_records),'benign_source_record_references':benign_refs,'benign_original_calls_recovered':0,'unresolved_records':len(unresolved),'ambiguous_near_edges':len(near),'inherited_multi_file_families_requiring_review':ambiguous_families,'short_generic_candidates_not_merged':short,'retrieval_scope_cap':cfg['max_retrieval_records'],'split_ready':False,'reason':'Source row match or singleton is not proof of independent original call; no semantic-only unions'}
