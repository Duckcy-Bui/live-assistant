"""A3 (la-voice): sinh mẫu kiểm chéo cho CatCau.kt từ CHÍNH server/voice/textnorm.py SentenceSplitter (cấu hình máy tính:
first_clause_min_chars 25, first_max_chars 60, max_chars 200, any_comma False). Mỗi chữ đưa theo mẩu 1, 3, 7 ký tự và
nguyên khối. Ghi android/app/src/test/resources/cat-cau-mau.txt (chữ tự soạn/ngẫu nhiên, không dữ liệu riêng).

    python3 android/tools/sinh_mau_cat_cau.py
"""
import random
import sys
from pathlib import Path

GOC = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(GOC))
sys.path.insert(0, str(GOC / 'server/voice/tests'))
from server.voice.textnorm import SentenceSplitter  # noqa: E402

CO_DINH = [
    'Dòng thứ nhất\nDòng thứ hai', 'Câu thứ nhất. Câu thứ hai', 'Một mệnh đề đủ dài hơn hai lăm ký tự, rồi tiếp',
    'Ừ, mình xem rồi, lỗi nằm ở dòng cấu hình cổng của máy chủ cơ sở dữ liệu đang chạy. Tiếp.',
    ('cd ' * 25) + ', ' + ('ef ' * 25) + 'xong.',
    'Tài liệu ở https://example.com/huong-dan/cai-dat/chi-tiet/phan-mot.html có giải thích kỹ cách cấu hình biến môi '
    'trường cho dự án này đấy bạn. Đọc nhé.',
    ('ab ' * 45).strip(), 'Bạn mở file README trước nhé. Sau đó chạy npm install, rồi chạy lại.\n```\nrm -rf x\n```',
    'TP. Hồ Chí Minh rất đông. Bước 1. Mở máy. Thử lại lần 2. Xong rồi.', '1. Mở app\n2. Bấm Lưu', 'Ví dụ v.v. và các thứ khác. Vd. Hà Nội.',
    'Giá là 1 000 000 đồng cho 5 GB dữ liệu, tức khoảng 87,5 phần trăm so với gói cũ mà bạn đang dùng hằng tháng nhé bạn ơi.',
    'Phiên bản v1.2 dùng file config.toml, số 3.5 không cắt.', 'Câu hỏi? Câu trả lời! Ồ… Thật sao; được.',
    '“Đã lưu.” Bạn có thể đóng hộp thoại.', '(Xong rồi!) Tiếp nhé.', '**__**\nCâu thật. ',
    'Mình xem rồi, ' + 'nội dung dài hơn sáu mươi ký tự để kiểm trần câu đầu và dấu phẩy sau, thêm chữ nữa cho dài. Hết.',
    'a' * 250, ('xin chào ' * 40).strip() + '.', 'Hai phẩy ở đây, và ở đây nữa đủ dài để cắt sớm hơn, rồi kết thúc câu.',
]
TU = ['bạn', 'mở', 'file', 'README', 'rồi', 'chạy', 'lệnh', 'nhé', 'trong', 'thư', 'mục', 'dự', 'án', 'Ừ', 'TP.',
      'Bước', '1.', '3.5', 'v.v.', 'https://example.com/a/b/c/d/e/f/g.html', 'GB', '1 000', 'Hà', 'Nội', '“Xong.”', '(ok)']
DAU = [' ', ' ', ' ', ', ', '. ', '! ', '? ', '\n', '; ', '… ']


def ngau_nhien(n: int, seed: int) -> list[str]:
    r = random.Random(seed)
    out = []
    for _ in range(n):
        s = ''
        for _ in range(r.randint(3, 60)):
            s += r.choice(TU) + r.choice(DAU)
        out.append(s.rstrip() if r.random() < 0.5 else s)
    return out


def chay(text: str, buoc: int) -> list[str]:
    sp = SentenceSplitter(25, max_chars=200, first_max_chars=60)
    out = []
    if buoc:
        for i in range(0, len(text), buoc):
            out += sp.feed(text[i:i + buoc])
    else:
        out += sp.feed(text)
    return out + sp.flush()


def esc(s: str) -> str:
    return s.replace('\\', '\\\\').replace('\n', '\\n')


if __name__ == '__main__':
    dong = []
    for text in CO_DINH + ngau_nhien(300, 570):
        for buoc in (1, 3, 7, 0):
            dong.append(f'#CASE {buoc}')
            dong.append(esc(text))
            dong += ['=' + esc(s) for s in chay(text, buoc)]
    ra = GOC / 'android/app/src/test/resources/cat-cau-mau.txt'
    ra.write_text('\n'.join(dong) + '\n', encoding='utf-8')
    print(f'{len(CO_DINH) + 300} chữ × 4 cách đưa = {sum(1 for d in dong if d.startswith("#CASE"))} ca → {ra}')
