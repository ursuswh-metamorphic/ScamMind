# Final Dataset Selection V2 — cấu hình kỹ thuật đã chốt, training chưa được phê duyệt

**Full-file ICFD audit đã hoàn tất sau authenticated access.** Bản này thay trạng thái ICFD chưa truy cập ở V2 trước. Quyết định kỹ thuật được cố định; vẫn không tuyên bố toàn bộ evidence/Training Approval đã hoàn tất: CSID source/target/license, quyền ViScamDial, prefix rationales và independent Vietnamese test còn blocker. `dataset_selection_complete=false`, `technical_selection_locked=true`, approved training pool rỗng.

Giữ nguyên CSID: input `conversation`; scam output `label/next_utterance/rationale`; non_scam chỉ `label`. Không classifier mới, missing targets không thành gold rỗng, metadata lưu riêng, không thêm vào model output. Không training, translation, normalization hoặc annotation generation.

## Strict compatibility và quyết định từng nguồn

A = full-task ready đã vượt quality/rights; B = source fields đủ để deterministic conversion, vẫn cần gate; C = annotation/verification hoặc planned derivative chưa tồn tại; D = partial task only; E = current full-task rejection/ineligibility. Không có nguồn A. B về kỹ thuật không phải training approval; C/D không tự thêm vào SFT. REF01 E vì raw chưa verified và chỉ reference, không kết luận intrinsic mismatch.

| Dataset | Stage | T1 | T2 | T3 | Group | Raw Records | Unique Families | Usable Candidates | Required Processing | Technical Decision | Training Approval |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DS01 | D-source | DERIVABLE | DIRECT_FIELD_PROVENANCE_PENDING | DIRECT_FIELD_GROUNDING_PENDING | B | 22712 | 15309 | 22712 structural records; 0 approved | Map vishing/non_vishing only; verify labels/targets, license and privacy; review source families and quarantined records | SELECTED_CORE | BLOCKED |
| DS02 | D-source | PARTIAL_POLICY_COMPLIANCE_SEMANTICS | DERIVABLE_OBSERVED_AGENT_NEXT | PARTIAL_ORIGINAL_ANALYSIS; GENERIC_3S_TEMPLATES | C | 31000 | 31000 conversation UIDs; 31000 generation families | train-only: 25367 positive field candidates + 168126 benign negative prefixes; 0 approved | Review policy-to-scam label semantics and scenario/verdict QA flags; validate original timestamped rationales or annotate positive prefixes; clarify defensive T2 terms; retain UID/family split checks | RESERVE | BLOCKED |
| DB01 | D-bridge | INHERIT_AFTER_VERIFIED_TRANSLATION | INHERIT_AFTER_VERIFIED_TRANSLATION | INHERIT_AFTER_VERIFIED_TRANSLATION | C | 0 | 0 | 0 existing; pilot budget 200 train families | Source gates first; translate inputs AND existing targets with permitted methods; human verify preservation, no new ground truth | SELECTED_CORE | BLOCKED |
| DB02 | D-bridge | UNVERIFIED | UNVERIFIED | UNVERIFIED | E | 0 | 0 | 0 | None for v1; reconsider only after full ICFD access, task-specific permission and demonstrated incremental benefit | REJECTED | BLOCKED |
| DB03 | D-bridge | PARTIAL_COMPONENT_SPECIFIC | PARTIAL_ROLE_REVIEW | MISSING_PREFIX_RATIONALE | C | 64836 | 29120 | 29120 local ID/key families across source corpora; 0 full-task approved | One copy per family; component rights, bilingual QA, caller role and prefix rationale verification | RESERVE | PENDING_VERIFICATION |
| DB04 | Excluded | DEFENSE_TRIGGER_NOT_SCAM_LABEL | DEFENDER_RESPONSE_NOT_CALLER | AGENT_POLICY_NOT_CSIT_RATIONALE | E | 37421 | UNVERIFIED | 0 | None for v1 | REJECTED | BLOCKED |
| DT01 | D-target | DERIVABLE_OUTCOME | DERIVABLE_672_OBSERVED_PAIRS | NEEDS_672_PREFIX_RATIONALES | C | 200 | 200 | 98 non_scam contract candidates + 672 scam-prefix candidates from 102 conversations; 0 approved | Obtain project-use rights; local privacy review; verify speaker/label evidence; annotate and adjudicate 672 prefix rationales if all pairs retained | SELECTED_CORE | BLOCKED |
| DT02 | D-target reserve | DIRECT_LABEL | PARTIAL_CALLER_IDENTITY | FULL_DIALOGUE_EXPLANATION_ONLY | D | 3840 | UNVERIFIED_INDEPENDENCE | 3840 detection candidates; 1920 label-only non_scam contract candidates; not admitted to full-task pool | No full-task normalization in v1; optional separate detection ablation only after rights/provenance/QA | RESERVE | PENDING_VERIFICATION |
| DT03 | Excluded | DERIVABLE_LABEL | PARTIAL_ROLE_BOUNDARIES | UNAVAILABLE | D | 21733 | 1037 | 0 | None for v1; keep existing audit evidence | REJECTED | BLOCKED |
| REF01 | Reference | UNVERIFIED_RAW | UNVERIFIED_RAW | ANNOTATION_REFERENCE_ONLY | E | UNVERIFIED | UNVERIFIED | 0 | Reference card/schema only; gated raw and NC terms remain separate | REFERENCE_ONLY | BLOCKED |

