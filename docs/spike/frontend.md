# Spike T1.4: trang Firefox (chia sẻ cửa sổ, khung hình khi đổi, micro PCM 16 kHz)

Người làm: la-frontend. Nhánh `la-frontend`. Ngày 22/10/2026.

## 1. Kết quả tóm tắt
- Trang tĩnh trong `web/`, phục vụ bằng `web/serve.py`, chỉ nghe ở `127.0.0.1:8770`.
- Chưa nối máy chủ. Khung hình và âm thanh chỉ được đo trong trang, không gửi đi đâu, không lưu xuống đĩa.
- Đã kiểm tự động trên **Firefox 153 thật (headless)** bằng nguồn giả: 10/10 kiểm tra đạt (mục 4).
- **Chưa kiểm** với màn hình và micro thật. Phần này cần chủ dự án tự mở thử (mục 3). Agent không tự chia sẻ màn hình thật.

## 2. Cách trang hoạt động
| Phần | Cách làm |
|---|---|
| Chia sẻ | `getDisplayMedia({video: {cursor: 'always', displaySurface: 'window', frameRate: {ideal: 5, max: 5}}, audio: false})`. Trên GNOME Wayland, Firefox mở hộp thoại chọn cửa sổ của hệ thống (xdg-desktop-portal) |
| Nhịp lấy mẫu | Mỗi 1 s, đặt trong Web Worker (`tick-worker.js`) để không bị Firefox bóp timer khi tab nằm nền |
| So khung | Vẽ khung xuống ≤1280 px, thu nhỏ còn ảnh xám rộng 80 px. Một điểm ảnh "đổi" khi lệch độ sáng >24/255. Màn hình "đổi đáng kể" khi ≥1% điểm ảnh đổi. Con trỏ chạy một mình không đủ 1% |
| Luật gửi (`frame-diff.js`) | Gửi khung đầu tiên. Sau đó chỉ gửi khi khác khung đã gửi ≥1% **và** màn hình đã đứng yên (khác lần lấy mẫu trước <1%). Nếu màn hình đổi liên tục (cuộn, video) thì vẫn gửi sau 3 s kể từ lúc bắt đầu đổi. Có nút "Gửi khung ngay" (ép gửi) |
| JPEG | Cạnh dài ≤1280 px, chất lượng 0,7. Ảnh xem trước chỉ nằm trong bộ nhớ trang |
| Micro | `getUserMedia` bật `echoCancellation`, `noiseSuppression`, `autoGainControl`, mono. AudioContext chạy ở tần số mặc định của máy (48 kHz). AudioWorklet (`pcm-worklet.js`) lọc thông thấp FIR 63 hệ số rồi hạ xuống 16 kHz, xuất Int16, mỗi gói 20 ms (320 mẫu, 640 byte) |
| Riêng tư (S3) | Nút "Tạm dừng nhìn" và "Tạm dừng nghe". File số đo xuất ra không có ảnh, không có tiêu đề cửa sổ |
| Tham số URL | `chu_ky` (ms), `nguong` (tỉ lệ, vd `0.02`). Chế độ thử: `nguon=gia`, `doi_moi` (ms), `tu_chay=1` |

Vì sao không tạo `AudioContext({sampleRate: 16000})`: nối micro 48 kHz vào context có tần số khác từng không được Firefox hỗ trợ. Hạ tần số trong worklet thì chạy được với mọi tần số micro (đã test 48 kHz và 44,1 kHz).

## 3. Hướng dẫn chủ dự án tự mở thử (khoảng 10 phút)

Chuẩn bị: nên đeo tai nghe. Chọn một cửa sổ không có thông tin riêng (ví dụ một terminal trống hoặc trình soạn thảo).

### Bước 1. Chạy máy chủ tĩnh
Mở một terminal và chạy:
```bash
cd ~/work/live-assistant/.worktrees/la-frontend
python3 web/serve.py
```
Terminal in ra `Live Assistant prototype: http://127.0.0.1:8770/`. Để nguyên terminal này. Bấm Ctrl+C khi thử xong.

