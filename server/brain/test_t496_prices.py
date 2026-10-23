"""T4.96: override H4.5 nhóm thường, H5.5 Max; không đọc key/API."""
import json
from decimal import Decimal
from pathlib import Path
import unittest
from unittest.mock import patch
from server.brain.config import load_config
from server.brain.costs import estimate
from server.brain.providers import Usage
from server.brain.runtime import resolve_model_rates

ROOT=Path(__file__).resolve().parents[2]
H45='claude-haiku-4-5-20251001';H55='claude-haiku-5-5'


class PriceMappingTests(unittest.TestCase):
    def test_runtime_prices_each_model_by_declared_group_without_factor(self):
        cfg=load_config(ROOT/'config/config.toml')
        data=json.loads((ROOT/'server/brain/t4.96-recost-h-20261023.json').read_text())
        # Giá Max H4.5 cố ý khác nhóm thường để bắt việc lùi về default sai.
        pricing={'groups':[
            {'name':'claude_code','models':[{'name':H45,**data['new_rate']}]},
            {'name':'claude_code_max','models':[{'name':H45,**data['old_rate']},
                {'name':H55,'quotaType':0,'input':1,'completion':5,'cacheRead':.25,'cacheWrite':1.25}]}]}
        with patch('server.brain.async_provider.read_shop_key',side_effect=AssertionError('key forbidden')):
            rates,groups=resolve_model_rates(cfg,pricing,names={H45,H55})
        self.assertEqual(groups,{H45:'claude_code',H55:'claude_code_max'})
        self.assertEqual(rates[H45]['adjustment'],1)
        self.assertEqual(rates[H55]['adjustment'],1)
        self.assertEqual(Decimal(estimate(Usage(2154,62),rates[H45])['vnd']),Decimal('8.008'))
        self.assertEqual(Decimal(estimate(Usage(1000,10),rates[H55])['vnd']),Decimal('3.4125'))
