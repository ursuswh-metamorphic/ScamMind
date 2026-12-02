"""Audit lineage identities across already downloaded bridge/target variants.

No translation, annotation, or training data is generated.
"""
from common import *
import gc
def main():
    base=ROOT/'raw'/'DB03';mirror=ROOT/'raw'/'DT01'/'Translation&Localization'
    identical=[];different=[]
    for p in sorted(base.rglob('*')):
        if not p.is_file() or p.name.startswith('_'):continue
        rel=p.relative_to(base);other=mirror/rel
        if not other.exists():continue
        a=hashlib.sha256(p.read_bytes()).hexdigest();b=hashlib.sha256(other.read_bytes()).hexdigest()
        row={'left':'DB03:'+rel.as_posix(),'right':'DT01:Translation&Localization/'+rel.as_posix(),'bytes':p.stat().st_size,'sha256_left':a,'sha256_right':b}
        (identical if a==b else different).append(row)
    table('results/bridge_identical_files_v2.csv',identical)
    table('results/bridge_different_files_v2.csv',different,['left','right','bytes','sha256_left','sha256_right'])
    checks=[];families={};lineage=[]
    def add(corpus,key,component,index):
        family='bridge_family_'+sha(corpus+'\0'+str(key))[:24]
        families.setdefault(family,{'family_id':family,'corpus':corpus,'members':[]})['members'].append({'dataset':'DB03','component':component,'row':index})
        return family
    # TeleAntiFraud released IDs: scam/non-scam are separate source namespaces.
    for kind in ['scam','harmless']:
        sourcepath=f'raw/TeleAntiFraud-28k/{kind}.json';original=read(base/sourcepath)
        idrows=defaultdict(list)
        for i,r in enumerate(original):idrows[str(r['_id'])].append(i);add('TeleAntiFraud:'+kind,r['_id'],sourcepath,i)
        source_turns={str(r['_id']):len(r.get('dialogue',[])) for r in original}
        for component in [f'translate/tele28k_{kind}_translate.json',f'localization/tele28k_{kind}.json']:
            records=read(base/component);ids=[str(r['_id']) for r in records];unmatched=[i for i,r in enumerate(records) if str(r['_id']) not in idrows]
            for i,r in enumerate(records):
                if str(r['_id']) in idrows:add('TeleAntiFraud:'+kind,r['_id'],component,i)
            checks.append({'corpus':'TeleAntiFraud:'+kind,'component':component,'records':len(records),'unique_ids':len(set(ids)),'duplicate_ids':len(ids)-len(set(ids)),'ids_present_in_raw':len(records)-len(unmatched),'unmatched_ids':len(unmatched),'same_turn_count_as_raw':sum(source_turns.get(str(r['_id']))==len(r.get('dialogue',[])) for r in records),'link_basis':'ID preserved by source scripts; structural association, translation semantics unverified'})
        checks.append({'corpus':'TeleAntiFraud:'+kind,'component':sourcepath,'records':len(original),'unique_ids':len(idrows),'duplicate_ids':len(original)-len(idrows),'link_basis':'Local raw source IDs; upstream original release identity not yet proven'})
        del original;gc.collect()
    # BothBosu: verify original-text join; do not assume translation.id is row index.
    component='raw/BothBosu/agent_conversation_all.csv'
    original=list(csv.DictReader((base/component).open(encoding='utf-8-sig',newline='')));bytext=defaultdict(list)
    for i,r in enumerate(original):bytext[sha(norm(r['dialogue']))].append(i);add('BothBosu',sha(norm(r['dialogue'])),component,i)
    translated=read(base/'translate/bothbosu_translate.json');matched=0;ambiguous=0;idagrees=0
    for i,r in enumerate(translated):
        h=sha(norm(r.get('dialogue_original','')));indices=bytext.get(h,[])
        if indices:
            matched+=1;ambiguous+=len(indices)>1;add('BothBosu',h,'translate/bothbosu_translate.json',i)
            idagrees+=str(r.get('id')) in {str(x) for x in indices}
    checks.append({'corpus':'BothBosu','component':'translate/bothbosu_translate.json','records':len(translated),'raw_records':len(original),'exact_original_text_matches':matched,'ambiguous_duplicate_raw_matches':ambiguous,'translation_id_matches_zero_based_raw_row':idagrees,'unmatched_ids':len(translated)-matched,'link_basis':'Exact normalized dialogue_original equality, not id-only assumption'})
    del original,translated;gc.collect()
    # DailyDialog: source identity includes dataset and source split, not bare numeric id.
    original=read(base/'raw/ConvLab/dialogues.json');valid=set()
    for i,r in enumerate(original):
        key=json.dumps([r.get('dataset'),r.get('data_split'),r.get('dialogue_id'),r.get('original_id')],ensure_ascii=False)
        valid.add(key);add('ConvLab/DailyDialog',key,'raw/ConvLab/dialogues.json',i)
    translated=read(base/'translate/convlab_translate.json');found=0
    for i,r in enumerate(translated):
        key=json.dumps([r.get('dataset'),r.get('data_split'),r.get('dialogue_id'),r.get('original_id')],ensure_ascii=False)
        if key in valid:found+=1;add('ConvLab/DailyDialog',key,'translate/convlab_translate.json',i)
    checks.append({'corpus':'ConvLab/DailyDialog','component':'translate/convlab_translate.json','records':len(translated),'unique_source_keys':len(valid),'ids_present_in_raw':found,'unmatched_ids':len(translated)-found,'link_basis':'dataset + data_split + dialogue_id + original_id'})
    del original,translated;gc.collect()
    generated=0
    for p in (base/'gendata').rglob('*.json'):
        if not p.stat().st_size:continue
        records=read(p);generated+=len(records)
        for i,r in enumerate(records):add('DB03/gendata/'+p.parent.name,r.get('_id',i),p.relative_to(base).as_posix(),i)
    core=[];corepairs=0;has_next=0
    for p in (ROOT/'raw'/'DT01'/'Data Generate_subset_200').glob('conv*.json'):
        r=read(p);turns=r['history'];pairs=sum(t.get('role')=='caller' and bool(t.get('text','').strip()) for t in turns[1:]) if r['outcome']=='scam' else 0
        corepairs+=pairs;has_next+=bool(pairs)
        core.append({'conversation_id_hash':'viscam_'+sha(r['conversation_id'])[:24],'source_file':p.name,'label':mapped(r['outcome']),'candidate_caller_next_pairs':pairs,'existing_prefix_rationales':0,'full_non_scam_contract_candidates':int(r['outcome']=='legit'),'origin':'synthetic; generated artifact; semantic seed independence unverified'})
    dump('manifests/bridge_source_families_v2.json',{'scope':'DB03 once; byte-identical DT01 mirrored components inherit the same family IDs','families':list(families.values()),'limitations':['IDs verify released local source association, not human dialogue provenance','No claim that translated/localized rows preserve all meaning','Different source IDs may still be semantic duplicates','Core ViScamDial has distinct conversation IDs; cross-corpus semantic independence not proven']})
    table('results/bridge_lineage_checks_v2.csv',checks)
    table('results/viscam_core_supervision_v2.csv',core)
    counts=Counter(f['corpus'] for f in families.values())
    summary={'identical_file_pairs':len(identical),'different_file_pairs':len(different),'identical_data_file_pairs':sum(r['left'].endswith(('.json','.csv')) for r in identical),'shared_normalized_text_hashes_v1':54984,'unique_local_source_families_by_corpus':dict(counts),'local_source_families_total':len(families),'db03_gendata_records':generated,'independent_incremental_families_from_mirrored_DT01_components':0,'viscam_core_unique_conversation_ids':len(core),'viscam_core_scam':sum(r['label']=='scam' for r in core),'viscam_core_non_scam':sum(r['label']=='non_scam' for r in core),'viscam_core_scam_with_candidate_next':has_next,'viscam_core_candidate_next_pairs':corepairs,'viscam_core_prefix_rationales_existing':0,'viscam_core_proposed_rationales_to_annotate_if_all_candidate_prefixes_used':corepairs,'viscam_real_subset_claimed_records':63,'all_counts':'Exact local structural/source-family counts; not verified independent real calls'}
    dump('results/bridge_lineage_v2_summary.json',summary);print(json.dumps(summary,ensure_ascii=False,indent=2))
if __name__=='__main__':main()
