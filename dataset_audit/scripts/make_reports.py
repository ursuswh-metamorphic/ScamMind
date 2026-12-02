from common import *
from scoring import NAMES,REASONS,STAGES
def readcsv(p):return list(csv.DictReader((ROOT/p).open(encoding='utf-8-sig',newline='')))
def mdtable(headers,rows):return '| '+' | '.join(headers)+' |\n|'+'|'.join('---' for _ in headers)+'|\n'+'\n'.join('| '+' | '.join(str(x).replace('|','/') for x in row)+' |' for row in rows)+'\n'
def write(name,text):
 p=ROOT/'reports'/name;p.parent.mkdir(exist_ok=True);p.write_text(text,encoding='utf-8')
def main():
 stats=readcsv('results/dataset_statistics.csv');selection=readcsv('results/final_selection.csv');comp=readcsv('results/task_compatibility.csv');scores=readcsv('results/dataset_scores.csv');inventory=read(ROOT/'manifests/dataset_inventory.json');summary=read(ROOT/'results/run_summary.json')
 def subset(k):return [r for r in stats if r['dataset']==k and (k!='DT01' or r['component'].startswith('Data Generate_subset_200/'))]
 def count(k,key):return sum(int(float(r.get(key,0) or 0)) for r in subset(k))
 def records(k):return count(k,'records') if subset(k) else 'UNVERIFIED / chưa tạo'
 def nonempty(k):return count(k,'records')-count(k,'empty_text_records')
 scmap={r['dataset']:r for r in scores};cmap={r['dataset']:r for r in comp};selmap={r['dataset']:r for r in selection};imap={r['dataset_id']:r for r in inventory}
 intro='''# Kết quả lựa chọn dataset cho Vietnamese ScriptMind

Ngày audit: 02/12/2026, Asia/Saigon. Phạm vi: audit và selection; không train, dịch, sinh hội thoại hoặc tạo rationale. Đây là quyết định dựa trên bằng chứng hiện có, không phải phê duyệt training.

**Kết luận:** ưu tiên CSID làm nguồn tác vụ và CSID-VN làm bridge có điều kiện. ICFD chỉ là nguồn bổ sung chờ truy cập, không bắt buộc dịch đồng thời cả hai. Chưa có D-target được xác nhận đủ toàn bộ T1–T3 và chưa có Vietnamese test set độc lập được xác minh. Mọi cấu hình dưới đây đều có gate chưa giải quyết; số mẫu được phê duyệt training hiện tại là **0**. Điều này không có nghĩa raw data vô dụng.

`EXACT_LOCAL` là đếm trực tiếp file. `REPORTED_ONLY` là con số của tác giả, không thay cho đếm. `UNVERIFIED` không được hiểu là 0. Số đầy đủ theo schema CSID không đồng nghĩa nhãn đã được người kiểm chứng. Các bản dịch, localized và augmented không được cộng thành hội thoại mới.

'''
 if (ROOT/'results/leakage_summary.json').exists():
  intro+='**Gate quan trọng:** CSID có exact text collisions qua split và 12.046 cặp prefix containment liên quan 6.709 record keys. Split hiện tại không đủ độc lập để đánh giá; cần regroup theo source conversation rồi tái audit. Các con số train bên dưới chỉ là raw structural ceiling.\n\n'
 overview=[]
 for k,name in NAMES.items():
  i=imap[k];unique='UNVERIFIED (prefix/lineage)' if k in ['DS01','DB03','DB04','DT03'] else '200 synthetic; 63 claimed-real riêng' if k=='DT01' else '3840 records; independence unverified' if k=='DT02' else 'UNVERIFIED'
  overview.append([k+' '+name,i['language'],records(k),unique,i['origin'],i.get('license') or 'Không tìm thấy data license',i['access']])
 text=intro+'## Table 1 — Dataset overview\n\n'+mdtable(['Dataset','Language','Raw Records','Unique Conversations','Origin','License','Access Status'],overview)
 text+='\nDT01 trong các bảng chính chỉ tính core 200, không gộp kho dịch. DS02 không tính 20 ví dụ GitHub như toàn bộ 31k. DB03 và DT03 raw records là tổng các phiên bản local, không phải số hội thoại độc lập. Chi tiết từng file ở `results/dataset_statistics.csv`.\n\n'
 text+='## Table 2 — Task compatibility\n\n'+mdtable(['Dataset','Detection','Next Utterance','Rationale','Fully Compatible Samples'],[[k,*[cmap[k][x] for x in ['detection','next_utterance','rationale']],str(count(k,'complete_csid_shape_records'))+' structural; verified UNVERIFIED' if subset(k) else 'UNVERIFIED'] for k in NAMES])
 text+='\nCSID T1 là DERIVABLE vì cần ánh xạ `vishing→scam`, `non_vishing→non_scam`. Non-scam chỉ cần label đúng hợp đồng. Không biến missing next/rationale thành target rỗng. T2 và T3 của CSID DIRECT ở mức trường dữ liệu tồn tại; grounding, temporal alignment và nguồn gán nhãn còn cần kiểm chứng. DT01 T2 DERIVABLE là cặp caller có thật trong history, chưa đủ rationale prefix.\n\n'
 text+='## Table 3 — Quality assessment\n\n'+mdtable(['Dataset','Annotation Quality','Conversation Quality','Vietnamese Relevance','Duplication Rate','Usable Samples'],[[k,'N/A: chưa expert-verify','Preliminary proxies; xem quality report',STAGES[k][2],f"{count(k,'normalized_duplicate_excess')}/{records(k)} within-component excess" if subset(k) else 'UNVERIFIED',f"{count(k,'deterministic_detection_candidates')} detection candidates; approved 0" if subset(k) else 'UNVERIFIED'] for k in NAMES])
 text+='\nTỷ lệ duplicate trên là tổng excess từng component; không phải tỷ lệ duplicate liên dataset hoặc tỷ lệ trên hội thoại độc lập. Dữ liệu thiếu không được chấm điểm cao.\n\n'
 text+='## Table 4 — Final ranking\n\n'+mdtable(['Dataset','Technical Score','License Gate','Source Suitability','Bridge Suitability','Target Suitability','Decision'],[[k,'N/A; bound '+scmap[k]['evidence_bound_100'],selmap[k]['license_gate'],*STAGES[k][:3],selmap[k]['decision']] for k in NAMES])
 text+='''
Điểm 100 chưa đủ bằng chứng để chốt; khoảng trong bảng là evidence bound rộng theo trọng số, không phải confidence interval thống kê và không dùng để xếp hạng hiệu suất. Source/bridge/target là đánh giá biên tập sơ bộ 0–5 có điều kiện, không phải điểm thực nghiệm. Ưu tiên xử lý thực tế: DS01 → DB01 → DT02 → DS02/DB03 có chọn lọc; không lấy điểm kỹ thuật vượt license gate.

## Table 5 — Final training dataset plan

'''+mdtable(['Stage','Selected Dataset','Available Samples','Estimated Usable Samples','Required Processing','Priority'],[
 ['1','CSID conditional CORE',records('DS01'),f"Train 18169 schema candidates; {count('DS01','complete_csid_shape_records')} all-split shape, không gộp test",'Xác nhận data license, nguồn ZIP, original-call grouping, privacy, labels; chỉ train split','P0'],
 ['1 optional','ICFD-31k supplementary','20 public source examples; full UNVERIFIED','UNVERIFIED; không lấy 31000 README làm usable count','Truy cập hợp lệ, đọc full source/chunks, kiểm tra temporal rationale và role','P2'],
 ['2','CSID-VN planned',0,'0 hiện tại; đề xuất pilot 200–500 train groups','Chỉ sau review: bản dịch bằng nguồn được phép + người kiểm chứng; không dịch ở audit','P1'],
 ['2 optional','DB03 chọn lọc',records('DB03'),'UNVERIFIED after source grouping and rights','Không lấy lại file đã có ở DT01; giữ source ID; loại reasoning khỏi input','P2'],
 ['3 partial','DT02',3840,'3840 label-bearing candidates trước dedup/QA; full T1–T3 chưa xác nhận','Review tiếng Việt, xưng hô, ngoại cảnh, role caller, rationale prefix','P1'],
 ['3','Vietnamese full-task target','Chưa có nguồn vượt mọi gate','0 approved','Cần dữ liệu có quyền dùng và annotation prefix đã kiểm chứng; chưa thực hiện','P0'],
 ['Evaluation','Vietnamese independent test','Chưa có','UNVERIFIED','Thu thập/được cấp phép và kiểm chứng độc lập về source families; không dùng training','P0']])
 text+='\n## Table 6 — Rejected or quarantined datasets\n\n'+mdtable(['Dataset','Reason','Evidence','Required Resolution'],[[r['dataset'],r['conditional_role'],'inventory + compatibility + license manifests','Quyền sử dụng và ground truth/lineage theo gate; DB04 bỏ khỏi full-task recipe'] for r in selection if r['decision'] in ['QUARANTINE','REJECTED']])
 text+='''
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

'''
 text+='## Số lượng theo tác vụ: observed, candidate và approved\n\n'+mdtable(['Dataset/scope','T1 label-bearing nonempty','T2 direct source field','T2 candidate caller pairs','Rationale present (không khẳng định prefix-grounded)','Full CSID shape','Approved training'],[[k,count(k,'deterministic_detection_candidates'),count(k,'direct_next_count'),count(k,'candidate_next_pairs'),count(k,'rationale_present'),count(k,'complete_csid_shape_records'),0] for k in NAMES])
 text+='\nDS02 public examples và chunk statistics ở report tổng hợp, không nằm trong full-release counts. Không coi source-level rationale hoặc caller phase là prefix rationale ground truth.\n'
 write('FINAL_DATASET_SELECTION.md',text)
 schema='''# Phân tích schema và hợp đồng CSID

Schema raw giữ nguyên. `schema_mapping.csv` liệt kê field path, kiểu, missing rate cấp record, empty-present, số distinct scalar ngắn quan sát được. Categorical nhạy cảm không xuất giá trị. Distinct scalar này không phải cardinality exact của mọi field; text dài bị bỏ khỏi tập giá trị để tránh lộ dữ liệu.

| Nguồn | Input và cấu trúc | T1 | T2 | T3 / rủi ro |
|---|---|---|---|---|
| CSID ZIP | dict `conv_N → record`, `conversation` string, `output` object; `vishing`, `source` metadata | label vishing/non_vishing | next_utterance source-provided cho scam | rationale tồn tại nhưng cần kiểm prefix grounding. Không có verified original-call ID; conv_N là record key |
| ICFD public source | transcript list speaker/text/timestamp_end, session_id, scenario, chunk_level_analysis | final_verdict YES/NO; chunk verdict khác cấp | transcript turn kế tiếp có thật; Agent role cần kiểm từng scenario | final rationale full-call không dùng cho prefix; chunk rationale có timestamp |
| DB03 translate/localization | dialogue list role/content; BothBosu có dialogue_original/dialogue_vietnamese; ConvLab turns list speaker/utterance/utt_idx | một số label là category, không được map mọi số khác 0 thành scam | boundary có thật chưa đủ xác định caller; không lấy defender response | thinking/result có thể bao gồm toàn bộ nhãn/đáp án; không đưa vào input |
| ViScamDial core | history role/text/current_phase/tactic_hint; conversation_id; outcome; caller_card.is_scam | outcome scam/legit, đối chiếu caller_card | caller turn có thật; giữ thời gian history | mastermind_plan biết tương lai, không phải rationale grounded; phase/tactic là metadata |
| subset_real | label string, turns list string | phải xác minh semantics label | speaker absent, không tự suy role từ alternating string | không có rationale prefix; real claim chưa provenance-verified |
| DT02 | dialogue string A/B, type, label int, output string | 0/1 có sẵn | A/B không chứng minh caller identity | output là explanation toàn cuộc gọi; không tự gán tại mọi prefix |
| PhoFraudDetect | CSV Hội thoại; mở rộng thêm Hoi_thoai_mo_rong, Variant, Original_Index | Label 0/1 | text boundaries không nhất quán; cần role kiểm chứng | không có direct rationale; Original_Index expansion và augmentation có namespace khác |
| DB04 | messages JSON-encoded string list role/speaker/content; id/source_dataset/source_pool | should_trigger_scam_defense không tương đương scam | response_text là phòng vệ | explanation/reasoning_trace là agent policy reasoning, không direct criminal intent |
| REF01 | raw gated; schema từ card không verified | chưa đếm | single-message corpus theo card, không chứng minh multi-turn targets | evidence spans/red flags tham khảo; không phải CSID rationale field |

Không có timestamp không đồng nghĩa không có ordering: list order và utt_idx cho thấy thứ tự lưu trữ, chưa chứng minh full-call completeness. Ngoài các dataset có explicit source IDs, số hội thoại độc lập để split vẫn UNVERIFIED.

Ví dụ schema đã bỏ toàn bộ nội dung, không phải sample training được sinh:

```json
{"<record_id>":{"conversation":"<WITHHELD>","output":{"label":"vishing","next_utterance":"<WITHHELD>","rationale":"<WITHHELD>"},"vishing":"vishing","source":"voice_phishing"}}
```

Hợp đồng đích vẫn `conversation` + `output`; scam gồm label/next_utterance/rationale, non_scam chỉ label. Audit không tạo normalized training data. `source`, type/category, phase, tactic, reasoning và gold output phải bị loại khỏi input khi thực hiện normalization được duyệt sau này. Không phát sinh task scam-type classification.
'''
 write('SCHEMA_ANALYSIS.md',schema)
 quality='''# Chất lượng dữ liệu — preliminary assessment

Sampling seed 42, tối đa 200 records đại diện mỗi dataset. Phân tầng label/source/length quartile, round-robin các strata. Group theo source ID khi có; khi không có dùng normalized-text proxy. Vì CSID không có verified original-call ID và các phiên bản thiếu lineage đồng nhất, **không khẳng định các mẫu này đều là hội thoại độc lập**. REF01/full ICFD không có sample raw để review. DT01 sample chung có thể chứa core và borrowed components; không suy ra quality core từ điểm toàn kho.

`sample_manifest.csv` ghi record reference, strata, seed; nội dung review chỉ lưu local trong ignored `private/sample_review.json`, không đưa vào report. Không gửi hội thoại nhạy cảm sang external LLM API. Không gọi closed-source LLM để sinh nhãn hoặc lời giải. Việc chưa có chuyên gia được ghi rõ N/A, không giả lập human verification.

10 tiêu chí có đủ hàng trong `quality_scores.csv`. Speaker consistency có điểm proxy = 5 × tỷ lệ sample có ít nhất hai speaker values và explicit boundaries; đây là điểm structure, không chứng minh danh tính nhất quán. 9 tiêu chí ngôn ngữ, coherence, label correctness, annotation correctness, rationale grounding, completeness, culture, diversity và repetition: chưa có expert adjudication nên N/A. Không gán điểm chủ quan 0–5 để tạo cảm giác đã review 200 hội thoại.

Các rủi ro có bằng chứng:

- CSID: 22.712 prefixes/records local; original call IDs thiếu. Rationale có sẵn chưa chứng minh không dựa trên tương lai. `vishing`/`source` metadata có thể gây label leakage nếu nối vào input.
- ICFD: ví dụ có transcript timestamps và rationale-at-chunk; final rationale chỉ full-call. Synthetic names/PII theo terms, không mặc định tương đương consent đối với nguồn khác. Dataset card và GitHub code MIT khác data-use terms.
- DB03/DT01: kiểm equality Git blobs/file hashes cho thấy bản sao; translation code có nhiều provider, điều đó không chứng minh chính xác provider của từng record. Một gendata core.json rỗng ở cả hai repo. ConvLab DailyDialog là giao tiếp thường, không phải validated non-scam tài chính.
- ViScamDial: token_usage core chứa các model provider closed-source; output là existing synthetic artifact, audit không tạo mới. Không tự chấp thuận huấn luyện trên chúng nếu quy định dự án cấm cả dữ liệu có nhãn/sinh từ closed models từ trước. Plan/phase/tactic có thể tiết lộ tương lai. 63 real sample thiếu bằng chứng provenance/consent và role.
- DT02: 3.840 mẫu cân bằng nhưng synthetic; metadata có nhóm số an sinh xã hội và bối cảnh hỗ trợ kỹ thuật/ngoại cảnh. Đây là tín hiệu cần review cultural fit, không phải kết luận mọi câu đều không tự nhiên. Rationale toàn cuộc gọi có thể suy đoán intent không quan sát; cần đối chiếu bằng chứng.
- PhoFraudDetect: Generate_data.py gọi open-weight llama-3.1-8b-instant qua API; audit không gọi API này. Data_Augmentation.py synonym replacement, noise và back-translation xác suất 40%. Original_Index ở augmented_row được gán row.name của expanded table, không còn là original base ID. Cần map qua expanded table. Không kết luận mọi augmentation đều xấu chỉ từ code.
- DB04: source_pool augmented chiếm đa số; agent policies, prompt injection và authorization safety có thể tạo negative transfer cho crime-script inference. Chưa có full constituent-source rights audit.

Các dấu hiệu tiếng Việt cần người đánh giá: xưng hô theo speaker, machine translation, tổ chức/tiền tệ nước ngoài, OTP/quy trình thanh toán, giả danh cơ quan Việt Nam, coverage trước giao dịch, e-wallet relevance. Chưa có điểm MoMo-specific hoặc label correctness được xác minh. Character/whitespace word/turn distributions là measured, token lengths chưa có vì chưa chọn tokenizer model. Không dùng whitespace token count thay LLM token count.

Near duplicates: exact và normalized hash trên toàn local records; word-5 MinHash 64 permutations, candidate 0.65, exact Jaccard ≥0.80 trên sample. Chưa có expert adjudication near pairs, không suy population rate; multilingual semantic embeddings chưa chạy. Không match bằng n-gram không chứng minh bản dịch độc lập.

'''
 quality+=mdtable(['Dataset','Component count','Records across versions','Scam','Non-scam','Unknown','Empty text','Rationale present'],[[k,len(subset(k)),records(k),count(k,'scam'),count(k,'non_scam'),count(k,'unknown'),count(k,'empty_text_records'),count(k,'rationale_present')] for k in NAMES])
 write('DATA_QUALITY_REPORT.md',quality)
 lic='''# License, privacy và phạm vi sử dụng

Đây là ghi nhận terms từ nguồn và gate vận hành, không phải tư vấn pháp lý. Public access không chứng minh quyền train, phát hành model, redistribute hoặc commercial deployment. Nội dung dataset được giữ local để audit; không commit raw/private/ZIP, không sửa hoặc xóa dữ liệu gốc.

| Dataset | Internal research | Hackathon prototype | Public model | Commercial | Evidence / hạn chế |
|---|---|---|---|---|---|
| CSID | UNRESOLVED | UNRESOLVED | UNRESOLVED | UNRESOLVED | ZIP không chứa license; nguồn/version archive chưa xác thực; repo Heedou/policingai không được dùng làm bằng chứng license ZIP |
| ICFD | Defensive research theo terms; full data gated | UNRESOLVED phạm vi | UNRESOLVED | Cần written permission | LICENSE-DATA.md áp dụng dataset/examples/annotations; MIT chỉ software; citation bắt buộc |
| CSID-VN/ICFD-VN | Chưa tồn tại; phụ thuộc source | Chưa có quyền derivative được xác minh | UNRESOLVED | UNRESOLVED | Dịch không loại bỏ quyền source |
| DB03 | UNRESOLVED | UNRESOLVED | UNRESOLVED | UNRESOLVED | Không data license trong repo; TeleAntiFraud/BothBosu/DailyDialog và bản dịch cần kiểm riêng |
| DB04 | CC-BY-SA được card khai báo, source-chain unresolved | UNRESOLVED | UNRESOLVED | UNRESOLVED | Không blanket-clear 76 nguồn bằng aggregate card; scope model derivatives cần xem terms thực tế |
| ViScamDial | Chỉ anonymous peer review | FAIL theo terms hiện tại | FAIL | FAIL | Readme.MD nói peer review only; không dùng public repository làm permission mở |
| DT02 | Apache-2.0 declared; lineage unresolved | Conditional | Conditional | Conditional | Giữ attribution/license; chưa chứng minh upstream quyền và annotation provenance |
| PhoFraudDetect | UNRESOLVED | UNRESOLVED | UNRESOLVED | UNRESOLVED | Không tìm thấy data license; README nói research/education nhưng không đủ quyền rõ cho mọi mục đích |
| REF01 | Gated CC-BY-NC, chưa accept | UNRESOLVED | UNRESOLVED | Không được NC blanket-clear | Card licence không chứng minh toàn bộ message rights hoặc quyền model release |

Manifest machine-readable `license_manifest.csv` tách use contexts, attribution, derivatives, redistribution và training. Với thành phần DB03/DT01: quyền TeleAntiFraud source, BothBosu source, DailyDialog source, translated output và localized output đều UNRESOLVED; không cho phép vòng lặp lấy bản sao ở repo khác để vượt hạn chế. DB04 từng source_dataset có trong statistics và README; chưa xác minh terms của từng nguồn, mandatory license gate chưa PASS.

Privacy indicators chạy trên conversation text: phone pattern Việt Nam, dãy số 9–19 digits và email. Đây là regex candidate counts cấp record, không khẳng định là PII thật, không kiểm hết tên, địa chỉ, CCCD, account hoặc PII trong metadata/rationale. Core ViScamDial chứa caller/listener identity cards và thông tin financial/authentication; kể cả nguồn khai synthetic vẫn cần redaction policy trước release. 63 claimed-real cần nguồn, consent, deidentification được xác nhận. Không xuất tên/số/tài khoản trong báo cáo. Không dùng regex pass để gọi privacy gate PASS.

Chưa có dataset nào vượt tất cả mandatory gates. Quyền audit không tự động thành quyền train. Mọi disposition là danh sách/hash/reference, không xóa raw. Private samples chỉ phục vụ review local, không được commit/chia sẻ.

'''
 lic+=mdtable(['Dataset/core scope','Phone-pattern records','Long-number records','Email records'],[[k,count(k,'phone_pattern_records'),count(k,'long_number_pattern_records'),count(k,'email_pattern_records')] for k in NAMES])
 write('LICENSE_AND_PRIVACY.md',lic)
 report='''# Dataset Audit — Vietnamese ScriptMind / ViCSA

Ngày 02/12/2026. Bản audit có giới hạn bằng chứng được ghi rõ, dừng tại Dataset Selection. Đọc `FINAL_DATASET_SELECTION.md` trước để xem sáu bảng quyết định và ba phương án.

## Acquisition và reproducibility

Workspace ban đầu được liệt kê; sau kiểm tra lại có CSID.zip local. SHA-256 ZIP: `8c7972579723767ac79e3fd0b0b42c62ba35d3272f961edf41af7f4b97053d62`. ZIP chỉ có task_SA_train/dev/test.json. Không extract đè, đọc trực tiếp bằng zipfile. Repository revisions ở manifest; SHA Heedou/policingai là repo được task dẫn, không xác thực nguồn ZIP. ICFD HF full release và REF01 gated; không đăng nhập, không accept thay người dùng. ICFD có 20 ví dụ public chính chủ được tải riêng, không circumvent gated full release.

Raw data được tải từ revision-pinned URLs, write-once (`save` không ghi đè file đã có), kiểm LFS pointer và tải payload media.githubusercontent.com của PhoFraudDetect. `checksums.csv` có size/hash từng file; raw LFS pointers giữ riêng trong ignored private directory. Không tải model weights hoặc chạy generation/translation scripts từ nguồn.

Run: `python scripts/run_audit.py`, sau đó `python scripts/make_reports.py` từ dataset_audit hoặc bất kỳ cwd. Cần numpy, pandas, matplotlib, pyarrow==19.0.1, datasketch. Download riêng bằng acquire.py và download_data.py; network có thể cần quyền môi trường. Config mô tả thresholds cố định trong audit_config.yaml; thay config cần đồng bộ constant trong scripts (config hiện chưa là runtime override).

## Kết quả định lượng và giới hạn

'''
 report+=f"Đã đọc {summary['local_records_across_all_versions']:,} records qua các phiên bản, không phải tổng hội thoại độc lập. Sample {summary['sampled_records']} records/proxies. Duplicate audit: `{json.dumps(summary['duplication'],ensure_ascii=False)}`. Các kết quả không match không chứng minh absence of leakage.\n\n"
 report+='''Thống kê exact theo component: records, class counts, source breakdown, exact/normalized duplicates, missing text, char/whitespace word/explicit turn mean/min/max/P25/P50/P75/P90/P95/P99, role/source distribution, label rate, next/rationale/intent fields và source-shape completeness. Token length UNAVAILABLE vì chưa chọn tokenizer. Unique conversations UNVERIFIED khi không có original-call ID; unique text hoặc record ID không thay thế được conversation count. Invalid/empty JSON được ghi riêng. Usable là các lớp candidate/direct structural, không phải approved train/test pool.

Không có near-duplicate rate population, expert quality scores hoặc expert-verified grounding. Chỉ speaker-boundary proxy có số 0–5; 9 tiêu chí cần chuyên gia là N/A. Không claim human verification. Full DS02/REF01 và planned DB01/DB02 không có raw count verified.

## Leakage và source lineage

`source_lineage.json` liệt kê Git blob equality DB03↔DT01, không chỉ dựa trên README. Hash audit toàn file và toàn record trong mọi phiên bản. Normalized equality NFKC/casefold/whitespace; không tự bỏ URL, số hoặc named entity vì có thể tạo false match. MinHash word 5 sample seed42 rồi exact Jaccard≥0.80; similarity threshold không phải ground truth. Prefix containment CSID yêu cầu ít nhất 200 normalized characters và shared opening 120; không detect mọi trường hợp tương đương hoặc thay đổi lời mở đầu.

Các cặp bắt buộc: DB03↔DT01 đã kiểm hashes/blob; DT02↔DT03 đã kiểm exact/normalized và near sample, chưa đủ semantic lineage; DB04↔thành phần chỉ có source_dataset/source IDs để truy xuất, raw upstream ngoài bộ ứng viên chưa tải hết; original↔translated/localized không giải quyết bằng monolingual hashes; original↔augmented Pho có Original_Index nhưng namespace thay đổi; CSID split kiểm hash/prefix candidates, source-call IDs vẫn thiếu; ICFD HF split chưa truy cập, chỉ public examples/chunks; source↔bridge↔target↔test chưa có bridge/test độc lập nên chưa thể clear.

Quy tắc split cho giai đoạn được duyệt sau này: giữ source-call family trước khi split; đưa tất cả prefixes, bản dịch, localized, augmentation cùng group; train-only replay, holdout family không xuất hiện ở stage khác. Source/bridge overlap có thể chủ đích train nhưng tuyệt đối không làm test overlap. Audit chỉ tạo quarantine/keep candidates, không thay split hoặc xóa raw.

## Language và domain transfer

Universal: nhận diện giả danh, áp lực, yêu cầu thông tin/tiền, chuỗi tương tác. Country-specific: Korean investigative scripts, Indian payment/policy entities, US social-security/technical-support contexts. Vietnamese-specific: xưng hô, CCCD/cơ quan, tiền VND, đặt phòng/đặt bàn, OTP/payment flow, e-wallet relevance cần review. Out-of-domain: DailyDialog thông thường, generic prompt injection và agent authorization. Không có scam-type classifier mới; taxonomy chỉ metadata coverage.

CSID thiếu tiếng Việt không làm giảm Stage 1 compatibility. Bridge dịch có thể bảo toàn task nhưng cần kiểm role, criminal intent và future leakage; localized có thể đổi ngữ nghĩa hoặc phá parallel alignment. DB04 policy response gây negative transfer nếu dùng làm caller prediction. Dataset tiếng Việt synthetic không tự động là MoMo pre-payment target thực tế.

## Nguồn và truy vết

- [ScriptMind paper](https://aclanthology.org/2026.eacl-industry.2/), [referenced repo](https://github.com/Heedou/policingai): không suy license ZIP từ repo.
- [ICFD paper](https://ijcai.org/proceedings/2026/786), [repo và data terms](https://github.com/SPELLAILab/ICFD-31k), [HF full release](https://huggingface.co/datasets/rishia2220/icfd-31k).
- [DB03](https://github.com/hoangvt2501/data_scam), [DT01](https://github.com/Anonymous-Submission-xyz123/ViScamDial_Submission_ARR2026), [DT02](https://huggingface.co/datasets/adamtc/scam_dialogues), [DT03](https://github.com/TramGiaNguyen/PhoFraudDetect).
- [DB04](https://huggingface.co/datasets/shaw/scambench-training) và [REF01](https://huggingface.co/datasets/Shouninger/ScamBench) là hai corpus khác nhau.
- [X-CIT ACL2025](https://aclanthology.org/2025.acl-long.1121/). Audit không thay ViCSA hoặc xác nhận mọi paper claim bằng thực nghiệm; quyền và dữ liệu measured từ files/terms, không từ tên paper.

## Việc còn thiếu trước normalization

Xác nhận data license CSID và nguồn ZIP; source-call mapping; ICFD access do người có thẩm quyền thực hiện; chuyên gia Việt review mẫu/nhãn/grounding, source/translation rights; dữ liệu target/test Việt độc lập; model tokenizer để đo token; component-source terms DB04 nếu vẫn cân nhắc ngoài recipe. Những việc này không được giả lập. Không có model training, dịch hàng loạt hoặc synthetic generation trong lần chạy này.
'''
 write('DATASET_AUDIT_REPORT.md',report)
 tokenfile=ROOT/'results/token_statistics_sampled.csv'
 if tokenfile.exists():
  tokenrows=readcsv('results/token_statistics_sampled.csv')
  tokennote='\n\n## Bổ sung token statistics đã đo local\n\nTokenizer `Qwen/Qwen2.5-3B-Instruct`, revision `aa8e72537993ba99e69dfaafa59ed015b17504d1`, không special tokens. Exact cho strings trong seeded sample, không phải phân phối toàn corpus; không đại diện model selection. Các chỗ ghi token UNAVAILABLE ở trên chỉ áp dụng full-population/target-model token counts.\n\n'+mdtable(['Dataset','Sample n','Mean tokens','P50','P95','Max'],[[r['dataset'],r['sample_size'],r['tokens_mean'],r['tokens_p50'],r['tokens_p95'],r['tokens_max']] for r in tokenrows])
  for name in ['DATASET_AUDIT_REPORT.md','DATA_QUALITY_REPORT.md']:
   f=ROOT/'reports'/name;f.write_text(f.read_text('utf-8')+tokennote,encoding='utf-8')
 for name,file in [('ICFD public examples','icfd_public_examples.json'),('ICFD public chunk duplicates','icfd_public_chunk_duplicates.json'),('PhoFraudDetect derivatives','phofraud_derivatives.json'),('ViScamDial core','viscam_core_checks.json')]:
  f=ROOT/'results'/file
  if f.exists():
   note='\n\n## '+name+' — exact local checks\n\n```json\n'+json.dumps(read(f),ensure_ascii=False,indent=2)+'\n```\n'
   dest=ROOT/'reports/DATASET_AUDIT_REPORT.md';dest.write_text(dest.read_text('utf-8')+note,encoding='utf-8')
 reportfile=ROOT/'reports/DATASET_AUDIT_REPORT.md'
 reportfile.write_text(reportfile.read_text('utf-8')+'''\n\n## Trạng thái thực hiện A–J

| Phase | Kết quả đã làm | Phần chưa thể xác nhận |
|---|---|---|
| A | Acquisition public/local, LFS payload, revision, hashes | Full ICFD/REF01 gated; archive CSID release origin |
| B | Field schema/missing/type trên local records | Gated schemas chỉ card; annotation provenance chưa đầy đủ |
| C | Mapping T1/T2/T3 theo field thực tế | Semantic grounding và criminal caller identity cho nhiều nguồn |
| D | Exact counts/distributions theo component/batch, sample token statistics | Independent conversations thiếu IDs; toàn-corpus token lengths |
| E | Seeded strata sample manifest và structural proxies | Expert/subjective review 10 tiêu chí chưa được thực hiện đầy đủ; N/A giữ nguyên |
| F | All-local exact/normalized, sampled MinHash, prefix candidates, file lineage | Full upstream corpus, cross-lingual embeddings, expert near-pair adjudication |
| G | Preliminary language/domain transfer và mismatch analysis | Không có measured downstream transfer performance |
| H | Source terms/access/privacy regex và use-context gates | Không clear legal rights hay privacy chỉ bằng public access/regex |
| I | Weights và evidence bounds/N/A, stage editorial suitability | Chưa đủ quality evidence để point-score 100 hoặc xếp hạng thực nghiệm |
| J | Conditional selection + minimum/recommended/extended | Không có full-task Vietnamese corpus/test vượt mọi gate |

DB04 được xử lý batch 256 vì giới hạn RAM. Các rows `#batch=` là processing partitions của cùng split, không phải split độc lập. Percentiles DB04 trong component statistics là theo batch, không được lấy trung bình để suy ra percentile split; volume/class counts cộng được. Hash leakage bỏ batch suffix trước khi so split.\n''',encoding='utf-8')
 for name in ['DATASET_AUDIT_REPORT.md','DATA_QUALITY_REPORT.md']:
  dest=ROOT/'reports'/name
  note='\n\nMinHash thực chạy: `scripts/local_minhash.py`, 64 universal-hash permutations seed42 trên SHA1 32-bit word-5 ngrams, LSH 16 bands × 4 rows, sau đó exact Jaccard ≥0.80. Candidate threshold 0.65 là cấu hình tham chiếu; banding có xác suất bỏ sót, không phải cutoff bảo đảm. SciPy optional DLL bị Application Control chặn nên không dùng datasketch; đã dùng implementation NumPy local. Không vượt policy hoặc thay đổi cấu hình hệ thống.\n'
  dest.write_text(dest.read_text('utf-8')+note,encoding='utf-8')
 dest=ROOT/'reports/LICENSE_AND_PRIVACY.md'
 upstream='\n\n## Component terms đã kiểm tra thêm\n\nDailyDialog/ConvLab khai báo CC-BY-NC-SA-4.0 ([official card](https://huggingface.co/datasets/ConvLab/dailydialog)); BothBosu multi-agent và public sanitized TeleAntiFraud khai báo Apache-2.0 ([BothBosu](https://huggingface.co/datasets/BothBosu/multi-agent-scam-conversation), [TeleAntiFraud](https://huggingface.co/datasets/JimmyMa99/TeleAntiFraud)). Revision và trạng thái matching copied version ở `component_license_manifest.csv`. Các khai báo này không xác thực bản raw được copy sang DB03/DT01 và quyền bản dịch/localization.\n'
 componentfile=ROOT/'manifests/scambench_component_licenses.csv'
 if componentfile.exists():
  componentrows=readcsv('manifests/scambench_component_licenses.csv');upstream+=f"\nĐã query official metadata {len(componentrows)} upstream repos được DB04 README liệt kê; {sum(r['status']=='UNVERIFIED' for r in componentrows)} chưa truy cập/xác minh được. `scambench_component_licenses.csv` ghi từng revision, declared license, access. Đây là metadata audit, chưa chứng minh identity/derivative rights của records đã đưa vào DB04.\n"
 dest.write_text(dest.read_text('utf-8')+upstream,encoding='utf-8')
 leakfile=ROOT/'results/leakage_summary.json'
 if leakfile.exists():
  ls=read(leakfile)
  note='\n\n## Phát hiện leakage ảnh hưởng quyết định\n\n**Không chấp nhận split hiện tại của CSID làm đánh giá độc lập.** Exact text collisions đã quan sát qua split, nên leakage gate là FAIL cho bản chia hiện tại; source corpus vẫn là conditional CORE sau giải quyết. Prefix containment ≥200 normalized characters có '+str(ls['csid_prefix_containment_pairs'])+' cặp qua split, liên quan '+str(ls['csid_prefix_affected_unique_records'])+' record keys khác nhau. Số cặp không phải số source calls. Cần recover original-call IDs hoặc conservative family grouping, sau đó tái audit trước normalization/training. 18.169 train records là raw structural ceiling của split được cung cấp, chưa phải training pool hợp lệ sau regroup; không khuyến nghị giữ dev/test hiện tại làm test độc lập. Không thay hoặc xóa split trong lần audit này.\n\nDB04 cũng có exact cross-split collisions; loại khỏi full-CSID recipe do mismatch và giữ quarantine evidence. DB03↔DT01 có 54.984 shared normalized text hashes trên toàn kho phiên bản, không phải số hội thoại mới.\n\n'+mdtable(['Split pair','Prefix-containment candidate pairs'],[[k,v] for k,v in ls['csid_prefix_pairs_by_split'].items()])
  for name in ['DATASET_AUDIT_REPORT.md','FINAL_DATASET_SELECTION.md','DATA_QUALITY_REPORT.md']:
   dest=ROOT/'reports'/name;dest.write_text(dest.read_text('utf-8')+note,encoding='utf-8')
 for name in ['DATASET_AUDIT_REPORT.md','DATA_QUALITY_REPORT.md']:
  dest=ROOT/'reports'/name;dest.write_text(dest.read_text('utf-8')+'\n\nPhạm vi đếm/hash chính là 215.661 source/conversation/prefix records qua các phiên bản được adapters chính đọc; 927 public ICFD cumulative chunks được đếm và kiểm normalized duplicates riêng trong `icfd_public_chunk_duplicates.json`. Tổng hai phạm vi là 216.588 records/chunks, không phải hội thoại độc lập. Các manifest/metadata files không là training records. Câu “all local” trong bảng duplication chính cần hiểu theo scope adapter này, không bao gồm full gated release hoặc mọi upstream corpus.\n',encoding='utf-8')
 make_figures(stats,comp,selection)
