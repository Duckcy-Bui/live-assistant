"""T5.72: cắt câu đầu và đọc số không làm vỡ số hay đơn vị (first_clause_min_chars 25, first_segment_max_chars 60)."""
import pytest

from server.voice.config import TtsConfig
from server.voice.textnorm import SentenceSplitter, for_tts

CFG = TtsConfig()


def cut(text: str, step: int | None = None) -> list[str]:
    sp = SentenceSplitter(CFG.first_clause_min_chars, first_max_chars=CFG.first_segment_max_chars)
    out = []
    if step:
        for i in range(0, len(text), step):
            out += sp.feed(text[i:i + step])
    else:
        out += sp.feed(text)
    return out + sp.flush()


@pytest.mark.parametrize('n', range(48, 64))
def test_hard_cut_never_splits_number_or_unit(n):
    """T5.72 SỬA: cắt cứng (câu đầu > 2 × 60, không dấu phẩy) không tách '1 000 | 000', '1 | 000 000', '5 | GB',
    '87,5 | phần trăm' dù số rơi vào đúng chỗ ký tự thứ 60."""
    tail = ' nên chưa cài thêm được gói mô hình lớn kia đâu bạn ơi nhé nhé nhé nhé nhé nhé nhé nhé. Dọn bớt.'
    for num in ('1 000 000 dòng', '5 GB trống', '87,5 phần trăm', '12 500 đồng'):
        text = ('ab ' * 30)[:n - 1].rstrip() + ' ' + num + tail     # số bắt đầu quanh ký tự thứ n
        segs = cut(text)
        assert len(segs[0]) <= CFG.first_segment_max_chars
        head = num.split()[0]
        assert not segs[0].endswith(head) and not any(segs[0].endswith(' ' + g) for g in num.split()[:-1]), segs[:2]
        assert any(num in seg for seg in segs[:2]), segs[:2]          # số và đơn vị nằm trọn trong một đoạn


@pytest.mark.parametrize('text,spoken', [
    ('Bảng có 1 000 000 dòng.', 'Bảng có một triệu dòng.'),
    ('Có 1 000, rồi 2 000 000!', 'Có một nghìn, rồi hai triệu!'),
    ('Còn 12 500 đồng.', 'Còn mười hai nghìn năm trăm đồng.'),       # khoảng trắng không ngắt
    ('Ổ 3 000 GB.', 'Ổ ba nghìn ghi ga bai.'),
    ('Năm 2024 có 100 người.', 'Năm hai nghìn không trăm hai mươi tư có một trăm người.'),   # không ghép nhầm
    ('Lúc 9:30 có 2 000 người.', 'Lúc chín giờ ba mươi có hai nghìn người.'),
])
def test_space_grouped_thousands_read_as_one_number(text, spoken):
    assert for_tts(text) == spoken


@pytest.mark.parametrize('text', ['Số 1 000 0000', 'trang 12 345 678 9'])
def test_ambiguous_space_digits_left_as_before(text):
    """Nhóm sau không đúng 3 chữ số: không đoán là nhóm nghìn."""
    assert 'triệu' not in for_tts(text)
