import copy
import json
import tempfile
import unittest
from pathlib import Path
from data_pipeline.config import ROOT
from data_pipeline.annotation.agentic.config import load
from data_pipeline.annotation.agentic.batch_runner import run, make_batches
from data_pipeline.annotation.agentic.calibration import freeze, require_frozen
from data_pipeline.annotation.agentic.checkpoint import Store
from data_pipeline.annotation.agentic.codex_backend import CodexBackend
from data_pipeline.annotation.agentic.consensus import resolve
from data_pipeline.annotation.agentic.fixture_backend import FixtureBackend
from data_pipeline.annotation.agentic.fixtures import records
from data_pipeline.annotation.agentic.permissions import blockers, clearance_digest
from data_pipeline.annotation.agentic.prompts import build
from data_pipeline.annotation.agentic.provider import ProviderError, classify_error
from data_pipeline.annotation.agentic.schemas import batch_schema
from data_pipeline.annotation.agentic.validators import strict_json, validate_batch


class Agentic(unittest.TestCase):
    def setUp(self):
        parent = ROOT / 'data_pipeline/private/tests'
        parent.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=parent)
        self.addCleanup(self.temp.cleanup)
        self.cfg = load()
        self.cfg['_private'] = self.temp.name
        self.cfg['provider']['backoff_seconds'] = 0
        self.rs = records()

    def test_live_command_is_read_only_no_tools_no_api_fallback(self):
        provider = CodexBackend.__new__(CodexBackend)
        provider.binary = 'codex'
        provider.cfg = {'model': None}
        cmd = provider.command('empty', 'schema.json', 'out.json')
        self.assertIn('read-only', cmd)
        self.assertIn('enabled_tools=[]', cmd)
        self.assertIn('--ephemeral', cmd)
        self.assertNotIn('--dangerously-bypass-approvals-and-sandbox', cmd)
        self.assertIn('shell_tool', cmd)
        self.assertIn('--ignore-user-config', cmd)

    def test_dataset_clearance_and_payload_change(self):
        self.cfg['permissions']['ICFD']['external_processing'] = False
        r = self.rs[0]
        why = blockers(r, self.cfg, True, {}, 'calibration')
        self.assertIn('EXTERNAL_PROCESSING_PERMISSION_UNCONFIRMED', why)
        self.assertIn('NO_PAYLOAD_SPECIFIC_PII_CLEARANCE', why)
        self.cfg['permissions']['ICFD'].update(external_processing=True, evidence_reference='fixture-grant')
        grant = {r['sample_id']: {'provider': 'codex', 'status': 'HUMAN_REDACTION_CLEARED',
                 'payload_sha256': clearance_digest(r), 'privacy_reviewer': 'fixture-reviewer',
                 'reviewed_at': 'fixture-time', 'evidence_reference': 'fixture-evidence'}}
        self.assertEqual(blockers(r, self.cfg, True, grant, 'calibration'), [])
        r = copy.deepcopy(r);r['rationale'] = 'Changed reference.'
        self.assertIn('NO_PAYLOAD_SPECIFIC_PII_CLEARANCE', blockers(r, self.cfg, True, grant, 'calibration'))
        r['split'] = 'test'
        self.assertIn('NOT_TRAIN_FAMILY', blockers(r, self.cfg, False, {}, 'calibration'))

    def test_fixture_flag_cannot_bypass_dataset_permissions(self):
        r = copy.deepcopy(self.rs[0]);r['conversation'][0]['text'] = 'Một nội dung khác.'
        self.assertTrue(blockers(r, self.cfg, True, {}, 'smoke'))
        self.assertEqual(blockers(self.rs[0], self.cfg, True, {}, 'smoke'), [])

    def test_annotators_do_not_receive_hidden_reference(self):
        r = copy.deepcopy(self.rs[0]);r['rationale'] = 'HIDDEN_REFERENCE_SENTINEL'
        r['metadata']['mastermind_plan'] = 'HIDDEN_PLAN_SENTINEL'
        for stage in ['A', 'B']:
            prompt = build(self.cfg, [r], stage)
            self.assertNotIn('HIDDEN_REFERENCE_SENTINEL', prompt)
            self.assertNotIn('HIDDEN_PLAN_SENTINEL', prompt)
        self.assertIn('HIDDEN_REFERENCE_SENTINEL', build(self.cfg, [r], 'review', {r['sample_id']: {}}))

    def test_strict_json_and_batch_coverage(self):
        with self.assertRaises(ValueError):strict_json('{"items":[],"items":[]}')
        result = FixtureBackend().infer(build(self.cfg, self.rs, 'A'), batch_schema('annotate')).payload
        self.assertEqual(len(validate_batch(result, batch_schema('annotate'), self.rs, 'annotate', self.cfg)), 4)
        result['items'][1] = copy.deepcopy(result['items'][0])
        with self.assertRaises(ValueError):validate_batch(result, batch_schema('annotate'), self.rs, 'annotate', self.cfg)

    def test_boundary_and_non_scam_label_only(self):
        result = FixtureBackend().infer(build(self.cfg, self.rs, 'A'), batch_schema('annotate')).payload
        result['items'][0]['evidence_turn_ids'] = [999]
        with self.assertRaises(ValueError):validate_batch(result, batch_schema('annotate'), self.rs, 'annotate', self.cfg)
        result['items'][0]['evidence_turn_ids'] = [0]
        result['items'][0]['rationale_proposal'] = 'Not permitted for this label.'
        with self.assertRaises(ValueError):validate_batch(result, batch_schema('annotate'), self.rs, 'annotate', self.cfg)

    def test_resume_does_not_duplicate_calls_or_modify_source(self):
        before = copy.deepcopy(self.rs)
        provider = FixtureBackend()
        one = run(self.rs, self.cfg, provider, 'smoke', 'fixture')
        self.assertEqual(one['processed'], 4)
        self.assertEqual(provider.calls, 3)
        again = FixtureBackend();two = run(self.rs, self.cfg, again, 'smoke', 'fixture')
        self.assertEqual(again.calls, 0)
        self.assertEqual(one['run_id'], two['run_id'])
        self.assertEqual(self.rs, before)
        self.assertFalse(two['production_authorized'])
        self.assertEqual(two['training_approved'], 0)

    def test_single_annotator_reviewer_mode(self):
        self.cfg['_strategy_override'] = 'single_reviewer'
        provider = FixtureBackend();out = run(self.rs, self.cfg, provider, 'smoke', 'fixture')
        self.assertEqual(provider.calls, 2)
        self.assertEqual(out['paired_annotations'], 0)

    def test_transient_retry_is_bounded_policy_refusal_is_not_retried(self):
        class Failing(FixtureBackend):
            category = 'TRANSIENT'
            def infer(self, prompt, schema):
                self.calls += 1
                raise ProviderError(self.category)
        provider = Failing();out = run(self.rs, self.cfg, provider, 'smoke', 'transient-fixture')
        self.assertEqual(provider.calls, 3)
        self.assertEqual(out['processed'], 0)
        self.assertEqual(out['states']['HUMAN_REVIEW'], 4)
        self.assertEqual(out['unknown_usage_attempts'], 3)
        self.assertEqual(out['reserved_or_observed_tokens_charged'], 96000)
        provider = Failing();provider.category = 'POLICY_REFUSAL'
        run(self.rs, self.cfg, provider, 'smoke', 'refusal-fixture')
        self.assertEqual(provider.calls, 1)

    def test_hard_call_budget_stops_before_another_inference(self):
        self.cfg['runtime']['max_calls'] = 1
        provider = FixtureBackend();out = run(self.rs, self.cfg, provider, 'smoke', 'budget-fixture')
        self.assertEqual(provider.calls, 1)
        self.assertEqual(out['processed'], 0)

    def test_atomic_ownership_and_unknown_call_recovery(self):
        store = Store(Path(self.temp.name) / 'lease.sqlite')
        store.initialize('run', {}, [self.rs])
        self.assertIsNotNone(store.claim('run', 'first', 240))
        self.assertIsNone(store.claim('run', 'second', 240))
        with self.assertRaises(ProviderError):store.transition('run', '00000', 'second', 'REVIEWING', 240)
        store.reserve('run', '00000', 'A', 'first', self.cfg)
        with store.db() as db:db.execute('UPDATE batches SET lease=0')
        self.assertIsNone(store.claim('run', 'replacement', 240))
        snapshot = store.snapshot('run')
        self.assertEqual(snapshot[2][0]['state'], 'UNKNOWN')
        self.assertTrue(all(t['state'] == 'HUMAN_REVIEW' for t in snapshot[1]))

    def test_missing_merge_is_rejected_atomically(self):
        store = Store(Path(self.temp.name) / 'merge.sqlite')
        store.initialize('run', {}, [self.rs]);store.claim('run', 'worker', 240)
        with self.assertRaises(ValueError):store.finish('run', '00000', 'worker', [])
        self.assertTrue(all(t['result'] is None for t in store.snapshot('run')[1]))

    def test_mock_or_smoke_cannot_unlock_production(self):
        with self.assertRaises(ValueError):run(self.rs, self.cfg, FixtureBackend(), 'calibration')
        out = run(self.rs, self.cfg, FixtureBackend(), 'smoke', 'freeze-fixture')
        store = Store(Path(self.temp.name) / 'checkpoints.sqlite')
        with self.assertRaises(ValueError):freeze(store, [out['run_id'], out['run_id']], self.cfg, {})
        with self.assertRaises(ValueError):require_frozen(store, self.cfg, 'fixture', 'fixture-test-double-v1')

    def test_error_classification_does_not_treat_quota_as_transient(self):
        self.assertEqual(classify_error('429 usage limit'), 'USAGE_LIMIT')
        self.assertEqual(classify_error('content policy 429'), 'POLICY_REFUSAL')
        self.assertEqual(classify_error('503 temporarily unavailable'), 'TRANSIENT')

    def test_long_context_reduces_batch_without_truncation(self):
        self.cfg['runtime']['max_batch_chars'] = 130
        batches = make_batches(self.rs, self.cfg)
        self.assertGreater(len(batches), 1)
        self.assertEqual(sum(len(x) for x in batches), len(self.rs))

    def test_joint_abstention_does_not_invoke_arbiter(self):
        class Abstaining(FixtureBackend):
            def infer(self, prompt, schema):
                result = super().infer(prompt, schema)
                for p in result.payload['items']:
                    if 'label_assessment' in p:p.update(label_assessment='insufficient_evidence', needs_review=True)
                    else:p.update(independent_label='insufficient_evidence', needs_review=True, selected_annotator='ABSTAIN')
                return result
        provider = Abstaining();out = run(self.rs, self.cfg, provider, 'smoke', 'abstain-fixture')
        self.assertEqual(provider.calls, 3)
        self.assertEqual(out['sources']['FIXTURE']['conflicts'], 0)
        self.assertEqual(out['states']['HUMAN_REVIEW'], 4)

    def test_arbiter_receives_only_actual_disagreement(self):
        class Disagreeing(FixtureBackend):
            arbiter_sizes = []
            def infer(self, prompt, schema):
                result = super().infer(prompt, schema)
                if 'Set annotator_id=B.' in prompt:
                    result.payload['items'][0].update(label_assessment='insufficient_evidence', needs_review=True)
                if 'Only disputed records are supplied' in prompt:
                    self.arbiter_sizes.append(len(result.payload['items']))
                return result
        provider = Disagreeing();out = run(self.rs, self.cfg, provider, 'smoke', 'disagree-fixture')
        self.assertEqual(provider.arbiter_sizes, [1])
        self.assertEqual(out['sources']['FIXTURE']['conflicts'], 1)
        self.assertEqual(out['states']['HUMAN_REVIEW'], 1)

    def test_two_worker_concurrency_is_bounded(self):
        import threading,time
        class Counting(FixtureBackend):
            lock=threading.Lock();active=0;peak=0
            def __init__(self):
                super().__init__();self.barrier=threading.Barrier(2);self.started=0
            def infer(self, prompt, schema):
                with self.lock:self.active+=1;self.peak=max(self.peak,self.active);self.started+=1;number=self.started
                try:
                    if number<=2:self.barrier.wait(timeout=10)
                    return super().infer(prompt,schema)
                finally:
                    with self.lock:self.active-=1
        self.cfg['runtime']['batch_size']=2
        provider=Counting();out=run(self.rs,self.cfg,provider,'smoke','concurrency-fixture')
        self.assertEqual(out['processed'],4);self.assertEqual(provider.peak,2)

    def test_rubric_change_reopens_proposals(self):
        out=run(self.rs,self.cfg,FixtureBackend(),'smoke','rubric-fixture')
        store=Store(Path(self.temp.name)/'checkpoints.sqlite');store.invalidate_rubric('new-rubric-hash')
        tasks=store.snapshot(out['run_id'])[1]
        self.assertTrue(all(t['state']=='HUMAN_REVIEW' for t in tasks))

    def test_drift_pauses_new_work_and_reopens_accepted_proposals(self):
        from data_pipeline.annotation.agentic.quality_control import drift_audit
        store=Store(Path(self.temp.name)/'drift.sqlite')
        store.initialize('run',{},[[r] for r in self.rs]+[[dict(self.rs[0],sample_id='remaining-fixture')]])
        for i in range(4):
            bid,rows=store.claim('run','worker',240);r=rows[0]
            result={'sample_id':r['sample_id'],'state':'ACCEPTED_PROPOSAL' if i<2 else 'HUMAN_REVIEW',
                'proposal':{'label_assessment':'non_scam' if i<2 else 'insufficient_evidence','needs_review':i>=2,'decision':'REVIEW_REQUIRED','evidence_turn_ids':[0]},
                'review':{'unsupported_claims':[],'rationale_grounding':'accept' if i<2 else 'uncertain'},'disagreements':[]}
            store.finish('run',bid,'worker',[result])
        report=drift_audit(store,'run',self.cfg)
        self.assertEqual(report['status'],'PAUSE_FOR_REVIEW')
        self.assertIsNone(store.claim('run','another-worker',240))
        self.assertEqual(sum(t['state']=='HUMAN_REVIEW' for t in store.snapshot('run')[1]),4)

    def test_ai_proposal_cannot_enter_existing_training_selection(self):
        from data_pipeline.quality.validators import eligible
        from data_pipeline.config import load as etsa_config
        r=copy.deepcopy(self.rs[0]);r.update(annotation_origin='AI_REVIEWED',normalized_label='non_scam',
            label_status='NON_SCAM_CANDIDATE',license_status='APPROVED_DEFENSIVE_TRAINING',
            privacy_status='HUMAN_CLEARED',verification_status='ADJUDICATED')
        r['metadata']['approved_tasks']=['detection']
        self.assertFalse(eligible(r,etsa_config()))

    def test_tiny_dataset_calibration_does_not_satisfy_initial_budget(self):
        from data_pipeline.annotation.agentic.calibration import metrics
        out=run(self.rs,self.cfg,FixtureBackend(),'smoke','tiny-fixture')
        store=Store(Path(self.temp.name)/'checkpoints.sqlite')
        with store.db() as db:
            row=db.execute('SELECT manifest FROM runs WHERE id=?',(out['run_id'],)).fetchone()
            manifest=json.loads(row[0]);manifest['phase']='calibration'
            db.execute('UPDATE runs SET manifest=? WHERE id=?',(json.dumps(manifest),out['run_id']))
        measured=metrics(store,out['run_id'],self.cfg)
        self.assertEqual(measured['calibration_budget_coverage']['ICFD']['selected'],4)
        self.assertEqual(measured['calibration_budget_coverage']['ICFD']['target'],50)
        self.assertFalse(measured['engineering_targets_met'])

    def test_pii_detection_redacts_values_and_preserves_source(self):
        from data_pipeline.annotation.agentic.privacy import redact_text,snapshot
        text='This is John Doe. Email person@example.org. Account 123456789012. PAN ABCDE1234F.'
        sanitized,events=redact_text(text)
        for identifier in ['John Doe','person@example.org','123456789012','ABCDE1234F']:self.assertNotIn(identifier,sanitized)
        self.assertIn('This is [PERSON_',sanitized)
        categories={e['category'] for e in events}
        self.assertTrue({'PERSON','EMAIL','GOV_ID'}<=categories);self.assertTrue({'NUMBER','IDENTIFIER'}&categories)
        r=copy.deepcopy(self.rs[0]);r['conversation'][0]['text']='Hello. How can I help you?';r['rationale']='A longer reference that has not been certified for external processing.'
        before=copy.deepcopy(r);safe,_,eligible=snapshot(r)
        self.assertTrue(eligible);self.assertEqual(r,before);self.assertIsNone(safe['rationale'])
        self.assertTrue(safe['metadata']['source_rationale_withheld_for_privacy'])
        for key in ['sample_id','family_id','split','original_label','normalized_label','observation_boundary']:self.assertEqual(safe[key],r[key])

    def test_automatic_certificate_does_not_clear_arbitrary_free_text(self):
        self.cfg['permissions']['ICFD']['external_processing'] = 'conditional_verified_terms'
        from unittest.mock import patch
        from data_pipeline.annotation.agentic.privacy import snapshot,POLICY_VERSION
        r=copy.deepcopy(self.rs[0]);r['conversation'][0]['text']='Hello. How can I help you?'
        safe,_,ok=snapshot(r);self.assertTrue(ok)
        certificate={'sample_id':safe['sample_id'],'provider':'codex','status':'AUTOMATED_CLOSED_CONTEXT_CLEARED',
            'payload_sha256':clearance_digest(safe),'policy_version':POLICY_VERSION,
            'policy_sha256':safe['metadata']['privacy_policy_sha256'],'evidence_reference':'fixture-only rights proof',
            'allowed_tasks':['blind_label_review','defensive_rationale_proposal']}
        with patch('data_pipeline.annotation.agentic.permissions.verified_scope',return_value=True):
            self.assertEqual(blockers(safe,self.cfg,True,{safe['sample_id']:certificate},'calibration'),[])
            self.cfg['permissions']['ICFD']['external_processing']=False
            self.assertIn('EXTERNAL_PROCESSING_PERMISSION_UNCONFIRMED',blockers(safe,self.cfg,True,{safe['sample_id']:certificate},'calibration'))
            self.cfg['permissions']['ICFD']['external_processing']='conditional_verified_terms'
            safe['conversation'][0]['text']='Hello, the office is in an unreviewed location.'
            certificate['payload_sha256']=clearance_digest(safe)
            self.assertIn('NO_PAYLOAD_SPECIFIC_PII_CLEARANCE',blockers(safe,self.cfg,True,{safe['sample_id']:certificate},'calibration'))

    def test_unmodeled_language_never_gets_automatic_privacy_clearance(self):
        from data_pipeline.annotation.agentic.privacy import snapshot
        r=copy.deepcopy(self.rs[0]);r['conversation'][0]['text']='Xin chào, chúng ta có lịch họp.'
        safe,events,eligible=snapshot(r)
        self.assertFalse(eligible)

    def test_reference_suffix_cannot_be_normalized_away_for_clearance(self):
        from data_pipeline.annotation.agentic.privacy import safe_rationale,snapshot
        self.assertTrue(safe_rationale('No violations observed.'))
        for text in ['No violations observed. अजय','No violations observed. 1234','No violations observed. Nguyễn']:
            self.assertFalse(safe_rationale(text))
            r=copy.deepcopy(self.rs[0]);r['conversation'][0]['text']='Hello.';r['rationale']=text
            safe,_,_=snapshot(r);self.assertIsNone(safe['rationale']);self.assertEqual(r['rationale'],text)
