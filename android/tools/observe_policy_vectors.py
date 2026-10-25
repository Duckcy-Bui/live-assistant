#!/usr/bin/env python3
"""O0: oracle PC thật trên SQLite :memory: chỉ quota; không BudgetLedger/file/key/mạng."""
from contextlib import closing
from pathlib import Path
import argparse
import hashlib
import hmac
import json
import random
import sqlite3
import struct
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.brain.observe_budget import ObserveAccounting
from server.brain.observe_policy import ObservePolicy

OUT = ROOT/'android/app/src/test/resources/brain/observe-policy-v1.json'
NOW = 50_000_000
WINDOW = 3_600_000
POLICY = ObservePolicy()


def moment(value):
    return {'wallMs': value, 'monoMs': value}


def group(name, age, *, request_age=None, speech_age=None, closed=True, end_age=None):
    return {'id': name, 'begun': moment(NOW-age),
            'requestAt': None if request_age is None else moment(NOW-request_age),
            'speechAt': None if speech_age is None else moment(NOW-speech_age),
            'ended': moment(NOW-(age if end_age is None else end_age)) if closed else None}


def oracle(state, now):
    # Không tạo ledger hay DB trên đĩa; gọi chính implementation snapshot PC.
    accounting = ObserveAccounting()
    class Clock:
        def wall(self): return now['wallMs']/1000
        def mono(self): return now['monoMs']/1000
    accounting.clock = Clock()
    with closing(sqlite3.connect(':memory:')) as conn:
        conn.execute('CREATE TABLE requests (id TEXT PRIMARY KEY, amount TEXT)')
        accounting._init_observe(conn)
        def seconds(t): return (None, None) if t is None else (t['wallMs']/1000, t['monoMs']/1000)
        for g in state['groups']:
            conn.execute('INSERT INTO observe_groups VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',
                (g['id'], *seconds(g['begun']), POLICY.window_s, str(POLICY.hour_vnd), '0', '0',
                 int(g['ended'] is not None), int(g['speechAt'] is not None), *seconds(g['ended']),
                 *seconds(g['requestAt']), *seconds(g['speechAt'])))
        for f in state['frames']:
            conn.execute('INSERT INTO observe_frames VALUES (?,?,?)', (f['groupId'], *seconds(f['at'])))
        result = accounting._observe_snapshot(conn, POLICY)
    return {k: result[k] for k in ['views', 'speeches', 'frames', 'active']} | {
        k: round(result[v]*1000) for k, v in [('viewWaitMs','view_wait_s'),
            ('speechWaitMs','speech_wait_s'), ('rateWaitMs','rate_limit_wait_s')]}


