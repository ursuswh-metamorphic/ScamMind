# Annotation Throughput Benchmark — 200 samples / 240 seconds

**Trạng thái: BLOCKED_BEFORE_DISPATCH. Chưa dispatch annotation.**

Đã kiểm tra dữ liệu thực tại private canonical SQLite và clearance manifests hiện có, giữ nguyên privacy/dataset permission gates. Không gọi model hoặc tạo thêm mẫu.

| Kiểm tra dữ liệu | Kết quả thực tế |
|---|---:|
| ICFD train qua permission/privacy gate | 391 |
| Input khác nhau sau redaction + NFKC/casefold/whitespace dedup | 11 |
| Records trùng bị loại | 380 |
| Records chỉ có greeting/confirmation trong grammar đóng | 391 |
| Unique input ngoài greeting grammar | 0 |
| Mẫu đại diện yêu cầu | 200 |
| Upper bound mẫu ngoài greeting grammar để xét nội dung thực chất | 0 |

Nhãn nguồn (chưa là gold): `{"NO": 391}`. Turn-count distribution: `{"1": 389, "2": 2}`. Số từ min/median/max: `1 / 4 / 13`. Không ánh xạ NO thành non_scam đã được xác minh.

Dedup chỉ dựa trên chuỗi speaker/text đã redact và normalize; sample ID, nhãn nguồn, rationale hay timestamp khác nhau không tạo input annotation mới. Mọi input hiện qua gate đều là lời chào hoặc xác nhận người nghe. Không dùng 200 ID khác nhau để lặp lại cùng những input này.

## Thời gian và mốc 240 giây

Preparation wall time thực đo: **0.154244 giây**. Preflight QA wall time: **0.000257 giây**. Hai số này không phải thời gian annotation.

Không có batch đầu tiên được dispatch, nên clock annotation 240 giây chưa bắt đầu. Completed/valid/unfinished-at-deadline, samples/second, samples/hour, JSON validity, insufficient-evidence rate, error/retry rate và grounding flags của benchmark đều **N/A**. Hoạt động thực tế: 0 model calls, 0 input/output tokens, 0 mẫu annotation hoàn thành, 200 mẫu yêu cầu chưa được dispatch. Không mô phỏng checkpoint ở mốc 240 giây và không chờ hết thời gian trên tập đầu vào sai yêu cầu.

## Kiểm tra chất lượng

Đã audit cấu trúc/greeting trên **11 input khác nhau**, chọn phân tầng bằng helper hiện có, seed 42; hash/ID/count/flags nằm trong JSON. Không lặp input để điền đủ 20. Đây là preflight tự động, không là QA ngữ nghĩa của 20 annotation mới hoặc human review. Annotation QA thực tế chưa chạy vì không có output benchmark.

## So sánh pilot cũ

| Chỉ số | Pilot cũ | Benchmark mới |
|---|---:|---|
| Samples | 50 | Chưa dispatch |
| Codex calls | 15 | 0 |
| Tổng provider runtime | 650.062 s | N/A |
| Tokens | 259837 | 0 phát sinh |
| Wall-clock annotation | Không được ghi ở pilot cũ | Chưa bắt đầu |
| Tokens/sample | 5196.74 | N/A |

650.062 giây của pilot cũ là tổng thời gian các calls, không phải wall-clock của workers chạy song song. Không dùng nó làm baseline wall-throughput hoặc suy ra speedup. Không dùng kết quả pilot lời chào thay cho benchmark đại diện mới.

## Profile và công việc còn thiếu

Profile yêu cầu là 8 batches × 25, single annotator, tối đa 8 workers trong support, reasoning low nếu hỗ trợ, giữ ngôn ngữ nguồn, reviewer chỉ khi cần. Profile chưa được áp dụng: runner chung hiện kiểm giới hạn batch ≤15 và workers ≤2. Không mở rộng framework hoặc nới privacy gate khi tập benchmark chưa đạt điều kiện.

Cần ít nhất 200 train inputs có nội dung thực chất, không trùng sau redaction, được clearance đúng payload; ưu tiên độ dài và nhãn đa dạng. Phần ICFD free text hiện thiếu bằng chứng entity/PII review đủ để gửi ra ngoài. Zero regex hits hoặc model agreement không thay thế clearance này. Có thể bổ sung deidentification được kiểm chứng hoặc human-redaction clearance theo workflow hiện có, rồi chạy benchmark có đồng hồ và QA 20 mẫu tách riêng.

## Ước tính 6.172 mẫu

**Chưa tính được từ throughput mới:** chưa có benchmark đại diện được thực thi. Thời gian và token forecast trong JSON là null; không ngoại suy từ target 240 giây hoặc từ pilot cũ không đại diện.

Checkpoint: `PREFLIGHT_BLOCKED`; không có task annotation mới, không có proposal được coi là ground truth, không training model. Nội dung nguồn/annotations/PII không nằm trong báo cáo công khai.
