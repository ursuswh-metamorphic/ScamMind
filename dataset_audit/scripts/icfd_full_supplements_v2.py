"""Complete full-release evidence from the private audit DB without rescanning Parquet."""
from common import *
import sqlite3
from icfd_full_profile_v2 import source_rows
def main():
    db=sqlite3.connect(ROOT/'private/icfd_full_audit_v2.sqlite');p=read(ROOT/'results/icfd_full_profile_v2.json');bad=[]
    for uid,payload in db.execute('SELECT uid,payload FROM src'):
        record=json.loads(zlib.decompress(payload))
        if not record['ordered']:bad.append(uid)
    # Apply the same conservative temporal eligibility rule to negative prefixes as to positives.
    db.executemany('UPDATE chunks SET benign_negative=0 WHERE uid=?',[(uid,) for uid in bad]);db.commit()
    p['chunk_statistics']['benign_negative_contract_candidates_raw_chunks']=db.execute('SELECT COUNT(*) FROM chunks WHERE benign_negative=1').fetchone()[0]
    p['candidates']['benign_negative_distinct_prefixes']=db.execute('SELECT COUNT(*) FROM (SELECT uid,text_hash FROM chunks WHERE benign_negative=1 GROUP BY uid,text_hash)').fetchone()[0]
    candidates=[]
    for split, in db.execute('SELECT DISTINCT split FROM chunks ORDER BY split'):
        scalar=lambda sql:db.execute(sql,(split,)).fetchone()[0]
        candidates.append({'split':split,'raw_chunks':scalar('SELECT COUNT(*) FROM chunks WHERE split=?'),'strict_positive_unique_prefixes':scalar('SELECT COUNT(*) FROM (SELECT uid,text_hash,target_hash FROM chunks WHERE split=? AND strict_positive=1 GROUP BY uid,text_hash,target_hash)'),'benign_negative_unique_prefixes':scalar('SELECT COUNT(*) FROM (SELECT uid,text_hash FROM chunks WHERE split=? AND benign_negative=1 GROUP BY uid,text_hash)'),'approved_full_task_samples':0,'scope':'field/temporal eligibility only; no train import from validation/test/cross_domain'})
    table('results/icfd_task_candidates_by_split_v2.csv',candidates)
    casecounts=Counter()
    for case,label,n in db.execute('SELECT case_type,label,COUNT(*) FROM src GROUP BY case_type,label'):
        kind=case.replace('_',' ').casefold()
        if (kind in ['clear normal','ambiguous but ultimately normal'] and label=='YES') or (kind in ['clear fraud','subtle fraud'] and label=='NO'):casecounts[(case,label)]+=n
    p['source_case_verdict_tension_records']=sum(casecounts.values());p['source_case_verdict_tension_interpretation']='Scenario/verdict disagreement is a QA flag, not proof of incorrect ground truth'
    p['source_cases_requiring_label_review']=[{'case_type':k,'final_verdict':v,'records':n} for (k,v),n in casecounts.items()]
    # Read memberships only; safe public manifest contains hash IDs rather than text/personas.
    familymembers=[]
    for uid,split,batch,combo in db.execute('SELECT uid,split,batch,combo FROM src ORDER BY uid'):
        familymembers.append({'conversation_uid_hash':sha(uid),'generation_family_hash':sha(batch+'\0'+combo),'original_split':split})
    dump('manifests/icfd_conversation_groups_v2.json',{'members':familymembers,'scope':'Source conversation UID and existing scenario/agent/customer combination; semantic independence unverified'})
    # Incremental equality checks use new ICFD hashes; do not repeat old schema/quality audits.
    sourcehashes={r[0] for r in db.execute('SELECT text_hash FROM src')};checks=[]
    def check(dataset,component,texts):
        hashes=[sha(norm(t)) for t in texts];checks.append({'dataset':dataset,'component':component,'records_compared':len(hashes),'shared_normalized_source_hashes':len(set(hashes)&sourcehashes),'scope':'Exact normalized full-source text only, no semantic/cross-lingual independence claim'})
    z=zipfile.ZipFile(ROOT.parent/'CSID.zip')
    for name in z.namelist():check('DS01',name,[r['conversation'] for r in json.loads(z.read(name)).values()])
    core=[]
    for path in (ROOT/'raw/DT01/Data Generate_subset_200').glob('conv*.json'):
        r=read(path);core.append('\n'.join(str(t.get('role',''))+': '+str(t.get('text','')) for t in r['history']))
    check('DT01','core',core)
    public=[]
    for path in (ROOT/'raw/DS02_repo/examples/source_conversations').rglob('*.json'):
        r=read(path);public.append('\n'.join(t['speaker']+': '+t['text'] for t in r['transcript']))
    check('DS02_repo','public_examples',public)
    old=read(ROOT/'manifests/record_disposition.json');oldhashes={g['group_hash'] for g in old['exact_normalized_groups']}
    checks.append({'dataset':'V1_DUPLICATE_GROUP_INDEX','component':'old repeated-text hashes only; not all V1 unique records','records_compared':len(oldhashes),'shared_normalized_source_hashes':len(oldhashes&sourcehashes),'scope':'Partial old index only; no absence-of-overlap claim for all prior corpora'})
    table('results/icfd_incremental_cross_dataset_v2.csv',checks)
    p['incremental_cross_dataset_scope']='CSID all splits + ViScamDial core + public ICFD examples + V1 duplicate-group index; not all prior unique texts or semantic duplicates'
    # Explicitly expose one canonical-field typo rather than silently filling or pretending annotations absent everywhere.
    aliasrows=[]
    for path in sorted((ROOT/'raw/DS02_full/source_conversations').glob('*.zst')):
        for r in source_rows(path):
            unusual=[k for k in r if k.endswith(('!','='))]
            if unusual:aliasrows.append({'conversation_uid_hash':sha(r['release_metadata']['conversation_uid']),'fields':unusual,'existing_annotation_items_in_alias':len(r.get('chunk_level_analysis!',[])),'status':'DETERMINISTIC_ALIAS_REVIEW_REQUIRED; excluded from canonical-field annotation counts'})
    dump('results/icfd_schema_alias_review_v2.json',aliasrows)
    p['schema_alias_records']=len(aliasrows)
    dump('results/icfd_full_profile_v2.json',p)
    # Update current inventory while retaining V1 snapshots/results for traceability.
    inv=read(ROOT/'manifests/dataset_inventory.json');acq=read(ROOT/'results/icfd_download_v2.json')
    for item in inv:
        if item['dataset_id']=='DS02':
            item.update({'access':'AUTHENTICATED_FULL_RELEASE_ACQUIRED_AND_PROFILED','revision':p['revision'],'version':p['version'],'source_conversations_exact':p['source_total'],'streaming_chunks_exact':p['streaming_total'],'conversation_uids_exact':p['unique_source_conversation_uids'],'annotation_provenance':'Synthetic source + original timestamped annotations; 3s chunk labels heuristic and rationales templated per public source code','files_full_release':[{'path':'raw/DS02_full/'+f['path'],'bytes':f['bytes'],'sha256':f['sha256']} for f in acq['files']]})
            item['origin']='Full synthetic ICFD release profiled; original timestamped analyses and heuristic/templated streaming annotations; public examples overlap full source'
    licenses=list(csv.DictReader((ROOT/'manifests/license_manifest.csv').open(encoding='utf-8-sig')))
    for item in licenses:
        if item['dataset']=='DS02':item.update({'access':'GRANTED','task_T1_defensive_research':'PERMITTED_PURPOSE_PENDING_QUALITY','task_T2_defensive_prediction':'UNRESOLVED_AUTHOR_CLARIFICATION_REQUIRED','task_T3_existing_annotation_analysis':'DEFENSIVE_RESEARCH_PURPOSE; NOT_APPROVED_GOLD','evidence':'HF full release accessed after user acceptance; LICENSE-DATA.md defensive-use and commercial permission conditions; full audit confirms generic chunk rationales; no blanket T2/model-release approval'})
    table('manifests/license_manifest.csv',licenses)
    dump('manifests/dataset_inventory.json',inv);db.close();print('ICFD supplements complete; scenario/verdict review flags',p['source_case_verdict_tension_records'],'benign unique prefixes',p['candidates']['benign_negative_distinct_prefixes'])
if __name__=='__main__':main()
