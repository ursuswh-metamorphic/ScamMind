import json,csv
from pathlib import Path
from data_pipeline.config import ROOT
from data_pipeline.quality.validators import temporal_flag
def generate(s,cfg):
    out=ROOT/'data_pipeline';reports=out/'reports';reports.mkdir(exist_ok=True);results=out/'results';figures=out/'figures';figures.mkdir(exist_ok=True)
    m=s['metrics'];sources=list(m)
    tables={
      'A':(['Dataset','Raw Records','Unique Families','Valid Structure (canonical candidates)','Quarantine Records'],[[k,22712 if k=='CSID' else 31000 if k=='ICFD' else 200,v['conversation_families'],v['valid_schema'],v.get('quarantine_records',0)] for k,v in m.items()]),
      'B':(['Dataset','Detection Candidates','Rationale Present Candidates','Full-task Compatibility','Approved Usage'],[[k,v['detection_candidates'],v['rationale_present'],'T2 blocked; evidence review pending',0] for k,v in m.items()]),
      'C':(['Dataset','Original Labels','Normalized Candidates (weak)','Normalized Gold','Abstain','Conflicts','Review Required'],[[k,json.dumps(v['original_labels']),v['detection_candidates'],0,v['statuses'].get('ABSTAIN',0),v['statuses'].get('CONFLICT',0),v['statuses'].get('REVIEW_REQUIRED',0)] for k,v in m.items()]),
      'D':(['Dataset','Rationale Present','Evidence Supported','Temporal Flags (nonexclusive)','Generic Templates','Verified'],[[k,v['rationale_present'],0,sum(n for f,n in v['flags'].items() if temporal_flag(f)),v['flags'].get('GENERIC_RATIONALE_TEMPLATE',0),0] for k,v in m.items()]),
      'E':(['Dataset','Train Families','Validation Families','Test Families','Leakage Findings'],[[k,v['split_families'].get('train',0),v['split_families'].get('validation',0),v['split_families'].get('test',0),str(s.get('leakage_checks',{}).get('exact_observation_groups_by_source',{}).get(k,'pending'))+' cross-split exact observation groups; known families disjoint; evaluation not cleared'] for k,v in m.items()]),
      'F':(['Dataset','Selected Candidates','Selection Strategy','Diversity Statistics','Processing Cost (source normalization seconds)'],[[source,0,k,'N/A: no approved pool',s['processing_seconds'].get(source,'cached')] for source in sources for k in s['selection']]),
      'G':(['Stage','Planned Dataset','Approved Records','Candidate Records','Remaining Blockers'],[['D-source','CSID + ICFD',0,m['CSID']['canonical_candidates']+m['ICFD']['canonical_candidates'],'Rights, evidence, semantics, privacy, lineage'],['D-bridge','CSID-VN + ICFD-VN',0,0,'100 approved families each not available; no translation'],['D-target','ViScamDial core',0,m['ViScamDial']['canonical_candidates'],'Peer review only; evidence annotation missing']])}
    def md(h,rs):return '| '+' | '.join(h)+' |\n|'+'|'.join('---' for _ in h)+'|\n'+'\n'.join('| '+' | '.join(str(x).replace('|','/') for x in r)+' |' for r in rs)+'\n'
    all_tables=''
    for key,(header,rows) in tables.items():
        with (results/('table_'+key+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:w=csv.writer(f);w.writerow(header);w.writerows(rows)
        all_tables+='\n## Table '+key+'\n\n'+md(header,rows)
    common='\n\nVerified facts = measured schema/count/invariant checks. Flags tự động không là gold. Human review pending: evidence/semantics/privacy. Estimates: annotation và bridge budgets. Blockers: rights, missing human evidence, original-call lineage và T2 permission. Không có human annotation hoặc model training được thực hiện.\n\nLeakage audit: '+str(s.get('leakage_checks',{}).get('exact_cross_split_observation_hash_groups','pending'))+' nhóm observed context trùng exact giữa các split. Family-disjoint không đồng nghĩa text-disjoint hoặc evaluation-ready. Xem results/leakage_checks.json và manifests/exact_overlap_review.json; không tự union generic prefixes hoặc đổi official ICFD split.\n'
    docs={
      'ETSA_METHOD_DESIGN.md':'''# ETSA — thiết kế nội bộ

ETSA là pipeline nội bộ, không là novelty được chứng minh. Adapters → canonical schema → temporal/label flags → rationale checks → locked families → gated quality/diversity selection → bridge manifests → purpose-specific export guard. YAML được đọc runtime; config/code/source fingerprint và checkpoint transaction theo source hỗ trợ resume. Canonical SQLite và mọi text/review/exports lưu private, không commit.

ICFD là SELECTED_CORE_DEFENSIVE_TASKS theo quyết định mới, không còn reserve trong thiết kế. ICFD-VN là planned defensive derivative. Training approval không đổi tự động. T2 không được lưu hoặc export target ở ETSA.

Research inspiration, không claim reproduction: [ScriptMind](https://aclanthology.org/2026.eacl-industry.2/) và [ICFD](https://ijcai.org/proceedings/2026/786) cho task/source; [dialogue overlap](https://aclanthology.org/2022.lrec-1.16/) và [dedup](https://arxiv.org/abs/2107.06499) cho family separation; [Snorkel](https://doi.org/10.1007/s00778-019-00552-1) cho abstention thay weak-label-as-gold; [ERASER](https://aclanthology.org/2020.acl-main.408/) và [entailment verification](https://aclanthology.org/2021.iwcs-1.8/) cho evidence traceability. [DEITA](https://arxiv.org/abs/2312.15685) chỉ gợi ý quality/diversity ordering, không có scorer/model tái hiện; [X-CIT](https://aclanthology.org/2025.acl-long.1121/) cho parallel inheritance; [COMET](https://aclanthology.org/2020.emnlp-main.213/) chỉ future optional translation assessment. [LESS](https://proceedings.mlr.press/v235/xia24c.html) và Dataset Cartography chỉ future experiments, không triển khai.
''',
      'CSID_LINEAGE_RECOVERY_V3.md':'# CSID lineage V3\n\n'+json.dumps(s['lineage'],ensure_ascii=False,indent=2)+'\n\nSource-row matches bổ sung provenance benign nhưng không chứng minh original call. Không promote singleton hoặc similarity thành verified source. Near edges chỉ retrieval/manual queue; MinHash threshold không là probability; chưa human calibration. False merge do generic openings được giảm bằng min chars và không union near candidates. V2 family graph được kế thừa bảo thủ, không claim hết semantic leakage. Benign lineage chưa đủ; split_ready=false. Retrieval cap và scope ghi rõ; không gọi đó là full near-duplicate audit.',
      'ICFD_TEMPORAL_ALIGNMENT.md':f"# ICFD temporal alignment\n\nĐã verify source checksums và dùng original chunk_level_analysis, gồm deterministic alias review đã ghi transformation flag. {s['generic_streaming_chunks_not_ingested']} streaming chunks không nhập như instruction samples; {s['streaming_template_skeletons']} generic streaming rationale skeletons được giữ như rejected-for-T3 evidence từ audit. Invalid timestamps không bị ép thành 0; unordered transcripts không bị cắt thành prefix giả. Final rationale không dùng tại early prefix. Actual ICFD canonical candidates: {m['ICFD']['canonical_candidates']}. Evidence IDs chưa được con người đánh dấu; lexical future-word flags chỉ hỗ trợ review. T2 chỉ compatibility string, không target. Original scenario chỉ consistency metadata, không evidence.",
      'LABEL_ALIGNMENT_REPORT.md':'# Evidence-aware labels\n\nRuntime mapping chỉ tạo candidate. ICFD YES/NO không thành gold vô điều kiện: early NO từ fraud source abstain, scenario/verdict tension conflict, policy-to-scam semantics review required. Normalized label luôn null trước human adjudication và các gates. ABSTAIN/CONFLICT/REVIEW_REQUIRED là internal statuses, không output classes. CSID và ViScamDial cũng chỉ source candidates, không auto gold.',
      'RATIONALE_QUALITY_REPORT.md':'# Rationale verification\n\nDeterministic evidence ID/boundary, empty/generic/duplicate/hidden metadata/granularity/conciseness checks. Future-exclusive ngram chỉ lexical flag. Không có local NLI model chạy; không infer entailment/sufficiency từ overlap. Groundedness, specificity, sufficiency, label consistency, temporal validity và defensive relevance cần reviewer. Evidence-supported/verified hiện 0 vì source chưa có evidence IDs đã adjudicate.',
      'VISCAMDIAL_PREPARATION.md':f"# ViScamDial preparation\n\n200 core conversations: 102 scam/98 legit; 672 observed-boundary candidates + 98 benign = {m['ViScamDial']['canonical_candidates']} canonical review candidates. Tái sử dụng audit 1319 phase/tactic turns, không chuyển thành rationale. Không đọc mastermind plan vào context/evidence, không lưu actual next target. Language naturalness pending, không tự gán điểm. 63 claimed-real examples không dùng independent test. License PEER_REVIEW_ONLY: không cho pilot review/training export trước project permission.",
      'DATA_SELECTION_REPORT.md':'# Quality/diversity selection\n\nMandatory gates trước verified supervision, source/language/label/length/stage/quality/evidence strata, sau đó per-family budget. Có random-stratified, quality-first, quality+word-ngram diversity baseline; không claim DEITA reproduction hoặc calibrated semantic probabilities. Chưa có approved train records nên selection thực tế 0; strategy behavior kiểm bằng fixtures vô hại. Không dùng validation/test/cross-domain để tune thresholds hoặc pick training data. Near-pair thresholds cần human calibration trước production.',
      'BRIDGE_CONSTRUCTION_PLAN.md':'# Bridge preparation\n\nGiữ CSID-VN và ICFD-VN planned. Mỗi nguồn budget 100 approved train families là planning estimate, không existing volume. 0 approved nên manifests BLOCKED, target IDs null, translated records 0. LocalTranslationProvider chỉ interface, không provider được gọi. Structural family/split/role/label/evidence QA đã có; semantic consistency và bilingual review vẫn HUMAN_REVIEW_REQUIRED, không giả lập COMET score. Translated khác localized; không đổi nước/tổ chức/hành vi rồi giữ nhãn. Generative targets luôn loại khỏi bridge allowed fields.',
      'FINAL_DATA_READINESS.md':'# ETSA implementation và data readiness\n\nICFD bắt buộc D-source defensive; CSID-VN + ICFD-VN planned; ViScamDial core technical target. Implementation không tự cấp training approval. Source adapters và config runtime đã chạy trên dữ liệu local; local review cần human action. Full/auxiliary approved pools hiện 0. Không ghi target thiếu thành empty gold; detection/rationale auxiliary tách khỏi full-task contract. T2 không export. Các pending human/license/privacy gates không được đổi thành PASS để đủ milestone.\n\nPilot chỉ từ nguồn có research-review permission: tối đa 50 ICFD train families, double annotation 20%; CSID/ViScamDial pilot BLOCKED. Regex redaction chỉ best effort, reviewer phải kiểm tên/địa chỉ/định danh. Cohen kappa/criterion agreement N/A khi chưa có annotations; không giả lập kết quả.\n\nCần người dùng: làm rõ source/derived CSID rights; project permission ViScamDial; human evidence/label/privacy review; ICFD task-specific T2 clarification nếu muốn mở sau này; source-family adjudication và Vietnamese consented independent test. Bước tiếp theo là chạy pilot blind label rồi rationale/evidence double review, không fine-tune.\n'+all_tables}
    # Embed measured evidence with each report so the prose can be assessed alone.
    measured={
      'CSID_LINEAGE_RECOVERY_V3.md':{'metrics':m['CSID'],'overlap':s.get('leakage_checks',{})},
      'ICFD_TEMPORAL_ALIGNMENT.md':{'original_annotation_items':s['original_icfd_annotations_raw'],'metrics':m['ICFD']},
      'LABEL_ALIGNMENT_REPORT.md':{k:{f:v[f] for f in ['original_labels','aligned_candidate_labels','statuses','normalized_gold_labels'] if f in v} for k,v in m.items()},
      'RATIONALE_QUALITY_REPORT.md':{k:{f:v[f] for f in ['rationale_present','evidence_supported','verified','flags']} for k,v in m.items()},
      'VISCAMDIAL_PREPARATION.md':m['ViScamDial'],
      'DATA_SELECTION_REPORT.md':s['selection'],
      'BRIDGE_CONSTRUCTION_PLAN.md':json.loads((out/'manifests/bridge_parallel_manifest.json').read_text('utf-8')),
      'FINAL_DATA_READINESS.md':{'fingerprint':s['fingerprint'],'human_annotations_performed':s['human_annotations_performed'],'approved_records':s['approved_records'],'generative_targets_exported':s['generative_targets_exported']}}
    for name,text in docs.items():
        evidence='\n\n## Kết quả đo trong lượt chạy\n\n```json\n'+json.dumps(measured[name],ensure_ascii=False,indent=2)+'\n```\n' if name in measured else ''
        (reports/name).write_text(text+evidence+common,encoding='utf-8')
    import matplotlib;matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    specs=[('csid_lineage_recovery',['before','after'],[s['lineage']['file_linked_before'],s['lineage']['file_linked_after']],'File-linked records; source-row recovery is separate'),('class_alignment',sources,[v['normalized_gold_labels'] for v in m.values()],'Normalized gold labels (0); candidate statuses in Table C'),('icfd_annotations',['original candidates','streaming excluded'],[m['ICFD']['canonical_candidates'],s['generic_streaming_chunks_not_ingested']],'Original timestamped candidates vs non-independent streaming chunks'),('temporal_flags',sources,[sum(n for f,n in v['flags'].items() if 'FUTURE' in f or 'TIMESTAMP' in f or 'UNORDERED' in f) for v in m.values()],'Non-exclusive temporal flags, not verified errors'),('rationale_funnel',['present','evidence adjudicated','approved'],[sum(v['rationale_present'] for v in m.values()),0,0],'Rationale verification funnel'),('selection_by_source',sources,[0 for _ in sources],'Approved train selection (no cleared pool)'),('group_split',sources,[v['split_families'].get('train',0) for v in m.values()],'Known train families; other splits Table E; not semantic independence'),('readiness_by_task',['detection','rationale','generative next'],[0,0,0],'Approved readiness, not structural field availability'),('annotation_workload',sources,[v['pilot'] for v in m.values()],'Planned pilot workload; no human annotation performed')]
    for name,x,y,title in specs:
        fig,ax=plt.subplots(figsize=(9,4))
        if name=='class_alignment':
            import numpy as np
            indices=np.arange(len(sources));left=[0]*len(sources);right=[0]*len(sources)
            mapping=cfg['label_mapping']
            for label,color in [('scam','#b75444'),('non_scam','#438579'),('unknown','#888888')]:
                original=[sum(n for raw,n in m[source]['original_labels'].items() if mapping.get(source,{}).get(raw,'unknown')==label) for source in sources]
                aligned=[m[source].get('aligned_candidate_labels',{}).get(label,0) for source in sources]
                ax.bar(indices-.2,original,bottom=left,width=.36,color=color,label=label);ax.bar(indices+.2,aligned,bottom=right,width=.36,color=color)
                left=[a+b for a,b in zip(left,original)];right=[a+b for a,b in zip(right,aligned)]
            ax.set_xticks(indices,sources);ax.legend();title='Left: original label classes; right: weak candidates after abstention (gold = 0)'
        elif name=='selection_by_source':
            import numpy as np
            indices=np.arange(len(sources));ax.bar(indices-.2,[m[source]['canonical_candidates'] for source in sources],width=.36,label='Canonical review candidates');ax.bar(indices+.2,[0]*len(sources),width=.36,label='Approved selected = 0');ax.set_xticks(indices,sources);ax.legend();title='Review candidates and approved selection are separate counts'
        elif name=='group_split':
            bottom=[0]*len(sources)
            for split in ['train','validation','test','cross_domain','quarantine']:
                vals=[m[source]['split_families'].get(split,0) for source in sources];ax.bar(sources,vals,bottom=bottom,label=split);bottom=[a+b for a,b in zip(bottom,vals)]
            ax.legend(fontsize=8);title='Known source-family assignments; not proof of semantic independence'
        else:ax.bar(x,y)
        if name=='temporal_flags':
            ax.clear();ax.bar(sources,[sum(n for f,n in m[source]['flags'].items() if temporal_flag(f)) for source in sources])
        if name=='readiness_by_task':
            ax.set_ylim(0,1)
            for i in range(len(x)):ax.text(i,.03,'0',ha='center')
        ax.set_ylim(bottom=0);ax.set_title(title,fontsize=11);ax.set_ylabel('Records / units stated in title');fig.tight_layout();fig.savefig(figures/(name+'.png'),dpi=120);plt.close(fig)
