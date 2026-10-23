"""T4.103: config240 -> POST, reserve và catalog; giá snapshot T4.96, không API/key."""
from copy import deepcopy
from decimal import Decimal
import io
import json
from pathlib import Path
import tempfile
import tomllib
import unittest

from PIL import Image
from server.brain.config import load_config, parse_config, ConfigError
from server.brain.ledger import BudgetLedger
from server.brain.profiles import load_profiles
from server.brain.runtime import RuntimeFactory
from server.brain.usage_estimation import reserve_request

ROOT=Path(__file__).resolve().parents[2]
H45='claude-haiku-4-5-20251001';H55='claude-haiku-5-5'

def pricing():
    rate=json.loads((ROOT/'server/brain/t4.96-recost-h-20261023.json').read_text())['new_rate']
    return {'groups':[{'name':'claude_code','models':[{**rate,'name':H45}]},
                      {'name':'claude_code_max','models':[{**rate,'name':H55}]}]}

def fixture_reserves(cfg, rates):
    profiles=load_profiles(ROOT/'profiles');rows=[]
    for case in json.loads((ROOT/'tests/fixtures/g2/cases.json').read_text())['guidance']:
        with Image.open(ROOT/'tests/fixtures/g2'/case['image']) as image:
            out=io.BytesIO();image.convert('RGB').save(out,format='JPEG',quality=90)
        args=(rates[H55],case['question'],profiles.get(case['profile']).system_prompt,out.getvalue(),[])
        before=Decimal(reserve_request(*args,160,cfg.cost['credit_to_vnd']))
        after=Decimal(reserve_request(*args,cfg.policy.max_output_tokens,cfg.cost['credit_to_vnd']))
        rows.append({'id':case['id'],'before':str(before),'after':str(after),'delta':str(after-before)})
    return rows

class OutputBudgetTests(unittest.TestCase):
    def test_schema240_512_and_invalid_bounds(self):
        path=ROOT/'config/config.toml';data=tomllib.loads(path.read_text())
        self.assertEqual(load_config(path).policy.max_output_tokens,240)
        for value in (1,240,512):
            cfg=deepcopy(data);cfg['brain']['policy']['max_output_tokens']=value
            self.assertEqual(parse_config(cfg,path).policy.max_output_tokens,value)
        for value in (0,-1,513,True,240.5,'240'):
            with self.subTest(value=value),self.assertRaises(ConfigError):
                cfg=deepcopy(data);cfg['brain']['policy']['max_output_tokens']=value
                parse_config(cfg,path)

    def test_catalog_and_reservation_increase_by_1_3_per_attempt(self):
        cfg=load_config(ROOT/'config/config.toml')
        with tempfile.TemporaryDirectory(dir=ROOT/'server/brain') as folder:
            factory=RuntimeFactory(cfg,pricing(),ledger=BudgetLedger(Path(folder)/'ledger'),trace=lambda e:None)
            factory.models.key_present=lambda p:True
            for row in factory.models.rows():
                if row['id'] in (H45,H55):
                    self.assertEqual(Decimal(str(row['est_vnd_per_turn'])),Decimal('12.025'))
            for row in fixture_reserves(cfg,factory.rates):
                with self.subTest(case=row['id']):
                    self.assertEqual(Decimal(row['delta']),Decimal('1.3000000'))
                    self.assertLess(Decimal(row['after']),Decimal('40'))
                    self.assertLess(Decimal(row['after'])+Decimal('10.5'),Decimal('40'))
            # Bản có lịch sử vẫn tăng đúng phần output, không thay input/cache.
            for model in (H45,H55):
                args=(factory.rates[model],'fixture','system',None,[{'content':'history'}])
                before=Decimal(reserve_request(*args,160));after=Decimal(reserve_request(*args,240))
                self.assertEqual(after-before,Decimal('1.3'))
