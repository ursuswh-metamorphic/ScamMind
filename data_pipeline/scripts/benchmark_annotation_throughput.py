"""Read-only dataset preflight for the requested 200-record throughput benchmark.

No inference is dispatched when representative, privacy-cleared inputs are missing.
This script never substitutes greeting duplicates or historical results for a run.
"""
import collections
import json
import sqlite3
import statistics
import sys
import time
from contextlib import closing
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from data_pipeline.config import norm
from data_pipeline.storage import unpack
from data_pipeline.annotation.agentic.config import load, hash_json
from data_pipeline.annotation.agentic.permissions import read_clearances, clearance_digest, blockers
from data_pipeline.annotation.agentic.privacy import closed_context
from data_pipeline.annotation.agentic.privacy_manifest import load_snapshots
from data_pipeline.annotation.agentic.selection import select_rows


def context_key(record):
    # sample_id, source label/rationale and relative timestamp do not make the
    # same redacted conversation a new single-annotator input.
    return hash_json([(t['speaker'], norm(t['text'])) for t in record['conversation']])


def assess_pool(records, requested=200):
    groups = collections.defaultdict(list)
    for r in sorted(records, key=lambda r: r['sample_id']):
        groups[context_key(r)].append(r)
    unique = [rs[0] for _, rs in sorted(groups.items())]
    non_greetings = [r for r in unique if not closed_context(r)]
    words = [sum(len(t['text'].split()) for t in r['conversation']) for r in records]
    return {
        'privacy_permission_eligible_train_records': len(records),
        'unique_redacted_contexts': len(unique),
        'duplicate_records_removed': len(records) - len(unique),
        'greeting_only_records': sum(closed_context(r) for r in records),
        'unique_non_greeting_candidates': len(non_greetings),
        'representative_candidate_upper_bound': len(non_greetings),
        'requested_representative_samples': requested,
        'shortfall': max(0, requested - len(non_greetings)),
        'original_label_counts_not_gold': dict(collections.Counter(str(r['original_label']) for r in records)),
        'verified_gold_labels_available': sum(r['normalized_label'] is not None for r in records),
        'turn_count_distribution': dict(collections.Counter(len(r['conversation']) for r in records)),
        'word_counts': {'minimum': min(words) if words else None,
                        'median': statistics.median(words) if words else None,
                        'maximum': max(words) if words else None},
        'data_gate_passed': len(non_greetings) >= requested,
    }, unique, groups


def readonly(path):
    return sqlite3.connect(Path(path).resolve().as_uri() + '?mode=ro', uri=True)


