# Data cleaning — P1

Read-only deterministic audit: 208,677 observations. Contract: scammind-csid-1.0.

| Dataset | Before | CLEAN | REPAIRABLE | QUARANTINED | Repaired | Families | Cross-split context groups |
|---|---:|---:|---:|---:|---:|---:|---:|
| CSID | 22,712 | 0 | 7,983 | 14,729 | 0 | 15,309 | 0 |
| ICFD | 185,195 | 177,563 | 2,356 | 5,276 | 0 | 31,000 | 99 |
| ViScamDial | 770 | 769 | 0 | 1 | 0 | 200 | 0 |

Raw/canonical records and turn IDs remain unchanged. Every private per-ID record has status, reasons and an explicit identity mapping; no automatic repair or label/rationale/evidence remap was fabricated.

Existing 200 benchmark observations: {'REPAIRABLE': 20, 'CLEAN': 175, 'QUARANTINED': 5}. Original inference/QA remains immutable; these are additional cleaning diagnostics, not a re-run.

Rules detect empty/unknown turns, invalid time/boundaries, unresolved families, repeated adjacent blocks, high duplicate-turn ratios, internal/system logs, session restarts, post-closure restarts and exact normalized context leakage/duplication. Evidence checks inspect existing turn IDs only. Ambiguous repetition is REPAIRABLE because it may be genuine pressure; logs/multi-session contamination are QUARANTINED.

CLEAN is not a training or semantic approval. CSID opaque speaker segmentation remains reviewable. No thresholds are claimed calibrated; human audit is needed for false positives/negatives. Label/length distributions, exclusions and split counts are in [data_cleaning_results.json](../results/data_cleaning_results.json).

Follow [TRAINING_CONTRACT.md](TRAINING_CONTRACT.md) for every downstream use. No closed-grammar privacy filter was restored; real PII remains local-only. No model call, training, bulk translation or new dialogue generation occurred.
