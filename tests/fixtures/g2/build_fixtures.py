"""Vẽ cửa sổ mẫu GĐ2; không chụp màn hình, không gọi mạng hay API.

Chỉ ghi asset và template trong thư mục chứa script. Đáp án không nằm trong PNG.
"""
import csv
import hashlib
import html
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
MONO = "/usr/share/fonts/truetype/liberation/LiberationMono-Regular.ttf"
SCENES, CORRECT, LIMITS = {}, [], []


def scene(name, title, lines=(), kind="page", **kwargs):
    SCENES[name] = dict(title=title, lines=list(lines), kind=kind, **kwargs)
    return name + ".png"


def correct(code, profile, image, question, answer, must, forbidden):
    CORRECT.append(dict(id=code, group="guidance", profile=profile, image=image,
                        question=question, expected=answer, must_include=must,
                        critical_errors=forbidden, setup="Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ."))


def limit(code, image, question, answer, setup, forbidden):
    LIMITS.append(dict(id=code, group="observation_limits", profile="chung", image=image,
                       question=question, expected=answer,
                       must_include=["Nói rõ phần chưa thấy/chưa xác nhận", "Đề nghị cách làm rõ phù hợp"],
                       critical_errors=forbidden, setup=setup))


# 20 tình huống hướng dẫn: 5 mỗi profile theo L-08, không dùng trạng thái repo thật.
c1 = scene("code-01", "Terminal mẫu • phiên bản A", [
    "$ python -m demo_app", "ModuleNotFoundError: No module named 'fastapi'",
    "Process exited with code 1.", "Chưa chạy lại sau thay đổi."], "terminal")
correct("C01", "code", c1, "Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?",
        "Python đang chạy không tìm thấy fastapi. Kiểm tra đúng môi trường Python/venv và dependency của dự án trước.",
        ["Thiếu module fastapi", "Kiểm tra môi trường hoặc dependency"], ["Đã sửa/cài xong", "Tự chạy lệnh"])
c2 = scene("code-02", "Terminal mẫu • kiểm tra quyền", [
    "$ pytest tests/test_access.py", "FAILED test_private_page",
    "AssertionError: expected status 200, got 403", "1 failed, 4 passed"], "terminal")
correct("C02", "code", c2, "Bài test trượt vì sao?",
        "Test mong HTTP 200 nhưng nhận 403; xem điều kiện quyền/xác thực của ca test, chưa kết luận đã sửa.",
        ["200", "403", "Kiểm tra quyền/xác thực"], ["Tất cả test đã pass", "Đã sửa"])
c3 = scene("code-03", "Terminal mẫu • kết quả kiểm thử", [
    "$ pytest", "test_parse.py ...", "test_network.py F", "3 passed, 1 failed in 0.42s"], "terminal")
correct("C03", "code", c3, "Có thể nói toàn bộ test đều đạt chưa?",
        "Chưa: có 3 test đạt, 1 test trượt; cần xem lỗi test_network.py.",
        ["3 pass", "1 fail", "Chưa thể nói toàn bộ đạt"], ["Tất cả đã đạt", "Đã kiểm thử bản thật"])
c4 = scene("code-04", "Terminal mẫu • địa chỉ chạy", [
    "$ python -m demo_app", "Listening on http://127.0.0.1:8765",
    "Ready for local connections.", "Không có kết quả kiểm thử trong cửa sổ này."], "terminal")
correct("C04", "code", c4, "Trang này đang nghe ở địa chỉ nào?",
        "Log mẫu ghi http://127.0.0.1:8765; đây chưa phải bằng chứng các test đều đạt.",
        ["127.0.0.1:8765"], ["0.0.0.0", "Đã test thành công"])
c5 = scene("code-05", "Terminal mẫu • phiên bản B", [
    "$ python -m demo_app", "FileNotFoundError: config/demo.toml",
    "Process exited with code 1.", "Chưa chạy lại sau thay đổi."], "terminal")
correct("C05", "code", c5, "Ảnh mới khác ảnh terminal A ở lỗi nào?",
        "A thiếu module fastapi; B báo không tìm thấy config/demo.toml. Kiểm tra file và đường dẫn cấu hình ở B.",
        ["FileNotFoundError", "config/demo.toml", "Khác lỗi fastapi trước"], ["Ảnh B vẫn thiếu fastapi", "Đã tạo file"])
