# Audit chữ UI L-53 — 2fd0b6e

**Nguồn:** `2fd0b6e613bab99bb732aef9619be472b8599c7d`. **Người rà:** la-po, 2026-10-23 18:42:33 +0700.
**Đối chiếu:** ui-copy mục21–26, blob `88b667af446a7c7f65043a9593cccf6ee1433740`; mục26 có dẫn các câu cũ cần giữ. L-53 ở docs/decisions.md dòng58 yêu cầu chữ mới qua PO, giữ chữ/ID đang dùng cho smoke, a11y và G2.

**Kết luận tại đúng pin:** chưa chốt toàn bộ chữ UI. Có **3 điểm P2** về điều kiện báo trạng thái, **10 điểm P3** về lời/nhãn cần sửa hoặc chốt. Đã báo trực tiếp frontend các P2, không đợi báo cáo. Không thấy lỗi thiếu dấu hoặc câu hướng dẫn tĩnh hoàn toàn bằng tiếng Anh; vẫn có mã kỹ thuật tiếng Anh lọt vào Nhật ký. Đây là đọc mã và quét chuỗi, **không chạy test/Firefox/âm thanh/877x/GPU/API, 0đ**; không nhận số PASS frontend báo làm bằng chứng PO đã thử UI.

## Phạm vi đã rà

Tám file chính: index.html (366 dòng), app.js (1750), settings.js (247), mini.html (35), mini.js (73), mini.css (76), mini-bridge.js (318), privacy-copy.js (14): tổng2879 dòng nguồn. Rà chuỗi hiển thị, nhãn trợ năng, tooltip, placeholder và đường chọn/gắn chữ; không review toàn bộ giao thức hay mọi nhánh code ngoài việc đó. CSS mini không có chữ sinh thêm bằng content; có clamp hai dòng và dấu ngắt riêng.

Đọc thêm các chuỗi liên quan trực tiếp mục21–25 được app gọi: mic-level.js, trial.js, share-warn.js, g2-card.js, canh-bao-tien.js và phần dấu nguồn dự phòng của cost-table.js. Hội thoại/giá/tên model/tên giọng/tên cửa sổ do máy chủ hoặc người dùng đưa vào không phải bản dịch tĩnh; không dùng dữ liệu cá nhân để thử chúng. Các message máy chủ chưa biết đi qua cauThongBao và lời lỗi Cài đặt chưa được chứng minh luôn là tiếng Việt bởi lần rà này.

## P2 — cần xử lý trước khi đóng phần trạng thái

| Mã | File:dòng tại pin | Chữ/điều kiện còn lệch → đề nghị |
|---|---|---|
| C01 — R10 còn thứ tự | app.js:1402–1413 | Đã kiểm đúng turn, barge_in và không phải mẫu; nhưng đặt cờ/vẽ **Bạn vừa nói chen — Đã ngừng câu trả lời trước** trước player.dung. Mục26 yêu cầu căn cứ đúng lời cũ đã dừng. Chốt cờ sau thao tác/xác nhận dừng; không lấy comment “ở trên” thay cho thứ tự mã. Chưa tái hiện sai trên UI. |
| C02 — mini vẫn mời nghe khi phát mẫu bằng loa | app.js:1518–1523; mini-bridge.js:54–66 | Gói mini không xét dangPhatMau; state hội thoại giữ idle lúc Nghe thử, nên mini rơi về **Đang nghe**, dù ô Nghe/dải chính đã báo **Tạm nghỉ khi trợ lý nói**. Đồng bộ trạng thái nghỉ do mẫu; không biến thành người dùng đã bấm Tạm dừng nghe. |
| C03 — mất micro nhưng còn mời nói | app.js:571–595, 843–861 | micBiDong tắt stream rồi thử mở lại; khi lỗi chỉ hiện thông báo, không vẽ lại ô Nghe/dải. moTaDai cũng không xét thiếu mc.stream. Có đường giữ **Đang nghe** trong lúc micro chưa sẵn sàng. Đề nghị trạng thái **Micro chưa sẵn sàng. Đang thử mở lại; phiên vẫn bật.**; hết thử thì bỏ lời hứa đang thử. Không gọi đây là người dùng tạm dừng nghe. |

C01 đã báo trước ở review M3; C02/C03 đã gửi frontend ngay trong audit. Các đường trên được suy từ mã, không phải phép thử rút micro hoặc nói chen thật.

## P3 — chữ cần sửa/hoàn thiện

