"""Vector fixture Android history, oracle PC thật; không model/âm thanh/mạng.

python3 android/tools/sinh_mau_history_da_doc.py [--check]
Chỉ trường hợp ACK hết đoạn hoặc không có played_ms: Android chưa có mốc nghe một phần.
Không coi kết quả này là bằng chứng tiếng loa, Android runtime hay bộ nhớ qua buổi.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from server.voice.speaker import SpeechStream, _Seg  # noqa: E402
from server.voice.textnorm import SentenceSplitter, for_tts  # noqa: E402

TARGET = ROOT / 'android/app/src/test/resources/brain/spoken-history-v1.json'
SOURCES = ['server/voice/speaker.py', 'server/voice/textnorm.py', 'server/brain/session.py',
           'android/tools/sinh_mau_history_da_doc.py']


def build():
    cases = []
    for name, text in [
        ('plain', 'Câu một. Câu hai. Câu ba. '),
        ('markdown', 'Mở **README** trước. Chạy `npm test` sau. '),
        ('empty_piece', '**__**\nCâu thật. Câu tiếp. '),
        ('numbers', 'Giá là 1 000 đồng. Dung lượng 5 GB. '),
    ]:
        for chunk in (1, 3, 0):
            pieces = [text] if not chunk else [text[i:i+chunk] for i in range(0, len(text), chunk)]
            split = SentenceSplitter()
            raw = []
            for delta in pieces:
                raw.extend(split.feed(delta))
            raw.extend(split.flush())
            raw = [r for r in raw if for_tts(r)]
            for finish, count in [('end', len(raw)), ('cancel', 0), ('cancel', 1), ('error', 1)]:
                segs = [_Seg(i, r, for_tts(r), client='end' if i < count else 'start',
                             samples=24000) for i, r in enumerate(raw)]
                spoken, played = SpeechStream._spoken(SimpleNamespace(segs=segs, rate=24000))
                assert played == count
                cases.append(dict(id=f'{name}/{chunk}/{finish}/{count}', deltas=pieces,
                                  raw_segments=raw, ack_count=count, finish=finish,
                                  spoken_text=spoken, played=played))
    # PC có played_ms thì ước một phần câu; KHÔNG dùng vector đó để ép Android suy đoán từ onStart.
    return dict(schema=1, scope='completed_segments_only_no_played_ms',
                sources={p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in SOURCES},
                cases=cases)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    data = (json.dumps(build(), ensure_ascii=False, indent=2) + '\n').encode()
    if args.check:
        if TARGET.read_bytes() != data:
            raise SystemExit('VECTOR_MISMATCH')
    else:
        TARGET.parent.mkdir(parents=True, exist_ok=True)
        TARGET.write_bytes(data)
    print(f'ORACLE_MATCH cases={len(build()["cases"])} sha256={hashlib.sha256(data).hexdigest()}')


if __name__ == '__main__':
    main()
