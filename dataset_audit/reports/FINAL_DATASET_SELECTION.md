# Kết quả lựa chọn dataset cho Vietnamese ScriptMind

Ngày audit: 02/12/2026, Asia/Saigon. Phạm vi: audit và selection; không train, dịch, sinh hội thoại hoặc tạo rationale. Đây là quyết định dựa trên bằng chứng hiện có, không phải phê duyệt training.

**Kết luận:** ưu tiên CSID làm nguồn tác vụ và CSID-VN làm bridge có điều kiện. ICFD chỉ là nguồn bổ sung chờ truy cập, không bắt buộc dịch đồng thời cả hai. Chưa có D-target được xác nhận đủ toàn bộ T1–T3 và chưa có Vietnamese test set độc lập được xác minh. Mọi cấu hình dưới đây đều có gate chưa giải quyết; số mẫu được phê duyệt training hiện tại là **0**. Điều này không có nghĩa raw data vô dụng.

`EXACT_LOCAL` là đếm trực tiếp file. `REPORTED_ONLY` là con số của tác giả, không thay cho đếm. `UNVERIFIED` không được hiểu là 0. Số đầy đủ theo schema CSID không đồng nghĩa nhãn đã được người kiểm chứng. Các bản dịch, localized và augmented không được cộng thành hội thoại mới.

**Gate quan trọng:** CSID có exact text collisions qua split và 12.046 cặp prefix containment liên quan 6.709 record keys. Split hiện tại không đủ độc lập để đánh giá; cần regroup theo source conversation rồi tái audit. Các con số train bên dưới chỉ là raw structural ceiling.

## Table 1 — Dataset overview

| Dataset | Language | Raw Records | Unique Conversations | Origin | License | Access Status |
|---|---|---|---|---|---|---|
| DS01 CSID | ko | 22712 | UNVERIFIED (prefix/lineage) | Real source transcripts reported by paper; prefix labels/rationales source-provided; ZIP provenance unverified | Không tìm thấy data license | LOCAL_ZIP_VERIFIED |
| DS02 ICFD-31k | en/Hinglish | UNVERIFIED / chưa tạo | UNVERIFIED | Synthetic source and annotations; 20 public example sources audited separately | other | GATED_UNVERIFIED |
| DB01 CSID-VN (planned) | vi planned | UNVERIFIED / chưa tạo | UNVERIFIED | Not created | Không tìm thấy data license | PLANNED_NOT_CREATED |
| DB02 ICFD-VN (planned) | vi planned | UNVERIFIED / chưa tạo | UNVERIFIED | Not created | Không tìm thấy data license | PLANNED_NOT_CREATED |
| DB03 Vietnamese Scam Scenario | vi/en/zh source variants | 64836 | UNVERIFIED (prefix/lineage) | Translated/localized + synthetic + original upstream data | Không tìm thấy data license | PUBLIC_AUDIT_ONLY |
| DB04 shaw/scambench-training | 14 languages | 37421 | UNVERIFIED (prefix/lineage) | Mixed source/augmented/synthetic; reasoning source field | cc-by-sa-4.0 | PUBLIC_AUDIT_ONLY |
| DT01 ViScamDial | vi plus source variants | 200 | 200 synthetic; 63 claimed-real riêng | 200 synthetic + 63 claimed real + borrowed translated/localized components | Không tìm thấy data license | PUBLIC_AUDIT_ONLY |
| DT02 adamtc/scam_dialogues | vi | 3840 | 3840 records; independence unverified | Synthetic per card; annotation method unknown | apache-2.0 | PUBLIC_AUDIT_ONLY |
| DT03 PhoFraudDetect | vi | 21733 | UNVERIFIED (prefix/lineage) | Original provenance unclear; open-weight Llama expansion via API; augmentation code | Không tìm thấy data license | PUBLIC_AUDIT_ONLY |
| REF01 Shouninger/ScamBench | en | UNVERIFIED / chưa tạo | UNVERIFIED | Real messages + human/LLM-assisted annotations per card; raw gated | cc-by-nc-4.0 | GATED_UNVERIFIED |

DT01 trong các bảng chính chỉ tính core 200, không gộp kho dịch. DS02 không tính 20 ví dụ GitHub như toàn bộ 31k. DB03 và DT03 raw records là tổng các phiên bản local, không phải số hội thoại độc lập. Chi tiết từng file ở `results/dataset_statistics.csv`.

## Table 2 — Task compatibility

