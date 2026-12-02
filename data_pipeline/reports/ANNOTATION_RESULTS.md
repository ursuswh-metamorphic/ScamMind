# Kết quả annotation

| Dataset | Processed | Original Accepted (proposal) | AI Proposals | Conflicts | Needs Review | Human Verified | Pilot status |
|---|---|---|---|---|---|---|---|
| CSID | 0 | 0 | 0 | 0 | 0 | 0 | BLOCKED |
| ICFD | 50 | 0 | 50 | 0 | 50 | 0 | CALIBRATION_NEEDS_HUMAN_REVIEW |
| ViScamDial | 0 | 0 | 0 | 0 | 0 | 0 | BLOCKED |

| Strategy / Scope | Agreement | Grounding Quality | JSON Validity | Observed Tokens | Provider Runtime Seconds |
|---|---|---|---|---|---|
| dual_arbiter / ICFD permitted calibration | 1.0 | Human correctness N/A; low-information subset | 1.0 | 259837 | 650.062 |
| dual_arbiter / harmless fixture smoke | 1.0 | Human correctness N/A; AI reviewer only | 1.0 | 43773 | 55.218 |

Mẫu HUMAN_REVIEW do lỗi/bất đồng và stratified audit lưu private; không đồng nhất blocked candidates với processed samples. Các proposal/rationale nguồn/response chỉ lưu private SQLite. Canonical vẫn HUMAN_REVIEW_PENDING; không tự nhập proposal vào approved pool. Original Accepted trong bảng là đề xuất KEEP_ORIGINAL, không chứng minh annotation nguồn đúng. Human Verified thực tế hiện 0.

AI Proposals là internal review proposals, không phải số rationale đã hoàn thiện. Pilot hiện chỉ có low-information prefixes; decision log ghi A/B đều insufficient_evidence trên 50 mẫu. Kappa N/A vì chỉ có một nhãn được chọn. Agreement 100% và evidence agreement không là accuracy hoặc human grounding. Xem AGENTIC_CALIBRATION_DECISION_LOG.md; không mở rộng production.

Xem agentic_calibration_plan.json để biết lý do chặn không loại trừ nhau. Usage từ turn.completed được đo riêng với reservation của calls usage unknown. Provider Runtime Seconds là tổng thời gian từng call, không phải wall time của hai workers chạy song song. Không quy đổi ChatGPT quota sang USD khi chưa có bảng giá/cách tính áp dụng. model_id codex:cli-default chỉ là alias cấu hình khi CLI không trả backend model ID; không tuyên bố đã xác minh danh tính model phía dịch vụ.

Tổng usage đo được (mọi phiên bản run, không gồm test double):

```json
{
  "cli_invocations": 25,
  "known_actual_tokens": 407101,
  "input_tokens": 372188,
  "cached_input_tokens": 32128,
  "output_tokens": 34913,
  "unknown_usage_attempts": 0,
  "provider_seconds": 841.078,
  "scope": "All persisted Codex run versions in this private project ledger; includes earlier smoke before abstention-routing fix; test doubles excluded"
}
```

Live smoke gần nhất, tách biệt nguồn dataset:

```json
{
  "run_id": "b183509e3b0eaa64a4df1447240bd640a41609604686f936a13c09ba468482c0",
  "phase": "smoke",
  "strategy": "dual_arbiter",
  "source_fingerprint": "harmless-fixtures-only",
  "rubric_hash": "85b3b255807dfdfad02668d231d29b43b92d6100b4b2021f2cd8bf768cdec35b",
  "rubric_version": "1.0",
  "selected": 4,
  "processed": 4,
  "sources": {
    "FIXTURE": {
      "selected": 4,
      "processed": 4,
      "original_accepted": 0,
      "ai_proposals": 4,
      "conflicts": 0,
      "needs_review": 4,
      "human_verified": 0
    }
  },
  "states": {
    "HUMAN_REVIEW": 4
  },
  "label_agreement": 1.0,
  "cohens_kappa": null,
  "kappa_distribution_allows": false,
  "paired_annotations": 4,
  "mean_evidence_jaccard": 1.0,
  "ai_reviewer_grounding_accept_rate": 1.0,
  "unsupported_claim_flag_rate": 0.0,
  "future_information_flag_rate": 0.0,
  "rationale_correctness_human": null,
  "grounding_quality_human": null,
  "json_schema_validity": 1.0,
  "evidence_boundary_failures": 0,
  "provider_calls": 3,
  "known_actual_tokens": 43773,
  "unknown_usage_attempts": 0,
  "reserved_or_observed_tokens_charged": 43773,
  "provider_runtime_seconds": 55.218,
  "cost_usd": null,
  "cost_note": "ChatGPT-managed CLI; no API fallback or inferred dollar price",
  "independence": "Independent ephemeral runs of the same configured model; not independent model knowledge or human truth",
  "model_ids_observed": [
    "codex:cli-default"
  ],
  "model_identity_note": "codex:cli-default is a configured alias, not a verified backend model ID when CLI omits it",
  "errors": {},
  "all_batches_terminal": true,
  "training_approved": 0,
  "calibration_budget_coverage": {},
  "engineering_targets_met": false,
  "production_authorized": false
}
```
