import unittest,copy,tempfile,json
from pathlib import Path
from data_pipeline.config import load
from data_pipeline.adapters.base import record
from data_pipeline.schemas.canonical import validate
from data_pipeline.schemas.csid_contract import serialize
from data_pipeline.alignment.labels import align
from data_pipeline.alignment.temporal import observe
from data_pipeline.alignment.evidence import check
from data_pipeline.quality.rationale_checks import assess
from data_pipeline.quality.selection import select
from data_pipeline.quality.validators import eligible
from data_pipeline.lineage.group_split import assign,disjoint
from data_pipeline.annotation.review_queue import agreement,redact,pilot
from data_pipeline.bridge.translation_qa import check as translation_check
from data_pipeline.bridge.parallel_manifest import prepare
def fixture(i=0):
    return record('ICFD','fixture-revision',str(i),'fixture-conversation-'+str(i),'fixture-family-'+str(i),'TEST_ONLY','vi','Test',[{'speaker':'caller','text':'Cuộc họp bắt đầu vào sáng thứ hai.'}],'NO','Lịch họp được nhắc trong lượt quan sát.','prefix','harmless-fixture:'+str(i),'train',1,metadata={'source_final_label':'NO','case_type':'Clear Normal'})
class ETSA(unittest.TestCase):
    def setUp(self):self.cfg=load()
    def test_required_fields_traceability_and_no_target(self):
        r=fixture();validate(r);r.pop('family_id')
        with self.assertRaises(Exception):validate(r)
        r=fixture();r['source_revision']=''
        with self.assertRaises(ValueError):validate(r)
        r=fixture();r['next_utterance']=''
        with self.assertRaises(Exception):validate(r)
    def test_schema_labels_boundaries(self):
        r=fixture();r['normalized_label']='other'
        with self.assertRaises(Exception):validate(r)
        r=fixture();r['observation_boundary']['turn_count']=10
        with self.assertRaises(ValueError):validate(r)
    def test_temporal_never_fabricates_prefix(self):
        turns=[{'speaker':'Agent','text':'Lịch họp.','timestamp_end':2},{'speaker':'Customer','text':'Đã nhận lịch.','timestamp_end':5}]
        self.assertEqual(len(observe(turns,3)[0]),1);self.assertEqual(observe(turns,'invalid')[0],[])
        turns[1]['timestamp_end']=1;self.assertIn('UNORDERED_SOURCE',observe(turns,3)[2])
    def test_no_unconditional_weak_label(self):
        r=align(fixture(),self.cfg);self.assertEqual(r['label_status'],'REVIEW_REQUIRED');self.assertIsNone(r['normalized_label'])
        r=fixture();r['metadata']['source_final_label']='YES';align(r,self.cfg);self.assertEqual(r['label_status'],'CONFLICT')
        r=fixture();r['metadata'].update(source_final_label='YES',case_type='Subtle Fraud');align(r,self.cfg);self.assertEqual(r['label_status'],'ABSTAIN')
    def test_evidence_and_missing_supervision(self):
        r=fixture();r['evidence_turn_ids']=[9];self.assertIn('EVIDENCE_OUTSIDE_BOUNDARY',check(r));self.assertIn('EVIDENCE_ID_NOT_FOUND',check(r))
        r=fixture();r['rationale']=None;self.assertIn('EMPTY_RATIONALE',assess(r,self.cfg));self.assertIsNone(r['rationale']);self.assertFalse(r['supervision_mask']['next_utterance'])
    def test_privacy_license_and_export(self):
        r=fixture();self.assertFalse(eligible(r,self.cfg))
        with self.assertRaises(PermissionError):serialize(r,self.cfg)
        r.update(normalized_label='non_scam',label_status='NON_SCAM_CANDIDATE',license_status='APPROVED_DEFENSIVE_TRAINING',privacy_status='HUMAN_CLEARED',verification_status='ADJUDICATED')
        r['metadata']['approved_tasks']=['detection']
        self.assertEqual(serialize(r,self.cfg,'detection')['output'],{'label':'non_scam'})
        with self.assertRaises(PermissionError):serialize(r,self.cfg,'full')
        r['normalized_label']='scam'
        with self.assertRaises(PermissionError):serialize(r,self.cfg,'full')
        r['split']='test';self.assertFalse(eligible(r,self.cfg))
        self.assertNotIn('1234567890',redact('Liên hệ 1234567890 và test@example.org'))
    def approved(self,i):
        r=fixture(i);r.update(normalized_label='non_scam',candidate_label='non_scam',label_status='NON_SCAM_CANDIDATE',license_status='APPROVED_DEFENSIVE_TRAINING',privacy_status='HUMAN_CLEARED',verification_status='ADJUDICATED');r['metadata']['approved_tasks']=['detection'];return r
    def test_group_reproducibility_and_selection(self):
        rs=[self.approved(i) for i in range(30)];a=assign(rs,self.cfg['splits'],42);self.assertEqual(a,assign(rs,self.cfg['splits'],42))
        for r in rs:r['split']=a[r['family_id']]
        self.assertTrue(disjoint(rs));one,why=select(rs,self.cfg,'random_stratified');two,_=select(rs,self.cfg,'random_stratified');self.assertEqual([r['sample_id'] for r in one],[r['sample_id'] for r in two]);self.assertTrue(all(r['split']=='train' for r in one))
        rs=[self.approved(i) for i in range(4)];chosen,_=select(rs,self.cfg,'quality_diversity');self.assertEqual(len(chosen),1)
    def test_bridge_inheritance(self):
        r=self.approved(1);t=copy.deepcopy(r);t['split']='test';self.assertIn('SPLIT_MISMATCH',translation_check(r,t)['structural_flags'])
        self.assertEqual(prepare([],self.cfg)[0]['status'],'BLOCKED')
    def test_agreement_no_simulated_humans(self):
        self.assertIsNone(agreement([],[])['cohens_kappa']);self.assertEqual(agreement([({'label':'scam','criteria':{}},{'label':'scam','criteria':{}}),({'label':'non_scam','criteria':{}},{'label':'non_scam','criteria':{}})],[])['cohens_kappa'],1)
    def test_runtime_yaml_and_pilot_gate(self):
        r=fixture();self.assertEqual(len(pilot([r],self.cfg)),1);self.cfg['quality_gates']['review_permissions']['ICFD']=False;self.assertEqual(pilot([r],self.cfg),[])
        self.cfg['label_mapping']['icfd_require_human_semantic_review']=False;r=align(fixture(),self.cfg);self.assertEqual(r['label_status'],'NON_SCAM_CANDIDATE');self.assertIsNone(r['normalized_label'])
    def test_streaming_json_and_compressed_round_trip(self):
        from data_pipeline.jsonstream import object_items
        from data_pipeline.storage import pack,unpack
        import io
        harmless={'one':{'text':'Lịch họp. '*20000},'two':{'text':'Kết thúc.'}}
        self.assertEqual(dict(object_items(io.StringIO(json.dumps(harmless,ensure_ascii=False)))),harmless)
        self.assertEqual(unpack(pack(fixture())),fixture())
    def test_similarity_edges_never_union(self):
        from data_pipeline.lineage.family_recovery import recover
        import tempfile
        parent=Path(__file__).resolve().parents[1]/'private/tests';parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            root=Path(tmp);self.assertTrue(root.resolve().is_relative_to(parent.resolve()));path=root/'audit/manifests';path.mkdir(parents=True)
            (path/'csid_conversation_groups.json').write_text(json.dumps({'summary':{'records_with_source_file_link':0},'families':[]}))
            self.cfg['audit_dir']='audit';self.cfg['lineage']['minhash_permutations']=32
            rs=[fixture(i) for i in range(2)]
            for r in rs:r.update(source_dataset='CSID',lineage_confidence='UNRESOLVED_SINGLETON');r['conversation'][0]['text']='Cuộc họp vào sáng thứ hai. '*30
            # MinHash helper is code-only from the existing audit; fixtures contain no source text.
            import sys
            sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'dataset_audit/scripts'))
            edges,stats=recover(root,self.cfg,rs);self.assertEqual(stats['ambiguous_near_edges'],1)
            self.assertTrue(all(not e.get('union_performed',False) for e in edges));self.assertNotEqual(rs[0]['family_id'],rs[1]['family_id'])
    def test_public_shard_checksum_is_actual_utf8_bytes(self):
        import hashlib
        from data_pipeline.pipeline import write_candidate_shard
        parent=Path(__file__).resolve().parents[1]/'private/tests';parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            path=Path(tmp)/'fixture.jsonl';rows=[{'note':'Lịch họp.'},{'note':'Kết thúc.'}]
            sha=write_candidate_shard(path,rows);body=path.read_bytes()
            self.assertEqual(sha,hashlib.sha256(body).hexdigest());self.assertNotIn(b'\r\n',body)
            self.assertEqual([json.loads(line) for line in body.decode('utf-8').splitlines()],rows)
if __name__=='__main__':unittest.main()
