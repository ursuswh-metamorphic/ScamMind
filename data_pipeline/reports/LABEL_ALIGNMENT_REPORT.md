# Evidence-aware labels

Runtime mapping chỉ tạo candidate. ICFD YES/NO không thành gold vô điều kiện: early NO từ fraud source abstain, scenario/verdict tension conflict, policy-to-scam semantics review required. Normalized label luôn null trước human adjudication và các gates. ABSTAIN/CONFLICT/REVIEW_REQUIRED là internal statuses, không output classes. CSID và ViScamDial cũng chỉ source candidates, không auto gold.

## Kết quả đo trong lượt chạy

```json
{
  "CSID": {
    "original_labels": {
      "non_vishing": 11356,
      "vishing": 11356
    },
    "aligned_candidate_labels": {
      "non_scam": 11356,
      "scam": 11356
    },
    "statuses": {
      "NON_SCAM_CANDIDATE": 11356,
      "SCAM_CANDIDATE": 11356
    },
    "normalized_gold_labels": 0
  },
  "ICFD": {
    "original_labels": {
      "NO": 116800,
      "YES": 68390,
      "None": 3,
      "Payment details shared": 1,
      "Ongoing threats and impersonation": 1
    },
    "aligned_candidate_labels": {
      "scam": 65773,
      "non_scam": 82368
    },
    "statuses": {
      "ABSTAIN": 31491,
      "REVIEW_REQUIRED": 148141,
      "CONFLICT": 5563
    },
    "normalized_gold_labels": 0
  },
  "ViScamDial": {
    "original_labels": {
      "scam": 672,
      "legit": 98
    },
    "aligned_candidate_labels": {
      "scam": 672,
      "non_scam": 98
    },
    "statuses": {
      "SCAM_CANDIDATE": 672,
      "NON_SCAM_CANDIDATE": 98
    },
    "normalized_gold_labels": 0
  }
}
```


Verified facts = measured schema/count/invariant checks. Flags tự động không là gold. Human review pending: evidence/semantics/privacy. Estimates: annotation và bridge budgets. Blockers: rights, missing human evidence, original-call lineage và T2 permission. Không có human annotation hoặc model training được thực hiện.

Leakage audit: 98 nhóm observed context trùng exact giữa các split. Family-disjoint không đồng nghĩa text-disjoint hoặc evaluation-ready. Xem results/leakage_checks.json và manifests/exact_overlap_review.json; không tự union generic prefixes hoặc đổi official ICFD split.