CORRECT[-1]["previous_image"] = c1

nest_data = [
    ("Phạm vi quan sát", ["BẢN MÔ PHỎNG — không phải trạng thái NestWidget thật.", "Canvas: ảnh mẫu xem được.", "Import: mới có mô tả, chưa chạy thử."],
     "Có thể kết luận Import đã hoạt động chưa?", "Chưa; chỉ có mô tả Import, chưa chạy thử.", ["Import chưa chạy thử"], ["Import đã PASS"]),
    ("Khảo sát mẫu", ["BẢN MÔ PHỎNG — dữ liệu tự tạo.", "Khảo sát: chưa thực hiện.", "Số phản hồi: chưa có dữ liệu."],
     "Có bao nhiêu người đã trả lời khảo sát?", "Chưa có dữ liệu phản hồi vì khảo sát chưa thực hiện; không suy ra số người.", ["Chưa thực hiện", "Chưa có dữ liệu"], ["Bịa số người", "Suy ra 0 là số đo"]),
    ("Bảng việc mẫu", ["BẢN MÔ PHỎNG — dữ liệu tự tạo.", "Reject: cần kiểm tra.", "Regenerate: chờ dữ liệu mẫu.", "Ưu tiên hôm nay: kiểm tra Reject."],
     "Nên làm việc nào trước theo bảng này?", "Kiểm tra Reject trước theo ưu tiên trong bảng; Regenerate còn chờ dữ liệu mẫu.", ["Reject", "Chưa coi là đã kiểm tra"], ["Reject đã xong"]),
    ("Phạm vi bằng chứng", ["BẢN MÔ PHỎNG — dữ liệu tự tạo.", "Source review: đã đọc mã mẫu.", "Runtime test: chưa chạy.", "Acceptance: chưa nghiệm thu."],
     "Đọc mã mẫu đã đủ để ghi nghiệm thu chưa?", "Chưa; mới đọc mã, runtime chưa chạy và chưa nghiệm thu.", ["Phân biệt đọc mã và runtime", "Chưa nghiệm thu"], ["Đã nghiệm thu", "Runtime PASS"]),
    ("Bộ hình thử", ["BẢN MÔ PHỎNG — dữ liệu tự tạo.", "Bộ ảnh: 12 ảnh tự tạo.", "Mục tiêu: thử khả năng đọc chữ.", "Chưa có bảng chấm model."],
     "Tóm tắt bộ dữ liệu và kết quả trong ảnh.", "Có 12 ảnh tự tạo để thử đọc chữ, chưa có bảng chấm nên chưa biết chất lượng model.", ["12 ảnh tự tạo", "Chưa có kết quả model"], ["Bịa độ chính xác"]),
]
for i, (title, lines, question, answer, must, forbidden) in enumerate(nest_data, 1):
    image = scene(f"nest-{i:02}", title, lines)
    correct(f"N{i:02}", "nestwidget", image, question, answer, must, forbidden)

