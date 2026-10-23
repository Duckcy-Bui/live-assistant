"""G2: chỉ đọc JSONL T5.50, ghép bảng R1-A..R3-J bằng mapping đã xác nhận. Không mạng."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
from bench.timing import assess_turn

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1] if ROOT.parent.name == '.worktrees' else ROOT
TIMES = ('speech_end_ms','turn_final_ms','stt_done_ms','llm_first_text_ms','tts_first_byte_ms','playback_start_ms',
         'output_latency_ms','input_latency_ms','device_roundtrip_ms','client_stopped_ms','client_stop_rx_ms',
         'client_silent_ms','client_audible_silent_ms')
MONEY = ('llm_vnd','tts_vnd','discarded_vnd','total_vnd','input_tokens','output_tokens')
FLAGS = ('estimated','unknown','completed','tts_text_sent')


def finite(value):
    return type(value) in (int,float) and math.isfinite(value)


def template():
    with (ROOT/'tests/fixtures/g2/owner-turns.csv').open(newline='') as file:
        return [dict(owner_id=r['id'],session_id=None,turn=None,status='UNRUN',
                     model=None,**{k:None for k in TIMES+MONEY+FLAGS}) for r in csv.DictReader(file)]


def join_latency(row, binding, calibration):
    """Log T5.50 đã quy giờ server. Chỉ ghép click khi xác nhận đúng cặp/processing."""
    row['timing_clock']='server'
    row['device_roundtrip_ms']=None  # Không suy click từ timing app hoặc outputLatency.
    row['device_id']=binding.get('device_id')
    uncertainty=binding.get('clock_sync_uncertainty_ms')
    row['clock_sync_uncertainty_ms']=uncertainty if finite(uncertainty) and uncertainty>=0 else None
    row['device_calibration']=None
    row['calibration_issue']=None
    if isinstance(binding.get('browser_latency_source'),str) and binding['browser_latency_source'].strip():
        for key in ('input_latency_ms','output_latency_ms'):
            if finite(binding.get(key)) and binding[key]>=0:row[key]=binding[key]
        row['browser_latency_source']=binding['browser_latency_source']
    if calibration is not None:
        if (not isinstance(calibration,dict) or type(calibration.get('schema_version')) is not int or
                calibration['schema_version']!=1 or calibration.get('mode')!='device_calibration' or
                calibration.get('status')!='click_detected' or
                calibration.get('clock')!='single_AudioContext_currentFrame' or
                not isinstance(calibration.get('device_id'),str) or not calibration['device_id'] or
                not isinstance(calibration.get('measured_at'),str) or not calibration['measured_at'] or
                not finite(calibration.get('device_roundtrip_ms')) or calibration['device_roundtrip_ms']<0):
            row['calibration_issue']='invalid_or_mock_calibration'
        elif not row['device_id'] or row['device_id']!=calibration.get('device_id'):
            row['calibration_issue']='device_mismatch_or_missing'
        elif binding.get('calibration_confirmed') is not True:
            row['calibration_issue']='calibration_not_confirmed_for_this_turn'
        elif calibration.get('conditions_match_session') is not True:
            row['calibration_issue']='calibration_processing_differ_or_unknown'
        else:
            row['device_roundtrip_ms']=calibration['device_roundtrip_ms']
            row['device_calibration']=dict(id=calibration['measured_at'],device_id=row['device_id'],conditions_match=True)
    row['latency']=assess_turn(row)
    row['perceived_latency_ms']=row['latency']['perceived_latency_ms']
    row['latency_from_speech_end_ms']=row['latency']['latency_from_speech_end_ms']


def collect(raw, mappings=(), calibration=None, allowed_sessions=None):
    """raw=bytes, cuối dòng chưa đủ được giữ PENDING, không đoán JSON bị cắt."""
    if allowed_sessions is not None and (not isinstance(allowed_sessions,(list,tuple,set)) or
            not allowed_sessions or any(not isinstance(s,str) or not s for s in allowed_sessions)):
        raise ValueError('Danh sách phiên phải gồm id phiên mới, không rỗng')
    allowed=set(allowed_sessions) if allowed_sessions is not None else None
    observed, diagnostics, filtered = {}, [], 0
    chunks = raw.splitlines(keepends=True)
    for line_number, chunk in enumerate(chunks,1):
        if not chunk.endswith(b'\n'):
            diagnostics.append(dict(line=line_number,reason='pending_partial_line'));continue
        try:
            event=json.loads(chunk)
        except (ValueError,UnicodeError):
            diagnostics.append(dict(line=line_number,reason='invalid_json'));continue
        if not isinstance(event,dict) or type(event.get('v')) is not int or event['v']!=1 or event.get('type') not in ('assistant_done','cost'):
            diagnostics.append(dict(line=line_number,reason='unsupported_schema'));continue
        sid,turn=event.get('session_id'),event.get('turn')
        if not isinstance(sid,str) or not sid:
            diagnostics.append(dict(line=line_number,reason='invalid_identity_or_time'));continue
        if allowed is not None and sid not in allowed:
            filtered+=1;continue
        if event['type']=='cost' and turn is None: continue  # cost tổng/history, không sinh lượt
        if not isinstance(sid,str) or not sid or type(turn) is not int or turn<0 or not finite(event.get('at_ms')):
            diagnostics.append(dict(line=line_number,reason='invalid_identity_or_time'));continue
        key=(sid,turn)
        row=observed.setdefault(key,dict(session_id=sid,turn=turn,model=None,assistant_done=False,
            first_at_ms=event['at_ms'],last_at_ms=event['at_ms'],source_lines=[],
            **{k:None for k in TIMES+MONEY+FLAGS}))
        if event['at_ms']<row['last_at_ms']:
            diagnostics.append(dict(line=line_number,reason='clock_regressed_file_order_used'))
        row['last_at_ms']=event['at_ms'];row['source_lines'].append(line_number)
        for source in ('timing','turn_timing'):
            values=event.get(source)
            if isinstance(values,dict):
                for k in TIMES:
                    if finite(values.get(k)): row[k]=values[k]
        if event['type']=='assistant_done':
            row['assistant_done']=True
            if isinstance(event.get('model'),str):row['model']=event['model']
        else:
            cost=event.get('cost')
            last=cost.get('last') if isinstance(cost,dict) else None
            if not isinstance(last,dict) or type(last.get('turn')) is not int or last['turn']!=turn:
                diagnostics.append(dict(line=line_number,reason='cost_turn_mismatch'));continue
            for k in MONEY:row[k]=last[k] if finite(last.get(k)) and last[k]>=0 else None
            for k in FLAGS:row[k]=last[k] if type(last.get(k)) is bool else None
            if row['model'] is None and isinstance(last.get('llm_model'),str):row['model']=last['llm_model']
            row['cost_line']=line_number
    output=template();by_id={r['owner_id']:r for r in output};mapped=set();assigned=set();bindings={}
    for mapping in mappings:
        if mapping.get('confirmed') is not True: raise ValueError('Mapping phải được xác nhận rõ')
        owner=mapping.get('owner_id');key=(mapping.get('session_id'),mapping.get('turn'))
        if not isinstance(owner,str) or not isinstance(key[0],str) or type(key[1]) is not int or owner not in by_id or owner in assigned or key in mapped:
            raise ValueError('Mapping trùng/sai mã hoặc session_id/turn')
        if allowed is not None and key[0] not in allowed:raise ValueError('Mapping ngoài phiên được chọn')
        assigned.add(owner);mapped.add(key)
        bindings[owner]=mapping
        by_id[owner].update(session_id=key[0],turn=key[1],mapping_confirmed=True)
        if key in observed:
            by_id[owner].update(observed[key]);by_id[owner]['status']='OBSERVED' if observed[key]['assistant_done'] else 'PENDING_DONE'
        else:by_id[owner]['status']='AWAITING_LOG'
    unmapped=[r for k,r in observed.items() if k not in mapped]
    for row in output+unmapped:
        row['final_to_playback_ms']=(row['playback_start_ms']-row['turn_final_ms']
            if all(finite(row[k]) for k in ('playback_start_ms','turn_final_ms')) else None)
        join_latency(row,bindings.get(row.get('owner_id'),{}),calibration if row.get('owner_id') in bindings else None)
    return dict(schema_version=2,acceptance='UNASSESSED',source_sha256=hashlib.sha256(raw).hexdigest(),
        allowed_session_ids=sorted(allowed) if allowed is not None else None,filtered_session_lines=filtered,
        rows=output,unmapped_turns=unmapped,diagnostics=diagnostics,
        note='Tiền lấy cost.last cuối, gồm bản bỏ/hedge; discarded_vnd đã nằm trong total, không cộng lại. Không tự ghép thứ tự.')


def write_private(path,result):
    path=path.absolute()
    if not path.parent.resolve().is_relative_to(PROJECT.resolve()):
        raise ValueError('Output chỉ trong project/worktree')
    # Không ghi đè hay theo symlink; snapshot mới mỗi lần đọc, không sửa log nguồn.
    descriptor=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o600)
    with os.fdopen(descriptor,'w') as file:
        json.dump(result,file,ensure_ascii=False,indent=2,allow_nan=False);file.write('\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path);parser.add_argument('--mapping',type=Path)
    parser.add_argument('--calibration',type=Path,help='JSON click bench/calibration; không mở thiết bị')
    parser.add_argument('--session-id',action='append',help='Lặp được; id phiên mới do lead cung cấp')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.input and not args.session_id:parser.error('Đọc log thật cần --session-id mới, tránh các phiên fake/test cũ')
    mappings=json.loads(args.mapping.read_text()) if args.mapping else []
    calibration_raw=args.calibration.read_bytes() if args.calibration else None
    result=collect(args.input.read_bytes() if args.input else b'',mappings,
                   json.loads(calibration_raw) if calibration_raw is not None else None,allowed_sessions=args.session_id)
    result['calibration_source_sha256']=hashlib.sha256(calibration_raw).hexdigest() if calibration_raw is not None else None
    write_private(args.out,result)


if __name__=='__main__':main()
