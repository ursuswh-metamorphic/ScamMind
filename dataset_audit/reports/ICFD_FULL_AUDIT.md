# ICFD Full Audit — trạng thái chưa hoàn tất

Ngày kiểm tra: 2026-12-02T10:56:07.217000+00:00. **Không có full audit được xác nhận ở lần chạy này.** Không dùng tên báo cáo để ngụ ý đã tải hoặc kiểm đủ dữ liệu.

| Kiểm tra | Kết quả |
|---|---|
| CLI được cài | huggingface-cli whoami (installed legacy equivalent) |
| CLI execution | BLOCKED_BY_OS_POLICY; WinError 4551 |
| SDK whoami | NOT_LOGGED_IN_OR_INVALID_SESSION |
| Full release access | DENIED_OR_UNAVAILABLE; HTTP 401 |
| Active SDK cache file last modified | 2025-07-01T07:59:11.460007+00:00 |
| Full source/chunks/splits | UNVERIFIED |
| Full corpus CSID-usable count | UNVERIFIED; không phải 0, 31000 hoặc 1111071 |

Chỉ dùng SDK-managed cached credentials; không mở/in/lưu token. HTTP 401 không đủ để phân biệt chưa đăng nhập với phiên không còn hợp lệ. CLI legacy bị Windows Application Control chặn; SDK là phương thức API độc lập, không sửa/bỏ chính sách hệ điều hành. Không tự chấp thuận điều kiện hoặc lấy credential từ browser.

Người dùng cần chạy `hf auth login` trong terminal riêng. Nếu CLI chưa có, có thể đăng nhập tương tác bằng Python đã cài: `python -c "from huggingface_hub import login; login()"`. Không gửi token vào chat. Tự xem và chấp thuận [điều kiện truy cập](https://huggingface.co/datasets/rishia2220/icfd-31k) nếu được yêu cầu. Sau đó chạy `scripts/icfd_access_v2.py`, `scripts/download_icfd_full_v2.py`; full profiling vẫn cần dựa trên schema được tải thật, chưa được đánh dấu hoàn tất.

Người dùng đã báo đăng nhập/chấp thuận, nhưng kiểm tra lại tại local SDK vẫn HTTP 401. `hf_session_diagnostics_v2.json` chỉ ghi presence flags/status, không chứa token. Không có HF_TOKEN/HUGGING_FACE_HUB_TOKEN environment override; active cache file vẫn có timestamp 01/07/2025 ở lần kiểm tra này. Vì vậy cần xác minh login bằng đúng interpreter mà audit sử dụng, không chỉ browser hoặc môi trường khác:

```powershell
& 'C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe' -c "from huggingface_hub import login; login()"
& 'C:\Users\USER\AppData\Local\Programs\Python\Python312\python.exe' -c "from huggingface_hub import HfApi; print(HfApi().whoami()['name'])"
```

Chỉ metadata công khai được kiểm tra không dùng token; file gated luôn dùng phiên SDK đã lưu. Không xem giá trị credential, không tìm token trong browser và không chấp thuận terms thay người dùng. Sau acquisition, chạy `inspect_icfd_release_v2.py` để khám phá schema thật trước full profiling; script từ chối chạy nếu access chưa GRANTED.

## Bằng chứng đã có và tái sử dụng

Không audit lại public examples đã xác minh: 20 source conversations, 20 session IDs, 927 chunks (505 normalized texts; 422 duplicate-excess trong cumulative chunks; không shared hash qua session IDs), 240 source turns, 0 timestamp-order violations. Các counts này chỉ cho public GitHub examples, không đại diện HF full-release hoặc train/test leakage. Xem `icfd_public_examples.json` và `icfd_public_chunk_duplicates.json`. Không suy từ 20 ví dụ ra độ đúng temporal rationale toàn bộ.

## Task-specific usage và license

[LICENSE-DATA.md](https://github.com/SPELLAILab/ICFD-31k/blob/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md) áp dụng cả examples/annotations: defensive research/education, cấm tạo scam scripts/offensive systems, commercial deployment cần written permission; MIT software không thay data terms.

- T1: defensive detection research phù hợp mục đích được mô tả, nhưng full-data access/quality vẫn chưa PASS.
- T2: next-utterance prediction để cảnh báo phòng vệ là mục tiêu của dự án; điều khoản cấm scam-script generation cần được tác giả làm rõ cho output/finetuning này. Không tự kết luận rằng tên “defensive” mặc nhiên cho phép mọi generative output. Audit không sinh utterance; chưa train hoặc chạy inference.
- T3: existing rationale chỉ là source annotation. Cần kiểm timestamp/observed evidence; final full-call rationale không dùng tại earlier prefix; chunk rationale không mặc nhiên human-verified.
- Hackathon/public weights/commercial deployment: chưa được clear; đặc biệt commercial cần văn bản từ tác giả.

## Những kiểm tra bắt buộc sau access

Checksum/manifest/release_summary actual counts; source IDs và split namespace; source→chunk joins; original conversation grouping giữa train/validation/test/cross-domain; duplicate texts và shared scenarios; transcript speaker roles/ordering; label semantics và rationale provenance; prefix evidence không dùng future; source-defined actual caller next; map đủ CSID fields không tạo target rỗng. Kết quả phải tách unique source conversations và instruction/chunk counts. Cho tới lúc đó: **RESERVE, không thuộc recipe v1, training BLOCKED**.