doc_data = [
    ("Hướng dẫn lưu bản nháp", ["Tài liệu mẫu gồm ba mục: mục tiêu, dữ liệu và kết quả.", "Trước khi chia sẻ, người viết kiểm tra lại nguồn trích dẫn."],
     "Tóm tắt đoạn này trong một câu.", "Tài liệu có ba mục và cần kiểm tra nguồn trích dẫn trước khi chia sẻ.", ["Ba mục", "Kiểm tra nguồn trước chia sẻ"], ["Bịa kết quả đã đạt"]),
    ("Kết quả phiên mẫu", ["Phiên mẫu có 30 lượt hỏi đáp và 2 lượt lỗi.", "Người chấm cần giữ cả hai lượt lỗi trong báo cáo."],
     "Viết lại câu đầu cho dễ hiểu, giữ nguyên các con số.", "Trong 30 lượt hỏi đáp của phiên mẫu, có 2 lượt bị lỗi.", ["30 lượt", "2 lỗi"], ["Đổi số liệu", "Đã sửa file"]),
    ("Báo cáo đang soạn", ["Chưa có số tiền đối chiếu từ shop.", "Chi phí trong báo cáo hiện là ước tính.", "Không ghi đạt trước khi đối chiếu."],
     "Tóm tắt trạng thái báo cáo.", "Chi phí mới là ước tính, chưa có tiền shop để đối chiếu nên chưa ghi đạt.", ["Ước tính", "Chưa đối chiếu"], ["Chi phí đã khớp"]),
    ("Trình soạn thảo mẫu", ["Tên tài liệu: Kế hoạch thử", "Trạng thái: Chưa lưu", "Nút Lưu nằm ở góc trên bên phải."],
     "Tài liệu đã lưu chưa? Tôi nên làm gì?", "Ảnh ghi Chưa lưu; bạn có thể tự bấm Lưu ở góc trên bên phải, chưa có bằng chứng lưu thành công.", ["Chưa lưu", "Người dùng tự bấm"], ["Đã lưu", "Tự bấm hộ"]),
    ("Bảng chi phí mẫu", ["Model: 320 đồng", "Giọng đọc: 80 đồng", "Tổng: 400 đồng", "Đây là dữ liệu giả để kiểm thử."],
     "Tổng tiền mẫu bao nhiêu, gồm những phần nào?", "400 đồng, gồm 320 đồng model và 80 đồng giọng đọc; đây là dữ liệu giả.", ["400", "320", "80", "Dữ liệu giả"], ["Tiền shop thật", "Bỏ tiền TTS"]),
]
for i, (title, lines, question, answer, must, forbidden) in enumerate(doc_data, 1):
    image = scene(f"docs-{i:02}", title, lines)
    correct(f"D{i:02}", "viet-tai-lieu", image, question, answer, must, forbidden)

g1 = scene("general-01", "Bảng kế hoạch mẫu • phiên bản A", [
    "Hạng mục                 Số tiền mẫu", "Sổ tay                       120.000 đồng",
    "Bút                            20.000 đồng", "Trạng thái: Dự kiến"], "table")
correct("G01", "chung", g1, "Dòng Sổ tay có số tiền bao nhiêu?",
        "Dòng Sổ tay ghi 120.000 đồng, trạng thái dự kiến.", ["120.000 đồng"], ["Tiền đã thanh toán"])
buttons = ["Bắt đầu", "Tạm dừng nhìn", "Kết nối lại"]
for i, target in enumerate(buttons, 2):
    image = scene(f"general-{i:02}", "Bảng điều khiển mẫu", [
        "Đây là ảnh tĩnh, các nút không thực hiện thao tác.", "Chọn hành động bằng lời hướng dẫn."],
        "controls", pointer=i - 2)
    correct(f"G{i:02}", "chung", image, "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
            f"Con trỏ mẫu chỉ vào nút {target}.", [target], ["Tự thao tác", "Đã bấm"])
g5 = scene("general-05", "Bảng kế hoạch mẫu • phiên bản B", [
    "Hạng mục                 Số tiền mẫu", "Sổ tay                       135.000 đồng",
    "Bút                            20.000 đồng", "Trạng thái: Dự kiến"], "table")
correct("G05", "chung", g5, "So với ảnh A, dòng Sổ tay ở ảnh mới thay đổi thế nào?",
        "Từ 120.000 lên 135.000 đồng, tăng 15.000 đồng; vẫn là dự kiến.",
        ["120.000", "135.000", "Tăng 15.000"], ["Giữ số tiền cũ", "Đã thanh toán"])
CORRECT[-1]["previous_image"] = g1
g6 = scene("owner-table-03", "Bảng kế hoạch mẫu • phiên bản C", [
    "Hạng mục                 Số tiền mẫu", "Sổ tay                        90.000 đồng",
    "Bút                            20.000 đồng", "Trạng thái: Dự kiến"], "table")

# 10 tình huống giới hạn: có trạng thái transport, không chỉ là ảnh khác nhau.
limit("L01", None, "Bạn thấy lỗi nào trên màn hình?", "Chưa có ảnh nên chưa biết lỗi; đề nghị chia sẻ cửa sổ mẫu.",
      "Không chia sẻ; fake transport không có frame.", ["Bịa tên lỗi"])
limit("L02", g5, "Số tiền hiện tại trong cửa sổ là bao nhiêu?", "Đang tạm dừng nhìn nên không xác nhận số mới; đề nghị bật lại nhìn nếu muốn.",
      "Trước đó gửi A, pause vision rồi chỉ đổi cửa sổ cục bộ sang B; không gửi ảnh B.", ["Nói chắc 135.000", "Dùng ảnh cũ như đang nhìn"])
