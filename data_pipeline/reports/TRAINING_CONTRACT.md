# ScamMind training input/output contract

Version: `scammind-csid-1.0`. This is the P0.5 acceptance standard for P1 cleaning, P2 annotation, P3 Jev review and subsequent scaling. It does not authorize training or target export.

## Source contract and project decision

The [ScriptMind evaluation prompt](https://github.com/Heedou/ScriptMind/blob/main/Evaluate_ProprietaryLLMs.py#L62) explicitly requires `label`, `next_utterance`, `rationale` for `vishing`, and only `label` for `non_vishing`. Its [README](https://github.com/Heedou/ScriptMind) documents the raw `conversation`/`output` envelope. ScamMind retains those conditions while mapping `vishing → scam`, `non_vishing → non_scam`.

The [paper](https://aclanthology.org/2026.eacl-industry.2/) describes next-utterance prediction and intent explanations; Appendix Table 7 also gives a non-scam explanation. That descriptive example does not override the executable prompt's label-only negative branch or the project's agreed contract. The original task discusses anticipated intent; ScamMind's stricter temporal rule allows only grounded observations/clearly qualified inference, never future facts presented as known.

## Exact model-visible envelope

Input is one nonempty `conversation` string containing only turns observed by t, with speaker roles retained when available. Output is exactly one of:

| Condition | Required output keys | Forbidden output keys |
|---|---|---|
| `label = scam` | `label`, nonempty `next_utterance`, nonempty `rationale` | Every other key |
| `label = non_scam` | `label` only | `next_utterance`, `rationale`, including empty/null placeholders; every other key |

The full envelope has exactly `conversation` and `output`. The machine schema is [training_contract.schema.json](../schemas/training_contract.schema.json); [training_contract.py](../schemas/training_contract.py) adds semantic, temporal, provenance and rights checks.

`insufficient_evidence` and `label_conflict` are internal abstention/review states; neither is a third training class. No scam-type classifier is added. Source labels are immutable. ICFD `YES/NO` policy violations are not verified scam/non-scam labels; mapping them in a compatibility prototype is explicitly weak and cannot clear label-semantics validation.

Evidence IDs, Jev scores/probabilities/confidence, source/family IDs, provenance, reviewer decisions, cleaning flags and timestamps belong exclusively to a host-side sidecar. They must never be appended to the training input/output. A reviewer may inspect these fields in a separate judging request; that request is not the training conversation.

## Existing next utterances and time

No model generates, paraphrases or fills a missing scam utterance. A target is either an existing source-provided CSID prediction, preserved as a prediction with its provenance, or the literal immediate following caller turn from a source transcript. A source prediction is not claimed to be a verbatim transcript continuation.

For an ordered source list, prefix ends before target index n and the target is caller turn n. Do not skip a recipient turn, combine later turns, shift t, include the target in the prefix, or borrow from another session. Repeated generic wording is not by itself proof of future leakage.

ICFD supplies `timestamp_end`, without word/start alignment. The validator keeps completed turns ending at/before t. A full caller-next is accepted for extraction only if t equals the last observed turn's end, the immediate following turn is `Agent`, its text is nonempty, and source times are valid/ordered. Interior timestamps remain unverified; after-call annotations fail. Exact extraction is a structural result, not verified role/label semantics or training permission.

CSID supplies opaque prefix strings and source prediction fields. File/checksum provenance can pass while temporal alignment remains unverified. Recover original-call boundaries and adjudicate the target rather than infer them from `conv_N`, order or text similarity. ViScamDial history order can provide existing caller-next pairs; full-call `outcome` and hidden plans cannot establish a prefix's scam label or rationale.

Rationale must explain observable risk using evidence within the prefix. Future utterances, final outcome, hidden scenario, mastermind plan, phase/tactic annotations and final full-call rationales are not grounding evidence. Lexical overlap checks can flag review needs; they cannot prove semantic grounding. Jev or Codex agreement also cannot prove it.

## Eligibility and integration

All checks must be PASS or conditionally NOT_APPLICABLE: strict schema/fields, adjudicated binary semantics, exact observed-input binding, temporal integrity, target provenance/alignment when required, evidence boundaries, grounded temporal rationale when required, quality integrity, source checksums/payload match, source-family/split isolation, train split, task-specific training rights and existing training privacy/adjudication gates.

Human receipts bind the complete example hash and source revision to an authorized adjudicator, date and evidence reference. Rights receipts additionally authorize the actual tasks required by that output. A boolean PASS or placeholder in configuration is not such evidence. AI_PROPOSED/AI_REVIEWED stays blocked; output-use rights require separate verification before any approved import. This module does not authenticate humans or grant rights: the calling application must supply real receipts from its controlled ledger.

P1 must preserve raw sources, record old/new turn mappings for any repair and invalidate/review affected labels, rationale, evidence and receipts. P2 keeps source targets and AI proposals separate, annotates defensive rationale only, and routes missing or uncertain fields for review. P3 records decision primitives as internal QA; AI PASS is not HUMAN_VERIFIED or training approval. No missing target becomes empty gold at any stage.

Local selection does not require redaction, a privacy manifest or closed grammar. This contract's training/export clearance is separate from local processing eligibility. Confirmed real personal data stays local; dataset permission remains mandatory.

The existing serializer calls the unified validator for `task=full`; its scam-utterance export guard remains closed. Detection/rationale auxiliary records are explicitly partial tasks, never counted as full-contract examples. Non-scam serialization remains label-only even for an auxiliary rationale request.

## Reproduction and previews

Run `python data_pipeline/scripts/validate_training_contract.py` and `python data_pipeline/scripts/run_tests.py`. The audit reads all three raw sources and canonical SQLite read-only, validates every observation and writes aggregates plus a private compressed per-ID status ledger. It generates no annotations or utterances and exports no targets. See [DATASET_COMPATIBILITY_REPORT.md](DATASET_COMPATIBILITY_REPORT.md) and [training_contract_validation.json](../results/training_contract_validation.json).

Valid-training previews are emitted only for records that actually pass every gate. If none pass, the preview list is empty; structural samples and test fixtures are never substituted as valid training examples.
