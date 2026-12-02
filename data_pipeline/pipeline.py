import json,sqlite3,hashlib,time,collections,sys
from pathlib import Path
from data_pipeline.config import ROOT,load,digest,norm
from data_pipeline.schemas.canonical import validate
from data_pipeline.alignment.labels import align
from data_pipeline.quality.rationale_checks import assess
from data_pipeline.lineage.group_split import assign,disjoint
from data_pipeline.lineage.family_recovery import recover
from data_pipeline.quality.selection import select
from data_pipeline.annotation.review_queue import pilot,agreement
from data_pipeline.bridge.parallel_manifest import prepare
from data_pipeline.storage import pack,unpack

def write(path,obj):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(obj,ensure_ascii=False,indent=2),encoding='utf-8')

def write_candidate_shard(path,rows):
    body=''.join(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n' for r in rows).encode('utf-8')
    path.write_bytes(body)
    return hashlib.sha256(body).hexdigest()
def verify_sources(cfg):
    audit=ROOT/cfg['audit_dir'];checks=[]
    if cfg['verify_raw_checksums']:
        acquisition=json.loads((audit/'results/icfd_download_v2.json').read_text('utf-8'))
        for row in acquisition['files']:
            p=audit/'raw/DS02_full'/row['path'];h=hashlib.sha256()
            with p.open('rb') as f:
                for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
            if h.hexdigest()!=row['sha256']:raise ValueError('Raw checksum mismatch: '+row['path'])
        groups=json.loads((audit/'manifests/csid_conversation_groups.json').read_text('utf-8'))
        if hashlib.sha256((ROOT/cfg['csid_zip']).read_bytes()).hexdigest()!=groups['summary']['raw_sha256']:raise ValueError('CSID ZIP checksum mismatch')
        import csv
        with (audit/'manifests/checksums.csv').open(encoding='utf-8-sig') as f:
            for row in csv.DictReader(f):
                if row['path'].startswith('raw/DT01/Data Generate_subset_200/conv') and row['path'].endswith('.json'):
                    if hashlib.sha256((audit/row['path']).read_bytes()).hexdigest()!=row['sha256']:raise ValueError('ViScamDial source checksum mismatch')
    for rel in ['results/icfd_download_v2.json','manifests/csid_conversation_groups.json','results/viscam_core_checks.json']:
        checks.append(digest((audit/rel).read_text('utf-8')))
    return checks
def run(config_path=None):
    cfg=load(config_path);sources=verify_sources(cfg);run_started=time.monotonic()
    # UI/tests/report changes do not invalidate canonical source transactions.
    corefiles=[p for folder in ['adapters','alignment','schemas'] for p in (ROOT/'data_pipeline'/folder).glob('*.py')]+[ROOT/'data_pipeline'/p for p in ['config.py','storage.py','jsonstream.py','quality/rationale_checks.py']]
    codehash=digest(''.join(digest(p.read_text('utf-8')) for p in sorted(corefiles)))
    fingerprint=digest(cfg['_fingerprint']+json.dumps(sources)+codehash);private=ROOT/cfg['private_dir'];private.mkdir(parents=True,exist_ok=True)
    import tempfile
    workdir=Path(tempfile.gettempdir())/'ScamMind_ETSA_private' if cfg['sqlite_work_dir']=='system_temp' else ROOT/cfg['sqlite_work_dir'];workdir.mkdir(parents=True,exist_ok=True)
    dbpath=workdir/('canonical_'+fingerprint[:16]+'.sqlite');db=sqlite3.connect(dbpath)
    mode=cfg['sqlite_journal_mode']
    if mode not in ['WAL','DELETE']:raise ValueError('Unsupported SQLite journal mode')
    db.execute('PRAGMA journal_mode='+mode);db.execute('PRAGMA synchronous=NORMAL');db.execute('PRAGMA cache_size=-'+str(int(cfg['sqlite_cache_kib'])))
    db.executescript('CREATE TABLE IF NOT EXISTS records(id TEXT PRIMARY KEY, dataset TEXT, payload TEXT); CREATE TABLE IF NOT EXISTS checkpoints(dataset TEXT PRIMARY KEY);')
    modules={'CSID':'csid','ICFD':'icfd','ViScamDial':'viscamdial'};cost={};invalid=collections.Counter()
    for source in cfg['datasets']:
        if db.execute('SELECT 1 FROM checkpoints WHERE dataset=?',(source,)).fetchone():continue
        started=time.monotonic();module=__import__('data_pipeline.adapters.'+modules[source],fromlist=['records']);seen_rationale=set()
        # One transaction per source; interruption rolls back that source, not completed ones.
        with db:
            for position,r in enumerate(module.records(ROOT,cfg),1):
                r['schema_version']=cfg['schema_version'];align(r,cfg)
                if not r['conversation']:r['quality_flags'].append('EMPTY_OBSERVATION')
                r['quality_flags']=sorted(set(r['quality_flags']+assess(r,cfg)))
                rh=r['metadata']['rationale_hash']
                if rh and rh in seen_rationale:r['quality_flags'].append('DUPLICATE_RATIONALE_REVIEW')
                if rh:seen_rationale.add(rh)
                try:validate(r)
                except (ValueError,__import__('jsonschema').ValidationError):invalid[source]+=1;continue
                db.execute('INSERT OR REPLACE INTO records VALUES (?,?,?)',(r['sample_id'],source,pack(r)))
                if position%20000==0:print('canonical progress',source,position,flush=True)
            db.execute('INSERT OR REPLACE INTO checkpoints VALUES (?)',(source,))
        cost[source]=round(time.monotonic()-started,3);print('canonical complete',source,flush=True)
    vis=[unpack(r[0]) for r in db.execute("SELECT payload FROM records WHERE dataset='ViScamDial' ORDER BY rowid")];assignments=assign(vis,cfg['splits'],cfg['seed'])
    with db:
        for r in vis:
            r['split']=assignments[r['family_id']];db.execute('UPDATE records SET payload=? WHERE id=?',(pack(r),r['sample_id']))
    csid=[unpack(r[0]) for r in db.execute("SELECT payload FROM records WHERE dataset='CSID' ORDER BY rowid")]
    edges,lineage=recover(ROOT,cfg,csid);del csid
    # Bounded reservoir for pilot; never hold all source-prefix texts in RAM.
    import random
    rng=random.Random(cfg['seed']);reservoir=[];seen=0
    from data_pipeline.quality.validators import review_allowed,eligible,temporal_flag
    for payload, in db.execute('SELECT payload FROM records ORDER BY rowid'):
        r=unpack(payload)
        if review_allowed(r,cfg) and r['split']=='train' and r['conversation']:
            seen+=1;cap=cfg['sampling']['pilot_per_source']*20
            if len(reservoir)<cap:reservoir.append(r)
            else:
                j=rng.randrange(seen)
                if j<cap:reservoir[j]=r
    pilots=pilot(reservoir,cfg);write(private/'pilot.json',pilots);write(private/'active_run.json',{'database':str(dbpath),'fingerprint':fingerprint,'config_path':cfg['_config_path']})
    metrics={};safe=[];pools=collections.Counter();exact_splits=collections.defaultdict(set);normalized_splits=collections.defaultdict(set);source_splits=collections.defaultdict(set)
    for source in cfg['datasets']:
        flags=collections.Counter();labels=collections.Counter();original=collections.Counter();aligned=collections.Counter();families=set();splitsets=collections.defaultdict(set);counts=collections.Counter()
        for payload, in db.execute('SELECT payload FROM records WHERE dataset=? ORDER BY rowid',(source,)):
            r=unpack(payload);flags.update(r['quality_flags']);labels[r['label_status']]+=1;original[str(r['original_label'])]+=1;families.add(r['family_id']);splitsets[r['split']].add(r['family_id']);counts['records']+=1;counts['rationale']+=bool(r['rationale']);counts['detection']+=bool(r['candidate_label']) and r['label_status'] not in ['ABSTAIN','CONFLICT']
            if r['candidate_label'] and r['label_status'] not in ['ABSTAIN','CONFLICT']:aligned[r['candidate_label']]+=1
            observed='\n'.join(t['text'] for t in r['conversation'])
            if observed:
                exact_splits[(source,digest(observed))].add(r['split']);normalized_splits[(source,digest(norm(observed)))].add(r['split'])
            source_splits[(source,r['source_conversation_id'])].add(r['split'])
            memberships=['annotation_review']
            if r['license_status'] not in cfg['quality_gates']['training_licenses']:memberships.append('license_blocked')
            if r['privacy_status'] not in cfg['quality_gates']['privacy_statuses']:memberships.append('privacy_blocked')
            if r['split']=='quarantine' or r['label_status'] in ['ABSTAIN','CONFLICT']:memberships.append('quarantine')
            if 'GENERIC_RATIONALE_TEMPLATE' in r['quality_flags']:memberships.append('generic_template_rejected_for_T3')
            if any(temporal_flag(f) for f in r['quality_flags']):memberships.append('temporal_review')
            if r['label_status']=='CONFLICT':memberships.append('label_conflict')
            memberships.append('permission_blocked_T2')
            counts['quarantine']+='quarantine' in memberships
            pools.update(memberships);safe.append({'sample_id':r['sample_id'],'source':source,'conversation_id_hash':digest(r['source_conversation_id']),'family_id':r['family_id'],'split':r['split'],'label_status':r['label_status'],'verification_status':r['verification_status'],'license_status':r['license_status'],'privacy_status':r['privacy_status'],'pools':memberships,'selection_reason':'MANDATORY_GATES_NOT_PASSED'})
        metrics[source]={'canonical_candidates':counts['records'],'conversation_families':len(families),'valid_schema':counts['records'],'invalid_schema':invalid[source],'quarantine_records':counts['quarantine'],'detection_candidates':counts['detection'],'rationale_present':counts['rationale'],'evidence_supported':0,'verified':0,'approved':0,'statuses':dict(labels),'flags':dict(flags),'split_families':{s:len(v) for s,v in splitsets.items()},'original_labels':dict(original),'aligned_candidate_labels':dict(aligned),'normalized_gold_labels':0,'pilot':sum(p['source']==source for p in pilots),'double_pilot':sum(p['source']==source and p['double_annotation'] for p in pilots)}
    family_splits=collections.defaultdict(set)
    for r in safe:family_splits[(r['source'],r['family_id'])].add(r['split'])
    assert all(len(v)==1 for v in family_splits.values())
    approved=[]
    for payload, in db.execute('SELECT payload FROM records'):
        r=unpack(payload)
        if eligible(r,cfg):approved.append(r)
    selections={};reasons=[]
    for strategy in cfg['sampling']['strategies']:
        chosen,why=select(approved,cfg,strategy);selections[strategy]={'selected':len(chosen),'families':len({r['family_id'] for r in chosen}),'mean_pairwise_similarity':None,'status':'BLOCKED_NO_APPROVED_RECORDS' if not chosen else 'SELECTED'};reasons.extend(why)
    shards=[];folder=ROOT/'data_pipeline/manifests/candidates';folder.mkdir(parents=True,exist_ok=True)
    for i in range(0,len(safe),10000):
        path=folder/('part_'+str(i//10000).zfill(4)+'.jsonl');sha=write_candidate_shard(path,safe[i:i+10000]);shards.append({'path':path.relative_to(ROOT/'data_pipeline').as_posix(),'records':len(safe[i:i+10000]),'sha256':sha})
    write(ROOT/'data_pipeline/manifests/candidate_pools.json',{'records':len(safe),'shards':shards,'verified_detection':[],'verified_defensive_rationale':[],'csid_compatible_verified':[],'memberships_nonexclusive':dict(pools)})
    write(ROOT/'data_pipeline/manifests/lineage_edges.json',edges);write(ROOT/'data_pipeline/manifests/bridge_parallel_manifest.json',prepare(approved,cfg));write(ROOT/'data_pipeline/results/lineage_v3.json',lineage)
    write(ROOT/'data_pipeline/results/selection_reasons.json',reasons)
    from data_pipeline.annotation.analyze_reviews import analyze
    observed_agreement=analyze(cfg['_config_path'])
    profile=json.loads((ROOT/cfg['audit_dir']/'results/icfd_full_profile_v2.json').read_text('utf-8'))
    import csv
    with (ROOT/cfg['audit_dir']/'results/icfd_shard_counts_v2.csv').open(encoding='utf-8-sig') as f:excluded=[{'path':r['path'],'records':int(r['records_measured']),'reason':'GENERIC_STREAMING_RATIONALE_REJECTED_FOR_T3; NOT_INDEPENDENT_INSTRUCTIONS'} for r in csv.DictReader(f) if r['path'].startswith('streaming_chunks/')]
    write(ROOT/'data_pipeline/manifests/icfd_streaming_exclusions.json',excluded)
    oldpath=ROOT/'data_pipeline/results/run_summary.json'
    if oldpath.exists():
        old=json.loads(oldpath.read_text('utf-8'))
        if old.get('fingerprint')==fingerprint:cost={**old.get('processing_seconds',{}),**cost}
    overlap_checks={'exact_cross_split_observation_hash_groups':sum(len(v)>1 for v in exact_splits.values()),'normalized_cross_split_observation_hash_groups':sum(len(v)>1 for v in normalized_splits.values()),'source_id_cross_split_groups':sum(len(v)>1 for v in source_splits.values()),'known_family_disjoint':True,'prefix_containment':'CSID V2 12046 known edges reused; new near retrieval scoped/capped, not complete semantic audit','cross_lingual_derivatives':'NOT_CREATED; inheritance checks tested, no empirical derivative-independence claim','near_threshold':cfg['lineage']['candidate_threshold'],'threshold_calibration':'HUMAN_REVIEW_PENDING; not a probability','semantic_independence':'NOT_PROVEN'}
    overlap_checks['exact_observation_groups_by_source']={source:sum(k[0]==source and len(v)>1 for k,v in exact_splits.items()) for source in cfg['datasets']}
    overlap_checks['normalized_observation_groups_by_source']={source:sum(k[0]==source and len(v)>1 for k,v in normalized_splits.items()) for source in cfg['datasets']}
    overlap_checks['evaluation_ready']=False
    write(ROOT/'data_pipeline/results/leakage_checks.json',overlap_checks)
    write(ROOT/'data_pipeline/manifests/exact_overlap_review.json',[{'source':source,'observed_text_sha256':h,'splits':sorted(splits),'status':'MANUAL_REVIEW_REQUIRED_NO_FAMILY_UNION'} for (source,h),splits in sorted(exact_splits.items()) if len(splits)>1])
    summary={'schema_version':cfg['schema_version'],'seed':cfg['seed'],'fingerprint':fingerprint,'source_checksums_verified':cfg['verify_raw_checksums'],'metrics':metrics,'pools_nonexclusive':dict(pools),'selection':selections,'processing_seconds':cost,'human_annotations_performed':observed_agreement.get('review_count',0),'approved_records':0,'generative_targets_exported':0,'generic_streaming_chunks_not_ingested':profile['streaming_total'],'original_icfd_annotations_raw':profile['source_original_analysis_counts']['records'],'streaming_template_skeletons':len(profile['rationale_skeleton_counts']),'group_disjoint_by_known_family':True,'semantic_independence':'NOT_PROVEN','lineage':lineage,'leakage_checks':overlap_checks,'normalization_kind':'PRIVATE_INTERNAL_CANONICAL_ONLY','resume':'Source transactions, content/config/code fingerprint; raw never overwritten'}
    write(ROOT/'data_pipeline/results/run_summary.json',summary)
    from data_pipeline.reporting import generate
    generate(summary,cfg)
    update_selection(cfg)
    db.close();print('ETSA completed; candidate counts', {k:v['canonical_candidates'] for k,v in metrics.items()},'approved',0,flush=True)
    return summary
def update_selection(cfg):
    # New user architecture supersedes historical audit decisions, without clearing any gates.
    path=ROOT/cfg['audit_dir']/'manifests/selected_dataset_manifest.json';m=json.loads(path.read_text('utf-8'))
    for r in m['decisions']:
        if r['dataset']=='DS02':
            r['technical_decision']='SELECTED_CORE_DEFENSIVE_TASKS';r['reason']='User-mandated V1 defensive-task source; ETSA original-annotation preparation, evidence/label review and purpose gates; T2 remains blocked'
            r['stage']='D-source';r['required_processing']='ETSA original timestamped detection/rationale candidate review; resolve purpose rights, semantics and privacy; no generative targets'
        if r['dataset']=='DB02':
            r['technical_decision']='SELECTED_PLANNED_DEFENSIVE_DERIVATIVE';r['compatibility_group']='C';r['reason']='User-approved ICFD-VN architecture; no bulk translation; purpose-gated defensive fields only'
            r['stage']='D-bridge';r['required_processing']='After source approval, plan 100 train families; defensive fields, split/evidence inheritance and bilingual review only'
    m['etsa_architecture']={'D-source':['CSID','ICFD'],'D-bridge_planned':['CSID-VN','ICFD-VN'],'D-target':['ViScamDial core']};m['training_authorized']=False;m['current_approved_full_task_samples']=0
    m['normalization_performed']=True;m['normalization_scope']='PRIVATE_INTERNAL_CANONICAL_ONLY; no training targets exported'
    m['blockers']=[b.replace('ICFD remains reserve:','ICFD selected core defensive tasks; training gates unresolved:') for b in m.get('blockers',[])]
    m['evidence']['etsa']='../data_pipeline/reports/FINAL_DATA_READINESS.md'
    m['frozen_v1_exclusions']=[x for x in m.get('frozen_v1_exclusions',[]) if x!='DB02'];m['reserved_not_in_recipe']=[x for x in m.get('reserved_not_in_recipe',[]) if x!='DS02'];m['recommended_single_configuration']=[{'stage':'D-source','selected':['CSID','ICFD'],'approved':0},{'stage':'D-bridge','planned':['CSID-VN','ICFD-VN'],'approved':0},{'stage':'D-target','selected':['ViScamDial core'],'approved':0}]
    write(path,m)
    import csv
    for filename in ['dataset_selection_decisions.csv','strict_csid_compatibility.csv']:
        target=ROOT/cfg['audit_dir']/'results'/filename
        with target.open(encoding='utf-8-sig',newline='') as f:items=list(csv.DictReader(f))
        for item in items:
            decision=next(r for r in m['decisions'] if r['dataset']==item['dataset'])
            for key in ['technical_decision','training_approval','compatibility_group','reason','stage','required_processing']:
                if key in item:item[key]=decision[key]
        with target.open('w',encoding='utf-8-sig',newline='') as f:
            writer=csv.DictWriter(f,fieldnames=list(items[0]));writer.writeheader();writer.writerows(items)
    recipe=[
        {'stage':'D-source','dataset':'CSID','technical_decision':'SELECTED_CORE','approved_records':0,'planned_bridge_families':'','scope':'Defensive detection/rationale candidates; full scam target export blocked','blockers':'Rights, privacy, evidence review, unresolved benign call lineage'},
        {'stage':'D-source','dataset':'ICFD','technical_decision':'SELECTED_CORE_DEFENSIVE_TASKS','approved_records':0,'planned_bridge_families':'','scope':'Original timestamped defensive candidates; T2 audit compatibility only','blockers':'Purpose rights, privacy, temporal/policy-to-scam evidence adjudication'},
        {'stage':'D-bridge','dataset':'CSID-VN','technical_decision':'PLANNED_DEFENSIVE_DERIVATIVE','approved_records':0,'planned_bridge_families':cfg['bridge']['CSID-VN']['pilot_families'],'scope':'No translation performed; inherit approved train source family','blockers':'No approved source families'},
        {'stage':'D-bridge','dataset':'ICFD-VN','technical_decision':'PLANNED_DEFENSIVE_DERIVATIVE','approved_records':0,'planned_bridge_families':cfg['bridge']['ICFD-VN']['pilot_families'],'scope':'No translation performed; defensive fields only','blockers':'No approved source families'},
        {'stage':'D-target','dataset':'ViScamDial core','technical_decision':'SELECTED_CORE','approved_records':0,'planned_bridge_families':'','scope':'200 conversations; 770 observed review candidates','blockers':'Peer-review-only permission, missing evidence/rationale annotation, privacy'}]
    with (ROOT/cfg['audit_dir']/'results/final_training_recipe.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(recipe[0]));writer.writeheader();writer.writerows(recipe)
