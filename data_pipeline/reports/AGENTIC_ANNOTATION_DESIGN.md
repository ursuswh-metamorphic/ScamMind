# Agentic annotation — thiết kế tích hợp

Tự triển khai trên ETSA, không sao chép source hai repo chưa rõ license. Reference snapshots/sha256 được ghi trong results/agentic_reference_review.json; bản source chỉ ở ignored private. Không triển khai dashboard mới, không thay canonical/external CSID schema, next_utterance hoặc ViCSA.

A/B nhận observed context và rubric/schema trong hai phiên ephemeral độc lập. Reviewer xem các proposal và rationale gốc sau blind annotation, đánh giá claim theo ngữ nghĩa. Single+reviewer mặc định; dual+arbiter cho calibration và flags rủi ro. Arbiter chỉ nhận subset bất đồng và được abstain. Mọi bất đồng qua arbitration vẫn vào human audit; ACCEPTED_PROPOSAL chỉ là proposal AI qua kiểm tra, không là gold.

SQLite transactions khóa batch owner/lease, stage cache, exact ID coverage và atomic merge. Budget reservation trước mọi attempt; mặc định 2 workers, hỗ trợ tối đa 8 workers và 25 records/batch, retry transient tối đa 2. Policy refusal/auth/usage limits không bị retry để vượt hạn mức. Call bị ngắt mà usage không rõ giữ charge reservation, không tự gọi lại. Token cap dùng reservation và actual usage khi có; provider có thể vượt reservation trong một call đang chạy, khi đó dừng calls mới và báo overrun, không claim hard server token cap.

Benchmark dùng script hiện có, tái sử dụng CodexBackend, validators và private SQLite Store. Profile 8 × 25 chạy single annotator với reasoning low, shared deadline 240 giây, checkpoint từng batch; QA 20 proposals cần kiểm chứng được đo riêng. Local selection không dùng privacy manifest/redaction/closed grammar. ICFD synthetic egress cần terms, release checksum và source-bound payload; PII thật luôn local-only. Chi tiết chính sách và số lượng hiện tại tại PII_AND_PROCESSING_RIGHTS.md và THROUGHPUT_BENCHMARK.md.

Codex chạy bằng login hiện tại, read-only, enabled_tools=[], không app/plugin/shell/web và không sao chép OAuth. Codex CLI gọi dịch vụ ngoài; không gọi nó là local inference. Provider protocol cho phép backend local open-weight do dự án tích hợp sau. Không đọc token/auth file, không API fallback, không bypass sandbox.

- [Semantic calibration/review principles](https://github.com/xixiaxibro/semantic-batch-annotation-skill).
- [Consensus/checkpoint reference](https://github.com/stardustai/annotation-pipeline-skill).
- [Official non-interactive CLI](https://developers.openai.com/codex/noninteractive) và [SDK](https://developers.openai.com/codex/sdk).
- [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/): không suy diễn quyền dùng output để phát triển model khác; output_training_permission vẫn UNCONFIRMED_DO_NOT_EXPORT.
- [ICFD data terms](https://github.com/SPELLAILab/ICFD-31k/blob/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md): defensive research; quyền review local không tự thay xác nhận external processing/PII theo từng snapshot.
