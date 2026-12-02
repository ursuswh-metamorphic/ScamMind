# Quyền xử lý, synthetic provenance và PII

Chính sách hiện tại tách lựa chọn local khỏi việc gửi tới provider. Local selection giữ dataset permission, train/family isolation, deduplication và quality filtering; không dùng Privacy Filter, closed grammar, PII redaction hoặc Privacy Manifest để loại mẫu.

ICFD được xét trên toàn bộ train observations của bản phát hành synthetic đã có quyền nghiên cứu phòng vệ. [Điều khoản đã pin](https://raw.githubusercontent.com/SPELLAILab/ICFD-31k/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md) nêu các tên, số điện thoại, tài khoản và định danh đều synthetic, không có bản ghi cuộc gọi hoặc dữ liệu nạn nhân thật. Trước egress, pipeline kiểm SHA-256/byte count của README và các source-conversation shards, tái dựng từng observation được chọn từ nguồn và so khớp conversation, boundary, rationale, revision, family, split và reference với canonical record. Prompt chỉ chứa observed turns; không gửi source rationale, label, hidden scenario hoặc future context trong benchmark.

Bằng chứng xác nhận PII thật (metadata/quality/privacy flags) luôn thắng synthetic declaration: record vẫn được xét local nếu đạt các điều kiện khác, nhưng bị chặn external với `REAL_PERSONAL_DATA_LOCAL_ONLY`. Pattern email/phone/name trong bản phát hành synthetic không tự chứng minh đó là PII thật. Dữ liệu không khớp provenance hoặc chưa rõ quyền không được gửi ra ngoài. Không diễn giải điều khoản như một bảo đảm phát hiện mọi sai sót có thể có trong dữ liệu nguồn.

Kết quả recount thực tế và selection 200 mẫu nằm trong [throughput eligibility](../results/throughput_eligibility.json); benchmark và QA riêng nằm trong [THROUGHPUT_BENCHMARK](THROUGHPUT_BENCHMARK.md). Selected observations được kiểm dedup lần nữa sau redaction chỉ để phát hiện trùng; redaction không thay thế input synthetic hoặc tạo điều kiện loại local pool.

Các artifact privacy cũ vẫn được giữ làm bằng chứng lịch sử: 208.677 IDs, 21 shards, 391 ICFD greeting snapshots theo grammar đóng. Chúng không còn là pool selection hiện tại và không được dùng để giới hạn ICFD train. Redaction utility vẫn phục vụ hiển thị review và dữ liệu thật; không xóa nguồn/canonical hay ghi đè annotation cũ.

CSID archive vẫn thiếu license dữ liệu được xác minh; ViScamDial vẫn giới hạn peer review. Quyền truy cập gated/public không tự mở quyền thương mại hoặc training. Provider output training permission giữ `UNCONFIRMED_DO_NOT_EXPORT`; AI proposals và AI QA không là human gold, không tự vào training/export.

Source conversations, proposals, rationale text và auth material ở ignored private storage. Chỉ code, checksum và kết quả tổng hợp được commit.
