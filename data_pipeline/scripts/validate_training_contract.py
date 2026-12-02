"""Full local compatibility audit. Never generate or export missing targets."""
import collections
import csv
import gzip
import hashlib
import io
import json
import sqlite3
import sys
import time
import zipfile
from contextlib import closing
from pathlib import Path
import zstandard

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT))
from data_pipeline.config import load, digest, norm
from data_pipeline.storage import unpack
from data_pipeline.jsonstream import object_items
from data_pipeline.schemas.training_contract import VERSION, fingerprint, observation_text, timestamp_boundary, validate


def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()


def render(record):
    turns=record['conversation']
    return turns[0]['text'] if record['source_dataset']=='CSID' and len(turns)==1 else observation_text(turns)


def verify_sources():
    audit=ROOT/'dataset_audit'
    groups=json.loads((audit/'manifests/csid_conversation_groups.json').read_text('utf-8'))
    actual=sha(ROOT/'CSID.zip')
    if actual!=groups['summary']['raw_sha256']:raise ValueError('CSID archive checksum mismatch')
    acquisition=json.loads((audit/'results/icfd_download_v2.json').read_text('utf-8'))
    icfd=[]
    for row in acquisition['files']:
        if row['path']=='README.md' or row['path'].startswith('source_conversations/'):
            path=audit/'raw/DS02_full'/row['path']
            if path.stat().st_size!=row['bytes'] or sha(path)!=row['sha256']:raise ValueError('ICFD source checksum mismatch')
            icfd.append(row)
    vi=[]
    with (audit/'manifests/checksums.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f):
            if row['path'].startswith('raw/DT01/Data Generate_subset_200/conv') and row['path'].endswith('.json'):
                if sha(audit/row['path'])!=row['sha256']:raise ValueError('ViScamDial source checksum mismatch')
                vi.append(row['path'])
    if len(vi)!=200:raise ValueError('ViScamDial source coverage mismatch')
    return {'CSID':{'verified':True,'files':1,'archive_sha256':actual},
            'ICFD':{'verified':True,'files':len(icfd),'revision':acquisition['revision']},
            'ViScamDial':{'verified':True,'files':len(vi),'revision':json.loads((audit/'raw/DT01/_metadata.json').read_text('utf-8'))['revision']}}


def main():
    started=time.monotonic();cfg=load();sources=verify_sources()
    active=json.loads((ROOT/'data_pipeline/private/active_run.json').read_text('utf-8'))
    index={};families=collections.defaultdict(set);texts=collections.defaultdict(set)
    canonical_counts=collections.Counter()
    with closing(sqlite3.connect(Path(active['database']).resolve().as_uri()+'?mode=ro',uri=True)) as db:
        for payload, in db.execute('SELECT payload FROM records'):
            r=unpack(payload);source=r['source_dataset'];canonical_counts[source]+=1
            text=render(r);key=digest(norm(text));family=(source,r['family_id'])
            families[family].add(r['split']);texts[(source,key)].add(r['split'])
            index[r['sample_id']]={k:r[k] for k in ['source_dataset','source_revision','source_reference','source_record_id',
                'family_id','split','lineage_confidence','normalized_label','label_status','license_status',
                'privacy_status','verification_status','annotation_origin','evidence_turn_ids','quality_flags']}
            index[r['sample_id']].update(observation_sha256=digest(text),normalized_observation_sha256=key,
                rationale_sha256=fingerprint(r['rationale']),observed_turn_ids=[t['turn_id'] for t in r['conversation']])
    print(json.dumps({'canonical_records_indexed':dict(canonical_counts),'source_checksums_verified':sources}),flush=True)
    private=ROOT/'data_pipeline/private';private.mkdir(parents=True,exist_ok=True)
    ledger=gzip.open(private/'training_contract_validation.jsonl.gz','wt',encoding='utf-8',newline='\n')
    metrics={s:{'counts':collections.Counter(),'labels':collections.Counter(),'checks':collections.defaultdict(collections.Counter),
                'blockers':collections.Counter(),'split_counts':collections.Counter(),'schema_complete_by_split':collections.Counter(),
                'labels_by_split':collections.defaultdict(collections.Counter),
                'next_boundary_reasons':collections.Counter()} for s in cfg['datasets']}
    seen=set();previews={s:[] for s in cfg['datasets']}

    def consume(source,key,conversation,output,rationale,input_status,next_text=None,next_status='UNVERIFIED',next_origin=None,extra_flags=()):
        sid=digest(source+'|'+key)
        if sid not in index or sid in seen:raise ValueError('Missing/duplicate canonical source binding')
        seen.add(sid);ctx=dict(index[sid]);m=metrics[source];c=m['counts']
        ctx.update(input_temporal_status=input_status,next_temporal_status=next_status,next_origin=next_origin,
            next_sha256=digest(next_text) if isinstance(next_text,str) else None,
            source_checksum_verified=sources[source]['verified'],
            source_payload_match=digest(conversation)==ctx['observation_sha256'] and fingerprint(rationale)==ctx['rationale_sha256'],
            family_disjoint=len(families[(source,ctx['family_id'])])==1,
            heldout_context_overlap=len(texts[(source,ctx['normalized_observation_sha256'])])>1,
            lineage_verified=ctx['lineage_confidence'] in ['RELEASE_UID_AND_COMBINATION','SOURCE_GENERATED_ID_ONLY'],
            quality_flags=sorted(set(ctx['quality_flags'])|set(extra_flags)))
        example={'conversation':conversation,'output':output}
        result=validate(example,ctx,cfg)
        c['observation_candidates']+=1;c['input_nonempty']+=bool(conversation.strip())
        c['source_label_recognized']+=output.get('label') in ['scam','non_scam']
        c['source_rationale_present']+=isinstance(rationale,str) and bool(rationale.strip())
        c['next_direct_field_present']+=next_origin=='SOURCE_FIELD' and isinstance(next_text,str) and bool(next_text.strip())
        c['next_strict_observed_extraction']+=next_origin=='EXISTING_SOURCE_TURN' and next_status=='PASS' and isinstance(next_text,str) and bool(next_text.strip())
        c['scam_candidate_requires_next_and_rationale']+=output.get('label')=='scam'
        c['non_scam_candidate_label_only']+=output.get('label')=='non_scam'
        c['schema_complete_under_unverified_source_label_mapping']+=result['schema_complete']
        c['schema_complete_scam_candidates']+=result['schema_complete'] and output.get('label')=='scam'
        c['schema_complete_non_scam_candidates']+=result['schema_complete'] and output.get('label')=='non_scam'
        c['input_temporal_structural_pass']+=result['checks']['temporal_integrity']=='PASS'
        c['source_provenance_pass']+=result['checks']['source_provenance']=='PASS'
        c['rationale_grounding_verified']+=result['checks']['rationale_grounding']=='PASS'
        c['label_semantics_verified']+=result['checks']['label_semantics']=='PASS'
        c['training_usage_rights_verified']+=result['checks']['training_usage_rights']=='PASS'
        c['fully_training_eligible']+=result['training_eligible']
        c['missing_required_next']+=output.get('label')=='scam' and not result['fields']['next_utterance']
        c['missing_required_rationale']+=output.get('label')=='scam' and not result['fields']['rationale']
        m['labels'][str(output.get('label'))]+=1;m['split_counts'][ctx['split']]+=1
        m['labels_by_split'][ctx['split']][str(output.get('label'))]+=1
        if result['schema_complete']:m['schema_complete_by_split'][ctx['split']]+=1
        for name,status in result['checks'].items():m['checks'][name][status]+=1
        m['blockers'].update(result['blockers'])
        # No conversation, existing next utterance or rationale text is written.
        safe={'sample_id':sid,'source':source,'split':ctx['split'],'family_id':ctx['family_id'],
            'example_sha256':fingerprint(example),'field_presence':result['fields'],
            'source_label_mapping_is_gold':False,**{k:result[k] for k in ['status','checks','blockers','schema_error_paths']}}
        ledger.write(json.dumps(safe,ensure_ascii=False,separators=(',',':'))+'\n')
        if result['training_eligible']:previews[source].append({'sample_id':sid,'status':'ELIGIBLE_PRIVATE_PREVIEW_REQUIRES_DISPLAY_REDACTION'})

    # CSID: retain source-provided prediction/rationale. No invented caller turn.
    with zipfile.ZipFile(ROOT/'CSID.zip') as z:
        for name in sorted(z.namelist()):
            with z.open(name) as raw,io.TextIOWrapper(raw,encoding='utf-8') as stream:
                for key,r in object_items(stream):
                    output=dict(r['output']);output['label']={'vishing':'scam','non_vishing':'non_scam'}.get(output.get('label'))
                    nxt=r['output'].get('next_utterance');rat=r['output'].get('rationale')
                    consume('CSID',name+'#'+key,r['conversation'],output,rat,'UNVERIFIED',nxt,'UNVERIFIED','SOURCE_FIELD')
    metrics['CSID']['counts']['source_records']=canonical_counts['CSID']
    print('CSID existing fields audited',flush=True)
    # ICFD: original timestamped annotations, never 3-second template expansion.
    for path in sorted((ROOT/'dataset_audit/raw/DS02_full/source_conversations').glob('*.zst')):
        with path.open('rb') as raw,zstandard.ZstdDecompressor().stream_reader(raw) as stream,io.TextIOWrapper(stream,encoding='utf-8') as lines:
            for line in lines:
                r=json.loads(line);metrics['ICFD']['counts']['source_conversations']+=1
                uid=r['release_metadata']['conversation_uid'];turns=r['transcript']
                for i,a in enumerate(r.get('chunk_level_analysis',r.get('chunk_level_analysis!',[]))):
                    invalid=not isinstance(a,dict)
                    if invalid:a={}
                    b=timestamp_boundary(turns,a.get('timestamp'));m=metrics['ICFD'];c=m['counts']
                    m['next_boundary_reasons'][b['reason']]+=1
                    c['exact_turn_boundary']+=b.get('exact_turn_boundary',False)
                    c['immediate_next_caller']+=b.get('immediate_next_caller',False)
                    c['future_agent_exists']+=b.get('future_agent_exists',False)
                    observed=[{'speaker':cfg['roles']['ICFD'].get(t.get('speaker'),'unknown'),'text':t.get('text','')} for t in b['observed']]
                    label={'YES':'scam','NO':'non_scam'}.get(a.get('verdict_at_chunk'))
                    output={'label':label};rat=a.get('rationale_at_chunk');nxt=b.get('next_text')
                    if label=='scam':
                        if nxt is not None:output['next_utterance']=nxt
                        if rat is not None:output['rationale']=rat
                    consume('ICFD',uid+'#analysis:'+str(i),observation_text(observed),output,rat,
                            b['input_status'],nxt,b['next_status'],'EXISTING_SOURCE_TURN',
                            ['INVALID_ANNOTATION_RECORD'] if invalid else [])
    print('ICFD temporal source extraction audited',flush=True)
    # ViScamDial: take only the literal caller turn immediately following prefix.
    for path in sorted((ROOT/'dataset_audit/raw/DT01/Data Generate_subset_200').glob('conv*.json')):
        r=json.loads(path.read_text('utf-8'));history=r['history'];uid=r['conversation_id'];source_label=r['outcome']
        metrics['ViScamDial']['counts']['source_conversations']+=1
        positions=[i for i,t in enumerate(history) if i>0 and t.get('role')=='caller'] if source_label=='scam' else [len(history)]
        for i in positions:
            observed=[{'speaker':cfg['roles']['ViScamDial'].get(t.get('role'),'unknown'),'text':t.get('text','')} for t in history[:i]]
            label={'scam':'scam','legit':'non_scam'}.get(source_label);output={'label':label}
            nxt=history[i].get('text') if i<len(history) and history[i].get('role')=='caller' else None
            if label=='scam' and nxt is not None:output['next_utterance']=nxt
            consume('ViScamDial',uid+'#boundary:'+str(i),observation_text(observed),output,None,
                    'PASS' if observed and all(t['speaker']!='unknown' and t['text'].strip() for t in observed) else 'FAIL',
                    nxt,'PASS' if isinstance(nxt,str) and bool(nxt.strip()) else 'MISSING','EXISTING_SOURCE_TURN')
    ledger.close()
    if seen!=set(index):raise ValueError('Audit coverage differs from canonical records')
    for source,m in metrics.items():
        m['counts']=dict(m['counts']);m['labels']=dict(m['labels']);m['blockers']=dict(m['blockers'])
        m['checks']={k:dict(v) for k,v in m['checks'].items()};m['split_counts']=dict(m['split_counts'])
        m['labels_by_split']={k:dict(v) for k,v in m['labels_by_split'].items()}
        m['schema_complete_by_split']=dict(m['schema_complete_by_split']);m['next_boundary_reasons']=dict(m['next_boundary_reasons'])
        m['families']=sum(s==source for s,f in families)
        m['cross_split_family_groups']=sum(s==source and len(v)>1 for (s,f),v in families.items())
        m['cross_split_normalized_context_groups']=sum(s==source and len(v)>1 for (s,h),v in texts.items())
    benchmark=json.loads((ROOT/'data_pipeline/results/throughput_benchmark.json').read_text('utf-8'))
    result={'contract_version':VERSION,'status':'AUDIT_COMPLETE_TRAINING_BLOCKED' if not any(m['counts']['fully_training_eligible'] for m in metrics.values()) else 'AUDIT_COMPLETE',
        'source_fingerprint':active['fingerprint'],'source_checksums':sources,'canonical_records_audited':len(seen),
        'datasets':metrics,'benchmark_annotations':{'run_id':benchmark['run_id'],'saved_proposals':200,
            'labels':benchmark['labels'],'next_utterance_was_annotated':False,'auto_promoted_to_training':0,
            'note':'AI proposals are separate from source annotations and not imported as adjudicated labels or full contract examples.'},
        'valid_training_previews':previews,'fully_training_eligible':sum(m['counts']['fully_training_eligible'] for m in metrics.values()),
        'private_record_statuses':'data_pipeline/private/training_contract_validation.jsonl.gz',
        'private_record_statuses_sha256':sha(private/'training_contract_validation.jsonl.gz'),
        'existing_targets_exported':0,'new_utterances_generated':0,'model_calls':0,
        'wall_seconds':round(time.monotonic()-started,3),
        'limits':['Structural completeness under source label mapping is not semantic correctness.',
                  'Deterministic checks cannot certify rationale grounding; no human receipts were fabricated.',
                  'Existing caller-next extraction is audited locally and is not a permission to train/export those targets.',
                  'ICFD end timestamps provide no word/start alignment; interior timestamps do not authorize full next-turn targets.',
                  'Hold-out/quarantine observations are audited but cannot enter the training split.']}
    (ROOT/'data_pipeline/results/training_contract_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'status':result['status'],'records':len(seen),'counts':{s:m['counts'] for s,m in metrics.items()},'wall_seconds':result['wall_seconds']},indent=2))
    return result


if __name__=='__main__':main()
