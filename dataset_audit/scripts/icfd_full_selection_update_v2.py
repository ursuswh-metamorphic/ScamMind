"""Update conditional selection only from a successfully measured full ICFD profile."""
from common import *
import datetime
def readcsv(path):return list(csv.DictReader((ROOT/path).open(encoding='utf-8-sig',newline='')))
def md(headers,rows):return '| '+' | '.join(headers)+' |\n|'+'|'.join('---' for _ in headers)+'|\n'+'\n'.join('| '+' | '.join(str(x).replace('|','/').replace('\n',' ') for x in r)+' |' for r in rows)+'\n'
def write(name,text):(ROOT/'reports'/name).write_text(text,encoding='utf-8')
def run():
    p=read(ROOT/'results/icfd_full_profile_v2.json');auth=read(ROOT/'results/icfd_access_v2.json');assert p['full_file_audit_complete'] and p['revision']==auth['revision']
    c=p['candidates'];l=p['leakage'];cs=read(ROOT/'results/csid_grouping_v2_summary.json');b=read(ROOT/'results/bridge_lineage_v2_summary.json')
    candidate_splits=readcsv('results/icfd_task_candidates_by_split_v2.csv');train=next(r for r in candidate_splits if r['split']=='train')
    source_classes=readcsv('results/icfd_source_class_counts_v2.csv')
    train_candidates=f"train-only: {train['strict_positive_unique_prefixes']} positive field candidates + {train['benign_negative_unique_prefixes']} benign negative prefixes; 0 approved"
    rows=readcsv('results/strict_csid_compatibility.csv')
    for r in rows:
        if r['dataset']=='DS02':
            r.update({'T1':'PARTIAL_POLICY_COMPLIANCE_SEMANTICS','T2':'DERIVABLE_OBSERVED_AGENT_NEXT','T3':'PARTIAL_ORIGINAL_ANALYSIS; GENERIC_3S_TEMPLATES','compatibility_group':'C','raw_records':p['source_total'],'unique_families':f"{p['unique_source_conversation_uids']} conversation UIDs; {l['source_generation_families']} generation families",'usable_candidates':f"{c['strict_positive_distinct_observed_prefixes']} observed positive prefixes with fields, {c['benign_negative_distinct_prefixes']} benign negative prefixes across all splits; 0 approved",'required_processing':'Review policy-to-scam label semantics and scenario/verdict QA flags; validate original timestamped rationales or annotate positive prefixes; clarify defensive T2 terms; retain UID/family split checks','technical_decision':'RESERVE','training_approval':'BLOCKED','reason':f"Full release measured. 3s rationale skeletons={len(p['rationale_skeleton_counts'])}; generic explanations do not supply evidence-grounded criminal intent. Known UID/text/generation-family crossings are zero in the measured scope. Source original analyses remain candidates pending grounding review; full corpus is not converted merely to gain volume."})
        if r['dataset']=='DB02':r['reason']='Rejected for v1 after full ICFD file audit: translating policy-compliance labels and generic chunk rationales would preserve the supervision gap, add cost and require unresolved T2 permission.'
        if r['dataset']=='DS02':r['usable_candidates']=train_candidates
    table('results/strict_csid_compatibility.csv',rows)
    table('results/dataset_selection_decisions.csv',[{k:r[k] for k in ['dataset','name','stage','compatibility_group','technical_decision','training_approval','approved_full_task_samples','reason']} for r in rows])
    recipe=readcsv('results/final_training_recipe.csv')
    manifest=read(ROOT/'manifests/selected_dataset_manifest.json')
    manifest.update({'generated_utc':datetime.datetime.now(datetime.timezone.utc).isoformat(),'selection_state':'TECHNICAL_SELECTION_LOCKED_TRAINING_EVIDENCE_INCOMPLETE','technical_selection_locked':True,'dataset_selection_complete':False,'full_icfd_audit_complete':True,'icfd_full_file_audit_complete':True,'icfd_semantic_quality_expert_verified':False,'decisions':rows,'recommended_single_configuration':recipe,'blockers':['CSID lineage recovery partial; target grounding/privacy/usage rights not approved','ViScamDial peer-review-only restriction and missing prefix rationales','No independent permissioned Vietnamese test source','ICFD remains reserve: generic chunk rationales, policy-label semantics, scenario/verdict QA flags and T2 terms unresolved; no known UID/family crossings found']})
    manifest['evidence']['icfd_full']='results/icfd_full_profile_v2.json';manifest['evidence']['icfd_schema']='results/icfd_full_schema_v2.json';manifest['evidence']['icfd_checksums']='manifests/icfd_full_checksums_v2.csv'
    dump('manifests/selected_dataset_manifest.json',manifest)
    stats=p['chunk_statistics'];srcstats=p['source_statistics'];original=p['source_original_analysis_candidates']
    text=f'''# ICFD Full Audit — toàn bộ release đã được đọc local

**Authenticated access đã thành công.** Revision `{p['revision']}`, version `{p['version']}`. Acquisition {p['acquired_files']} files; {p['manifest_shards_verified']} data shards đã kiểm SHA-256 và byte size với manifest. File audit và profiling toàn release đã hoàn tất; semantic/human-ground-truth approval chưa được chứng nhận. Không dùng số README làm usable count.

## Exact volume và splits

'''+md(['Split','Source conversations đếm thực','Streaming chunks đếm thực'],[[s,p['source_counts'][s],p['streaming_counts'][s]] for s in ['train','validation','test','cross_domain']])+f'''
Tổng source {p['source_total']}, chunks {p['streaming_total']}, unique `release_metadata.conversation_uid` {p['unique_source_conversation_uids']}. Counts trùng release_summary sau khi đã đọc từng source JSONL và mọi Parquet batch; không suy từ release_summary. `icfd_shard_counts_v2.csv` đối chiếu record count từng shard với dataset_manifest. Không coi chunks là hội thoại mới.

Class distribution source là bất cân bằng mạnh theo split: train 6481 YES / 14519 NO; validation 4474 YES / 26 NO; test 4477 YES / 23 NO; cross-domain 961 YES / 39 NO. Chỉ đoán YES cho mọi source test đã đạt 4477/4500 = 99,49% accuracy, không phải bằng chứng năng lực CSID. Không suy hiệu năng từ tên benchmark hoặc headline accuracy; cần balanced metrics/negative evaluation. Chunk class distribution là cấp khác và được báo riêng. Không đưa validation/test/cross-domain samples vào train.

## Schema và source lineage

Source JSONL.ZST: transcript list `speaker/text/timestamp_end`; final_verdict; final_slow_thinking_rationale; chunk_level_analysis `timestamp/verdict_at_chunk/rationale_at_chunk`; generation_metadata; scenario; release_metadata split/domain/source_batch/source_file/conversation_uid. Chunks Parquet có conversation_uid/session_id/chunk_timestamp/final_verdict/slow_thinking_rationale/cumulative_text/cumulative_transcript_json và metadata. Parse theo batch128; private SQLite giữ raw transcript để join, không commit.

Session IDs bị tái sử dụng giữa source UIDs: {l['reused_session_ids_across_source_uids']} IDs. Vì vậy bare session_id không là global conversation key. Dùng conversation_uid để join; generation-family key là source_batch + generation_metadata.combination_key (scenario/agent/customer combination trong code). Khác multiplier rounds là biến thể cùng combination, chưa được coi độc lập khi split. Xem `icfd_generation_families_v2.json`; đây là lineage/metadata, không thêm vào model output.

## T1 — label semantics

Source `final_verdict` YES/NO là policy violation/compliance theo prompt nguồn, không mặc định mọi policy violation đều economic scam. Chunk final_verdict thực chất intermediate label: code `_find_fraud_start_time` dùng keyword match hoặc fallback 60% duration; trước threshold có thể NO dù source cuối YES. Không được gán mọi prefix của fraud source thành scam, cũng không đồng nhất early NO với proven benign call.

Có {p.get('source_case_verdict_tension_records','UNVERIFIED')} source records có tension giữa scenario case_type và verdict: normal scenarios ra YES hoặc fraud scenarios ra NO. Đây là review flags, không khẳng định tự động nhãn sai. Fields canonical còn có alias/typo ở {p.get('schema_alias_records','UNVERIFIED')} records (`chunk_level_analysis!`, `violated_policies=`); annotation counts hiện chỉ canonical keys, 24 annotations trong alias riêng chưa được cộng thành usable. Cần kiểm deterministic alias conversion, không tự tạo nhãn thiếu.

'''+md(['Measured item','Count'],[[k,v] for k,v in stats.items() if k in ['early_NO_with_fraudulent_source','YES_with_benign_source','invalid_label','empty_text','missing_rationale','split_mismatch_to_source','orphan_source_uid']])+'''
Phân bố class source/chunk theo split ở `icfd_source_class_counts_v2.csv`, `icfd_chunk_class_counts_v2.csv`; case_type chỉ metadata ở `icfd_case_label_counts_v2.csv`, không tạo classifier type.

## T2 — có actual next turn, không sinh utterance mới

Đếm strict candidate khi cumulative transcript là exact source prefix, timestamp length khớp, source ordering hợp lệ, label chunk và source đều YES, immediate next source turn có speaker Agent và text có thật, rationale source không rỗng. Không lấy defender response làm target. Đây là conservative subset; next Agent sau Customer xen kẽ không được cộng vào strict count. Không xuất conversation/next text ra report hoặc normalized training file.

'''+md(['Candidate scope','Measured count'],[
 ['Raw chunks có input/actual next/rationale fields đạt structural filter',stats.get('strict_positive_field_candidates_raw_chunks',0)],
 ['Unique positive observed prefixes theo UID + input hash + target hash',c['strict_positive_distinct_observed_prefixes']],
 ['Unique positive supervision tuples thêm source rationale hash',c['strict_positive_distinct_supervision_tuples']],
 ['Benign source NO + chunk NO unique prefixes, label-only contract',c['benign_negative_distinct_prefixes']],
 ['Original chunk_level_analysis có prefix + next Agent + positive verdict + rationale',original.get('strict_positive_original_analysis_candidates',0)],
 ['Approved full-task instruction samples',0]])+f'''
Unique prefixes và tuples khác nhau vì timestamps có thể thay đổi rationale text dù input/next giữ nguyên. Không nhân số timestamp thành đa dạng supervision độc lập. Source/chunk role evidence chỉ hỗ trợ deterministic candidate extraction, không chứng minh nhãn/intent chính xác.

Train-only candidates: **{train['strict_positive_unique_prefixes']} positive observed prefixes** và **{train['benign_negative_unique_prefixes']} benign negative prefixes**. Tổng bên trên gồm mọi split để audit, không là training pool. Các split-specific counts ở `icfd_task_candidates_by_split_v2.csv`; số approved từng split vẫn 0.

## T3 — vì sao 1 triệu chunks không là full-task rationale corpus

`src/generators/chunk_expander.py` dòng 127 trở đi cho thấy `_generate_intermediate_rationale` không phân tích evidence cụ thể trong cumulative text; chỉ chọn câu mẫu theo verdict/case_type và thêm timestamp. Trên toàn release, sau bỏ prefix thời gian có **{len(p['rationale_skeleton_counts'])} rationale skeletons**. Có source-provided string không có nghĩa là evidence-grounded criminal-intent supervision.

Source `chunk_level_analysis` là nhánh khác: {p['source_original_analysis_counts'].get('records',0)} annotations có sẵn, {p['source_original_analysis_counts'].get('rationale_present',0)} có rationale. Những candidate này cần review temporal grounding; không thay generic 3s rationale bằng final full-call rationale. Generator source là Groq API-configured generation; không có per-record model revision hoặc human annotator adjudication đủ để chứng nhận tất cả labels/rationales.

Seed42 sample {p['temporal_sample_source_conversations']} source UIDs, phân tầng split/domain/label/length; {p['temporal_sample_annotations']} original annotations được lexical-screen. {p['temporal_sample_annotations_with_future_exclusive_ngrams']} annotations có word-3 overlap với future-only transcript. Đây chỉ review flags, không kết luận chắc chắn future leakage hoặc label incorrectness; chưa có chuyên gia adjudicate. Không gửi raw transcript sang external LLM API. Xem `icfd_temporal_sample_v2.csv` (hashes/counts, không text).

Muốn dùng mọi strict positive 3s prefix trong **train** sẽ phải xác minh hoặc thay rationale supervision cho tối đa {train['strict_positive_unique_prefixes']} unique prefixes. Con số {c['strict_positive_distinct_observed_prefixes']} là mọi split, không được nhập hết vào train. Original timestamped annotations có thể hỗ trợ một phần sau review, chưa có incremental usable count được chứng nhận. Không tạo annotation mới trong audit.

## Integrity và leakage toàn corpus

'''+md(['Check','Exact measured value'],[[k,v] for k,v in l.items()])+'''
Trong release đã đo: UID, normalized full-source text, long chunk text và generation-family cross-split counts đều 0. Không đặt leakage FAIL chỉ vì giả thuyết có variants. Đây là PASS trong phạm vi exact/normalized identities đã đo, không chứng minh toàn bộ semantic/cross-lingual independence. Mỗi source_batch+combination_key hiện có một released UID; không tìm thấy repeated generation family trong snapshot này. Raw splits không đổi.

'''+md(['Timestamp/prefix check','Count'],[[k,v] for k,v in stats.items() if k in ['not_exact_source_prefix','timestamp_prefix_length_mismatch','future_timestamp_turns','cumulative_text_json_mismatch','rationale_equals_final_before_full_observation']])+md(['Source integrity/privacy indicator','Count'],[[k,v] for k,v in srcstats.items()])+'''
Numeric timestamp strings được parse hữu hạn để kiểm tra; raw giữ nguyên. Invalid timestamp/ordering không được âm thầm ép thành 0 để làm candidate. Regex PII indicators không chứng minh real PII hoặc privacy clearance; terms khai synthetic nhưng privacy review vẫn riêng. Các percentiles exact character/word/turn và chunk length lưu trong `icfd_full_profile_v2.json`; tokenizer chưa được chạy toàn corpus, không gọi whitespace words là LLM tokens.

Privacy regex scope: phone pattern được kế thừa từ audit Việt Nam, cùng long-number 9–19 digits và email; không là scanner đầy đủ cho số +91 có định dạng, tên, địa chỉ hoặc PII trong metadata. Không coi con số regex nhỏ là privacy gate PASS.

## License theo task và quyết định

HF gated terms đã được người dùng tự chấp thuận; điều này cho access, không tự clear mọi training/deployment use. [Data terms](https://github.com/SPELLAILab/ICFD-31k/blob/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md) cho defensive research/education, cấm scam-script generation/offensive use; commercial deployment cần written permission. MIT là software license. T1/T3 defensive research phù hợp mô tả mục đích nhưng quality/label semantics vẫn cần kiểm. Defensive T2 prediction vẫn cần tác giả làm rõ phạm vi generative output, chưa tự coi là approved. Audit không tạo/triển khai scam generation capability.

**Technical group C — ANNOTATION_REQUIRED, decision RESERVE, training BLOCKED.** Nguồn có multi-turn structure và actual-next targets có thể trích xuất, nhưng generic chunk rationales không giữ đầy đủ CSID supervision; source analyses chưa được prefix-grounding verified, policy labels và generation-family splits cần review. Không đưa ICFD hoặc ICFD-VN vào recipe V1 để tăng volume. **Approved full-task samples: 0.**

Reproduce: `icfd_access_v2.py` → `download_icfd_full_v2.py` → `inspect_icfd_release_v2.py` → `icfd_full_profile_v2.py` → `selection_v2.py`. Code provenance ở `icfd_code_provenance_v2.json`; source code chỉ đọc, không chạy. Raw, private DB, credentials và source transcript không commit.
'''
    write('ICFD_FULL_AUDIT.md',text)
    final='''# Final Dataset Selection V2 — cấu hình kỹ thuật đã chốt, training chưa được phê duyệt

**Full-file ICFD audit đã hoàn tất sau authenticated access.** Bản này thay trạng thái ICFD chưa truy cập ở V2 trước. Quyết định kỹ thuật được cố định; vẫn không tuyên bố toàn bộ evidence/Training Approval đã hoàn tất: CSID source/target/license, quyền ViScamDial, prefix rationales và independent Vietnamese test còn blocker. `dataset_selection_complete=false`, `technical_selection_locked=true`, approved training pool rỗng.

Giữ nguyên CSID: input `conversation`; scam output `label/next_utterance/rationale`; non_scam chỉ `label`. Không classifier mới, missing targets không thành gold rỗng, metadata lưu riêng, không thêm vào model output. Không training, translation, normalization hoặc annotation generation.

## Strict compatibility và quyết định từng nguồn

A = full-task ready đã vượt quality/rights; B = source fields đủ để deterministic conversion, vẫn cần gate; C = annotation/verification hoặc planned derivative chưa tồn tại; D = partial task only; E = current full-task rejection/ineligibility. Không có nguồn A. B về kỹ thuật không phải training approval; C/D không tự thêm vào SFT. REF01 E vì raw chưa verified và chỉ reference, không kết luận intrinsic mismatch.

'''+md(['Dataset','Stage','T1','T2','T3','Group','Raw Records','Unique Families','Usable Candidates','Required Processing','Technical Decision','Training Approval'],[[r[x] for x in ['dataset','stage','T1','T2','T3','compatibility_group','raw_records','unique_families','usable_candidates','required_processing','technical_decision','training_approval']] for r in rows])
    final+='\n### Cơ sở chọn/loại\n\n'+''.join(f"- **{r['dataset']} — {r['name']}: {r['technical_decision']}.** {r['reason']}\n" for r in rows)
    counts=cs['proposed_split_counts']
    final+=f'''
## Một cấu hình ViCSA duy nhất cho V1

### Stage 1 — D-source: CSID

{cs['records']} source records: 11356 scam có source-provided next/rationale và 11356 non-scam label-only. Đều là structural candidates, không phải expert-verified usable. Khôi phục file metadata cho {cs['records_with_source_file_link']} scam records thuộc {cs['groups_with_recovered_source_file']} conservative families; {cs['records_without_source_file_link']} records quarantine, gồm toàn bộ benign chưa call/file lineage. Split proposal known-lineage: train {sum(counts['train'].values())}, validation {sum(counts['validation'].values())}, test {sum(counts['test'].values())}; raw không sửa. Cần labels mapping, target/grounding/rights/privacy và bổ sung lineage benign. **Approved 0.** ICFD sau full audit vẫn reserve vì không bổ sung full-CSID supervision đủ tin cậy so với chi phí sửa; không nhập generic rationales vào SFT.

### Stage 2 — D-bridge: chỉ CSID-VN planned

Hiện 0 samples, **approved 0**. Pilot budget 200 source-linked train families sau source gates; dịch conversation và existing targets bằng phương pháp được policy cho phép, human verify alignment/intent/grounding. Budget không là actual sample count và không có record nào được dịch. Không xây ICFD-VN: sẽ phải xử lý policy-label semantics, generic rationale gap, family splits và T2 permission trước khi dịch; thêm một corpus dịch không tự thêm ground truth. DB03 ở reserve, {b['local_source_families_total']} local source-ID/key families; mirrored borrowed DT01 components thêm 0 independent families.

### Stage 3 — D-target: ViScamDial core ưu tiên

200 synthetic conversation IDs = 102 scam + 98 legit. Có 672 existing observed caller-next pairs ở scam histories; nếu dùng tất cả cần tối đa **672 expert-verified prefix rationales**. Có 98 label-only non_scam contract candidates, không cần rationale theo hợp đồng nhưng chưa được cấp quyền/QA. Theoretical post-annotation ceiling 770 instruction candidates, không phải 770 independent conversations hoặc valid approved samples. **Approved 0.** Không dùng phase/tactic/mastermind future plan làm gold rationale. Peer-review-only terms phải được thay bằng project-use permission; synthetic provenance/closed-model policy và privacy cần review. DT02 reserve partial-task; PhoFraudDetect không thuộc V1.

### Independent evaluation

Nguồn đề xuất là Vietnamese pre-payment conversations thực tế được cấp phép/consent từ người dùng hoặc đối tác, tách source-family hoàn toàn khỏi mọi stage. Workspace hiện có 0 qualified independent Vietnamese test records. Budget 200 families (100 scam/100 non-scam) chỉ là kế hoạch; cần observed caller-next + adjudicated prefix rationale, deidentification và sealed holdout. 63 claimed-real format samples trong ViScamDial không tự trở thành RealTest độc lập; REF01 chỉ annotation reference.

## Số lượng thực có và số lượng hợp lệ

'''+md(['Source','Measured existing unit','Full-task approved now'],[['CSID','22712 records; 7983 file-linked scam records',0],['ICFD',f"{p['source_total']} source UIDs; {p['streaming_total']} cumulative chunks",0],['CSID-VN',0,0],['ViScamDial core','200 conversations; 672 next-prefix candidates + 98 negative candidates',0],['Independent Vietnamese test',0,0]])+f'''
## Blockers phải giải quyết trước Representation & Normalization

1. CSID derived-target usage rights, target grounding/provenance và review {cs['records_without_source_file_link']} quarantine records; không dùng split cũ như independent test. File-linked proposal chưa có negative pool được xác nhận source-call level.
2. ViScamDial quyền sử dụng ngoài anonymous peer review; expert review và kế hoạch tạo/adjudicate 672 prefix rationales bằng phương pháp được phép. Audit không tạo các nhãn đó.
3. Independent Vietnamese test data có quyền dùng và family separation thực sự.
4. ICFD không còn access blocker; chỉ mở lại như reserve nếu có lợi ích đủ và giải quyết T2 terms, policy labels, class-skew/annotation QA flags và rationale grounding. Không có known UID/text/family crossing trong phạm vi đã kiểm. Không cần thêm ICFD vào V1 để đóng audit.

Không audit lại DB02/DB04/DT03 đã loại trừ khi evidence/policy hoặc phạm vi thay đổi đáng kể. Các report/schema/hash/profile đã đủ truy vết quyết định loại/reserve hiện tại; không gán point scores hoặc human-verified status khi chưa có bằng chứng. Dừng tại Dataset Selection; chưa training/normalization.

## Bằng chứng chính

- `ICFD_FULL_AUDIT.md`, `results/icfd_full_profile_v2.json`, `icfd_shard_counts_v2.csv`, `manifests/icfd_full_checksums_v2.csv`: toàn source/chunks measured, không README-only counts.
- `CSID_LEAKAGE_REMEDIATION.md`, `manifests/csid_conversation_groups.json`: grouping/quarantine proposal, source IDs hash-safe.
- `BRIDGE_DATASET_DECISION.md`, `bridge_lineage_checks_v2.csv`: exact copies và source-key association, không cộng duplicate repos.
- `strict_csid_compatibility.csv`, `dataset_selection_decisions.csv`, `final_training_recipe.csv`, `selected_dataset_manifest.json`: lựa chọn kỹ thuật, recipe duy nhất và training approval tách riêng.
'''
    write('FINAL_DATASET_SELECTION_V2.md',final)
    bridgefile=ROOT/'reports/BRIDGE_DATASET_DECISION.md';bt=bridgefile.read_text('utf-8')
    bt=bt.replace('Loại ICFD-VN khỏi v1; không dịch trước full audit','Loại ICFD-VN khỏi v1; full audit không clear rationale/label/terms gates')
    marker='\n\n## Cập nhật sau full ICFD file audit\n'
    if marker in bt:bt=bt.split(marker)[0]
    bt+=marker+f"\nĐã đếm {p['source_total']} source UIDs và {p['streaming_total']} chunks qua toàn release. Có {len(p['rationale_skeleton_counts'])} skeletons trong 3s rationale, {l['source_generation_family_cross_splits']} generation families trải qua các split. Original timestamped analyses được kiểm riêng và còn cần grounding review. Vì vậy quyết định **chỉ CSID-VN** vẫn giữ nguyên dựa trên full-file evidence, không còn dựa vào access blocker. ICFD-VN không giải quyết thiếu CSID-grade rationale bằng việc chỉ dịch text; chi phí annotation, permission và family regroup không đủ lợi ích cho V1.\n"
    bridgefile.write_text(bt,encoding='utf-8')
    print('Full ICFD evidence incorporated: group C / RESERVE; single V1 recipe unchanged; approved training pool empty')
if __name__=='__main__':run()