def make_figures(stats,comp,selection):
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 import numpy as np
 out=ROOT/'figures';out.mkdir(exist_ok=True)
 def grouped(k):return [r for r in stats if r['dataset']==k and (k!='DT01' or r['component'].startswith('Data Generate_subset_200/'))]
 ids=['DS01','DB03','DB04','DT01','DT02','DT03','DS02_repo']
 def total(k,key):return sum(float(r.get(key) or 0) for r in grouped(k))
 def bar(name,title,key):
  fig,ax=plt.subplots(figsize=(10,5));ax.bar(ids,[total(k,key) for k in ids]);ax.set_title(title);ax.set_ylabel('Observed records (not independent conversations)');fig.tight_layout();fig.savefig(out/name,dpi=150);plt.close(fig)
 bar('dataset_volume.png','Exact local records across versions; DT01 core only; DS02 examples', 'records')
 fig,ax=plt.subplots(figsize=(10,5));base=np.zeros(len(ids))
 for key in ['scam','non_scam','unknown']:
  vals=np.array([total(k,key) for k in ids]);ax.bar(ids,vals,bottom=base,label=key);base+=vals
 ax.legend();ax.set_title('Observed labels; defense-trigger not mapped to scam');fig.tight_layout();fig.savefig(out/'class_distribution.png',dpi=150);plt.close(fig)
 fig,ax=plt.subplots(figsize=(10,5))
 for k in ids:
  v=[float(r['chars_p50']) for r in grouped(k) if r.get('chars_p50')];ax.scatter([k]*len(v),v,alpha=.5)
 ax.set_ylabel('Per-component median character length');ax.set_title('Conversation/prefix length; components weighted equally');fig.tight_layout();fig.savefig(out/'conversation_length.png',dpi=150);plt.close(fig)
 fig,ax=plt.subplots(figsize=(10,5));x=np.arange(len(ids))
 for j,key in enumerate(['deterministic_detection_candidates','direct_next_count','rationale_present']):ax.bar(x+(j-1)*.25,[total(k,key)/max(1,total(k,'records')) for k in ids],width=.25,label=key)
 ax.set_xticks(x,ids);ax.legend(fontsize=7);ax.set_ylim(0,1.15);ax.set_title('Field presence / candidate rates, not verified supervision');fig.tight_layout();fig.savefig(out/'annotation_completeness.png',dpi=150);plt.close(fig)
 cats={'DIRECT':5,'DERIVABLE':4,'PARTIAL':3,'NEEDS_ANNOTATION':2,'UNAVAILABLE':1,'UNVERIFIED':np.nan}
 def heat(name,title,arr,ys,xs,vmin=0,vmax=5):
  import textwrap
  fig,ax=plt.subplots(figsize=(10,7));cmap=plt.get_cmap('viridis').copy();cmap.set_bad('#cccccc');a=np.asarray(arr,dtype=float);im=ax.imshow(a,cmap=cmap,vmin=vmin,vmax=vmax,aspect='auto');ax.set_xticks(range(len(xs)),xs,rotation=30,ha='right');ax.set_yticks(range(len(ys)),ys);ax.set_title(textwrap.fill(title,70),fontsize=11)
  for i in range(a.shape[0]):
   for j in range(a.shape[1]):ax.text(j,i,'N/A' if np.isnan(a[i,j]) else f'{a[i,j]:g}',ha='center',va='center',color='black',fontsize=7)
  fig.colorbar(im,ax=ax);fig.tight_layout();fig.savefig(out/name,dpi=150);plt.close(fig)
 heat('task_compatibility_heatmap.png','Source compatibility: 5 direct,4 derivable,3 partial,2 needs annotation,1 absent',[[cats[r[x]] for x in ['detection','next_utterance','rationale']] for r in comp],[r['dataset'] for r in comp],['Detection','Next utterance','Rationale'])
 dup=readcsv('results/duplicate_analysis.csv');matrix=np.full((len(ids),len(ids)),np.nan)
 for r in dup:
  if r['method']=='normalized' and r['left'] in ids and r['right'] in ids:
   i,j=ids.index(r['left']),ids.index(r['right']);matrix[i,j]=matrix[j,i]=float(r['count'])
 heat('duplicate_heatmap.png','Normalized duplicate counts; gray = no reported match / not proof of independence',matrix,ids,ids,0,max(1,np.nanmax(matrix)))
 fig,ax=plt.subplots(figsize=(10,5));ax.text(.5,.55,'Technical quality ranking: N/A',ha='center',fontsize=20);ax.text(.5,.4,'Expert annotation/grounding review missing; no fabricated point scores',ha='center');ax.axis('off');fig.tight_layout();fig.savefig(out/'dataset_quality_ranking.png',dpi=150);plt.close(fig)
 heat('stage_suitability_heatmap.png','Preliminary editorial suitability 0-5; all conditional on gates',[STAGES[k] for k in NAMES],list(NAMES),['Source','Bridge','Target','Evaluation'])
if __name__=='__main__':main()
