"""Ứng viên Q11 chỉ trong RAM; không được CLI/live runner tự chọn.

Chữ PO fdd64211; không nới loader hoặc ghi profiles/config sản phẩm.
"""
from dataclasses import replace
import json
import tomllib
from pathlib import Path
from types import MappingProxyType
from .t570_plan import catalogs, digest
from .profiles import ProfileCatalog

HERE = Path(__file__).parent
PO_COMMIT = 'fdd6421194873eacae79cd4f8a625d851c54b6aa'
B2_HASHES = {
    'profiles/system.md': '0f786a757d7045f41c0aceba7e29e512faed67da42e57a91f0544065e7b2003e',
    'profiles/code.md': 'c5cc067ad9b777829660870dba9f72df3053e84eb195e8ae56305d3a43d095e9',
    'profiles/viet-tai-lieu.md': 'ac137ea4c3d59eb7d633faa364b44d3d6b5e9373e894061a1899c82728527f9e',
}


def candidate_catalogs(root):
    root=Path(root)
    spec=json.loads((HERE/'t5.70-plan.json').read_text())
    base=catalogs(root,spec)['B']
    doc=json.loads((HERE/'t581-b2.json').read_text())
    if doc['po_commit']!=PO_COMMIT or set(doc['overlays'])!=set(B2_HASHES):
        raise ValueError('b2_po_pin_changed')
    for p,entry in doc['overlays'].items():
        if digest((root/p).read_bytes())!=entry['source_sha256']:
            raise ValueError('b2_source_changed')
        if digest(entry['text'].encode())!=B2_HASHES[p] or entry['b2_sha256']!=B2_HASHES[p]:
            raise ValueError('b2_prompt_changed')
    manifest=tomllib.loads((root/'profiles/manifest.toml').read_text())
    shared=doc['overlays']['profiles/system.md']['text'].strip()
    profiles={}
    for key,profile in base.profiles.items():
        path='profiles/'+manifest['profiles'][key]['system_prompt']
        private=(doc['overlays'][path]['text'] if path in doc['overlays'] else (root/path).read_text()).strip()
        profiles[key]=replace(profile,system_prompt=shared+'\n\n'+private)
    return {'BCH':base,'B2':ProfileCatalog(base.default_profile,MappingProxyType(profiles))}


def candidate_policy(config, arm, max_tokens):
    if arm not in ('BCH','B2') or type(max_tokens) is not int or max_tokens not in (240,320):
        raise ValueError('q11_candidate_invalid')
    if arm=='BCH' and max_tokens!=240:raise ValueError('q11_control_cap_changed')
    from .t570_startup import harness_config
    cfg=harness_config(config)
    # Provider must be built from the selected catalog BEFORE first request.
    # This helper does not construct voice/provider or authorize a run.
    return replace(cfg,brain={**cfg.brain,'cache_system_prompt':True,
                                'policy':{**cfg.brain.get('policy',{}),'max_output_tokens':max_tokens,'hedge_enabled':False}},
                   policy=replace(cfg.policy,max_output_tokens=max_tokens,hedge_enabled=False))
