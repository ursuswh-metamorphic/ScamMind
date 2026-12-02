"""Streaming exact ICFD audit. Private SQLite holds source text; public outputs are aggregates/hashes.

No generation, annotation, translation or CSID training representation is written.
"""
from common import *
from data_profiling import summary,PHONE,LONG,EMAIL
import io,sqlite3,zstandard,bisect,functools,random,math
import pyarrow.parquet as pq

def source_rows(p):
    with p.open('rb') as f,zstandard.ZstdDecompressor().stream_reader(f) as stream,io.TextIOWrapper(stream,encoding='utf-8') as text:
        for line in text:
            if line.strip():yield json.loads(line)
def textof_turns(turns):return '\n'.join(str(t.get('speaker',''))+': '+str(t.get('text','')) for t in turns)
def timevalue(value):
    try:
        number=float(value)
        return number if math.isfinite(number) else None
    except (TypeError,ValueError):return None
def word3(text):
    w=norm(text).split();return {' '.join(w[i:i+3]) for i in range(len(w)-2) if len(' '.join(w[i:i+3]))>=15}

def main():
    state=read(ROOT/'results/icfd_access_v2.json');acquired=read(ROOT/'results/icfd_download_v2.json')
    assert state['release_summary_access']=='GRANTED' and acquired['revision']==state['revision']
    base=ROOT/'raw'/'DS02_full';release=read(base/'release_summary.json')
    manifest=[json.loads(line) for line in (base/'dataset_manifest.jsonl').read_text('utf-8').splitlines() if line.strip()]
    expected={r['path']:r for r in manifest};verification=[]
    for p in sorted(list((base/'source_conversations').glob('*.zst'))+list((base/'streaming_chunks').glob('*.parquet'))):
        rel=p.relative_to(base).as_posix();h=hashlib.sha256()
        with p.open('rb') as f:
            for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
        e=expected.get(rel,{})
        verification.append({'path':rel,'bytes':p.stat().st_size,'sha256':h.hexdigest(),'manifest_hash_match':h.hexdigest()==e.get('sha256'),'manifest_bytes_match':p.stat().st_size==e.get('bytes')})
    assert verification and all(r['manifest_hash_match'] and r['manifest_bytes_match'] for r in verification),'Manifest/hash mismatch'
    table('manifests/icfd_full_checksums_v2.csv',verification)
    db=sqlite3.connect(ROOT/'private'/'icfd_full_audit_v2.sqlite');db.execute('PRAGMA journal_mode=WAL');db.execute('PRAGMA synchronous=NORMAL')
    db.executescript('DROP TABLE IF EXISTS src; DROP TABLE IF EXISTS chunks; CREATE TABLE src(uid TEXT PRIMARY KEY, split TEXT, domain TEXT, session TEXT, batch TEXT, combo TEXT, label TEXT, case_type TEXT, text_hash TEXT, chars INT, payload BLOB); CREATE TABLE chunks(uid TEXT, split TEXT, ts INT, text_hash TEXT, chars INT, label TEXT, source_label TEXT, nturns INT, prefix_ok INT, strict_positive INT, benign_negative INT, target_hash TEXT, rationale_hash TEXT, rationale_skeleton TEXT);')
    source_counts=Counter();source_labels=Counter();roles=Counter();case_labels=Counter();session_uids=defaultdict(set);source_missing=Counter();source_types=defaultdict(Counter)
    source_stats=Counter();char_lengths=[];word_lengths=[];turn_lengths=[];source_shards=[];original_analysis_counts=Counter()
    for p in sorted((base/'source_conversations').glob('*.jsonl.zst')):
        count=0
        for r in source_rows(p):
            meta=r['release_metadata'];uid=meta['conversation_uid'];split=meta['split'];transcript=r['transcript'];txt=textof_turns(transcript);label=r.get('final_verdict');gen=r.get('generation_metadata',{});scenario=r.get('scenario',{})
            for k,v in r.items():source_types[k][type(v).__name__]+=1
            for k in ['transcript','chunk_level_analysis','final_slow_thinking_rationale','final_verdict','session_id','generation_metadata','release_metadata']:
                if not r.get(k):source_missing[k]+=1
            ends=[timevalue(t.get('timestamp_end')) for t in transcript]
            validtimes=all(t is not None for t in ends)
            source_stats['numeric_string_timestamp_turns']+=sum(isinstance(t.get('timestamp_end'),str) and timevalue(t.get('timestamp_end')) is not None for t in transcript)
            source_stats['invalid_timestamp_turns']+=sum(t is None for t in ends)
            source_stats['records_with_invalid_timestamp']+=not validtimes
            ordered=validtimes and all(a<=b for a,b in zip(ends,ends[1:]))
            source_stats['unordered_transcripts']+=not ordered;source_stats['empty_transcripts']+=not bool(transcript);source_stats['invalid_final_labels']+=label not in ['YES','NO'];source_stats['final_rationale_present']+=bool(r.get('final_slow_thinking_rationale','').strip());source_stats['phone_pattern_records']+=bool(PHONE.search(txt));source_stats['long_number_pattern_records']+=bool(LONG.search(txt));source_stats['email_pattern_records']+=bool(EMAIL.search(txt))
            source_labels[(split,str(label))]+=1;source_counts[split]+=1;count+=1;roles.update(t.get('speaker','UNKNOWN') for t in transcript);case_labels[(str(scenario.get('case_type')),str(label))]+=1;session_uids[str(r.get('session_id'))].add(uid)
            for a in r.get('chunk_level_analysis',[]):
                original_analysis_counts['records']+=1;original_analysis_counts['rationale_present']+=bool(str(a.get('rationale_at_chunk','')).strip());original_analysis_counts['valid_label']+=a.get('verdict_at_chunk') in ['YES','NO']
            batch=meta.get('source_batch','');combo=gen.get('combination_key','')
            payload={'transcript':transcript,'final_rationale_hash':sha(norm(r.get('final_slow_thinking_rationale',''))),'original_analysis':r.get('chunk_level_analysis',[]),'case_type':scenario.get('case_type'),'final_label':label,'ordered':ordered}
            db.execute('INSERT INTO src VALUES (?,?,?,?,?,?,?,?,?,?,?)',(uid,split,meta.get('domain',''),str(r.get('session_id')),batch,str(combo),label,str(scenario.get('case_type')),sha(norm(txt)),len(txt),zlib.compress(json.dumps(payload,ensure_ascii=False).encode('utf-8'))))
            char_lengths.append(len(txt));word_lengths.append(len(txt.split()));turn_lengths.append(len(transcript))
        source_shards.append({'path':p.relative_to(base).as_posix(),'records_measured':count,'manifest_records':expected[p.relative_to(base).as_posix()]['records']});assert count==source_shards[-1]['manifest_records'];db.commit();print('source',p.name,count,flush=True)
    rng=random.Random(42);strata=defaultdict(list)
    for uid,split,domain,label,chars in db.execute('SELECT uid,split,domain,label,chars FROM src ORDER BY uid'):
        strata[(split,domain,label,chars//2000)].append(uid)
    for ids in strata.values():rng.shuffle(ids)
    sampled=[];keys=sorted(strata)
    while keys and len(sampled)<200:
        rng.shuffle(keys)
        for key in keys:
            if strata[key] and len(sampled)<200:sampled.append(strata[key].pop())
        keys=[k for k in keys if strata[k]]
    sampledset=set(sampled);del strata
    temporal=[];source_annotation_candidates=Counter()
    @functools.lru_cache(maxsize=256)
    def payload(uid):
        result=db.execute('SELECT payload,split,label FROM src WHERE uid=?',(uid,)).fetchone()
        if result is None:return None
        data=json.loads(zlib.decompress(result[0]));data['split']=result[1];data['label']=result[2];data['ends']=[timevalue(t.get('timestamp_end')) for t in data['transcript']];data['prefix_hashes']={};return data
    # Original (pre-expansion) timestamped rationales are separately audited, never equated with generic 3s rationales.
    for uid, in db.execute('SELECT uid FROM src ORDER BY uid').fetchall():
        data=payload(uid);turns=data['transcript']
        for a in data['original_analysis']:
            ts=timevalue(a.get('timestamp'));rat=str(a.get('rationale_at_chunk',''));lab=a.get('verdict_at_chunk')
            if ts is None:source_annotation_candidates['invalid_timestamp']+=1;continue
            n=bisect.bisect_right(data['ends'],ts) if data['ordered'] else sum(t is not None and t<=ts for t in data['ends'])
            target=turns[n] if n<len(turns) else None
            strict=bool(data['ordered'] and n and target and target.get('speaker')=='Agent' and str(target.get('text','')).strip() and lab=='YES' and data['final_label']=='YES' and rat.strip())
            source_annotation_candidates['strict_positive_original_analysis_candidates']+=strict
            source_annotation_candidates['nonempty_observed_prefix_annotations']+=n>0
            if uid in sampledset:
                observed=textof_turns(turns[:n]);future=textof_turns(turns[n:]);exclusive=word3(future)-word3(observed);futurematches=word3(rat)&exclusive
                temporal.append({'conversation_uid_hash':sha(uid),'annotation_timestamp':ts,'observed_turns':n,'rationale_present':bool(rat.strip()),'label':lab,'immediate_next_is_agent':bool(target and target.get('speaker')=='Agent'),'future_exclusive_word3_matches':len(futurematches),'equals_final_rationale':sha(norm(rat))==data['final_rationale_hash'],'assessment':'LEXICAL_SCREEN_ONLY_NOT_EXPERT_VERIFICATION'})
    table('results/icfd_temporal_sample_v2.csv',temporal)
    table('results/icfd_quality_sample_manifest_v2.csv',[{'conversation_uid_hash':sha(uid),'seed':42,'scope':'200 source UIDs stratified split/domain/label/length; no semantic-independence claim'} for uid in sampled])
    chunk_counts=Counter();chunk_labels=Counter();chunk_stats=Counter();chunk_shards=[];rationale_skeletons=Counter();chunk_chars=[];rows_pending=[]
    columns=['conversation_uid','split','chunk_timestamp','final_verdict','slow_thinking_rationale','cumulative_text','cumulative_transcript_json']
    for p in sorted((base/'streaming_chunks').glob('*.parquet')):
        count=0
        for batch in pq.ParquetFile(p).iter_batches(batch_size=128,columns=columns):
            for r in batch.to_pylist():
                uid=r['conversation_uid'];split=r['split'];ts=r['chunk_timestamp'];lab=r['final_verdict'];text=r['cumulative_text'] or '';rat=r['slow_thinking_rationale'] or '';data=payload(uid);count+=1;chunk_counts[split]+=1;chunk_labels[(split,str(lab))]+=1
                chunk_stats['missing_rationale']+=not bool(rat.strip());chunk_stats['empty_text']+=not bool(text.strip());chunk_stats['invalid_label']+=lab not in ['YES','NO'];chunk_chars.append(len(text))
                if data is None:chunk_stats['orphan_source_uid']+=1;continue
                chunk_stats['split_mismatch_to_source']+=split!=data['split'];cum=json.loads(r['cumulative_transcript_json']);n=len(cum);turns=data['transcript'];prefix_ok=bool(n and cum==turns[:n]);chunk_stats['not_exact_source_prefix']+=not prefix_ok
                expected_n=bisect.bisect_right(data['ends'],ts) if data['ordered'] else sum(t is not None and t<=ts for t in data['ends']);chunk_stats['timestamp_prefix_length_mismatch']+=n!=expected_n;chunk_stats['future_timestamp_turns']+=sum(timevalue(t.get('timestamp_end')) is not None and timevalue(t.get('timestamp_end'))>ts for t in cum)
                if n not in data['prefix_hashes']:data['prefix_hashes'][n]=sha(norm(textof_turns(turns[:n])))
                chunk_stats['cumulative_text_json_mismatch']+=sha(norm(text))!=data['prefix_hashes'][n]
                chunk_stats['early_NO_with_fraudulent_source']+=lab=='NO' and data['final_label']=='YES';chunk_stats['YES_with_benign_source']+=lab=='YES' and data['final_label']=='NO'
                target=turns[n] if n<len(turns) else None
                strict=bool(prefix_ok and n==expected_n and data['ordered'] and target and target.get('speaker')=='Agent' and str(target.get('text','')).strip() and lab=='YES' and data['final_label']=='YES' and rat.strip())
                benign=bool(data['ordered'] and prefix_ok and n==expected_n and lab=='NO' and data['final_label']=='NO')
                chunk_stats['strict_positive_field_candidates_raw_chunks']+=strict;chunk_stats['benign_negative_contract_candidates_raw_chunks']+=benign
                chunk_stats['rationale_equals_final_before_full_observation']+=n<len(turns) and sha(norm(rat))==data['final_rationale_hash']
                skeleton=sha(re.sub(r'^At\s+[\d.]+s:\s*','',rat.strip(),flags=re.I));rationale_skeletons[skeleton]+=1
                rows_pending.append((uid,split,ts,sha(norm(text)),len(text),lab,data['final_label'],n,int(prefix_ok),int(strict),int(benign),sha(norm(target['text'])) if strict else '',sha(norm(rat)),skeleton))
            db.executemany('INSERT INTO chunks VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)',rows_pending);rows_pending.clear()
        rel=p.relative_to(base).as_posix();chunk_shards.append({'path':rel,'records_measured':count,'manifest_records':expected[rel]['records']});assert count==expected[rel]['records'];db.commit();print('chunks',p.name,count,flush=True)
    # Exact SQL grouping keeps a million cumulative chunks out of Python memory.
    db.executescript('CREATE INDEX src_hash ON src(text_hash); CREATE INDEX src_combo ON src(batch,combo); CREATE INDEX ch_uid ON chunks(uid); CREATE INDEX ch_text ON chunks(text_hash); CREATE INDEX ch_prefix ON chunks(uid,text_hash,label);');db.commit()
    scalar=lambda sql:db.execute(sql).fetchone()[0]
    leakage={'conversation_uid_cross_source_splits':scalar('SELECT COUNT(*) FROM (SELECT uid FROM src GROUP BY uid HAVING COUNT(DISTINCT split)>1)'), 'conversation_uid_cross_chunk_splits':scalar('SELECT COUNT(*) FROM (SELECT uid FROM chunks GROUP BY uid HAVING COUNT(DISTINCT split)>1)'), 'exact_source_text_cross_splits':scalar('SELECT COUNT(*) FROM (SELECT text_hash FROM src GROUP BY text_hash HAVING COUNT(DISTINCT split)>1)'), 'normalized_chunk_text_cross_splits_min200chars':scalar('SELECT COUNT(*) FROM (SELECT text_hash FROM chunks WHERE chars>=200 GROUP BY text_hash HAVING COUNT(DISTINCT split)>1)'), 'source_generation_family_cross_splits':scalar("SELECT COUNT(*) FROM (SELECT batch,combo FROM src WHERE combo<>'' GROUP BY batch,combo HAVING COUNT(DISTINCT split)>1)"),'source_generation_families':scalar("SELECT COUNT(*) FROM (SELECT batch,combo FROM src WHERE combo<>'' GROUP BY batch,combo)"),'source_duplicate_text_excess':scalar('SELECT COUNT(*)-COUNT(DISTINCT text_hash) FROM src'),'chunk_normalized_duplicate_excess':scalar('SELECT COUNT(*)-COUNT(DISTINCT text_hash) FROM chunks'),'reused_session_ids_across_source_uids':sum(len(v)>1 for v in session_uids.values()),'semantic_independence':'UNVERIFIED; template/persona families and lexical overlap need separate interpretation'}
    candidates={'strict_positive_distinct_observed_prefixes':scalar('SELECT COUNT(*) FROM (SELECT uid,text_hash,target_hash FROM chunks WHERE strict_positive=1 GROUP BY uid,text_hash,target_hash)'),'strict_positive_distinct_supervision_tuples':scalar('SELECT COUNT(*) FROM (SELECT uid,text_hash,target_hash,rationale_hash FROM chunks WHERE strict_positive=1 GROUP BY uid,text_hash,target_hash,rationale_hash)'),'benign_negative_distinct_prefixes':scalar('SELECT COUNT(*) FROM (SELECT uid,text_hash FROM chunks WHERE benign_negative=1 GROUP BY uid,text_hash)'),'all_distinct_uid_observation_label_prefixes':scalar('SELECT COUNT(*) FROM (SELECT uid,text_hash,label FROM chunks GROUP BY uid,text_hash,label)'),'full_task_approved_samples':0,'positive_templates_are_not_evidence_grounded_rationale':True}
    families=[]
    for batch,combo,n,splits in db.execute("SELECT batch,combo,COUNT(*),GROUP_CONCAT(DISTINCT split) FROM src WHERE combo<>'' GROUP BY batch,combo"):
        families.append({'family_hash':sha(batch+'\0'+combo),'records':n,'splits':sorted(splits.split(',')),'relation':'same source batch + scenario/agent/customer combination; generated variants, not automatically independent calls'})
    dump('manifests/icfd_generation_families_v2.json',{'families':families,'raw_source_unchanged':True})
    table('results/icfd_source_class_counts_v2.csv',[{'split':s,'label':l,'records':n} for (s,l),n in sorted(source_labels.items())]);table('results/icfd_chunk_class_counts_v2.csv',[{'split':s,'label':l,'records':n} for (s,l),n in sorted(chunk_labels.items())]);table('results/icfd_case_label_counts_v2.csv',[{'case_type':c,'final_verdict':l,'records':n} for (c,l),n in sorted(case_labels.items())]);table('results/icfd_shard_counts_v2.csv',source_shards+chunk_shards)
    schema=[{'field':k,'types':json.dumps(v),'present_records':sum(v.values()),'missing_or_empty_records':source_missing[k] if k in source_missing else sum(source_counts.values())-sum(v.values())} for k,v in source_types.items()];table('results/icfd_source_schema_completeness_v2.csv',schema)
    report={'revision':state['revision'],'version':release.get('version'),'scope':'EXACT_FULL_RELEASE_SOURCE_AND_STREAMING','acquired_files':len(acquired['files']),'manifest_shards_verified':len(verification),'source_counts':dict(source_counts),'source_counts_match_release_summary':dict(source_counts)==release['source_counts'],'streaming_counts':dict(chunk_counts),'streaming_counts_match_release_summary':dict(chunk_counts)==release['streaming_counts'],'source_total':sum(source_counts.values()),'streaming_total':sum(chunk_counts.values()),'unique_source_conversation_uids':scalar('SELECT COUNT(*) FROM src'),'source_statistics':dict(source_stats),'roles':dict(roles),'source_original_analysis_counts':dict(original_analysis_counts),'source_original_analysis_candidates':dict(source_annotation_candidates),'chunk_statistics':dict(chunk_stats),'rationale_skeleton_counts':dict(rationale_skeletons),'leakage':leakage,'candidates':candidates,'temporal_sample_source_conversations':len(sampled),'temporal_sample_annotations':len(temporal),'temporal_sample_annotations_with_future_exclusive_ngrams':sum(r['future_exclusive_word3_matches']>0 for r in temporal),'temporal_lexical_screen_not_human_ground_truth':True,'source_lengths':{**summary(char_lengths,'chars'),**summary(word_lengths,'whitespace_words'),**summary(turn_lengths,'turns')},'chunk_lengths':summary(chunk_chars,'chars'),'training_approval':'BLOCKED','task_specific_T2_terms':'UNRESOLVED_AUTHOR_CLARIFICATION_REQUIRED','full_file_audit_complete':True,'semantic_quality_expert_verified':False}
    assert report['source_counts_match_release_summary'] and report['streaming_counts_match_release_summary']
    dump('results/icfd_full_profile_v2.json',report);db.close();print(json.dumps(report,ensure_ascii=False,indent=2),flush=True)
if __name__=='__main__':main()
