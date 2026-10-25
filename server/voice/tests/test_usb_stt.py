"""Test /stt (L-61, docs/spike/android-stt-usb.md): uvicorn thật ở 127.0.0.1 cổng tạm, VAD thật, STT giả (không GPU).
Không gọi API, không dùng âm thật của người: chỉ fixture tổng hợp tests/fixtures/tts."""
import asyncio
import json
import logging
import os
import socket
import stat
from pathlib import Path

import numpy as np
import pytest
from conftest import load16k, to_pcm16
from server.voice.tests.wait_helpers import TEST_WAIT_S, completed
from test_session import SENT, ScriptedModel
from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed, InvalidStatus

from server.voice import usb_stt as U
from server.voice.config import SttConfig, VoiceConfig
from server.voice.stt import Stt

PROMPTS = {'chung': 'Live Assistant, micro.', 'code': 'Python, commit, branch.'}


def free_port() -> int:
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


class Rig:
    def __init__(self, tmp_path, texts=('Câu thứ nhất.',), fail_stt=False, **kw):
        self.port = free_port()
        self.token_path = tmp_path / 'cfg' / 'stt-usb.token'
        self.manifest = tmp_path / 'manifest.toml'
        self.manifest.write_text('version = 1\ndefault_profile = "chung"\n' + ''.join(
            f'[profiles.{k}]\nname = "{k}"\nsystem_prompt = "{k}.md"\ninitial_prompt = "{v}"\n' for k, v in PROMPTS.items()),
            encoding='utf-8')
        self.model = ScriptedModel(texts)
        self.fail_stt = fail_stt
        self.kw = kw

    def stt(self, _cfg):
        if self.fail_stt:
            raise RuntimeError('không có GPU')
        return Stt(SttConfig(), model=self.model)

    async def __aenter__(self):
        self.stop = await U.start_usb_stt(VoiceConfig(), port=self.port, token_path=self.token_path,
                                          manifest=self.manifest, stt_factory=self.stt, **self.kw)
        self.token = U.ensure_token(self.token_path)
        return self

    async def __aexit__(self, *a):
        await self.stop()

    def connect(self, token=None, headers=None):
        h = {U.TOKEN_HEADER: self.token if token is None else token, **(headers or {})}
        return connect(f'ws://127.0.0.1:{self.port}/stt', additional_headers=h, max_size=None)


async def hello(ws, profile='chung'):
    await ws.send(json.dumps({'type': 'hello', 'proto': 1, 'profile': profile, 'client': 'test'}))
    return json.loads(await completed(ws.recv()))


async def send_audio(ws, x: np.ndarray):
    pcm = to_pcm16(x)
    for i in range(0, len(pcm), 1280):          # khung 40 ms như điện thoại
        await ws.send(pcm[i:i + 1280])


async def recv_until(ws, kind, timeout=TEST_WAIT_S):
    got = []
    async with asyncio.timeout(timeout):  # deadline tổng, không cộng thêm hạn cho mỗi frame
        while True:
            m = json.loads(await ws.recv())
            got.append(m)
            if m['type'] == kind:
                return got


def silence(sec):
    return np.zeros(int(sec * 16000), np.float32)


# ---------- token, bắt tay ----------

def test_ensure_token_tao_600_dung_lai_va_tu_choi_quyen_long(tmp_path):
    p = tmp_path / 'd' / 'tok'
    t = U.ensure_token(p)
    assert len(t) >= 32 and U.ensure_token(p) == t
    assert stat.S_IMODE(os.stat(p).st_mode) == 0o600 and stat.S_IMODE(os.stat(p.parent).st_mode) == 0o700
    os.chmod(p, 0o644)
    with pytest.raises(U.TokenError) as e:
        U.ensure_token(p)
    assert t not in str(e.value)
    os.chmod(p, 0o600)
    link = tmp_path / 'd' / 'link'
    link.symlink_to(p)
    with pytest.raises(U.TokenError):
        U.ensure_token(link)


