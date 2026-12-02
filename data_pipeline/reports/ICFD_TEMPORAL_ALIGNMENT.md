# ICFD temporal alignment

Đã verify source checksums và dùng original chunk_level_analysis, gồm deterministic alias review đã ghi transformation flag. 1111071 streaming chunks không nhập như instruction samples; 3 generic streaming rationale skeletons được giữ như rejected-for-T3 evidence từ audit. Invalid timestamps không bị ép thành 0; unordered transcripts không bị cắt thành prefix giả. Final rationale không dùng tại early prefix. Actual ICFD canonical candidates: 185195. Evidence IDs chưa được con người đánh dấu; lexical future-word flags chỉ hỗ trợ review. T2 chỉ compatibility string, không target. Original scenario chỉ consistency metadata, không evidence.

## Kết quả đo trong lượt chạy

```json
{
  "original_annotation_items": 185171,
  "metrics": {
    "canonical_candidates": 185195,
    "conversation_families": 31000,
    "valid_schema": 185195,
    "invalid_schema": 0,
    "quarantine_records": 37054,
    "detection_candidates": 148141,
    "rationale_present": 185159,
    "evidence_supported": 0,
    "verified": 0,
    "approved": 0,
    "statuses": {
      "ABSTAIN": 31491,
      "REVIEW_REQUIRED": 148141,
      "CONFLICT": 5563
    },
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
    },
    "split_families": {
      "cross_domain": 1000,
      "test": 4500,
      "train": 21000,
      "validation": 4500
    },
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
    "normalized_gold_labels": 0,
    "pilot": 50,
    "double_pilot": 10
  }
}
```


Verified facts = measured schema/count/invariant checks. Flags tự động không là gold. Human review pending: evidence/semantics/privacy. Estimates: annotation và bridge budgets. Blockers: rights, missing human evidence, original-call lineage và T2 permission. Không có human annotation hoặc model training được thực hiện.

Leakage audit: 98 nhóm observed context trùng exact giữa các split. Family-disjoint không đồng nghĩa text-disjoint hoặc evaluation-ready. Xem results/leakage_checks.json và manifests/exact_overlap_review.json; không tự union generic prefixes hoặc đổi official ICFD split.
