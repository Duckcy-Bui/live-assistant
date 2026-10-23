# UI mới L-53: đối chiếu với trang hiện tại (T5.91)

Bản thiết kế: `docs/design/ui-l53/` (bản sao canvas https://claude.ai/artifact/7CvDcNAKzcm7zEP2ZL36mK). Trang hiện tại: `web/index.html`, `web/style.css`, `web/app.js` trên main `2f5ec08`. Người viết: la-frontend, 23/10/2026. Chỉ đọc mã và bản vẽ; chưa chạy Firefox.

Câu chữ hiển thị theo `docs/spec/ui-copy.md` (la-po T5.95). Chỗ bản vẽ lệch ui-copy thì giữ ui-copy.

## 1. Ràng buộc cứng phát hiện khi đối chiếu

| # | Ràng buộc | Hệ quả cho bản vẽ |
|---|---|---|
| R1 | CSP mỗi phản hồi: `default-src 'none'; … font-src 'self'` (`server/app/ws.py:69`); `test_ready_health_va_csp` cấm `http:`/`https:` trong CSP | Không tải Google Fonts. Tự host Be Vietnam Pro + JetBrains Mono trong `web/fonts/` (TTF có sẵn trên máy, kèm license). Không đổi CSP |
| R2 | Cỡ chữ tối thiểu 0.85rem = 13.6px: `a11y-style.test.mjs` đọc `style.css`; `smoke-a11y` đo chữ đang hiện ≥ 13.5px | Bản vẽ dùng 12px và 13px cho nhãn phụ. Trang dùng 0.85rem (13.6px) cho các nhãn đó |
| R3 | `a11y-style.test.mjs` cần hai bộ biến màu sáng và tối (`toi.nen !== sang.nen`), tương phản ≥ 4.5 cho `--chu/--phu/--nhan/--do` trên `--nen/--khoi` | Bản vẽ chỉ có nền tối. Phải chọn: (a) trang luôn tối, sửa test cho một bộ token; hoặc (b) giữ bộ sáng cho `prefers-color-scheme: light`. Đề xuất (a), vì chủ dự án duyệt nền tối. **Cần lead chốt** |
| R4 | Trang giữ phiên WS, luồng chia sẻ màn hình và micro; điều hướng sang trang khác sẽ cắt hết | Artboard 3 vẽ Cài đặt là trang riêng (“← Về phiên”). Trên app phải là khung hoặc vùng trong cùng trang (`#cai-dat` hiện là `<details>`), không đổi URL |
| R5 | Không có lớp phủ hay cửa sổ nào ngoài trang; Firefox 153 trên GNOME Wayland | Artboard 4 (thu gọn nổi) cần cơ chế riêng, xem mục 4 |

Tương phản các cặp màu bản vẽ (tính theo WCAG): chữ phụ `#A3AAB4` trên nền/khung/ô 8.02/7.61/7.22; chữ `#E8EAED` trên nền 15.58; nghe `#7FD8CC` trên ô 10.15; chữ nút Bắt đầu `#08110F` trên `#2F8F84` 4.91; nói `#F3D9A8` trên `#2A2213` 11.45; nói chen `#F2B48A` trên khung 9.90; tin người dùng `#E8EAED` trên `#1E2A3A` 12.04. Tất cả ≥ 4.5. Vạch micro `#2F8F84` trên `#23282E` 3.81 là đồ hoạ (cần ≥ 3), đạt.

## 2. Đối chiếu từng màn hình

### 2.1 Phiên chính (artboard 1)

| Thành phần bản vẽ | Trang hiện tại | Việc |
|---|---|---|
| Header: logo, tên, câu “Trợ lý chỉ xem…”; chip Model, chip “Hôm nay [đ] / 20.000đ”, nút Cài đặt | `<header>` có h1 + `#che-do`; Model ở `#den-model`; tiền ngày ở `#bt-tong-ngay` / `#den-chi-phi` | Dựng lại header, chip lấy chữ từ phần tử cũ (giữ id) |
| Dải trạng thái 5 ô: Phiên, Nghe, Nhìn, Hồ sơ việc, Chi phí phiên | `.khoi.den` 9 mục: Hệ thống, Kết nối, Phiên, Nghe, Nhìn, Xử lý, Chi phí, Model, + `#giu-thuc`, `#den-tran-tien` | Đổi kiểu sang ô. Hệ thống, Kết nối, Xử lý, cảnh báo trần **không bỏ** (smoke và a11y dùng); đưa vào ô hoặc dòng phụ |
| Hội thoại dạng bong bóng (người dùng phải, trợ lý trái, dòng “Có kèm ảnh · model · [đ]”) | `#hoi-thoai` là `<ol>`, mỗi lượt `<li>` | CSS bong bóng trên `<li>` cũ; dòng phụ dưới câu trả lời là phần mới, cần la-po chốt chữ |
| Dòng “Đang trả lời…” màu hổ phách trong hội thoại | `#den-xu-ly` ở dải trạng thái | Thêm chỉ báo, giữ `#den-xu-ly` |
| Ô gõ + nút “Gửi ngay” | `#form-chu`, `#o-chu`, `#btn-gui-chu` chữ “Gửi” | **Không đổi chữ nút thành “Gửi ngay”**: “Gửi ngay” đã là `#btn-gui-ngay-luot` trong `#dem-nguoc` (gửi câu nói đang chờ). Hai nút cùng chữ khác việc sẽ gây nhầm. Giữ “Gửi”, báo la-po |
| Cột phải “Điều khiển”: 6 nút lưới 2 cột (Bắt đầu, Dừng phiên, Tạm dừng nghe, Tạm dừng nhìn, Chọn lại cửa sổ, Hủy câu trả lời (Esc)), Hồ sơ việc, Tai nghe | `#vung-dieu-khien`: 10 điều khiển + `#ho-so` + `#tai-nghe` | Bản vẽ thiếu Chia sẻ cửa sổ (trạng thái đầu), Dừng chia sẻ, Kiểm con trỏ, Tự quan sát. Giữ cả bốn, xếp sau 6 nút chính. Thứ tự Tab: smoke-a11y Tab **8 lần** từ đầu trang, cần gặp `btn-bat-dau` rồi `btn-chia-se`, và không gặp `btn-dung-phien` (disabled) |
| “Màn hình đang chia sẻ”: ảnh xem trước, Nguồn, Khung gửi | `#xem-truoc`, `#mh-nguon`, `#mh-gui` nằm trong `<details>` Đo đạc | Đưa ảnh xem trước ra cột phải. Giữ chú thích “chỉ nằm trong bộ nhớ trang” (riêng tư). Đo đạc giữ phần còn lại |
| “Micro và loa”: vạch micro | `#kiem-tb`: `#tb-vach-mic` (role=meter), `#tb-mic`, nút `#btn-am-thu`, `#tb-loa-chu` | Dời khối vào cột phải, giữ đủ phần loa (bản vẽ thiếu) |
| Không có trong bản vẽ | `#gioi-thieu` (riêng tư, `#noi-xu-ly`, `#rieng-tu-giong`), `#dem-nguoc`, `#soan-nen`, `#thong-bao`, `#nhac-nguon`, `#muc-thu`, `#con-tro-chu`, `#quan-sat-chu`, `#the-g2`, `#dung-thu`, `#bang-tien`, `#ghi-nho`, Đo đạc | Giữ tất cả. Đặt dưới hai cột hoặc trong cột tương ứng, không ẩn đi |

### 2.2 Chỉ báo trạng thái (artboard 2)

Năm trạng thái: Đang nghe (vạch mức), Đang chờ bạn nói tiếp (đếm giây), Đang nói (nút Hủy câu trả lời), Bạn vừa nói chen, Đã tạm dừng nghe (nút Tiếp tục nghe). Màu và chữ cùng đổi.

- Dữ liệu đã có: `state` (listening/user_speaking/thinking/speaking), `mic_level` (T5.49), đếm ngược `#dem-nguoc`, tạm nghe `#btn-tam-nghe`, `tts_stop {reason: "barge_in"}` cho nói chen.
- Mới: một dải chỉ báo đặt trên khung hội thoại, `role="status"`. Không thay `#den-nghe`/`#den-xu-ly` (smoke đọc chữ hai phần tử này).
- Câu phụ (“Nói xong im khoảng 5 giây…”, “Giọng trong máy · bấm Esc…”) cần la-po chốt. Số giây chờ lấy từ cấu hình thật (`end_of_turn_silence_ms`), không ghi cứng 5.
- Nút trong dải (Hủy, Tiếp tục nghe) gọi lại hàm của nút cũ, không tạo đường điều khiển thứ hai.

### 2.3 Cài đặt (artboard 3), la-voice làm T5.92

| Mục bản vẽ | Hiện có | Ghi chú |
|---|---|---|
| Model lượt thường | `#cd-model` | Có |
| Model “nghĩ kỹ” | Không | Cấu hình máy chủ (L-36: heavy tạm Haiku). Cần brain/server |
| Giọng chính + Nghe thử | `#cd-giong`; chưa có Nghe thử | Nghe thử cần voice; giọng trong máy 0đ |
| Trần mỗi ngày (ô nhập) | Không; trần từ cấu hình (T5.60) | Cho sửa trần trên trang là đổi chính sách tiền. **Lead quyết** |
| Thanh “Đã dùng hôm nay”, câu cảnh báo 80% | Tiền ngày có; bản giả cảnh báo ở 16.000đ (80%) | Kiểm ngưỡng thật với la-brain |
| Tự quan sát, Nhớ qua các buổi (ô tích) | `#btn-quan-sat` ở điều khiển; ghi nhớ theo hồ sơ ở `#ghi-nho`; `#cd-quan-sat`/`#cd-ghi-nho` chỉ đọc | Giữ hành vi hiện tại; ô tích chỉ là cách hiện |
| Chặn máy tự ngủ (một ô tích) | 3 lựa chọn `input[name=cd-giu-thuc]` (smoke dùng `idle+suspend`) | Không gộp thành một ô; giữ 3 lựa chọn |
| Lệnh bằng giọng nói | `#cd-lenh-noi` | Có |
| Phím tắt Super+Alt+L/V | `bin/la-ctl`; user-guide ghi đây chỉ là **ví dụ, chưa gán** trên máy | Không hiện như phím đã có. Esc là phím thật trong trang |
| Nút Lưu | `#cd-luu`; còn `#cd-mac-dinh` (Về mặc định) | Giữ cả hai |

### 2.4 Thu gọn nổi (artboard 4)

Khung nổi góc màn hình (trạng thái, câu trả lời gần nhất, 3 nút, model, tiền) và dạng viên thuốc. Trang hiện không có gì tương ứng.

Lựa chọn trên Firefox 153 + GNOME Wayland, đều **chưa kiểm**:

1. **Document Picture-in-Picture**: `libxul.so` của máy có chuỗi `DocumentPictureInPicture` (10 lần), nhưng có thể đang tắt bằng pref. Nếu bật được thì cửa sổ nổi luôn ở trên, cùng tài liệu, có nút thật. Cần chủ dự án thử trong 1 phút.
2. **`window.open` cửa sổ nhỏ + `BroadcastChannel`**: chạy được ở mọi Firefox. Wayland không cho trang tự đặt vị trí hay luôn ở trên; người dùng bật “Luôn ở trên” bằng menu cửa sổ GNOME. WS, micro và chia sẻ vẫn nằm ở trang chính; đóng cửa sổ nhỏ không ảnh hưởng phiên.
3. **PiP video** (vẽ trạng thái lên canvas rồi phát thành `<video>`): chỉ xem được, không bấm được nút. Loại.

Đề xuất: một spike nhỏ (T5.9x riêng) thử (1). Không được thì làm (2). Không gộp vào T5.91.

## 3. Id và chữ không được đổi

Lấy từ `web/tests/smoke-ws-firefox.mjs`, `web/tests/smoke-a11y-firefox.mjs`, `web/tests/a11y-style.test.mjs`, và mã T5.83 g2-card, T5.65 trial, cost-table.

- **Trạng thái:** `den-he-thong`, `den-ket-noi`, `den-phien`, `den-nghe`, `den-nhin`, `den-xu-ly`, `den-chi-phi`, `den-model`, `den-tran-tien`, `giu-thuc`, `che-do`.
- **Điều khiển:** `btn-bat-dau`, `btn-dung-phien`, `btn-dung-tra-loi`, `btn-chia-se` (chữ “Chọn lại cửa sổ” sau khi chia sẻ), `btn-kiem-con-tro`, `btn-tam-nghe`, `btn-quan-sat`, `ho-so`, `tai-nghe`, `dem-nguoc`, `btn-gui-ngay-luot`, `soan-nen`, `quan-sat-chu`, `con-tro-chu`, `nhac-nguon`, `thong-bao`.
- **Hội thoại:** `hoi-thoai` (`#hoi-thoai li`), `doc-hoi-thoai` (aria-live polite, nguyên khối), `form-chu`, `o-chu`, `btn-gui-chu`.
- **Micro/loa:** `tb-mic`, `tb-mic-chu`, `tb-vach-mic` (role=meter, aria-valuenow/valuetext), `btn-am-thu`, `tb-loa-chu`.
- **Tiền:** `bang-tien`, `bt-bang` (`tbody tr[data-turn]`, `td[data-cot=…]`, `td.vach`, `tr[data-tts-text-sent]`), `bt-tong-phien`, `bt-gio`, `bt-csv`.
- **G2/trial/nhớ/cài đặt/đo đạc:** mọi id `g2-*` và `the-g2`; `dung-thu` và `dt-*`; `ghi-nho` và `gn-*`; `cai-dat` và `cd-*` (cả `input[name=cd-giu-thuc]`); `mh-gui`, `mh-nguon`, `xem-truoc`, `nhat-ky`; `noi-xu-ly`, `rieng-tu-giong`.
- **Cấu trúc a11y:** đúng 1 `<main>`, 1 `<h1>`; mọi điều khiển có tên truy cập; Esc trên `#ho-so` không hủy câu trả lời; Esc trên nền trang thì hủy.

## 4. Rủi ro

1. **Smoke so chữ nguyên văn.** Đổi chữ nào (dù chỉ để giống bản vẽ) cũng phải sửa smoke cùng commit và theo ui-copy. Cách giảm rủi ro: mốc đầu chỉ đổi CSS và vị trí, không đổi chữ.
2. **Dời phần tử giữa các khối** đổi thứ tự Tab và thứ tự đọc của trình đọc màn hình. Header mới có nút Cài đặt, và `#gioi-thieu` (summary) đứng trước: tổng điểm dừng trước `btn-bat-dau` phải dưới 8. Chạy lại smoke-a11y sau mỗi mốc.
3. **Màn hẹp:** bố cục hai cột phải xuống một cột (bản vẽ dùng flex-wrap); bảng tiền 9 cột vẫn cuộn trong `.bang-cuon`.
4. **Nền tối duy nhất** (R3) làm mất chế độ sáng. Ai đang dùng nền sáng sẽ thấy khác.
5. **Ảnh xem trước ở ngoài Đo đạc** làm hình chia sẻ luôn hiện trên trang. Khi chia sẻ một tab chứa chính trang app, ảnh có thể lồng vào chính nó (gương vô tận); khung G2 đã ẩn mã sau ACK nên không lộ mã thẻ.
6. **Thu gọn nổi** phụ thuộc Firefox/Wayland (mục 2.4).
7. **Phần mới cần server** (model nghĩ kỹ, Nghe thử, sửa trần) không thuộc trang. Làm sai thứ tự thì có nút chưa có tác dụng.

## 5. Ước lượng (thô, theo các việc T5.x đã làm hôm nay; mỗi mốc gồm unit + smoke-ws + smoke-a11y)

| Mốc | Nội dung | Ước lượng |
|---|---|---|
| M0 | Tài liệu này | xong |
| M1 | Font tự host, token màu tối, nút ≥ 44px, bo góc; không đổi HTML | 1–2 giờ |
| M2 | Bố cục phiên chính: header, dải trạng thái dạng ô, hai cột, bong bóng hội thoại, ảnh xem trước và micro sang cột phải | 3–5 giờ |
| M3 | Dải chỉ báo trạng thái (artboard 2), chờ câu la-po | 2–3 giờ |
| M4 | Nối và review phần Cài đặt của la-voice (T5.92) | 1–2 giờ |
| M5 | Thu gọn nổi: spike rồi làm (việc riêng) | spike 1 giờ + 3–6 giờ |

Cần quyết trước M1: R3 (chỉ nền tối hay giữ cả nền sáng). Cần trước M3: câu chữ la-po T5.95.
