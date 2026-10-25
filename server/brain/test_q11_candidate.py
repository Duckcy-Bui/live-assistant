"""Q11 chỉ CPU: pin chữ PO, request body/tiền và 20+1 ca; không provider/voice."""
import asyncio
from copy import deepcopy
from decimal import Decimal
import json
from pathlib import Path
import re
import subprocess
import tomllib
import unittest
from unittest.mock import patch
from server.brain.config import load_config,parse_config
from server.brain.providers import request_body
from server.brain.t581_candidate import candidate_catalogs,candidate_policy,PO_COMMIT,HERE
from server.brain.t570_plan import digest
from server.brain.reviews.q11_plan_bounds import build,layout

ROOT=Path(__file__).resolve().parents[2]

class Q11Tests(unittest.TestCase):
 def test_po_bytes_and_product_unchanged(self):
  doc=json.loads((HERE/'t581-b2.json').read_text())
  raw=subprocess.check_output(['git','show',PO_COMMIT+':'+doc['po_document']],cwd=ROOT)
  self.assertEqual(digest(raw),doc['po_document_sha256'])
  blocks=re.findall(r'```text\n(.*?)```',raw.decode().split('## 6.',1)[1],re.S)
  self.assertEqual(blocks,[v['text'] for v in doc['overlays'].values()])
  cats=candidate_catalogs(ROOT)
  before={p:p.read_bytes() for p in (ROOT/'profiles').glob('*') if p.is_file()}
  cfg=load_config(ROOT/'config/config.toml')
  for cap in (240,320):
   candidate=candidate_policy(cfg,'B2',cap)
   self.assertEqual(candidate.policy.max_output_tokens,cap)
   self.assertTrue(candidate.brain['cache_system_prompt']);self.assertFalse(candidate.policy.hedge_enabled)
   self.assertFalse(candidate.session_policy.observe);self.assertFalse(candidate.session_policy.memory)
   data=tomllib.loads(cfg.path.read_text());data['brain']['policy']['max_output_tokens']=cap
   self.assertEqual(parse_config(data,cfg.path).policy.max_output_tokens,cap)
  self.assertEqual(cfg.policy.max_output_tokens,240);self.assertFalse(cfg.brain['cache_system_prompt'])
  self.assertEqual(before,{p:p.read_bytes() for p in before})
  for key in cats['BCH'].profiles:
   self.assertEqual(cats['BCH'].get(key).initial_prompt,cats['B2'].get(key).initial_prompt)
   self.assertGreater(len(cats['B2'].get(key).system_prompt.encode()),2400)

 def test_body_cache_prefix_includes_exact_b2_before_dynamic_suffix(self):
  cfg=load_config(ROOT/'config/config.toml');cats=candidate_catalogs(ROOT)
  for arm,cap in (('BCH',240),('B2',240),('B2',320)):
   for profile in cats[arm].profiles.values():
    with self.subTest(arm=arm,cap=cap,profile=profile.id):
     prefix=profile.system_prompt;suffix='\n\nNhìn đang tạm dừng. Không có ảnh hiện tại.'
     body=request_body('anthropic',cfg.policy.light_model,'fixture question',system=prefix+suffix,
       image=b'fixture-jpeg',max_tokens=cap,
       model_requests=cfg.brain['model_requests'],system_cache_prefix=prefix)
     self.assertEqual(body['max_tokens'],cap);self.assertEqual(body['thinking'],{'type':'disabled'})
     self.assertEqual(body['system'][0]['text'],prefix);self.assertEqual(body['system'][1]['text'],suffix)
     self.assertEqual(json.dumps(body).count('cache_control'),1)
     self.assertNotIn('cache_control',json.dumps(body['messages']))
     if arm=='B2':self.assertNotIn('Câu đầu chỉ một mệnh đề có ích',prefix)

 def test_mutated_prompt_or_source_rejected_and_control_cap_fixed(self):
  original=Path.read_text
  for field in ('text','source_sha256'):
   def changed(path,*a,**kw):
    raw=original(path,*a,**kw)
    if path==HERE/'t581-b2.json':
     obj=json.loads(raw);obj['overlays']['profiles/system.md'][field]+='x';return json.dumps(obj)
    return raw
   with self.subTest(field=field),patch.object(Path,'read_text',changed),self.assertRaises(ValueError):candidate_catalogs(ROOT)
  with self.assertRaises(ValueError):candidate_policy(load_config(ROOT/'config/config.toml'),'BCH',320)

 def test_schedule_20_common_plus_c04_and_exact_cap_delta(self):
  report=asyncio.run(build(ROOT));pairs,schedule=layout(ROOT)
  self.assertEqual(len(pairs),21);self.assertEqual(len(schedule),50)
  self.assertEqual([p['case_id'] for p in pairs if p['comparison']=='extra_C04'],['C04'])
  for arm in ('BCH','B2'):
   self.assertEqual(sum(r['arm']==arm and r['scored'] for r in schedule),21)
   self.assertEqual(sum(r['arm']==arm and r['comparison']=='common_Q8_20' for r in schedule),20)
   self.assertEqual(sum(r['arm']==arm and r['kind']=='prelude' for r in schedule),3)
  rows=report['rows']
  low=[r for r in rows if r['arm']=='B2' and r['max_tokens']==240]
  high=[r for r in rows if r['arm']=='B2' and r['max_tokens']==320]
  self.assertEqual(len(low),25)
  for a,b in zip(low,high):
   for field in ('system_sha256','image_sha256','input_bound_min','input_bound_max'):self.assertEqual(a[field],b[field])
   for field in ('reserve_min_vnd','reserve_max_vnd'):self.assertEqual(Decimal(b[field])-Decimal(a[field]),Decimal('1.3'))
  expected=json.loads((HERE/'reviews/Q11-PLAN-BOUNDS.json').read_text());expected.pop('audit_blocked_attempts')
  # Keep the reviewed design artifact immutable; runtime preflight gained Q11 dispatch.
  # 91e49e7b là bản Q11 cherry-pick có trên main, cùng byte với nguồn nhánh brain.
  path='server/brain/t570_preflight.py'
  old=subprocess.check_output(['git','show','91e49e7b:'+path],cwd=ROOT)
  self.assertEqual(expected['source_sha256'][path],digest(old))
  expected['source_sha256'][path]=digest((ROOT/path).read_bytes())
  # L-67/Q12: artifact dự toán lịch sử vẫn bất biến ở config5s.
  # Chỉ cho pin chạy hiện tại khác đúng một giá trị endpoint đã được owner chọn.
  path='config/config.toml'
  old=subprocess.check_output(['git','show','91e49e7b:'+path],cwd=ROOT)
  current=(ROOT/path).read_bytes()
  self.assertEqual(expected['source_sha256'][path],digest(old))
  before=b'end_of_turn_silence_ms = 5000'
  self.assertEqual(old.count(before),1)
  self.assertEqual(current,old.replace(before,b'end_of_turn_silence_ms = 3000',1))
  expected['source_sha256'][path]=digest(current)
  self.assertEqual(report,expected)

