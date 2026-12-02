# Bridge preparation

Giữ CSID-VN và ICFD-VN planned. Mỗi nguồn budget 100 approved train families là planning estimate, không existing volume. 0 approved nên manifests BLOCKED, target IDs null, translated records 0. LocalTranslationProvider chỉ interface, không provider được gọi. Structural family/split/role/label/evidence QA đã có; semantic consistency và bilingual review vẫn HUMAN_REVIEW_REQUIRED, không giả lập COMET score. Translated khác localized; không đổi nước/tổ chức/hành vi rồi giữ nhãn. Generative targets luôn loại khỏi bridge allowed fields.

## Kết quả đo trong lượt chạy

```json
[
  {
    "derivative": "CSID-VN",
    "source": "CSID",
    "planned_families": 100,
    "approved_source_families": 0,
    "pilot_families": [],
    "status": "BLOCKED",
    "translated_records": 0,
    "source_to_target": []
  },
  {
    "derivative": "ICFD-VN",
    "source": "ICFD",
    "planned_families": 100,
    "approved_source_families": 0,
    "pilot_families": [],
    "status": "BLOCKED",
    "translated_records": 0,
    "source_to_target": []
  }
]
```


Verified facts = measured schema/count/invariant checks. Flags tự động không là gold. Human review pending: evidence/semantics/privacy. Estimates: annotation và bridge budgets. Blockers: rights, missing human evidence, original-call lineage và T2 permission. Không có human annotation hoặc model training được thực hiện.

Leakage audit: 98 nhóm observed context trùng exact giữa các split. Family-disjoint không đồng nghĩa text-disjoint hoặc evaluation-ready. Xem results/leakage_checks.json và manifests/exact_overlap_review.json; không tự union generic prefixes hoặc đổi official ICFD split.