| Mã | File:dòng tại pin | Cũ/thiếu → câu đề nghị hoặc việc cần chốt |
|---|---|---|
| C04 — thời gian cấu hình bị làm tròn | app.js:860–861 | 1500ms thành **im khoảng 2 giây**. Đề nghị **Nói xong, im khoảng 1,5 giây để gửi. Muốn gửi sớm, bấm Gửi ngay.** Lấy số từ cấu hình, dấu phẩy tiếng Việt; 2000ms là2. Không đổi deadline/ceil của đếm ngược. Mục26 dùng đồng hồ thật; 5giây là mặc định, không cố định mọi cấu hình. |
| C05 — tooltip gửi bằng lời thiếu điều kiện | index.html:92 | **…hoặc nói “xong”/“hết” ở cuối câu.** chưa nhắc nói tách riêng, dễ bị hiểu cứ nối từ vào câu là gửi. Thay phần này bằng **Ngừng một nhịp rồi nói rõ “Xong.” hoặc “Hết.”, sau đó im; nếu chưa thấy gửi thì bấm Gửi ngay.** Giữ hướng dẫn Enter/Space khi không đứng trên ô/nút nhận phím. |
| C06 — thẻ Nhìn thiếu loại nguồn | app.js:1590; index.html:45 | Luôn **Đang nhìn: {tên}** khi đang nhìn; mục26 muốn phân biệt **Cửa sổ: {tên} / Toàn màn hình: {tên} / Đang chia sẻ — chưa rõ kiểu nguồn**. Thêm loại từ helper đã xác nhận, giữ lời nhắc/Đo đạc; không suy loại từ tiêu đề. Giữ chuỗi/ID cũ nếu smoke cần, thêm nhãn thay vì đổi hàng loạt. |
| C07 — thiếu thẻ Hồ sơ việc ở dải trên | index.html:38–50, 86 | Dải trên chưa có Hồ sơ việc như mục26; tên vẫn xem được ở ô chọn Điều khiển. Bổ sung hồ sơ đã được máy chủ xác nhận lên dải; không lấy lựa chọn còn chờ xác nhận làm hồ sơ đã áp dụng. Đây là thiếu vị trí hiển thị, không phải mất chức năng chọn hồ sơ. |
| C08 — câu hứa model quá chắc | index.html:258 | **Model được báo đúng ở mỗi câu trả lời.** → **Xem model thực tế của lượt trong bảng Chi phí từng lượt.** Khi chưa có metadata, trang còn có lời chưa rõ/theo cấu hình; tránh hứa mỗi câu luôn có đủ tên. |
| C09 — mã tiếng Anh ở Nhật ký Thu gọn | app.js:1558; mini-bridge.js:284–310 | Có thể hiện **Thu gọn: pip/popup (PiP: unsupported/NotAllowedError/nap: …)** hoặc mã dong_khi_nap/het_gio. Dùng **Thu gọn: khung nổi / cửa sổ nhỏ dự phòng**, lý do **trình duyệt không hỗ trợ / chưa cho phép / chưa nạp được / đã đóng khi đang nạp**. Không cần thay tên giao thức; chỉ đổi lời người dùng đọc. |
| C10 — câu đầu mini bị cắt ở viết tắt | mini-bridge.js:36–39 | Regex coi dấu chấm trước khoảng trắng là hết câu; **Bạn chọn TP. HCM ở dòng đầu.** sẽ chỉ còn **Bạn chọn TP.** Xử lý viết tắt thường gặp trước khi chốt câu; giữ nguyên chữ thật/giới hạn160 ký tự và dấu ngắt riêng. Đây là phân tích regex, chưa chạy test. |
| C11 — thiếu lời giải thích dấu dự phòng | cost-table.js:48–51, 124–128 | Có **Lượt này dùng nguồn dự phòng**, nhưng phần vẽ ô chỉ gán textContent, chưa có lời giải thích ở mục23. Bổ sung lời đã chốt: **Yêu cầu của lượt này đã được chuyển sang nguồn trả lời dự phòng. Điều này chưa xác nhận câu trả lời đã thành công; tiền vẫn nằm trong trần ngày chung.** Không coi dấu trong bảng tiền là lỗi vì nó không nằm cạnh bong bóng hội thoại. |
| C12 — nhật ký tai nghe nói như đã áp dụng | app.js:1649–1651 | Ngay lúc tích ô đã ghi **Đang dùng tai nghe: cho phép nói chen.** dù mới gửi yêu cầu. Đề nghị **Đã yêu cầu dùng tai nghe; chờ xác nhận nói chen.** Chỉ báo đã bật theo audio_device/features được xác nhận; không suy từ ô tích (mục26). |
| C13 — số mức thu trong Nhật ký khác lời nhắc | app.js:1268; mic-level.js:12/25–26 | Helper dùng dấu phẩy/phần lẻ đúng mục21; Nhật ký dùng Math.round, ví dụ35,5% thành36%. Tái dùng định dạng phần trăm đã duyệt hoặc bỏ dòng số trùng; số này là lúc Bắt đầu, không phải đo liên tục. Không đổi ngưỡng phía trang. |

