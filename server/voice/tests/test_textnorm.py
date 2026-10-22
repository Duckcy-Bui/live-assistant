import pytest

from server.voice.textnorm import CODE_BLOCK_SPOKEN, SentenceSplitter, for_tts


@pytest.mark.parametrize('src,want', [
    ('**Lỗi** nằm ở `node_modules`.', 'Lỗi nằm ở node modules.'),
    ('# Tiêu đề\n- mục một\n- mục hai', 'Tiêu đề mục một mục hai'),
    ('Xem [tài liệu](https://docs.python.org/3/x.html) nhé.', 'Xem tài liệu nhé.'),
    ('Mở https://github.com/abc/def?x=1 ra.', 'Mở github.com ra.'),
    ('Chạy:\n```bash\nnpm install\n```\nrồi thử lại.', f'Chạy: {CODE_BLOCK_SPOKEN}. rồi thử lại.'),
    ('Biến MAX_RETRY và hàm handle_submit.', 'Biến MAX RETRY và hàm handle submit.'),
    ('Phiên bản 3.5 của config.toml', 'Phiên bản 3.5 của config.toml'),
    ('***', ''),
])
def test_for_tts(src, want):
    assert for_tts(src) == want


def split_stream(text, step=3, **kw):
    sp = SentenceSplitter(**kw)
    out = []
    for i in range(0, len(text), step):
        out += sp.feed(text[i:i + step])
    return out + sp.flush()


def test_basic_sentences_any_chunking():
    text = 'Bạn mở file README. Rồi chạy npm install nhé! Xong chưa? Tốt.'
    want = ['Bạn mở file README.', 'Rồi chạy npm install nhé!', 'Xong chưa?', 'Tốt.']
    for step in (1, 2, 5, 100):
        assert split_stream(text, step, first_clause_min_chars=1000) == want


def test_no_cut_inside_numbers_files_versions():
    text = 'Dùng Python 3.12 với config.toml bản v1.2.3 nhé. Câu hai.'
    assert split_stream(text, first_clause_min_chars=1000) == [
        'Dùng Python 3.12 với config.toml bản v1.2.3 nhé.', 'Câu hai.']


def test_waits_for_char_after_terminator():
    sp = SentenceSplitter(first_clause_min_chars=1000)
    assert sp.feed('Phiên bản 3.') == []        # có thể là "3.5"
    assert sp.feed('5 ổn. Câu') == ['Phiên bản 3.5 ổn.']


def test_first_clause_cut_early_at_comma():
    text = 'Lỗi này do biến môi trường PATH, bạn kiểm tra lại file config, rồi chạy lại.'
    out = split_stream(text)
    assert out[0] == 'Lỗi này do biến môi trường PATH,'
    assert out[1] == 'bạn kiểm tra lại file config, rồi chạy lại.'  # chỉ cắt sớm ở câu đầu


def test_short_first_clause_not_cut():
    assert split_stream('Ừ, được rồi. Tiếp.') == ['Ừ, được rồi.', 'Tiếp.']


def test_newline_and_closers_and_semicolon():
    text = 'Bước một: mở terminal\nBước hai (tuỳ chọn.) xong; "Hết!" Cuối'
    assert split_stream(text, first_clause_min_chars=1000) == [
        'Bước một: mở terminal', 'Bước hai (tuỳ chọn.)', 'xong;', '"Hết!"', 'Cuối']


def test_long_sentence_cut_at_comma():
    text = ('a' * 50 + ', ') * 6 + 'hết.'
    out = split_stream(text, first_clause_min_chars=1000, max_chars=120)
    assert all(len(s) <= 120 for s in out)
    assert ''.join(out).replace(' ', '') == text.replace(' ', '')


def test_punctuation_only_dropped():
    assert split_stream('... ! Xin chào.') == ['Xin chào.']


# ---------- L-29 (b): câu đầu ≤ 60 ký tự ----------

LONG = ('Lỗi này xuất hiện vì biến môi trường PATH chưa có thư mục chứa lệnh npm nên terminal không tìm thấy '
        'chương trình. Bạn thêm đường dẫn vào PATH.')


@pytest.mark.parametrize('step', [1, 7, 500])
def test_first_segment_capped_at_word_boundary(step):
    out = split_stream(LONG, step, first_max_chars=60)
    assert len(out[0]) <= 60 and not out[0].endswith(' ')
    assert LONG.startswith(out[0])
    assert ' '.join(out).replace('  ', ' ') == LONG       # không mất chữ nào
    assert all(len(x) > 0 for x in out)


def test_first_segment_prefers_comma_within_limit():
    text = 'Bạn mở file cấu hình của shell trước, rồi thêm đường dẫn vào cuối dòng PATH và lưu lại nhé.'
    out = split_stream(text, first_clause_min_chars=1000, first_max_chars=60)
    assert out[0] == 'Bạn mở file cấu hình của shell trước,'


def test_short_first_sentence_unchanged_and_later_sentences_not_capped():
    text = 'Được rồi. ' + 'Câu thứ hai này dài hơn sáu mươi ký tự rất nhiều nhưng không bị cắt vì không phải câu đầu.'
    out = split_stream(text, first_max_chars=60)
    assert out == ['Được rồi.', 'Câu thứ hai này dài hơn sáu mươi ký tự rất nhiều nhưng không bị cắt vì không phải câu đầu.']
