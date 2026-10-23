# Kế hoạch đưa Live Assistant lên điện thoại Android

**Bản nháp của la-lead, 23/10/2026. Chưa duyệt.** Chủ dự án trả lời các câu ở mục 7 trước khi team bắt đầu. Chưa ai viết code Android.

## 1. Vì sao không đóng gói nguyên app hiện tại

App hiện tại gồm ba phần chạy trên máy tính:

- Máy chủ Python (`server/`) chỉ nghe ở `127.0.0.1`.
- Nhận dạng giọng nói Whisper `large-v3-turbo` float16 và giọng đọc VieNeu, cả hai chạy trên GPU RTX 3050.
- Giao diện web (`web/`) mở trong Firefox, xem màn hình bằng `getDisplayMedia`.

Trên Android không dùng lại nguyên khối này được:

- Python, CUDA và hai model GPU không chạy được trên điện thoại.
- Trình duyệt Android không có chia sẻ màn hình (`getDisplayMedia`). Trang web trên điện thoại không xem được màn hình điện thoại.

Vì vậy "đóng gói" nghĩa là làm một app Android mới, dùng lại thiết kế, prompt, luật tiền và kinh nghiệm đo của bản máy tính.

## 2. Ba hướng

| Hướng | Cách làm | Được | Mất |
|---|---|---|---|
| **A — Điện thoại làm micro/loa cho máy tính** | Trang web hiện tại mở trên điện thoại, nối về máy tính qua mạng riêng (ví dụ Tailscale). | Nhanh nhất; giữ Whisper/VieNeu GPU. | Máy tính phải bật. **Phải mở máy chủ ra mạng**, trái quy tắc chỉ `127.0.0.1` hiện nay. Không xem được màn hình điện thoại. |
| **B — App Android chạy độc lập (đề xuất)** | App Kotlin gốc: xem màn hình điện thoại, khung nổi, nhận dạng/đọc trên máy, gọi ShopAIKey trực tiếp. | Dùng ở mọi nơi, không cần máy tính. Khung nổi Android **luôn nằm trên** app khác thật. | Làm lại phần lớn code. Nhận dạng/giọng đọc trên điện thoại kém hơn Whisper large/VieNeu, cần đo lại. |
| **C — Lai** | App Android gốc thu micro và màn hình, gửi về máy tính xử lý bằng GPU. | Giữ chất lượng nhận dạng/giọng đọc. | Vẫn cần máy tính bật và mở mạng; phức tạp nhất. |

## 3. Đề xuất: hướng B, làm theo giai đoạn

### Thành phần

- **Ngôn ngữ và UI:** Kotlin, Jetpack Compose. Chuyển thiết kế L-53 (màu, chữ Be Vietnam Pro/JetBrains Mono, bốn màn hình) sang Compose.
- **Xem màn hình:** `MediaProjection`, foreground service loại `mediaProjection`, gửi khoảng 1 khung/giây (JPEG), chỉ khi màn hình đổi, giống bản máy tính. Android 14+ cho chọn **chia sẻ một app** thay vì cả màn hình; ưu tiên cách này để tránh lộ thông báo và tin nhắn.
- **Khung nổi:** quyền `SYSTEM_ALERT_WINDOW`, có trạng thái Nghe/Nói/Nói chen và nút Hủy như khung thu gọn hiện tại.
- **Micro:** foreground service loại `microphone`, có thông báo thường trực theo luật Android.
- **Nhận dạng giọng nói** (cần chọn, mục 7):
  1. `SpeechRecognizer` tiếng Việt của Android. Miễn phí. Có máy nhận dạng ngay trên điện thoại, có máy gửi âm thanh lên Google.
  2. whisper.cpp chạy trên điện thoại với model nhỏ (base/small). Âm thanh không rời máy, nhưng chậm hơn, tốn pin, tiếng Việt kém hơn bản `large-v3-turbo` đang dùng.
  3. Dịch vụ nhận dạng qua ShopAIKey (nếu có). Tốn tiền mỗi lượt.
- **Giọng đọc:** `TextToSpeech` tiếng Việt của Android, giọng tải về máy, 0đ. Giọng dự phòng là `gpt-4o-mini-tts` của shop như hiện nay. Chưa kiểm VieNeu chạy được trên điện thoại hay không; nhiều khả năng quá nặng.
- **Trả lời:** giữ ShopAIKey, Haiku 5.5 cho lượt thường, Haiku 4.5 cho "nghĩ kỹ" (L-36, L-50).
- **Key:** người dùng nhập một lần, lưu mã hóa bằng Android Keystore. Key **không** nằm trong file APK, không ghi log. Đây là key riêng của Live Assistant (L-42).
- **Luật tiền:** chuyển sang Kotlin + SQLite các luật đã có: trần ngày 20.000đ, trần giờ 7.000đ, giữ chỗ trước khi gửi, đọc nốt luồng trả lời không hủy (L-36), đối soát ±10% (L-51).
- **Phân phối:** file APK tự ký, cài tay lên điện thoại. Chưa đưa lên Play Store.

