"""Publish aggregate evidence only. No source text, rationale or provider responses."""
import csv
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from data_pipeline.config import ROOT


def write_public(name, data):
    out = ROOT / 'data_pipeline/results' / name
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')


def reports(cfg, plan=None, smoke=None, doctor=None):
    base = ROOT / 'data_pipeline/results'
    if plan is not None:
        write_public('agentic_calibration_plan.json', plan)
    else:
        p = base / 'agentic_calibration_plan.json'
        plan = json.loads(p.read_text('utf-8')) if p.exists() else {'sources': {}}
    if smoke is not None:
        write_public('agentic_codex_smoke.json', smoke)
    else:
        p = base / 'agentic_codex_smoke.json'
        smoke = json.loads(p.read_text('utf-8')) if p.exists() else {}
    if doctor is not None:
        write_public('agentic_provider_doctor.json', doctor)
    source_rows = []
    latest_path = base / 'agentic_latest_dataset_run.json'
    latest = json.loads(latest_path.read_text('utf-8')) if latest_path.exists() else {}
    if latest.get('rubric_hash') != cfg['_rubric_hash'] or latest.get('source_fingerprint') != plan.get('source_fingerprint'):
        latest = {}
    for source, stats in plan['sources'].items():
        measured = latest.get('sources', {}).get(source, {})
        status=('CALIBRATION_NEEDS_HUMAN_REVIEW' if measured.get('needs_review') else
                'CALIBRATION_COMPLETE_NOT_TRAINING_APPROVED' if measured.get('processed') else stats['status'])
        source_rows.append([source, *[measured.get(k, 0) for k in ['processed','original_accepted','ai_proposals','conflicts','needs_review','human_verified']], status])
    def table(headers, rows):
        return '| ' + ' | '.join(headers) + ' |\n|' + '|'.join('---' for _ in headers) + '|\n' + '\n'.join('| ' + ' | '.join(str(v) for v in row) + ' |' for row in rows) + '\n'
    source_table = table(['Dataset', 'Processed', 'Original Accepted (proposal)', 'AI Proposals', 'Conflicts', 'Needs Review', 'Human Verified', 'Pilot status'], source_rows)
    with (base / 'agentic_dataset_results.csv').open('w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f);w.writerow(['dataset','processed','original_accepted_proposal','ai_proposals','conflicts','needs_review','human_verified','pilot_status']);w.writerows(source_rows)
    strategy_rows = []
    if latest:
        strategy_rows.append([latest['strategy']+' / ICFD permitted calibration',latest.get('label_agreement'),
            'Human correctness N/A; low-information subset',latest.get('json_schema_validity'),latest.get('known_actual_tokens'),latest.get('provider_runtime_seconds')])
    if smoke:
        strategy_rows.append([smoke['strategy'] + ' / harmless fixture smoke', smoke.get('label_agreement'),
            'Human correctness N/A; AI reviewer only', smoke.get('json_schema_validity'),
            smoke.get('known_actual_tokens'), smoke.get('provider_runtime_seconds')])
    strategies = table(['Strategy / Scope', 'Agreement', 'Grounding Quality', 'JSON Validity', 'Observed Tokens', 'Provider Runtime Seconds'], strategy_rows)
    ledger = Path(cfg['_private']) / 'checkpoints.sqlite'
    total_usage = {'cli_invocations': 0, 'known_actual_tokens': 0, 'input_tokens':0,'cached_input_tokens':0,'output_tokens':0,'unknown_usage_attempts': 0, 'provider_seconds': 0}
    if ledger.exists():
        with closing(sqlite3.connect(ledger)) as db:
            for usage, seconds in db.execute("SELECT c.usage,c.seconds FROM calls c JOIN runs r ON c.run=r.id WHERE json_extract(r.manifest,'$.provider') LIKE 'codex:%'"):
                total_usage['cli_invocations'] += 1
                total_usage['provider_seconds'] += seconds or 0
                if usage:
                    u=json.loads(usage);total_usage['known_actual_tokens'] += u.get('input_tokens',0)+u.get('output_tokens',0)
                    for field in ['input_tokens','cached_input_tokens','output_tokens']:total_usage[field]+=u.get(field,0)
                else:total_usage['unknown_usage_attempts'] += 1
    total_usage['provider_seconds']=round(total_usage['provider_seconds'],3)
    total_usage['scope']='All persisted Codex run versions in this private project ledger; includes earlier smoke before abstention-routing fix; test doubles excluded'
    write_public('agentic_codex_usage_total.json',total_usage)
    refs = '\n'.join([
        '- [Semantic calibration/review principles](https://github.com/xixiaxibro/semantic-batch-annotation-skill).',
        '- [Consensus/checkpoint reference](https://github.com/stardustai/annotation-pipeline-skill).',
        '- [Official non-interactive CLI](https://developers.openai.com/codex/noninteractive) và [SDK](https://developers.openai.com/codex/sdk).',
        '- [OpenAI Terms of Use](https://openai.com/policies/terms-of-use/): không suy diễn quyền dùng output để phát triển model khác; output_training_permission vẫn UNCONFIRMED_DO_NOT_EXPORT.',
        '- [ICFD data terms](https://github.com/SPELLAILab/ICFD-31k/blob/5d02311657b2ca6454b5fb1c67bcdeb056b589c3/LICENSE-DATA.md): defensive research; quyền review local không tự thay xác nhận external processing/PII theo từng snapshot.',
    ])
    privacy_file=base/'agentic_privacy_preparation.json'
    privacy=json.loads(privacy_file.read_text('utf-8')) if privacy_file.exists() else {}
    rights_file=base/'agentic_dataset_rights.json'
    rights=json.loads(rights_file.read_text('utf-8')) if rights_file.exists() else {}
    privacy_rows=[[source,v['records'],v['redacted_records'],v['automatic_review_eligible'],
                   str(v['classes'])] for source,v in privacy.get('sources',{}).items()]
    privacy_table=table(['Dataset','Canonical IDs','Records with redaction hits','Narrow automatic review eligible','Processing classes'],privacy_rows)
    docs = {
        'AGENTIC_ANNOTATION_DESIGN.md': '# Agentic annotation — thiết kế tích hợp\n\n'
            'Tự triển khai trên ETSA, không sao chép source hai repo chưa rõ license. Reference snapshots/sha256 được ghi trong results/agentic_reference_review.json; bản source chỉ ở ignored private. '
            'Không triển khai dashboard mới, không thay canonical/external CSID schema, next_utterance hoặc ViCSA.\n\n'
            'A/B nhận observed context và rubric/schema trong hai phiên ephemeral độc lập. Reviewer xem các proposal và rationale gốc sau blind annotation, đánh giá claim theo ngữ nghĩa. '
            'Single+reviewer mặc định; dual+arbiter cho calibration và flags rủi ro. Arbiter chỉ nhận subset bất đồng và được abstain. '
            'Mọi bất đồng qua arbitration vẫn vào human audit; ACCEPTED_PROPOSAL chỉ là proposal AI qua kiểm tra, không là gold.\n\n'
            'SQLite transactions khóa batch owner/lease, stage cache, exact ID coverage và atomic merge. Budget reservation trước mọi attempt, tối đa 2 workers, retry transient tối đa 2; '
            'policy refusal/auth/usage limits không bị retry để vượt hạn mức. Call bị ngắt mà usage không rõ giữ charge reservation, không tự gọi lại. '
            'Token cap dùng reservation và actual usage khi có; provider có thể vượt reservation trong một call đang chạy, khi đó dừng calls mới và báo overrun, không claim hard server token cap.\n\n'
            'Codex chạy bằng login hiện tại, read-only, enabled_tools=[], không app/plugin/shell/web và không sao chép OAuth. '
            'Codex CLI gọi dịch vụ ngoài; không gọi nó là local inference. Provider protocol cho phép backend local open-weight do dự án tích hợp sau. '
            'Không đọc token/auth file, không API fallback, không bypass sandbox.\n\n' + refs,
        'CALIBRATION_REPORT.md': '# Calibration thực tế\n\n' + source_table + '\n'
            + ('Chưa có dataset calibration được xử lý trong báo cáo này; xem preflight và manifest từng sample ID để phân biệt mẫu đủ scope privacy/terms với mẫu còn chặn. ' if not latest else 'Kết quả dataset run gần nhất: '+str(latest.get('processed',0))+' mẫu; engineering_targets_met='+str(latest.get('engineering_targets_met'))+'. ')
            + 'CSID chưa có data license xác thực cho ZIP; ViScamDial vẫn peer-review-only. ICFD chỉ được xét snapshot deidentified phục vụ nghiên cứu phòng vệ theo terms đã kiểm, không là blanket approval cho toàn corpus. '
            'Freeze và production là cổng riêng: cần multi-round calibration đúng hash và lead decision log. Target 30/50/30 là budget, không là số đã xử lý.\n\n'
            'Targets kỹ thuật: label agreement ≥90%, kappa ≥0.80 khi phân phối cho phép, JSON/schema 100%, evidence boundary failures=0. '
            'Cần ít nhất hai vòng calibration ổn định và decision log của lead đúng rubric hash. Không đổi định nghĩa nhãn giữa production.\n\n'
            'Lệnh calibration ban đầu bị automatic approval review từ chối trước khi chạy do thiếu căn cứ egress cụ thể. Sau chỉ dẫn mới của người dùng, bước privacy/terms chuẩn bị lại snapshot và manifest; chỉ những mẫu được kiểm chứng trong scope mới được xét chạy bằng lệnh trực tiếp được duyệt. Không suy diễn rằng redaction regex đủ clear arbitrary free text.\n\n'
            + strategies + '\nSmoke fixtures kiểm chứng đường gọi và orchestration; không thay pilot nguồn, human gold hoặc benchmark chống lừa đảo.',
        'ANNOTATION_RESULTS.md': '# Kết quả annotation\n\n' + source_table + '\n' + strategies + '\n'
            'Mẫu HUMAN_REVIEW do lỗi/bất đồng và stratified audit lưu private; không đồng nhất blocked candidates với processed samples. '
            'Các proposal/rationale nguồn/response chỉ lưu private SQLite. Canonical vẫn HUMAN_REVIEW_PENDING; không tự nhập proposal vào approved pool. '
            'Original Accepted trong bảng là đề xuất KEEP_ORIGINAL, không chứng minh annotation nguồn đúng. Human Verified thực tế hiện 0.\n\n'
            'AI Proposals là internal review proposals, không phải số rationale đã hoàn thiện. Pilot hiện chỉ có low-information prefixes; decision log ghi A/B đều insufficient_evidence trên 50 mẫu. '
            'Kappa N/A vì chỉ có một nhãn được chọn. Agreement 100% và evidence agreement không là accuracy hoặc human grounding. Xem AGENTIC_CALIBRATION_DECISION_LOG.md; không mở rộng production.\n\n'
            'Xem agentic_calibration_plan.json để biết lý do chặn không loại trừ nhau. Usage từ turn.completed được đo riêng với reservation của calls usage unknown. '
            'Provider Runtime Seconds là tổng thời gian từng call, không phải wall time của hai workers chạy song song. '
            'Không quy đổi ChatGPT quota sang USD khi chưa có bảng giá/cách tính áp dụng. model_id codex:cli-default chỉ là alias cấu hình khi CLI không trả backend model ID; không tuyên bố đã xác minh danh tính model phía dịch vụ.\n\n'
            + 'Tổng usage đo được (mọi phiên bản run, không gồm test double):\n\n```json\n'+json.dumps(total_usage,indent=2)+'\n```\n\n'
            + ('Live smoke gần nhất, tách biệt nguồn dataset:\n\n```json\n'+json.dumps(smoke,ensure_ascii=False,indent=2)+'\n```' if smoke else 'Chưa có live Codex smoke.'),
        'QUALITY_CONTROL_REPORT.md': '# Kiểm soát chất lượng\n\n'
            'JSON Schema strict và duplicate-key rejection; exact sample ID coverage; evidence ID tồn tại và trong observation; claim/evidence consistency; '
            'non_scam label-only; rationale length; privacy-pattern screening; train-only family sampling; nguyên bản immutable. '
            'Scanner regex không xác minh mọi tên/địa chỉ. Automatic certificate chỉ dùng finite closed grammar trên các observed contexts ngắn; mọi free text khác cần entity/privacy review. Rationale nguồn bị withheld khỏi request nếu chưa đủ chứng cứ privacy, không sửa hoặc điền gold rỗng vào raw. Human hoặc automatic certificate đều khóa đúng payload hash/revision và không là training approval.\n\n'
            'Independent semantic review đánh giá grounding/temporal/claims; không dùng exact rationale string matching. '
            'Đồng thuận giữa cùng model là independent runs, không là hai nguồn tri thức độc lập hoặc human truth. Rationale correctness/human grounding N/A khi chưa human audit.\n\n'
            'Drift audit mỗi 4 batches: label distribution, needs-review, unsupported-claim, grounding và evidence-selection rates trong source/weak-label strata. '
            'Flag vượt threshold dừng nhận batch mới; các calls đang chạy có thể hoàn tất. Mẫu hiếm, dài, đa ngôn ngữ và mọi HUMAN_REVIEW được đưa vào audit queue. '
            'Các threshold là engineering targets chưa calibration; không gọi là xác suất. Rubric hash mismatch làm vô hiệu freeze và yêu cầu review lại batches cũ.\n\n'
            'Kết quả test thực có trong results/test_results.json. Browser UI access chưa khả dụng trong chat; luồng tích hợp được kiểm qua loopback HTTP tests, không giả lập screenshot.\n\n' + refs,
        'PII_AND_PROCESSING_RIGHTS.md':'# PII, redaction và quyền xử lý theo sample ID\n\n'+privacy_table+'\n'
            'Manifest gồm toàn bộ 208.677 source ID, 21 shard LF/UTF-8 có checksum; chỉ lưu hash, counts, processing class và blockers, không lưu conversation hoặc identity. '
            'Private redaction logs có offset, category và entity hash, không lặp lại PII nguyên văn. Raw/canonical được giữ nguyên.\n\n'
            'Các count là occurrence trên canonical prefixes, có lặp cùng sự kiện/identity qua nhiều prefix; không là số người hoặc số PII thật. '
            'ICFD tự mô tả dữ liệu synthetic, nhưng pipeline vẫn redact email/URL/handle/phone-number/account/government-ID/person/address patterns. '
            'Grammar đóng chỉ chứng nhận những ngữ cảnh low-information ngắn đã kiểm bằng allowlist hữu hạn; không phải NER đa ngôn ngữ hoặc privacy clearance cho text bất kỳ. '
            'Tên/địa chỉ không được nhận diện hết cần review thêm. Không dùng normalization để xóa dấu vết Unicode/number suffix rồi gọi text là sạch.\n\n'
            'ICFD: defensive research scope được kiểm tại terms URL/hash và release card đã pin; external review chỉ có điều kiện cho deidentified snapshots theo chỉ dẫn người dùng. '
            'CSID: chưa có license xác thực cho ZIP/source archive. ViScamDial: current README và pinned snapshot vẫn peer-review-only. '
            'Không lấy software license hoặc quyền truy cập public/gated làm quyền training/deployment. Provider output training-use permission vẫn chưa xác nhận.\n\n'
            'Rationale nguồn không đủ proof riêng tư được WITHHELD_FOR_PRIVACY trong request, không phải source target bị xóa hoặc empty gold. '
            'Turn IDs/family/split/labels không đổi trong bản snapshot. Certificate khóa source hash, redacted payload hash, source fingerprint và privacy policy code hash. '
            'Chứng nhận tự động không là HUMAN_VERIFIED; 50-family pilot từ subset này không đại diện toàn corpus hay kiểm chứng rationale của các cuộc gọi dài/rủi ro cao.\n\n'+refs,
    }
    for name, text in docs.items():
        (ROOT / 'data_pipeline/reports' / name).write_text(text + '\n', encoding='utf-8')
