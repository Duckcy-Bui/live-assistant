"""T4.60: preflight nhóm giá chỉ dùng fixture, không fetch pricing/key/model thật."""
from copy import deepcopy
from dataclasses import replace
from decimal import Decimal
import json
from pathlib import Path
import tempfile
import tomllib
import unittest
from unittest.mock import patch

from server.brain.config import ConfigError, load_config, parse_config
from server.brain.costs import estimate
from server.brain.providers import Usage
from server.brain.runtime import RuntimeFactory, resolve_model_rates
from server.brain.usage_estimation import reserve_request
from server.brain.test_runtime import MODEL

ROOT=Path(__file__).resolve().parents[2]
H55='claude-haiku-5-5'


def pricing():
    def rate(name,inp,out):
        return {'name':name,'quotaType':0,'input':inp,'completion':out,'cacheRead':inp,'cacheWrite':inp}
    # Giá cố ý khác nhau để bắt lỗi dò nhầm nhóm hoặc nhân factor lịch sử hai lần.
    return {'pricing_version':'fixture-multi-group','groups':[
        {'name':'claude_code','models':[rate(MODEL,1,5)]},
        {'name':'claude_code_max','models':[rate(H55,2,10),rate(MODEL,9,45)]},
        {'name':'claude_discount','models':[rate(H55,.1,.5)]}]}


class ModelGroupTests(unittest.TestCase):
    def setUp(self):
        self.path=ROOT/'config/config.toml'
        self.cfg=load_config(self.path)
        # Các ca chọn nhóm bên dưới cố ý dùng bảng cũ để kiểm routing nhiều nhóm.
        self.cfg=replace(self.cfg,policy=replace(self.cfg.policy,light_model=MODEL,light_hedge_model=MODEL),
                         cost={**self.cfg.cost,'claude_group':'claude_code',
                                      'model_groups':{H55:'claude_code_max'}})
        self.data=tomllib.loads(self.path.read_text())
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'server/brain');self.addCleanup(self.tmp.cleanup)
        self.cfg=replace(self.cfg,cost={**self.cfg.cost,'ledger_path':str(Path(self.tmp.name)/'ledger'),
                                       'trace_path':str(Path(self.tmp.name)/'trace.jsonl')})
    def test_t496_current_config_uses_declared_prices_and_existing_key(self):
        from server.brain.credentials import SHOP_KEY_PATH
        cfg=load_config(self.path)
        rates,groups=resolve_model_rates(cfg,pricing(),names={MODEL,H55})
        self.assertEqual(groups,{MODEL:'claude_code',H55:'claude_code_max'})
        self.assertEqual(rates[MODEL]['input'],1)  # Override H4.5 thắng default Max giá9.
        self.assertEqual(rates[H55]['input'],2)
        self.assertEqual(rates[MODEL]['adjustment'],1)
        self.assertEqual(cfg.brain['model_key_paths'][H55],SHOP_KEY_PATH)
        self.assertEqual(cfg.tts['key_path'],SHOP_KEY_PATH)

    def mixed(self):
        return replace(self.cfg,policy=replace(self.cfg.policy,light_model=H55,light_hedge_model=MODEL))

    def test_defaults_still_45_and_inactive_override_does_not_require_group(self):
        self.assertEqual(self.cfg.policy.light_model,MODEL)
        self.assertEqual(self.cfg.cost['model_groups'][H55],'claude_code_max')
        p=pricing();p['groups']=p['groups'][:1]
        rates,groups=resolve_model_rates(self.cfg,p)
        self.assertEqual(groups,{MODEL:'claude_code'})
        self.assertEqual(set(rates),{MODEL})

    def test_primary_and_hedge_use_declared_groups_not_cheapest(self):
        rates,groups=resolve_model_rates(self.mixed(),pricing())
        self.assertEqual(groups,{MODEL:'claude_code',H55:'claude_code_max'})
        self.assertEqual(rates[H55]['input'],2)
        self.assertEqual(rates[MODEL]['input'],1)
        self.assertEqual(rates[H55]['adjustment'],1)
        self.assertEqual(Decimal(estimate(Usage(100,10),rates[H55])['vnd']),Decimal('0.975'))
        self.assertEqual(Decimal(reserve_request(rates[H55],'fixture','',None,[],60)),
                         2*Decimal(reserve_request(rates[MODEL],'fixture','',None,[],60)))

    def test_missing_explicit_or_default_group_never_searches_other_groups(self):
        for overrides in ({},{H55:'claude_code'},{H55:'missing'}):
            cfg=replace(self.mixed(),cost={**self.cfg.cost,'model_groups':overrides})
            with self.subTest(overrides=overrides),self.assertRaises(ConfigError):
                resolve_model_rates(cfg,pricing())

    def test_invalid_or_ambiguous_prices_fail_before_ledger_or_provider(self):
        variants=[]
        p=pricing();p['groups'][1]['models'][0]['completion']=None;variants.append(p)
        p=pricing();p['groups'][1]['models'][0]['input']='not-a-number';variants.append(p)
        p=pricing();p['groups'].append(deepcopy(p['groups'][1]));variants.append(p)
        p=pricing();p['groups'][1]['models'].append(deepcopy(p['groups'][1]['models'][0]));variants.append(p)
        for p in variants:
            with self.subTest(pricing=p),patch('server.brain.runtime.BudgetLedger') as ledger, \
                 patch('server.brain.runtime.AsyncProvider') as provider,self.assertRaises(ConfigError):
                RuntimeFactory(self.mixed(),p,provider_factory=provider)
            ledger.assert_not_called();provider.assert_not_called()
        self.assertFalse(Path(self.cfg.cost['ledger_path']).exists())

    def test_trace_uses_actual_model_group_and_pricing_version(self):
        factory=RuntimeFactory(self.mixed(),pricing())
        for model in (MODEL,H55):
            factory.trace({'type':'attempt_end','model':model,'outcome':'complete','header_ms':25,
                           'group':'not-trusted','prompt':'SECRET','headers':{'key':'SECRET'}})
        rows=[json.loads(line) for line in Path(self.cfg.cost['trace_path']).read_text().splitlines()]
        self.assertEqual([r['group'] for r in rows],['claude_code','claude_code_max'])
        self.assertTrue(all(r['pricing_version']=='fixture-multi-group' and r['header_ms']==25 for r in rows))
        self.assertNotIn('SECRET',json.dumps(rows))

    def test_config_mapping_is_validated_and_default_group_remains_optional(self):
        for bad in ([],None,{'x':'claude_code'},{H55:True},{H55:''},{H55:'bad\nname'},
                    {f'claude-fixture-{i}':'claude_code' for i in range(65)}):
            with self.subTest(value=bad),self.assertRaises(ConfigError):
                parse_config({**self.data,'cost':{**self.data['cost'],'model_groups':bad}},self.path)
        for bad in ('',True,'bad group'):
            with self.subTest(group=bad),self.assertRaises(ConfigError):
                parse_config({**self.data,'cost':{**self.data['cost'],'claude_group':bad}},self.path)
        data=deepcopy(self.data);data['cost'].pop('claude_group');data['cost'].pop('model_groups')
        cfg=parse_config(data,self.path)
        cfg=replace(cfg,policy=replace(cfg.policy,light_model=MODEL,light_hedge_model=MODEL))
        self.assertEqual(resolve_model_rates(cfg,pricing())[1],{MODEL:'claude_code'})
