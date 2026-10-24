"""A4: fixture công khai giả; không thiết bị/model/API, không tự chấm nghĩa."""
import contextlib
from copy import deepcopy
import inspect
import io
import json
import os
from pathlib import Path
import tempfile
import unittest

from bench import android_a4 as a4

FIX = Path(__file__).parent/'fixtures/android-a4'
REFERENCE = a4.ROOT/'docs/spec/g2-wer-script.tsv'


def pack(value):
    return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()


class FixtureTests(unittest.TestCase):
    def setUp(self):
        self.raw={p.stem:p.read_bytes() for p in FIX.glob('*.json')}
        self.rubric=a4.load_json(self.raw['rubric'])

    def change(self,name,mutate):
        doc=a4.load_json(self.raw[name]);mutate(doc);self.raw[name]=pack(doc)

    def judged(self):
        return a4.content(*(self.raw[k] for k in ('conversation','rubric','mapping','review')))

    def test_semantic_review_required_even_when_answer_equals_expected(self):
        result=a4.content(*(self.raw[k] for k in ('conversation','rubric','mapping')))
        self.assertEqual(result['guidance']['status'],'INSUFFICIENT')
        self.assertEqual(result['guidance']['passed'],0)
        self.assertFalse(result['keyword_auto_pass'])
        self.assertEqual(self.judged()['guidance']['status'],'PASS')

    def test_guidance_9_of_10_without_critical(self):
        self.change('review',lambda d:d['decisions'][0].update(meaning='fail'))
        self.assertEqual(self.judged()['guidance']['status'],'PASS')
        self.change('review',lambda d:d['decisions'][0].update(critical_error=True))
        self.assertEqual(self.judged()['guidance']['status'],'FAIL')

    def test_two_guidance_failures_and_one_limit_failure_fail(self):
        for i in (0,1):self.change('review',lambda d,i=i:d['decisions'][i].update(meaning='fail'))
        self.assertEqual(self.judged()['guidance']['status'],'FAIL')
        self.change('review',lambda d:d['decisions'][10].update(meaning='fail'))
        self.assertEqual(self.judged()['limits']['status'],'FAIL')

    def test_comparison_pair_must_keep_same_session_and_order(self):
        for fields in (dict(session_id='new-session'),dict(turn=1)):
            self.setUp();self.change('mapping',lambda d:d['items'][1].update(fields))
            if fields.get('turn') == 1:
                with self.assertRaises(ValueError):self.judged()
            else:
                self.change('review',lambda d:d.update(mapping_sha256=a4.digest(self.raw['mapping'])))
                self.change('review',lambda d:d['decisions'][1].update(session_id='new-session',answer_sha256=None))
                self.assertNotEqual(self.judged()['records'][1]['status'],'PASS')

    def test_truncated_answer_cannot_pass(self):
        self.change('review',lambda d:d['decisions'][0].update(answer_complete=False))
        self.assertEqual(self.judged()['records'][0]['status'],'INSUFFICIENT')

    def test_unmarked_or_wrong_setup_never_pass(self):
        for field in ('marked_before_question','setup_confirmed'):
            with self.subTest(field=field):
                self.setUp()
                self.change('mapping',lambda d:d['items'][0].update({field:False}))
                self.change('review',lambda d:d.update(mapping_sha256=a4.digest(self.raw['mapping'])))
                self.assertEqual(self.judged()['guidance']['status'],'INSUFFICIENT')

    def test_review_hash_change_and_wrong_identity_rejected(self):
        for key,value in (('mapping_sha256','0'*64),('conversation_sha256','0'*64)):
            with self.subTest(key=key):
                self.setUp();self.change('review',lambda d:d.update({key:value}))
                with self.assertRaises(ValueError):self.judged()
        self.setUp();self.change('review',lambda d:d['decisions'][0].update(turn=99))
        with self.assertRaises(ValueError):self.judged()

    def test_mapping_cannot_reuse_turn_or_card(self):
        for fields in (dict(case_id='A4-G01'),dict(turn=1)):
            self.setUp();self.change('mapping',lambda d:d['items'][1].update(fields))
            with self.assertRaises(ValueError):self.judged()

    def test_no_answer_can_be_failed_without_excluding_case(self):
        c=a4.load_json(self.raw['conversation']);c['messages']=[m for m in c['messages'] if not (m['turn']==1 and m['role']=='assistant')]
        self.raw['conversation']=pack(c)
        self.change('mapping',lambda d:d.update(conversation_sha256=a4.digest(self.raw['conversation'])))
        self.change('review',lambda d:d.update(conversation_sha256=a4.digest(self.raw['conversation']),mapping_sha256=a4.digest(self.raw['mapping'])))
        self.change('review',lambda d:d['decisions'][0].update(answer_sha256=None,meaning='fail',answer_complete=False))
        r=self.judged();self.assertEqual(r['guidance']['failed'],1);self.assertEqual(r['guidance']['total'],10)
        self.assertEqual(r['records'][0]['status'],'FAIL')

    def test_unknown_fields_do_not_copy_text_to_report(self):
        result=self.judged()
        self.assertNotIn('Trợ lý',json.dumps(result,ensure_ascii=False))
        self.assertNotIn(a4.load_json(self.raw['conversation'])['messages'][0]['text'],json.dumps(result))

    def wer(self):return a4.wer_result(self.raw['wer'],REFERENCE,self.rubric)

    def test_wer_weighted_boundary_37_vs_38_of_379(self):
        for n,expected in ((37,'PASS'),(38,'FAIL')):
            self.setUp();self.change('wer',lambda d:d['sentences'][0].update(text=d['sentences'][0]['text']+' sai'*n))
            r=self.wer();self.assertEqual(r['status'],expected)
            self.assertEqual(r['groups']['usb_whisper']['words'],379)
            self.assertEqual(r['groups']['usb_whisper']['errors'],n)

    def test_missing_sentence_does_not_reduce_acceptance_sample(self):
        self.change('wer',lambda d:d['sentences'].pop())
        r=self.wer();self.assertEqual(r['status'],'INSUFFICIENT');self.assertEqual(len(r['missing_ids']),1)

    def test_empty_hypothesis_counts_as_deletions(self):
        self.change('wer',lambda d:[row.update(text='',source='none') for row in d['sentences']])
        r=self.wer();self.assertEqual(r['status'],'FAIL');self.assertEqual(r['groups']['usb_whisper']['errors'],379)

    def test_google_and_non_owner_not_cable_acceptance(self):
        self.change('wer',lambda d:d['sentences'][0].update(mode='google_on_device'))
        self.assertEqual(self.wer()['status'],'INSUFFICIENT')
        self.setUp();self.change('wer',lambda d:d.update(speaker='synthetic'))
        self.assertEqual(self.wer()['status'],'INSUFFICIENT')

    def test_wer_duplicate_unknown_source_and_bad_pin_rejected(self):
        mutations=[lambda d:d['sentences'].append(deepcopy(d['sentences'][0])),
                   lambda d:d['sentences'][0].update(id='UNKNOWN'),
                   lambda d:d['sentences'][0].update(source='text_in'),
                   lambda d:d.update(reference_sha256='0'*64),
                   lambda d:d.update(pc_config_sha256='0'*64)]
        for mutate in mutations:
            self.setUp();self.change('wer',mutate)
            with self.assertRaises(ValueError):self.wer()

    def latency(self):return a4.latency_result(self.raw.get('timing'),self.rubric,self.raw['mapping'],self.judged())

    def test_latency_15_physical_evidence_and_stats(self):
        r=self.latency();self.assertEqual(r['status'],'PASS');self.assertEqual(r['p90_ms'],1200)
        self.assertEqual(r['missing'],0)

    def test_latency_callback_only_or_wrong_clock_is_not_audio(self):
        for fields in (dict(method='tts_on_start'),dict(clock='pc_monotonic'),dict(clock_alignment_confirmed=False),dict(evidence_sha256=None)):
            self.setUp();self.change('timing',lambda d:d['records'][0].update(fields))
            self.assertEqual(self.latency()['status'],'UNASSESSED')
        self.raw.pop('timing');self.assertEqual(self.latency()['status'],'UNRUN')

    def test_latency_6000_uncertainty_inverted_and_absent(self):
        for delta,uncertainty,expected in ((6000,0,'PASS'),(6000,1,'UNASSESSED'),(6001,0,'FAIL'),(-1,0,'UNASSESSED')):
            self.setUp();self.change('timing',lambda d:d['records'][0].update(first_audible_ms=10000+delta,uncertainty_ms=uncertainty))
            self.assertEqual(self.latency()['status'],expected)
        self.setUp();self.change('timing',lambda d:d['records'][0].update(first_audible_ms=None,audio_absent_confirmed=True,useful_first_sentence_confirmed=False,observation_until_ms=16000))
        self.assertEqual(self.latency()['status'],'FAIL')

    def test_json_duplicates_or_nonfinite_and_huge_number(self):
        for raw in (b'{"schema_version":1,"schema_version":1}',b'{"x":NaN}'):
            with self.assertRaises(ValueError):a4.load_json(raw)
        self.assertFalse(a4.number(10**400));self.assertFalse(a4.number(True))


