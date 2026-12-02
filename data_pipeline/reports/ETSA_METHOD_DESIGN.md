# ETSA — thiết kế nội bộ

ETSA là pipeline nội bộ, không là novelty được chứng minh. Adapters → canonical schema → temporal/label flags → rationale checks → locked families → gated quality/diversity selection → bridge manifests → purpose-specific export guard. YAML được đọc runtime; config/code/source fingerprint và checkpoint transaction theo source hỗ trợ resume. Canonical SQLite và mọi text/review/exports lưu private, không commit.

ICFD là SELECTED_CORE_DEFENSIVE_TASKS theo quyết định mới, không còn reserve trong thiết kế. ICFD-VN là planned defensive derivative. Training approval không đổi tự động. T2 không được lưu hoặc export target ở ETSA.

Research inspiration, không claim reproduction: [ScriptMind](https://aclanthology.org/2026.eacl-industry.2/) và [ICFD](https://ijcai.org/proceedings/2026/786) cho task/source; [dialogue overlap](https://aclanthology.org/2022.lrec-1.16/) và [dedup](https://arxiv.org/abs/2107.06499) cho family separation; [Snorkel](https://doi.org/10.1007/s00778-019-00552-1) cho abstention thay weak-label-as-gold; [ERASER](https://aclanthology.org/2020.acl-main.408/) và [entailment verification](https://aclanthology.org/2021.iwcs-1.8/) cho evidence traceability. [DEITA](https://arxiv.org/abs/2312.15685) chỉ gợi ý quality/diversity ordering, không có scorer/model tái hiện; [X-CIT](https://aclanthology.org/2025.acl-long.1121/) cho parallel inheritance; [COMET](https://aclanthology.org/2020.emnlp-main.213/) chỉ future optional translation assessment. [LESS](https://proceedings.mlr.press/v235/xia24c.html) và Dataset Cartography chỉ future experiments, không triển khai.


Verified facts = measured schema/count/invariant checks. Flags tự động không là gold. Human review pending: evidence/semantics/privacy. Estimates: annotation và bridge budgets. Blockers: rights, missing human evidence, original-call lineage và T2 permission. Không có human annotation hoặc model training được thực hiện.

Leakage audit: 98 nhóm observed context trùng exact giữa các split. Family-disjoint không đồng nghĩa text-disjoint hoặc evaluation-ready. Xem results/leakage_checks.json và manifests/exact_overlap_review.json; không tự union generic prefixes hoặc đổi official ICFD split.
