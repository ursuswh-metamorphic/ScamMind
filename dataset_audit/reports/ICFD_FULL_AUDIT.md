# ICFD Full Audit — toàn bộ release đã được đọc local

**Authenticated access đã thành công.** Revision `ef6b72a2948396eadd4870b926bf21b77c827032`, version `v1.0`. Acquisition 87 files; 83 data shards đã kiểm SHA-256 và byte size với manifest. File audit và profiling toàn release đã hoàn tất; semantic/human-ground-truth approval chưa được chứng nhận. Không dùng số README làm usable count.

## Exact volume và splits

| Split | Source conversations đếm thực | Streaming chunks đếm thực |
|---|---|---|
| train | 21000 | 712316 |
| validation | 4500 | 173813 |
| test | 4500 | 179827 |
| cross_domain | 1000 | 45115 |

Tổng source 31000, chunks 1111071, unique `release_metadata.conversation_uid` 31000. Counts trùng release_summary sau khi đã đọc từng source JSONL và mọi Parquet batch; không suy từ release_summary. `icfd_shard_counts_v2.csv` đối chiếu record count từng shard với dataset_manifest. Không coi chunks là hội thoại mới.

Class distribution source là bất cân bằng mạnh theo split: train 6481 YES / 14519 NO; validation 4474 YES / 26 NO; test 4477 YES / 23 NO; cross-domain 961 YES / 39 NO. Chỉ đoán YES cho mọi source test đã đạt 4477/4500 = 99,49% accuracy, không phải bằng chứng năng lực CSID. Không suy hiệu năng từ tên benchmark hoặc headline accuracy; cần balanced metrics/negative evaluation. Chunk class distribution là cấp khác và được báo riêng. Không đưa validation/test/cross-domain samples vào train.

## Schema và source lineage

Source JSONL.ZST: transcript list `speaker/text/timestamp_end`; final_verdict; final_slow_thinking_rationale; chunk_level_analysis `timestamp/verdict_at_chunk/rationale_at_chunk`; generation_metadata; scenario; release_metadata split/domain/source_batch/source_file/conversation_uid. Chunks Parquet có conversation_uid/session_id/chunk_timestamp/final_verdict/slow_thinking_rationale/cumulative_text/cumulative_transcript_json và metadata. Parse theo batch128; private SQLite giữ raw transcript để join, không commit.

Session IDs bị tái sử dụng giữa source UIDs: 3000 IDs. Vì vậy bare session_id không là global conversation key. Dùng conversation_uid để join; generation-family key là source_batch + generation_metadata.combination_key (scenario/agent/customer combination trong code). Khác multiplier rounds là biến thể cùng combination, chưa được coi độc lập khi split. Xem `icfd_generation_families_v2.json`; đây là lineage/metadata, không thêm vào model output.

## T1 — label semantics

Source `final_verdict` YES/NO là policy violation/compliance theo prompt nguồn, không mặc định mọi policy violation đều economic scam. Chunk final_verdict thực chất intermediate label: code `_find_fraud_start_time` dùng keyword match hoặc fallback 60% duration; trước threshold có thể NO dù source cuối YES. Không được gán mọi prefix của fraud source thành scam, cũng không đồng nhất early NO với proven benign call.

Có 843 source records có tension giữa scenario case_type và verdict: normal scenarios ra YES hoặc fraud scenarios ra NO. Đây là review flags, không khẳng định tự động nhãn sai. Fields canonical còn có alias/typo ở 2 records (`chunk_level_analysis!`, `violated_policies=`); annotation counts hiện chỉ canonical keys, 24 annotations trong alias riêng chưa được cộng thành usable. Cần kiểm deterministic alias conversion, không tự tạo nhãn thiếu.

| Measured item | Count |
|---|---|
| missing_rationale | 0 |
| empty_text | 0 |
| invalid_label | 0 |
| split_mismatch_to_source | 0 |
| early_NO_with_fraudulent_source | 235672 |
| YES_with_benign_source | 0 |

Phân bố class source/chunk theo split ở `icfd_source_class_counts_v2.csv`, `icfd_chunk_class_counts_v2.csv`; case_type chỉ metadata ở `icfd_case_label_counts_v2.csv`, không tạo classifier type.

## T2 — có actual next turn, không sinh utterance mới

Đếm strict candidate khi cumulative transcript là exact source prefix, timestamp length khớp, source ordering hợp lệ, label chunk và source đều YES, immediate next source turn có speaker Agent và text có thật, rationale source không rỗng. Không lấy defender response làm target. Đây là conservative subset; next Agent sau Customer xen kẽ không được cộng vào strict count. Không xuất conversation/next text ra report hoặc normalized training file.

| Candidate scope | Measured count |
|---|---|
| Raw chunks có input/actual next/rationale fields đạt structural filter | 206751 |
| Unique positive observed prefixes theo UID + input hash + target hash | 67375 |
| Unique positive supervision tuples thêm source rationale hash | 206751 |
| Benign source NO + chunk NO unique prefixes, label-only contract | 169341 |
| Original chunk_level_analysis có prefix + next Agent + positive verdict + rationale | 24023 |
| Approved full-task instruction samples | 0 |

Unique prefixes và tuples khác nhau vì timestamps có thể thay đổi rationale text dù input/next giữ nguyên. Không nhân số timestamp thành đa dạng supervision độc lập. Source/chunk role evidence chỉ hỗ trợ deterministic candidate extraction, không chứng minh nhãn/intent chính xác.

Train-only candidates: **25367 positive observed prefixes** và **168126 benign negative prefixes**. Tổng bên trên gồm mọi split để audit, không là training pool. Các split-specific counts ở `icfd_task_candidates_by_split_v2.csv`; số approved từng split vẫn 0.

