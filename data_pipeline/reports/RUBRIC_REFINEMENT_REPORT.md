# Rubric refinement — P2

Rubric 2.0 is implemented in [ANNOTATION_RUBRIC_V2.md](../annotation/rubrics/ANNOTATION_RUBRIC_V2.md) and selected by annotation.yaml. Version 1.0 is preserved; old SQLite manifests, 200 benchmark proposals and 20 QA results are unchanged. A new config/rubric fingerprint requires new calibration before production; no V2 accuracy is claimed.

The refinement retains the binary conditional [training contract](TRAINING_CONTRACT.md) and internal abstention. It adds explicit separation of observed behavior from inference, context-dependent early warning, false-safety caution, important-indicator coverage, same-session evidence and uncertain-authority handling. Requests for PII and financial keywords remain insufficient by themselves. Source YES/NO is never made gold.

Observed failures motivate checks, not hard-coded expected labels: sample 1 requires a distinction between observed questions and background knowledge; sample 3 requires coverage of inconsistent benefit descriptions and risky collection; sample 4 requires repetition diagnostics without automatic cuts; sample 5 cannot assume authority; sample 6 cannot infer safety from recognition of one transaction; sample 11 cannot cite another customer's session; samples 12–15 must retain material early-risk observations when abstaining.

Local regression tests exercise deterministic contamination, evidence boundaries, privacy routing, blinded prompts and conditional schema using harmless fixtures. Real existing benchmark regression diagnostics are recorded in data_cleaning_results.json; they do not assert an expected scam label, create human answers or overwrite annotations. Controlled annotation-corruption tests must remain separate from natural failures and follow the original family split.

Implementation is complete; semantic effectiveness and thresholds require independent human calibration/evaluation. Jev/AI agreement is not human accuracy. No new Codex annotation, dialogue, bulk translation or model training is performed during this refinement.
