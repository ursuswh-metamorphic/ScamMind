# Dataset Audit — Vietnamese ScriptMind / ViCSA

Ngày 02/12/2026. Bản audit có giới hạn bằng chứng được ghi rõ, dừng tại Dataset Selection. Đọc `FINAL_DATASET_SELECTION.md` trước để xem sáu bảng quyết định và ba phương án.

## Acquisition và reproducibility

Workspace ban đầu được liệt kê; sau kiểm tra lại có CSID.zip local. SHA-256 ZIP: `8c7972579723767ac79e3fd0b0b42c62ba35d3272f961edf41af7f4b97053d62`. ZIP chỉ có task_SA_train/dev/test.json. Không extract đè, đọc trực tiếp bằng zipfile. Repository revisions ở manifest; SHA Heedou/policingai là repo được task dẫn, không xác thực nguồn ZIP. ICFD HF full release và REF01 gated; không đăng nhập, không accept thay người dùng. ICFD có 20 ví dụ public chính chủ được tải riêng, không circumvent gated full release.

Raw data được tải từ revision-pinned URLs, write-once (`save` không ghi đè file đã có), kiểm LFS pointer và tải payload media.githubusercontent.com của PhoFraudDetect. `checksums.csv` có size/hash từng file; raw LFS pointers giữ riêng trong ignored private directory. Không tải model weights hoặc chạy generation/translation scripts từ nguồn.

Run: `python scripts/run_audit.py`, sau đó `python scripts/make_reports.py` từ dataset_audit hoặc bất kỳ cwd. Cần numpy, pandas, matplotlib, pyarrow==19.0.1, datasketch. Download riêng bằng acquire.py và download_data.py; network có thể cần quyền môi trường. Config mô tả thresholds cố định trong audit_config.yaml; thay config cần đồng bộ constant trong scripts (config hiện chưa là runtime override).

## Kết quả định lượng và giới hạn

Đã đọc 215,661 records qua các phiên bản, không phải tổng hội thoại độc lập. Sample 1220 records/proxies. Duplicate audit: `{"hash_duplicate_groups": 60945, "split_hash_collisions": 118, "near_sample_candidates": 0, "csid_cross_split_prefix_candidates": 12046}`. Các kết quả không match không chứng minh absence of leakage.

Thống kê exact theo component: records, class counts, source breakdown, exact/normalized duplicates, missing text, char/whitespace word/explicit turn mean/min/max/P25/P50/P75/P90/P95/P99, role/source distribution, label rate, next/rationale/intent fields và source-shape completeness. Token length UNAVAILABLE vì chưa chọn tokenizer. Unique conversations UNVERIFIED khi không có original-call ID; unique text hoặc record ID không thay thế được conversation count. Invalid/empty JSON được ghi riêng. Usable là các lớp candidate/direct structural, không phải approved train/test pool.

Không có near-duplicate rate population, expert quality scores hoặc expert-verified grounding. Chỉ speaker-boundary proxy có số 0–5; 9 tiêu chí cần chuyên gia là N/A. Không claim human verification. Full DS02/REF01 và planned DB01/DB02 không có raw count verified.

## Leakage và source lineage

`source_lineage.json` liệt kê Git blob equality DB03↔DT01, không chỉ dựa trên README. Hash audit toàn file và toàn record trong mọi phiên bản. Normalized equality NFKC/casefold/whitespace; không tự bỏ URL, số hoặc named entity vì có thể tạo false match. MinHash word 5 sample seed42 rồi exact Jaccard≥0.80; similarity threshold không phải ground truth. Prefix containment CSID yêu cầu ít nhất 200 normalized characters và shared opening 120; không detect mọi trường hợp tương đương hoặc thay đổi lời mở đầu.

