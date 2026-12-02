# Calibration thực tế

| Dataset | Processed | Original Accepted (proposal) | AI Proposals | Conflicts | Needs Review | Human Verified | Pilot status |
|---|---|---|---|---|---|---|---|
| CSID | 0 | 0 | 0 | 0 | 0 | 0 | BLOCKED |
| ICFD | 50 | 0 | 50 | 0 | 50 | 0 | CALIBRATION_NEEDS_HUMAN_REVIEW |
| ViScamDial | 0 | 0 | 0 | 0 | 0 | 0 | BLOCKED |

Kết quả dataset run gần nhất: 50 mẫu; engineering_targets_met=False. CSID chưa có data license xác thực cho ZIP; ViScamDial vẫn peer-review-only. ICFD chỉ được xét snapshot deidentified phục vụ nghiên cứu phòng vệ theo terms đã kiểm, không là blanket approval cho toàn corpus. Freeze và production là cổng riêng: cần multi-round calibration đúng hash và lead decision log. Target 30/50/30 là budget, không là số đã xử lý.

Targets kỹ thuật: label agreement ≥90%, kappa ≥0.80 khi phân phối cho phép, JSON/schema 100%, evidence boundary failures=0. Cần ít nhất hai vòng calibration ổn định và decision log của lead đúng rubric hash. Không đổi định nghĩa nhãn giữa production.

Lệnh calibration ban đầu bị automatic approval review từ chối trước khi chạy do thiếu căn cứ egress cụ thể. Sau chỉ dẫn mới của người dùng, bước privacy/terms chuẩn bị lại snapshot và manifest; chỉ những mẫu được kiểm chứng trong scope mới được xét chạy bằng lệnh trực tiếp được duyệt. Không suy diễn rằng redaction regex đủ clear arbitrary free text.

| Strategy / Scope | Agreement | Grounding Quality | JSON Validity | Observed Tokens | Provider Runtime Seconds |
|---|---|---|---|---|---|
| dual_arbiter / ICFD permitted calibration | 1.0 | Human correctness N/A; low-information subset | 1.0 | 259837 | 650.062 |
| dual_arbiter / harmless fixture smoke | 1.0 | Human correctness N/A; AI reviewer only | 1.0 | 43773 | 55.218 |

Smoke fixtures kiểm chứng đường gọi và orchestration; không thay pilot nguồn, human gold hoặc benchmark chống lừa đảo.
