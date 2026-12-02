# Dataset compatibility — P0.5

Exact local audit of **208,677 canonical observations**, source fingerprint `6dce5af4d11700c6f7bc580fe16375e6c84dc042beb467181a15eac0db9aac65`. Raw data/canonical SQLite were read-only; all source bindings matched. No model calls, new utterances or target exports. The executable acceptance standard is [TRAINING_CONTRACT.md](TRAINING_CONTRACT.md).

| Dataset | Observations | Nonempty input | Recognized source label | Source rationale present | Direct next field | Strict existing caller-next extraction | Conditional schema candidates | Schema candidates in train | Fully training eligible |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| CSID | 22,712 | 22,712 | 22,712 | 11,356 | 11,356 | 0 | 22,712 | 6,387 | 0 |
| ICFD | 185,195 | 183,124 | 185,190 | 185,159 | 0 | 23,261 | 122,904 | 98,809 | 0 |
| ViScamDial | 770 | 770 | 770 | 0 | 0 | 672 | 98 | 78 | 0 |

**Schema candidates are not verified training data.** The counts use explicit weak source-label mapping only to assess conditional field coverage. Negative examples need no next/rationale, so schema-complete totals must not be read as that many positive triples. All three sources have zero verified full-contract labels/grounding/rights receipts in the current preparation state.

## CSID

22,712 existing archive records: 11,356 vishing and 11,356 non_vishing. Input and output fields exist directly; only the binary label naming changes. Positives have source-provided prediction and rationale, negatives are label-only. No missing field is fabricated.

The [upstream prompt](https://github.com/Heedou/ScriptMind/blob/main/Evaluate_ProprietaryLLMs.py#L62) confirms the conditional format. Its [README](https://github.com/Heedou/ScriptMind) now states research/noncommercial use; that statement alone does not bind the supplied ZIP to the current public download or resolve upstream derivation/target-use scope. The local ZIP checksum is verified against the earlier acquisition manifest, not an independently authenticated author checksum.

No full source transcript/timestamp alignment accompanies each opaque prefix/prediction pair. Existing predictions cannot be relabelled as observed next turns. Source-file links and conservative groups do not establish every original call: 14,729 observations remain quarantined; the 6,387 schema candidates in proposed train are positive examples, not a balanced approved dataset. Prefix label/rationale grounding, target alignment, original-call lineage, privacy/export clearance and purpose rights require adjudication.

## ICFD

31,000 synthetic source conversations yield 185,195 original timestamped analysis observations. Source fields include speaker/text/end timestamps, per-observation policy verdict/rationale, final verdict/full-call rationale, scenario and generation metadata. No `next_utterance` target field exists directly. Final rationale, hidden scenario and final verdict are excluded from input and cannot ground a prefix.

YES/NO concerns policy compliance; neither automatically becomes scam/non-scam gold. Preserve these source labels and the 200 existing AI proposals independently. Original timestamped rationales are field candidates only; generic 3-second streaming rationales are not ingested as new independent instructions.

Strict extraction finds **23,261** existing immediate caller-next turns across source annotations, including **8,125** under source YES. It never skips a recipient or shifts t. 96,667 observations have no verified exact turn boundary; 55,613 have a recipient as immediate next turn; 6,082 have no following turn. Other reasons and missing fields are in the JSON. Availability of an utterance somewhere later in a call does not make it a valid next target.

[Published ICFD terms](https://raw.githubusercontent.com/SPELLAILab/ICFD-31k/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md) permit defensive research and declare identifiers synthetic. Training receipt/purpose approval for the complete predictive target is not currently recorded, and its interaction with the prohibition on generating scam scripts is not silently inferred. Label/rationale semantics, AI-output training rights and adjudication remain unresolved. No closed-grammar or redaction gate was restored for local selection.

## ViScamDial

200 supplied core conversations: 102 scam and 98 legit; 672 existing caller-next prefixes plus 98 full negative conversations = 770 observations. The 672 literal target turns are structurally extractable at list boundaries, but no prefix rationales exist. All 672 positive examples therefore miss a required field. A full-call scam outcome cannot be copied as a verified early-prefix label. Hidden mastermind plans, phase/tactic hints and suspicion trajectories remain metadata, not input or rationale.

98 negatives have the label-only shape; 78 are in proposed train. One observation has invalid input structure; passing source-list order alone is not semantic verification. The pinned/current repository is anonymous-peer-review-only; no project training grant is established. Its synthetic provenance and model-output use restrictions also need appropriate review.

## Validation, field counts and leakage

The [JSON result](../results/training_contract_validation.json) records each field, each check's PASS/FAIL/UNVERIFIED/NOT_APPLICABLE counts, source hashes, split counts and reasons. The ignored private `training_contract_validation.jsonl.gz` records a status and blockers for every source ID without storing target text. Known-family cross-split groups: 0 for each dataset; normalized context overlap groups: CSID 0, ICFD 99, ViScamDial 0. These overlap groups are blocked for training, not used to merge unrelated families.

The validator cannot certify semantic grounding algorithmically. It requires real payload/revision-bound adjudication and task-specific training receipts; AI agreement/score is insufficient. Full-contract serialization invokes this validator; the existing scam-target export guard stays closed. Partial detection/rationale tasks must be identified as partial rather than counted as full-contract examples.

**Valid training previews: none for CSID, ICFD or ViScamDial.** All three preview arrays are empty because fully eligible counts are zero. Existing source examples, synthetic test fixtures and the 200 AI proposals are not substituted as valid previews. Annotation throughput remains real; it did not establish complete training-contract readiness.
