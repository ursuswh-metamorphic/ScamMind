import copy
import io
import json
import unittest
import urllib.error
from unittest.mock import Mock
from data_pipeline.adapters.base import record
from data_pipeline.quality.cleaning import assess
from data_pipeline.annotation.agentic.jev_backend import Settings,JevBackend,validate_response
from data_pipeline.annotation.agentic.jev_quality import questions,state,route
from data_pipeline.annotation.agentic.provider import ProviderError


def fixture():
    return record('ICFD','TEST_ONLY','meeting','meeting','meeting','TEST_ONLY','en','Test',
        [{'speaker':'caller','text':'The meeting begins tomorrow.'},{'speaker':'recipient','text':'I have the calendar invitation.'}],
        'NO',None,'prefix','harmless-fixture','train',1)


def response():
    out={}
    for key,q in questions().items():
        if q['type']=='choice':out[key]={'type':'choice','choice':'non_scam','confidence':.8,'probabilities':{'scam':.05,'non_scam':.9,'insufficient_evidence':.05}}
        elif q['type']=='noul':out[key]={'type':'noul','noul':0.0}
        else:out[key]={'type':'score','score':2.0,'confidence':.8,'legend':{str(i):x for i,x in enumerate(q['criteria'])},'probabilities':{'0':0.0,'1':0.0,'2':1.0}}
    return {'model':'jev-1.14.0','answers':out,'usage':{'input_tokens':100,'output_tokens':20}}


