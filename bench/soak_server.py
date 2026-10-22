"""T5.20: app thật, Whisper thật, brain/TTS luôn giả. Chỉ chạy sau GO GPU.

Không có cờ bật brain/TTS thật. Chỉ phục vụ ảnh tự tạo trong tests/fixtures.
"""
import argparse
import ipaddress
import json
import os
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]


def describe(port=8770):
    if not 1024 <= port <= 65535:
        raise ValueError('Cổng test không hợp lệ')
    return {'host': '127.0.0.1', 'port': port, 'voice': 'real', 'brain': 'fake', 'tts': 'fake',
            'fixtures_dir': str(ROOT / 'tests/fixtures'), 'paid_api_calls': 0,
            'requires': ['T4.33', 'T5.15', 'T5.16', 'T5.17', 'T5.18', 'la-lead GO GPU'],
            'state': 'PREPARED_NOT_RUN'}


def loopback_only(event, args):
    """Audit hook trong tiến trình soak: chặn DNS/connect ra ngoài loopback, kể cả provider gọi nhầm."""
    if event == 'socket.getaddrinfo':
        host = args[0]
    elif event == 'socket.connect':
        address = args[1]
        if not isinstance(address, tuple):  # AF_UNIX nội bộ (GNOME/CUDA).
            return
        host = address[0]
    else:
        return
    if isinstance(host, bytes):
        host = host.decode('ascii')
    if host == 'localhost':
        return
    try:
        if ipaddress.ip_address(host).is_loopback:
            return
    except ValueError:
        pass
    raise PermissionError('Soak chỉ được kết nối loopback; không API/download')


def create_soak_app(port=8770):
    describe(port)
    # Cache thiếu thì fail, không tự download model.
    os.environ['HF_HUB_OFFLINE'] = '1'
    os.environ['TRANSFORMERS_OFFLINE'] = '1'
    from server.app.wiring import voice_factory, brain_factory, voice_meta
    from server.app.ws import AppConfig, create_app
    from server.app.inhibit import default_inhibit_cmd
    conf = {'voice': {'end_of_turn_silence_ms': 5000, 'half_duplex': False},
            'brain': {'policy': {'observe': False, 'memory': False}}}
    vf = voice_factory('real', tts_engine='fake', conf=conf)
    bf = brain_factory('fake', conf=conf)
    meta = voice_meta('real', conf=conf, tts_engine='fake')
    cfg = AppConfig(port=port, fixtures_dir=ROOT / 'tests/fixtures', health=meta['health'],
                    features={'barge_in': meta['barge_in']},
                    privacy={'llm': 'không gửi ra ngoài (fake soak)',
                             'tts': 'không gửi ra ngoài (fake soak)'})
    # Giữ mặc định đã duyệt, không tự chọn chặn khoá màn hình.
    cfg.inhibit_cmd = default_inhibit_cmd('suspend')
    cfg.inhibit_mode = 'suspend'
    cfg.control_token_path = None  # Không tạo/sửa token dưới ~/.config.
    return create_app(cfg, vf, bf)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8770)
    parser.add_argument('--execute', action='store_true', help='Chỉ dùng sau GO GPU và đủ bản gộp')
    args = parser.parse_args()
    if not args.execute:
        print(json.dumps(describe(args.port), ensure_ascii=False))
        return
    sys.addaudithook(loopback_only)
    import uvicorn
    uvicorn.run(create_soak_app(args.port), host='127.0.0.1', port=args.port, ws_ping_interval=None,
                ws_max_size=2_100_000, log_level='warning')


if __name__ == '__main__':
    main()
