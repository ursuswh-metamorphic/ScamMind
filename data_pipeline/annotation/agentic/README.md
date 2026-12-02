# Agentic annotation cho ETSA

Module tạo **proposal phòng vệ**, giữ nguyên nguồn và external CSID contract. Không có training export, scam utterance generation hoặc API fallback. Codex CLI dùng dịch vụ ngoài qua login hiện tại, không là local inference.

[Throughput benchmark 200 / 240 seconds](../../reports/THROUGHPUT_BENCHMARK.md) ghi lần chạy thực tế và QA tách riêng. `python data_pipeline/scripts/benchmark_annotation_throughput.py` chỉ recount/chọn dữ liệu, không gọi model; thêm `--run` để thực thi 8 batches × 25, tối đa 8 workers, single annotator, reasoning low, checkpoint từng batch và shared deadline 240 giây. Không thay bằng input lời chào lặp hoặc mô phỏng throughput. QA độc lập chỉ chạy trên 20 proposals phân tầng cần kiểm chứng và không là human gold.

```powershell
python -m data_pipeline.annotation.agentic doctor
python -m data_pipeline.annotation.agentic privacy-prepare
python -m data_pipeline.annotation.agentic prepare
python -m data_pipeline.annotation.agentic smoke --fixture-provider
python -m data_pipeline.annotation.agentic smoke
python -m data_pipeline.annotation.agentic calibrate --round 1
python data_pipeline/scripts/run_tests.py
python data_pipeline/scripts/check_agentic_resume.py
```

`smoke --fixture-provider` là test double, token numbers là fixtures, không là provider usage. `smoke` gọi Codex thật với bốn câu vô hại có hash cố định. Không dùng smoke hoặc fixtures để mở production. Chạy lại cùng config/rubric/code/source giữ run ID và checkpoint; không lặp model calls đã thành công.

`prepare` chọn train families local theo dataset permission, leakage prevention, dedup và quality, không gửi dữ liệu. Không dùng Privacy Filter, closed grammar, PII redaction hoặc Privacy Manifest làm điều kiện loại local. Initial calibration budgets CSID/ICFD/ViScamDial vẫn 30/50/30; benchmark dùng 200 ICFD. `privacy-prepare` là công cụ redaction/manifest lịch sử và tùy chọn, không là bước bắt buộc trước local selection. Khi không có payload đủ điều kiện external, `calibrate` gọi model **0 lần**.

CSID chưa xác thực license của ZIP; ViScamDial vẫn anonymous-peer-review-only nên external processing giữ BLOCKED. ICFD có published defensive-research scope và tuyên bố identifiers là synthetic. Mode `verified_synthetic_release` kiểm terms, SHA-256 các source shards và tái dựng payload được chọn từ nguồn, không giới hạn ở 391 greetings cũ. PII thật có bằng chứng luôn local-only. Đây không là blanket grant cho thương mại, redistribution hoặc training. Đặt `external_processing=false` vẫn là hard deny.

391 automatic closed-context certificates thuộc pilot lịch sử, không là điều kiện selection hiện tại. Redaction vẫn có thể dùng để hiển thị review và bảo vệ dữ liệu thật; regex hits trong nguồn synthetic không tự chứng minh PII thật. Raw/canonical và original labels/rationales được giữ nguyên. Benchmark annotation/reviewer không thấy source labels/rationales hoặc future context.

Config runtime: [annotation.yaml](../configs/annotation.yaml). Rubric draft: [ANNOTATION_RUBRIC.md](../rubrics/ANNOTATION_RUBRIC.md). Provider protocol trong `provider.py` có thể được triển khai bằng local open-weight model với license phù hợp; chưa có local model được cài hoặc chạy trong bước này.

Các nguồn chưa có verified synthetic provenance vẫn cần bằng chứng quyền và clearance phù hợp trước external processing; PII thật chỉ xử lý local. Workflow clearance lịch sử (không bắt buộc cho ICFD verified synthetic) lưu trong ignored `data_pipeline/private/agentic/clearances.json`:

