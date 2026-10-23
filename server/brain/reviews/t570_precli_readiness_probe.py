"""Probe CPU nhỏ: chỉ gọi measure_ready với dict giả, không health()/warmup()."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from server.voice.health import measure_ready


def run():
    good = {'status':'ready','models':dict(whisper='loaded',silero='loaded',vieneu='loaded'),
            'warmup':{'whisper_text_ok':True},'vieneu':{'state':'ready','pid':123},
            'gpu':{'free_mib':500},'problems':[]}
    rows = []
    cases = [('valid_fixture',{},True),('degraded',{'status':'degraded'},False),
        ('missing_pid',{'vieneu':{'state':'ready'}},False),
        ('bool_pid',{'vieneu':{'state':'ready','pid':True}},False),
        ('string_pid',{'vieneu':{'state':'ready','pid':'fixture'}},False),
        ('negative_pid',{'vieneu':{'state':'ready','pid':-1}},False),
        ('null_problems',{'problems':None},False),
        ('string_problems',{'problems':''},False),('missing_problems',{},False)]
    with patch('socket.socket',side_effect=AssertionError('network forbidden')), \
         patch('subprocess.run',side_effect=AssertionError('process forbidden')), \
         patch('server.voice.health.gpu_info',side_effect=AssertionError('GPU forbidden')), \
         patch('server.voice.health.warmup',side_effect=AssertionError('model forbidden')):
        for name,changes,expected in cases:
            state=deepcopy(good);state.update(changes)
            if name=='missing_problems':state.pop('problems')
            actual,why=measure_ready(state)
            rows.append({'case':name,'expected_ok':expected,'actual_ok':actual,'why':why,
                         'matches_contract':actual is expected})
    source=Path(__file__).resolve().parents[2]/'voice/health.py'
    return {'scope':'source_and_fixture_only_not_runtime_or_GO',
            'source_health_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
            'cases':rows,'contract_mismatches':sum(not r['matches_contract'] for r in rows)}


if __name__=='__main__':
    print(json.dumps(run(),ensure_ascii=False,indent=2))
