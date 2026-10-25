"""Kiểm đề xuất công khai; không model/audio/key/network/runtime."""
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(sys.argv[1]).resolve()
assert ROOT.name == 'laqa-nest-proposal-659e30e'
sys.path.insert(0, str(ROOT))
sys.dont_write_bytecode = True


def audit(event, args):
    if event.startswith('socket.') or event == 'subprocess.Popen':
        raise RuntimeError('offline_only')
    if event == 'open' and isinstance(args[0], (str, bytes)):
        name = str(args[0])
        if name.endswith(('.wav', '.key')) or '/shopaikey/' in name:
            raise RuntimeError('no_private_data')


sys.addaudithook(audit)
from server.voice.wer import load_tsv, load_profiles, normalize

p = ROOT / 'docs/spike/nestwidget-prompt-candidate-20261025.json'
data = p.read_bytes()
d = json.loads(data)
assert d['version'] == 1 and d['status'] == 'PROPOSAL_CPU_ONLY'
assert d['runtime_enabled'] is False and d['owner_wer_measured'] is False
assert d['profile_id'] == 'nestwidget'
terms = d['glossary']
assert [r['term_id'] for r in terms] == [f'NW{i:02d}' for i in range(1,17)]
assert len({tuple(normalize(r['term'])) for r in terms}) == 16
assert all(set(r)=={'term_id','term','reference_ids'} for r in terms)
assert d['initial_prompt'] == ', '.join(r['term'] for r in terms) + '.'
assert len(d['initial_prompt']) == len(d['initial_prompt'].encode('ascii')) == 170
items = load_tsv(ROOT/'docs/spec/g2-wer-script.tsv')
assert len(items)==30 and sum(len(normalize(it.reference)) for it in items)==379
nest = [it for it in items if it.profile=='nestwidget']
assert len(nest)==8 and sum(len(normalize(it.reference)) for it in nest)==102


def contains(ref, term):
    r,t = normalize(ref),normalize(term)
    return any(r[i:i+len(t)]==t for i in range(len(r)-len(t)+1))


for row in terms:
    assert row['reference_ids'] == [it.id for it in nest if contains(it.reference,row['term'])]
    assert row['reference_ids']
assert sum(len(r['reference_ids']) for r in terms)==19
for field, rel in [('reference_sha256','docs/spec/g2-wer-script.tsv'),
                   ('baseline_manifest_sha256','profiles/manifest.toml')]:
    assert d[field] == hashlib.sha256((ROOT/rel).read_bytes()).hexdigest()
assert d['future_arms'] == [dict(id='baseline',prompt='current_profile',hotwords=False),
                           dict(id='expanded_prompt',prompt='candidate',hotwords=False),
                           dict(id='expanded_prompt_hotwords',prompt='candidate',hotwords=True)]
assert d['fixed_for_next_measurement'] == dict(all_cases=30,all_words=379,nestwidget_cases=8,
    nestwidget_words=102,stt_hint_ms=0,shared_lock=False,beam_size=5,temperature=[0.0])
assert load_profiles(ROOT/'profiles/manifest.toml')['nestwidget'].initial_prompt == 'NestWidget, Brand Context, Outfy, Shot.'
print(json.dumps(dict(status='PASS',peer='659e30e5655eb8393907f4eea2cffaa82bfd8db2',
    candidate_sha256=hashlib.sha256(data).hexdigest(),glossary_terms=16,case_occurrences=19,
    prompt_ascii_bytes=170,reference_cases=30,reference_words=379,nest_cases=8,nest_words=102,
    runtime_enabled=False,owner_wer_measured=False,baseline_prompt_terms=4,
    performance='UNRUN',audio_read=False),indent=2,sort_keys=True))
