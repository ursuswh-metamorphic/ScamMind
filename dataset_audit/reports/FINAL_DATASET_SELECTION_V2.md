# Final Dataset Selection V2 — quyết định kỹ thuật có điều kiện

**Trạng thái: chưa thể tuyên bố Dataset Selection hoàn tất.** ICFD full-release audit còn thiếu access hợp lệ và bằng chứng quan trọng; CSID lineage/target/license chưa clear; ViScamDial thiếu quyền dùng và prefix rationales; Vietnamese independent test chưa có. Bản V2 cố định một cấu hình đề xuất và các nguồn bị loại, không dùng blocker để né tránh quyết định kỹ thuật. Không có training pool được phê duyệt.

Không audit lại toàn bộ V1. Giữ nguyên input `conversation` và output CSID: scam có `label/next_utterance/rationale`; non_scam chỉ `label`. Không scam-type classifier; không target rỗng để bù missing; không tạo dialogue, rationale hoặc nhãn mới. Metadata lineage/split lưu riêng.

## Quy tắc nhóm A–E

- A FULL_TASK_READY: đủ supervision và vượt chất lượng/quyền sử dụng. Hiện không có nguồn A.
- B FULL_TASK_CONVERTIBLE: technical fields đủ để chuyển cấu trúc xác định, không tạo target; vẫn phải vượt license/privacy/leakage/quality gates. CSID ở B về schema, không phải approval.
- C ANNOTATION_REQUIRED: chưa đủ supervision hoặc derivative chưa tồn tại/cần verification. Planned CSID-VN được C hành chính vì chưa được tạo; không có nghĩa cần bịa rationale mới.
- D PARTIAL_TASK_ONLY: chỉ hỗ trợ một phần; không tự thêm vào full-task SFT.
- E REJECTED cho current full-task eligibility: mismatch, không giá trị đủ, hoặc thiếu evidence/gate nghiêm trọng. ICFD/REF01 E tạm thời vì full raw chưa verified, không phải suy rằng chúng có task mismatch. Technical RESERVE/REFERENCE_ONLY vẫn riêng.

Tách Technical Decision và Training Approval. B chỉ được vào pool khi mọi gate PASS; C/D không được thêm để tăng volume. Trong dataset C có thể có subset negatives thỏa label-only contract, nhưng không tự promote toàn dataset hay approve subset. `strict_csid_components_v2.csv` ghi riêng 98 ViScamDial negatives và 1920 DT02 negatives.

## Quyết định từng nguồn

| Dataset | Stage | T1 | T2 | T3 | Compatibility Group | Raw Records | Unique Families | Usable Candidates | Required Processing | Technical Decision | Training Approval |
|---|---|---|---|---|---|---|---|---|---|---|---|
| DS01 | D-source | DERIVABLE | DIRECT_FIELD_PROVENANCE_PENDING | DIRECT_FIELD_GROUNDING_PENDING | B | 22712 | 15309 | 22712 structural records; 0 approved | Map vishing/non_vishing only; verify labels/targets, license and privacy; review source families and quarantined records | SELECTED_CORE | BLOCKED |
| DS02 | D-source | UNVERIFIED_FULL_RELEASE | UNVERIFIED_AND_TERMS_UNRESOLVED | UNVERIFIED_PREFIX_GROUNDING | E | UNVERIFIED | UNVERIFIED | UNVERIFIED; 20 public examples separately | Valid HF session + user terms acceptance; full source/chunk profile and author clarification for defensive next prediction | RESERVE | BLOCKED |
| DB01 | D-bridge | INHERIT_AFTER_VERIFIED_TRANSLATION | INHERIT_AFTER_VERIFIED_TRANSLATION | INHERIT_AFTER_VERIFIED_TRANSLATION | C | 0 | 0 | 0 existing; pilot budget 200 train families | Source gates first; translate inputs AND existing targets with permitted methods; human verify preservation, no new ground truth | SELECTED_CORE | BLOCKED |
| DB02 | D-bridge | UNVERIFIED | UNVERIFIED | UNVERIFIED | E | 0 | 0 | 0 | None for v1; reconsider only after full ICFD access, task-specific permission and demonstrated incremental benefit | REJECTED | BLOCKED |
| DB03 | D-bridge | PARTIAL_COMPONENT_SPECIFIC | PARTIAL_ROLE_REVIEW | MISSING_PREFIX_RATIONALE | C | 64836 | 29120 | 29120 local ID/key families across source corpora; 0 full-task approved | One copy per family; component rights, bilingual QA, caller role and prefix rationale verification | RESERVE | PENDING_VERIFICATION |
| DB04 | Excluded | DEFENSE_TRIGGER_NOT_SCAM_LABEL | DEFENDER_RESPONSE_NOT_CALLER | AGENT_POLICY_NOT_CSIT_RATIONALE | E | 37421 | UNVERIFIED | 0 | None for v1 | REJECTED | BLOCKED |
| DT01 | D-target | DERIVABLE_OUTCOME | DERIVABLE_672_OBSERVED_PAIRS | NEEDS_672_PREFIX_RATIONALES | C | 200 | 200 | 98 non_scam contract candidates + 672 scam-prefix candidates from 102 conversations; 0 approved | Obtain project-use rights; local privacy review; verify speaker/label evidence; annotate and adjudicate 672 prefix rationales if all pairs retained | SELECTED_CORE | BLOCKED |
| DT02 | D-target reserve | DIRECT_LABEL | PARTIAL_CALLER_IDENTITY | FULL_DIALOGUE_EXPLANATION_ONLY | D | 3840 | UNVERIFIED_INDEPENDENCE | 3840 detection candidates; 1920 label-only non_scam contract candidates; not admitted to full-task pool | No full-task normalization in v1; optional separate detection ablation only after rights/provenance/QA | RESERVE | PENDING_VERIFICATION |
| DT03 | Excluded | DERIVABLE_LABEL | PARTIAL_ROLE_BOUNDARIES | UNAVAILABLE | D | 21733 | 1037 | 0 | None for v1; keep existing audit evidence | REJECTED | BLOCKED |
| REF01 | Reference | UNVERIFIED_RAW | UNVERIFIED_RAW | ANNOTATION_REFERENCE_ONLY | E | UNVERIFIED | UNVERIFIED | 0 | Reference card/schema only; gated raw and NC terms remain separate | REFERENCE_ONLY | BLOCKED |

