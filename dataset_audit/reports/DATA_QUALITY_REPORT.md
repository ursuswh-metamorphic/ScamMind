# Chất lượng dữ liệu — preliminary assessment

Sampling seed 42, tối đa 200 records đại diện mỗi dataset. Phân tầng label/source/length quartile, round-robin các strata. Group theo source ID khi có; khi không có dùng normalized-text proxy. Vì CSID không có verified original-call ID và các phiên bản thiếu lineage đồng nhất, **không khẳng định các mẫu này đều là hội thoại độc lập**. REF01/full ICFD không có sample raw để review. DT01 sample chung có thể chứa core và borrowed components; không suy ra quality core từ điểm toàn kho.

`sample_manifest.csv` ghi record reference, strata, seed; nội dung review chỉ lưu local trong ignored `private/sample_review.json`, không đưa vào report. Không gửi hội thoại nhạy cảm sang external LLM API. Không gọi closed-source LLM để sinh nhãn hoặc lời giải. Việc chưa có chuyên gia được ghi rõ N/A, không giả lập human verification.

10 tiêu chí có đủ hàng trong `quality_scores.csv`. Speaker consistency có điểm proxy = 5 × tỷ lệ sample có ít nhất hai speaker values và explicit boundaries; đây là điểm structure, không chứng minh danh tính nhất quán. 9 tiêu chí ngôn ngữ, coherence, label correctness, annotation correctness, rationale grounding, completeness, culture, diversity và repetition: chưa có expert adjudication nên N/A. Không gán điểm chủ quan 0–5 để tạo cảm giác đã review 200 hội thoại.

Các rủi ro có bằng chứng:

- CSID: 22.712 prefixes/records local; original call IDs thiếu. Rationale có sẵn chưa chứng minh không dựa trên tương lai. `vishing`/`source` metadata có thể gây label leakage nếu nối vào input.
- ICFD: ví dụ có transcript timestamps và rationale-at-chunk; final rationale chỉ full-call. Synthetic names/PII theo terms, không mặc định tương đương consent đối với nguồn khác. Dataset card và GitHub code MIT khác data-use terms.
- DB03/DT01: kiểm equality Git blobs/file hashes cho thấy bản sao; translation code có nhiều provider, điều đó không chứng minh chính xác provider của từng record. Một gendata core.json rỗng ở cả hai repo. ConvLab DailyDialog là giao tiếp thường, không phải validated non-scam tài chính.
- ViScamDial: token_usage core chứa các model provider closed-source; output là existing synthetic artifact, audit không tạo mới. Không tự chấp thuận huấn luyện trên chúng nếu quy định dự án cấm cả dữ liệu có nhãn/sinh từ closed models từ trước. Plan/phase/tactic có thể tiết lộ tương lai. 63 real sample thiếu bằng chứng provenance/consent và role.
- DT02: 3.840 mẫu cân bằng nhưng synthetic; metadata có nhóm số an sinh xã hội và bối cảnh hỗ trợ kỹ thuật/ngoại cảnh. Đây là tín hiệu cần review cultural fit, không phải kết luận mọi câu đều không tự nhiên. Rationale toàn cuộc gọi có thể suy đoán intent không quan sát; cần đối chiếu bằng chứng.
- PhoFraudDetect: Generate_data.py gọi open-weight llama-3.1-8b-instant qua API; audit không gọi API này. Data_Augmentation.py synonym replacement, noise và back-translation xác suất 40%. Original_Index ở augmented_row được gán row.name của expanded table, không còn là original base ID. Cần map qua expanded table. Không kết luận mọi augmentation đều xấu chỉ từ code.
- DB04: source_pool augmented chiếm đa số; agent policies, prompt injection và authorization safety có thể tạo negative transfer cho crime-script inference. Chưa có full constituent-source rights audit.

Các dấu hiệu tiếng Việt cần người đánh giá: xưng hô theo speaker, machine translation, tổ chức/tiền tệ nước ngoài, OTP/quy trình thanh toán, giả danh cơ quan Việt Nam, coverage trước giao dịch, e-wallet relevance. Chưa có điểm MoMo-specific hoặc label correctness được xác minh. Character/whitespace word/turn distributions là measured, token lengths chưa có vì chưa chọn tokenizer model. Không dùng whitespace token count thay LLM token count.

Near duplicates: exact và normalized hash trên toàn local records; word-5 MinHash 64 permutations, candidate 0.65, exact Jaccard ≥0.80 trên sample. Chưa có expert adjudication near pairs, không suy population rate; multilingual semantic embeddings chưa chạy. Không match bằng n-gram không chứng minh bản dịch độc lập.

| Dataset | Component count | Records across versions | Scam | Non-scam | Unknown | Empty text | Rationale present |
|---|---|---|---|---|---|---|---|
| DS01 | 3 | 22712 | 11356 | 11356 | 0 | 0 | 11356 |
| DS02 | 0 | UNVERIFIED / chưa tạo | 0 | 0 | 0 | 0 | 0 |
| DB01 | 0 | UNVERIFIED / chưa tạo | 0 | 0 | 0 | 0 | 0 |
| DB02 | 0 | UNVERIFIED / chưa tạo | 0 | 0 | 0 | 0 | 0 |
| DB03 | 16 | 64836 | 8306 | 23622 | 32908 | 0 | 21795 |
| DB04 | 147 | 37421 | 0 | 0 | 37421 | 0 | 37421 |
| DT01 | 200 | 200 | 102 | 98 | 0 | 0 | 0 |
| DT02 | 1 | 3840 | 1920 | 1920 | 0 | 0 | 3833 |
| DT03 | 3 | 21733 | 14147 | 7586 | 0 | 0 | 0 |
| REF01 | 0 | UNVERIFIED / chưa tạo | 0 | 0 | 0 | 0 | 0 |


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
