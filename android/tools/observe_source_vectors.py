#!/usr/bin/env python3
"""O1: vector contract AO1/AO2, không oracle Android runtime/PC source proof."""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'android/app/src/test/resources/brain/observe-source-v1.json'
HAZARDS=['PASSWORD_INPUT','KEYBOARD','FLAG_SECURE','OVERLAY','NOTIFICATION','DEVICE_LOCKED',
         'SOURCE_HIDDEN','PROJECTION_REVOKED','INVALID_CAPTURE','LOGIN','OTP','PAYMENT',
         'BANKING','PRIVATE_NOTE','API_KEY','USER_PRIVATE']
SEL={'sessionId':'fixture-session','projectionId':'fixture-projection','epoch':1,'packageName':'org.fixture.viewer','windowId':7}
FRAME={'seq':4,'epoch':1,'sha256':'a'*64,'capturedMonoMs':10000}
BASE={'selected':SEL,'frame':FRAME,'nowMonoMs':11000,
      'rules':{'masterEnabled':True,'sessionEnabled':True,'consentForSelectedSource':SEL,
               'allowedPackages':['org.fixture.viewer'],'blockedPackages':[], 'fixtureSha256':['a'*64]},
      'proof':{'origin':'FIXTURE_HARNESS','selection':SEL,'frame':FRAME,'scope':'SINGLE_APP',
               'inspectedMonoMs':10001,'windowsComplete':True,'windows':[{'id':7,'packageName':'org.fixture.viewer'}],
               'packageClass':'GENERAL','checks':{h:'CLEAR' for h in HAZARDS}}}
# deepcopy giữ alias trong cùng object; tách qua JSON để mutation không chạm proof/consent vô ý.
def fresh(): return json.loads(json.dumps(BASE))

def build():
    rows=[]
    def add(name,expected,path=None,value=None):
        obj=fresh()
        if path is not None:
            target=obj
            for key in path[:-1]: target=target[key]
            target[path[-1]]=value
        rows.append({'id':name,'input':obj,'expected':expected})
    add('positive_fixture','ALLOWED_FIXTURE')
    add('default_master_off','DISABLED',['rules','masterEnabled'],False)
    add('session_off','DISABLED',['rules','sessionEnabled'],False)
    add('no_consent','CONSENT_REQUIRED',['rules','consentForSelectedSource'],None)
    add('old_consent_epoch','CONSENT_REQUIRED',['rules','consentForSelectedSource','epoch'],0)
    add('no_selection','INVALID_SELECTION',['selected'],None)
    add('invalid_package','INVALID_SELECTION',['selected','packageName'],'../org.fixture.viewer')
    add('invalid_window','INVALID_SELECTION',['selected','windowId'],0)
    add('negative_epoch','INVALID_SELECTION',['selected','epoch'],-1)
    add('no_proof','UNVERIFIED',['proof'],None)
    add('unverified','UNVERIFIED',['proof','origin'],'UNVERIFIED')
    add('whole_display','FULL_DISPLAY',['proof','scope'],'FULL_DISPLAY')
    add('unknown_scope','SOURCE_UNKNOWN',['proof','scope'],'UNKNOWN')
    for key,val in [('epoch',2),('sessionId','old-session'),('projectionId','old-projection'),('packageName','org.fixture.other'),('windowId',8)]:
        add('source_'+key,'SOURCE_CHANGED',['proof','selection',key],val)
    add('no_frame','FRAME_MISMATCH',['frame'],None)
    for key,val in [('seq',3),('epoch',2),('sha256','b'*64),('capturedMonoMs',9999)]:
        add('proof_frame_'+key,'FRAME_MISMATCH',['proof','frame',key],val)
    add('frame_too_old','STALE_FRAME',['nowMonoMs'],12001)
    add('frame_boundary_2000','ALLOWED_FIXTURE',['nowMonoMs'],12000)
    add('clock_before_capture','STALE_FRAME',['nowMonoMs'],9999)
    add('inspection_missing','STALE_EVIDENCE',['proof','inspectedMonoMs'],None)
    add('inspection_before_frame','STALE_EVIDENCE',['proof','inspectedMonoMs'],9999)
    add('inspection_future','STALE_EVIDENCE',['proof','inspectedMonoMs'],11001)
    add('incomplete_windows','WINDOW_UNKNOWN',['proof','windowsComplete'],False)
    add('windows_absent','WINDOW_UNKNOWN',['proof','windows'],None)
    add('windows_empty','WINDOW_MISMATCH',['proof','windows'],[])
    add('other_window','WINDOW_MISMATCH',['proof','windows',0,'id'],8)
    add('same_package_overlay_window','WINDOW_MISMATCH',['proof','windows'],[{'id':7,'packageName':'org.fixture.viewer'},{'id':8,'packageName':'org.fixture.viewer'}])
    add('other_app_window','PACKAGE_MISMATCH',['proof','windows',0,'packageName'],'org.fixture.other')
    add('bank_even_allowlisted','PACKAGE_BLOCKED',['proof','packageClass'],'BANKING')
    add('sensitive_app','PACKAGE_BLOCKED',['proof','packageClass'],'SENSITIVE')
    add('package_not_classified','PACKAGE_UNKNOWN',['proof','packageClass'],'UNKNOWN')
    add('explicit_deny_wins_allow','PACKAGE_BLOCKED',['rules','blockedPackages'],['org.fixture.viewer'])
    add('empty_owner_allowlist','PACKAGE_NOT_ALLOWED',['rules','allowedPackages'],[])
    add('no_fixture_digest','FIXTURE_NOT_PINNED',['rules','fixtureSha256'],[])
    add('missing_all_detectors','SAFETY_UNKNOWN',['proof','checks'],{})
    for h in HAZARDS:
        add(h+'_blocked','SENSITIVE_SCREEN',['proof','checks',h],'BLOCKED')
        add(h+'_unknown','SAFETY_UNKNOWN',['proof','checks',h],'UNKNOWN')
        checks={k:'CLEAR' for k in HAZARDS if k!=h}
        add(h+'_missing','SAFETY_UNKNOWN',['proof','checks'],checks)
    return {'version':1,'basis':'AO1=a/AO2=a plan v2 5/5a; expected reasons are contract fixtures, not device proof',
            'runtime_proof':False,'capture_or_post':False,'cases':rows,
            'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}


def main():
    p=argparse.ArgumentParser();p.add_argument('--check',action='store_true');a=p.parse_args()
    data=(json.dumps(build(),ensure_ascii=False,separators=(',',':'))+'\n').encode()
    if a.check:
        if OUT.read_bytes()!=data:raise SystemExit('SOURCE_VECTORS_CHANGED')
    else:OUT.write_bytes(data)
    print('SOURCE_CONTRACT_MATCH',len(build()['cases']),hashlib.sha256(data).hexdigest())
if __name__=='__main__': main()