def test_check_handshake():
    ok = {'host': '127.0.0.1:8771', U.TOKEN_HEADER: 'x' * 40}
    assert U.check_handshake(ok, 'x' * 40, 8771) is None
    assert U.check_handshake({**ok, 'origin': 'http://127.0.0.1:8770'}, 'x' * 40, 8771) == 'browser'
    assert U.check_handshake({**ok, 'sec-fetch-site': 'same-origin'}, 'x' * 40, 8771) == 'browser'
    assert U.check_handshake({**ok, 'host': 'localhost:8771'}, 'x' * 40, 8771) == 'host'
    assert U.check_handshake({'host': '127.0.0.1:8771'}, 'x' * 40, 8771) == 'no_token'
    assert U.check_handshake({**ok, U.TOKEN_HEADER: 'y' * 40}, 'x' * 40, 8771) == 'bad_token'


@pytest.mark.parametrize('token,headers', [('sai' * 12, None), (None, {'Origin': 'http://127.0.0.1:8770'})])
def test_tu_choi_bat_tay_403(tmp_path, token, headers):
    async def go():
        async with Rig(tmp_path) as r:
            with pytest.raises(InvalidStatus) as e:
                async with r.connect(token=token, headers=headers):
                    pass
            return e.value.response.status_code
    assert asyncio.run(go()) == 403


# ---------- nhận dạng ----------

def test_cau_chot_sau_im_l17_va_prompt_ho_so(tmp_path, caplog):
    caplog.set_level(logging.INFO)

    async def go():
        async with Rig(tmp_path) as r, r.connect() as ws:
            ready = await hello(ws, profile='code')
            await send_audio(ws, silence(0.3))
            await send_audio(ws, load16k(SENT))
            await send_audio(ws, silence(5.5))
            got = await recv_until(ws, 'final')
            await ws.send(json.dumps({'type': 'bye'}))
            return ready, got, r.model.prompts
    ready, got, prompts = asyncio.run(go())
    assert ready == {'type': 'ready', 'proto': 1, 'model': SttConfig().model, 'silence_ms': 5000,
                     'commit_words': ['xong', 'hết']}
    kinds = [m['type'] for m in got]
    assert kinds[0] == 'speech' and 'pending' in kinds
    final = got[-1]
    assert final['text'] == 'Câu thứ nhất.' and final['by'] == 'silence' and final['turn'] == got[0]['turn']
    assert prompts and all(p == PROMPTS['code'] for p in prompts)
    assert 'Câu thứ nhất' not in caplog.text, 'không log chữ'


def test_commit_bang_nut_va_listen_false_bo_am(tmp_path):
    async def go():
        async with Rig(tmp_path, texts=['Câu gửi bằng nút.']) as r, r.connect() as ws:
            await hello(ws)
            await ws.send(json.dumps({'type': 'listen', 'on': False}))
            await send_audio(ws, load16k(SENT))                 # không nghe: bỏ
            await send_audio(ws, silence(1.0))
            await ws.send(json.dumps({'type': 'listen', 'on': True}))
            await send_audio(ws, silence(0.3))
            await send_audio(ws, load16k(SENT))
            await send_audio(ws, silence(1.0))
            await ws.send(json.dumps({'type': 'commit'}))
            got = await recv_until(ws, 'final')
            return got, len(r.model.prompts)
    got, n_stt = asyncio.run(go())
    assert [m['type'] for m in got].count('speech') == 1
    assert got[-1]['by'] == 'key' and got[-1]['text'] == 'Câu gửi bằng nút.'


def test_loi_chot_gui_ngay(tmp_path):
    async def go():
        async with Rig(tmp_path, texts=['Mở file README. Xong.']) as r, r.connect() as ws:
            await hello(ws)
            await send_audio(ws, silence(0.3))
            await send_audio(ws, load16k(SENT))
            await send_audio(ws, silence(1.0))
            return await recv_until(ws, 'final')
    got = asyncio.run(go())
    assert got[-1]['by'] == 'word' and got[-1]['text'] == 'Mở file README.'


# ---------- giới hạn ----------

async def _close_code(ws):
    with pytest.raises(ConnectionClosed) as e:
        async with asyncio.timeout(TEST_WAIT_S):
            for _ in range(50):
                await ws.recv()
    return e.value.rcvd.code


