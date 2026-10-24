"""Chỉ CPU/fake; chặn key/main data, mạng, model import và GPU subprocess."""
import hashlib
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT))
from server.voice.spike.t570_readiness_cpu import audit, NoModelImports, BLOCKED
os.environ['CUDA_VISIBLE_DEVICES']=''
sys.dont_write_bytecode=True
sys.addaudithook(audit)
sys.meta_path.insert(0,NoModelImports())
import pytest

started=time.monotonic()
code=pytest.main(['-q','-p','no:cacheprovider','-m','not gpu',
    'server/voice/reviews/test_t570_provider_voice_review.py',
    'server/brain/test_t570_pipeline.py', 'server/brain/test_t570_guards.py',
    'server/brain/test_t570_readiness.py'])
target=ROOT/'server/voice/reviews/test_t570_provider_voice_review.py'
loaded=[m for m in list(sys.modules.values()) if getattr(m,'__file__',None) and
        Path(m.__file__).resolve()==target]
assert len(loaded)==1, 'review_module_identity_changed'
EVIDENCE=loaded[0].EVIDENCE
assert len(EVIDENCE)==5, 'review_probe_evidence_incomplete'
out=ROOT/'server/voice/reviews/T570-PROVIDER-VOICE-EVIDENCE.json'
data=dict(candidate='e8564258830563b5f917053e4fa25f943f236a02',
    exit_code=int(code),elapsed_s=round(time.monotonic()-started,3),blocked_attempts=BLOCKED,
    probes=EVIDENCE,source_sha256={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in
        ('server/brain/t570_binding.py','server/brain/t570_provider_policy.py',
         'server/brain/runner_t570.py','server/voice/session.py','server/voice/speaker.py',
         'server/voice/reviews/test_t570_provider_voice_review.py')})
with out.open('x') as f:json.dump(data,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(dict(exit_code=int(code),blocked_attempts=BLOCKED,evidence=str(out))))
sys.exit(int(code) or bool(BLOCKED))