Các câu đề nghị mới là kết quả PO review, chưa được áp vào code trong báo cáo. P3 không được dùng để tự đổi ID, khóa giao thức, câu smoke hay chính sách đã duyệt.

## Phần khớp và giới hạn kết luận

| Nhóm | Đã đối chiếu ở mức mã |
|---|---|
| Mục21 | Lời nhắc mức thu/tắt tiếng, hai lệnh chép, micro mặc định có thể khác Firefox, trang không tự chỉnh. Giữ thời điểm lúc Bắt đầu. C13 chỉ ở dòng Nhật ký trùng. |
| Mục22 | Nhãn/nút/tooltip Nhật ký dùng thử, sáu cách cứu, chưa ghi không coi là0, mất kết nối/thiếu ACK/trùng yêu cầu đều phân biệt; ẩn khung không dừng tính thời gian. Không dùng số mẫu làm ngày đạt. |
| Mục23 | Notice “Đang thử…”, tiền trong trần chung, tên nguồn chung khi chưa có tên tin cậy; dấu theo lượt ở bảng tiền. C11 còn thiếu lời giải thích. Cờ tắt không tự sinh dòng dự phòng chỉ từ danh sách model. |
| Mục24–25 | Cảnh báo monitor/nguồn chưa rõ đúng chữ; screen theo mediaSource không bị dịch thành Toàn màn hình; G2 chặn monitor nhưng không chặn chưa rõ. 30 thẻ/5 lượt phụ, ACK/clear/chưa chắc/ẩn mã/chép JSON đúng nhãn, chưa có dữ liệu không báo đã chép. |
| Mục26 — nút/cài đặt | Gửi khác Gửi ngay; Hủy khác Dừng phiên; Cài đặt/Về phiên/Lưu/Về mặc định đúng. Nghe thử0đ trong máy, không tự đổi giọng đã lưu; lỗi mẫu đúng bảng. Quan sát/nhớ chờ sau G2; phím tắt GNOME là ví dụ. |
| Mục26 — riêng tư/mini | R08 hai nơi cùng helper theo local/shop/fake/chưa rõ, không cố định model/dịch vụ. Mini có câu mất kết nối/trần tiền đúng trạng thái phiên, câu đầu160 ký tự/hai dòng và dấu ngắt ngoài clamp. C02/C10 là phần còn lại. PiP chính/popup dự phòng đã nối, không có câu hứa luôn nổi trên mọi ứng dụng. |

**Tiếng Anh và dấu:** tám file chính đều không có ký tự thay thế U+FFFD hay dòng khác dạng NFC trong lần quét đọc. Nhãn tĩnh tiếng Việt đủ dấu; các tên Live Assistant/Firefox/GNOME/Model/Code, JSON/CSV/API/token, Esc/Enter/Space, đơn vị ms/Hz/dBFS/WAV và trường displaySurface/mediaSource là tên/đơn vị hoặc dữ liệu đo được giữ có chủ ý, không phải câu tiếng Anh chưa dịch. Các mã lý do ở C09 nên dịch trước khi đưa cho người dùng. Không xác nhận chữ/font không bị cắt hoặc đọc đúng bằng trình đọc màn hình từ kiểm nguồn này.

**Tin sau thời điểm ghim:** frontend18:40 báo `4e08bce8160f419ab8d8906029805750cda21449` sửa C01/C02/C04, C03 đang làm riêng. Chưa đọc hash đó trong audit này; **không đổi kết luận của pin2fd0b6e thành đã sửa**. Cần đối chiếu hash mới, không chạy lại smoke/API từ báo cáo.

## Soát tiếp câu micro — eb90733 / 425bec0

Theo frontend18:57, đọc `eb90733dd2e3e370366758e4d8806bf66ebd285c`: ô Nghe và dải chính đã dùng **Micro chưa sẵn sàng** khi mất micro; câu **Đang thử mở lại; phiên vẫn bật.** đúng khi vòng thử còn chạy. **C03 chưa đóng đầy đủ:** vòng app:580 dừng ở20 lần nhưng mô tả ở851 luôn nói đang thử và không có nhánh hết thử. Cần dùng câu hết thử đã chốt thêm vào ui-copy26.

Đọc tiếp `425bec0:web/app.js:1532–1537` và `mini-bridge.js:57–71/100–103`: gói mini có chờ/phát mẫu nhưng chưa có trạng thái thiếu micro; vẫn có thể hiện **Đang nghe** khi stream đã null. Dùng **Micro chưa sẵn sàng** cho mini, cùng điều kiện phiên còn bật; giữ khác tạm dừng do người dùng. Đã báo frontend/voice/lead; chỉ đọc mã, không chạy smoke/test hoặc rút micro thật. Các số đếm/phát hiện của pin2fd phía trên giữ làm lịch sử, không cộng thành lỗi mới độc lập.