class Q11ProviderTests(unittest.IsolatedAsyncioTestCase):
 async def test_provider_uses_selected_catalog_prefix_with_history(self):
  import httpx
  from server.brain.async_provider import AsyncProvider
  cfg=load_config(ROOT/'config/config.toml');cats=candidate_catalogs(ROOT);seen=[]
  def reply(req):
   seen.append(json.loads(req.content))
   return httpx.Response(200,headers={'content-type':'text/event-stream'},content=b'data: {"type":"message_stop"}\n\n')
  async with httpx.AsyncClient(transport=httpx.MockTransport(reply)) as client:
   for arm,cap in (('BCH',240),('B2',240),('B2',320)):
    provider=AsyncProvider(client=client,key_reader=lambda:'fixture-not-real',
      model_requests=cfg.brain['model_requests'],system_cache_prefixes=tuple(p.system_prompt for p in cats[arm].profiles.values()))
    for profile in cats[arm].profiles.values():
     async for _ in provider.stream(cfg.policy.light_model,'fixture',system=profile.system_prompt+'\n\nSuffix động.',
        history=[{'role':'user','content':'fixture history'}],image=b'fixture',max_tokens=cap):pass
     body=seen[-1]
     self.assertEqual(body['system'][0]['text'],profile.system_prompt)
     self.assertEqual(body['system'][1]['text'],'\n\nSuffix động.')
     self.assertEqual(body['max_tokens'],cap)
     self.assertEqual(body['messages'][0],{'role':'user','content':'fixture history'})
     self.assertEqual(json.dumps(body).count('cache_control'),1)
  self.assertEqual(len(seen),12)