### Bước 2. Mở trang
Trong Firefox, mở `http://127.0.0.1:8770/`. Phải dùng đúng `127.0.0.1`, không dùng IP khác, vì trình duyệt chỉ cho chia sẻ màn hình trên trang an toàn.

### Bước 3. Chia sẻ một cửa sổ, kiểm con trỏ
1. Bấm **Chia sẻ cửa sổ**. Firefox hỏi quyền, bấm cho phép.
2. Hộp thoại của GNOME hiện ra. Chọn tab **Cửa sổ**, chọn cửa sổ đã chuẩn bị. Nếu hộp thoại có tuỳ chọn hiện con trỏ, bật nó lên.
3. Đặt hai cửa sổ cạnh nhau. Để chuột nằm yên trên cửa sổ được chia sẻ, gõ vài chữ vào đó, rồi chờ 2 giây.
4. Nhìn ảnh **Khung gửi gần nhất** trên trang. Ghi lại: **có thấy con trỏ chuột trong ảnh không**.
5. Di chuột qua lại trên cửa sổ được chia sẻ mà không gõ gì. Số **Khung đã gửi** không được tăng.

### Bước 4. Thử khi tab nằm nền
1. Chuyển Firefox sang một tab khác (hoặc thu nhỏ cửa sổ Firefox) và làm việc bình thường trên cửa sổ được chia sẻ khoảng 2 phút.
2. Quay lại tab. Trong **Nhật ký** phải có dòng `Phút 1: …` và `Phút 2: …`. Dòng **Lần lấy mẫu** phải có ghi `(… lúc tab ẩn)` và vẫn tăng khoảng 60 lần mỗi phút.

### Bước 5. Micro
1. Bấm **Bật micro**, cho phép dùng micro.
2. Nói vài câu. Thanh mức âm phải nhảy. Dòng **Gói 20 ms / giây** phải gần 50.
3. Bấm **Ghi thử 5 giây**, nói một câu có lẫn từ tiếng Anh. Bấm nút phát để nghe lại bản 16 kHz. Bản ghi chỉ nằm trong trang; chỉ thành file khi bấm **Tải WAV**.
4. Bấm **Tạm dừng nghe**: thanh mức âm và số gói phải đứng yên. Bấm lại để nghe tiếp. Thử tương tự với **Tạm dừng nhìn**.

### Bước 6. Làm việc thật 5 phút rồi xuất số đo
1. Dùng cửa sổ được chia sẻ như bình thường khoảng 5 phút.
2. Bấm **Tải số đo (JSON, không có ảnh)**. File `so-do-frontend-….json` vào thư mục Tải về. File chỉ có số đếm, kích thước JPEG và độ phân giải; không có ảnh, không có tiêu đề cửa sổ.
3. Báo la-lead đường dẫn file, kèm 4 điều: có thấy con trỏ không (bước 3), di chuột có làm gửi thêm khung không, tab nền có lấy mẫu tiếp không (bước 4), giọng 16 kHz nghe có rõ không (bước 5).

Nếu bấm **Chia sẻ cửa sổ** mà không hiện hộp thoại GNOME, hoặc ảnh xem trước đen: chụp phần **Nhật ký** gửi la-lead.

## 4. Bằng chứng đã có (nguồn giả, không dùng màn hình thật)

### Unit test (`node --test`)
```
cd web && npm test     # hoặc: node --test web/tests/*.test.mjs
ℹ tests 12  ℹ pass 12  ℹ fail 0
```
Gồm: kích thước JPEG, so ảnh (con trỏ 1 điểm ảnh không vượt ngưỡng), luật gửi, bộ hạ tần số 48 kHz và 44,1 kHz → 16 kHz (đủ 16.000 mẫu/giây ±2, giữ tần số 440 Hz, âm 12 kHz bị lọc ≥30 dB).

### Smoke test trên Firefox 153 headless (`web/tests/smoke-firefox.mjs`)
Điều khiển Firefox thật qua WebDriver BiDi, không cần thư viện ngoài. Hình giả là `tests/fixtures/terminal-error.jpg` vẽ lên canvas 1600×1000, có con trỏ giả chạy vòng liên tục. Tiếng giả là âm 220 Hz bật/tắt mỗi 0,5 s.