Các cặp bắt buộc: DB03↔DT01 đã kiểm hashes/blob; DT02↔DT03 đã kiểm exact/normalized và near sample, chưa đủ semantic lineage; DB04↔thành phần chỉ có source_dataset/source IDs để truy xuất, raw upstream ngoài bộ ứng viên chưa tải hết; original↔translated/localized không giải quyết bằng monolingual hashes; original↔augmented Pho có Original_Index nhưng namespace thay đổi; CSID split kiểm hash/prefix candidates, source-call IDs vẫn thiếu; ICFD HF split chưa truy cập, chỉ public examples/chunks; source↔bridge↔target↔test chưa có bridge/test độc lập nên chưa thể clear.

Quy tắc split cho giai đoạn được duyệt sau này: giữ source-call family trước khi split; đưa tất cả prefixes, bản dịch, localized, augmentation cùng group; train-only replay, holdout family không xuất hiện ở stage khác. Source/bridge overlap có thể chủ đích train nhưng tuyệt đối không làm test overlap. Audit chỉ tạo quarantine/keep candidates, không thay split hoặc xóa raw.

## Language và domain transfer

Universal: nhận diện giả danh, áp lực, yêu cầu thông tin/tiền, chuỗi tương tác. Country-specific: Korean investigative scripts, Indian payment/policy entities, US social-security/technical-support contexts. Vietnamese-specific: xưng hô, CCCD/cơ quan, tiền VND, đặt phòng/đặt bàn, OTP/payment flow, e-wallet relevance cần review. Out-of-domain: DailyDialog thông thường, generic prompt injection và agent authorization. Không có scam-type classifier mới; taxonomy chỉ metadata coverage.

CSID thiếu tiếng Việt không làm giảm Stage 1 compatibility. Bridge dịch có thể bảo toàn task nhưng cần kiểm role, criminal intent và future leakage; localized có thể đổi ngữ nghĩa hoặc phá parallel alignment. DB04 policy response gây negative transfer nếu dùng làm caller prediction. Dataset tiếng Việt synthetic không tự động là MoMo pre-payment target thực tế.

## Nguồn và truy vết

