# Agentic annotation cho ETSA

Module tạo **proposal phòng vệ**, giữ nguyên nguồn và external CSID contract. Không có training export, scam utterance generation hoặc API fallback. Codex CLI dùng dịch vụ ngoài qua login hiện tại, không là local inference.

[Throughput benchmark 200 / 240 seconds](../../reports/THROUGHPUT_BENCHMARK.md) ghi kết quả preflight thực tế. Script `python data_pipeline/scripts/benchmark_annotation_throughput.py` chỉ kiểm dữ liệu và ghi báo cáo; không gọi model. Khi chưa đủ 200 unique non-greeting inputs đã được clearance, nó ghi `BLOCKED_BEFORE_DISPATCH` và exit nonzero, không thay bằng input lặp hoặc suy ra throughput giả.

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

`privacy-prepare` kiểm terms, phát hiện/redact PII local, tạo 21 shard manifest theo toàn bộ 208.677 sample ID và snapshot private riêng. `prepare` chỉ chọn train families theo source, weak label, family, length, observation stage và flags; không gửi dữ liệu. Khi đã có privacy manifest hoàn chỉnh, nó chỉ đọc lại các source ID có certificate để kiểm source hash, source family/split và payload hash. Initial budgets CSID/ICFD/ViScamDial là 30/50/30. Khi không có payload đủ điều kiện, `calibrate` gọi model **0 lần**.

CSID chưa xác thực license của ZIP; ViScamDial vẫn anonymous-peer-review-only nên external processing giữ BLOCKED. ICFD có published defensive-research scope và tuyên bố identifiers là synthetic. Theo chỉ dẫn của người dùng, mode `conditional_verified_terms` chỉ cho xét các snapshot deidentified dùng cho nghiên cứu phòng vệ trong Codex. Đây là đánh giá vận hành có giới hạn, không là blanket grant cho thương mại, redistribution, training hoặc mọi API processing. Đặt `external_processing=false` vẫn là hard deny.

Automatic certificate không dùng regex đơn thuần để tuyên bố mọi text sạch PII: chỉ chấp nhận grammar hữu hạn của greeting/low-information contexts ngắn, ASCII và các placeholder đã redact; mọi free text khác vẫn cần entity/privacy review. Rationale nguồn bị withheld nếu không thuộc tập template an toàn hữu hạn. Không xóa/sửa source rationale hoặc coi withheld là gold rỗng. Chứng nhận này là AUTOMATED_CLOSED_CONTEXT_CLEARED, không HUMAN_VERIFIED. Các mẫu này thiên lệch về prefix ngắn, không đại diện corpus hoặc thay đánh giá chất lượng annotation đầy đủ.

Config runtime: [annotation.yaml](../configs/annotation.yaml). Rubric draft: [ANNOTATION_RUBRIC.md](../rubrics/ANNOTATION_RUBRIC.md). Provider protocol trong `provider.py` có thể được triển khai bằng local open-weight model với license phù hợp; chưa có local model được cài hoặc chạy trong bước này.

Để mở một pilot nguồn, người có thẩm quyền phải xác minh quyền review/external processing và ghi bằng chứng thật vào permission config. Redact snapshot trước khi dùng; không sửa raw. Người kiểm PII phải ghi clearance trong ignored `data_pipeline/private/agentic/clearances.json`:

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