@pytest.mark.parametrize('first', [b'\x00\x00', json.dumps({'type': 'listen', 'on': True}),
                                   json.dumps({'type': 'hello', 'proto': 2})])
def test_khung_dau_phai_la_hello(tmp_path, first):
    async def go():
        async with Rig(tmp_path) as r, r.connect() as ws:
            await ws.send(first)
            return await _close_code(ws)
    assert asyncio.run(go()) == U.CLOSE_BAD_FRAME


@pytest.mark.parametrize('frame', [b'\x00' * (U.MAX_BINARY + 2), b'\x00' * 641, json.dumps({'type': 'la'})])
def test_khung_sai_sau_hello(tmp_path, frame):
    async def go():
        async with Rig(tmp_path) as r, r.connect() as ws:
            await hello(ws)
            await ws.send(frame)
            return await _close_code(ws)
    assert asyncio.run(go()) == U.CLOSE_BAD_FRAME


# review la-brain a023d7f: khung text đo theo byte UTF-8; khung âm phải 640..8000 byte; proto phải là int
@pytest.mark.parametrize('frame', [json.dumps({'type': 'ping', 'x': 'ặ' * 1400}, ensure_ascii=False),   # 1400 ký tự, > 4 KB UTF-8
                                   b'', b'\x00\x00', b'\x00' * 638])
def test_review_khung_text_theo_byte_va_khung_am_toi_thieu(tmp_path, frame):
    async def go():
        async with Rig(tmp_path) as r, r.connect() as ws:
            await hello(ws)
            await ws.send(frame)
            return await _close_code(ws)
    assert asyncio.run(go()) == U.CLOSE_BAD_FRAME


@pytest.mark.parametrize('proto', [True, '1', 1.0])
def test_review_proto_phai_la_so_nguyen(tmp_path, proto):
    async def go():
        async with Rig(tmp_path) as r, r.connect() as ws:
            await ws.send(json.dumps({'type': 'hello', 'proto': proto}))
            return await _close_code(ws)
    assert asyncio.run(go()) == U.CLOSE_BAD_FRAME


def test_review_gioi_han_so_khung(tmp_path):
    async def go():
        async with Rig(tmp_path) as r, r.connect() as ws:
            await hello(ws)
            for _ in range(U.MAX_FRAMES_WINDOW + 1):             # khung tối thiểu gửi dồn: chặn theo số khung
                await ws.send(b'\x00' * U.MIN_BINARY)
            return await _close_code(ws)
    assert asyncio.run(go()) == U.CLOSE_TOO_FAST


def test_am_nhanh_hon_hai_lan_thoi_gian_thuc(tmp_path):
    async def go():
        async with Rig(tmp_path) as r, r.connect() as ws:
            await hello(ws)
            for _ in range(int(21 / 0.25)):                      # 21 s âm gửi ngay: > 2 × 10 s
                await ws.send(b'\x00' * U.MAX_BINARY)
            return await _close_code(ws)
    assert asyncio.run(go()) == U.CLOSE_TOO_FAST


def test_mot_ket_noi_mot_luc_va_het_han_im(tmp_path):
    async def go():
        async with Rig(tmp_path, idle_s=0.5) as r:
            async with r.connect() as ws1:
                await hello(ws1)
                async with r.connect() as ws2:
                    busy = await _close_code(ws2)
                idle = await _close_code(ws1)
            async with r.connect() as ws3:                      # đã nhả: nối lại được
                ready = await hello(ws3)
                for _ in range(4):                              # ping giữ kết nối quá hạn im 0,5 s
                    await asyncio.sleep(0.3)
                    await ws3.send(json.dumps({'type': 'ping'}))
                await ws3.send(json.dumps({'type': 'bye'}))
                bye = await _close_code(ws3)
            return busy, idle, ready['type'], bye
    assert asyncio.run(go()) == (U.CLOSE_BUSY, U.CLOSE_IDLE, 'ready', 1000)


def test_khong_co_stt_dong_4503(tmp_path):
    async def go():
        async with Rig(tmp_path, fail_stt=True) as r, r.connect() as ws:
            await ws.send(json.dumps({'type': 'hello', 'proto': 1}))
            return await _close_code(ws)
    assert asyncio.run(go()) == U.CLOSE_STT


