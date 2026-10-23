# Checklist nghiệm thu UI mới — L-53 / T5.96

Nguồn thiết kế: [4 artboard L-53](../docs/design/ui-l53/README.md); chữ chốt theo
[ui-copy](../docs/spec/ui-copy.md), gồm nhãn trình đọc màn hình ở mục18, trạng thái/tiền và G2 ở
các mục20/25. Đây là **checklist chưa chạy**, không phải duyệt code hoặc kết quả nghiệm thu.
Lượt soạn này chỉ docs; không test, Firefox, cổng, GPU hay API.

Ghi trước khi kiểm: revision UI/app/config, ngày giờ từ `date -Is`, trang chính/cài đặt/thu gọn,
viewport/zoom/chế độ màu, fixture dùng, tên người kiểm và đường dẫn log/ảnh. Mỗi dòng ghi
PASS/FAIL/UNRUN + bằng chứng; chưa đo không tick. Ảnh/log minh họa chỉ chứa dữ liệu giả.

| Mã | Việc kiểm | Điều kiện đạt / bằng chứng cần giữ | Kết quả |
|---|---|---|---|
| UI01 | Chữ đủ tương phản | Mỗi cặp chữ/nền thực tế **≥4,5:1**, kể cả chữ phụ, lỗi, trạng thái, nút và nền tin người dùng; kiểm sáng/tối nếu được hỗ trợ. Ghi hai màu đã ghép alpha + tỷ lệ, không suy từ màu trong bản vẽ | UNRUN |
| UI02 | Vùng bấm | Mọi nút đang hiển thị có vùng bấm thực **rộng và cao ≥44 CSS px** ở viewport/zoom kiểm. Đo bounding rect, không lấy cỡ icon/font hoặc khai báo min-height làm bằng chứng; không chồng vùng bấm | UNRUN |
| UI03 | Tab / Shift+Tab | Đi qua được mọi nút chính đang hiện và được phép dùng, theo thứ tự đọc hợp lý, có focus nhìn rõ, không bị thanh cố định che. Khi đổi trạng thái, kiểm tiếp nút vừa được mở khóa; disabled/hidden không bắt buộc nhận Tab | UNRUN |
| UI04 | Kích hoạt bàn phím | Enter/Space kích hoạt đúng nút/select/summary; phím Gửi ngay không cướp thao tác khi gõ hoặc chọn. Esc Hủy câu trả lời giữ phiên; Dừng phiên là thao tác khác. Mở/đóng panel trả focus hợp lý, không kẹt bàn phím | UNRUN |
| UI05 | Nút chỉ icon | Có **aria-label tiếng Việt đúng hành động**; không dùng emoji/title làm tên duy nhất. Icon trang trí không bị đọc lặp. Tên khi bật/tắt hoặc mở/đóng phản ánh hành động/trạng thái, không chỉ “nút”/“biểu tượng” | UNRUN |
| UI06 | Tên mọi điều khiển | Nút, input/select, summary, meter có tên truy cập; label-for/aria-labelledby trỏ ID có thật và duy nhất. Giữ cấu trúc heading/main và vùng thông báo | UNRUN |
| UI07 | Không chỉ dùng màu | Nghe/Nhìn/Nói/Đang xử lý/Mất kết nối/Tạm dừng/Lỗi/Chạm trần đều có chữ rõ bên cạnh màu/icon. Kiểm bằng dữ liệu giả từng trạng thái; không chỉ dấu chấm đổi xanh/đỏ hoặc waveform | UNRUN |
| UI08 | Chữ theo ui-copy | Nhãn nút, tooltip, placeholder, lỗi, tên truy cập, đếm ngược, tiền/unknown/ước tính/đọc dự phòng đúng mục tương ứng. Giá trị thật thay chỗ giữ số, không hiện dấu ngoặc vuông, model/tiền mẫu hoặc thông số thiết kế | UNRUN |
| UI09 | Đọc màn hình | Lời người dùng đọc ở bản final; trợ lý đọc một lần khi done, không đọc mỗi delta. Giữ dấu bị ngắt, đếm ngược không đọc mỗi giây, vạch mic không đọc liên tục. Không dùng aria-live để che thiếu chữ trạng thái nhìn thấy | UNRUN |
| UI10 | Giữ hành vi/ID | ID hiện có duy nhất, handler/label/selector smoke vẫn trỏ đúng nút thật. Không giữ ID trên phần tử giả/ẩn để test qua khi nút người dùng bấm không hoạt động | UNRUN |
| UI11 | Tiền và hội thoại | Tiền theo phiên/lượt/ước tính/unknown giữ nghĩa, không cộng hủy lần nữa. Bảng cuộn không che điều khiển; vẫn xuất CSV/JSON. Khi kiểm >300 lượt dùng __laTien(), không đếm đủ tiền chỉ bằng DOM300dòng | UNRUN |
| UI12 | Thu gọn / cài đặt | Mở được bằng bàn phím, không tạo ID trùng hoặc nút mất tên khi thu gọn; trạng thái phiên/Nghe/Nhìn và cách dừng vẫn rõ. Lưu cài đặt chỉ báo xong sau ACK; không tự bật quan sát/nhớ | UNRUN |
| UI13 | Kích thước và focus | Kiểm viewport chính/thu gọn và zoom200%: chữ/nút/tooltip không mất, cuộn được, focus không ra vùng vô hình. Chỉ cần cuộn ngang ở bảng nhiều cột nếu thiết kế có; nút dừng vẫn tìm và dùng được | UNRUN |
| UI14 | Riêng tư / G2 | Cảnh báo nguồn và chữ gửi dữ liệu không mất khi dàn trang. G2 chỉ hiện khi do_g2=1; giữ ACK/arm một lần/ẩn mã sau xác nhận và bản chép. Không đưa đáp án/mã vào khung chia sẻ để làm đẹp số | UNRUN |

