"""T5.72: ghi lại cách SentenceSplitter cắt câu đầu (first_clause_min_chars 25, first_segment_max_chars 60 như config)
và cách for_tts đọc đoạn đầu, cho các ca dễ vỡ (T5.66 mục 3). Ca ghi "HIỆN TRẠNG" là cách cắt chưa đẹp nhưng không làm
vỡ số hay đơn vị: chưa sửa, test chỉ để thấy ngay khi hành vi đổi. Ca số/đơn vị đã sửa ở T5.72."""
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


# (mã, chữ brain viết, đoạn đầu mong đợi, for_tts của đoạn đầu)
CASES = [
    # T5.77: "Bước 1." là nhãn, không phải hết câu (trước: đoạn riêng "Bước 1."). Câu > 60 ký tự, không dấu phẩy,
    # ≤ 120: chờ hết câu
    ('buoc_1', 'Bước 1. Mở terminal rồi chạy lệnh cài đặt cho dự án này nhé. Bước 2. Kiểm tra lại.',
     'Bước 1. Mở terminal rồi chạy lệnh cài đặt cho dự án này nhé.',
     'Bước một. Mở terminal rồi chạy lệnh cài đặt cho dự án này nhé.'),
    # T5.77: "TP." đứng trước tên, không cắt; đọc "thành phố Hồ Chí Minh" (trước: đoạn "Văn phòng ở TP.")
    ('tp_hcm', 'Văn phòng ở TP. HCM mở cửa từ tám giờ sáng tới năm giờ chiều mỗi ngày. Bạn ghé nhé.',
     'Văn phòng ở TP. HCM mở cửa từ tám giờ sáng tới năm giờ chiều mỗi ngày.',
     'Văn phòng ở thành phố Hồ Chí Minh mở cửa từ tám giờ sáng tới năm giờ chiều mỗi ngày.'),
    # T5.77: "v.v." giữa câu (chữ sau viết thường) không cắt; câu thành > 60 ký tự nên cắt ở dấu phẩy trong 60 ký tự
    # có phần trước ≥ 15 (luật L-29 cũ). Trước: cắt sau "v.v." và đọc "v chấm v".
    ('v_v', 'Bạn cần cài Python, Node, Git v.v. trước khi chạy dự án này trên máy mới. Rồi chạy test.',
     'Bạn cần cài Python, Node,', 'Bạn cần cài Python, Node,'),
    # T5.77: "v.v." cuối câu (chữ sau viết hoa) vẫn là hết câu; đọc "vân vân"
    ('v_v_cuoi', 'Bạn cần cài Python, Node, Git v.v. Sau đó chạy test là xong nhé bạn.',
     'Bạn cần cài Python, Node, Git v.v.', 'Bạn cần cài Python, Node, Git vân vân.'),
    ('v_v_giua_doc', 'Cài Git v.v. trước khi chạy.', 'Cài Git v.v. trước khi chạy.', 'Cài Git vân vân trước khi chạy.'),
    ('tp_lien', 'Văn phòng ở TP.HCM mở cửa từ tám giờ sáng. Bạn ghé nhé.', 'Văn phòng ở TP.HCM mở cửa từ tám giờ sáng.',
     'Văn phòng ở thành phố Hồ Chí Minh mở cửa từ tám giờ sáng.'),
    ('hoc_vi', 'Gặp TS. Nguyễn Văn An ở phòng họp lúc chín giờ sáng mai nhé. Nhớ đến sớm.',
     'Gặp TS. Nguyễn Văn An ở phòng họp lúc chín giờ sáng mai nhé.',
     'Gặp tiến sĩ Nguyễn Văn An ở phòng họp lúc chín giờ sáng mai nhé.'),
    ('muc_2', 'Mục 2. Cấu hình cổng mạng cho máy chủ trước khi chạy nhé bạn. Xong rồi.',
     'Mục 2. Cấu hình cổng mạng cho máy chủ trước khi chạy nhé bạn.',
     'Mục hai. Cấu hình cổng mạng cho máy chủ trước khi chạy nhé bạn.'),
    # danh sách đánh số ở đầu dòng: "1." không thành đoạn riêng đọc "một."; for_tts bỏ dấu đầu dòng
    ('ds_danh_so', '1. Mở terminal rồi chạy lệnh cài đặt.\n2. Kiểm tra lại.',
     '1. Mở terminal rồi chạy lệnh cài đặt.', 'Mở terminal rồi chạy lệnh cài đặt.'),
    # la-lead 14:15: nhãn chỉ tính khi đứng đầu câu/đầu dòng; giữa câu thì "lần 2." / "mục 2." là hết câu
    ('lan_2_giua_cau', 'Thử lại lần 2. Nếu vẫn lỗi thì báo mình nhé.', 'Thử lại lần 2.', 'Thử lại lần hai.'),
    ('muc_2_giua_cau', 'Làm theo mục 2. Sau đó chạy lại lệnh cài đặt nhé.', 'Làm theo mục 2.', 'Làm theo mục hai.'),
    ('muc_2_dau_dong', 'Các bước như sau:\nMục 2. Cấu hình cổng mạng cho máy chủ nhé.', 'Các bước như sau:',
     'Các bước như sau:'),
    # số cuối câu thật vẫn là hết câu
    ('so_cuoi_cau', 'Tổng số lỗi hôm nay là 15. Bạn kiểm tra lại giúp mình nhé.',
     'Tổng số lỗi hôm nay là 15.', 'Tổng số lỗi hôm nay là mười lăm.'),
    ('ms_cuoi_cau', 'Độ trễ đo được là 300 ms. Bạn thấy ổn không?', 'Độ trễ đo được là 300 ms.',
     'Độ trễ đo được là ba trăm mi li giây.'),
    # dấu phẩy thập phân không có khoảng trắng sau: không cắt
    ('thap_phan', 'Tỉ lệ lỗi hiện là 1,5 phần trăm, thấp hơn tuần trước khá nhiều đấy bạn ạ. Tốt rồi.',
     'Tỉ lệ lỗi hiện là 1,5 phần trăm,', 'Tỉ lệ lỗi hiện là một phẩy năm phần trăm,'),
    # dấu chấm trong phiên bản / tên file không có khoảng trắng sau: không cắt (for_tts để nguyên "v1.2")
    ('phien_ban', 'Bản v1.2 đã sửa lỗi kết nối cơ sở dữ liệu mà bạn gặp hôm qua trên máy chủ. Cập nhật nhé.',
     'Bản v1.2 đã sửa lỗi kết nối cơ sở dữ liệu mà bạn gặp hôm qua trên máy chủ.',
     'Bản v1.2 đã sửa lỗi kết nối cơ sở dữ liệu mà bạn gặp hôm qua trên máy chủ.'),
    ('config_toml', 'Bạn mở file config.toml rồi sửa dòng port thành 8080 là chạy được ngay nhé. Thử đi.',
     'Bạn mở file config.toml rồi sửa dòng port thành 8080 là chạy được ngay nhé.',
     'Bạn mở file config chấm tôm rồi sửa dòng port thành tám nghìn không trăm tám mươi là chạy được ngay nhé.'),
    ('ten_file', 'Lỗi nằm ở file server/voice/speaker.py dòng ba trăm hai mươi bảy chỗ gom gói audio đó bạn. Sửa nhé.',
     'Lỗi nằm ở file server/voice/speaker.py dòng ba trăm hai mươi bảy chỗ gom gói audio đó bạn.',
     'Lỗi nằm ở file server gạch chéo voice gạch chéo speaker chấm pai dòng ba trăm hai mươi bảy chỗ gom gói '
     'audio đó bạn.'),
    # T5.72 SỬA: nhóm nghìn bằng khoảng trắng là một số (trước: "một không không không không không không")
    ('so_lon_cach', 'Bảng này có 1 000 000 dòng dữ liệu nên lệnh đếm sẽ chạy khá lâu trên laptop của bạn đấy. Chờ chút.',
     'Bảng này có 1 000 000 dòng dữ liệu nên lệnh đếm sẽ chạy khá lâu trên laptop của bạn đấy.',
     'Bảng này có một triệu dòng dữ liệu nên lệnh đếm sẽ chạy khá lâu trên laptop của bạn đấy.'),
    ('so_lon_cham', 'Bảng này có 1.000.000 dòng dữ liệu nên lệnh đếm sẽ chạy khá lâu trên laptop của bạn đấy. Chờ chút.',
     'Bảng này có 1.000.000 dòng dữ liệu nên lệnh đếm sẽ chạy khá lâu trên laptop của bạn đấy.',
     'Bảng này có một triệu dòng dữ liệu nên lệnh đếm sẽ chạy khá lâu trên laptop của bạn đấy.'),
    ('don_vi', 'Ổ đĩa còn trống khoảng 5 GB nên chưa cài thêm được gói mô hình lớn kia đâu bạn ơi nhé. Dọn bớt đi.',
     'Ổ đĩa còn trống khoảng 5 GB nên chưa cài thêm được gói mô hình lớn kia đâu bạn ơi nhé.',
     'Ổ đĩa còn trống khoảng năm ghi ga bai nên chưa cài thêm được gói mô hình lớn kia đâu bạn ơi nhé.'),
    # câu đầu > 2 × 60 ký tự, không dấu phẩy: cắt cứng ở khoảng trắng trong 60 ký tự
    ('cat_cung_don_vi', 'Ổ đĩa của bạn hiện chỉ còn trống khoảng 5 GB trong tổng số dung lượng 512 GB nên chưa cài thêm '
     'được gói mô hình lớn kia đâu bạn ơi nhé. Dọn bớt đi.',
     'Ổ đĩa của bạn hiện chỉ còn trống khoảng 5 GB trong tổng số',
     'Ổ đĩa của bạn hiện chỉ còn trống khoảng năm ghi ga bai trong tổng số'),
    ('cat_cung_so', 'Lệnh vừa rồi đã quét qua tổng cộng 1 000 000 dòng log trong thư mục của dịch vụ thanh toán nhưng '
     'vẫn chưa tìm thấy mã lỗi bạn hỏi đâu nhé. Thử lại.',
     'Lệnh vừa rồi đã quét qua tổng cộng 1 000 000 dòng log trong',
     'Lệnh vừa rồi đã quét qua tổng cộng một triệu dòng log trong'),
    ('cat_cung_phan_tram', 'Mức sử dụng bộ nhớ của tiến trình máy chủ hiện đang ở khoảng 87,5 phần trăm và vẫn tiếp tục '
     'tăng dần đều sau mỗi lượt hỏi đáp của bạn. Cần xem lại.',
     'Mức sử dụng bộ nhớ của tiến trình máy chủ hiện đang ở khoảng',
     'Mức sử dụng bộ nhớ của tiến trình máy chủ hiện đang ở khoảng'),
    # URL: đọc tên máy, bỏ đường dẫn (T4.59)
    ('url', 'Bạn mở https://docs.python.org/3/library/asyncio.html để xem phần hướng dẫn về vòng lặp sự kiện nhé. '
     'Ở đó có ví dụ.',
     'Bạn mở https://docs.python.org/3/library/asyncio.html để xem phần hướng dẫn về vòng lặp sự kiện nhé.',
     'Bạn mở docs chấm python chấm o gờ để xem phần hướng dẫn về vòng lặp sự kiện nhé.'),
    # T5.77: URL dài vắt qua ký tự 60 mà phần trước quá ngắn (< 15): cắt sau URL, đọc tên miền (trước: đoạn đầu chỉ
    # còn "Tài liệu ở")
    ('url_dai', 'Tài liệu ở https://example.com/huong-dan/cai-dat/chi-tiet/phan-mot.html có giải thích kỹ cách cấu hình '
     'biến môi trường cho dự án này đấy bạn. Đọc nhé.',
     'Tài liệu ở https://example.com/huong-dan/cai-dat/chi-tiet/phan-mot.html', 'Tài liệu ở example chấm com'),
    # phần trước URL đủ dài: vẫn cắt trước URL như cũ, không cắt trong URL
    ('url_dai_truoc_du', 'Bạn xem phần hướng dẫn cài đặt chi tiết ở https://example.com/huong-dan/cai-dat/chi-tiet.html '
     'có giải thích kỹ cách cấu hình biến môi trường cho dự án đấy bạn. Đọc nhé.',
     'Bạn xem phần hướng dẫn cài đặt chi tiết ở', 'Bạn xem phần hướng dẫn cài đặt chi tiết ở'),
    # dấu phẩy sớm dưới 25 ký tự: câu ≤ 60 ký tự thì chờ hết câu; câu dài hơn 60 thì cắt ở dấu phẩy cuối trong
    # 60 ký tự nếu phần trước ≥ 15 (CAP_COMMA_MIN)
    ('phay_som_ngan', 'Được, lỗi này dễ thôi. Bạn chạy lại lệnh cài đặt là xong.',
     'Được, lỗi này dễ thôi.', 'Được, lỗi này dễ thôi.'),
    ('phay_som_dai', 'Ừ, mình xem rồi, lỗi nằm ở dòng cấu hình cổng của máy chủ cơ sở dữ liệu đang chạy. Bạn sửa nhé.',
     'Ừ, mình xem rồi,', 'Ừ, mình xem rồi,'),
    ('tien', 'Lần chạy vừa rồi tốn khoảng 12.500 đồng, vẫn dưới trần hai mươi nghìn đồng mỗi ngày của cả nhóm đấy. Ổn.',
     'Lần chạy vừa rồi tốn khoảng 12.500 đồng,', 'Lần chạy vừa rồi tốn khoảng mười hai nghìn năm trăm đồng,'),
    ('gio', 'Cuộc họp bắt đầu lúc 9:30 sáng mai tại phòng họp lớn trên tầng ba của toà nhà chính nhé. Nhớ đến sớm.',
     'Cuộc họp bắt đầu lúc 9:30 sáng mai tại phòng họp lớn trên tầng ba của toà nhà chính nhé.',
     'Cuộc họp bắt đầu lúc chín giờ ba mươi sáng mai tại phòng họp lớn trên tầng ba của toà nhà chính nhé.'),
]