| Dataset | Detection | Next Utterance | Rationale | Fully Compatible Samples |
|---|---|---|---|---|
| DS01 | DERIVABLE | DIRECT | DIRECT | 22712 structural; verified UNVERIFIED |
| DS02 | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED |
| DB01 | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED |
| DB02 | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED |
| DB03 | PARTIAL | PARTIAL | PARTIAL | 0 structural; verified UNVERIFIED |
| DB04 | NEEDS_ANNOTATION | UNAVAILABLE | PARTIAL | 0 structural; verified UNVERIFIED |
| DT01 | DERIVABLE | DERIVABLE | PARTIAL | 0 structural; verified UNVERIFIED |
| DT02 | DIRECT | PARTIAL | PARTIAL | 0 structural; verified UNVERIFIED |
| DT03 | DERIVABLE | PARTIAL | NEEDS_ANNOTATION | 0 structural; verified UNVERIFIED |
| REF01 | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED |

CSID T1 là DERIVABLE vì cần ánh xạ `vishing→scam`, `non_vishing→non_scam`. Non-scam chỉ cần label đúng hợp đồng. Không biến missing next/rationale thành target rỗng. T2 và T3 của CSID DIRECT ở mức trường dữ liệu tồn tại; grounding, temporal alignment và nguồn gán nhãn còn cần kiểm chứng. DT01 T2 DERIVABLE là cặp caller có thật trong history, chưa đủ rationale prefix.

## Table 3 — Quality assessment

| Dataset | Annotation Quality | Conversation Quality | Vietnamese Relevance | Duplication Rate | Usable Samples |
|---|---|---|---|---|---|
| DS01 | N/A: chưa expert-verify | Preliminary proxies; xem quality report | 1 | 68/22712 within-component excess | 22712 detection candidates; approved 0 |
| DS02 | N/A: chưa expert-verify | Preliminary proxies; xem quality report | 1 | UNVERIFIED | UNVERIFIED |
| DB01 | N/A: chưa expert-verify | Preliminary proxies; xem quality report | 3 | UNVERIFIED | UNVERIFIED |
| DB02 | N/A: chưa expert-verify | Preliminary proxies; xem quality report | 2 | UNVERIFIED | UNVERIFIED |
| DB03 | N/A: chưa expert-verify | Preliminary proxies; xem quality report | 2 | 9851/64836 within-component excess | 31928 detection candidates; approved 0 |
| DB04 | N/A: chưa expert-verify | Preliminary proxies; xem quality report | 1 | 22/37421 within-component excess | 0 detection candidates; approved 0 |
| DT01 | N/A: chưa expert-verify | Preliminary proxies; xem quality report | 3 | 0/200 within-component excess | 200 detection candidates; approved 0 |
| DT02 | N/A: chưa expert-verify | Preliminary proxies; xem quality report | 3 | 3/3840 within-component excess | 3840 detection candidates; approved 0 |
| DT03 | N/A: chưa expert-verify | Preliminary proxies; xem quality report | 2 | 1166/21733 within-component excess | 21733 detection candidates; approved 0 |
| REF01 | N/A: chưa expert-verify | Preliminary proxies; xem quality report | 0 | UNVERIFIED | UNVERIFIED |

Tỷ lệ duplicate trên là tổng excess từng component; không phải tỷ lệ duplicate liên dataset hoặc tỷ lệ trên hội thoại độc lập. Dữ liệu thiếu không được chấm điểm cao.

## Table 4 — Final ranking

| Dataset | Technical Score | License Gate | Source Suitability | Bridge Suitability | Target Suitability | Decision |
|---|---|---|---|---|---|---|
| DS01 | N/A; bound 17.6-99.2 | UNRESOLVED | 5 | 4 | 1 | QUARANTINE |
| DS02 | N/A; bound 0.0-100.0 | UNRESOLVED | 3 | 3 | 1 | QUARANTINE |
| DB01 | N/A; bound 0.0-100.0 | UNRESOLVED | 1 | 5 | 3 | QUARANTINE |
| DB02 | N/A; bound 0.0-100.0 | UNRESOLVED | 1 | 3 | 2 | QUARANTINE |
| DB03 | N/A; bound 0.0-87.5 | UNRESOLVED | 1 | 3 | 2 | QUARANTINE |
| DB04 | N/A; bound 0.0-79.0 | UNRESOLVED | 1 | 1 | 1 | REJECTED |
| DT01 | N/A; bound 10.2-94.3 | FAIL | 1 | 2 | 3 | QUARANTINE |
| DT02 | N/A; bound 6.0-91.5 | UNRESOLVED | 1 | 2 | 3 | PARTIAL_TASK |
| DT03 | N/A; bound 4.8-86.7 | UNRESOLVED | 1 | 1 | 2 | QUARANTINE |
| REF01 | N/A; bound 0.0-100.0 | UNRESOLVED | 0 | 0 | 0 | REFERENCE_ONLY |