## Các móc cần giữ khi dàn lại

Danh sách dưới là nhóm trọng yếu, **không phải cho phép đổi các ID còn lại**. Đối chiếu toàn bộ ID
đang dùng trong `web/app.js`, các module và `web/tests`; thêm wrapper/class được, không nhân bản ID.

| Nhóm | ID / móc hiện có |
|---|---|
| Phiên và nguồn | btn-bat-dau, btn-dung-phien, btn-dung-tra-loi, btn-chia-se, btn-dung-chia-se, btn-kiem-con-tro, btn-tam-nghe, btn-tam-nhin, ho-so |
| Gửi câu | dem-nguoc, dem-nguoc-chu, btn-gui-ngay-luot, form-chu, o-chu, btn-gui-chu |
| Trạng thái | den-he-thong, den-ket-noi, den-phien, den-nghe, den-nhin, den-xu-ly, den-model, den-chi-phi, den-tran-tien, thong-bao |
| Hội thoại / tiền | hoi-thoai, doc-hoi-thoai, bt-bang, bt-csv; data-session/data-turn/data-cot; window.__laTien(), window.__laSoDo() |
| G2 | the-g2, g2-the, g2-xac-nhan, g2-bo-nhan, g2-cau-tiep, g2-trang-thai, g2-nguon, g2-chep, g2-ban-chep |
| Cài đặt / thiết bị | cd-giong, cd-model, cd-luu, cd-mac-dinh, tb-vach-mic, btn-am-thu; các nhãn for/aria-labelledby đi cùng |

## Các lớp kiểm sau khi UI được gộp và có quyền chạy

1. **CPU/source:** đọc `style.css` tính màu chữ/nền (công thức luminance sRGB), test tên/ID và logic
   validator bằng fixture. Các cặp token thật của L-53 phải có trong test; không tự nới tỷ lệ khi màu không đạt.
2. **Firefox headless, fake:** `web/tests/smoke-a11y-firefox.mjs` và
   `web/tests/smoke-ws-firefox.mjs`; app fake, không API/GPU/loa. Phải giữ ID và hành vi WS/G2/tiền/nối lại,
   không chỉ chụp ảnh bố cục. Cần slot/cổng riêng của lead, không chạy khi buổi bù hoặc MÁY YÊN.
3. **Thiết bị/người dùng:** bàn phím/focus/Orca và điều kiện cửa sổ thật chỉ kiểm sau GO; headless/source
   không thay xác nhận người dùng dùng được hoặc có tiếng thực. Ghi riêng các mục còn UNRUN.

**Khoảng trống của kiểm hiện tại:** `a11y-style.test.mjs` chỉ đọc token/cặp đã liệt kê; chưa chứng minh
mọi cặp trên DOM mới. Smoke-a11y hiện cho chữ lớn3:1, trong khi checklist này yêu cầu chữ **4,5:1**;
pass smoke cũ chưa đủ UI01. Vòng Tab cũ chỉ đi8bước; chưa chứng minh tới hết mọi nút chính ở mọi trạng
thái. T5.96 phải thêm test vùng bấm44px/tên truy cập, Tab đầy đủ và chữ đi cùng màu. Không ghi PASS từ
khai báo CSS hoặc bộ test cũ khi thiếu kiểm tương ứng; thay parser test khi CSS đổi chỉ sau review,
không bỏ assert/skip để che lỗi UI.

Khi đủ bằng chứng, bàn giao revision + log từng lớp, ảnh fixture và bảng FAIL/UNRUN còn lại cho lead.
Chốt UI đạt khi các mục bắt buộc có bằng chứng trên **bản UI đã gộp** và người review xác nhận;
việc duyệt artboard L-53 không tự chốt khả năng truy cập hay G2.
