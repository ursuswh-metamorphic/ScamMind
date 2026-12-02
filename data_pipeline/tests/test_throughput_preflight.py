import copy
import unittest
from data_pipeline.annotation.agentic.fixtures import records
from data_pipeline.scripts.benchmark_annotation_throughput import assess_pool, context_key
from data_pipeline.scripts.benchmark_annotation_throughput import prompt, expand
from data_pipeline.annotation.agentic.config import load
from data_pipeline.annotation.agentic.permissions import blockers, clearance_digest


class ThroughputPreflight(unittest.TestCase):
    def test_dedup_does_not_count_ids_labels_or_timestamps_as_content(self):
        a, b = records()[:2]
        a['conversation'][0]['text'] = 'Hello?'
        b['conversation'] = copy.deepcopy(a['conversation'])
        b['conversation'][0]['text'] = '  HELLO?  '
        b['original_label'] = 'YES'
        b['observation_boundary']['timestamp'] = 99
        summary, unique, _ = assess_pool([a, b])
        self.assertEqual(len(unique), 1)
        self.assertEqual(summary['duplicate_records_removed'], 1)
        self.assertFalse(summary['data_gate_passed'])

    def test_many_greeting_ids_cannot_satisfy_representative_gate(self):
        a = records()[0]
        a['conversation'][0]['text'] = 'Hello?'
        rows = [dict(copy.deepcopy(a), sample_id='fixture-'+str(i)) for i in range(200)]
        summary, unique, _ = assess_pool(rows)
        self.assertEqual(summary['unique_non_greeting_candidates'], 0)
        self.assertEqual(summary['shortfall'], 200)
        self.assertFalse(summary['data_gate_passed'])

    def test_speaker_role_is_preserved_in_dedup_key(self):
        a = records()[0]
        b = copy.deepcopy(a)
        b['conversation'][0]['speaker'] = 'recipient'
        self.assertNotEqual(context_key(a), context_key(b))

    def test_local_selection_does_not_require_redaction_manifest_or_closed_grammar(self):
        cfg=load();r=copy.deepcopy(records()[0])
        r['conversation'][0]['text']='Contact a named service at synthetic@example.org about this existing appointment.'
        self.assertEqual(blockers(r,cfg,False,{},'benchmark'),[])

    def test_synthetic_egress_requires_source_binding_and_real_pii_stays_local(self):
        from unittest.mock import patch
        cfg=load();r=copy.deepcopy(records()[0])
        cfg['_synthetic_release']={'verified':True,'revision':r['source_revision']}
        cfg['_synthetic_payloads']={r['sample_id']:clearance_digest(r)}
        with patch('data_pipeline.annotation.agentic.permissions.verified_scope',return_value=True):
            self.assertEqual(blockers(r,cfg,True,{},'benchmark'),[])
            r['conversation'][0]['text']='Different release observation'
            self.assertIn('SYNTHETIC_SOURCE_PAYLOAD_MISMATCH',blockers(r,cfg,True,{},'benchmark'))
            cfg['_synthetic_payloads'][r['sample_id']]=clearance_digest(r)
            r['metadata']['contains_real_pii']=True
            self.assertIn('REAL_PERSONAL_DATA_LOCAL_ONLY',blockers(r,cfg,True,{},'benchmark'))
            self.assertEqual(blockers(r,cfg,False,{},'benchmark'),[])

    def test_benchmark_prompt_is_blind_and_preserves_full_context(self):
        cfg=load();r=copy.deepcopy(records()[0])
        r['rationale']='SOURCE_REFERENCE_SENTINEL';r['original_label']='SOURCE_LABEL_SENTINEL'
        r['metadata']['_future_text']='FUTURE_SENTINEL'
        text=prompt(cfg,[r])
        for sentinel in ['SOURCE_REFERENCE_SENTINEL','SOURCE_LABEL_SENTINEL','FUTURE_SENTINEL']:
            self.assertNotIn(sentinel,text)
        for t in r['conversation']:self.assertIn(t['text'],text)

    def test_compact_response_cannot_escape_observation_boundary(self):
        cfg=load();r=records()[0]
        item={'i':0,'label':'insufficient_evidence','evidence':[999], 'rationale':None,'needs_review':True}
        with self.assertRaises(ValueError):expand({'items':[item]},[r],cfg,'test-model')
        item['evidence']=[0]
        self.assertEqual(len(expand({'items':[item]},[r],cfg,'test-model')),1)
        with self.assertRaises(ValueError):expand({'items':[item,item]},[r],cfg,'test-model')

    def test_expired_deadline_never_dispatches_a_cli(self):
        import time
        from unittest.mock import patch
        from data_pipeline.annotation.agentic.codex_backend import CodexBackend
        from data_pipeline.annotation.agentic.provider import ProviderError
        provider=CodexBackend.__new__(CodexBackend);provider.cfg={'timeout_seconds':240}
        with patch('subprocess.Popen') as proc:
            with self.assertRaises(ProviderError) as error:provider.infer('unsubmitted',{},deadline=time.monotonic()-1)
            self.assertEqual(error.exception.category,'DEADLINE_BEFORE_DISPATCH');proc.assert_not_called()

    def test_deadline_kills_cli_and_preserves_any_observed_usage(self):
        import subprocess,time
        from unittest.mock import patch,MagicMock
        from data_pipeline.annotation.agentic.codex_backend import CodexBackend
        from data_pipeline.annotation.agentic.provider import ProviderError
        provider=CodexBackend.__new__(CodexBackend)
        provider.cfg={'timeout_seconds':240,'model':None};provider.binary='codex'
        proc=MagicMock()
        proc.communicate.side_effect=[subprocess.TimeoutExpired('codex',0.1),
            (b'{"type":"turn.completed","usage":{"input_tokens":7,"output_tokens":3}}\n',b'')]
        with patch('subprocess.Popen',return_value=proc):
            with self.assertRaises(ProviderError) as error:provider.infer('fixture',{},deadline=time.monotonic()+1)
            self.assertEqual(error.exception.usage,{'input_tokens':7,'output_tokens':3})
            proc.kill.assert_called_once()
