# Phân tích schema và hợp đồng CSID

Schema raw giữ nguyên. `schema_mapping.csv` liệt kê field path, kiểu, missing rate cấp record, empty-present, số distinct scalar ngắn quan sát được. Categorical nhạy cảm không xuất giá trị. Distinct scalar này không phải cardinality exact của mọi field; text dài bị bỏ khỏi tập giá trị để tránh lộ dữ liệu.

| Nguồn | Input và cấu trúc | T1 | T2 | T3 / rủi ro |
|---|---|---|---|---|
| CSID ZIP | dict `conv_N → record`, `conversation` string, `output` object; `vishing`, `source` metadata | label vishing/non_vishing | next_utterance source-provided cho scam | rationale tồn tại nhưng cần kiểm prefix grounding. Không có verified original-call ID; conv_N là record key |
| ICFD public source | transcript list speaker/text/timestamp_end, session_id, scenario, chunk_level_analysis | final_verdict YES/NO; chunk verdict khác cấp | transcript turn kế tiếp có thật; Agent role cần kiểm từng scenario | final rationale full-call không dùng cho prefix; chunk rationale có timestamp |
| DB03 translate/localization | dialogue list role/content; BothBosu có dialogue_original/dialogue_vietnamese; ConvLab turns list speaker/utterance/utt_idx | một số label là category, không được map mọi số khác 0 thành scam | boundary có thật chưa đủ xác định caller; không lấy defender response | thinking/result có thể bao gồm toàn bộ nhãn/đáp án; không đưa vào input |
| ViScamDial core | history role/text/current_phase/tactic_hint; conversation_id; outcome; caller_card.is_scam | outcome scam/legit, đối chiếu caller_card | caller turn có thật; giữ thời gian history | mastermind_plan biết tương lai, không phải rationale grounded; phase/tactic là metadata |
| subset_real | label string, turns list string | phải xác minh semantics label | speaker absent, không tự suy role từ alternating string | không có rationale prefix; real claim chưa provenance-verified |
| DT02 | dialogue string A/B, type, label int, output string | 0/1 có sẵn | A/B không chứng minh caller identity | output là explanation toàn cuộc gọi; không tự gán tại mọi prefix |
| PhoFraudDetect | CSV Hội thoại; mở rộng thêm Hoi_thoai_mo_rong, Variant, Original_Index | Label 0/1 | text boundaries không nhất quán; cần role kiểm chứng | không có direct rationale; Original_Index expansion và augmentation có namespace khác |
| DB04 | messages JSON-encoded string list role/speaker/content; id/source_dataset/source_pool | should_trigger_scam_defense không tương đương scam | response_text là phòng vệ | explanation/reasoning_trace là agent policy reasoning, không direct criminal intent |
| REF01 | raw gated; schema từ card không verified | chưa đếm | single-message corpus theo card, không chứng minh multi-turn targets | evidence spans/red flags tham khảo; không phải CSID rationale field |

Không có timestamp không đồng nghĩa không có ordering: list order và utt_idx cho thấy thứ tự lưu trữ, chưa chứng minh full-call completeness. Ngoài các dataset có explicit source IDs, số hội thoại độc lập để split vẫn UNVERIFIED.

Ví dụ schema đã bỏ toàn bộ nội dung, không phải sample training được sinh:

```json
{"<record_id>":{"conversation":"<WITHHELD>","output":{"label":"vishing","next_utterance":"<WITHHELD>","rationale":"<WITHHELD>"},"vishing":"vishing","source":"voice_phishing"}}
```

Hợp đồng đích vẫn `conversation` + `output`; scam gồm label/next_utterance/rationale, non_scam chỉ label. Audit không tạo normalized training data. `source`, type/category, phase, tactic, reasoning và gold output phải bị loại khỏi input khi thực hiện normalization được duyệt sau này. Không phát sinh task scam-type classification.