class JevCleaning(unittest.TestCase):
    def test_repetition_is_reviewable_without_changing_pressure_or_ids(self):
        r=fixture();block=copy.deepcopy(r['conversation']);r['conversation']=block*3
        for i,t in enumerate(r['conversation']):r['conversation'][i]=dict(t,turn_id=i)
        r['observation_boundary']['turn_count']=len(r['conversation']);before=copy.deepcopy(r)
        result=assess(r);self.assertEqual(result['status'],'REPAIRABLE')
        self.assertIn('REPEATED_BLOCK_REVIEW',result['flags']);self.assertEqual(r,before)
        self.assertFalse(result['repair_performed'])

    def test_logs_and_multiple_sessions_quarantine_without_repair(self):
        r=fixture();r['conversation'][0]['text']='Internal note: task complete. New customer interaction. Initializing call.'
        result=assess(r);self.assertEqual(result['status'],'QUARANTINED')
        self.assertIn('SYSTEM_LOG_CONTAMINATION',result['flags']);self.assertIn('MULTI_SESSION_CONTAMINATION',result['flags'])

    def test_evidence_and_temporal_failures_are_integrity_errors(self):
        r=fixture();r['evidence_turn_ids']=[999];self.assertEqual(assess(r)['status'],'QUARANTINED')
        r=fixture();r['quality_flags']=['ANNOTATION_AFTER_CALL'];self.assertEqual(assess(r)['status'],'QUARANTINED')

    def test_clear_context_is_not_training_approval(self):
        result=assess(fixture());self.assertEqual(result['status'],'CLEAN');self.assertNotIn('training_approved',result)

    def test_no_request_without_enabled_key_and_trial_budget(self):
        transport=Mock();backend=JevBackend(Settings('test-only',enabled=False),transport)
        with self.assertRaises(ProviderError):backend.judge({},questions(),True)
        backend.cfg.enabled=True
        with self.assertRaises(ProviderError):backend.judge({},questions(),False)
        backend.cfg.key=''
        with self.assertRaises(ProviderError):backend.judge({},questions(),True)
        transport.assert_not_called()

    def test_official_request_and_typed_response_with_mock_transport(self):
        transport=Mock(return_value=io.BytesIO(json.dumps(response()).encode()))
        backend=JevBackend(Settings('test-only',enabled=True),transport)
        result=backend.judge({'observation':'A calendar invitation.'},questions(),True)
        request=transport.call_args.args[0];body=json.loads(request.data)
        self.assertEqual(request.full_url,'https://api.typesafe.ai/v1/systemone')
        self.assertEqual(set(body),{'model','state','questions'});self.assertEqual(len(body['questions']),8)
        self.assertEqual(result.model_id,'jev-1.14.0');self.assertEqual(result.usage['input_tokens'],100)
        self.assertNotIn('rationale',result.payload)

    def test_api_errors_are_classified_without_echoing_secrets(self):
        for status,category in [(401,'AUTH_REQUIRED'),(429,'RATE_LIMIT'),(529,'TRANSIENT'),(422,'JEV_HTTP_422')]:
            error=urllib.error.HTTPError('https://api.typesafe.ai',status,'private-response',{'Retry-After':'3'},None)
            backend=JevBackend(Settings('test-only',enabled=True),Mock(side_effect=error))
            with self.assertRaises(ProviderError) as caught:backend.judge({},questions(),True)
            self.assertEqual(caught.exception.category,category);self.assertNotIn('private-response',str(caught.exception))

    def test_invalid_coverage_probability_usage_or_type_is_rejected(self):
        for change in ['missing','type','probability','score','usage']:
            payload=response()
            if change=='missing':payload['answers'].pop('temporal_leakage')
            elif change=='type':payload['answers']['temporal_leakage']['type']='choice'
            elif change=='probability':payload['answers']['unsupported_inference']['noul']=float('nan')
            elif change=='score':payload['answers']['evidence_support']['score']=3
            else:payload['usage']['input_tokens']=-1
            with self.assertRaises(ProviderError):validate_response(payload,questions())

    def test_high_ai_scores_do_not_open_uncalibrated_pass_or_training(self):
        p={'label_assessment':'non_scam','evidence_turn_ids':[0,1],'rationale_proposal':None,'claims':[]}
        result=route(fixture(),p,response()['answers'])
        self.assertEqual(result['decision'],'HUMAN_REVIEW');self.assertFalse(result['training_approved'])

    def test_label_disagreement_contamination_and_round_cap_route_to_human(self):
        p={'label_assessment':'non_scam','evidence_turn_ids':[0,1],'rationale_proposal':None,'claims':[]}
        a=response()['answers'];a['label_correctness']['choice']='insufficient_evidence'
        self.assertEqual(route(fixture(),p,a)['decision'],'HUMAN_REVIEW')
        a=response()['answers'];a['context_contamination']['noul']=.9
        self.assertEqual(route(fixture(),p,a)['decision'],'HUMAN_REVIEW')
        a=response()['answers'];a['rationale_grounding']['score']=0
        self.assertEqual(route(fixture(),p,a)['decision'],'REFINE')
        self.assertEqual(route(fixture(),p,a,refinement_round=2)['decision'],'HUMAN_REVIEW')
        with self.assertRaises(ValueError):route(fixture(),p,a,refinement_round=3)

    def test_judge_state_does_not_include_source_answers_future_or_target(self):
        r=fixture();r['rationale']='SOURCE_REFERENCE_SENTINEL';r['metadata']['_future_text']='FUTURE_SENTINEL'
        r['metadata']['next_utterance']='TARGET_SENTINEL'
        p={'label_assessment':'non_scam','evidence_turn_ids':[0,1],'rationale_proposal':None,'claims':[]}
        encoded=json.dumps(state(r,p))
        for token in ['SOURCE_REFERENCE_SENTINEL','FUTURE_SENTINEL','TARGET_SENTINEL']:self.assertNotIn(token,encoded)

    def test_refinement_round_limit_prevents_any_provider_call(self):
        from data_pipeline.annotation.agentic.refinement import refine
        provider=Mock()
        for number in [0,3]:
            with self.assertRaises(ValueError):refine(None,'','','',{},provider,{}, {},{},number)
        provider.infer.assert_not_called()

    def test_refinement_checkpoint_reuses_saved_validated_result(self):
        import tempfile
        from pathlib import Path
        from data_pipeline.config import ROOT
        from data_pipeline.annotation.agentic.config import load
        from data_pipeline.annotation.agentic.checkpoint import Store
        from data_pipeline.annotation.agentic.fixture_backend import FixtureBackend
        from data_pipeline.annotation.agentic.fixtures import records
        from data_pipeline.annotation.agentic.refinement import refine
        parent=ROOT/'data_pipeline/private/tests';parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as folder:
            cfg=load();r=records()[0];store=Store(Path(folder)/'state.sqlite')
            store.initialize('test',{},[[r]]);bid,rows=store.claim('test','owner',600)
            provider=FixtureBackend()
            one=refine(store,'test',bid,'owner',cfg,provider,r,{}, {},1)
            two=refine(store,'test',bid,'owner',cfg,provider,r,{}, {},1)
            self.assertEqual(one,two);self.assertEqual(provider.calls,1)

    def test_human_metrics_use_explicit_denominators_and_no_empty_success(self):
        from data_pipeline.scripts.measure_human_quality import confusion
        self.assertIsNone(confusion([],[])['recall'])
        actual=confusion([True,True,False,False],[True,False,True,False])
        self.assertEqual(actual['recall'],.5);self.assertEqual(actual['precision'],.5)
        self.assertEqual(actual['false_acceptance_among_accepted'],.5)
