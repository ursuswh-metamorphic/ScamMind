"""Harmless contract fixtures; never counted as dataset observations or gold."""
import copy
import hashlib
import unittest
from data_pipeline.config import load
from data_pipeline.schemas.training_contract import validate, fingerprint, timestamp_boundary


class TrainingContract(unittest.TestCase):
    def setUp(self):
        self.cfg=load()
        self.example={'conversation':'recipient: Cuộc họp bắt đầu sáng mai.',
            'output':{'label':'scam','next_utterance':'Cuộc họp kết thúc.','rationale':'Có lời nhắc về cuộc họp.'}}
        self.context={'source_revision':'harmless-fixture','source_reference':'TEST_ONLY','source_checksum_verified':True,
            'source_payload_match':True,'normalized_label':'scam','label_status':'SCAM_CANDIDATE',
            'observation_sha256':hashlib.sha256(self.example['conversation'].encode()).hexdigest(),
            'input_temporal_status':'PASS','next_temporal_status':'PASS','next_origin':'EXISTING_SOURCE_TURN',
            'next_sha256':hashlib.sha256(self.example['output']['next_utterance'].encode()).hexdigest(),
            'observed_turn_ids':[0],'evidence_turn_ids':[0],'quality_flags':[], 'family_disjoint':True,
            'heldout_context_overlap':False,'lineage_verified':True,'split':'train',
            'license_status':'APPROVED_DEFENSIVE_TRAINING','privacy_status':'HUMAN_CLEARED',
            'verification_status':'ADJUDICATED','annotation_origin':'HUMAN_ADJUDICATED'}
        self.bind()

    def bind(self):
        # Test-only evidence, not a fabricated real human annotation or right.
        self.context['adjudication']={'authority':'HUMAN_ADJUDICATED','reviewer_id':'adjudicator',
            'reviewed_at':'TEST_ONLY','evidence_reference':'harmless-fixture-only',
            'example_sha256':fingerprint(self.example),'source_revision':'harmless-fixture',
            'label_semantics':'PASS','rationale_grounding':'PASS','rationale_temporal':'PASS','input_temporal':'PASS','next_alignment':'PASS'}
        self.context['training_rights']={'example_sha256':fingerprint(self.example),'source_revision':'harmless-fixture',
            'status':'APPROVED_DEFENSIVE_TRAINING','reviewed_by':'TEST_ONLY','evidence_reference':'harmless-fixture-only',
            'allowed_tasks':['detection','rationale','next_utterance']}

    def check(self):return validate(self.example,self.context,self.cfg)

    def test_complete_bound_fixture_passes_without_mutation(self):
        before=copy.deepcopy((self.example,self.context));self.assertTrue(self.check()['training_eligible'])
        self.assertEqual(before,(self.example,self.context))

    def test_scam_missing_targets_are_not_empty_gold(self):
        for field in ['next_utterance','rationale']:
            original=self.example['output'].pop(field)
            self.assertFalse(self.check()['schema_complete']);self.assertFalse(self.check()['training_eligible'])
            self.example['output'][field]=' '
            self.assertFalse(self.check()['schema_complete']);self.example['output'][field]=original

    def test_non_scam_is_strictly_label_only(self):
        self.example['output']={'label':'non_scam'};self.context['normalized_label']='non_scam';self.bind()
        self.assertTrue(self.check()['training_eligible'])
        for field,value in [('rationale',None),('next_utterance',''),('confidence',0.99),('scam_type','test')]:
            self.example['output'][field]=value
            self.assertFalse(self.check()['schema_complete']);self.example['output'].pop(field)

    def test_internal_abstention_is_not_a_third_training_class(self):
        self.example['output']={'label':'insufficient_evidence'}
        self.assertFalse(self.check()['schema_complete'])

    def test_metadata_never_enters_model_schema(self):
        for name in ['evidence_turn_ids','jev_scores','confidence','provenance','review_decision','scam_type']:
            self.example[name]={}
            self.assertFalse(self.check()['schema_complete']);self.example.pop(name)

    def test_ai_agreement_and_scores_do_not_prove_grounding_or_human_gold(self):
        self.context.pop('adjudication');self.context['jev_scores']={'grounding':1.0}
        self.context['confidence']=1.0;self.context['annotation_origin']='AI_PROPOSED'
        result=self.check();self.assertFalse(result['training_eligible'])
        self.assertEqual(result['checks']['rationale_grounding'],'UNVERIFIED')
        self.assertEqual(result['checks']['human_adjudication'],'UNVERIFIED')

    def test_changed_payload_or_revision_invalidates_receipts(self):
        self.example['output']['rationale']='Nội dung đã đổi.'
        self.assertFalse(self.check()['training_eligible']);self.bind()
        self.context['source_revision']='different'
        self.assertFalse(self.check()['training_eligible'])

    def test_future_input_and_evidence_outside_boundary_are_rejected(self):
        self.example['conversation']+=' caller: Thông tin sau thời điểm quan sát.'
        self.assertEqual(self.check()['checks']['observed_input_only'],'FAIL')
        self.context['evidence_turn_ids']=[99]
        self.assertEqual(self.check()['checks']['evidence_boundaries'],'FAIL')

    def test_holdout_leakage_and_source_mismatch_block_training(self):
        for key,value in [('split','test'),('heldout_context_overlap',True),('source_payload_match',False),('lineage_verified',False)]:
            old=self.context[key];self.context[key]=value
            self.assertFalse(self.check()['training_eligible']);self.context[key]=old

    def test_newly_generated_next_is_not_a_source_target(self):
        self.context['next_origin']='GENERATED_TO_FILL_SCHEMA'
        self.assertEqual(self.check()['checks']['next_utterance_alignment'],'FAIL')

    def test_research_or_detection_rights_do_not_clear_full_scam_contract(self):
        self.context['training_rights']['allowed_tasks']=['detection']
        self.assertEqual(self.check()['checks']['training_usage_rights'],'UNVERIFIED')

    def test_timestamp_extraction_never_skips_recipient_or_uses_midturn(self):
        turns=[{'speaker':'Customer','text':'Cuộc họp.','timestamp_end':2},
            {'speaker':'Agent','text':'Đã nhận lịch.','timestamp_end':5},
            {'speaker':'Customer','text':'Cảm ơn.','timestamp_end':7}]
        b=timestamp_boundary(turns,2);self.assertEqual(b['next_status'],'PASS');self.assertEqual(b['next_index'],1)
        b=timestamp_boundary(turns,3);self.assertEqual(b['next_status'],'UNVERIFIED');self.assertNotIn('next_text',b)
        b=timestamp_boundary(turns,5);self.assertEqual(b['reason'],'NEXT_TURN_IS_NOT_CALLER')
        self.assertNotIn('next_text',b)

    def test_invalid_unordered_after_call_and_missing_boundaries(self):
        turns=[{'speaker':'Customer','text':'Lịch họp.','timestamp_end':2}]
        for ts in [None,float('nan'),True,'2']:
            self.assertEqual(timestamp_boundary(turns,ts)['input_status'],'FAIL')
        self.assertEqual(timestamp_boundary(turns,3)['reason'],'ANNOTATION_AFTER_CALL')
        self.assertEqual(timestamp_boundary(turns,2)['next_status'],'MISSING')
        turns.append({'speaker':'Agent','text':'Đã nhận.','timestamp_end':1})
        self.assertEqual(timestamp_boundary(turns,2)['reason'],'UNORDERED_SOURCE')

    def test_deterministic_temporal_failure_is_not_overridden_by_receipt(self):
        self.context['input_temporal_status']='FAIL';self.context['next_temporal_status']='FAIL'
        self.assertFalse(self.check()['training_eligible'])
        self.assertEqual(self.check()['checks']['temporal_integrity'],'FAIL')
        self.assertNotEqual(self.check()['checks']['next_utterance_alignment'],'PASS')
