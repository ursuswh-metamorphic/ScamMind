# PII, redaction và quyền xử lý theo sample ID

| Dataset | Canonical IDs | Records with redaction hits | Narrow automatic review eligible | Processing classes |
|---|---|---|---|---|
| CSID | 22712 | 62 | 0 | {'SOURCE_RIGHTS_BLOCKED': 22712} |
| ICFD | 185195 | 156452 | 391 | {'HOLDOUT_NOT_FOR_CALIBRATION': 62450, 'REDACTED_STILL_REQUIRES_ENTITY_REVIEW': 104928, 'ENTITY_REVIEW_REQUIRED': 16076, 'AUTOMATED_DEIDENTIFIED_REVIEW_ELIGIBLE': 391, 'TEMPORAL_CONTEXT_BLOCKED': 1350} |
| ViScamDial | 770 | 770 | 0 | {'SOURCE_RIGHTS_BLOCKED': 770} |

Manifest gồm toàn bộ 208.677 source ID, 21 shard LF/UTF-8 có checksum; chỉ lưu hash, counts, processing class và blockers, không lưu conversation hoặc identity. Private redaction logs có offset, category và entity hash, không lặp lại PII nguyên văn. Raw/canonical được giữ nguyên.

Các count là occurrence trên canonical prefixes, có lặp cùng sự kiện/identity qua nhiều prefix; không là số người hoặc số PII thật. ICFD tự mô tả dữ liệu synthetic, nhưng pipeline vẫn redact email/URL/handle/phone-number/account/government-ID/person/address patterns. Grammar đóng chỉ chứng nhận những ngữ cảnh low-information ngắn đã kiểm bằng allowlist hữu hạn; không phải NER đa ngôn ngữ hoặc privacy clearance cho text bất kỳ. Tên/địa chỉ không được nhận diện hết cần review thêm. Không dùng normalization để xóa dấu vết Unicode/number suffix rồi gọi text là sạch.

ICFD: defensive research scope được kiểm tại terms URL/hash và release card đã pin; external review chỉ có điều kiện cho deidentified snapshots theo chỉ dẫn người dùng. CSID: chưa có license xác thực cho ZIP/source archive. ViScamDial: current README và pinned snapshot vẫn peer-review-only. Không lấy software license hoặc quyền truy cập public/gated làm quyền training/deployment. Provider output training-use permission vẫn chưa xác nhận.

Rationale nguồn không đủ proof riêng tư được WITHHELD_FOR_PRIVACY trong request, không phải source target bị xóa hoặc empty gold. Turn IDs/family/split/labels không đổi trong bản snapshot. Certificate khóa source hash, redacted payload hash, source fingerprint và privacy policy code hash. Chứng nhận tự động không là HUMAN_VERIFIED; 50-family pilot từ subset này không đại diện toàn corpus hay kiểm chứng rationale của các cuộc gọi dài/rủi ro cao.

- [Semantic calibration/review principles](https://github.com/xixiaxibro/semantic-batch-annotation-skill).
- [Consensus/checkpoint reference](https://github.com/stardustai/annotation-pipeline-skill).
- [Official non-interactive CLI](https://developers.openai.com/codex/noninteractive) và [SDK](https://developers.openai.com/codex/sdk).
- [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/): không suy diễn quyền dùng output để phát triển model khác; output_training_permission vẫn UNCONFIRMED_DO_NOT_EXPORT.
- [ICFD data terms](https://github.com/SPELLAILab/ICFD-31k/blob/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md): defensive research; quyền review local không tự thay xác nhận external processing/PII theo từng snapshot.
