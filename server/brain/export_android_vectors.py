"""Xuất/check golden JSON CPU offline; chỉ ghi dưới server/brain/android_vectors/."""
import argparse
import asyncio
import hashlib
import json
import re
from pathlib import Path
import subprocess
import sys
import tempfile

from .android_vector_oracle import evaluate

ROOT=Path(__file__).resolve().parents[2]
BASE=ROOT/'server/brain/android_vectors'
INPUT=BASE/'inputs-v2.json'


def canonical(value):return json.dumps(value,ensure_ascii=False,sort_keys=True,indent=2,allow_nan=False).encode()+b'\n'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(*args):return subprocess.check_output(['git','-C',str(ROOT),*args]).decode().strip()


def fixed_manifest():
    # Mỗi lần lấy dict mới, caller không đổi được baseline qua nested dict.
    return {
        'schema_version':1,'oracle':'server.brain.android_vector_oracle.evaluate',
        'python_version':sys.version.split()[0],'platform_policy':'android-dev-lead-20261023-2255',
        'caps':{'local_day_vnd':'5000','hour_vnd':'7000','team_day_vnd':'20000'},
        'money_encoding':'decimal_string_no_rounding','network':'forbidden','runtime_proof':False}



def unique_object(pairs):
    result={}
    for key,value in pairs:
        if key in result:raise ValueError('duplicate_json_key')
        result[key]=value
    return result


def validate_manifest(manifest):
    fixed=fixed_manifest()
    keys=set(fixed)|{'oracle_revision','source_sha256','vector_count','files'}
    if not isinstance(manifest,dict) or set(manifest)!=keys:
        raise ValueError('manifest_metadata_invalid')
    # Canonical JSON so cả kiểu: false không được coi bằng 0, true không bằng 1.
    if canonical({k:manifest[k] for k in fixed})!=canonical(fixed):
        raise ValueError('manifest_metadata_invalid')
    def hash_value(value,length):return isinstance(value,str) and re.fullmatch('[0-9a-f]{'+str(length)+'}',value)
    if (not hash_value(manifest['oracle_revision'],40) or
            type(manifest['vector_count']) is not int or manifest['vector_count']<0 or
            not isinstance(manifest['source_sha256'],dict) or not manifest['source_sha256'] or
            any(not isinstance(k,str) or not hash_value(v,64) for k,v in manifest['source_sha256'].items()) or
            not isinstance(manifest['files'],dict) or set(manifest['files'])!={'vectors.json'} or
            not hash_value(manifest['files']['vectors.json'],64)):
        raise ValueError('manifest_metadata_invalid')
    return manifest


def sources():
    names=git('ls-files','server/brain','profiles','config/config.toml').splitlines()
    names=[n for n in names if (n.startswith('server/brain/') and n.endswith('.py')) or
           n.startswith('profiles/') or n=='config/config.toml']
    names.append(str(INPUT.relative_to(ROOT)))
    return {n:sha((ROOT/n).read_bytes()) for n in sorted(set(names))}


async def results():
    spec=json.loads(INPUT.read_text())
    cases=spec['cases'];ids=[c['id'] for c in cases]
    if len(set(ids))!=len(ids):raise ValueError('duplicate_vector_id')
    output=[]
    for case in cases:
        with tempfile.TemporaryDirectory(dir=BASE) as td:
            output.append({'input':case,'expected':await evaluate(case,ROOT,Path(td))})
    return {'schema_version':1,'vectors':output}


def target(path):
    path=path.absolute()
    if path.is_symlink() or not path.resolve().is_relative_to(BASE.resolve()):
        raise ValueError('output_outside_vectors')
    return path


async def export(path):
    path=target(path)
    if path.exists():raise ValueError('vector_release_exists')
    pinned=sources()
    # Không ghim source WIP như thể nó thuộc revision đã công bố.
    revision=git('rev-parse','HEAD')
    for name,digest in pinned.items():
        raw=subprocess.check_output(['git','-C',str(ROOT),'show',revision+':'+name])
        if sha(raw)!=digest:raise ValueError('oracle_source_uncommitted')
    payload=await results();raw=canonical(payload)
    if sources()!=pinned:raise ValueError('oracle_changed_during_export')
    manifest={**fixed_manifest(),'oracle_revision':revision,'source_sha256':pinned,
        'vector_count':len(payload['vectors']),'files':{'vectors.json':sha(raw)}}
    validate_manifest(manifest)
    path.mkdir(mode=0o700)
    (path/'vectors.json').write_bytes(raw)
    (path/'manifest.json').write_bytes(canonical(manifest))
    return manifest


async def check(path):
    path=target(path)
    manifest=validate_manifest(json.loads((path/'manifest.json').read_text(),object_pairs_hook=unique_object))
    if manifest['source_sha256']!=sources():raise ValueError('oracle_source_changed')
    for name,digest in manifest['source_sha256'].items():
        raw=subprocess.check_output(['git','-C',str(ROOT),'show',manifest['oracle_revision']+':'+name])
        if sha(raw)!=digest:raise ValueError('oracle_revision_mismatch')
    actual=(path/'vectors.json').read_bytes()
    if sha(actual)!=manifest['files']['vectors.json']:raise ValueError('vector_artifact_changed')
    expected=canonical(await results())
    if actual!=expected:raise ValueError('oracle_result_mismatch')
    if len(json.loads(actual)['vectors'])!=manifest['vector_count']:raise ValueError('vector_count_mismatch')
    return manifest


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    modes=p.add_mutually_exclusive_group(required=True)
    modes.add_argument('--export',type=Path);modes.add_argument('--check',type=Path)
    args=p.parse_args(argv)
    result=asyncio.run(export(args.export) if args.export else check(args.check))
    print(json.dumps({'vectors':result['vector_count'],'oracle_revision':result['oracle_revision'],
                      'state':'OFFLINE_EXPORTED' if args.export else 'OFFLINE_MATCH'},ensure_ascii=False))


if __name__=='__main__':main()
