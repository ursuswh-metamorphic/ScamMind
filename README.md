# ScamMind

[Agentic annotation](data_pipeline/annotation/agentic/README.md) extends ETSA with a read-only Codex CLI provider, calibration gates, independent verification, private checkpoints and proposals in the existing review app. See [annotation results](data_pipeline/reports/ANNOTATION_RESULTS.md); dataset permissions, human PII clearance and training-use approval remain separate gates.

## ETSA data preparation

[ETSA pipeline](data_pipeline/README.md) implements local canonical preparation, temporal/evidence flags, review infrastructure and gated selection/bridge manifests. The current user architecture requires **CSID + ICFD defensive tasks**, planned **CSID-VN + ICFD-VN**, and **ViScamDial core**. See [current readiness](data_pipeline/reports/FINAL_DATA_READINESS.md). Historical audit reports below remain evidence snapshots; training approval is separate.

Vietnamese ScriptMind / ViCSA dataset audit and selection.

Start with [dataset_audit/README.md](dataset_audit/README.md) and the [final dataset selection report](dataset_audit/reports/FINAL_DATASET_SELECTION.md).

The [V2 selection report](dataset_audit/reports/FINAL_DATASET_SELECTION_V2.md) includes source-lineage recovery, a completed full-file ICFD audit and one conditional recipe. Training rights, semantic supervision checks and independent Vietnamese evaluation remain unresolved; this is not a training approval.

This repository contains audit scripts, configuration, aggregate results, manifests and figures. Raw datasets, the local CSID archive, private review samples and local dependencies are excluded from Git. Dataset access and usage remain subject to the source terms documented in the audit.

The current work stops at ETSA data preparation and review infrastructure; no model training, bulk translation or synthetic generation has been performed.