| Kịch bản | Lệnh | Kết quả |
|---|---|---|
| Màn hình đổi mỗi 10 s, con trỏ chạy liên tục, 35 s | `node web/tests/smoke-firefox.mjs` | 10/10 đạt. 34 lần lấy mẫu, **4 khung gửi** (đúng mỗi cảnh một khung; con trỏ không làm gửi thêm). Khung gửi 1 s sau khi cảnh đổi (chờ đứng yên) |
| Màn hình đổi liên tục mỗi 0,5 s, 40 s | `SMOKE_DOI_MOI=500 SMOKE_GIAY=40 node web/tests/smoke-firefox.mjs` | Đạt. **10 khung trong 40 s**, đều nhau mỗi 4 s, tức **trần ≈15 khung/phút** |

Số đo khác từ smoke test:
- JPEG 1280×800 của ảnh terminal: **33–37 KB**, trung bình khoảng 36 KB. Mã hoá mất 3–7 ms.
- Micro: AudioContext 48 kHz, **50 gói 20 ms mỗi giây**, 35 s tiếng vào thì nhận đúng 35 s PCM 16 kHz.
- Tạm dừng nhìn: số lần lấy mẫu đứng yên. Tạm dừng nghe: số gói đứng yên.
- Console của trang không có lỗi hay cảnh báo.

### Máy chủ tĩnh
- Chỉ nghe ở `127.0.0.1` (đã kiểm bằng `ss -ltn`).
- Trả 404 cho liệt kê thư mục và cho mọi đường dẫn đi ngược thư mục, như `/../PLAN.md`, `/%2e%2e/PLAN.md`, `/fixtures/..%2f..%2fPLAN.md`.
- `/fixtures/` chỉ trả file nằm thẳng trong `tests/fixtures/`.

## 5. Ước lượng khung hình mỗi phút
| Kiểu làm việc | Khung/phút |
|---|---|
| Đọc, nghĩ, màn hình gần như đứng yên | 0–2 |
| Gõ code, chuyển file thỉnh thoảng | khoảng 2–10 (cần số đo thật ở bước 6) |
| Cuộn hoặc xem video liên tục | tối đa khoảng 15 (trần do luật chờ 3 s) |

Mỗi khung khoảng 30–40 KB. Đây là số **gửi lên máy chủ trong máy**. Máy chủ (la-brain) còn quyết định khung nào thật sự đi kèm lượt gọi model (B6: chỉ 1 khung mới nhất mỗi lượt).

## 6. Việc còn mở
1. **Con trỏ trên Wayland**: `track.getSettings().cursor` có thể không được Firefox báo. Chỉ biết chắc khi chủ dự án nhìn ảnh xem trước ở bước 3.
2. **Tab nền**: nhịp trong Worker không bị bóp. Còn cần xác nhận `<video>` vẫn cập nhật khung khi tab ẩn (bước 4).
3. **Ngưỡng 1% và chờ 3 s** là giá trị đầu. Chỉnh lại theo số đo bước 6. Đổi nhanh bằng `?nguong=0.02`.
4. Khi người dùng vừa nói xong, máy chủ nên yêu cầu một khung mới (ép gửi) để khung luôn khớp chỗ con trỏ đang chỉ. Đưa vào giao thức WebSocket ở T2.3.

## 7. Danh sách file
| File | Vai trò |
|---|---|
| `web/index.html`, `web/style.css`, `web/app.js` | Trang và giao diện thử |
| `web/frame-diff.js` | Hàm thuần: so khung, luật gửi, kích thước |
| `web/resampler.js`, `web/pcm-worklet.js` | Hạ tần số → PCM 16 kHz Int16, gói 20 ms |
| `web/tick-worker.js` | Nhịp lấy mẫu chạy trong Worker |
| `web/serve.py` | Máy chủ tĩnh chỉ ở 127.0.0.1 |
| `web/tests/*.test.mjs` | Unit test (node) |
| `web/tests/smoke-firefox.mjs` | Smoke test Firefox headless với nguồn giả |
