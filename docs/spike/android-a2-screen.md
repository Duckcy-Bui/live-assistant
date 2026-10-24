# A2 Android: chụp màn hình và khung nổi trên Galaxy A06 (L-58)

la-frontend, 23/10/2026. Nhánh `la-android`. Theo android-plan mục 3, lead 22:35.

## 1. Đã thử gì

- **Máy:** Samsung Galaxy A06 5G SM-A066B, MT6835 (Dimensity 6300), Android 16 (API 36), One UI 8.5, RAM 3,4 GB, màn hình 720×1600 (lead đọc bằng `adb`, 22:37).
- **Bản chạy:** build sạch từ `a9f30f1` (lead cài, sha256 `de96eb37…`), app `vn.live.assistant` debug.
- **Chụp màn hình** (`vn.live.assistant.chup.ChupManHinhService`):
  - MediaProjection trong foreground service loại `mediaProjection`.
  - Hộp thoại hệ thống dùng `MediaProjectionConfig.createConfigForUserChoice()`, nên người dùng tự chọn chia sẻ một app hay cả màn hình.
  - VirtualDisplay vẽ thẳng ở 576×1280 (cạnh dài tối đa 1280, như bản máy tính).
  - Mỗi 1 s lấy khung mới nhất của ImageReader, nén JPEG chất lượng 90 vào RAM.
  - Chỉ giữ khung cuối trong RAM. Không ghi đĩa, không gửi đi; app không có quyền INTERNET.
- **Khung nổi** (`KhungNoi`): `SYSTEM_ALERT_WINDOW`, `TYPE_APPLICATION_OVERLAY`, kéo được, hiện số đo và nút Dừng chụp.
- **Cách lấy số:** chỉ đọc logcat tag `LA-A2` của app (mỗi 10 giây một dòng số). Không chụp màn hình máy, không đọc nội dung khung, không đọc dữ liệu app khác.

## 2. Kết quả (lần chạy 23:24:39 → 23:25:51, 72 giây)

| Đại lượng | min | trung bình | p95 | max |
|---|---:|---:|---:|---:|
| Mã hoá JPEG 90, 576×1280 (ms) | 6,8 | 13,3 | 21,1 | 32,4 |
| Chép Image → Bitmap (ms) | 0,6 | 1,6 | 2,5 | 13,3 |
| Kích thước khung (KB) | 13,3 | 79,8 | 125,2 | 133,0 |

- 64 khung có ảnh mới và 7 lần không có khung mới (màn hình không đổi); `cho_khung_dau=0`, `khong_hien=0`.
- Khung đầu tiên có ngay trong giây đầu (`khung=9` sau 10 giây).
- Mã hoá chiếm khoảng 1,3 % thời gian của một giây, nên đường 1 khung/giây dư nhiều chỗ trên CPU này.
- Khung trung bình 80 KB, lớn nhất 133 KB. Đây là kích thước ảnh gửi cho model nếu dùng nguyên khung 576×1280 JPEG 90; nếu cần giảm tiền thì đo lại với chất lượng hoặc cạnh dài nhỏ hơn.
- **Khung nổi:** chủ dự án xác nhận khung **nằm trên app khác** và **kéo được** (lead 23:25).
- **Dừng:** bấm Dừng chụp thì service dừng sạch (`dung …` lúc 23:25:51).

## 3. Lỗi tìm thấy khi chạy thật và đã sửa (`a9f30f1`)

- Lần chạy 23:15 (bản `b146da5`) cho `khung=0` suốt gần 2 phút, dù chủ dự án chọn Entire screen và mở nhiều app.
- Log của chính app ghi:
  - `doi_kich_thuoc=576x1280`, cùng lúc `ImageReader-576x1280… disconnect`;
  - rồi `BufferQueueProducer … BufferQueue has been abandoned`.
- Nguyên nhân:
  - Hệ thống gọi `onCapturedContentResize` ngay lúc bắt đầu, với đúng kích thước đang dùng.
  - Callback này chạy trên HandlerThread, còn bước khởi động chạy trên luồng chính.
  - Callback đóng ImageReader #1 khi VirtualDisplay chưa có. Sau đó luồng chính tạo VirtualDisplay bằng surface của reader #1 đã đóng.
- Sửa:
  - Mọi thao tác với projection, VirtualDisplay và ImageReader chạy trên **một** luồng.
  - Kích thước không đổi thì bỏ qua.
  - Khi đổi thật: gắn surface mới trước, rồi mới đóng reader cũ.
- Bài học cho A3: callback của MediaProjection có thể đến ngay sau `registerCallback`; phải xử lý trên cùng luồng với phần tạo VirtualDisplay.

## 4. Chưa kiểm được

- **Chia sẻ một app:** chưa xác nhận ở lần 23:24 chủ dự án chọn kiểu nào. Lần 23:15 là Entire screen. Nhánh `khong_hien` (app được chia sẻ không ở trên màn hình) và `onCapturedContentResize` khi kích thước thật sự đổi chưa có số đo.
- **Pin, nhiệt, RAM** khi chụp lâu (android-plan: 30 phút) chưa đo; lần này chỉ 72 giây.
- **So khung "đổi/không đổi" như bản máy tính** (luật ô T5.76) chưa làm. Ở bản thử, "không đổi" chỉ là hệ thống không đưa khung mới.
- **Chất lượng ảnh cho model:** chưa gửi khung nào cho model (không mạng, 0đ).
- **Lint còn cảnh báo** (StaticFieldLeak ở KhungNoi, ClickableViewAccessibility ở phần kéo). Chấp nhận ở bản thử; sửa khi làm A3.

## 5. Đề xuất cho A3

- Giữ cách làm này: foreground service `mediaProjection`, `createConfigForUserChoice()`, VirtualDisplay ở kích thước khung, JPEG 90, 1 khung/giây. Mã hoá ~13 ms là đủ nhanh.
- Thêm so khung theo ô như bản máy tính, để chỉ gửi khi đổi và dùng lại khung cũ khi người dùng hỏi mà màn hình không đổi.
- Khung nổi viết lại bằng Compose có lifecycle riêng (bỏ cảnh báo StaticFieldLeak), theo artboard 4 của L-53.
- Đo 30 phút pin/nhiệt cùng lúc với phép thử nhận dạng của la-voice.
