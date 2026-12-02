"""Evidence-driven selection V2. No training, normalization, translation or labels."""
from common import *
import datetime

def mdtable(headers,rows):
    return '| '+' | '.join(headers)+' |\n|'+'|'.join('---' for _ in headers)+'|\n'+'\n'.join('| '+' | '.join(str(v).replace('|','/').replace('\n',' ') for v in row)+' |' for row in rows)+'\n'
def report(name,text):
    (ROOT/'reports'/name).write_text(text,encoding='utf-8')
def main():
    auth=read(ROOT/'results/icfd_access_v2.json');csid=read(ROOT/'results/csid_grouping_v2_summary.json');bridge=read(ROOT/'results/bridge_lineage_v2_summary.json')
    families=read(ROOT/'manifests/csid_conversation_groups.json')['families']
    oldstats=list(csv.DictReader((ROOT/'results/dataset_statistics.csv').open(encoding='utf-8-sig')))
    def raw(k):return sum(int(r['records']) for r in oldstats if r['dataset']==k)
    datestr=datetime.datetime.now(datetime.timezone.utc).isoformat()
    incomplete=True # Changed only after a full ICFD profile plus required provenance/quality evidence exists.
    rows=[]
    def add(id,name,stage,t1,t2,t3,group,rawrecords,unique,candidates,process,decision,approval,reason):
        rows.append({'dataset':id,'name':name,'stage':stage,'T1':t1,'T2':t2,'T3':t3,'compatibility_group':group,'raw_records':rawrecords,'unique_families':unique,'usable_candidates':candidates,'required_processing':process,'technical_decision':decision,'training_approval':approval,'approved_full_task_samples':0,'reason':reason})
    add('DS01','CSID','D-source','DERIVABLE','DIRECT_FIELD_PROVENANCE_PENDING','DIRECT_FIELD_GROUNDING_PENDING','B',22712,csid['families'],'22712 structural records; 0 approved',
        'Map vishing/non_vishing only; verify labels/targets, license and privacy; review source families and quarantined records',
        'SELECTED_CORE','BLOCKED',f"Only existing source with full CSID shape. {csid['records_with_source_file_link']} records file-linked; {csid['records_without_source_file_link']} lack file-level lineage. Supplied splits leak; proposal does not prove full independence.")
    add('DS02','ICFD-31k','D-source','UNVERIFIED_FULL_RELEASE','UNVERIFIED_AND_TERMS_UNRESOLVED','UNVERIFIED_PREFIX_GROUNDING','E','UNVERIFIED','UNVERIFIED','UNVERIFIED; 20 public examples separately',
        'Valid HF session + user terms acceptance; full source/chunk profile and author clarification for defensive next prediction',
        'RESERVE','BLOCKED','Exclude from v1 full-task pool until full evidence; E is current evidence-based ineligibility, not a claim of intrinsic task mismatch.')
    add('DB01','CSID-VN (planned)','D-bridge','INHERIT_AFTER_VERIFIED_TRANSLATION','INHERIT_AFTER_VERIFIED_TRANSLATION','INHERIT_AFTER_VERIFIED_TRANSLATION','C',0,0,'0 existing; pilot budget 200 train families',
        'Source gates first; translate inputs AND existing targets with permitted methods; human verify preservation, no new ground truth',
        'SELECTED_CORE','BLOCKED','Choose one bridge derivative to preserve the task. Planned, not yet a B dataset; source-family holdouts excluded.')
    add('DB02','ICFD-VN (planned)','D-bridge','UNVERIFIED','UNVERIFIED','UNVERIFIED','E',0,0,0,
        'None for v1; reconsider only after full ICFD access, task-specific permission and demonstrated incremental benefit',
        'REJECTED','BLOCKED','Do not translate a second source with unresolved compatibility/terms merely to increase volume.')
    add('DB03','Vietnamese Scam Scenario','D-bridge','PARTIAL_COMPONENT_SPECIFIC','PARTIAL_ROLE_REVIEW','MISSING_PREFIX_RATIONALE','C',raw('DB03'),bridge['local_source_families_total'],'29120 local ID/key families across source corpora; 0 full-task approved',
        'One copy per family; component rights, bilingual QA, caller role and prefix rationale verification',
        'RESERVE','PENDING_VERIFICATION','Available parallel/localized components do not preserve full CSID supervision. Mirrored DT01 copies add zero incremental families; DailyDialog NC restriction also matters.')
    add('DB04','shaw/scambench-training','Excluded','DEFENSE_TRIGGER_NOT_SCAM_LABEL','DEFENDER_RESPONSE_NOT_CALLER','AGENT_POLICY_NOT_CSIT_RATIONALE','E',raw('DB04'),'UNVERIFIED',0,
        'None for v1', 'REJECTED','BLOCKED','Agent defense/action objective mismatches CSID; source-license chain and cross-split collisions add costs without needed supervision.')
    add('DT01','ViScamDial core only','D-target','DERIVABLE_OUTCOME','DERIVABLE_672_OBSERVED_PAIRS','NEEDS_672_PREFIX_RATIONALES','C',200,200,'98 non_scam contract candidates + 672 scam-prefix candidates from 102 conversations; 0 approved',
        'Obtain project-use rights; local privacy review; verify speaker/label evidence; annotate and adjudicate 672 prefix rationales if all pairs retained',
        'SELECTED_CORE','BLOCKED','Priority technical target for local caller/history/phase metadata; peer-review-only restriction blocks training. 200 synthetic source IDs are not 12886 released dialogues or verified independent real calls.')
    add('DT02','adamtc/scam_dialogues','D-target reserve','DIRECT_LABEL','PARTIAL_CALLER_IDENTITY','FULL_DIALOGUE_EXPLANATION_ONLY','D',3840,'UNVERIFIED_INDEPENDENCE','3840 detection candidates; 1920 label-only non_scam contract candidates; not admitted to full-task pool',
        'No full-task normalization in v1; optional separate detection ablation only after rights/provenance/QA',
        'RESERVE','PENDING_VERIFICATION','Foreign-context synthetic data and full-dialogue explanation do not fill the prefix-rationale gap; retaining it is optional, not an SFT volume boost.')
    add('DT03','PhoFraudDetect','Excluded','DERIVABLE_LABEL','PARTIAL_ROLE_BOUNDARIES','UNAVAILABLE','D',raw('DT03'),1037,0,
        'None for v1; keep existing audit evidence', 'REJECTED','BLOCKED','1037 base families expanded/augmented; no direct rationale and unresolved data license. Low incremental value for strict full-task recipe; no blanket claim all augmentation is bad.')
    add('REF01','Shouninger/ScamBench','Reference','UNVERIFIED_RAW','UNVERIFIED_RAW','ANNOTATION_REFERENCE_ONLY','E','UNVERIFIED','UNVERIFIED',0,
        'Reference card/schema only; gated raw and NC terms remain separate', 'REFERENCE_ONLY','BLOCKED','Different corpus from DB04. Not an independent Vietnamese multi-turn test; E means no full-task eligibility with available evidence.')
    table('results/strict_csid_compatibility.csv',rows)
    table('results/dataset_selection_decisions.csv',[{k:r[k] for k in ['dataset','name','stage','compatibility_group','technical_decision','training_approval','approved_full_task_samples','reason']} for r in rows])
    st=csid['proposed_split_counts'];traincount=sum(st['train'].values());valcount=sum(st['validation'].values());testcount=sum(st['test'].values());quarantine=sum(st['quarantine'].values())
    recipe=[
        {'stage':'Stage 1 / D-source','selected':'CSID','available_raw_records':22712,'structural_candidates':22712,'proposed_source_linked_train_records':traincount,'approved_full_task_samples':0,'processing':'Map labels; source-family/target/license/privacy review; keep unresolved lineage quarantined','blockers':'Supplied split leaks; partial source recovery; reconstructed proposal has no approved negatives; CSID target/license provenance unresolved','priority':'P0'},
        {'stage':'Stage 2 / D-bridge','selected':'CSID-VN planned only','available_raw_records':0,'structural_candidates':0,'planned_pilot_source_families':200,'approved_full_task_samples':0,'processing':'After source gates, pilot from 200 source-linked train families; translate source input AND existing outputs; verify bilingual intent/grounding','blockers':'Derivative not created; source rights and group assignment not approved; no bulk translation authorized','priority':'P1'},
        {'stage':'Stage 3 / D-target','selected':'ViScamDial core only','available_raw_records':200,'source_families':200,'non_scam_contract_candidates':98,'scam_conversations':102,'observed_next_pair_candidates':672,'required_prefix_rationales_if_all_pairs_used':672,'approved_full_task_samples':0,'processing':'Rights + privacy first; review existing history and annotate/adjudicate each selected scam prefix; preserve label-only negative contract','blockers':'Anonymous peer-review-only release; no existing evidence-grounded prefix rationale; synthetic provenance needs policy review','priority':'P0'},
        {'stage':'Independent evaluation','selected':'New permissioned Vietnamese pre-payment conversations; currently unavailable','available_raw_records':0,'approved_full_task_samples':0,'planned_budget_source_families':200,'processing':'Optional planning budget: 100 scam + 100 non_scam families; actual observed caller next and expert grounded rationale; sealed family holdout','blockers':'No supplied independent source/consent/lineage; 63 public claimed-real format examples are not a validated independent test','priority':'P0'}]
    table('results/final_training_recipe.csv',recipe)
    table('results/strict_csid_components_v2.csv',[
        {'component':'DT01/core_non_scam','technical_contract_group':'B_SHAPE_ONLY','source_conversations':98,'instruction_candidates':98,'missing_rationales_required_by_contract':0,'training_approval':'BLOCKED','note':'Non-scam contract requires only label; not auto-approved or pooled'},
        {'component':'DT01/core_scam_next_prefixes','technical_contract_group':'C','source_conversations':102,'instruction_candidates':672,'missing_rationales_required_by_contract':672,'training_approval':'BLOCKED','note':'Observed next targets exist; plans/tactics are not prefix-grounded rationales'},
        {'component':'DT02/non_scam','technical_contract_group':'B_SHAPE_ONLY','source_conversations':'UNVERIFIED','source_records':1920,'instruction_candidates':1920,'missing_rationales_required_by_contract':0,'training_approval':'PENDING_VERIFICATION','note':'Excluded from v1 full-task pool; source provenance, quality and independence unresolved'}])
    manifest={'schema_version':2,'generated_utc':datestr,'previous_audit_commit':'2ae6de78fb6293f2c6bd0cb1e7476bfb7f9e75f7','selection_state':'TECHNICAL_RECOMMENDATION_FIXED_EVIDENCE_INCOMPLETE','dataset_selection_complete':False,'full_icfd_audit_complete':False,'current_approved_full_task_samples':0,'training_authorized':False,'normalization_performed':False,'translation_performed':False,'ground_truth_generated':False,'task_contract':{'input_fields':['conversation'],'scam_output_fields':['label','next_utterance','rationale'],'non_scam_output_fields':['label'],'metadata_in_model_output':False},'recommended_single_configuration':recipe,'decisions':rows,'frozen_v1_exclusions':['DB02','DB04','DT03'],'reserved_not_in_recipe':['DS02','DB03','DT02'],'reference_only':['REF01'],'reopen_excluded_audit_only_if':'Material source/rights/task evidence changes or user explicitly changes scope','blockers':['ICFD authenticated full release unavailable','CSID source-file recovery partial and target grounding/rights need review','No training-use permission for ViScamDial','672 potential ViScamDial scam prefixes lack rationale supervision','No independent permissioned Vietnamese test source'],'evidence':{'access':'results/icfd_access_v2.json','csid':'manifests/csid_conversation_groups.json','bridge':'manifests/bridge_source_families_v2.json','viscam':'results/viscam_core_supervision_v2.csv'}}
    manifest['approved_training_pool']=[]
    manifest['technical_candidates_only']=True
    dump('manifests/selected_dataset_manifest.json',manifest)
    icfd=f'''# ICFD Full Audit — trạng thái chưa hoàn tất

Ngày kiểm tra: {auth['checked_utc']}. **Không có full audit được xác nhận ở lần chạy này.** Không dùng tên báo cáo để ngụ ý đã tải hoặc kiểm đủ dữ liệu.

| Kiểm tra | Kết quả |
|---|---|
| CLI được cài | {auth.get('whoami_command')} |
| CLI execution | {auth.get('whoami_cli_status','ran')}; WinError {auth.get('whoami_cli_winerror','N/A')} |
| SDK whoami | {auth['authentication']} |
| Full release access | {auth['release_summary_access']}; HTTP {auth.get('http_status','N/A')} |
| Active SDK cache file last modified | {auth.get('sdk_token_file_modified_utc','NOT_RECORDED')} |
| Full source/chunks/splits | UNVERIFIED |
| Full corpus CSID-usable count | UNVERIFIED; không phải 0, 31000 hoặc 1111071 |

Chỉ dùng SDK-managed cached credentials; không mở/in/lưu token. HTTP 401 không đủ để phân biệt chưa đăng nhập với phiên không còn hợp lệ. CLI legacy bị Windows Application Control chặn; SDK là phương thức API độc lập, không sửa/bỏ chính sách hệ điều hành. Không tự chấp thuận điều kiện hoặc lấy credential từ browser.

Người dùng cần chạy `hf auth login` trong terminal riêng. Nếu CLI chưa có, có thể đăng nhập tương tác bằng Python đã cài: `python -c "from huggingface_hub import login; login()"`. Không gửi token vào chat. Tự xem và chấp thuận [điều kiện truy cập](https://huggingface.co/datasets/rishia2220/icfd-31k) nếu được yêu cầu. Sau đó chạy `scripts/icfd_access_v2.py`, `scripts/download_icfd_full_v2.py`; full profiling vẫn cần dựa trên schema được tải thật, chưa được đánh dấu hoàn tất.

Người dùng đã báo đăng nhập/chấp thuận, nhưng kiểm tra lại tại local SDK vẫn HTTP 401. `hf_session_diagnostics_v2.json` chỉ ghi presence flags/status, không chứa token. Không có HF_TOKEN/HUGGING_FACE_HUB_TOKEN environment override; active cache file vẫn có timestamp 01/07/2025 ở lần kiểm tra này. Vì vậy cần xác minh login bằng đúng interpreter mà audit sử dụng, không chỉ browser hoặc môi trường khác:

```powershell
& 'C:\\Users\\USER\\AppData\\Local\\Programs\\Python\\Python312\\python.exe' -c "from huggingface_hub import login; login()"
& 'C:\\Users\\USER\\AppData\\Local\\Programs\\Python\\Python312\\python.exe' -c "from huggingface_hub import HfApi; print(HfApi().whoami()['name'])"
```

Chỉ metadata công khai được kiểm tra không dùng token; file gated luôn dùng phiên SDK đã lưu. Không xem giá trị credential, không tìm token trong browser và không chấp thuận terms thay người dùng. Sau acquisition, chạy `inspect_icfd_release_v2.py` để khám phá schema thật trước full profiling; script từ chối chạy nếu access chưa GRANTED.

## Bằng chứng đã có và tái sử dụng

Không audit lại public examples đã xác minh: 20 source conversations, 20 session IDs, 927 chunks (505 normalized texts; 422 duplicate-excess trong cumulative chunks; không shared hash qua session IDs), 240 source turns, 0 timestamp-order violations. Các counts này chỉ cho public GitHub examples, không đại diện HF full-release hoặc train/test leakage. Xem `icfd_public_examples.json` và `icfd_public_chunk_duplicates.json`. Không suy từ 20 ví dụ ra độ đúng temporal rationale toàn bộ.

## Task-specific usage và license

[LICENSE-DATA.md](https://github.com/SPELLAILab/ICFD-31k/blob/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md) áp dụng cả examples/annotations: defensive research/education, cấm tạo scam scripts/offensive systems, commercial deployment cần written permission; MIT software không thay data terms.

- T1: defensive detection research phù hợp mục đích được mô tả, nhưng full-data access/quality vẫn chưa PASS.
- T2: next-utterance prediction để cảnh báo phòng vệ là mục tiêu của dự án; điều khoản cấm scam-script generation cần được tác giả làm rõ cho output/finetuning này. Không tự kết luận rằng tên “defensive” mặc nhiên cho phép mọi generative output. Audit không sinh utterance; chưa train hoặc chạy inference.
- T3: existing rationale chỉ là source annotation. Cần kiểm timestamp/observed evidence; final full-call rationale không dùng tại earlier prefix; chunk rationale không mặc nhiên human-verified.
- Hackathon/public weights/commercial deployment: chưa được clear; đặc biệt commercial cần văn bản từ tác giả.

## Những kiểm tra bắt buộc sau access

Checksum/manifest/release_summary actual counts; source IDs và split namespace; source→chunk joins; original conversation grouping giữa train/validation/test/cross-domain; duplicate texts và shared scenarios; transcript speaker roles/ordering; label semantics và rationale provenance; prefix evidence không dùng future; source-defined actual caller next; map đủ CSID fields không tạo target rỗng. Kết quả phải tách unique source conversations và instruction/chunk counts. Cho tới lúc đó: **RESERVE, không thuộc recipe v1, training BLOCKED**.
'''
    report('ICFD_FULL_AUDIT.md',icfd)
    grouptext=f'''# CSID Leakage Remediation — grouping proposal, không sửa raw

Đọc lại đúng ZIP cũ, hash `{csid['raw_sha256']}`. Không chạy lại toàn bộ audit V1. Tái sử dụng phát hiện 12046 cross-split prefix pairs, 6709 record keys và exact collisions; chỉ bổ sung recovery/grouping.

## Source metadata thực sự truy cập được

Tải archive Law&Order (206742348 byte) từ public link trong [repository của tác giả](https://github.com/Heedou/policingai/tree/3177abaa39d624227c01720134ba7fe57ce63d82). Đọc bằng zipfile, không chạy nội dung archive. Source task Completion/Intention có `file`, `case`, `time`; Detection chỉ có `conversation/output/source/time`. `train_test_split.py` của repo không phải bằng chứng về cách chia task_SA ZIP. Repository README khai báo CC-BY-NC 4.0; identity/rights của source và CSID derived targets vẫn phải xác nhận theo phạm vi sử dụng. V1 đã thiếu ghi nhận license statement này; V2 sửa ở mức bằng chứng, không tự cấp quyền commercial cho ZIP.

Matching: normalized long-input equality ≥200 characters, exact input+next pair khi có, và next equality+input containment khi đủ ngưỡng. **Không có exact normalized input+next pair match được khôi phục trong lần này**; các source links đang có là long-input equality. Không tuyên bố đã xác minh toàn bộ `next_utterance` targets từ archive. Source `file/case` chỉ xuất dạng hash ID trong manifest an toàn; raw/private matches không commit.

| Chỉ số | Exact measured count |
|---|---:|
| CSID records | {csid['records']} |
| Source-linked records qua long input | {csid['source_linked_records']} |
| Records có source-file link | {csid['records_with_source_file_link']} |
| Unique recovered file hash IDs | {csid['unique_recovered_source_file_ids']} |
| Unique recovered case hash IDs | {csid['unique_recovered_source_case_ids']} |
| Records không có source-file lineage | {csid['records_without_source_file_link']} |
| Records không có source link nào | {csid['records_without_source_link']} |
| Conservative observed families | {csid['families']} |
| Families có recovered source-file evidence | {csid['groups_with_recovered_source_file']} |
| Families trải qua split cũ | {csid['families_spanning_original_splits']} |
| Unresolved singleton records | {csid['unresolved_singleton_records']} |
| Largest family | {csid['largest_family_records']} |

Số file/case source hashes không đồng nghĩa original calls độc lập. Source archive có repeated utterances/metadata; một family có thể gom nhiều file/case. Không đem 559 case hash IDs đối chiếu thành tỷ lệ “recovered 559/571 original calls” nếu chưa có canonical ID map. Confidence là `SOURCE_LINKED_CONSERVATIVE_FAMILY`, `TEXT_ONLY_CONSERVATIVE_FAMILY`, hoặc `UNRESOLVED_SINGLETON`, không phải xác suất.

## Thuật toán và split đề xuất

Union exact normalized equality; toàn bộ observed prefix containment ≥200 chars trên mọi split; shared recovered file ID; case ID tối đa 20 file IDs để tránh generic broad-case merger. Các ambiguous source matches được giữ và conservative union, không tùy ý chọn một source. Case giá trị NaN/null/unknown bị loại. Không dùng source category làm model task.

**Chỉ families có recovered file evidence được đề xuất train/validation/test; phần còn lại quarantine.** Tên split ở manifest là đề xuất, không phải raw split đã thay đổi.

'''+mdtable(['Proposed partition','Scam records','Non-scam records','Total'],[[s,st[s].get('scam',0),st[s].get('non_scam',0),sum(st[s].values())] for s in ['train','validation','test','quarantine']])+f'''
Seed 42, phân bổ group nguyên vẹn theo mục tiêu 80/10/10 về records. Đã kiểm lại quan hệ known normalized text / known containment / recovered file: số crossing sau proposal lần lượt {csid['normalized_hash_cross_split_after_proposal']}, {csid['known_containment_cross_split_after_proposal']}, {csid['source_file_cross_split_after_proposal']}. Đây là kiểm invariant trong phạm vi evidence đã dùng, không phải chứng nhận semantic independence.

Proposal hiện thiếu negative records được xác minh file-level lineage: toàn bộ 11356 non-scam đang quarantine. Không đưa chúng vào independent test bằng singleton IDs; không kết luận CSID đã sẵn sàng train T1 cân bằng. Cần khôi phục mapping source/call hoặc expert provenance review cho benign data và 3373 scam chưa file-linked. Full semantic leakage, fragmented/non-prefix utterance association và privacy/target grounding vẫn chưa clear. **Training BLOCKED**, raw ZIP/splits không sửa.

Manifest: `manifests/csid_conversation_groups.json`; summary: `results/csid_grouping_v2_summary.json`; public archive inventory và schema: `laworder_archive_inventory_v2.json`, `laworder_schema_v2.json`. Script: `csid_lineage_v2.py`.
'''
    report('CSID_LEAKAGE_REMEDIATION.md',grouptext)
    bridgereport=f'''# Bridge Dataset Decision — chọn CSID-VN, chưa dịch

## Đối chiếu DB03 và DT01

Có {bridge['identical_file_pairs']} cặp file byte-identical trong local mirror; {bridge['identical_data_file_pairs']} là JSON/CSV, gồm cả một core JSON rỗng. Chỉ README khác trong các đường dẫn giao nhau đã tải. Danh sách đầy đủ và SHA-256 ở `bridge_identical_files_v2.csv`, `bridge_different_files_v2.csv`. Không coi hai repo là hai corpus độc lập. V1 54984 shared normalized text hashes được tái sử dụng, không tính lại.

| Corpus source namespace | Local source families theo ID/key |
|---|---:|
'''+''.join(f"| {k} | {v} |\n" for k,v in bridge['unique_local_source_families_by_corpus'].items())+f'''
Tổng {bridge['local_source_families_total']} local source-ID/key families. Đây không phải số hội thoại thật độc lập đã verify hoặc số mẫu full-task usable. Tele scam/harmless tách namespace; translated/localized giữ source ID. BothBosu join bằng exact `dialogue_original`, không mặc định `id` là zero-based CSV row (kiểm tra cho thấy giả định đó không đúng). ConvLab dùng dataset+source split+dialogue_id+original_id. Gendata 38 source records vẫn shared byte-identical giữa repo.

Tele translated: toàn bộ IDs match raw và turn count bảo toàn. Localized scam 1926/1934 và harmless 4657/4700 giữ cùng turn count; 8+43 record có thay đổi turn count, cần QA alignment. ID association không chứng minh semantic translation correctness. DailyDialog NC-SA restriction, source snapshots và bản dịch/localization rights chưa đủ để approve.

**Independent incremental families từ borrowed/mirrored DT01 components: 0.** ViScamDial core riêng có 200 conversation IDs (102 scam/98 legit), ngoài 63 claimed-real samples riêng. 200 IDs chứng minh unique generated IDs tại local, không chứng minh semantic/source seed independence, human ground truth hoặc quyền training. Core có 672 actual caller-next candidate pairs và 0 prefix rationale trực tiếp; phase/tactic/mastermind plan không được chuyển thành gold rationale. Chưa được dùng core làm test độc lập.

## So sánh ba phương án

| Phương án | Giữ CSID supervision | Alignment / domain | Diversity | Annotation / translation effort | Duplication / negative transfer | Quyết định |
|---|---|---|---|---|---|---|
| Chỉ CSID-VN | Kế thừa input + existing next/rationale nếu dịch và kiểm đúng | Parallel source↔VN rõ theo family; cần localization entity cẩn trọng | Hạn chế Korean prosecutorial source | Một pipeline; pilot 200 source-linked train families, chưa có actual derivative | Chủ đích train parallel, giữ holdout families tách biệt; tránh nhầm Korean procedure thành VN | **CHỌN CHÍNH THỨC VỀ THIẾT KẾ V1** |
| CSID-VN + ICFD-VN | CSID giữ task; ICFD chưa chứng minh full-prefix mapping/terms | Có thể thêm India/English-Hinglish transfer | Tiềm năng nhưng chưa đo sau full access | Hai pipeline + QA; chưa thể ước lượng số mẫu hợp lệ/cost ICFD | Thêm country policy/role mismatch và T2 license uncertainty | Loại ICFD-VN khỏi v1; không dịch trước full audit |
| DB03 translated/localized + parallel nhỏ | Thiếu full CSID prefix rationale; không đủ chỉ đổi schema | Có VN data sẵn nhưng translation/role fidelity chưa verified | Nhiều source domains, có DailyDialog ngoài miền | Giảm raw translation volume nhưng tăng annotation/rights/alignment effort | Shared mirrored source và out-of-domain benign/policy artifacts | RESERVE; không nhập tự động vào full-task SFT |

Đề xuất một bridge duy nhất là **CSID-VN planned**. Pilot budget 200 source-linked train families sau khi split/rights được duyệt; chưa chọn records để dịch, chưa tạo output derivative. Budget family không phải record/instruction sample count. Không dùng closed-source LLM sinh label/rationale; dịch input và target có sẵn cũng cần công cụ được policy cho phép và người kiểm chứng. Tất cả metadata/family IDs lưu riêng, không thêm vào output của model.
'''
    report('BRIDGE_DATASET_DECISION.md',bridgereport)
    final='''# Final Dataset Selection V2 — quyết định kỹ thuật có điều kiện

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

'''+mdtable(['Dataset','Stage','T1','T2','T3','Compatibility Group','Raw Records','Unique Families','Usable Candidates','Required Processing','Technical Decision','Training Approval'],[[r[x] for x in ['dataset','stage','T1','T2','T3','compatibility_group','raw_records','unique_families','usable_candidates','required_processing','technical_decision','training_approval']] for r in rows])
    final+='\n### Giải thích quyết định\n\n'+''.join(f"- **{r['dataset']} — {r['name']} / {r['technical_decision']}:** {r['reason']}\n" for r in rows)
    final+=f'''
## Duy nhất một cấu hình ViCSA đề xuất cho v1

### Stage 1 — D-source: CSID

22712 existing structural records (11356 scam với source-provided next+rationale, 11356 non-scam label-only). Không gọi đây là expert-verified usable. Source recovery file-linked {csid['records_with_source_file_link']} scam records / {csid['groups_with_recovered_source_file']} conservative groups; metadata hashing tìm {csid['unique_recovered_source_file_ids']} file IDs và {csid['unique_recovered_source_case_ids']} case IDs. Đề xuất current known-lineage partitions: train {traincount}, validation {valcount}, test {testcount}, quarantine {quarantine}. Đây chưa là final split; source-linked subset hiện không có benign records, không phải training pool T1 cân bằng. License, raw-target provenance/grounding, privacy và unresolved source families phải giải quyết. **Approved 0.** ICFD giữ reserve, không thuộc recipe; chưa có đủ evidence để hoàn tất yêu cầu full audit.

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
'''
    report('FINAL_DATASET_SELECTION_V2.md',final)
    if (ROOT/'results/icfd_full_profile_v2.json').exists():
        import icfd_full_selection_update_v2
        icfd_full_selection_update_v2.run()
    print('V2 reports/selection written: technical recommendations fixed; evidence incomplete; approved full-task samples 0')
if __name__=='__main__':main()
