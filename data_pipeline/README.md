# ETSA — internal defensive data preparation

[Training contract P0.5](reports/TRAINING_CONTRACT.md) is the standard for all three datasets: [compatibility audit](reports/DATASET_COMPATIBILITY_REPORT.md), [deterministic cleaning](reports/DATA_CLEANING_REPORT.md), [rubric V2](annotation/rubrics/ANNOTATION_RUBRIC_V2.md), [actual Jev evaluation](reports/JEV_EVALUATION_REPORT.md) and [final readiness](reports/FINAL_PREPARATION_READINESS.md). All 208,677 observations were audited; no complete training example is currently approved. Jev reviewed the saved 200 proposals without new Codex annotation; agreement is not human accuracy.

[Agentic annotation extension](annotation/agentic/README.md) dùng Codex CLI với dataset rights, synthetic provenance, calibration, independent review và checkpoint. Local selection không dùng privacy/redaction/closed-grammar gates; PII thật luôn local-only. [Benchmark thực tế 200 mẫu](reports/THROUGHPUT_BENCHMARK.md) và [eligibility recount](results/throughput_eligibility.json) là kết quả hiện tại; các pilot cũ giữ làm lịch sử, không tự mở training pool.

ETSA dùng nguyên lý evidence/temporal alignment, không tuyên bố novelty hay reproduction Snorkel/ERASER/DEITA. Đã chạy inference annotation bằng Codex; chưa training, bulk translation hoặc generative scam-target export.

```powershell
python -m pip install -r data_pipeline/requirements.txt
python data_pipeline/scripts/run_pipeline.py
python data_pipeline/scripts/run_tests.py
python data_pipeline/scripts/validate.py
python data_pipeline/scripts/check_resume.py
python -m data_pipeline.annotation.review_app
```

Mở [local review](http://127.0.0.1:8765). Xem [annotation guide](annotation/ANNOTATION_GUIDE.md). Raw ở workspace/audit cũ được tái sử dụng, checksum kiểm trước ingest. Config đọc trực tiếp từ bốn YAML; `--config` hỗ trợ path riêng. Seed 42, resume source-transaction theo fingerprint config+code+source. Chạy lại không tải dataset hoặc tạo target mới.

Canonical SQLite, context, annotations, exports ở ignored `private/` và `exports/`. Public manifests chỉ IDs/hashes/gates/counts. Không commit private DB. Review labels/rationales không được tự động coi là gold; evidence IDs do con người chọn. NLI/embeddings không chạy; similarity là CPU ngram/MinHash retrieval, không probability. Threshold và sampled pairs cần adjudication. LESS/Cartography là future only.

SQLite canonical dùng thư mục riêng `ScamMind_ETSA_private` trong system temp (cấu hình `sqlite_work_dir`) để tránh SQLite I/O trên ổ G removable/exFAT; workspace private/active_run.json trỏ đến DB đang dùng. Không xóa cache temp khi đang review. Journal/cache size đọc từ YAML. Không có raw source được chuyển/ghi đè; chỉ canonical representation nội bộ nén được lưu ở workdir này.

ICFD bắt buộc SELECTED_CORE_DEFENSIVE_TASKS; bridge gồm hai planned derivatives; ViScamDial giữ technical target với peer-review gate. `dataset_audit` V2 reports là snapshot cũ; [FINAL_DATA_READINESS](reports/FINAL_DATA_READINESS.md) và `selected_dataset_manifest` ETSA architecture phản ánh quyết định mới.

Pipeline không nhập mọi 3s chunk thành independent instruction. Nó dùng original source annotations; alias marker, invalid timestamps, early NO, source conflicts và future lexical overlap đi vào flags. Source-case metadata chỉ consistency check, không evidence. ViScamDial hidden plans không vào observed context hoặc annotation UI.

Local review là infrastructure, không authenticated multi-user product. Redaction best-effort phải được reviewer kiểm. Pilot chỉ nguồn có review permission và chỉ train families. Training/export vẫn đòi cleared license, privacy, adjudication và source-family split. Không có quyền tự mở các gate bằng cách sửa YAML rồi gọi đó là verified data. Mọi grant phải có bằng chứng ngoài pipeline.

`python -m data_pipeline.annotation.analyze_reviews` tính agreement từ private reviews thực có; không tự promote vào training. Canonical source records vẫn HUMAN_REVIEW_PENDING cho đến một bước import/adjudication được kiểm chứng riêng. Export helper yêu cầu `metadata.approved_tasks` đúng purpose; detection approval không cho rationale hoặc generative targets. API adjudication giữ reviews gốc và không đổi training approval. Pilot dùng bounded train-only reservoir rồi chọn unique families; không phải toàn-corpus human validation hoặc sample đại diện population theo xác suất.
