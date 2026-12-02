# Bridge Dataset Decision — chọn CSID-VN, chưa dịch

## Đối chiếu DB03 và DT01

Có 33 cặp file byte-identical trong local mirror; 16 là JSON/CSV, gồm cả một core JSON rỗng. Chỉ README khác trong các đường dẫn giao nhau đã tải. Danh sách đầy đủ và SHA-256 ở `bridge_identical_files_v2.csv`, `bridge_different_files_v2.csv`. Không coi hai repo là hai corpus độc lập. V1 54984 shared normalized text hashes được tái sử dụng, không tính lại.

| Corpus source namespace | Local source families theo ID/key |
|---|---:|
| TeleAntiFraud:scam | 3353 |
| TeleAntiFraud:harmless | 11011 |
| BothBosu | 1600 |
| ConvLab/DailyDialog | 13118 |
| DB03/gendata/Lừa đảo đầu tư tiền ảo | 3 |
| DB03/gendata/Lừa đảo đặt phòng khách sạn | 10 |
| DB03/gendata/Lừa đảo từ thiện | 5 |
| DB03/gendata/Lừa đảo đặt bàn ăn | 10 |
| DB03/gendata/Lừa đảo định danh cccd | 10 |

Tổng 29120 local source-ID/key families. Đây không phải số hội thoại thật độc lập đã verify hoặc số mẫu full-task usable. Tele scam/harmless tách namespace; translated/localized giữ source ID. BothBosu join bằng exact `dialogue_original`, không mặc định `id` là zero-based CSV row (kiểm tra cho thấy giả định đó không đúng). ConvLab dùng dataset+source split+dialogue_id+original_id. Gendata 38 source records vẫn shared byte-identical giữa repo.

Tele translated: toàn bộ IDs match raw và turn count bảo toàn. Localized scam 1926/1934 và harmless 4657/4700 giữ cùng turn count; 8+43 record có thay đổi turn count, cần QA alignment. ID association không chứng minh semantic translation correctness. DailyDialog NC-SA restriction, source snapshots và bản dịch/localization rights chưa đủ để approve.

**Independent incremental families từ borrowed/mirrored DT01 components: 0.** ViScamDial core riêng có 200 conversation IDs (102 scam/98 legit), ngoài 63 claimed-real samples riêng. 200 IDs chứng minh unique generated IDs tại local, không chứng minh semantic/source seed independence, human ground truth hoặc quyền training. Core có 672 actual caller-next candidate pairs và 0 prefix rationale trực tiếp; phase/tactic/mastermind plan không được chuyển thành gold rationale. Chưa được dùng core làm test độc lập.

## So sánh ba phương án

| Phương án | Giữ CSID supervision | Alignment / domain | Diversity | Annotation / translation effort | Duplication / negative transfer | Quyết định |
|---|---|---|---|---|---|---|
| Chỉ CSID-VN | Kế thừa input + existing next/rationale nếu dịch và kiểm đúng | Parallel source↔VN rõ theo family; cần localization entity cẩn trọng | Hạn chế Korean prosecutorial source | Một pipeline; pilot 200 source-linked train families, chưa có actual derivative | Chủ đích train parallel, giữ holdout families tách biệt; tránh nhầm Korean procedure thành VN | **CHỌN CHÍNH THỨC VỀ THIẾT KẾ V1** |
| CSID-VN + ICFD-VN | CSID giữ task; ICFD chưa chứng minh full-prefix mapping/terms | Có thể thêm India/English-Hinglish transfer | Tiềm năng nhưng chưa đo sau full access | Hai pipeline + QA; chưa thể ước lượng số mẫu hợp lệ/cost ICFD | Thêm country policy/role mismatch và T2 license uncertainty | Loại ICFD-VN khỏi v1; full audit không clear rationale/label/terms gates |
| DB03 translated/localized + parallel nhỏ | Thiếu full CSID prefix rationale; không đủ chỉ đổi schema | Có VN data sẵn nhưng translation/role fidelity chưa verified | Nhiều source domains, có DailyDialog ngoài miền | Giảm raw translation volume nhưng tăng annotation/rights/alignment effort | Shared mirrored source và out-of-domain benign/policy artifacts | RESERVE; không nhập tự động vào full-task SFT |

Đề xuất một bridge duy nhất là **CSID-VN planned**. Pilot budget 200 source-linked train families sau khi split/rights được duyệt; chưa chọn records để dịch, chưa tạo output derivative. Budget family không phải record/instruction sample count. Không dùng closed-source LLM sinh label/rationale; dịch input và target có sẵn cũng cần công cụ được policy cho phép và người kiểm chứng. Tất cả metadata/family IDs lưu riêng, không thêm vào output của model.


## Cập nhật sau full ICFD file audit

Đã đếm 31000 source UIDs và 1111071 chunks qua toàn release. Có 3 skeletons trong 3s rationale, 0 generation families trải qua các split. Original timestamped analyses được kiểm riêng và còn cần grounding review. Vì vậy quyết định **chỉ CSID-VN** vẫn giữ nguyên dựa trên full-file evidence, không còn dựa vào access blocker. ICFD-VN không giải quyết thiếu CSID-grade rationale bằng việc chỉ dịch text; chi phí annotation, permission và family regroup không đủ lợi ích cho V1.