def test_chi_nghe_127_0_0_1(tmp_path):
    async def go():
        async with Rig(tmp_path) as r:
            lan = [a[4][0] for a in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
                   if not a[4][0].startswith('127.')]
            if not lan:
                return None
            try:
                _, w = await asyncio.wait_for(asyncio.open_connection(lan[0], r.port), 1)
                w.close()
                return 'mở'
            except (OSError, asyncio.TimeoutError):
                return 'đóng'
    assert asyncio.run(go()) in (None, 'đóng')


# ---------- review la-brain dd0aae3 P2-2: bind 8771 lỗi không được giết máy chủ chính ----------

BIND_LOI = r'''
import asyncio, sys
from unittest.mock import AsyncMock, patch
sys.path.insert(0, sys.argv[1])
from server.voice import usb_stt as U
from server.voice.config import VoiceConfig

async def main_khac():                      # việc của máy chủ chính đang chạy song song
    await asyncio.sleep(0.2)
    print('MAIN_CON_SONG', flush=True)

async def run():
    loop = asyncio.get_running_loop()
    viec = asyncio.create_task(main_khac())
    with patch.object(U, 'ensure_token', return_value='fixture-khong-bi-mat-0123456789012345'), \
         patch.object(U, 'load_prompts', return_value=({'chung': 'x'}, 'chung')), \
         patch.object(loop, 'create_server', AsyncMock(side_effect=OSError(98, 'fixture cổng bận'))):
        try:
            await U.start_usb_stt(VoiceConfig(), port=8771)
            print('KHONG_LOI', flush=True)
        except Exception as e:              # lỗi thường: hook của máy chủ bắt được
            print('LOI', type(e).__name__, flush=True)
    await viec
    print('MAIN_XONG', flush=True)

asyncio.run(run())
'''


def test_bind_loi_la_loi_thuong_may_chu_chinh_song(tmp_path):
    """Không mở cổng thật: loop.create_server bị patch ném OSError 98 (như probe stt_hook_bind_failure_probe.py)."""
    import subprocess
    import sys
    p = tmp_path / 'bind_loi.py'
    p.write_text(BIND_LOI, encoding='utf-8')
    r = subprocess.run([sys.executable, str(p), str(Path(__file__).resolve().parents[3])], capture_output=True,
                       text=True, timeout=20)
    assert r.returncode == 0, f'tiến trình thoát {r.returncode} (SystemExit lọt ra ngoài task)'
    assert r.stdout.split('\n')[:3] == ['LOI RuntimeError', 'MAIN_CON_SONG', 'MAIN_XONG']
    assert 'fixture-khong-bi-mat' not in r.stdout + r.stderr


def test_rejected_log_rule_metrics_without_text_or_prompt(tmp_path, caplog):
    caplog.set_level(logging.INFO, logger=U.__name__)
    text = 'từ từ từ từ'

    async def go():
        async with Rig(tmp_path, texts=[text]) as r, r.connect() as ws:
            await hello(ws, profile='code')
            await send_audio(ws, silence(0.3))
            await send_audio(ws, load16k(SENT))
            await send_audio(ws, silence(5.5))
            return (await recv_until(ws, 'rejected'))[-1]
    rejected = asyncio.run(go())
    # Không đổi giao thức gửi điện thoại; chi tiết chỉ nằm trong log PC.
    assert set(rejected) == {'type', 'turn', 'reason'}
    assert rejected['reason'] == 'hallucination'
    records = [r for r in caplog.records if r.name == U.__name__ and r.message.startswith('/stt rejected ')]
    assert len(records) == 1
    d = json.loads(records[0].message.removeprefix('/stt rejected '))
    assert d['reason'] == 'hallucination' and d['rule'] == 'run'
    assert d['word_count'] == 4 and d['avg_logprob'] == -0.2
    assert d['audio_ms'] > 300 and d['stt_source'] in ('full', 'early')
    assert d['compression_ratio_max'] == 2.4 and d['prompt_echo_words'] == 5
    assert text not in caplog.text and PROMPTS['code'] not in caplog.text
