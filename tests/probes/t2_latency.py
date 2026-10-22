"""Test 2: streaming latency (time to first text, total) per model via ShopAIKey. Key never printed."""
import json, os, sys, time, urllib.request, urllib.error

KEY = open(os.path.expanduser('~/.config/shopaikey/key')).read().strip()


def stream(model, prompt='Trả lời 1 câu tiếng Việt: thủ đô của Việt Nam là gì?'):
    body = {'model': model, 'max_tokens': 300, 'stream': True,
            'messages': [{'role': 'user', 'content': prompt}]}
    req = urllib.request.Request('https://api.shopaikey.com/v1/messages', data=json.dumps(body).encode(), method='POST',
                                 headers={'Authorization': 'Bearer ' + KEY, 'x-api-key': KEY,
                                          'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
    t0 = time.monotonic(); first = None; text = ''
    try:
        with urllib.request.urlopen(req, timeout=180) as r:
            for raw in r:
                line = raw.decode('utf-8', 'replace').strip()
                if not line.startswith('data:'):
                    continue
                ev = json.loads(line[5:].strip() or '{}')
                if ev.get('type') == 'content_block_delta' and ev['delta'].get('type') == 'text_delta':
                    if first is None:
                        first = time.monotonic() - t0
                    text += ev['delta']['text']
    except urllib.error.HTTPError as e:
        return f'{model:28} HTTP {e.code} {e.read()[:160]!r}'
    total = time.monotonic() - t0
    return f'{model:28} first_text={first if first is None else round(first, 2)}s total={total:.2f}s | {text.strip()[:60]}'


for m in (sys.argv[1:] or ['claude-haiku-4-5-20251001', 'claude-sonnet-4-6', 'claude-sonnet-5-5', 'claude-sonnet-5-5']):
    print(stream(m), flush=True)
