"""T4.96: số usage từng attempt, cache, hủy0đ và chặn dữ liệu thiếu; offline."""
from copy import deepcopy
from decimal import Decimal
import unittest
from server.brain.recost_h import H45,H55,reconcile

OLD={'quotaType':0,'input':2,'completion':10,'cacheRead':.2,'cacheWrite':2.5}
NEW={'quotaType':0,'input':1,'completion':5,'cacheRead':.1,'cacheWrite':1.25}


def attempt(rid,model,amount,**extra):
    return {'attempt_id':rid,'model':model,'source':'primary','outcome':'complete',
        'pricing_version':'fixture','cost':{'vnd':amount,'status':'estimated'},
        'usage':{'input_tokens':1000,'output_tokens':100,'cache_read_tokens':200,'cache_write_tokens':400},**extra}


class ReconcileTests(unittest.TestCase):
    def setUp(self):
        # H45: (2000+1000+40+1000)*3250/1e6 =13.13; giảm nửa=6.565.
        self.rows=[attempt('heavy',H45,'13.13'),attempt('light',H55,'5'),
            attempt('unsent',H45,'0',outcome='cancelled_before_send',usage=None)]
        self.diff={'ledger_delta_vnd':'18.13','shop_delta_vnd':'11.565','ledger_unknown_delta_vnd':0}
    def test_reprices_only_h45_including_cache_keeps_unsent_and_h55(self):
        report=reconcile(self.rows,self.diff,OLD,NEW,'fixture')
        self.assertEqual(Decimal(report['projected_ledger_vnd']),Decimal('11.565'))
        self.assertEqual(report['projected_by_model_vnd'][H55],'5')
        self.assertEqual(report['attempt_count'],3)
        self.assertEqual(len(report['changed_attempts']),1)
        self.assertEqual(Decimal(report['projected_difference_pct']),0)
    def test_rejects_duplicate_unknown_bad_price_or_incomplete_ledger_coverage(self):
        variants=[]
        rows=deepcopy(self.rows);rows.append(rows[0]);variants.append((rows,self.diff,OLD))
        rows=deepcopy(self.rows);rows[0]['cost']['status']='unknown';variants.append((rows,self.diff,OLD))
        variants.append((self.rows,{**self.diff,'ledger_delta_vnd':'20'},OLD))
        variants.append((self.rows,self.diff,{**OLD,'input':1}))
        rows=deepcopy(self.rows);rows[0]['outcome']='header_timeout';variants.append((rows,self.diff,OLD))
        for rows,diff,rate in variants:
            with self.subTest(rows=rows),self.assertRaises(ValueError):reconcile(rows,diff,rate,NEW,'fixture')

    def test_null_cost_only_allowed_for_proven_unsent_attempt(self):
        rows=deepcopy(self.rows)
        rows[-1].update(cost=None,sent_to_provider=False,header_ms=None)
        report=reconcile(rows,self.diff,OLD,NEW,'fixture')
        self.assertEqual(report['unsent_without_cost_ids'],['unsent'])
        rows[-1]['sent_to_provider']=True
        with self.assertRaisesRegex(ValueError,'missing_cost'):
            reconcile(rows,self.diff,OLD,NEW,'fixture')
