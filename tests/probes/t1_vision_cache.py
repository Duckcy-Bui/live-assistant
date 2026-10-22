"""Test 1: Claude via ShopAIKey (Anthropic format) - image input, latency, prompt caching.
The key is read from ~/.config/shopaikey/key and never printed."""
import base64, json, os, sys, time, urllib.request, urllib.error

BASE = 'https://api.shopaikey.com'
KEY = open(os.path.expanduser('~/.config/shopaikey/key')).read().strip()
MODEL = sys.argv[1] if len(sys.argv) > 1 else 'claude-sonnet-5-5'
IMG = base64.b64encode(open(os.path.join(os.path.dirname(__file__), '..', 'fixtures', 'terminal-error.jpg'), 'rb').read()).decode()

# A stable system prompt long enough to be cacheable (well above the minimum prefix).
SYSTEM = ('Bạn là trợ lý làm việc trực tiếp bằng giọng nói. Trả lời ngắn gọn bằng tiếng Việt, 1-3 câu, '
          'vì câu trả lời sẽ được đọc thành tiếng. ') + ('Quy tắc nền: quan sát màn hình người dùng, '
          'mô tả vị trí bằng lời, không đoán khi không chắc. ' * 120)


def call(question):
    body = {
        'model': MODEL, 'max_tokens': 400,
        'system': [{'type': 'text', 'text': SYSTEM, 'cache_control': {'type': 'ephemeral'}}],
        'messages': [{'role': 'user', 'content': [
            {'type': 'image', 'source': {'type': 'base64', 'media_type': 'image/jpeg', 'data': IMG}},
            {'type': 'text', 'text': question}]}],
    }
    req = urllib.request.Request(BASE + '/v1/messages', data=json.dumps(body).encode(), method='POST', headers={
        'Authorization': 'Bearer ' + KEY, 'x-api-key': KEY, 'anthropic-version': '2023-06-01',
        'content-type': 'application/json'})
    t0 = time.monotonic()
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            data = json.loads(r.read())
    except urllib.error.HTTPError as e:
        print('HTTP', e.code, e.read()[:500].decode('utf-8', 'replace'))
        return None
    dt = time.monotonic() - t0
    text = ''.join(b.get('text', '') for b in data.get('content', []) if b.get('type') == 'text')
    print(f'model={data.get("model")} stop={data.get("stop_reason")} latency={dt:.2f}s')
    print('usage', json.dumps(data.get('usage')))
    print('answer:', text.strip()[:400])
    return data


print('--- call 1 (cache write expected)')
call('Trên màn hình đang có gì? Có lỗi gì không?')
print('--- call 2 (cache read expected)')
call('Lệnh nào bị lỗi và nên sửa thế nào?')
