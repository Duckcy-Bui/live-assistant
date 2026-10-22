"""T1.2: thử các model TTS tiếng Việt qua ShopAIKey, đo độ trễ ra tiếng và ước tính chi phí.

Key chỉ đọc qua [tts].key_path của config/config.toml (L-42: ~/.config/shopaikey/live-assistant.key), không bao giờ in ra.
Kết quả: tests/fixtures/tts/<model>__<voice>__<câu>.mp3 và tests/fixtures/tts/manifest.json.

Chạy:  .venv/bin/python server/voice/spike/tts_probe.py --plan main      (chỉ in kế hoạch + ước tính, không gọi API)
       .venv/bin/python server/voice/spike/tts_probe.py --plan main --run
"""
import argparse, base64, json, os, subprocess, sys, time, urllib.error, urllib.request
from pathlib import Path

BASE = 'https://api.shopaikey.com'
ROOT = Path(__file__).resolve().parents[3]
OUT = ROOT / 'tests/fixtures/tts'
MANIFEST = OUT / 'manifest.json'
VND_PER_USD = 3250  # tỷ giá credit của shop: 3.250đ = $1 credit

SENTENCES = {
    's0': 'Bạn mở file README rồi chạy lệnh npm install nhé.',
    's1': 'Lỗi này do biến môi trường PATH chưa có thư mục node_modules, bạn kiểm tra lại file config nhé.',
    's2': 'Mình thấy trên màn hình đang mở VS Code, con trỏ đang ở dòng 42 trong hàm handleSubmit.',
    's3': 'Bạn commit rồi push lên branch feature, sau đó tạo pull request trên GitHub.',
    's4': 'Docker container bị crash vì thiếu RAM, thử tăng memory limit lên hai gigabyte xem sao.',
    's5': 'Cái API này trả về JSON, bạn parse response rồi lấy trường data ra là được.',
}

# Giá USD / 1M đơn vị theo https://api.shopaikey.com/pricing (đã nhân hệ số nhóm).
# OpenAI tts-1*: theo ký tự. gpt-4o-mini-tts: token audio ra (~1250 token/phút).
# Gemini TTS: token audio ra (25 token/giây), lấy từ usageMetadata. MiniMax: theo ký tự.
PRICE = {
    'tts-1': ('char', 18), 'tts-1-hd': ('char', 36),
    'gpt-4o-mini-tts': ('oa_audio', 14.4),
    'gemini-2.5-flash-preview-tts': ('gem', 3, 52.5),
    'gemini-3.1-flash-tts-preview': ('gem', 4.5, 75),
    'gemini-2.5-pro-preview-tts': ('gem', 6, 97.5),
    'speech-2.8-turbo': ('char', 480), 'speech-2.8-hd': ('char', 672),
    'speech-02-turbo': ('char', 384), 'speech-02-hd': ('char', 672),
}

OA_INSTRUCTIONS = 'Nói tiếng Việt giọng miền Bắc, tự nhiên, rõ ràng, tốc độ vừa phải. Từ tiếng Anh kỹ thuật đọc theo kiểu tiếng Anh.'

PLANS = {
    # So sánh giọng: cùng câu s0 cho mọi giọng.
    'main': [('gpt-4o-mini-tts', v, 's0') for v in ('coral', 'nova', 'sage', 'ash')]
            + [('tts-1', v, 's0') for v in ('nova', 'alloy', 'onyx')]
            + [('tts-1-hd', v, 's0') for v in ('nova', 'shimmer')]
            + [('gemini-2.5-flash-preview-tts', v, 's0') for v in ('Kore', 'Aoede', 'Puck', 'Charon')]
            + [('gemini-3.1-flash-tts-preview', v, 's0') for v in ('Kore', 'Puck', 'Leda')]
            + [('gemini-2.5-pro-preview-tts', 'Kore', 's0')],
    # Thêm câu cho bộ test Whisper (ít giọng, model rẻ).
    'whisper': [(m, v, s) for (m, v) in (('gpt-4o-mini-tts', 'coral'), ('tts-1', 'nova'),
                                         ('gemini-2.5-flash-preview-tts', 'Kore'))
                for s in ('s1', 's2', 's3', 's4', 's5')],
    'minimax': [('speech-2.8-turbo', 'Vietnamese_kindhearted_girl', 's0')],
}


def key():
    from server.voice.config import REPO_ROOT, load_voice_config
    from server.voice.tts.base import read_shop_key
    return read_shop_key(load_voice_config(REPO_ROOT / 'config/config.toml').tts.key_path)


def billing_usage_usd():
    req = urllib.request.Request(BASE + '/v1/dashboard/billing/usage', headers={'Authorization': 'Bearer ' + key()})
    return json.load(urllib.request.urlopen(req, timeout=20))['total_usage'] / 100