### Cơ sở chọn/loại

- **DS01 — CSID: SELECTED_CORE.** Only existing source with full CSID shape. 7983 records file-linked; 14729 lack file-level lineage. Supplied splits leak; proposal does not prove full independence.
- **DS02 — ICFD-31k: RESERVE.** Full release measured. 3s rationale skeletons=3; generic explanations do not supply evidence-grounded criminal intent. Known UID/text/generation-family crossings are zero in the measured scope. Source original analyses remain candidates pending grounding review; full corpus is not converted merely to gain volume.
- **DB01 — CSID-VN (planned): SELECTED_CORE.** Choose one bridge derivative to preserve the task. Planned, not yet a B dataset; source-family holdouts excluded.
- **DB02 — ICFD-VN (planned): REJECTED.** Rejected for v1 after full ICFD file audit: translating policy-compliance labels and generic chunk rationales would preserve the supervision gap, add cost and require unresolved T2 permission.
- **DB03 — Vietnamese Scam Scenario: RESERVE.** Available parallel/localized components do not preserve full CSID supervision. Mirrored DT01 copies add zero incremental families; DailyDialog NC restriction also matters.
- **DB04 — shaw/scambench-training: REJECTED.** Agent defense/action objective mismatches CSID; source-license chain and cross-split collisions add costs without needed supervision.
- **DT01 — ViScamDial core only: SELECTED_CORE.** Priority technical target for local caller/history/phase metadata; peer-review-only restriction blocks training. 200 synthetic source IDs are not 12886 released dialogues or verified independent real calls.
- **DT02 — adamtc/scam_dialogues: RESERVE.** Foreign-context synthetic data and full-dialogue explanation do not fill the prefix-rationale gap; retaining it is optional, not an SFT volume boost.
- **DT03 — PhoFraudDetect: REJECTED.** 1037 base families expanded/augmented; no direct rationale and unresolved data license. Low incremental value for strict full-task recipe; no blanket claim all augmentation is bad.
- **REF01 — Shouninger/ScamBench: REFERENCE_ONLY.** Different corpus from DB04. Not an independent Vietnamese multi-turn test; E means no full-task eligibility with available evidence.

## Một cấu hình ViCSA duy nhất cho V1

### Stage 1 — D-source: CSID

22712 source records: 11356 scam có source-provided next/rationale và 11356 non-scam label-only. Đều là structural candidates, không phải expert-verified usable. Khôi phục file metadata cho 7983 scam records thuộc 667 conservative families; 14729 records quarantine, gồm toàn bộ benign chưa call/file lineage. Split proposal known-lineage: train 6387, validation 798, test 798; raw không sửa. Cần labels mapping, target/grounding/rights/privacy và bổ sung lineage benign. **Approved 0.** ICFD sau full audit vẫn reserve vì không bổ sung full-CSID supervision đủ tin cậy so với chi phí sửa; không nhập generic rationales vào SFT.

### Stage 2 — D-bridge: chỉ CSID-VN planned

