import copy
import unittest
from data_pipeline.annotation.agentic.fixtures import records
from data_pipeline.scripts.benchmark_annotation_throughput import assess_pool, context_key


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
