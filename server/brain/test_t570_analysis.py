import copy
import unittest

from .t570_analysis import summarize, distribution


class PairAnalysisTests(unittest.TestCase):
    def fixture(self):
        pairs=[];results=[];reviews={}
        for i in range(30):
            pairs.append(dict(pair=i,case_id=str(i),suite='guidance' if i<20 else 'limits',
                              mode='silence' if 10<=i<20 else 'key'))
            reviews[str(i)]=dict(setup_same=True,history_same=True,revision_provenance=True)
            for arm in ('A','B'):
                results.append(dict(pair=i,arm=arm,stt='Câu hỏi mẫu',model='fixture',seg_status=['played'],
                    timing=dict(turn_final_ms=1000,llm_first_text_ms=1100,
                                first_sentence_ready_ms=1400 if arm=='A' else 1300,tts_first_byte_ms=1500)))
        return dict(plan=dict(pairs=pairs),results=results),reviews

    def test_quantiles_and_paired_gate_exploratory_only(self):
        report,review=self.fixture()
        result=summarize(report,pair_review=review)
        self.assertTrue(result['latency_gate'])
        self.assertEqual(result['groups']['all/key']['eligible'],20)
        self.assertEqual(result['groups']['guidance/silence']['expected'],10)
        self.assertEqual(result['quality_gate'],'UNASSESSED')
        self.assertEqual(distribution(list(range(1,11)))['p90'],9)
        self.assertEqual(distribution(list(range(1,21)))['p90'],18)

    def test_missing_error_and_changed_transcript_not_removed_from_denominator(self):
        report,review=self.fixture()
        report['results'][0]['error']='header_timeout'
        report['results'][3]['stt']='khác'
        report['results'].pop(5)
        result=summarize(report,pair_review=review)
        group=result['groups']['guidance/key']
        self.assertEqual(group['eligible'],7)
        self.assertEqual(group['A']['within_3500_ms']['denominator'],10)
        self.assertEqual(group['A']['within_3500_ms']['rate'],.7)
        self.assertIsNone(result['latency_gate'])
        self.assertEqual([p['excluded_reason'] for p in result['pairs'][:3]],
                         ['delivery_error','transcript_mismatch_or_missing','missing_arm'])

    def test_no_review_no_fabricated_metrics(self):
        report,_=self.fixture()
        result=summarize(report)
        self.assertIsNone(result['groups']['all/key']['paired_B_minus_A_ms']['p50'])
        self.assertIsNone(result['latency_gate'])

    def test_p90_regression_in_silence_blocks_even_if_enter_median_passes(self):
        report,review=self.fixture()
        for row in report['results']:
            if 10<=row['pair']<20 and row['arm']=='B': row['timing']['tts_first_byte_ms']=1501
        result=summarize(report,pair_review=review)
        self.assertFalse(result['latency_gate'])
        self.assertEqual(result['groups']['all/key']['paired_B_minus_A_ms']['p50'],-100)

    def test_duplicate_and_nonfinite_never_count_as_good(self):
        report,review=self.fixture()
        report['results'].append(copy.deepcopy(report['results'][0]))
        with self.assertRaisesRegex(ValueError,'duplicate'): summarize(report,pair_review=review)
        report['results'].pop()
        report['results'][0]['timing']['tts_first_byte_ms']=float('nan')
        result=summarize(report,pair_review=review)
        self.assertEqual(result['pairs'][0]['excluded_reason'],'missing_timing')
        self.assertIsNone(result['latency_gate'])

    def test_analysis_cli_without_review_keeps_gate_null(self):
        import contextlib
        import io
        import json
        from pathlib import Path
        import tempfile
        from unittest.mock import patch
        from .runner_t570 import main
        report,_=self.fixture()
        with tempfile.TemporaryDirectory(dir=Path(__file__).parent) as tmp:
            path=Path(tmp)/'fixture.json'
            path.write_text(json.dumps(report))
            output=io.StringIO()
            with patch('sys.argv',['runner_t570','--analyze',str(path)]), \
                 patch('socket.socket',side_effect=AssertionError('network forbidden')), \
                 contextlib.redirect_stdout(output):
                main()
            result=json.loads(output.getvalue())
            self.assertIsNone(result['latency_gate'])
            self.assertEqual(result['quality_gate'],'UNASSESSED')