### Giải thích quyết định

- **DS01 — CSID / SELECTED_CORE:** Only existing source with full CSID shape. 7983 records file-linked; 14729 lack file-level lineage. Supplied splits leak; proposal does not prove full independence.
- **DS02 — ICFD-31k / RESERVE:** Exclude from v1 full-task pool until full evidence; E is current evidence-based ineligibility, not a claim of intrinsic task mismatch.
- **DB01 — CSID-VN (planned) / SELECTED_CORE:** Choose one bridge derivative to preserve the task. Planned, not yet a B dataset; source-family holdouts excluded.
- **DB02 — ICFD-VN (planned) / REJECTED:** Do not translate a second source with unresolved compatibility/terms merely to increase volume.
- **DB03 — Vietnamese Scam Scenario / RESERVE:** Available parallel/localized components do not preserve full CSID supervision. Mirrored DT01 copies add zero incremental families; DailyDialog NC restriction also matters.
- **DB04 — shaw/scambench-training / REJECTED:** Agent defense/action objective mismatches CSID; source-license chain and cross-split collisions add costs without needed supervision.
- **DT01 — ViScamDial core only / SELECTED_CORE:** Priority technical target for local caller/history/phase metadata; peer-review-only restriction blocks training. 200 synthetic source IDs are not 12886 released dialogues or verified independent real calls.
- **DT02 — adamtc/scam_dialogues / RESERVE:** Foreign-context synthetic data and full-dialogue explanation do not fill the prefix-rationale gap; retaining it is optional, not an SFT volume boost.
- **DT03 — PhoFraudDetect / REJECTED:** 1037 base families expanded/augmented; no direct rationale and unresolved data license. Low incremental value for strict full-task recipe; no blanket claim all augmentation is bad.
- **REF01 — Shouninger/ScamBench / REFERENCE_ONLY:** Different corpus from DB04. Not an independent Vietnamese multi-turn test; E means no full-task eligibility with available evidence.

## Duy nhất một cấu hình ViCSA đề xuất cho v1

### Stage 1 — D-source: CSID

22712 existing structural records (11356 scam với source-provided next+rationale, 11356 non-scam label-only). Không gọi đây là expert-verified usable. Source recovery file-linked 7983 scam records / 667 conservative groups; metadata hashing tìm 1013 file IDs và 559 case IDs. Đề xuất current known-lineage partitions: train 6387, validation 798, test 798, quarantine 14729. Đây chưa là final split; source-linked subset hiện không có benign records, không phải training pool T1 cân bằng. License, raw-target provenance/grounding, privacy và unresolved source families phải giải quyết. **Approved 0.** ICFD giữ reserve, không thuộc recipe; chưa có đủ evidence để hoàn tất yêu cầu full audit.

