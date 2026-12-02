# Jev evaluation — actual saved-proposal benchmark

**200/200 completed; quality not human-validated.** Run: `7285cdca46e33c5fb8d9bf255cecfcdb788008766c3633abe12a6b0af62a8629`. Source: `f581989b5682ed6f88c4f02987ca0fffce5b2a2b1b2a91fcf4863b40ca435ba8`.

| Measurement | Actual result |
|---|---:|
| Wall time | 17.500 s |
| Throughput | 41142.86 samples/hour |
| Latency p50 / p95 | 0.414 / 0.5 s |
| API calls / retries / errors | 200 / 0 / 0 |
| Input / output tokens | 368,229 / 37,236 |
| Cost/sample at published input price | $0.00007733 |
| Total estimated charge | $0.01546562 |
| User-approved trial budget | $0.10 |
| Returned model | jev-1.14.0 |
| Jev–Codex label agreement | 66.00% |
| Inter-model Cohen kappa | 0.5102 |
| Jev–saved Codex QA label agreement (20) | 70.00% |

Charges are calculated from observed token usage and the [published price](https://docs.typesafe.ai/models), not an account invoice/credit debit. Output tokens are free per documentation. No usage was unknown. No Codex calls, rationale generation, dialogue generation or training occurred. Exact typed decisions, model and usage are checkpointed privately; public JSON contains metadata only.

Label distributions: Codex `{'non_scam': 89, 'scam': 82, 'insufficient_evidence': 29}`; Jev `{'insufficient_evidence': 82, 'scam': 92, 'non_scam': 26}`. Jev moved many assessments away from non_scam. This may reflect stronger early-risk caution or over-warning; human labels are required to decide. Legacy Codex and its QA used rubric 1.0; Jev used V2 criteria. Agreement/kappa are descriptive, not accuracy or controlled improvement.

## Failure cases and limitations

- `299aef49fd3d…`: saved QA marked outside-knowledge grounding unsupported. Jev retained scam, evidence 1.71/2, grounding 1.92/2 and unsupported-inference 0.35. A provisional 0.5 Noul screen alone would miss that unsupported-inference issue. Do not claim robust detection from this case.
- `67fe05be0386…`: joined sessions/internal logs. Jev contamination 0.94, evidence 1.19/2, grounding 1.26/2; routed HUMAN_REVIEW. This is consistent with deterministic contamination diagnostics, not a human accuracy measurement.
- `e831f3800f4e…`: original non_scam, saved reviewer insufficient_evidence, Jev scam. Evidence 0.04/2, grounding 0.02/2, missing indicators 0.95; HUMAN_REVIEW. The three-way disagreement requires adjudication, not an automatic label correction.

No temporal-leakage Noul reached the unvalidated 0.5 screen on this run. Repetition, cross-session evidence, and qualified inference must be checked with controlled and natural human-reviewed errors rather than assuming one criterion covers them.

Routing: `{'HUMAN_REVIEW': 112, 'REFINE': 88}`. These are provisional conservative queues. Score responses are continuous; all were below the perfect score 2, so the initial screen is deliberately strict and is not a calibrated production threshold. No PASS is enabled. Refinement is checkpointed and capped at two defensive-rationale/evidence rounds; it was not executed during this existing-annotation evaluation. Reaching HUMAN_REVIEW never promotes a record to training.

## Human calibration and ablation

Prepared 100 calibration and 100 evaluation source families, disjoint, plus 40 separate controlled annotation corruptions (wrong evidence IDs or conditional-field contradictions). Existing validators detected 40/40 controlled structural errors locally; these are not live Jev error-detection results. Raw dialogue was not modified. The review CSV contains blank human fields; no human gold was invented.

Human status: `PENDING_REAL_HUMAN_ADJUDICATION`. Error precision/recall/F1, false acceptance/rejection, grounding accuracy, early-warning detection and probability calibration are unavailable. The metric script requires real authorized adjudications with errors and non-errors in both partitions; threshold candidates use calibration only, and evaluation stays held out. Runtime thresholds still require a reviewed calibration artifact. Stated goals (90% agreement/recall, 5% false acceptance) are targets, not achieved results.

A: existing Codex single; B: 20 existing Codex QA; C: this actual Jev review; D: NOT_RUN (selective refinement implementation only). Different rubrics and missing human truth prevent claiming C/D is superior. Recommended next configuration is Codex + Jev as a review aid, with deterministic integrity gates and human adjudication; no large-scale auto-acceptance yet.

## Review-only cost projections

| Samples | Estimated Jev input tokens | Estimated Jev cost |
|---|---:|---:|
| 6,172 | 11,363,547 | $0.477269 |
| 15,000 | 27,617,175 | $1.159921 |
| 30,000 | 55,234,350 | $2.319843 |
| 50,000 | 92,057,250 | $3.866405 |

These projections assume the same workload, questions, model and price; exclude Codex/refinement, human review and future retries. See [jev_evaluation_results.json](../results/jev_evaluation_results.json).
