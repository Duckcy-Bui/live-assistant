"""Một POST LLM thật qua runtime async, chỉ ảnh fixture; mặc định dry-run, không gọi TTS."""
import argparse
import asyncio
from dataclasses import asdict, replace
from datetime import datetime
import hashlib
import json
from pathlib import Path

from .config import load_config
from .engine import BrainEngine
from .ledger import BudgetLedger
from .runtime import RuntimeFactory, reserve_request
from .async_provider import AsyncProvider
from .providers import ProviderError

ROOT = Path(__file__).resolve().parents[2]


async def run(target):
    cfg = load_config(ROOT/'config/config.toml')
    image = (ROOT/'tests/fixtures/terminal-error.jpg').read_bytes()
    report = {'started_at':datetime.now().astimezone().isoformat(), 'mode':'real_llm_only',
              'tts_calls':0, 'max_llm_calls':1, 'fixture_sha256':hashlib.sha256(image).hexdigest(),
              'usage_reconciled':False, 'state':'preparing', 'events':[]}
    # Output độc quyền trước network; ledger riêng cho smoke, không trộn fake TTS vào tiền thật.
    with target.open('x') as out:
        def save():
            out.seek(0); json.dump(report,out,ensure_ascii=False,indent=2); out.truncate(); out.flush()
        save()
        ledger=BudgetLedger(target.with_suffix('.sqlite3'),cap_vnd=30)
        factory=await RuntimeFactory.load(cfg.path,ledger=ledger,trace=report['events'].append)
        policy=replace(cfg.policy,hedge_enabled=False,max_output_tokens=64)
        provider=AsyncProvider()
        engine=BrainEngine(provider,ledger,factory.rates,policy,trace=report['events'].append,
                           reserve_estimator=reserve_request,credit_to_vnd=cfg.cost['credit_to_vnd'])
        async def ignore_text(delta): pass
        try:
            result=await engine.generate('Ảnh này có lỗi gì? Trả lời tiếng Việt trong một câu ngắn.',
                                         image=image,on_text=ignore_text)
            report.update(state='complete',model=result.model,llm_first_text_ms=result.first_text_ms,
                          output_chars=len(result.text),attempts=[{**row,'usage':asdict(row['usage']) if row['usage'] else None}
                                                                 for row in result.attempts])
        except ProviderError as exc:
            report.update(state='error',error=str(exc))
        finally:
            await provider.aclose()
            report['budget']=ledger.snapshot()
            save()
        print(json.dumps({k:report[k] for k in ('state','mode','max_llm_calls','tts_calls','budget')},ensure_ascii=False))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live',action='store_true'); parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    if not args.live:
        print('{"live":false,"llm_calls":1,"tts_calls":0,"cap_vnd":30}')
        return
    if args.output is None or not args.output.resolve().is_relative_to(ROOT/'server/brain'):
        parser.error('--output phải nằm trong server/brain và là file mới')
    asyncio.run(run(args.output.resolve()))


if __name__=='__main__': main()
