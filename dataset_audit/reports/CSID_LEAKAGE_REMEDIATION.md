# CSID Leakage Remediation — grouping proposal, không sửa raw

Đọc lại đúng ZIP cũ, hash `8c7972579723767ac79e3fd0b0b42c62ba35d3272f961edf41af7f4b97053d62`. Không chạy lại toàn bộ audit V1. Tái sử dụng phát hiện 12046 cross-split prefix pairs, 6709 record keys và exact collisions; chỉ bổ sung recovery/grouping.

## Source metadata thực sự truy cập được

Tải archive Law&Order (206742348 byte) từ public link trong [repository của tác giả](https://github.com/Heedou/policingai/tree/3177abaa39d624227c01720134ba7fe57ce63d82). Đọc bằng zipfile, không chạy nội dung archive. Source task Completion/Intention có `file`, `case`, `time`; Detection chỉ có `conversation/output/source/time`. `train_test_split.py` của repo không phải bằng chứng về cách chia task_SA ZIP. Repository README khai báo CC-BY-NC 4.0; identity/rights của source và CSID derived targets vẫn phải xác nhận theo phạm vi sử dụng. V1 đã thiếu ghi nhận license statement này; V2 sửa ở mức bằng chứng, không tự cấp quyền commercial cho ZIP.

Matching: normalized long-input equality ≥200 characters, exact input+next pair khi có, và next equality+input containment khi đủ ngưỡng. **Không có exact normalized input+next pair match được khôi phục trong lần này**; các source links đang có là long-input equality. Không tuyên bố đã xác minh toàn bộ `next_utterance` targets từ archive. Source `file/case` chỉ xuất dạng hash ID trong manifest an toàn; raw/private matches không commit.

| Chỉ số | Exact measured count |
|---|---:|
| CSID records | 22712 |
| Source-linked records qua long input | 19285 |
| Records có source-file link | 7983 |
| Unique recovered file hash IDs | 1013 |
| Unique recovered case hash IDs | 559 |
| Records không có source-file lineage | 14729 |
| Records không có source link nào | 3427 |
| Conservative observed families | 15309 |
| Families có recovered source-file evidence | 667 |
| Families trải qua split cũ | 567 |
| Unresolved singleton records | 14601 |
| Largest family | 70 |

Số file/case source hashes không đồng nghĩa original calls độc lập. Source archive có repeated utterances/metadata; một family có thể gom nhiều file/case. Không đem 559 case hash IDs đối chiếu thành tỷ lệ “recovered 559/571 original calls” nếu chưa có canonical ID map. Confidence là `SOURCE_LINKED_CONSERVATIVE_FAMILY`, `TEXT_ONLY_CONSERVATIVE_FAMILY`, hoặc `UNRESOLVED_SINGLETON`, không phải xác suất.

## Thuật toán và split đề xuất

Union exact normalized equality; toàn bộ observed prefix containment ≥200 chars trên mọi split; shared recovered file ID; case ID tối đa 20 file IDs để tránh generic broad-case merger. Các ambiguous source matches được giữ và conservative union, không tùy ý chọn một source. Case giá trị NaN/null/unknown bị loại. Không dùng source category làm model task.

**Chỉ families có recovered file evidence được đề xuất train/validation/test; phần còn lại quarantine.** Tên split ở manifest là đề xuất, không phải raw split đã thay đổi.

| Proposed partition | Scam records | Non-scam records | Total |
|---|---|---|---|
| train | 6387 | 0 | 6387 |
| validation | 798 | 0 | 798 |
| test | 798 | 0 | 798 |
| quarantine | 3373 | 11356 | 14729 |

Seed 42, phân bổ group nguyên vẹn theo mục tiêu 80/10/10 về records. Đã kiểm lại quan hệ known normalized text / known containment / recovered file: số crossing sau proposal lần lượt 0, 0, 0. Đây là kiểm invariant trong phạm vi evidence đã dùng, không phải chứng nhận semantic independence.

Proposal hiện thiếu negative records được xác minh file-level lineage: toàn bộ 11356 non-scam đang quarantine. Không đưa chúng vào independent test bằng singleton IDs; không kết luận CSID đã sẵn sàng train T1 cân bằng. Cần khôi phục mapping source/call hoặc expert provenance review cho benign data và 3373 scam chưa file-linked. Full semantic leakage, fragmented/non-prefix utterance association và privacy/target grounding vẫn chưa clear. **Training BLOCKED**, raw ZIP/splits không sửa.

Manifest: `manifests/csid_conversation_groups.json`; summary: `results/csid_grouping_v2_summary.json`; public archive inventory và schema: `laworder_archive_inventory_v2.json`, `laworder_schema_v2.json`. Script: `csid_lineage_v2.py`.