Điểm 100 chưa đủ bằng chứng để chốt; khoảng trong bảng là evidence bound rộng theo trọng số, không phải confidence interval thống kê và không dùng để xếp hạng hiệu suất. Source/bridge/target là đánh giá biên tập sơ bộ 0–5 có điều kiện, không phải điểm thực nghiệm. Ưu tiên xử lý thực tế: DS01 → DB01 → DT02 → DS02/DB03 có chọn lọc; không lấy điểm kỹ thuật vượt license gate.

## Table 5 — Final training dataset plan

| Stage | Selected Dataset | Available Samples | Estimated Usable Samples | Required Processing | Priority |
|---|---|---|---|---|---|
| 1 | CSID conditional CORE | 22712 | Train 18169 schema candidates; 22712 all-split shape, không gộp test | Xác nhận data license, nguồn ZIP, original-call grouping, privacy, labels; chỉ train split | P0 |
| 1 optional | ICFD-31k supplementary | 20 public source examples; full UNVERIFIED | UNVERIFIED; không lấy 31000 README làm usable count | Truy cập hợp lệ, đọc full source/chunks, kiểm tra temporal rationale và role | P2 |
| 2 | CSID-VN planned | 0 | 0 hiện tại; đề xuất pilot 200–500 train groups | Chỉ sau review: bản dịch bằng nguồn được phép + người kiểm chứng; không dịch ở audit | P1 |
| 2 optional | DB03 chọn lọc | 64836 | UNVERIFIED after source grouping and rights | Không lấy lại file đã có ở DT01; giữ source ID; loại reasoning khỏi input | P2 |
| 3 partial | DT02 | 3840 | 3840 label-bearing candidates trước dedup/QA; full T1–T3 chưa xác nhận | Review tiếng Việt, xưng hô, ngoại cảnh, role caller, rationale prefix | P1 |
| 3 | Vietnamese full-task target | Chưa có nguồn vượt mọi gate | 0 approved | Cần dữ liệu có quyền dùng và annotation prefix đã kiểm chứng; chưa thực hiện | P0 |
| Evaluation | Vietnamese independent test | Chưa có | UNVERIFIED | Thu thập/được cấp phép và kiểm chứng độc lập về source families; không dùng training | P0 |

## Table 6 — Rejected or quarantined datasets

| Dataset | Reason | Evidence | Required Resolution |
|---|---|---|---|
| DS01 | Conditional CORE Stage 1; unresolved dataset license, archive provenance and original-call split grouping; observed cross-split text collisions; quarantine supplied split and regroup source calls | inventory + compatibility + license manifests | Quyền sử dụng và ground truth/lineage theo gate; DB04 bỏ khỏi full-task recipe |
| DS02 | Full release gated; 20 public examples only; defensive-use restrictions; no automatic gate acceptance | inventory + compatibility + license manifests | Quyền sử dụng và ground truth/lineage theo gate; DB04 bỏ khỏi full-task recipe |
| DB01 | Not created; prioritize after CSID rights and source grouping resolved | inventory + compatibility + license manifests | Quyền sử dụng và ground truth/lineage theo gate; DB04 bỏ khỏi full-task recipe |
| DB02 | Not created; defer until ICFD access and incremental value proven | inventory + compatibility + license manifests | Quyền sử dụng và ground truth/lineage theo gate; DB04 bỏ khỏi full-task recipe |
| DB03 | Exact shared source files with DT01; upstream and translation rights unresolved; no independent test | inventory + compatibility + license manifests | Quyền sử dụng và ground truth/lineage theo gate; DB04 bỏ khỏi full-task recipe |
| DB04 | Defense-action/agent-safety task mismatch; response_text is defensive agent response, not scammer next utterance; observed cross-split text collisions; quarantine supplied split and regroup source calls | inventory + compatibility + license manifests | Quyền sử dụng và ground truth/lineage theo gate; DB04 bỏ khỏi full-task recipe |
| DT01 | Anonymous peer-review-only release; public subset is not full corpus; plans not grounded prefix rationales | inventory + compatibility + license manifests | Quyền sử dụng và ground truth/lineage theo gate; DB04 bỏ khỏi full-task recipe |
| DT03 | No dataset license; expansion/augmentation reuse source families; source and derived indices have different namespaces | inventory + compatibility + license manifests | Quyền sử dụng và ground truth/lineage theo gate; DB04 bỏ khỏi full-task recipe |