### Stage 2 — D-bridge: CSID-VN planned

Chọn **chỉ CSID-VN**. Hiện 0 records/0 approved; pilot budget 200 source-linked train families, không lấy holdout. Phải dịch cả conversation và targets có sẵn bằng phương pháp được phép rồi kiểm bilingual alignment/intent/grounding; chưa dịch hoặc tạo normalized representation. Không xây ICFD-VN v1; DB03 ở reserve. Chi phí family-to-instruction translation chưa thể báo exact vì chưa chọn prefix/sample cap và source gates chưa PASS.

### Stage 3 — D-target: ViScamDial core

200 generated conversations, 102 scam/98 legit. Có 672 observed next caller pairs ở 102 scam conversations; **cần tối đa 672 rationale annotations có evidence tại prefix** nếu dùng toàn bộ pairs, sau adjudication có thể ít hơn. 98 non-scam chỉ cần label theo hợp đồng; vẫn cần QA và quyền dùng. Tổng theoretical post-annotation instruction candidates là 770 (672 scam-prefix + 98 full non-scam), không phải 770 independent conversations và không phải approved sample count. **Approved 0.** Không gán mastermind future plan hoặc phase/tactic thành gold rationale. Peer-review-only terms chưa cho phép dự án train/deploy. DT02 không tự thêm vào full-task recipe.

### Independent evaluation

Ưu tiên nguồn Vietnamese pre-payment conversations thực tế có consent/quyền sử dụng từ người dùng hoặc đối tác được cấp phép, chưa có trong workspace: actual count 0. Ngân sách đề xuất 200 families (100 scam/100 non-scam) chỉ để lập kế hoạch. Mọi prefixes, translations, augmentations cùng family; giữ kín holdout, không dùng training/replay/bridge. Cần label review, caller roles/order, actual future utterance, prefix-only evidence rationale và privacy review. 63 `subset_real.json` là claimed-real format sample, không phải verified independent RealTest, không được dùng để lấp chỗ trống. REF01 chỉ annotation reference, không Vietnamese test.

## Điều kiện chuyển sang Representation & Normalization

1. Người dùng đăng nhập/chấp thuận HF; hoàn tất ICFD full audit và T2 terms review để kết luận source reserve bằng full evidence.
2. CSID: xác nhận quyền source/derived targets, audit target alignment, recover/review quarantine families và benign provenance; approve split proposal sau independent checks.
3. ViScamDial: được cấp quyền ngoài peer review, review synthetic provenance theo policy closed-model của dự án và privacy; xác nhận kế hoạch 672 rationale annotations. Audit không tạo những nhãn này.
4. Có Vietnamese test source thật sự độc lập được cấp phép hoặc thừa nhận milestone evaluation chưa thể thực hiện.

Không cần audit lại DB02/DB04/DT03 đã loại cho v1, trừ khi nguồn/rights/task evidence thay đổi đáng kể hoặc người dùng đổi phạm vi. Dừng tại selection; không training hoặc normalization. Bản manifest ghi `dataset_selection_complete=false` để không che giấu bằng chứng còn thiếu.

## Truy vết và điểm khác V1

- CSID source archive đã truy cập; statement CC-BY-NC 4.0 trong repository được ghi nhận (V1 chưa ghi đủ); không clear quyền ZIP/model commercialization tự động.
- `manifests/csid_conversation_groups.json`, `results/csid_grouping_v2_summary.json`: mapping và proposal có quarantine, không sửa raw.
- `bridge_identical_files_v2.csv`, `bridge_lineage_checks_v2.csv`, `bridge_source_families_v2.json`: exact byte mirror và ID/key lineage; không coi 54984 hashes là hội thoại độc lập.
- `viscam_core_supervision_v2.csv`: annotation workload đo từ source history, không tạo target.
- `ICFD_FULL_AUDIT.md`: auth/access/terms và những kiểm tra chưa thực hiện, không báo hoàn tất full audit.
- `selected_dataset_manifest.json`, `strict_csid_compatibility.csv`, `final_training_recipe.csv`, `dataset_selection_decisions.csv`: quyết định safe machine-readable và approved counts.
- [ScriptMind paper](https://aclanthology.org/2026.eacl-industry.2/) mục 3.2/B.4/F.1 mô tả source/task/ethics; paper-level claims không thay thế file-level checks. Không nhận nhãn newly generated bởi closed model trong audit.
