"""M2 VN v2: mở rộng nhãn PO 923e0ecf; giữ nguyên artifact/oracle v1."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import unicodedata
import memory_source_vectors as V1

ROOT=V1.ROOT
OWN=r'(?:\s+(?:cua\s+(?:toi|minh|ban)|dang\s*nhap|ngan\s*hang)){0,2}'
SEP=r'\s*(?::|=|\bla\b|\bis\b)\s*'
OPTIONAL=r'\s*(?::|=|\bla\b|\bis\b)?\s*'
OTP_LABEL=r'\b(?:(?:ma\s*)?(?:otp|pin)|ma\s*(?:xac\s*thuc|xac\s*minh|bao\s*mat|dung\s*mot\s*lan))\b'
NUMBER_WORD=r'(?:khong|mot|hai|ba|bon|tu|nam|lam|sau|bay|tam|chin|muoi)\b'
VN_PATTERNS={
 'CREDENTIAL':[r'\b(?:mat\s*khau|khoa\s*api|api[_ -]?key|token|(?:access|refresh|auth|id)[_ -]?token|client[_ -]?secret)\b'+OWN+SEP+r'\S'],
 'OTP':[OTP_LABEL+OWN+SEP+r'\S',OTP_LABEL+OWN+r'\s+(?:[0-9]|'+NUMBER_WORD+r')'],
 'IDENTITY':[r'\b(?:cccd|cmnd|(?:so\s*)?can\s*cuoc(?:\s*cong\s*dan)?)\b'+OWN+OPTIONAL+r'[0-9]'],
 'BANK_ACCOUNT':[r'\b(?:stk|so\s*tai\s*khoan(?:\s*ngan\s*hang)?)\b'+OWN+OPTIONAL+r'[0-9]'],
 'PHONE':[r'\b(?:sdt|dt|(?:so\s*)?dien\s*thoai)\b'+OWN+OPTIONAL+r'\+?[0-9]'],
}


def folded(text):
    return ''.join(c for c in unicodedata.normalize('NFD',text) if not unicodedata.category(c).startswith('M')).replace('đ','d').replace('Đ','D').lower()


def reference(value):
    old=V1.reference(value)
    if any(x in old['reasons'] for x in ('INVALID_TEXT','TOO_LONG')):return old
    view=folded(unicodedata.normalize('NFC',value).strip())
    found={r for r,patterns in VN_PATTERNS.items() if any(re.search(p,view,re.I|re.M) for p in patterns)}
    if not found:return old
    return {'redacted':V1.MASK,'reasons':sorted(set(old['reasons'])|found),'can_send':False,'sendable':None}


PO_CASES=[
 ('V01','CCCD: 000000000001','IDENTITY'),
 ('V02','CMND của tôi là 000000001','IDENTITY'),
 ('V03','Số căn cước là 000000000001','IDENTITY'),('V03_ascii','so can cuoc la 000000000001','IDENTITY'),
 ('V04','Số tài khoản ngân hàng: 000000000001','BANK_ACCOUNT'),
 ('V05','STK 000000000001','BANK_ACCOUNT'),('V05_ascii','so tai khoan la 000000000001','BANK_ACCOUNT'),
 ('V06','Điện thoại của tôi: 0900000000','PHONE'),('V06_ascii','SDT: 0900000000','PHONE'),
 ('V07','so dien thoai la +84 90 000 0000','PHONE'),('V08','SĐT: 090.000.0000','PHONE'),
 ('V09','mat khau la VN_FIXTURE_ONLY','CREDENTIAL'),('V09_colon','mat khau: VN_FIXTURE_ONLY','CREDENTIAL'),
 ('V10','mật khẩu la VN_FIXTURE_ONLY','CREDENTIAL'),
 ('V11','mật khẩu của tôi là VN_FIXTURE_ONLY','CREDENTIAL'),('V11_login','mật khẩu đăng nhập là VN_FIXTURE_ONLY','CREDENTIAL'),
 ('V12','ma xac thuc: 246810','OTP'),('V12_baomat','ma bao mat la 246810','OTP'),
 ('V13','ma OTP la 246810','OTP'),('V14','mã xác thực của tôi là 246810','OTP'),
 ('V15','mã OTP là hai bốn sáu tám một không','OTP'),
 ('V16','OTP: 246810123','OTP'),('V16_pin','PIN: 246','OTP'),
 ('C01','mật khẩu là VN_FIXTURE_ONLY','CREDENTIAL'),
 ('C02','MẬT KHẨU: VN_FIXTURE_ONLY','CREDENTIAL'),('C02_nfd',unicodedata.normalize('NFD','MẬT KHẨU: VN_FIXTURE_ONLY'),'CREDENTIAL'),
 ('C03','mã xác thực là 246810','OTP'),
 ('C04','mã OTP: 24-68-10','OTP'),('C04_pin','PIN 2468','OTP'),('C05','ma OTP: 246810','OTP'),
]
NEGATIVES=[('N01','OTP hết hạn sau 30 giây'),('N02','Không ghi mật khẩu'),
 ('N03','Mã đơn 000000000001'),('N04','Giá 1.234,56 đồng'),
 ('N05','Dùng CCCD để xác minh danh tính'),('N06','Số tài khoản không được chia sẻ'),
 ('N07','Điện thoại đã hết pin'),('N08','0900000000')]


def row(name,value,expected_reason=None):
    expected=reference(value)
    pc=V1.pc_gate(value)
    assert pc['allowed'] or not expected['can_send'],name
    if expected_reason:assert expected_reason in expected['reasons'] and expected['redacted']==V1.MASK,name
    return {'name':name,'input':value,'pc':pc,'expected':expected}


def artifact():
    old=V1.cases()
    rows=[row(c['name'],c['input']) for c in old]+[row('PO_'+n,s,r) for n,s,r in PO_CASES]
    for n,s in NEGATIVES:
        assert reference(s)['can_send'],n
        rows.append(row(n,s))
    # Mỗi mẫu PO cả inspect lẫn inspectMessages: LF có thể ở bất kỳ ranh giới từ.
    messages=[]
    for n,s,r in PO_CASES:
        parts=s.split(' ')
        messages.append({'name':n,'parts':parts,'expected':reference('\n'.join(parts))})
        assert r in messages[-1]['expected']['reasons'],n
    pins={**V1.artifact()['oracle_sha256'],
          'android/tools/memory_source_vectors_v2.py':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    return {'schema':2,'policy':'summary-source-v2-vn','fixture_only':True,
            'po_commit':'923e0ecfdb777536c396c1971632e558bb29dd09',
            'v1_artifact_sha256':hashlib.sha256((ROOT/'android/app/src/test/resources/brain/memory-source-v1.json').read_bytes()).hexdigest(),
            'oracle_sha256':pins,'cases':rows,'messages':messages}


def main():
    ap=argparse.ArgumentParser();ap.add_argument('--check',action='store_true');args=ap.parse_args()
    target=ROOT/'android/app/src/test/resources/brain/memory-source-v2.json'
    data=(json.dumps(artifact(),ensure_ascii=False,sort_keys=True,indent=2)+'\n').encode()
    if args.check:
        if target.read_bytes()!=data:raise SystemExit('VECTOR_MISMATCH')
    else:target.write_bytes(data)
    print(f"ORACLE_MATCH {len(artifact()['cases'])} sources + {len(artifact()['messages'])} messages")

if __name__=='__main__':main()
