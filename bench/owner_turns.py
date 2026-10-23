"""G2: chỉ đọc JSONL T5.50, ghép bảng R1-A..R3-J bằng mapping đã xác nhận. Không mạng."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parents[1] if ROOT.parent.name == '.worktrees' else ROOT
TIMES = ('speech_end_ms','turn_final_ms','tts_first_byte_ms','playback_start_ms',
         'output_latency_ms','device_roundtrip_ms','client_stopped_ms','client_stop_rx_ms',
         'client_silent_ms','client_audible_silent_ms')
MONEY = ('llm_vnd','tts_vnd','discarded_vnd','total_vnd','input_tokens','output_tokens')
FLAGS = ('estimated','unknown','completed','tts_text_sent')


def finite(value):
    return type(value) in (int,float) and math.isfinite(value)


def template():
    with (ROOT/'tests/fixtures/g2/owner-turns.csv').open(newline='') as file:
        return [dict(owner_id=r['id'],session_id=None,turn=None,status='UNRUN',
                     model=None,**{k:None for k in TIMES+MONEY+FLAGS}) for r in csv.DictReader(file)]


def collect(raw, mappings=()):
    """raw=bytes, cuối dòng chưa đủ được giữ PENDING, không đoán JSON bị cắt."""
    observed, diagnostics = {}, []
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
    output=template();by_id={r['owner_id']:r for r in output};mapped=set();assigned=set()
    for mapping in mappings:
        if mapping.get('confirmed') is not True: raise ValueError('Mapping phải được xác nhận rõ')
        owner=mapping.get('owner_id');key=(mapping.get('session_id'),mapping.get('turn'))
        if owner not in by_id or owner in assigned or key in mapped or not isinstance(key[0],str) or type(key[1]) is not int:
            raise ValueError('Mapping trùng/sai mã hoặc session_id/turn')
        assigned.add(owner);mapped.add(key)
        by_id[owner].update(session_id=key[0],turn=key[1],mapping_confirmed=True)
        if key in observed:
            by_id[owner].update(observed[key]);by_id[owner]['status']='OBSERVED' if observed[key]['assistant_done'] else 'PENDING_DONE'
        else:by_id[owner]['status']='AWAITING_LOG'
    for row in output:
        row['final_to_playback_ms']=(row['playback_start_ms']-row['turn_final_ms']
            if all(finite(row[k]) for k in ('playback_start_ms','turn_final_ms')) else None)
    return dict(schema_version=1,acceptance='UNASSESSED',source_sha256=hashlib.sha256(raw).hexdigest(),
        rows=output,unmapped_turns=[r for k,r in observed.items() if k not in mapped],diagnostics=diagnostics,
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
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    mappings=json.loads(args.mapping.read_text()) if args.mapping else []
    result=collect(args.input.read_bytes() if args.input else b'',mappings)
    write_private(args.out,result)


if __name__=='__main__':main()
