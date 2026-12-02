# ViScamDial preparation

200 core conversations: 102 scam/98 legit; 672 observed-boundary candidates + 98 benign = 770 canonical review candidates. Tái sử dụng audit 1319 phase/tactic turns, không chuyển thành rationale. Không đọc mastermind plan vào context/evidence, không lưu actual next target. Language naturalness pending, không tự gán điểm. 63 claimed-real examples không dùng independent test. License PEER_REVIEW_ONLY: không cho pilot review/training export trước project permission.

## Kết quả đo trong lượt chạy

```json
{
  "canonical_candidates": 770,
  "conversation_families": 200,
  "valid_schema": 770,
  "invalid_schema": 0,
  "quarantine_records": 0,
  "detection_candidates": 770,
  "rationale_present": 0,
  "evidence_supported": 0,
  "verified": 0,
  "approved": 0,
  "statuses": {
    "SCAM_CANDIDATE": 672,
    "NON_SCAM_CANDIDATE": 98
  },
  "flags": {
    "EMPTY_RATIONALE": 770,
    "SYNTHETIC_PROVENANCE_REVIEW": 770,
    "VIETNAMESE_NATURALNESS_REVIEW": 770
  },
  "split_families": {
    "validation": 28,
    "train": 144,
    "test": 28
  },
  "original_labels": {
    "scam": 672,
    "legit": 98
  },
  "aligned_candidate_labels": {
    "scam": 672,
    "non_scam": 98
  },
  "normalized_gold_labels": 0,
  "pilot": 0,
  "double_pilot": 0
}
```


Verified facts = measured schema/count/invariant checks. Flags tự động không là gold. Human review pending: evidence/semantics/privacy. Estimates: annotation và bridge budgets. Blockers: rights, missing human evidence, original-call lineage và T2 permission. Không có human annotation hoặc model training được thực hiện.

Leakage audit: 98 nhóm observed context trùng exact giữa các split. Family-disjoint không đồng nghĩa text-disjoint hoặc evaluation-ready. Xem results/leakage_checks.json và manifests/exact_overlap_review.json; không tự union generic prefixes hoặc đổi official ICFD split.