## Ba phương án cấu hình

1. **Minimum viable — có điều kiện:** CSID train (18.169 instruction records; 9.087 scam có next+rationale và 9.082 non-scam label-only), CSID-VN pilot từ 200–500 train source groups, và một tập Việt độc lập có quyền sử dụng cần được cung cấp. Pilot là ngân sách đề xuất, không phải dữ liệu đã tồn tại. Hiện tại 0 bridge, 0 full-task Vietnamese target đã được phê duyệt. Lợi ích: ít nguồn, giữ task; hạn chế: chưa đạt Stage 3 đầy đủ. Công sức sơ bộ: chuẩn hóa kỹ thuật 2–4 ngày công, review/dịch pilot 5–10 ngày công; chưa tính thời gian xin quyền và xây test.
2. **Recommended — có điều kiện:** minimum + DT02 tối đa 3.840 detection/full-dialogue explanation candidates + một phần DB03 có source lineage khác biệt, sau quyền dùng và QA. Không dùng rationale toàn hội thoại tại prefix. Quy mô incremental DB03 sau dedup chưa xác định, không cam kết con số. Công sức sơ bộ thêm 4–8 ngày công kỹ thuật và 5–10 ngày công chuyên gia, có thể tăng khi xác minh nhãn. Lợi ích: thêm tiếng Việt; hạn chế: synthetic/translation bias và thiếu prefix rationale.
3. **Extended — có điều kiện:** recommended + ICFD sau khi có access, chọn train conversation IDs thay vì cộng hàng triệu chunks, sau đó mới cân nhắc ICFD-VN. 31.000 source conversations/1.111.071 chunks chỉ là reported full-release volume, usable vẫn UNVERIFIED. ViScamDial core chỉ cân nhắc sau giấy phép mới; 200 synthetic và 63 claimed-real không phải 12.886 corpus đầy đủ. Công sức sơ bộ thêm 5–10 ngày công kỹ thuật + annotation review chưa ước lượng được trước full-data audit. REF01 giữ reference; DB04 và PhoFraudDetect augmentation không nằm trong recipe ban đầu.

Các ngày công là ước lượng chủ quan để lập kế hoạch, không phải đo benchmark. Không bắt đầu bất kỳ phương án training/normalization nào trong audit này.

## Trả lời 13 câu hỏi lựa chọn

1. **CSID và ICFD có đủ tốt làm D-source?** CSID có supervision đúng schema trong ZIP và là ứng viên ưu tiên; chưa đủ license/original-call split evidence để chấp thuận. ICFD full chưa truy cập; 20 ví dụ chứng minh schema và một số cặp source có thật, không chứng minh chất lượng toàn corpus.
2. **Cần cả CSID-VN và ICFD-VN?** Chưa có bằng chứng cần cả hai. Ưu tiên CSID-VN từ train source groups, chỉ thêm ICFD-VN nếu full audit chứng minh bổ sung coverage và supervision.
3. **DB03 thêm giá trị bridge?** Có tiềm năng ở localization/parallel data, nhưng nhiều file trùng byte DT01 và cùng nguồn TeleAntiFraud/BothBosu/ConvLab. Không có incremental volume độc lập được xác nhận; cần quyền dữ liệu gốc, bản dịch và QA.
4. **ScamBench có mismatch?** DB04 có agent-defense action target và response phòng vệ, không phải target caller. Loại khỏi full CSID recipe. REF01 khác hẳn DB04, phù hợp annotation reference sau access; không giả định chúng cùng corpus.
5. **ViScamDial thực dùng bao nhiêu?** Đếm local core là 200 (102 scam/98 legit), có 63 mẫu claimed-real riêng. Không gọi toàn kho dịch là ViScamDial novel dialogues. Số đầy đủ T1–T3 đã được kiểm chứng và được cấp quyền dùng cho dự án: 0 approved; không suy rằng core không có giá trị kỹ thuật.
6. **DT02 đủ làm D-target?** Có 3.840 balanced labeled records, phù hợp ứng viên partial-task. Không đủ bằng chứng cho full CSID prefix-level supervision, Vietnamese authenticity và độc lập test.
7. **PhoFraudDetect đáng dùng?** Có 1.037 gốc, 5.174 mở rộng, 15.522 trong file augmented (bao gồm bản sao/original rows). Không lấy tổng làm unique. Thiếu rationale, data license và có thay đổi namespace Original_Index. Bỏ augmentation khỏi v1 để giảm QA; chưa đủ căn cứ nói mọi augmented record đều chất lượng thấp.
8. **Có thể bỏ nguồn nào?** Bỏ DB04 khỏi training recipe; hoãn PhoFraudDetect expansion/augmentation và ICFD-VN; không nhập lại bản sao DB03/DT01.
9. **Dùng trực tiếp nguồn nào?** CSID có đúng output shape, T1 cần ánh xạ nhãn. Chưa nguồn nào được phê duyệt dùng trực tiếp qua mọi gate. DT02 T1 trực tiếp ở mức schema, T3 chỉ full-dialogue, T2 caller chưa chứng minh.
10. **Nguồn cần annotation?** DT02, DB03, DT01 và DT03 cần prefix-grounded rationale/role checks cho phần thiếu; ICFD cần xác minh chunk evidence sau access. Không điền target rỗng hoặc dùng kế hoạch tổng thể làm rationale.
11. **Có bao nhiêu mẫu hợp lệ mỗi task?** Xem bảng định lượng bên dưới: label-bearing/candidate không phải expert-verified. CSID train 18.169 T1 shape; 9.087 scam next+rationale, 9.082 non-scam label-only. Dev/test giữ riêng. Các nguồn khác chưa được xác nhận full-task prefix supervision.
12. **Independent Vietnamese test?** Chưa có nguồn nào đủ chứng minh độc lập. `subset_real.json` 63 chỉ format sample, peer-review restriction và original provenance unresolved; DT02 synthetic, DB03/DT01 shared lineage; không lấy ngẫu nhiên row để gọi độc lập.
13. **Tổ hợp tối thiểu?** CSID + CSID-VN pilot là thiết kế ít nguồn phù hợp tác vụ nhất có điều kiện, nhưng chưa hoàn chỉnh ViCSA Stage 3. Cần bổ sung Vietnamese target/test hợp lệ trước khi khẳng định phiên bản full-task hoàn chỉnh.