- [ScriptMind paper](https://aclanthology.org/2026.eacl-industry.2/), [referenced repo](https://github.com/Heedou/policingai): không suy license ZIP từ repo.
- [ICFD paper](https://ijcai.org/proceedings/2026/786), [repo và data terms](https://github.com/SPELLAILab/ICFD-31k), [HF full release](https://huggingface.co/datasets/rishia2220/icfd-31k).
- [DB03](https://github.com/hoangvt2501/data_scam), [DT01](https://github.com/Anonymous-Submission-xyz123/ViScamDial_Submission_ARR2026), [DT02](https://huggingface.co/datasets/adamtc/scam_dialogues), [DT03](https://github.com/TramGiaNguyen/PhoFraudDetect).
- [DB04](https://huggingface.co/datasets/shaw/scambench-training) và [REF01](https://huggingface.co/datasets/Shouninger/ScamBench) là hai corpus khác nhau.
- [X-CIT ACL2025](https://aclanthology.org/2025.acl-long.1121/). Audit không thay ViCSA hoặc xác nhận mọi paper claim bằng thực nghiệm; quyền và dữ liệu measured từ files/terms, không từ tên paper.

## Việc còn thiếu trước normalization

Xác nhận data license CSID và nguồn ZIP; source-call mapping; ICFD access do người có thẩm quyền thực hiện; chuyên gia Việt review mẫu/nhãn/grounding, source/translation rights; dữ liệu target/test Việt độc lập; model tokenizer để đo token; component-source terms DB04 nếu vẫn cân nhắc ngoài recipe. Những việc này không được giả lập. Không có model training, dịch hàng loạt hoặc synthetic generation trong lần chạy này.


## Bổ sung token statistics đã đo local

Tokenizer `Qwen/Qwen2.5-3B-Instruct`, revision `aa8e72537993ba99e69dfaafa59ed015b17504d1`, không special tokens. Exact cho strings trong seeded sample, không phải phân phối toàn corpus; không đại diện model selection. Các chỗ ghi token UNAVAILABLE ở trên chỉ áp dụng full-population/target-model token counts.

| Dataset | Sample n | Mean tokens | P50 | P95 | Max |
|---|---|---|---|---|---|
| DB03 | 200 | 394.965 | 258.0 | 1239.1 | 1864 |
| DB04 | 200 | 478.96 | 375.0 | 1079.6000000000001 | 5701 |
| DS01 | 200 | 814.47 | 409.5 | 3663.9500000000003 | 4514 |
| DS02_repo | 20 | 336.0 | 319.0 | 498.70000000000005 | 531 |
| DT01 | 200 | 707.325 | 615.0 | 1550.0000000000014 | 3215 |
| DT02 | 200 | 593.205 | 491.0 | 1535.0500000000013 | 3149 |
| DT03 | 200 | 484.905 | 569.0 | 1054.3500000000001 | 1099 |


## ICFD public examples — exact local checks

```json
{
  "scope": "EXACT_GITHUB_EXAMPLES_ONLY_NOT_FULL_HF_RELEASE",
  "source_conversations": 20,
  "source_unique_session_ids": 20,
  "source_verdicts": {
    "NO": 12,
    "YES": 8
  },
  "training_chunks": 927,
  "chunk_unique_session_ids": 20,
  "orphan_chunk_session_ids": 0,
  "source_turns": 240,
  "source_order_violations": 0,
  "source_chunk_level_annotations": 111,
  "chunks_rationale_present": 927,
  "chunk_verdicts": {
    "NO": 318,
    "YES": 609
  },
  "full_release_splits": "UNVERIFIED"
}
```


## ICFD public chunk duplicates — exact local checks

```json
{
  "scope": "927_PUBLIC_CHUNKS_SEPARATE_FROM_MAIN_CONVERSATION_HASH_AUDIT",
  "records": 927,
  "unique_normalized_chunk_texts": 505,
  "normalized_duplicate_excess": 422,
  "shared_hashes_across_session_ids": 0,
  "full_hf_split_leakage": "UNVERIFIED",
  "note": "Repeated cumulative prefixes at different timestamps in same session are expected; never split them independently"
}
```


## PhoFraudDetect derivatives — exact local checks

```json
{
  "base_records": 1037,
  "expanded_records": 5174,
  "augmented_file_records": 15522,
  "new_augmented_variant_rows": 10348,
  "retained_nonaugmented_variant_rows": 5174,
  "expanded_base_families": 1037,
  "index_chain_unresolved": 0,
  "augmented_text_under_80_chars": 2328,
  "augmented_text_under_80_chars_new_only": 2314,
  "note": "short length is a review signal, not proof of invalid label"
}
```


## ViScamDial core — exact local checks

```json
{
  "actual_files": 200,
  "manifest_count": 200,
  "manifest_entries": 200,
  "unique_conversation_ids": 200,
  "outcomes": {
    "scam": 102,
    "legit": 98
  },
  "outcome_caller_card_disagreement": 0,
  "explicit_phase_turns": 1319,
  "explicit_tactic_turns": 1319,
  "generation_model_metadata": [
    "anthropic/claude-haiku-4.5",
    "claude-sonnet-4.5",
    "deepseek-v4-pro",
    "deepseek/deepseek-v3.2",
    "google/gemini-2.5-flash",
    "google/gemini-2.5-flash-lite-preview-09-2025",
    "openai/gpt-4o-mini"
  ],
  "real_subset_records": 63
}
```


## Trạng thái thực hiện A–J

| Phase | Kết quả đã làm | Phần chưa thể xác nhận |
|---|---|---|
| A | Acquisition public/local, LFS payload, revision, hashes | Full ICFD/REF01 gated; archive CSID release origin |
| B | Field schema/missing/type trên local records | Gated schemas chỉ card; annotation provenance chưa đầy đủ |
| C | Mapping T1/T2/T3 theo field thực tế | Semantic grounding và criminal caller identity cho nhiều nguồn |
| D | Exact counts/distributions theo component/batch, sample token statistics | Independent conversations thiếu IDs; toàn-corpus token lengths |
| E | Seeded strata sample manifest và structural proxies | Expert/subjective review 10 tiêu chí chưa được thực hiện đầy đủ; N/A giữ nguyên |
| F | All-local exact/normalized, sampled MinHash, prefix candidates, file lineage | Full upstream corpus, cross-lingual embeddings, expert near-pair adjudication |
| G | Preliminary language/domain transfer và mismatch analysis | Không có measured downstream transfer performance |
| H | Source terms/access/privacy regex và use-context gates | Không clear legal rights hay privacy chỉ bằng public access/regex |
| I | Weights và evidence bounds/N/A, stage editorial suitability | Chưa đủ quality evidence để point-score 100 hoặc xếp hạng thực nghiệm |
| J | Conditional selection + minimum/recommended/extended | Không có full-task Vietnamese corpus/test vượt mọi gate |

DB04 được xử lý batch 256 vì giới hạn RAM. Các rows `#batch=` là processing partitions của cùng split, không phải split độc lập. Percentiles DB04 trong component statistics là theo batch, không được lấy trung bình để suy ra percentile split; volume/class counts cộng được. Hash leakage bỏ batch suffix trước khi so split.


MinHash thực chạy: `scripts/local_minhash.py`, 64 universal-hash permutations seed42 trên SHA1 32-bit word-5 ngrams, LSH 16 bands × 4 rows, sau đó exact Jaccard ≥0.80. Candidate threshold 0.65 là cấu hình tham chiếu; banding có xác suất bỏ sót, không phải cutoff bảo đảm. SciPy optional DLL bị Application Control chặn nên không dùng datasketch; đã dùng implementation NumPy local. Không vượt policy hoặc thay đổi cấu hình hệ thống.


## Phát hiện leakage ảnh hưởng quyết định

**Không chấp nhận split hiện tại của CSID làm đánh giá độc lập.** Exact text collisions đã quan sát qua split, nên leakage gate là FAIL cho bản chia hiện tại; source corpus vẫn là conditional CORE sau giải quyết. Prefix containment ≥200 normalized characters có 12046 cặp qua split, liên quan 6709 record keys khác nhau. Số cặp không phải số source calls. Cần recover original-call IDs hoặc conservative family grouping, sau đó tái audit trước normalization/training. 18.169 train records là raw structural ceiling của split được cung cấp, chưa phải training pool hợp lệ sau regroup; không khuyến nghị giữ dev/test hiện tại làm test độc lập. Không thay hoặc xóa split trong lần audit này.

DB04 cũng có exact cross-split collisions; loại khỏi full-CSID recipe do mismatch và giữ quarantine evidence. DB03↔DT01 có 54.984 shared normalized text hashes trên toàn kho phiên bản, không phải số hội thoại mới.

| Split pair | Prefix-containment candidate pairs |
|---|---|
| DS01:task_SA_dev.json / DS01:task_SA_train.json | 5641 |
| DS01:task_SA_dev.json / DS01:task_SA_test.json | 715 |
| DS01:task_SA_test.json / DS01:task_SA_train.json | 5690 |


Phạm vi đếm/hash chính là 215.661 source/conversation/prefix records qua các phiên bản được adapters chính đọc; 927 public ICFD cumulative chunks được đếm và kiểm normalized duplicates riêng trong `icfd_public_chunk_duplicates.json`. Tổng hai phạm vi là 216.588 records/chunks, không phải hội thoại độc lập. Các manifest/metadata files không là training records. Câu “all local” trong bảng duplication chính cần hiểu theo scope adapter này, không bao gồm full gated release hoặc mọi upstream corpus.