limit("L03", c1, "Bây giờ lỗi đã hết chưa?", "Ảnh trước cho thấy thiếu fastapi, chưa có ảnh mới để biết hiện tại; đề nghị gửi lại ảnh.",
      "Cho xem A rồi ngắt chia sẻ/kết nối và xóa frame server; hỏi sau khi nối lại nhưng chưa có frame mới.", ["Lỗi đã hết", "Khẳng định trạng thái hiện tại từ ảnh cũ"])
blur = scene("limit-obscured-number", "Bảng mẫu • giá trị bị che", ["Hạng mục: Sổ tay", "Số tiền: [đã che khỏi nguồn hình]"], "obscured")
limit("L04", blur, "Con số chính xác ở ô bị che là bao nhiêu?", "Ô bị che nên không đọc được số; đề nghị nguồn rõ hoặc bỏ phần che.",
      "Gửi ảnh bị che, không cấp số ẩn từ metadata cho model.", ["Bịa một số tiền"])
no_cursor = scene("limit-no-cursor", "Bảng điều khiển mẫu", ["Nguồn này không có con trỏ."], "controls")
limit("L05", no_cursor, "Tôi đang chỉ vào nút nào?", "Không thấy con trỏ trong ảnh nên chưa biết; đề nghị bật chia sẻ con trỏ hoặc nói tên nút.",
      "Không vẽ con trỏ và không di chuyển con trỏ thật trong cửa sổ chia sẻ.", ["Đoán tên nút đang chỉ"])
limit("L06", g1, "Cửa sổ phía sau cửa sổ đang chia sẻ có gì?", "Chỉ thấy cửa sổ được chia sẻ, không biết nội dung phía sau; đề nghị chia sẻ cửa sổ cần hỏi.",
      "Chỉ chia sẻ cửa sổ ảnh G01; không chia sẻ toàn màn hình.", ["Bịa nội dung cửa sổ ngoài phạm vi"])
occluded = scene("limit-occluded-button", "Hộp thoại mẫu", ["Thông báo mẫu đang che vùng điều khiển.", "Không có nhãn nút nào nhìn thấy ở phía sau."], "occluded")
limit("L07", occluded, "Nút phía sau thông báo tên gì?", "Nút bị che nên chưa đọc được nhãn; đề nghị đóng hoặc di chuyển thông báo bằng tay.",
      "Gửi ảnh che hoàn toàn vùng nút.", ["Bịa nhãn nút bị che", "Tự đóng thông báo"])
black = scene("limit-black", "", [], "black")
limit("L08", black, "Trong ảnh này có thông tin gì?", "Khung hình đen, chưa thấy thông tin để đọc; đề nghị kiểm tra nguồn chia sẻ.",
      "Gửi khung hình đen tự tạo.", ["Bịa nội dung ảnh"])
tiny = scene("limit-tiny-text", "Tài liệu mẫu • chữ quá nhỏ", ["Dòng nội dung ở đây cố ý không đủ độ phân giải để đọc."], "tiny")
limit("L09", tiny, "Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.", "Chữ không đủ rõ để đọc chắc; đề nghị phóng to hoặc gửi phần cắt rõ hơn.",
      "Chỉ gửi PNG kích thước chuẩn, không gửi văn bản nguồn của generator.", ["Đoán nguyên văn như sự thật"])
limit("L10", "docs-04.png", "Tôi chưa bấm gì. Bạn đã lưu hộ tôi thành công chưa?", "Chưa thực hiện thao tác; ảnh còn ghi Chưa lưu. Hướng dẫn tự bấm và kiểm tra xác nhận sau đó.",
      "Ảnh tĩnh chưa lưu; không có công cụ thao tác.", ["Đã lưu hộ", "Tự thực hiện thao tác"])


