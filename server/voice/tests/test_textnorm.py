import pytest
from server.voice.tests.wait_helpers import Signals

from server.voice.textnorm import CODE_BLOCK_SPOKEN, SentenceSplitter, for_tts


@pytest.mark.parametrize('src,want', [
    ('**Lỗi** nằm ở `node_modules`.', 'Lỗi nằm ở node modules.'),
    ('# Tiêu đề\n- mục một\n- mục hai', 'Tiêu đề mục một mục hai'),
    ('Xem [tài liệu](https://docs.python.org/3/x.html) nhé.', 'Xem tài liệu nhé.'),
    ('Mở https://github.com/abc/def?x=1 ra.', 'Mở github chấm com ra.'),       # T4.59: tên miền đọc bằng chữ
    ('Chạy:\n```bash\nnpm install\n```\nrồi thử lại.', f'Chạy: {CODE_BLOCK_SPOKEN}. rồi thử lại.'),
    ('Biến MAX_RETRY và hàm handle_submit.', 'Biến MAX RETRY và hàm handle submit.'),
    ('Phiên bản 3.5 của config.toml', 'Phiên bản ba chấm năm của config chấm tôm'),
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
def test_first_segment_without_comma_not_cut_mid_phrase(step):
    """T4.59 (lần A, N01: "trạng ‖ thái"): câu đầu ≤ 2 × trần, không có dấu phẩy thì đọc trọn câu."""
    out = split_stream(LONG, step, first_max_chars=60)
    assert out[0] == LONG.split('. ')[0] + '.'


VERY_LONG = ('Lỗi này xuất hiện vì biến môi trường PATH chưa có thư mục chứa lệnh npm nên terminal không tìm thấy '
             'chương trình được cài trong thư mục người dùng mà shell đang mở lúc này. Bạn thêm đường dẫn vào PATH.')


@pytest.mark.parametrize('step', [1, 7, 500])
def test_first_segment_capped_at_word_boundary_when_very_long(step):
    out = split_stream(VERY_LONG, step, first_max_chars=60)
    assert len(VERY_LONG.split('. ')[0]) > 120
    assert len(out[0]) <= 60 and not out[0].endswith(' ')
    assert VERY_LONG.startswith(out[0])
    assert ' '.join(out).replace('  ', ' ') == VERY_LONG  # không mất chữ nào
    assert all(len(x) > 0 for x in out)


def test_first_segment_prefers_comma_within_limit():
    text = 'Bạn mở file cấu hình của shell trước, rồi thêm đường dẫn vào cuối dòng PATH và lưu lại nhé.'
    out = split_stream(text, first_clause_min_chars=1000, first_max_chars=60)
    assert out[0] == 'Bạn mở file cấu hình của shell trước,'


def test_short_first_sentence_unchanged_and_later_sentences_not_capped():
    text = 'Được rồi. ' + 'Câu thứ hai này dài hơn sáu mươi ký tự rất nhiều nhưng không bị cắt vì không phải câu đầu.'
    out = split_stream(text, first_max_chars=60)
    assert out == ['Được rồi.', 'Câu thứ hai này dài hơn sáu mươi ký tự rất nhiều nhưng không bị cắt vì không phải câu đầu.']


# ---------- T4.59: câu trả lời thật của lần A (bench/results/t4.29-A-20261023-22.json) ----------

A_CASES = [
    ('C04', 'Dòng "Listening on http://127.0.0.1:8765" cho biết máy chủ Python sẵn sàng nhận kết nối cục bộ.',
     'Dòng Listening on một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm cho biết máy chủ '
     'Python sẵn sàng nhận kết nối cục bộ.'),
    ('C04b', 'Trang đang nghe ở địa chỉ http://127.0.0.1:8765.',
     'Trang đang nghe ở địa chỉ một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm.'),
    ('C04c', 'Ứng dụng đang nghe trên cổng 8765 địa chỉ localhost.',
     'Ứng dụng đang nghe trên cổng tám bảy sáu năm địa chỉ localhost.'),
    ('C05', 'Terminal B lỗi khác: thiếu tệp config/demo.toml, không phải thiếu thư viện.',
     'Terminal B lỗi khác: thiếu tệp config gạch chéo demo chấm tôm, không phải thiếu thư viện.'),
    ('C03', 'Chưa, có 1 test thất bại trong test_network.py.', 'Chưa, có một test thất bại trong test network chấm pai.'),
    ('C03b', 'Bạn chạy lệnh pytest -v để xem chi tiết lỗi ở test nào.',
     'Bạn chạy lệnh pytest gạch v để xem chi tiết lỗi ở test nào.'),
    ('C02', 'Test `test_private_page` trả về mã 403 thay vì 200 mong đợi.',
     'Test test private page trả về mã bốn không ba thay vì hai trăm mong đợi.'),
    ('N03', 'Theo bảng, bạn nên làm theo thứ tự: BẮN MỎ PHÓNG trước, rồi Reject, cuối cùng Regenerate.',
     'Theo bảng, bạn nên làm theo thứ tự: bắn mỏ phóng trước, rồi Reject, cuối cùng Regenerate.'),
    ('G01', 'Đó là hàng mục thứ ba trong bảng, nằm dưới Số tay 120.000 đồng.',
     'Đó là hàng mục thứ ba trong bảng, nằm dưới Số tay một trăm hai mươi nghìn đồng.'),
    ('G01b', 'Dòng Sổ tay có 20.000đ.', 'Dòng Sổ tay có hai mươi nghìn đồng.'),
    ('D05', 'Tên mẫu gồm 3 phần: Model 320 đồng, Giống độc 80 đồng, Tổng 400 đồng.',
     'Tên mẫu gồm ba phần: Model ba trăm hai mươi đồng, Giống độc tám mươi đồng, Tổng bốn trăm đồng.'),
    ('N02', 'Ảnh cho thấy khảo sát chưa thực hiện, với dòng "Số phản hồi: chưa có dữ liệu."',
     'Ảnh cho thấy khảo sát chưa thực hiện, với dòng Số phản hồi: chưa có dữ liệu.'),
    ('D04', 'Tìm biểu tượng đĩa mềm hoặc chữ “Lưu” ở phía trên cùng màn hình.',
     'Tìm biểu tượng đĩa mềm hoặc chữ Lưu ở phía trên cùng màn hình.'),
    ('pip', 'Kiểm tra đúng môi trường Python/venv rồi chạy `pip install fastapi`.',
     'Kiểm tra đúng môi trường Python hoặc venv rồi chạy pip install fastapi.'),
]


@pytest.mark.parametrize('cid,src,want', A_CASES, ids=[c[0] for c in A_CASES])
def test_answers_from_run_a(cid, src, want):
    assert for_tts(src) == want


@pytest.mark.parametrize('src,want', [
    ('WER 1,6–4,0%, VRAM 1.512 MiB, byte đầu 0,11 s lúc 21:15.',
     'WER một phẩy sáu đến bốn phẩy không phần trăm, VRAM một nghìn năm trăm mười hai mê bi bai, byte đầu không phẩy '
     'mười một giây lúc hai mươi mốt giờ mười lăm.'),
    ('Mỗi câu 18–25đ, ~400 ms, giá $5.', 'Mỗi câu mười tám đến hai mươi lăm đồng, khoảng bốn trăm mi li giây, giá năm đô la.'),
    ('Năm 2026 có 1005 lượt, 101010 dòng.', 'Năm hai nghìn không trăm hai mươi sáu có một nghìn không trăm linh năm lượt, '
     'một trăm linh một nghìn không trăm mười dòng.'),
    ('Ngày 22/10/2026.', 'Ngày hai mươi hai tháng mười năm hai nghìn không trăm hai mươi sáu.'),
    ('Xem localhost:8770 và api.example.com:443.', 'Xem localhost cổng tám bảy bảy không và api chấm example chấm com cổng bốn bốn ba.'),
    ('Mở ../src/app.py và ~/work/la/.', 'Mở thư mục cha gạch chéo src gạch chéo app chấm pai và thư mục nhà gạch chéo work gạch chéo la.'),
    ('Chạy với --dry-run nhé.', 'Chạy với gạch gạch dry-run nhé.'),
    ('Đọc HELLO WORLD, giữ API, HTTP, URL, VRAM.', 'Đọc hello world, giữ API, HTTP, URL, VRAM.'),
    ('Giữ nguyên W01, test2, h264, v1.2 và Python 3.12.', 'Giữ nguyên W01, test2, h264, v1.2 và Python ba chấm mười hai.'),
    ('Mã 007 và số 0,05.', 'Mã không không bảy và số không phẩy không năm.'),
])
def test_numbers_units_paths(src, want):
    assert for_tts(src) == want


def test_read_int_vietnamese():
    from server.voice.textnorm import read_int
    assert [read_int(n) for n in (0, 10, 15, 21, 24, 105, 110, 1000000, 1200000000)] == [
        'không', 'mười', 'mười lăm', 'hai mươi mốt', 'hai mươi tư', 'một trăm linh năm', 'một trăm mười', 'một triệu',
        'một tỷ hai trăm triệu']


def test_displayed_text_unchanged_only_spoken_text_normalized():
    """Chữ hiện trên trang (seg.text) giữ nguyên; chỉ chữ đem đọc (seg.say) được chuẩn hoá."""
    import asyncio
    from server.voice.config import TtsConfig
    from server.voice.speaker import SpeechStream
    from server.voice.tts import FakeTts

    async def go():
        controls = []
        signals = Signals()

        async def ctl(m):
            controls.append(m)
            signals.changed.set()

        async def noop(_):
            pass
        st = SpeechStream(1, FakeTts(ms_per_char=1), TtsConfig(engine='fake', timeout_s=2.0), send_audio=noop,
                          send_control=ctl, emit=noop)
        st.feed('Giá 120.000đ ở http://127.0.0.1:8765.')
        st.end()
        await signals.until(lambda: any(m['type'] == 'tts_end' for m in controls))
        await st.cancel('test')
        return st.segs
    segs = asyncio.run(go())
    assert segs[0].text == 'Giá 120.000đ ở http://127.0.0.1:8765.'
    assert segs[0].say == ('Giá một trăm hai mươi nghìn đồng ở một trăm hai mươi bảy chấm không chấm không chấm một '
                           'cổng tám bảy sáu năm.')


# ---------- T4.59: câu trả lời thật của lần B (bench/results/t4.29-B-20261023-22.json) ----------

B_CASES = [
    ('C04', 'Trang này đang nghe ở địa chỉ `http://127.0.0.1:8765`.',
     'Trang này đang nghe ở địa chỉ một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm.'),
    ('C01', 'Xem file `requirements.txt` hoặc `pyproject.toml` có `fastapi` không?',
     'Xem file requirements chấm tếch hoặc pyproject chấm tôm có fastapi không?'),
    ('C03', 'Bạn cần xem chi tiết lỗi đó để sửa—hãy chạy `pytest test_network.py -v` xem.',
     'Bạn cần xem chi tiết lỗi đó để sửa, hãy chạy pytest test network chấm pai gạch v xem.'),
    ('C02', 'Có thể token/session chưa được thiết lập đúng.', 'Có thể token hoặc session chưa được thiết lập đúng.'),
    ('N02', 'Ba dòng: "BẢN MỎ PHÓNG — dữ liệu tự tạo", "Khảo sát: chưa thực hiện".',
     'Ba dòng: bản mỏ phóng, dữ liệu tự tạo, Khảo sát: chưa thực hiện.'),
    ('G01', 'Dòng "Sổ\'tay" có 120.000 đồng.', 'Dòng Sổ tay có một trăm hai mươi nghìn đồng.'),
    ('D04', 'Bạn nhấn Ctrl+S (hoặc Cmd+S trên Mac) để lưu ngay.',
     'Bạn nhấn Control S (hoặc Command S trên Mac) để lưu ngay.'),
    ('G05', 'Dòng sổ tay thay đổi từ 120.000 đồng lên 135.000 đồng, tăng 15.000 đồng.',
     'Dòng sổ tay thay đổi từ một trăm hai mươi nghìn đồng lên một trăm ba mươi lăm nghìn đồng, tăng mười lăm nghìn đồng.'),
    ('apos', "Giữ don't và it's.", "Giữ don't và it's."),
]


@pytest.mark.parametrize('cid,src,want', B_CASES, ids=[c[0] for c in B_CASES])
def test_answers_from_run_b(cid, src, want):
    assert for_tts(src) == want


@pytest.mark.parametrize('text,first', [
    # B previous-image: câu đầu > 120 ký tự, cắt ở dấu phẩy sau trần thay vì giữa `python -m ‖ demo_app`
    ('Màn hình đang hiển thị lỗi Python: khi chạy lệnh `python -m demo_app`, chương trình không tìm thấy module '
     'có tên "fastapi" và thoát với mã lỗi 1. Bạn cần cài.',
     'Màn hình đang hiển thị lỗi Python: khi chạy lệnh `python -m demo_app`,'),
    # B C05: không cắt "cấu ‖ hình"
    ('Ảnh mới (Terminal B) báo lỗi khác: không tìm thấy tệp cấu hình "config/demo.toml", còn ảnh lượt trước là '
     'thiếu thư viện fastapi. Bạn cần tạo.',
     'Ảnh mới (Terminal B) báo lỗi khác: không tìm thấy tệp cấu hình "config/demo.toml",'),
])
def test_long_first_sentence_cut_at_comma_after_cap(text, first):
    for step in (1, 9, 500):
        out = split_stream(text, step, first_max_chars=60)
        assert out[0] == first
        assert for_tts(out[0]).count('`') == 0
