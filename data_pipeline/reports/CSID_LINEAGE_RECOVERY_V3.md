# CSID lineage V3

{
  "records": 22712,
  "file_linked_before": 7983,
  "file_linked_after": 7983,
  "benign_source_record_references": 11302,
  "benign_original_calls_recovered": 0,
  "unresolved_records": 14729,
  "ambiguous_near_edges": 7,
  "inherited_multi_file_families_requiring_review": 189,
  "short_generic_candidates_not_merged": 232,
  "retrieval_scope_cap": 1000,
  "split_ready": false,
  "reason": "Source row match or singleton is not proof of independent original call; no semantic-only unions"
}

Source-row matches bổ sung provenance benign nhưng không chứng minh original call. Không promote singleton hoặc similarity thành verified source. Near edges chỉ retrieval/manual queue; MinHash threshold không là probability; chưa human calibration. False merge do generic openings được giảm bằng min chars và không union near candidates. V2 family graph được kế thừa bảo thủ, không claim hết semantic leakage. Benign lineage chưa đủ; split_ready=false. Retrieval cap và scope ghi rõ; không gọi đó là full near-duplicate audit.

## Kết quả đo trong lượt chạy

```json
{
  "metrics": {
    "canonical_candidates": 22712,
    "conversation_families": 15309,
    "valid_schema": 22712,
    "invalid_schema": 0,
    "quarantine_records": 14729,
    "detection_candidates": 22712,
    "rationale_present": 11356,
    "evidence_supported": 0,
    "verified": 0,
    "approved": 0,
    "statuses": {
      "NON_SCAM_CANDIDATE": 11356,
      "SCAM_CANDIDATE": 11356
    },
    "flags": {
      "EMPTY_RATIONALE": 11356,
      "ORIGINAL_CALL_LINEAGE_UNRESOLVED": 14729,
      "SPEAKER_SEGMENTATION_UNVERIFIED": 22712,
      "EVIDENCE_ANNOTATION_REQUIRED": 11356,
      "DUPLICATE_RATIONALE_REVIEW": 3876,
      "CONCISENESS_REVIEW": 1
    },
    "split_families": {
      "quarantine": 14642,
      "validation": 125,
      "train": 417,
      "test": 125
    },
    "original_labels": {
      "non_vishing": 11356,
      "vishing": 11356
    },
    "aligned_candidate_labels": {
      "non_scam": 11356,
      "scam": 11356
    },
    "normalized_gold_labels": 0,
    "pilot": 0,
    "double_pilot": 0
  },
  "overlap": {
    "exact_cross_split_observation_hash_groups": 98,
    "normalized_cross_split_observation_hash_groups": 98,
    "source_id_cross_split_groups": 0,
    "known_family_disjoint": true,
    "prefix_containment": "CSID V2 12046 known edges reused; new near retrieval scoped/capped, not complete semantic audit",
    "cross_lingual_derivatives": "NOT_CREATED; inheritance checks tested, no empirical derivative-independence claim",
    "near_threshold": 0.8,
    "threshold_calibration": "HUMAN_REVIEW_PENDING; not a probability",
    "semantic_independence": "NOT_PROVEN",
    "exact_observation_groups_by_source": {
      "CSID": 0,
      "ICFD": 98,
      "ViScamDial": 0
    },
    "normalized_observation_groups_by_source": {
      "CSID": 0,
      "ICFD": 98,
      "ViScamDial": 0
    },
    "evaluation_ready": false
  }
}
```


Verified facts = measured schema/count/invariant checks. Flags tự động không là gold. Human review pending: evidence/semantics/privacy. Estimates: annotation và bridge budgets. Blockers: rights, missing human evidence, original-call lineage và T2 permission. Không có human annotation hoặc model training được thực hiện.

Leakage audit: 98 nhóm observed context trùng exact giữa các split. Family-disjoint không đồng nghĩa text-disjoint hoặc evaluation-ready. Xem results/leakage_checks.json và manifests/exact_overlap_review.json; không tự union generic prefixes hoặc đổi official ICFD split.