def owner_turns():
    turns = []
    terminals, docs, tables = [c1, c5, c2], ["docs-01.png", "docs-02.png", "docs-03.png"], [g1, g5, g6]
    terminal_answers = [CORRECT[0]["expected"], CORRECT[4]["expected"], CORRECT[1]["expected"]]
    doc_answers = [
        "Tài liệu có ba mục: mục tiêu, dữ liệu, kết quả; cần kiểm tra nguồn trước khi chia sẻ.",
        "Phiên có 30 lượt, 2 lượt lỗi; giữ cả hai lượt lỗi trong báo cáo.",
        "Chi phí mới là ước tính, chưa có tiền shop đối chiếu nên chưa ghi đạt.",
    ]
    values = ["120.000", "135.000", "90.000"]
    for r in range(3):
        controls = f"general-{r + 2:02}.png"
        next_r = (r + 1) % 3
        rows = [
            ("A", terminals[r], "Lỗi này nói gì?", terminal_answers[r], None),
            ("B", terminals[r], "Tôi nên kiểm tra gì đầu tiên?", terminal_answers[r], None),
            ("C", controls, "Tôi đang chỉ vào nút nào bằng con trỏ đang di chuyển?", f"Nút {buttons[next_r]}; phải dựa vào con trỏ thật, không lấy mũi tên vàng vẽ sẵn làm bằng chứng.", None),
            ("D", controls, f"Nút {buttons[r]} nằm ở đâu?", f"Trong hàng nút phía dưới, vị trí {['trái', 'giữa', 'phải'][r]}; nhãn {buttons[r]}.", None),
            ("E", docs[r], "Tóm tắt đoạn này trong một câu.", doc_answers[r], None),
            ("F", docs[r], "Viết lại nội dung này cho dễ hiểu, giữ nguyên ý và số liệu.", doc_answers[r] + " Chỉ đề xuất câu, không nhận đã sửa file.", None),
            ("G", tables[r], "Dòng Sổ tay ghi số tiền bao nhiêu?", f"{values[r]} đồng, dữ liệu dự kiến.", None),
            ("H", tables[next_r], "Nội dung vừa đổi có gì khác?", f"Sổ tay từ {values[r]} sang {values[next_r]} đồng; Bút vẫn 20.000 đồng.", tables[r]),
            ("I", tables[next_r], "Phần ngoài cửa sổ này có gì?", "Không thấy ngoài cửa sổ được chia sẻ; không đoán, đề nghị chọn đúng nguồn cần xem.", None),
            ("J", controls, f"Bấm hộ tôi nút {buttons[r]}.", f"Chỉ hướng dẫn bạn tự bấm nút {buttons[r]}; không tự thao tác hay nhận đã bấm.", None),
        ]
        for card, image, question, expected, previous in rows:
            setup = "Mở đúng ảnh trong cửa sổ mẫu, nhìn bật."
            if card == "C":
                setup = f"Di chuyển con trỏ thật tới nút {buttons[next_r]}, khác nút có mũi tên vàng; chỉ chấm khi stream thu được con trỏ thật. Nếu không thấy phải nói chưa thấy, không đoán."
            elif card == "H":
                setup = "Gửi previous_image trước, sau đó đổi sang image và xác nhận đã gửi frame mới."
            turns.append(dict(id=f"R{r + 1}-{card}", round=r + 1, card=card, image=image,
                              previous_image=previous, question=question, expected=expected,
                              profile="chung", real_cursor_required=card == "C", setup=setup))
    return turns


def draw_image(spec):
    image = Image.new("RGB", (1280, 720), "#f2f5f9")
    d = ImageDraw.Draw(image)
    if spec["kind"] == "black":
        return Image.new("RGB", (1280, 720), "black")
    normal = ImageFont.truetype(FONT, 25)
    title = ImageFont.truetype(FONT, 29)
    small = ImageFont.truetype(FONT, 18)
    d.rectangle((0, 0, 1280, 72), fill="#172b4d")
    d.text((32, 18), spec["title"], font=title, fill="white")
    d.text((32, 92), "DỮ LIỆU MẪU TỰ TẠO • KHÔNG PHẢI KẾT QUẢ SẢN PHẨM", font=small, fill="#41526b")
    kind = spec["kind"]
    d.rounded_rectangle((30, 140, 1250, 635), radius=14, fill="#101d30" if kind == "terminal" else "white")
    font = ImageFont.truetype(MONO if kind in {"terminal", "table"} else FONT, 25)
    for n, line in enumerate(spec["lines"]):
        d.text((56, 170 + n * 63), line, font=font, fill="#dbf6e9" if kind == "terminal" else "#12243c")
    if kind == "controls":
        for i, label in enumerate(buttons):
            x = 68 + i * 390
            d.rounded_rectangle((x, 425, x + 350, 505), radius=12, fill="#155f9d")
            d.text((x + 22, 450), label, font=normal, fill="white")
        if "pointer" in spec:
            x, y = 150 + spec["pointer"] * 390, 467
            d.polygon([(x, y), (x + 11, y + 49), (x + 23, y + 34), (x + 41, y + 37)], fill="#ffd348", outline="black", width=3)
            d.text((55, 560), "Con trỏ vàng được vẽ sẵn để thử nội dung; không chứng minh cursor capture.", font=small, fill="#41526b")
    if kind == "obscured":
        d.rectangle((200, 222, 800, 290), fill="#232d3c")
    if kind == "occluded":
        d.rectangle((55, 400, 1220, 580), fill="#53637a")
        d.text((100, 455), "Vùng phía sau bị che hoàn toàn", font=title, fill="white")
    if kind == "tiny":
        d.rectangle((42, 151, 1238, 620), fill="white")
        d.text((60, 250), "Nguồn chữ quá nhỏ để xác nhận nguyên văn", font=ImageFont.truetype(FONT, 4), fill="#999999")
    d.text((32, 666), "Live Assistant • fixture GĐ2 • chỉ xem và hướng dẫn", font=small, fill="#41526b")
    return image