### Giai đoạn

Thời gian dưới đây là ước lượng thô cho một người; team chưa từng làm Android nên có thể lệch nhiều.

| Giai đoạn | Việc | Kết quả để duyệt | Tiền API |
|---|---|---|---|
| **A0** | Chủ dự án trả lời mục 7. | Quyết định ghi vào `docs/decisions.md`. | 0đ |
| **A1** | Cài Android SDK (command-line tools, Gradle, `adb`) trên máy tính; điện thoại bật USB debugging. App "hello" cài được qua `adb`. Khoảng 0,5 ngày. | APK chạy trên máy thật. | 0đ |
| **A2** | Thử khả thi từng phần, chưa gọi model: chia sẻ màn hình 1 khung/giây, khung nổi luôn ở trên, nhận dạng tiếng Việt (đo WER bằng bộ câu mẫu cũ), giọng đọc tiếng Việt, pin và nhiệt trong 30 phút. Khoảng 1–2 ngày. | Báo cáo số đo; chọn cách nhận dạng. | 0đ (trừ STT dịch vụ nếu chọn) |
| **A3** | Bản tối thiểu: một phiên nói chuyện + xem màn hình + hồ sơ "Chung" + trần tiền + khung nổi, gọi Haiku 5.5. Khoảng 3–5 ngày. | Test tự động + một buổi dùng thử ngắn của chủ dự án. | Có GO + trần riêng |
| **A4** | Nghiệm thu rút gọn kiểu G2 trên điện thoại: độ trễ câu đầu, độ đúng, đối soát tiền, riêng tư. | Báo cáo như G2. | Có GO + trần riêng |
| **A5** | Phần còn lại: các hồ sơ việc, Cài đặt, nhớ qua buổi, tự quan sát (sau khi bản máy tính bật xong). | Theo từng việc. | Có GO |

### Phân công dự kiến

- **la-brain:** chuyển phần trả lời, prompt, hồ sơ, luật tiền sang Kotlin.
- **la-voice:** nhận dạng và giọng đọc trên Android, đo WER, pin.
- **la-frontend:** UI Compose theo L-53, khung nổi, chia sẻ màn hình.
- **la-qa:** test tự động trên emulator và máy thật, bộ đo như G2.
- **la-po:** chữ trên app, hướng dẫn cài APK, cách nghiệm thu.

## 4. Giữ nguyên các quy tắc

- Không lưu khung màn hình trên điện thoại theo mặc định.
- Tiền API có trần; mỗi lần chạy trả tiền cần GO của la-lead (L-43).
- Không in, ghi log hay đưa key vào code, APK hoặc commit.
- Trợ lý chỉ xem và hướng dẫn, không bấm hộ.

## 5. Rủi ro chính

- **Team chưa có kinh nghiệm Android.** Bộ test Python hiện có không dùng lại được, phải viết test mới.
- **Android dừng app nền** để tiết kiệm pin. Cần foreground service và người dùng tắt tối ưu pin cho app.
- **Riêng tư:** chia sẻ cả màn hình điện thoại sẽ lộ thông báo, tin nhắn. Ưu tiên chia sẻ một app; cảnh báo rõ khi chia sẻ cả màn hình.
- **Độ trễ và tiền** qua mạng di động có thể khác số đo trên máy tính.
- **Chất lượng nhận dạng tiếng Việt** trên điện thoại chưa biết, phải đo ở A2 trước khi làm tiếp.
- **Hai bản cùng sống** (máy tính và điện thoại) làm việc sửa lỗi và nghiệm thu tăng gấp đôi.

## 6. Việc bản máy tính vẫn tiếp tục

Kế hoạch này không dừng việc đang làm trên bản máy tính: T5.70, T5.86, sửa sổ ghi tiền TTS, G3=a (L-57) và ba ngày dùng thử GĐ4 (L-56).

## 7. Câu hỏi cho chủ dự án

1. **Hướng:** A, B hay C? (đề xuất **B**)
2. **Trên điện thoại cần xem màn hình không,** hay chỉ cần nói chuyện bằng giọng nói?
3. **Nhận dạng giọng nói:** (1) Android/Google, miễn phí, có thể gửi âm thanh lên Google; (2) whisper.cpp trong máy, chậm hơn và tốn pin; (3) dịch vụ shop, tốn tiền? (đề xuất: thử cả (1) và (2) ở A2 rồi chọn theo số đo)
4. **Điện thoại:** hãng, model, phiên bản Android, RAM.
5. **Ưu tiên:** làm song song với bản máy tính ngay, hay đợi bản máy tính xong ba ngày dùng thử GĐ4?
