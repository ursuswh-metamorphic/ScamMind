# ETSA — Kế hoạch thực thi

Base 8f47d8e; nhánh feat/etsa-data-preparation-v1. ETSA là tên pipeline nội bộ, không claim novelty hoặc tái hiện hoàn chỉnh các paper.

1. Tái sử dụng raw/audit V2; xác minh checksum/revision, không tải lại ICFD.
2. Canonical schema và adapters riêng CSID, ICFD original annotations, ViScamDial core. Raw chỉ đọc; canonical/review text giữ private, không commit.
3. CSID hierarchical lineage + ambiguous near-duplicate queue; không union theo similarity, không ép benign singleton vào independent splits.
4. Temporal/evidence/label/rationale gates với abstention và human review pending; không gọi heuristic là gold.
5. Family split lock, train-only stratified/quality/diversity selection, auxiliary manifests tách full-task; bridge chỉ manifests, chưa dịch.
6. Local annotation workflow, reviewer/adjudicator isolation, agreement và pilot budget; không giả lập human decisions.
7. Chạy pipeline local + fixtures vô hại, validation/idempotency/reproducibility; 9 báo cáo Việt, bảng A–G và 9 biểu đồ; commit/push artifact an toàn, dừng trước training.

Quyết định mới: D-source = CSID + ICFD-31k (SELECTED_CORE_DEFENSIVE_TASKS); D-bridge planned CSID-VN + ICFD-VN; D-target kỹ thuật ViScamDial core. Không mở thêm dataset. Các quyết định này thay thế lựa chọn V2 cũ, không ghi đè sự kiện audit lịch sử hoặc tự đổi training approval.