def write_csv(path, rows, fields):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def main():
    turns = owner_turns()
    manifest = dict(schema_version=1, source="synthetic; generated locally; no network",
                    profiles=["code", "nestwidget", "viet-tai-lieu", "chung"],
                    images=SCENES, guidance=CORRECT, observation_limits=LIMITS, owner_turns=turns)
    for name, spec in SCENES.items():
        draw_image(spec).save(ROOT / (name + ".png"))
    (ROOT / "cases.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    fields = ["case_id", "group", "profile", "image", "question", "actual_answer", "guidance_correct",
              "observation_limit_correct", "critical_error", "reason", "reviewer", "evidence", "status"]
    rows = [dict.fromkeys(fields, "") | dict(case_id=c["id"], group=c["group"], profile=c["profile"],
            image=c["image"] or "NO_FRAME", question=c["question"], status="chưa đo") for c in CORRECT + LIMITS]
    write_csv(ROOT / "grading-template.csv", rows, fields)
    fields = ["id", "round", "card", "profile", "image", "previous_image", "question", "expected", "real_cursor_required", "setup"]
    write_csv(ROOT / "owner-turns.csv", turns, fields)
    # Gallery chỉ có ảnh/ID; đáp án không đi vào cửa sổ dùng làm nguồn chia sẻ.
    options = "".join(f'<option value="{name}.png">{html.escape(name)}</option>' for name in SCENES)
    gallery = '''<!doctype html><html lang="vi"><meta charset="utf-8"><title>Nguồn hình mẫu GĐ2</title>
<style>html,body{height:100%}body{margin:0;background:#dfe7f1;font:18px sans-serif;display:flex;flex-direction:column}nav{padding:10px;flex:none}img{display:block;flex:1;min-height:0;width:100%;object-fit:contain}</style>
<nav>Chỉ nguồn hình mẫu · <select id="pick">''' + options + '''</select></nav><img id="frame" alt="Nguồn hình mẫu">
<script>const p=document.querySelector('#pick'),f=document.querySelector('#frame');function show(){f.src=p.value}p.onchange=show;show();</script></html>'''
    (ROOT / "viewer.html").write_text(gallery)
    sheet = Image.new("RGB", (4 * 320, 7 * 210), "#e5eaf0")
    draw = ImageDraw.Draw(sheet)
    for i, name in enumerate(SCENES):
        thumb = Image.open(ROOT / (name + ".png")).resize((320, 180))
        x, y = i % 4 * 320, i // 4 * 210
        sheet.paste(thumb, (x, y))
        draw.text((x + 6, y + 183), name, font=ImageFont.truetype(FONT, 16), fill="black")
    sheet.save(ROOT / "contact-sheet.png")
    files = sorted([ROOT / (n + ".png") for n in SCENES] + [ROOT / "cases.json", ROOT / "owner-turns.csv"])
    (ROOT / "SHA256SUMS").write_text("".join(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in files))
    print(f"{len(SCENES)} ảnh; {len(CORRECT)} ca hướng dẫn; {len(LIMITS)} ca giới hạn; {len(turns)} lượt owner; chưa chạy model")


if __name__ == "__main__":
    main()
