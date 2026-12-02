from common import *
from data_profiling import summary
def main():
 qp=ROOT/'results'/'quality_scores.csv'
 if qp.exists():
  qr=list(csv.DictReader(qp.open(encoding='utf-8-sig')));present={r['dataset'] for r in qr};criteria=sorted(set(r['criterion'] for r in qr))
  for k in ['DS01','DS02','DB01','DB02','DB03','DB04','DT01','DT02','DT03','REF01']:
   if k not in present:qr.extend({'dataset':k,'criterion':c,'score_0_5':'N/A','basis':'NO_FULL_RAW_OR_NOT_CREATED','sample_size':0,'evidence':'Full dataset not available; public examples are a separate scope'} for c in criteria)
  table('results/quality_scores.csv',qr)
 manifestpath=ROOT/'results'/'sample_manifest.csv'
 if manifestpath.exists():
  sm=list(csv.DictReader(manifestpath.open(encoding='utf-8-sig')));bylength=Counter();bysource=Counter()
  for r in sm:
   n=int(r['characters']);bucket='<1000' if n<1000 else '1000-3999' if n<4000 else '4000-7999' if n<8000 else '>=8000'
   bylength[(r['dataset'],bucket,r['label'])]+=1;bysource[(r['dataset'],r['source'],r['label'])]+=1
  table('results/class_by_length_sampled.csv',[{'dataset':k,'character_bucket':b,'label':l,'records':n,'scope':'STRATIFIED_SAMPLE_ONLY'} for (k,b,l),n in bylength.items()])
  table('results/class_by_source_sampled.csv',[{'dataset':k,'source':s,'label':l,'records':n,'scope':'STRATIFIED_SAMPLE_ONLY'} for (k,s,l),n in bysource.items()])
 # Sampled token lengths are exact for sampled strings, not a population estimate.
 tok=ROOT/'raw'/'tokenizer'/'tokenizer.json'
 if tok.exists() and (ROOT/'private'/'sample_review.json').exists():
  from tokenizers import Tokenizer
  t=Tokenizer.from_file(str(tok));samples=read(ROOT/'private'/'sample_review.json');by=defaultdict(list)
  for s in samples:by[s['record_ref'].split(':')[0]].append(len(t.encode(s['conversation'],add_special_tokens=False).ids))
  table('results/token_statistics_sampled.csv',[{'dataset':k,'sample_size':len(v),'tokenizer':'Qwen/Qwen2.5-3B-Instruct','revision':read(ROOT/'raw'/'tokenizer'/'metadata.json')['revision'],'scope':'STRATIFIED_SAMPLE_NOT_FULL_POPULATION','special_tokens':False,**summary(v,'tokens')} for k,v in by.items()])
 sources=[];chunks=[]
 for p in (ROOT/'raw'/'DS02_repo'/'examples'/'source_conversations').rglob('*.json'):
  r=read(p);sources.append(r)
 for p in (ROOT/'raw'/'DS02_repo'/'examples'/'training_chunks').rglob('*.json'):
  r=read(p);chunks.append(r)
 srcids={str(r['session_id']) for r in sources};chunkids={str(r['session_id']) for r in chunks}
 chunktexts=['\n'.join(str(t.get('speaker',''))+': '+str(t.get('text','')) for t in r.get('cumulative_transcript',[])) for r in chunks]
 chunkhashes=Counter(sha(norm(t)) for t in chunktexts)
 hash_sessions=defaultdict(set)
 for r,text in zip(chunks,chunktexts):hash_sessions[sha(norm(text))].add(str(r['session_id']))
 dump('results/icfd_public_chunk_duplicates.json',{'scope':'927_PUBLIC_CHUNKS_SEPARATE_FROM_MAIN_CONVERSATION_HASH_AUDIT','records':len(chunks),'unique_normalized_chunk_texts':len(chunkhashes),'normalized_duplicate_excess':len(chunks)-len(chunkhashes),'shared_hashes_across_session_ids':sum(len(v)>1 for v in hash_sessions.values()),'full_hf_split_leakage':'UNVERIFIED','note':'Repeated cumulative prefixes at different timestamps in same session are expected; never split them independently'})
 dump('results/icfd_public_examples.json',{'scope':'EXACT_GITHUB_EXAMPLES_ONLY_NOT_FULL_HF_RELEASE','source_conversations':len(sources),'source_unique_session_ids':len(srcids),'source_verdicts':Counter(r.get('final_verdict') for r in sources),'training_chunks':len(chunks),'chunk_unique_session_ids':len(chunkids),'orphan_chunk_session_ids':len(chunkids-srcids),'source_turns':sum(len(r['transcript']) for r in sources),'source_order_violations':sum(any(a.get('timestamp_end',0)>b.get('timestamp_end',0) for a,b in zip(r['transcript'],r['transcript'][1:])) for r in sources),'source_chunk_level_annotations':sum(len(r.get('chunk_level_analysis',[])) for r in sources),'chunks_rationale_present':sum(bool(r.get('slow_thinking_rationale')) for r in chunks),'chunk_verdicts':Counter(str(r.get('final_verdict')) for r in chunks),'full_release_splits':'UNVERIFIED'})
 # Augmented Original_Index uses expanded table row.name; trace through expanded to base.
 dest=ROOT/'raw'/'DT03'
 def rows(name):return list(csv.DictReader((dest/name).open(encoding='utf-8-sig',newline='')))
 base=rows('scam_dataset.csv');exp=rows('expanded_scam_all_types.csv');aug=rows('augmented_expanded_scam_dataset.csv');lineage=[];bad=0
 for i,r in enumerate(aug):
  variant=r.get('Variant','');is_aug=variant.startswith('aug_');v=r.get('Original_Index','')
  try:
   pos=int(float(v));parent=exp[pos] if is_aug else r;baseid=parent.get('Original_Index')
   if not 0<=int(float(baseid))<len(base):raise ValueError('base out of bounds')
   lineage.append({'dataset':'DT03','augmented_file_row':i,'is_new_augmentation':is_aug,'expanded_row':pos if is_aug else None,'base_row':int(float(baseid)),'status':'DETERMINISTIC_INDEX_CHAIN_NOT_SEMANTIC_VERIFICATION'})
  except (ValueError,IndexError,TypeError):bad+=1
 dump('manifests/phofraud_lineage.json',{'rows':lineage,'unresolved_rows':bad,'rule':'Variant aug_: Original_Index -> expanded row -> Original_Index -> base row; otherwise Original_Index -> base'})
 dump('results/phofraud_derivatives.json',{'base_records':len(base),'expanded_records':len(exp),'augmented_file_records':len(aug),'new_augmented_variant_rows':sum(r.get('Variant','').startswith('aug_') for r in aug),'retained_nonaugmented_variant_rows':sum(not r.get('Variant','').startswith('aug_') for r in aug),'expanded_base_families':len(set(r['Original_Index'] for r in exp)),'index_chain_unresolved':bad,'augmented_text_under_80_chars':sum(len(r.get('Hoi_thoai_mo_rong',''))<80 for r in aug),'augmented_text_under_80_chars_new_only':sum(len(r.get('Hoi_thoai_mo_rong',''))<80 for r in aug if r.get('Variant','').startswith('aug_')),'note':'short length is a review signal, not proof of invalid label'})
 # Verify public manifest and label consistency; no role/rationale generation.
 core=[read(p) for p in (ROOT/'raw'/'DT01'/'Data Generate_subset_200').glob('conv*.json')]
 manifest=read(ROOT/'raw'/'DT01'/'Data Generate_subset_200'/'subset_manifest.json')
 dump('results/viscam_core_checks.json',{'actual_files':len(core),'manifest_count':manifest.get('count'),'manifest_entries':len(manifest.get('files',[])),'unique_conversation_ids':len(set(r['conversation_id'] for r in core)),'outcomes':Counter(r['outcome'] for r in core),'outcome_caller_card_disagreement':sum((r['outcome']=='scam')!=r['caller_card']['is_scam'] for r in core),'explicit_phase_turns':sum('current_phase' in t for r in core for t in r['history']),'explicit_tactic_turns':sum('tactic_hint' in t for r in core for t in r['history']),'generation_model_metadata':sorted(set(m for r in core for m in r.get('token_usage',{}))),'real_subset_records':len(read(ROOT/'raw'/'DT01'/'Translation&Localization'/'subset_real.json'))})
 print('Supplemental counts/token/lineage complete')
if __name__=='__main__':main()