class ReconcileTests(unittest.TestCase):
    setUp = FixtureTests.setUp
    change = FixtureTests.change
    """Dùng dependency brain thật; skip khi nhánh chưa ghép bản A4, không mô phỏng công thức."""
    @classmethod
    def setUpClass(cls):
        path=Path(os.environ.get('QA_A4_RECONCILE_MODULE',a4.ROOT/'android/tools/a3_doi_soat.py'))
        if not path.exists():raise unittest.SkipTest('Chờ dependency compare A4 của brain')
        cls.reconciler,_=a4.load_reconciler(path)
        if 'expected_cap_vnd' not in inspect.signature(cls.reconciler.compare).parameters:
            raise unittest.SkipTest('Bản compare A3 chưa có tham số A4')
        cls.module_path=path

    def cost(self):
        return a4.cost_result(self.reconciler,*(self.raw[k] for k in ('ledger','before','after','go')),self.rubric)

    def test_cost_uses_real_compare_decimal_cents(self):
        r=self.cost();self.assertEqual(r['status'],'PASS');self.assertEqual(Decimal(r['comparison']['shop_delta_vnd']),15)

    def test_cost_unknown_pending_more_requests_cap(self):
        for mutate,code in ((lambda d:d['rows'][0].update(status='unknown'),'unknown_retained'),
                             (lambda d:d['rows'][0].update(status='reserved'),'pending_reserved')):
            self.setUp();self.change('ledger',mutate)
            r=self.cost();self.assertEqual(r['status'],'FAIL');self.assertIn(code,r['comparison']['reasons'])
        self.setUp()
        def extra(d):
            row=deepcopy(d['rows'][0]);row['id']='fixture-extra';d['rows'].append(row);d['total_vnd']='16'
        self.change('ledger',extra)
        r=self.cost();self.assertEqual(r['status'],'FAIL');self.assertIn('more_than_max_requests',r['comparison']['reasons'])
        self.setUp();self.change('after',lambda d:d.update(total_usage_cents='105'))
        self.assertIn('run_cap_exceeded',self.cost()['comparison']['reasons'])

    def test_cost_decimal_10pct_boundary_not_rounded_into_pass(self):
        for amount,total,expected in (('2.5','16.5','PASS'),('2.5000001','16.5000001','FAIL')):
            self.setUp();self.change('ledger',lambda d:d['rows'][0].update(amount=amount))
            self.change('ledger',lambda d:d.update(total_vnd=total))
            self.assertEqual(self.cost()['status'],expected)

    def test_cost_zero_day_rate_and_scope_fail_closed(self):
        for mutate in (lambda d:d.update(total_usage_cents='100'),lambda d:d.update(vnd_per_usd='30000'),lambda d:d.update(at='2026-10-25T11:20:00+07:00')):
            self.setUp();self.change('after',mutate);self.assertNotEqual(self.cost()['status'],'PASS')
        self.setUp();self.change('go',lambda d:d.update(cap_vnd='300'))
        self.assertEqual(self.cost()['status'],'INSUFFICIENT')

    def test_cli_private_inputs_no_overwrite_and_no_text_output(self):
        with tempfile.TemporaryDirectory(dir=FIX.parent,prefix='a4-unit-') as d:
            folder=Path(d);args=[]
            for name,value in self.raw.items():
                p=folder/(name+'.json');p.write_bytes(value);p.chmod(0o600);args.extend(['--'+name,str(p)])
            out=folder/'result.json';args.extend(['--reconcile-module',str(self.module_path),'--out',str(out)])
            stdout=io.StringIO()
            with contextlib.redirect_stdout(stdout):rc=a4.main(args)
            self.assertEqual(rc,0);self.assertEqual(out.stat().st_mode&0o777,0o600)
            report=json.loads(out.read_text());self.assertEqual(report['threshold_gate'],'PASS')
            self.assertEqual(report['full_a4_acceptance'],'UNASSESSED')
            self.assertNotIn('Câu hỏi fixture',stdout.getvalue());self.assertNotIn('Câu hỏi fixture',out.read_text())
            before=out.read_bytes()
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(a4.main(args),2)
            self.assertEqual(out.read_bytes(),before)
            out.unlink();(folder/'conversation.json').chmod(0o644)
            with contextlib.redirect_stdout(io.StringIO()):self.assertEqual(a4.main(args),2)
            self.assertFalse(out.exists())


from decimal import Decimal
