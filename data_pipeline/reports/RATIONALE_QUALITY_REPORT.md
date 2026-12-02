# Rationale verification

Deterministic evidence ID/boundary, empty/generic/duplicate/hidden metadata/granularity/conciseness checks. Future-exclusive ngram chỉ lexical flag. Không có local NLI model chạy; không infer entailment/sufficiency từ overlap. Groundedness, specificity, sufficiency, label consistency, temporal validity và defensive relevance cần reviewer. Evidence-supported/verified hiện 0 vì source chưa có evidence IDs đã adjudicate.

## Kết quả đo trong lượt chạy

```json
{
  "CSID": {
    "rationale_present": 11356,
    "evidence_supported": 0,
    "verified": 0,
    "flags": {
      "EMPTY_RATIONALE": 11356,
      "ORIGINAL_CALL_LINEAGE_UNRESOLVED": 14729,
      "SPEAKER_SEGMENTATION_UNVERIFIED": 22712,
      "EVIDENCE_ANNOTATION_REQUIRED": 11356,
      "DUPLICATE_RATIONALE_REVIEW": 3876,
      "CONCISENESS_REVIEW": 1
    }
  },
  "ICFD": {
    "rationale_present": 185159,
    "evidence_supported": 0,
    "verified": 0,
    "flags": {
      "EARLY_NO_NOT_CONFIRMED_BENIGN": 29416,
      "EVIDENCE_ANNOTATION_REQUIRED": 185159,
      "POLICY_TO_SCAM_SEMANTICS_UNVERIFIED": 148141,
      "ANNOTATION_AFTER_CALL": 1452,
      "POSSIBLE_FUTURE_INFORMATION": 5014,
      "EMPTY_OBSERVATION": 2071,
      "DUPLICATE_RATIONALE_REVIEW": 89597,
      "LABEL_SOURCE_CONFLICT": 5563,
      "EMPTY_RATIONALE": 36,
      "UNORDERED_SOURCE": 111,
      "CANONICAL_ALIAS_USED": 24,
      "INVALID_ANNOTATION_RECORD": 1,
      "INVALID_TIMESTAMP": 22,
      "SPEAKER_ROLE_REVIEW": 53,
      "INVALID_SOURCE_TIMESTAMP": 22
    }
  },
  "ViScamDial": {
    "rationale_present": 0,
    "evidence_supported": 0,
    "verified": 0,
    "flags": {
      "EMPTY_RATIONALE": 770,
      "SYNTHETIC_PROVENANCE_REVIEW": 770,
      "VIETNAMESE_NATURALNESS_REVIEW": 770
    }
  }
}
```


Verified facts = measured schema/count/invariant checks. Flags tự động không là gold. Human review pending: evidence/semantics/privacy. Estimates: annotation và bridge budgets. Blockers: rights, missing human evidence, original-call lineage và T2 permission. Không có human annotation hoặc model training được thực hiện.

Leakage audit: 98 nhóm observed context trùng exact giữa các split. Family-disjoint không đồng nghĩa text-disjoint hoặc evaluation-ready. Xem results/leakage_checks.json và manifests/exact_overlap_review.json; không tự union generic prefixes hoặc đổi official ICFD split.