## Số lượng theo tác vụ: observed, candidate và approved

| Dataset/scope | T1 label-bearing nonempty | T2 direct source field | T2 candidate caller pairs | Rationale present (không khẳng định prefix-grounded) | Full CSID shape | Approved training |
|---|---|---|---|---|---|---|
| DS01 | 22712 | 11356 | 0 | 11356 | 22712 | 0 |
| DS02 | 0 | 0 | 0 | 0 | 0 | 0 |
| DB01 | 0 | 0 | 0 | 0 | 0 | 0 |
| DB02 | 0 | 0 | 0 | 0 | 0 | 0 |
| DB03 | 31928 | 0 | 0 | 21795 | 0 | 0 |
| DB04 | 0 | 0 | 0 | 37421 | 0 | 0 |
| DT01 | 200 | 0 | 672 | 0 | 0 | 0 |
| DT02 | 3840 | 0 | 0 | 3833 | 0 | 0 |
| DT03 | 21733 | 0 | 0 | 0 | 0 | 0 |
| REF01 | 0 | 0 | 0 | 0 | 0 | 0 |

DS02 public examples và chunk statistics ở report tổng hợp, không nằm trong full-release counts. Không coi source-level rationale hoặc caller phase là prefix rationale ground truth.


## Phát hiện leakage ảnh hưởng quyết định

**Không chấp nhận split hiện tại của CSID làm đánh giá độc lập.** Exact text collisions đã quan sát qua split, nên leakage gate là FAIL cho bản chia hiện tại; source corpus vẫn là conditional CORE sau giải quyết. Prefix containment ≥200 normalized characters có 12046 cặp qua split, liên quan 6709 record keys khác nhau. Số cặp không phải số source calls. Cần recover original-call IDs hoặc conservative family grouping, sau đó tái audit trước normalization/training. 18.169 train records là raw structural ceiling của split được cung cấp, chưa phải training pool hợp lệ sau regroup; không khuyến nghị giữ dev/test hiện tại làm test độc lập. Không thay hoặc xóa split trong lần audit này.

DB04 cũng có exact cross-split collisions; loại khỏi full-CSID recipe do mismatch và giữ quarantine evidence. DB03↔DT01 có 54.984 shared normalized text hashes trên toàn kho phiên bản, không phải số hội thoại mới.

| Split pair | Prefix-containment candidate pairs |
|---|---|
| DS01:task_SA_dev.json / DS01:task_SA_train.json | 5641 |
| DS01:task_SA_dev.json / DS01:task_SA_test.json | 715 |
| DS01:task_SA_test.json / DS01:task_SA_train.json | 5690 |