def build():
    cases=[]
    def add(name, groups=(), frames=(), now=None):
        state={'groups': list(groups), 'frames': list(frames)}
        stamp=now or moment(NOW)
        cases.append({'id': name, 'now': stamp, 'state': state, 'expected': oracle(state,stamp)})
    add('empty')
    for age in [0, 59999, 60000, 60001, 179999, 180000, 3599999, WINDOW, WINDOW+1]:
        add(f'view_{age}', [group('g', age)])
        add(f'active_{age}', [group('g', age, closed=False)])
        add(f'speech_{age}', [group('g', age, speech_age=age)])
    add('speech_cooldown_from_end', [group('g', 200000, speech_age=190000, end_age=1000)])
    add('request_extends_view_window', [group('g', WINDOW+100, request_age=100)])
    add('request_at_window_boundary', [group('g', WINDOW+100, request_age=WINDOW)])
    for n in [11, 12, 13, 15]:
        add(f'views_count_{n}', [group(f'g{i}', 100000+i*60000) for i in range(n)])
    for n in [5, 6, 7, 9]:
        add(f'speeches_count_{n}', [group(f'g{i}', 200000+i*180000, speech_age=200000+i*180000) for i in range(n)])
    for n in [23, 24, 25]:
        groups=[group(f'g{i}', WINDOW+100) for i in range((n+1)//2)]
        frames=[{'groupId': f'g{i//2}', 'at': moment(NOW-1000-i*100)} for i in range(n)]
        add(f'frames_count_{n}',groups,frames)
    add('frame_expiry_exact', [group('g', WINDOW+1)], [{'groupId':'g','at':moment(NOW-WINDOW)}])
    add('wall_rollback', [group('g', 10000, speech_age=9000)], now={'wallMs':NOW-20000,'monoMs':NOW})
    add('monotonic_restart', [group('g',10000,closed=False)], now={'wallMs':NOW,'monoMs':0})
    add('future_clock', [group('g',-1000,closed=False)])
    rng=random.Random(6500)
    for index in range(128):
        groups=[]; frames=[]
        for i in range(rng.randrange(0,28)):
            age=rng.randrange(0,WINDOW*2)
            g=group(f'g{i}',age, request_age=rng.randrange(0,age+1) if rng.randrange(2) else None,
                    speech_age=rng.randrange(0,age+1) if rng.randrange(2) else None,
                    closed=rng.randrange(5)>0, end_age=rng.randrange(0,age+1))
            groups.append(g)
            for _ in range(rng.randrange(3)):
                frames.append({'groupId':g['id'],'at':moment(NOW-rng.randrange(0,age+1))})
        add(f'seed6500_{index}',groups,frames)
    fingerprints=[]
    key=bytes(range(32))
    for kind,profile,scope,data in [
        ('IMAGE','chung','fixture-app-1',b'\x00\xffJPEG fixture'),
        ('LABEL','chung','fixture-app-1','Đã mở cửa sổ mới'.encode()),
        ('LABEL','code','fixture-app-1','Đã mở cửa sổ mới'.encode()),
        ('LABEL','chung','fixture-app-2','Đã mở cửa sổ mới'.encode()),
        ('LABEL','chung','fixture-app-1','Đa\u0303 mở cửa sổ mới'.encode()),
        ('LABEL','a','bc',b'd'),('LABEL','ab','c',b'd'),
        ('LABEL','a','b\0c',b'd'),('LABEL','a','b',b'c\0d'),
        ('IMAGE','chung','fixture-app-1',b'')]:
        parts=[b'la-observe-v1',kind.encode(),profile.encode(),scope.encode(),data]
        framed=b''.join(struct.pack('>I',len(p))+p for p in parts)
        fingerprints.append({'keyHex':key.hex(),'kind':kind,'profile':profile,'scope':scope,'contentHex':data.hex(),
            'tag':hmac.new(key,framed,hashlib.sha256).hexdigest()})
    pins={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in [
        'server/brain/observe_budget.py','server/brain/observe_policy.py','android/tools/observe_policy_vectors.py']}
    return {'version':1,'oracle':'ObserveAccounting._observe_snapshot; SQLite :memory: quota fixture, no BudgetLedger',
        'source_sha256':pins,'policy':{'windowMs':round(POLICY.window_s*1000),'viewCooldownMs':round(POLICY.view_cooldown_s*1000),
            'speechCooldownMs':round(POLICY.speech_cooldown_s*1000),'maxViews':POLICY.max_views,'maxSpeeches':POLICY.max_speeches,
            'maxFrames':POLICY.max_frames,'maxGroupFrames':POLICY.max_group_frames,'maxHoldVnd':str(POLICY.llm_reserve_vnd)},
        'snapshots':cases,'fingerprints':fingerprints,
        'runtime_proof':False,'money_admission_proof':False}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--check',action='store_true'); args=parser.parse_args()
    encoded=(json.dumps(build(),ensure_ascii=False,indent=2)+'\n').encode()
    if args.check:
        if OUT.read_bytes()!=encoded: raise SystemExit('OBSERVE_VECTORS_CHANGED')
    else: OUT.write_bytes(encoded)
    values=json.loads(encoded)
    print(f"OBSERVE_ORACLE_MATCH snapshots={len(values['snapshots'])} HMAC={len(values['fingerprints'])} sha256={hashlib.sha256(encoded).hexdigest()}")


if __name__=='__main__': main()