@pytest.mark.parametrize('name,text,first,spoken', CASES, ids=[c[0] for c in CASES])
def test_first_segment_now(name, text, first, spoken):
    segs = cut(text)
    assert segs[0] == first
    assert for_tts(segs[0]) == spoken
    assert cut(text, step=3) == segs, 'chữ đến từng mẩu 3 ký tự (như delta LLM) phải cắt giống nhận cả câu'
    assert ' '.join(segs) == ' '.join(text.split()), 'không mất, không thêm chữ'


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


def test_known_risk_two_numbers_separated_by_space_read_as_one():
    """RỦI RO ĐÃ BIẾT (la-lead 13:41): hai số đứng cạnh nhau mà số sau đúng 3 chữ số bị đọc là một số có nhóm nghìn.
    "trang 3 100 người" (ý là trang 3, 100 người) thành "ba nghìn một trăm". Hiếm vì phải đúng nhóm 3 chữ số; viết có
    dấu phẩy ("trang 3, 100 người") thì đọc đúng. Test ghi rõ hành vi này để đổi thì thấy ngay."""
    assert for_tts('trang 3 100 người') == 'trang ba nghìn một trăm người'
    assert for_tts('trang 3, 100 người') == 'trang ba, một trăm người'


@pytest.mark.parametrize('text', ['Số 1 000 0000', 'trang 12 345 678 9'])
def test_ambiguous_space_digits_left_as_before(text):
    """Nhóm sau không đúng 3 chữ số: không đoán là nhóm nghìn."""
    assert 'triệu' not in for_tts(text)


def test_label_rule_at_line_start_keeps_label_with_sentence():
    """Sau một dòng, "Mục 2." ở đầu dòng mới vẫn đi cùng câu của nó (không thành đoạn riêng)."""
    segs = cut('Các bước như sau:\nMục 2. Cấu hình cổng mạng cho máy chủ nhé. Xong.')
    assert segs[:2] == ['Các bước như sau:', 'Mục 2. Cấu hình cổng mạng cho máy chủ nhé.']
