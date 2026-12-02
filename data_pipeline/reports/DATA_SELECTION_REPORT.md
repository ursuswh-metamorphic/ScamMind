# Quality/diversity selection

Mandatory gates trước verified supervision, source/language/label/length/stage/quality/evidence strata, sau đó per-family budget. Có random-stratified, quality-first, quality+word-ngram diversity baseline; không claim DEITA reproduction hoặc calibrated semantic probabilities. Chưa có approved train records nên selection thực tế 0; strategy behavior kiểm bằng fixtures vô hại. Không dùng validation/test/cross-domain để tune thresholds hoặc pick training data. Near-pair thresholds cần human calibration trước production.

## Kết quả đo trong lượt chạy

```json
{
  "random_stratified": {
    "selected": 0,
    "families": 0,
    "mean_pairwise_similarity": null,
    "status": "BLOCKED_NO_APPROVED_RECORDS"
  },
  "quality_first": {
    "selected": 0,
    "families": 0,
    "mean_pairwise_similarity": null,
    "status": "BLOCKED_NO_APPROVED_RECORDS"
  },
  "quality_diversity": {
    "selected": 0,
    "families": 0,
    "mean_pairwise_similarity": null,
    "status": "BLOCKED_NO_APPROVED_RECORDS"
  }
}
```


Verified facts = measured schema/count/invariant checks. Flags tự động không là gold. Human review pending: evidence/semantics/privacy. Estimates: annotation và bridge budgets. Blockers: rights, missing human evidence, original-call lineage và T2 permission. Không có human annotation hoặc model training được thực hiện.

Leakage audit: 98 nhóm observed context trùng exact giữa các split. Family-disjoint không đồng nghĩa text-disjoint hoặc evaluation-ready. Xem results/leakage_checks.json và manifests/exact_overlap_review.json; không tự union generic prefixes hoặc đổi official ICFD split.
