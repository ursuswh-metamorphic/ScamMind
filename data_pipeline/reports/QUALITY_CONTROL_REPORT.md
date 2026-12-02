# Kiểm soát chất lượng

JSON Schema strict và duplicate-key rejection; exact sample ID coverage; evidence ID tồn tại và trong observation; claim/evidence consistency; non_scam label-only; rationale length; privacy-pattern screening; train-only family sampling; nguyên bản immutable. Scanner regex không xác minh mọi tên/địa chỉ. Automatic certificate chỉ dùng finite closed grammar trên các observed contexts ngắn; mọi free text khác cần entity/privacy review. Rationale nguồn bị withheld khỏi request nếu chưa đủ chứng cứ privacy, không sửa hoặc điền gold rỗng vào raw. Human hoặc automatic certificate đều khóa đúng payload hash/revision và không là training approval.

Independent semantic review đánh giá grounding/temporal/claims; không dùng exact rationale string matching. Đồng thuận giữa cùng model là independent runs, không là hai nguồn tri thức độc lập hoặc human truth. Rationale correctness/human grounding N/A khi chưa human audit.

Drift audit mỗi 4 batches: label distribution, needs-review, unsupported-claim, grounding và evidence-selection rates trong source/weak-label strata. Flag vượt threshold dừng nhận batch mới; các calls đang chạy có thể hoàn tất. Mẫu hiếm, dài, đa ngôn ngữ và mọi HUMAN_REVIEW được đưa vào audit queue. Các threshold là engineering targets chưa calibration; không gọi là xác suất. Rubric hash mismatch làm vô hiệu freeze và yêu cầu review lại batches cũ.

Kết quả test thực có trong results/test_results.json. Browser UI access chưa khả dụng trong chat; luồng tích hợp được kiểm qua loopback HTTP tests, không giả lập screenshot.

- [Semantic calibration/review principles](https://github.com/xixiaxibro/semantic-batch-annotation-skill).
- [Consensus/checkpoint reference](https://github.com/stardustai/annotation-pipeline-skill).
- [Official non-interactive CLI](https://developers.openai.com/codex/noninteractive) và [SDK](https://developers.openai.com/codex/sdk).
- [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/): không suy diễn quyền dùng output để phát triển model khác; output_training_permission vẫn UNCONFIRMED_DO_NOT_EXPORT.
- [ICFD data terms](https://github.com/SPELLAILab/ICFD-31k/blob/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md): defensive research; quyền review local không tự thay xác nhận external processing/PII theo từng snapshot.
