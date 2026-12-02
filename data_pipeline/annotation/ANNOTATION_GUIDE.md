# Hướng dẫn review ETSA

Chỉ review nguồn đã có quyền research review. Hiện pilot ICFD 50 train families; CSID và ViScamDial blocked. IDs reviewer local là tự khai báo, không là xác thực danh tính. Không truy cập server ngoài loopback.

1. Kiểm redaction trước; regex chưa chắc che hết tên/địa chỉ. Nếu còn PII, không ghi chép lại: chọn insufficient_evidence, dừng review item.
2. Blind label: chỉ đọc observed turns, chọn scam/non_scam/insufficient_evidence. Không xem source verdict, hidden scenario, plan hoặc future dialogue.
3. Sau blind label, xem rationale có sẵn. Đánh dấu turn IDs cụ thể trong observation. Đánh giá accept/reject/uncertain cho groundedness, temporal validity, label consistency, specificity, sufficiency, conciseness và defensive relevance.
4. Reject nếu rationale chỉ chung chung, dựa vào tương lai hoặc không trích được evidence. Viết lý do; không tạo lời thoại/kịch bản lừa đảo. Nhận định mới chỉ nhằm giải thích rủi ro phòng vệ trong nguồn được phép.
5. 20% pilot (10/50) có hai reviewer độc lập. Không xem verdict reviewer khác trước khi nộp. Disagreement giữ nguyên cả hai annotations; adjudicator xem provenance ở bước riêng và ghi lý do quyết định.
6. Annotation không tự mở license/privacy/training gates. Không sửa schema/output model. Không dùng review hoặc gold từ test để chọn train/tune threshold.

Cohen's Kappa chỉ đo agreement categorical, không xác nhận ground truth. N/A khi chưa có paired reviews hoặc marginals degenerate. Tiêu chí rationale tính tỷ lệ agreement trên cặp có cả hai đánh giá. Không điền số giả.
