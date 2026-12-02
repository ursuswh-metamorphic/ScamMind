# Annotation Throughput Benchmark — 200 samples / 240 seconds

**COMPLETED_WITHIN_240_SECONDS** — actual Codex execution, run `f581989b5682ed6f88c4f02987ca0fffce5b2a2b1b2a91fcf4863b40ca435ba8`.

Local selection uses train isolation, dataset rights, deduplication and quality. It does not require PII redaction, a privacy manifest or closed grammar. Verified ICFD synthetic release observations can leave the machine; confirmed real personal data remains local. The old 391 greeting snapshots are no longer the selection pool.

ICFD terms explicitly declare identifiers synthetic and permit defensive benchmarking: [pinned data terms](https://raw.githubusercontent.com/SPELLAILab/ICFD-31k/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md). All selected payloads were reconstructed from checksum-verified downloaded shards. CSID/ViScamDial rights remain restricted.

| Data preparation | Count |
|---|---:|
| ICFD train observations | 122745 |
| Local permission + quality eligible | 121230 |
| Unique local eligible after held-out overlap exclusion | 119879 |
| Substantive synthetic benchmark candidates | 74824 |
| Selected distinct families / distinct redacted contexts | 200 / 200 |

Selection: seed 42; 100 weak source YES + 100 NO; round-robin word-count bins (80–159, 160–319, 320–639, 640+) with scarce bins exhausted without padding. Every observation has ≥4 turns and ≥80 words, both speakers, complete context up to its original boundary. No truncation or generated dialogue. Weak source labels only stratify selection and never enter annotator/reviewer prompts. Context overlap with held-out splits is excluded. This balanced workload measures diverse contexts, not corpus prevalence. Counts and all exclusions: `throughput_eligibility.json`.

| Measured annotation metric | Result |
|---|---:|
| Valid / requested | 200 / 200 |
| Response samples completed by ceiling | 200 |
| Unfinished/invalid by ceiling | 0 |
| Wall-clock through validation/checkpoint | 41.204 s |
| Valid samples/second | 4.8539 |
| Valid samples/hour | 17474.03 |
| Input / output tokens (known) | 200028 / 11950 |
| Tokens/valid sample | 1059.89 |
| Unknown-usage calls | 0 |
| JSON + schema + batch coverage validity | 100.00% |
| Insufficient evidence rate | 0.145 |
| Provider error / retry rate | 0.0 / 0.0 |

Eight concurrent workers, 25 full observations each, single annotator, low reasoning requested through CLI. Existing ChatGPT login; tools disabled; read-only sandbox; no paid API fallback. First dispatch starts the clock; preparation is excluded. Each validated batch is checkpointed in private SQLite. At the shared 240-second ceiling outstanding local CLI processes are terminated; remote completion/billing after cancellation is not assumed known. Completed early runs report final metrics without idle waiting. JSON syntax/schema/evidence boundaries do not establish semantic correctness.

QA: **20** stratified proposals, **33.640 s**, outside annotation time. Status: `AI_REVIEW_COMPLETED_NOT_GROUND_TRUTH`. One independent reviewer is restricted to this audit subset needing verification. Grounding: `{"supported": 17, "uncertain": 1, "unsupported": 2}`; label agreement: `0.95`. AI QA is not human ground truth. Reviewer tokens are reported separately in JSON and excluded from annotation tokens.

Historical greeting pilot: 50 samples, 15 calls, 650.062 summed provider seconds, 259,837 tokens (5,196.74/sample). New annotation: 8 calls, 211978 known tokens. The old run did not capture wall time, so wall-clock speedup cannot be calculated. Different context lengths also limit token-efficiency comparison.

For 6,172 observations at measured valid throughput: **1271.5554399999999 seconds**, **6541641 annotation tokens**. This estimate assumes the same context/label distribution, concurrency and provider conditions, excludes QA, and is unavailable if no samples complete (token estimate also requires complete usage).

QA flags are attached to the saved private proposals for human review, without automatically correcting the original proposals. Backend model identity was not exposed by the CLI: codex:cli-default remains an alias. Input counts include cached input; reasoning tokens are a subset of output tokens and are not counted twice.

All proposals remain AI_PROPOSED / HUMAN_REVIEW. Human verified: 0; training approved: 0. Source conversations, rationales, outputs and auth material remain private. No model training or new scam dialogue was performed.