## T3 — vì sao 1 triệu chunks không là full-task rationale corpus

`src/generators/chunk_expander.py` dòng 127 trở đi cho thấy `_generate_intermediate_rationale` không phân tích evidence cụ thể trong cumulative text; chỉ chọn câu mẫu theo verdict/case_type và thêm timestamp. Trên toàn release, sau bỏ prefix thời gian có **3 rationale skeletons**. Có source-provided string không có nghĩa là evidence-grounded criminal-intent supervision.

Source `chunk_level_analysis` là nhánh khác: 185171 annotations có sẵn, 185136 có rationale. Những candidate này cần review temporal grounding; không thay generic 3s rationale bằng final full-call rationale. Generator source là Groq API-configured generation; không có per-record model revision hoặc human annotator adjudication đủ để chứng nhận tất cả labels/rationales.

Seed42 sample 200 source UIDs, phân tầng split/domain/label/length; 1497 original annotations được lexical-screen. 27 annotations có word-3 overlap với future-only transcript. Đây chỉ review flags, không kết luận chắc chắn future leakage hoặc label incorrectness; chưa có chuyên gia adjudicate. Không gửi raw transcript sang external LLM API. Xem `icfd_temporal_sample_v2.csv` (hashes/counts, không text).

Muốn dùng mọi strict positive 3s prefix trong **train** sẽ phải xác minh hoặc thay rationale supervision cho tối đa 25367 unique prefixes. Con số 67375 là mọi split, không được nhập hết vào train. Original timestamped annotations có thể hỗ trợ một phần sau review, chưa có incremental usable count được chứng nhận. Không tạo annotation mới trong audit.

## Integrity và leakage toàn corpus

| Check | Exact measured value |
|---|---|
| conversation_uid_cross_source_splits | 0 |
| conversation_uid_cross_chunk_splits | 0 |
| exact_source_text_cross_splits | 0 |
| normalized_chunk_text_cross_splits_min200chars | 0 |
| source_generation_family_cross_splits | 0 |
| source_generation_families | 31000 |
| source_duplicate_text_excess | 0 |
| chunk_normalized_duplicate_excess | 723528 |
| reused_session_ids_across_source_uids | 3000 |
| semantic_independence | UNVERIFIED; template/persona families and lexical overlap need separate interpretation |

Trong release đã đo: UID, normalized full-source text, long chunk text và generation-family cross-split counts đều 0. Không đặt leakage FAIL chỉ vì giả thuyết có variants. Đây là PASS trong phạm vi exact/normalized identities đã đo, không chứng minh toàn bộ semantic/cross-lingual independence. Mỗi source_batch+combination_key hiện có một released UID; không tìm thấy repeated generation family trong snapshot này. Raw splits không đổi.

| Timestamp/prefix check | Count |
|---|---|
| not_exact_source_prefix | 181 |
| timestamp_prefix_length_mismatch | 33 |
| future_timestamp_turns | 0 |
| cumulative_text_json_mismatch | 181 |
| rationale_equals_final_before_full_observation | 0 |
| Source integrity/privacy indicator | Count |
|---|---|
| numeric_string_timestamp_turns | 0 |
| invalid_timestamp_turns | 49 |
| records_with_invalid_timestamp | 7 |
| unordered_transcripts | 26 |
| empty_transcripts | 0 |
| invalid_final_labels | 0 |
| final_rationale_present | 31000 |
| phone_pattern_records | 226 |
| long_number_pattern_records | 2439 |
| email_pattern_records | 538 |

Numeric timestamp strings được parse hữu hạn để kiểm tra; raw giữ nguyên. Invalid timestamp/ordering không được âm thầm ép thành 0 để làm candidate. Regex PII indicators không chứng minh real PII hoặc privacy clearance; terms khai synthetic nhưng privacy review vẫn riêng. Các percentiles exact character/word/turn và chunk length lưu trong `icfd_full_profile_v2.json`; tokenizer chưa được chạy toàn corpus, không gọi whitespace words là LLM tokens.

Privacy regex scope: phone pattern được kế thừa từ audit Việt Nam, cùng long-number 9–19 digits và email; không là scanner đầy đủ cho số +91 có định dạng, tên, địa chỉ hoặc PII trong metadata. Không coi con số regex nhỏ là privacy gate PASS.

## License theo task và quyết định

HF gated terms đã được người dùng tự chấp thuận; điều này cho access, không tự clear mọi training/deployment use. [Data terms](https://github.com/SPELLAILab/ICFD-31k/blob/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md) cho defensive research/education, cấm scam-script generation/offensive use; commercial deployment cần written permission. MIT là software license. T1/T3 defensive research phù hợp mô tả mục đích nhưng quality/label semantics vẫn cần kiểm. Defensive T2 prediction vẫn cần tác giả làm rõ phạm vi generative output, chưa tự coi là approved. Audit không tạo/triển khai scam generation capability.

**Technical group C — ANNOTATION_REQUIRED, decision RESERVE, training BLOCKED.** Nguồn có multi-turn structure và actual-next targets có thể trích xuất, nhưng generic chunk rationales không giữ đầy đủ CSID supervision; source analyses chưa được prefix-grounding verified, policy labels và generation-family splits cần review. Không đưa ICFD hoặc ICFD-VN vào recipe V1 để tăng volume. **Approved full-task samples: 0.**

Reproduce: `icfd_access_v2.py` → `download_icfd_full_v2.py` → `inspect_icfd_release_v2.py` → `icfd_full_profile_v2.py` → `selection_v2.py`. Code provenance ở `icfd_code_provenance_v2.json`; source code chỉ đọc, không chạy. Raw, private DB, credentials và source transcript không commit.
