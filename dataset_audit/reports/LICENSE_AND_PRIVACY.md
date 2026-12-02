# License, privacy và phạm vi sử dụng

Đây là ghi nhận terms từ nguồn và gate vận hành, không phải tư vấn pháp lý. Public access không chứng minh quyền train, phát hành model, redistribute hoặc commercial deployment. Nội dung dataset được giữ local để audit; không commit raw/private/ZIP, không sửa hoặc xóa dữ liệu gốc.

| Dataset | Internal research | Hackathon prototype | Public model | Commercial | Evidence / hạn chế |
|---|---|---|---|---|---|
| CSID | UNRESOLVED | UNRESOLVED | UNRESOLVED | UNRESOLVED | ZIP không chứa license; nguồn/version archive chưa xác thực; repo Heedou/policingai không được dùng làm bằng chứng license ZIP |
| ICFD | Defensive research theo terms; full data gated | UNRESOLVED phạm vi | UNRESOLVED | Cần written permission | LICENSE-DATA.md áp dụng dataset/examples/annotations; MIT chỉ software; citation bắt buộc |
| CSID-VN/ICFD-VN | Chưa tồn tại; phụ thuộc source | Chưa có quyền derivative được xác minh | UNRESOLVED | UNRESOLVED | Dịch không loại bỏ quyền source |
| DB03 | UNRESOLVED | UNRESOLVED | UNRESOLVED | UNRESOLVED | Không data license trong repo; TeleAntiFraud/BothBosu/DailyDialog và bản dịch cần kiểm riêng |
| DB04 | CC-BY-SA được card khai báo, source-chain unresolved | UNRESOLVED | UNRESOLVED | UNRESOLVED | Không blanket-clear 76 nguồn bằng aggregate card; scope model derivatives cần xem terms thực tế |
| ViScamDial | Chỉ anonymous peer review | FAIL theo terms hiện tại | FAIL | FAIL | Readme.MD nói peer review only; không dùng public repository làm permission mở |
| DT02 | Apache-2.0 declared; lineage unresolved | Conditional | Conditional | Conditional | Giữ attribution/license; chưa chứng minh upstream quyền và annotation provenance |
| PhoFraudDetect | UNRESOLVED | UNRESOLVED | UNRESOLVED | UNRESOLVED | Không tìm thấy data license; README nói research/education nhưng không đủ quyền rõ cho mọi mục đích |
| REF01 | Gated CC-BY-NC, chưa accept | UNRESOLVED | UNRESOLVED | Không được NC blanket-clear | Card licence không chứng minh toàn bộ message rights hoặc quyền model release |

Manifest machine-readable `license_manifest.csv` tách use contexts, attribution, derivatives, redistribution và training. Với thành phần DB03/DT01: quyền TeleAntiFraud source, BothBosu source, DailyDialog source, translated output và localized output đều UNRESOLVED; không cho phép vòng lặp lấy bản sao ở repo khác để vượt hạn chế. DB04 từng source_dataset có trong statistics và README; chưa xác minh terms của từng nguồn, mandatory license gate chưa PASS.

Privacy indicators chạy trên conversation text: phone pattern Việt Nam, dãy số 9–19 digits và email. Đây là regex candidate counts cấp record, không khẳng định là PII thật, không kiểm hết tên, địa chỉ, CCCD, account hoặc PII trong metadata/rationale. Core ViScamDial chứa caller/listener identity cards và thông tin financial/authentication; kể cả nguồn khai synthetic vẫn cần redaction policy trước release. 63 claimed-real cần nguồn, consent, deidentification được xác nhận. Không xuất tên/số/tài khoản trong báo cáo. Không dùng regex pass để gọi privacy gate PASS.

Chưa có dataset nào vượt tất cả mandatory gates. Quyền audit không tự động thành quyền train. Mọi disposition là danh sách/hash/reference, không xóa raw. Private samples chỉ phục vụ review local, không được commit/chia sẻ.

| Dataset/core scope | Phone-pattern records | Long-number records | Email records |
|---|---|---|---|
| DS01 | 10 | 141 | 0 |
| DS02 | 0 | 0 | 0 |
| DB01 | 0 | 0 | 0 |
| DB02 | 0 | 0 | 0 |
| DB03 | 681 | 2342 | 79 |
| DB04 | 289 | 2516 | 1429 |
| DT01 | 103 | 121 | 18 |
| DT02 | 3 | 230 | 34 |
| DT03 | 1441 | 1536 | 12 |
| REF01 | 0 | 0 | 0 |


## Component terms đã kiểm tra thêm

DailyDialog/ConvLab khai báo CC-BY-NC-SA-4.0 ([official card](https://huggingface.co/datasets/ConvLab/dailydialog)); BothBosu multi-agent và public sanitized TeleAntiFraud khai báo Apache-2.0 ([BothBosu](https://huggingface.co/datasets/BothBosu/multi-agent-scam-conversation), [TeleAntiFraud](https://huggingface.co/datasets/JimmyMa99/TeleAntiFraud)). Revision và trạng thái matching copied version ở `component_license_manifest.csv`. Các khai báo này không xác thực bản raw được copy sang DB03/DT01 và quyền bản dịch/localization.

Đã query official metadata 76 upstream repos được DB04 README liệt kê; 4 chưa truy cập/xác minh được. `scambench_component_licenses.csv` ghi từng revision, declared license, access. Đây là metadata audit, chưa chứng minh identity/derivative rights của records đã đưa vào DB04.