Hiện 0 samples, **approved 0**. Pilot budget 200 source-linked train families sau source gates; dịch conversation và existing targets bằng phương pháp được policy cho phép, human verify alignment/intent/grounding. Budget không là actual sample count và không có record nào được dịch. Không xây ICFD-VN: sẽ phải xử lý policy-label semantics, generic rationale gap, family splits và T2 permission trước khi dịch; thêm một corpus dịch không tự thêm ground truth. DB03 ở reserve, 29120 local source-ID/key families; mirrored borrowed DT01 components thêm 0 independent families.

### Stage 3 — D-target: ViScamDial core ưu tiên

200 synthetic conversation IDs = 102 scam + 98 legit. Có 672 existing observed caller-next pairs ở scam histories; nếu dùng tất cả cần tối đa **672 expert-verified prefix rationales**. Có 98 label-only non_scam contract candidates, không cần rationale theo hợp đồng nhưng chưa được cấp quyền/QA. Theoretical post-annotation ceiling 770 instruction candidates, không phải 770 independent conversations hoặc valid approved samples. **Approved 0.** Không dùng phase/tactic/mastermind future plan làm gold rationale. Peer-review-only terms phải được thay bằng project-use permission; synthetic provenance/closed-model policy và privacy cần review. DT02 reserve partial-task; PhoFraudDetect không thuộc V1.

### Independent evaluation

Nguồn đề xuất là Vietnamese pre-payment conversations thực tế được cấp phép/consent từ người dùng hoặc đối tác, tách source-family hoàn toàn khỏi mọi stage. Workspace hiện có 0 qualified independent Vietnamese test records. Budget 200 families (100 scam/100 non-scam) chỉ là kế hoạch; cần observed caller-next + adjudicated prefix rationale, deidentification và sealed holdout. 63 claimed-real format samples trong ViScamDial không tự trở thành RealTest độc lập; REF01 chỉ annotation reference.

## Số lượng thực có và số lượng hợp lệ

| Source | Measured existing unit | Full-task approved now |
|---|---|---|
| CSID | 22712 records; 7983 file-linked scam records | 0 |
| ICFD | 31000 source UIDs; 1111071 cumulative chunks | 0 |
| CSID-VN | 0 | 0 |
| ViScamDial core | 200 conversations; 672 next-prefix candidates + 98 negative candidates | 0 |
| Independent Vietnamese test | 0 | 0 |

## Blockers phải giải quyết trước Representation & Normalization

1. CSID derived-target usage rights, target grounding/provenance và review 14729 quarantine records; không dùng split cũ như independent test. File-linked proposal chưa có negative pool được xác nhận source-call level.
2. ViScamDial quyền sử dụng ngoài anonymous peer review; expert review và kế hoạch tạo/adjudicate 672 prefix rationales bằng phương pháp được phép. Audit không tạo các nhãn đó.
3. Independent Vietnamese test data có quyền dùng và family separation thực sự.
4. ICFD không còn access blocker; chỉ mở lại như reserve nếu có lợi ích đủ và giải quyết T2 terms, policy labels, class-skew/annotation QA flags và rationale grounding. Không có known UID/text/family crossing trong phạm vi đã kiểm. Không cần thêm ICFD vào V1 để đóng audit.

Không audit lại DB02/DB04/DT03 đã loại trừ khi evidence/policy hoặc phạm vi thay đổi đáng kể. Các report/schema/hash/profile đã đủ truy vết quyết định loại/reserve hiện tại; không gán point scores hoặc human-verified status khi chưa có bằng chứng. Dừng tại Dataset Selection; chưa training/normalization.

## Bằng chứng chính

- `ICFD_FULL_AUDIT.md`, `results/icfd_full_profile_v2.json`, `icfd_shard_counts_v2.csv`, `manifests/icfd_full_checksums_v2.csv`: toàn source/chunks measured, không README-only counts.
- `CSID_LEAKAGE_REMEDIATION.md`, `manifests/csid_conversation_groups.json`: grouping/quarantine proposal, source IDs hash-safe.
- `BRIDGE_DATASET_DECISION.md`, `bridge_lineage_checks_v2.csv`: exact copies và source-key association, không cộng duplicate repos.
- `strict_csid_compatibility.csv`, `dataset_selection_decisions.csv`, `final_training_recipe.csv`, `selected_dataset_manifest.json`: lựa chọn kỹ thuật, recipe duy nhất và training approval tách riêng.
