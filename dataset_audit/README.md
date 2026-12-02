# Vietnamese ScriptMind — Dataset Audit & Selection

Ngày audit: 02/12/2026. Báo cáo tiếng Việt; chỉ audit/selection, chưa normalization/training.

**V2:** đọc [FINAL_DATASET_SELECTION_V2.md](reports/FINAL_DATASET_SELECTION_V2.md). Cấu hình đề xuất duy nhất: CSID → CSID-VN planned → ViScamDial core, đều chưa được phê duyệt training. ICFD full access, CSID source/target/rights review, ViScamDial permission/rationales và independent Vietnamese test còn thiếu; không tuyên bố audit/selection đã hoàn tất.

V2 không chạy lại toàn bộ V1. Để tái lập phần bổ sung: `icfd_access_v2.py` (không in token), `csid_source_probe_v2.py`, `download_laworder_v2.py`, `inspect_laworder_schema_v2.py`, `csid_lineage_v2.py`, `bridge_lineage_v2.py`, `selection_v2.py`, `validate_selection_v2.py`. Chỉ chạy `download_icfd_full_v2.py` sau khi người dùng tự login/chấp thuận terms; acquisition không đồng nghĩa đã full-profiled. HF SDK cần `huggingface_hub` (môi trường đã có 0.32.3). `paper_provenance_v2.py` là kiểm tra tùy chọn bằng `pypdf` từ bundled runtime; text extract giữ private. `v2_checksums.py` ghi hash raw mới mà không commit raw. V1 scripts/reports/results vẫn giữ để truy vết.

Đọc [FINAL_DATASET_SELECTION.md](reports/FINAL_DATASET_SELECTION.md) để xem quyết định, sáu bảng tổng hợp và ba phương án dữ liệu. Phương pháp, hạn chế và nguồn ở [DATASET_AUDIT_REPORT.md](reports/DATASET_AUDIT_REPORT.md).

## Chạy lại

Python 3.12, `numpy`, `pandas`, `matplotlib`, `pyarrow==19.0.1`, `tokenizers`. MinHash local không cần SciPy/datasketch.

```powershell
python dataset_audit/scripts/acquire.py
python dataset_audit/scripts/download_data.py
python dataset_audit/scripts/run_audit.py
python dataset_audit/scripts/acquire_tokenizer.py
python dataset_audit/scripts/supplements.py
python dataset_audit/scripts/make_reports.py
python dataset_audit/scripts/validate.py
```

Đặt `CSID.zip` ở workspace root. Acquisition chỉ đọc public endpoints, không dùng token, không chấp thuận gated terms. Raw được tải theo revision và không ghi đè. `raw/`, `private/`, `.deps/` và ZIP bị Git ignore; không commit raw hoặc private review samples.

`configs/audit_config.yaml` ghi cấu hình của lần audit; constants hiện nằm trong scripts, chưa hỗ trợ runtime override YAML. Script dùng file paths tuyệt đối theo vị trí scripts. Libraries local tùy chọn ở `.deps/`; không cần khi đã cài dependency tương thích vào interpreter.

## Cách đọc

- Statistics exact theo component/version; không cộng variants thành hội thoại độc lập.
- Full CSID shape là completeness của field, không phải expert-verified ground truth.
- N/A/UNVERIFIED khác với 0; planned bridge chưa tồn tại.
- MinHash chỉ chạy sample tối đa 200 mỗi dataset; exact/normalized hash chạy mọi local record.
- Các sample thiếu original ID chỉ được group bằng text proxy; chưa chứng minh độc lập.
- Điểm chất lượng/100 chưa có bằng chứng được để N/A hoặc bound, không tự tạo điểm chuyên gia.
- Figures thể hiện measured counts và giới hạn này; stage scores là editorial preliminary.
- License và privacy gates tách khỏi compatibility. Không có candidate nào được tự động phê duyệt train.

Không có closed-source annotation/generation hoặc gửi raw conversations sang external LLM API. Nguồn public có sẵn có thể mang annotation/synthetic provenance từ closed models; đây là vấn đề cần xét theo policy dự án trước training.
