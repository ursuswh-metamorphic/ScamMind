# ETSA implementation và data readiness

ICFD bắt buộc D-source defensive; CSID-VN + ICFD-VN planned; ViScamDial core technical target. Implementation không tự cấp training approval. Source adapters và config runtime đã chạy trên dữ liệu local; local review cần human action. Full/auxiliary approved pools hiện 0. Không ghi target thiếu thành empty gold; detection/rationale auxiliary tách khỏi full-task contract. T2 không export. Các pending human/license/privacy gates không được đổi thành PASS để đủ milestone.

Pilot chỉ từ nguồn có research-review permission: tối đa 50 ICFD train families, double annotation 20%; CSID/ViScamDial pilot BLOCKED. Regex redaction chỉ best effort, reviewer phải kiểm tên/địa chỉ/định danh. Cohen kappa/criterion agreement N/A khi chưa có annotations; không giả lập kết quả.

Cần người dùng: làm rõ source/derived CSID rights; project permission ViScamDial; human evidence/label/privacy review; ICFD task-specific T2 clarification nếu muốn mở sau này; source-family adjudication và Vietnamese consented independent test. Bước tiếp theo là chạy pilot blind label rồi rationale/evidence double review, không fine-tune.

## Table A

| Dataset | Raw Records | Unique Families | Valid Structure (canonical candidates) | Quarantine Records |
|---|---|---|---|---|
| CSID | 22712 | 15309 | 22712 | 14729 |
| ICFD | 31000 | 31000 | 185195 | 37054 |
| ViScamDial | 200 | 200 | 770 | 0 |

## Table B

| Dataset | Detection Candidates | Rationale Present Candidates | Full-task Compatibility | Approved Usage |
|---|---|---|---|---|
| CSID | 22712 | 11356 | T2 blocked; evidence review pending | 0 |
| ICFD | 148141 | 185159 | T2 blocked; evidence review pending | 0 |
| ViScamDial | 770 | 0 | T2 blocked; evidence review pending | 0 |

## Table C

| Dataset | Original Labels | Normalized Candidates (weak) | Normalized Gold | Abstain | Conflicts | Review Required |
|---|---|---|---|---|---|---|
| CSID | {"non_vishing": 11356, "vishing": 11356} | 22712 | 0 | 0 | 0 | 0 |
| ICFD | {"NO": 116800, "YES": 68390, "None": 3, "Payment details shared": 1, "Ongoing threats and impersonation": 1} | 148141 | 0 | 31491 | 5563 | 148141 |
| ViScamDial | {"scam": 672, "legit": 98} | 770 | 0 | 0 | 0 | 0 |

## Table D

| Dataset | Rationale Present | Evidence Supported | Temporal Flags (nonexclusive) | Generic Templates | Verified |
|---|---|---|---|---|---|
| CSID | 11356 | 0 | 0 | 0 | 0 |
| ICFD | 185159 | 0 | 8692 | 0 | 0 |
| ViScamDial | 0 | 0 | 0 | 0 | 0 |

## Table E

| Dataset | Train Families | Validation Families | Test Families | Leakage Findings |
|---|---|---|---|---|
| CSID | 417 | 125 | 125 | 0 cross-split exact observation groups; known families disjoint; evaluation not cleared |
| ICFD | 21000 | 4500 | 4500 | 98 cross-split exact observation groups; known families disjoint; evaluation not cleared |
| ViScamDial | 144 | 28 | 28 | 0 cross-split exact observation groups; known families disjoint; evaluation not cleared |

## Table F

| Dataset | Selected Candidates | Selection Strategy | Diversity Statistics | Processing Cost (source normalization seconds) |
|---|---|---|---|---|
| CSID | 0 | random_stratified | N/A: no approved pool | cached |
| CSID | 0 | quality_first | N/A: no approved pool | cached |
| CSID | 0 | quality_diversity | N/A: no approved pool | cached |
| ICFD | 0 | random_stratified | N/A: no approved pool | 315.188 |
| ICFD | 0 | quality_first | N/A: no approved pool | 315.188 |
| ICFD | 0 | quality_diversity | N/A: no approved pool | 315.188 |
| ViScamDial | 0 | random_stratified | N/A: no approved pool | 1.766 |
| ViScamDial | 0 | quality_first | N/A: no approved pool | 1.766 |
| ViScamDial | 0 | quality_diversity | N/A: no approved pool | 1.766 |

## Table G

| Stage | Planned Dataset | Approved Records | Candidate Records | Remaining Blockers |
|---|---|---|---|---|
| D-source | CSID + ICFD | 0 | 207907 | Rights, evidence, semantics, privacy, lineage |
| D-bridge | CSID-VN + ICFD-VN | 0 | 0 | 100 approved families each not available; no translation |
| D-target | ViScamDial core | 0 | 770 | Peer review only; evidence annotation missing |


## Kết quả đo trong lượt chạy

```json
{
  "fingerprint": "6dce5af4d11700c6f7bc580fe16375e6c84dc042beb467181a15eac0db9aac65",
  "human_annotations_performed": 0,
  "approved_records": 0,
  "generative_targets_exported": 0
}
```


Verified facts = measured schema/count/invariant checks. Flags tự động không là gold. Human review pending: evidence/semantics/privacy. Estimates: annotation và bridge budgets. Blockers: rights, missing human evidence, original-call lineage và T2 permission. Không có human annotation hoặc model training được thực hiện.

Leakage audit: 98 nhóm observed context trùng exact giữa các split. Family-disjoint không đồng nghĩa text-disjoint hoặc evaluation-ready. Xem results/leakage_checks.json và manifests/exact_overlap_review.json; không tự union generic prefixes hoặc đổi official ICFD split.
