"""Create a per-case P/Q packet. Mapping stays outside Git until lead authorizes opening."""
import argparse
import gzip
import json
import os
from pathlib import Path
import secrets
import stat
from .analyze_t570_run3 import blind_row, encoded, sha, write, join

ARMS=('BCH','B2')
LABELS=('P','Q')


def private_mapping(path, report_sha, pairs):
    if not path.exists():
        value={'schema':1,'report_sha256':report_sha,'nonce':secrets.token_hex(32),'pairs':{}}
        for p in pairs:
            order=list(ARMS);secrets.SystemRandom().shuffle(order)
            value['pairs'][str(p['pair'])]={'case_id':p['case_id'],**dict(zip(LABELS,order))}
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
        with os.fdopen(fd,'wb') as f:
            f.write(encoded(value));f.flush();os.fsync(f.fileno())
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,'rb') as f:
        st=os.fstat(f.fileno())
        if not stat.S_ISREG(st.st_mode) or stat.S_IMODE(st.st_mode)!=0o600 or st.st_nlink!=1 or st.st_size>65536:
            raise ValueError('private_mapping_file_invalid')
        raw=f.read()
    value=json.loads(raw)
    if value['report_sha256']!=report_sha or set(value['pairs'])!={str(p['pair']) for p in pairs}:
        raise ValueError('mapping_source_mismatch')
    for p in pairs:
        m=value['pairs'][str(p['pair'])]
        if m['case_id']!=p['case_id'] or {m[k] for k in LABELS}!=set(ARMS):
            raise ValueError('mapping_invalid')
    return value,sha(raw)


def export(raw, root, out, private):
    if private.resolve().is_relative_to(out.resolve()):
        raise ValueError('mapping_must_be_outside_packet')
    report=json.loads(raw)
    pairs=report['plan']['pairs'];rows={(r['pair'],r['arm']):r for r in report['results']}
    if len(pairs)!=21 or len(rows)!=42 or len(rows)!=len(report['results']):
        raise ValueError('cohort_not_21_pairs')
    if sum(p['case_id']=='C04' for p in pairs)!=1:raise ValueError('C04_required_separately')
    mp,commitment=private_mapping(private,sha(raw),pairs)
    cases_raw=(root/'tests/fixtures/g2/cases.json').read_bytes();cases=json.loads(cases_raw)
    cases={c['id']:c for c in cases['guidance']+cases['observation_limits']}
    rubric=root/'docs/spec/t5.70-quality-rubric.md'
    packet={'schema':1,'task':'Q11 blinded quality','report_sha256':sha(raw),
        'plan_sha256':report['plan']['sha256'],'mapping_commitment_sha256':commitment,
        'rubric_commit':'d69eefc3192556b0ecae5920a5a497afa5107cc1','rubric_sha256':sha(rubric.read_bytes()),
        'cases_sha256':sha(cases_raw),'scores_locked':False,'quality':'UNASSESSED','cases':[]}
    for p in sorted(pairs,key=lambda p:p['case_id']):
        c=cases[p['case_id']]
        item={k:p[k] for k in ('case_id','suite','mode','profile','question','setup')}
        item['cohort']='C04_separate' if p['case_id']=='C04' else 'common_20'
        for k in ('expected','must_include','critical_errors'):item[k]=c.get(k,[])
        for label in LABELS:
            arm=mp['pairs'][str(p['pair'])][label]
            row=rows[(p['pair'],arm)]
            item[label]=blind_row(row,join(row,report),report)
        packet['cases'].append(item)
    out.mkdir(exist_ok=True);images=out/'images';images.mkdir(exist_ok=True)
    names=set()
    for c in packet['cases']:
        for label in LABELS:
            row=c[label];names.add(row.get('image'))
            names.update(h.get('image') for h in row['history_context'])
            names.update((row.get('actual_setup') or {}).get(k) for k in ('last_frame_image','local_image'))
    packet['fixture_png_sources']={}
    for name in sorted(names-{None}):
        if Path(name).name!=name:raise ValueError('invalid_fixture_name')
        b=(root/'tests/fixtures/g2'/name).read_bytes();(images/name).write_bytes(b)
        packet['fixture_png_sources'][name]={'path':'images/'+name,'sha256':sha(b)}
    (out/'rubric.md').write_bytes(rubric.read_bytes());write(out/'packet.json',packet)
    md=['# Q11 — gói chấm mù P/Q','',
        '21 cặp: 20 ca chung (10 guidance + 10 limits) và C04 riêng. Không cộng C04 vào mẫu số 20, không suy 10 guidance thành bộ 20 guidance cũ.',
        'P/Q đảo độc lập mỗi ca; không có ý nghĩa xuyên ca. Chỉ đọc thư mục gói này, không mở raw/analysis/code/mapping trước khi khóa điểm và được lead cho mở nhãn.',
        'Chấm từng ý, critical/case_pass, đoạn đầu có ích, nhãn/số/đơn vị bị cắt, câu cụt, Markdown và D05 hẹp/chặt theo rubric. Không lấy DONE/ACK làm bằng chứng đúng nghĩa.',
        'Giữ nguyên STT, lời đáp, đoạn TTS raw/say và lịch sử từng đáp. Ảnh là fixture; chưa nghe loa nên ngữ điệu null/UNRUN. Ô grades=null chưa được chấm.',
        'Khóa file điểm bằng SHA256 trước khi mở nhãn. Không sửa điểm sau khi biết nhãn.',
        f'Mapping commitment SHA256: {commitment}','']
    for c in packet['cases']:
        md += [f"## {c['case_id']} — {c['profile']} — {c['cohort']}",f"Câu hỏi: {c['question']}",
               f"Ý chuẩn: {c['expected']}",f"Setup: {c['setup']}",'']
        for label in LABELS:md+=['### '+label,'```json',json.dumps(c[label],ensure_ascii=False,indent=2),'```','']
    (out/'packet.md').write_text('\n'.join(md)+'\n')
    write(out/'commitment.json',{'mapping_sha256':commitment,'packet_sha256':sha((out/'packet.json').read_bytes()),
        'report_sha256':sha(raw),'release_only_after_PO_score_SHA_and_lead':True})
    return packet


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--report-gz',type=Path,required=True)
    p.add_argument('--root',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--private-map',type=Path,required=True);a=p.parse_args()
    export(gzip.decompress(a.report_gz.read_bytes()),a.root,a.output,a.private_map)