```json
{"records":[{"sample_id":"<canonical hash>","provider":"codex","status":"HUMAN_REDACTION_CLEARED","payload_sha256":"<clearance_digest(record)>","privacy_reviewer":"<reviewer>","reviewed_at":"<review time>","evidence_reference":"<documented clearance>"}]}
```

`permissions.clearance_digest` khóa observed turns, source rationale được phép chia sẻ và revision; auto certificate còn khóa source hash, source fingerprint và hash policy code. Thay đổi payload/policy làm grant hết hiệu lực. Human clearance vẫn cần cho nội dung tự do chưa được kiểm chứng. Không bật quyền bằng placeholder hoặc chỉ để vượt gate. Tool không cấp quyền thay tác giả dữ liệu. Với provider output, training-use permission vẫn `UNCONFIRMED_DO_NOT_EXPORT`.

Hai vòng calibration độc lập phải đạt engineering targets; lead ghi decision log đúng rubric hash, xác nhận không đổi định nghĩa và không còn boundary case chưa giải quyết. Dùng `freeze --run-ids <round1> <round2> --lead-decision <private JSON>` với `decision_reference`, `rubric_hash`, `label_definitions_changed=false`, `unresolved_boundary_cases=false`. Tool kiểm lại checkpoint/rubric/config/code/provider/source, không tin một cờ PASS trong YAML. `production` chỉ chọn các train families khác calibration, tối đa budget đã cấu hình. Thay rubric hoặc code cốt lõi làm freeze mất hiệu lực. Không có freeze hợp lệ thì production dừng trước model call.

Mỗi nguồn tham gia phải đủ initial calibration budget đã cấu hình; thiếu mẫu không tự hạ ngưỡng. Freeze chỉ có hiệu lực cho các nguồn hoàn tất tất cả vòng cần thiết. Fixture/test-double runs không thể thỏa điều kiện này. Mọi lệnh inference của CLI kiểm ChatGPT-managed login trước khi gọi provider.

Mặc định single annotator + independent reviewer; calibration/high-risk dùng dual annotation và arbiter chỉ cho bất đồng thật. Joint abstention chuyển human review. Hai lượt của cùng model không phải hai nguồn tri thức độc lập; AI review không là human truth. Những proposal đã ACCEPTED_PROPOSAL vẫn không có training approval.

SQLite `private/agentic/checkpoints.sqlite` lưu source snapshots, stage outputs, decision/error logs và usage. Journal DELETE phù hợp các batch nhỏ trên workspace hiện tại. Mỗi call được reserve budget trước, usage không rõ giữ reservation; timeout/refusal/usage-limit không bị gọi lại để vượt gate. Max calls đếm CLI invocations; CLI có cơ chế retry nội bộ riêng. Token reservation không là hard server output-token cap: overrun của call đang chạy được ghi và chặn calls mới.

Drift audit mỗi 4 batches trong cùng source/weak-label strata; pause nhận batch mới và chuyển proposals đã chấp nhận sang human audit khi có signal. Audit queue gồm mọi HUMAN_REVIEW và sample phân tầng. Proposal tích hợp vào **review app hiện có**, chỉ xem sau blind label (hoặc bởi adjudicator); smoke/stale fingerprints không được đưa vào dataset review queue. Human decisions và annotation nguồn không bị ghi đè.

Aggregate reports ở `data_pipeline/reports/{AGENTIC_ANNOTATION_DESIGN,CALIBRATION_REPORT,ANNOTATION_RESULTS,QUALITY_CONTROL_REPORT}.md`. Source/annotation text và credentials không nằm trong public artifacts. Báo cáo token usage phân biệt run mới nhất với tổng các phiên bản smoke trước đó. Backend model ID có thể không được CLI trả về; `codex:cli-default` khi đó chỉ là alias, không là model identity đã xác minh.