def estimate(model, text, dur_s=4.5, usage=None):
    p = PRICE[model]
    if p[0] == 'char':
        usd = len(text) * p[1] / 1e6
    elif p[0] == 'oa_audio':
        usd = dur_s / 60 * 1250 * p[1] / 1e6
    else:
        inp = (usage or {}).get('promptTokenCount', len(text) // 3)
        out = (usage or {}).get('candidatesTokenCount', int(dur_s * 25))
        usd = (inp * p[1] + out * p[2]) / 1e6
    return usd


def duration(path):
    r = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', str(path)],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0)


def tts_openai(model, voice, text, dest):
    body = {'model': model, 'input': text, 'voice': voice, 'response_format': 'mp3'}
    if model == 'gpt-4o-mini-tts':
        body['instructions'] = OA_INSTRUCTIONS
    req = urllib.request.Request(BASE + '/v1/audio/speech', data=json.dumps(body).encode(), method='POST',
                                 headers={'Authorization': 'Bearer ' + key(), 'content-type': 'application/json'})
    t0 = time.monotonic(); first = None; buf = bytearray()
    with urllib.request.urlopen(req, timeout=120) as r:
        ctype = r.headers.get('content-type', '')
        while chunk := r.read1(4096):
            if first is None:
                first = time.monotonic() - t0
            buf += chunk
    total = time.monotonic() - t0
    if 'json' in ctype or 'text' in ctype:
        raise RuntimeError(f'không phải audio: {bytes(buf[:200])!r}')
    dest.write_bytes(buf)
    return first, total, None


def tts_gemini(model, voice, text, dest):
    body = {'contents': [{'parts': [{'text': text}]}],
            'generationConfig': {'responseModalities': ['AUDIO'],
                                 'speechConfig': {'voiceConfig': {'prebuiltVoiceConfig': {'voiceName': voice}}}}}
    url = f'{BASE}/v1beta/models/{model}:streamGenerateContent?alt=sse'
    req = urllib.request.Request(url, data=json.dumps(body).encode(), method='POST',
                                 headers={'x-goog-api-key': key(), 'content-type': 'application/json'})
    t0 = time.monotonic(); first = None; pcm = bytearray(); usage = None; rate = 24000
    with urllib.request.urlopen(req, timeout=120) as r:
        for raw in r:
            line = raw.decode('utf-8', 'replace').strip()
            if not line.startswith('data:'):
                continue
            ev = json.loads(line[5:].strip() or '{}')
            usage = ev.get('usageMetadata') or usage
            for c in ev.get('candidates', []):
                for part in c.get('content', {}).get('parts', []):
                    d = part.get('inlineData')
                    if d and d.get('data'):
                        if first is None:
                            first = time.monotonic() - t0
                        if 'rate=' in d.get('mimeType', ''):
                            rate = int(d['mimeType'].split('rate=')[1].split(';')[0])
                        pcm += base64.b64decode(d['data'])
    total = time.monotonic() - t0
    if not pcm:
        raise RuntimeError('không có audio trong phản hồi')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 's16le', '-ar', str(rate), '-ac', '1', '-i', '-',
                    '-b:a', '64k', str(dest)], input=bytes(pcm), check=True)
    return first, total, usage


def run_one(model, voice, sid):
    text = SENTENCES[sid]
    dest = OUT / f'{model}__{voice}__{sid}.mp3'
    fn = tts_gemini if model.startswith('gemini') else tts_openai
    try:
        first, total, usage = fn(model, voice, text, dest)
    except urllib.error.HTTPError as e:
        return {'model': model, 'voice': voice, 'sid': sid, 'error': f'HTTP {e.code} {e.read()[:300]!r}'}
    except Exception as e:  # noqa: BLE001 - spike, ghi lỗi để báo cáo
        return {'model': model, 'voice': voice, 'sid': sid, 'error': repr(e)[:300]}
    dur = duration(dest)
    usd = estimate(model, text, dur, usage)
    return {'model': model, 'voice': voice, 'sid': sid, 'text': text, 'file': dest.name,
            'ttfb_s': round(first, 2), 'total_s': round(total, 2), 'audio_s': round(dur, 2),
            'usage': usage, 'est_usd': round(usd, 6), 'est_vnd': round(usd * VND_PER_USD, 1)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--plan', required=True, choices=PLANS)
    ap.add_argument('--run', action='store_true')
    ap.add_argument('--max-vnd', type=float, default=2000, help='dừng nếu tổng ước tính vượt mức này')
    a = ap.parse_args()
    items = PLANS[a.plan]
    est = sum(estimate(m, SENTENCES[s]) for m, _, s in items) * VND_PER_USD
    print(f'plan={a.plan} số file={len(items)} ước tính≈{est:.0f}đ')
    if not a.run:
        for it in items:
            print('  ', *it)
        return
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text()) if MANIFEST.exists() else []
    done = {(r['model'], r['voice'], r['sid']) for r in manifest if 'error' not in r}
    u0 = billing_usage_usd(); spent = 0.0
    for m, v, s in items:
        if (m, v, s) in done:
            continue
        if spent * VND_PER_USD > a.max_vnd:
            print('dừng: chạm mức chi'); break
        r = run_one(m, v, s)
        spent += r.get('est_usd', 0)
        manifest = [x for x in manifest if (x['model'], x['voice'], x['sid']) != (m, v, s)] + [r]
        MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=1))
        print({k: r.get(k) for k in ('model', 'voice', 'sid', 'ttfb_s', 'total_s', 'audio_s', 'est_vnd', 'error')}, flush=True)
    u1 = billing_usage_usd()
    print(f'ước tính đợt này≈{spent * VND_PER_USD:.0f}đ; billing delta (cả team dùng chung key)≈{(u1 - u0) * VND_PER_USD:.0f}đ')


if __name__ == '__main__':
    sys.exit(main())