def main():
    started = time.perf_counter()
    cfg = load()
    active = json.loads((ROOT / 'data_pipeline/private/active_run.json').read_text('utf-8'))
    ledger = Path(cfg['_private']) / 'checkpoints.sqlite'
    with closing(readonly(ledger)) as db:
        calls_before = db.execute('SELECT COUNT(*) FROM calls').fetchone()[0]
    grants, snapshots = read_clearances(cfg), load_snapshots(cfg)
    eligible, failed = [], collections.Counter()
    with closing(readonly(active['database'])) as db:
        for sid, grant in sorted(grants.items()):
            row = db.execute('SELECT payload FROM records WHERE id=?', (sid,)).fetchone()
            if not row:
                failed['SOURCE_ID_NOT_FOUND'] += 1
                continue
            original = unpack(row[0])
            if original['source_dataset'] != 'ICFD':
                continue
            r = original
            if grant.get('status') == 'AUTOMATED_CLOSED_CONTEXT_CLEARED':
                r = snapshots.get(sid)
                if (r is None or grant.get('source_payload_sha256') != clearance_digest(original)
                        or grant.get('source_fingerprint') != active['fingerprint']
                        or any(r[k] != original[k] for k in ['source_dataset', 'source_revision', 'family_id', 'split'])):
                    failed['SNAPSHOT_SOURCE_MISMATCH'] += 1
                    continue
            why = blockers(r, cfg, True, grants, 'calibration')
            if why:
                failed.update(why)
            else:
                eligible.append(r)
    assessment, unique, groups = assess_pool(eligible)
    preparation_seconds = time.perf_counter() - started
    qa_started = time.perf_counter()
    # Audit up to 20 distinct inputs; never pad with duplicates to claim 20.
    audit_rows = select_rows(unique, {'ICFD': 20}, cfg['seed'])
    audit = [{'sample_id': r['sample_id'], 'observed_context_sha256': context_key(r),
              'turns': len(r['conversation']), 'words': sum(len(t['text'].split()) for t in r['conversation']),
              'source_rows_sharing_context': len(groups[context_key(r)]),
              'original_label_not_gold': r['original_label'],
              'flags': ['GREETING_ONLY_NO_SUBSTANTIVE_TASK_SIGNAL'] if closed_context(r) else ['SEMANTIC_REPRESENTATIVENESS_REVIEW_REQUIRED'],
              'human_verified': False} for r in audit_rows]
    qa_seconds = time.perf_counter() - qa_started
    with closing(readonly(ledger)) as db:
        calls_after = db.execute('SELECT COUNT(*) FROM calls').fetchone()[0]
    assert calls_before == calls_after
    baseline = json.loads((ROOT / 'data_pipeline/results/agentic_latest_dataset_run.json').read_text('utf-8'))
    result = {
        'status': 'BLOCKED_BEFORE_DISPATCH' if not assessment['data_gate_passed'] else 'PREFLIGHT_READY_NOT_AN_EXECUTED_BENCHMARK',
        'benchmark_executed': False,
        'requested_profile': {'samples': 200, 'deadline_seconds': 240, 'batch_size': 25, 'batches': 8,
                              'max_workers': 8, 'annotators': 1, 'reviewer': 'flagged_only',
                              'reasoning_effort': 'low_if_supported', 'language': 'preserve_source',
                              'structured_output': True, 'applied': False},
        'existing_general_runner_limits': {'workers': 2, 'batch_size': 15,
             'note': 'Observed validation limits; not widened because the data gate fails. No framework rebuilt.'},
        'data_preflight': assessment,
        'failed_clearance_checks': dict(failed),
        'blockers': ['FEWER_THAN_200_UNIQUE_REDACTED_INPUTS', 'NO_SUBSTANTIVE_PRIVACY_CLEARED_INPUTS',
                     'SOURCE_LABEL_DISTRIBUTION_DEGENERATE'] if not assessment['data_gate_passed'] else [],
        'timing': {'preparation_wall_seconds': round(preparation_seconds, 6),
                   'preflight_qa_wall_seconds': round(qa_seconds, 6),
                   'annotation_wall_seconds': None, 'annotation_qa_wall_seconds': None,
                   'dispatch_started': False, 'deadline_240s_reached': False},
        'at_240_seconds': {'status': 'NOT_APPLICABLE_NO_DISPATCH', 'completed': None, 'valid': None,
            'unfinished': None, 'samples_per_second': None, 'samples_per_hour': None,
            'input_tokens': None, 'output_tokens': None, 'tokens_per_sample': None,
            'json_validity': None, 'insufficient_evidence_rate': None, 'error_rate': None,
            'retry_rate': None, 'evidence_grounding_flags': None},
        'actual_activity': {'annotation_samples_dispatched': 0, 'annotation_samples_completed': 0,
            'annotation_samples_validated': 0, 'requested_samples_not_dispatched': 200,
            'model_calls': 0, 'input_tokens': 0, 'output_tokens': 0,
            'annotation_qa_samples': 0, 'preflight_unique_inputs_audited': len(audit),
            'private_ledger_calls_before': calls_before, 'private_ledger_calls_after': calls_after},
        'qa': {'requested_annotation_qa_samples': 20, 'annotation_qa_status': 'NOT_RUN_NO_BENCHMARK_OUTPUT',
               'preflight_audit_type': 'AUTOMATED_STRUCTURE_AND_GREETING_CHECK_NOT_HUMAN_OR_MODEL_QA',
               'preflight_audit': audit},
        'historical_pilot': {'samples': baseline['selected'], 'codex_calls': baseline['provider_calls'],
             'provider_runtime_sum_seconds': baseline['provider_runtime_seconds'],
             'tokens': baseline['known_actual_tokens'],
             'tokens_per_sample': baseline['known_actual_tokens'] / baseline['selected'],
             'wall_clock_seconds': None,
             'note': 'Total provider runtime is a sum across calls, not wall-clock throughput. Old greeting pilot is not a new representative benchmark.'},
        'projection_6172': {'samples': 6172, 'annotation_wall_seconds': None, 'input_tokens': None,
             'output_tokens': None, 'total_tokens': None,
             'status': 'UNAVAILABLE_NO_NEW_MEASURED_REPRESENTATIVE_THROUGHPUT'},
        'checkpoint': {'phase': 'PREFLIGHT_BLOCKED', 'new_annotation_tasks_created': 0,
                       'resume_requires': 'At least 200 unique, substantive train inputs with payload-bound privacy and permission clearance'},
        'training_approved': 0,
    }
    out = ROOT / 'data_pipeline/results/throughput_benchmark.json'
    out.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    a = assessment
    report = f'''# Annotation Throughput Benchmark — 200 samples / 240 seconds

**Trạng thái: {result['status']}. Chưa dispatch annotation.**

Đã kiểm tra dữ liệu thực tại private canonical SQLite và clearance manifests hiện có, giữ nguyên privacy/dataset permission gates. Không gọi model hoặc tạo thêm mẫu.

| Kiểm tra dữ liệu | Kết quả thực tế |
|---|---:|
| ICFD train qua permission/privacy gate | {a['privacy_permission_eligible_train_records']} |
| Input khác nhau sau redaction + NFKC/casefold/whitespace dedup | {a['unique_redacted_contexts']} |
| Records trùng bị loại | {a['duplicate_records_removed']} |
| Records chỉ có greeting/confirmation trong grammar đóng | {a['greeting_only_records']} |
| Unique input ngoài greeting grammar | {a['unique_non_greeting_candidates']} |
| Mẫu đại diện yêu cầu | 200 |
| Upper bound mẫu ngoài greeting grammar để xét nội dung thực chất | {a['representative_candidate_upper_bound']} |

Nhãn nguồn (chưa là gold): `{json.dumps(a['original_label_counts_not_gold'])}`. Turn-count distribution: `{json.dumps(a['turn_count_distribution'])}`. Số từ min/median/max: `{a['word_counts']['minimum']} / {a['word_counts']['median']} / {a['word_counts']['maximum']}`. Không ánh xạ NO thành non_scam đã được xác minh.

Dedup chỉ dựa trên chuỗi speaker/text đã redact và normalize; sample ID, nhãn nguồn, rationale hay timestamp khác nhau không tạo input annotation mới. Mọi input hiện qua gate đều là lời chào hoặc xác nhận người nghe. Không dùng 200 ID khác nhau để lặp lại cùng những input này.

## Thời gian và mốc 240 giây

Preparation wall time thực đo: **{preparation_seconds:.6f} giây**. Preflight QA wall time: **{qa_seconds:.6f} giây**. Hai số này không phải thời gian annotation.

Không có batch đầu tiên được dispatch, nên clock annotation 240 giây chưa bắt đầu. Completed/valid/unfinished-at-deadline, samples/second, samples/hour, JSON validity, insufficient-evidence rate, error/retry rate và grounding flags của benchmark đều **N/A**. Hoạt động thực tế: 0 model calls, 0 input/output tokens, 0 mẫu annotation hoàn thành, 200 mẫu yêu cầu chưa được dispatch. Không mô phỏng checkpoint ở mốc 240 giây và không chờ hết thời gian trên tập đầu vào sai yêu cầu.

## Kiểm tra chất lượng

Đã audit cấu trúc/greeting trên **{len(audit)} input khác nhau**, chọn phân tầng bằng helper hiện có, seed 42; hash/ID/count/flags nằm trong JSON. Không lặp input để điền đủ 20. Đây là preflight tự động, không là QA ngữ nghĩa của 20 annotation mới hoặc human review. Annotation QA thực tế chưa chạy vì không có output benchmark.

## So sánh pilot cũ

| Chỉ số | Pilot cũ | Benchmark mới |
|---|---:|---|
| Samples | {baseline['selected']} | Chưa dispatch |
| Codex calls | {baseline['provider_calls']} | 0 |
| Tổng provider runtime | {baseline['provider_runtime_seconds']} s | N/A |
| Tokens | {baseline['known_actual_tokens']} | 0 phát sinh |
| Wall-clock annotation | Không được ghi ở pilot cũ | Chưa bắt đầu |
| Tokens/sample | {baseline['known_actual_tokens']/baseline['selected']:.2f} | N/A |

650.062 giây của pilot cũ là tổng thời gian các calls, không phải wall-clock của workers chạy song song. Không dùng nó làm baseline wall-throughput hoặc suy ra speedup. Không dùng kết quả pilot lời chào thay cho benchmark đại diện mới.

## Profile và công việc còn thiếu

Profile yêu cầu là 8 batches × 25, single annotator, tối đa 8 workers trong support, reasoning low nếu hỗ trợ, giữ ngôn ngữ nguồn, reviewer chỉ khi cần. Profile chưa được áp dụng: runner chung hiện kiểm giới hạn batch ≤15 và workers ≤2. Không mở rộng framework hoặc nới privacy gate khi tập benchmark chưa đạt điều kiện.

Cần ít nhất 200 train inputs có nội dung thực chất, không trùng sau redaction, được clearance đúng payload; ưu tiên độ dài và nhãn đa dạng. Phần ICFD free text hiện thiếu bằng chứng entity/PII review đủ để gửi ra ngoài. Zero regex hits hoặc model agreement không thay thế clearance này. Có thể bổ sung deidentification được kiểm chứng hoặc human-redaction clearance theo workflow hiện có, rồi chạy benchmark có đồng hồ và QA 20 mẫu tách riêng.

## Ước tính 6.172 mẫu

**Chưa tính được từ throughput mới:** chưa có benchmark đại diện được thực thi. Thời gian và token forecast trong JSON là null; không ngoại suy từ target 240 giây hoặc từ pilot cũ không đại diện.

Checkpoint: `PREFLIGHT_BLOCKED`; không có task annotation mới, không có proposal được coi là ground truth, không training model. Nội dung nguồn/annotations/PII không nằm trong báo cáo công khai.
'''
    (ROOT / 'data_pipeline/reports/THROUGHPUT_BENCHMARK.md').write_text(report, encoding='utf-8')
    print(json.dumps({k: result[k] for k in ['status', 'benchmark_executed', 'data_preflight', 'timing', 'actual_activity', 'projection_6172']}, indent=2))
    return 2 if not assessment['data_gate_passed'] else 0


if __name__ == '__main__':
    sys.exit(main())
