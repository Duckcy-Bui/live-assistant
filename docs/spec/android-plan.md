# Kế hoạch đưa Live Assistant lên điện thoại Android

**Bản của la-lead, 23/10/2026.** Chủ dự án đã chọn (L-58): **hướng B**, máy **Samsung Galaxy A06**, **làm song song** với bản máy tính. Câu 2, 3, 6 ở mục 7 còn chờ; câu 3 sẽ chốt theo số đo A2.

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

## 2b. Máy đích: Samsung Galaxy A06 5G (đã đọc bằng adb 23/10 22:3x)

Chủ dự án cắm máy; la-lead chạy `android/tools/doc-may.sh` (chỉ đọc) và vài lệnh `pm query-services`/`getprop`. **Khác bản tìm hiểu ban đầu:** máy là bản **5G**, không phải bản 4G Helio G85.

- **Model:** SM-A066B (`a06x`), Galaxy A06 5G.
- **Chip:** MediaTek MT6835 (Dimensity 6300, 6 nm theo thông số công bố: 2× Cortex-A76 2,4 GHz + 6× Cortex-A55 2,0 GHz, GPU Mali-G57 MC2). Mạnh hơn G85 nhưng vẫn là máy phổ thông.
- **RAM:** 3,4 GB thấy được (bản 4 GB). **Bộ nhớ:** 68 GB trống / 106 GB.
- **Hệ điều hành:** **Android 16 (API 36)**, One UI 8.5, bản vá 2026-06-05. ABI `arm64-v8a`.
- **Màn hình:** 720×1600, 300 dpi. Pin 54 %, 34 °C lúc đọc (đang sạc qua USB).
- **Giọng đọc có sẵn:** Google TTS (`com.google.android.tts`) và Samsung TTS (`com.samsung.SMT`); chưa biết giọng tiếng Việt nào đã tải về máy.
- **Nhận dạng có sẵn:** dịch vụ nhận dạng của Google TTS (mặc định) và Android System Intelligence (`com.google.android.as`, thường là bộ nhận dạng trên máy). Chưa biết có gói tiếng Việt offline hay không; spike A2 của la-voice sẽ hỏi `isOnDeviceRecognitionAvailable`.
- **Samsung Auto Blocker** chặn USB debugging và cài APK ngoài cửa hàng; chủ dự án đã tắt để thử. Bật lại sau đợt thử.

**Hệ quả cho kế hoạch:**

- **whisper.cpp `small` vẫn nhiều khả năng quá chậm**: số công bố của Arm cho Whisper small INT8 trên một máy **cao cấp** khoảng 7,8 s mỗi lần chạy. Dimensity 6300 khá hơn G85 nhưng vẫn kém xa máy cao cấp. Đo RTF ở A2, không đặt hy vọng vào đường này.
- **Nhận dạng trên máy của Android/Google** thành lựa chọn chính nếu máy có gói vi-VN offline; nếu không có thì phải chọn giữa bản gửi âm thanh lên Google (miễn phí, âm thanh rời máy) và dịch vụ shop (tốn tiền). Cần chủ dự án quyết sau A2.
- **Giọng đọc:** chỉ còn `TextToSpeech` của Android (giọng tải về máy) hoặc shop; VieNeu nhiều khả năng không chạy được, A2 chỉ thử nếu có bản CPU nhẹ.
- **RAM 4 GB** làm Android dễ dừng app nền; foreground service, tắt tối ưu pin cho app và giữ app nhẹ (không model lớn trong máy) là bắt buộc.
- **Ảnh màn hình 720p** (màn 6,7" HD+) nhỏ hơn bản máy tính; mã hóa JPEG trên CPU này cần đo thời gian.
- Phương án **C (gửi âm thanh về máy tính xử lý bằng GPU)** quay lại thành dự phòng nghiêm túc nếu nhận dạng trên máy không đạt.

## 3. Đề xuất: hướng B, làm theo giai đoạn

### Thành phần

- **Ngôn ngữ và UI:** Kotlin, Jetpack Compose. Chuyển thiết kế L-53 (màu, chữ Be Vietnam Pro/JetBrains Mono, bốn màn hình) sang Compose.
- **Xem màn hình:** `MediaProjection`, foreground service loại `mediaProjection`, gửi khoảng 1 khung/giây (JPEG), chỉ khi màn hình đổi, giống bản máy tính. Android 14+ cho chọn **chia sẻ một app** thay vì cả màn hình; ưu tiên cách này để tránh lộ thông báo và tin nhắn.
- **Khung nổi:** quyền `SYSTEM_ALERT_WINDOW`, có trạng thái Nghe/Nói/Nói chen và nút Hủy như khung thu gọn hiện tại.
- **Micro:** foreground service loại `microphone`, có thông báo thường trực theo luật Android.
- **Nhận dạng giọng nói** (cần chọn, mục 7; góp ý la-voice 23/10, mới đọc tài liệu, chưa thử máy thật):
  1. `SpeechRecognizer` của Android, **chỉ dùng bản trên máy** (`createOnDeviceSpeechRecognizer`, Android 12+), phải có gói vi-VN offline trên đúng máy. Bản thường có thể gửi âm thanh lên Google. Hạn chế: Android tự quyết lúc kết thúc câu, nhiều máy bỏ qua tham số im lặng, nên không giữ được luật L-17 (im 5 s mới gửi, lời chốt "xong/hết", soạn sẵn); nghe liên tục phải khởi động lại sau mỗi câu, có thể có tiếng bíp.
  2. whisper.cpp trên điện thoại, model `small` lượng tử q5/q8 (`base` chỉ làm mốc so). Silero VAD chạy bằng onnxruntime-android, giữ được toàn bộ đường hiện tại (L-17, STT sớm). Âm thanh không rời máy. Cần đo RTF (thời gian xử lý / độ dài câu) trên CPU điện thoại vì độ trễ câu đầu phụ thuộc trực tiếp vào số này.
  3. Dịch vụ nhận dạng qua ShopAIKey: chỉ là dự phòng khi 1 và 2 đều không đạt; tốn tiền theo giây âm thanh, âm thanh rời máy.
- **Giọng đọc:** `TextToSpeech` tiếng Việt của Android, **chỉ dùng giọng đã tải về máy**; giọng mạng có thể gửi chữ lên Google, khi đó phải ghi trong câu riêng tư như tầng shop. Đo thời gian tới âm đầu, đọc theo từng đoạn câu như bản máy tính. Giọng dự phòng là `gpt-4o-mini-tts` của shop. VieNeu trên điện thoại **chưa đo**, A2 thử nếu có bản chạy CPU.
- **Vọng loa:** loa điện thoại sát micro. Dùng nguồn thu `VOICE_COMMUNICATION` (có khử vọng phần cứng), mặc định half_duplex như L-09 khi không có tai nghe; đo bằng cách giống T1.1.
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

### Cách đo nhận dạng ở A2

- **Dữ liệu:** bộ giọng chủ dự án `data/wer` là dữ liệu riêng; chép sang điện thoại cần chủ dự án đồng ý (mục 7, câu 6). Không đồng ý thì dùng bộ câu tổng hợp `tests/fixtures/tts`, rồi một buổi chủ dự án đọc trực tiếp vào điện thoại.
- **Đưa âm:** (a) đưa file thẳng vào bộ nhận dạng (whisper.cpp đọc wav; `SpeechRecognizer` Android 13+ nhận luồng âm thanh qua `EXTRA_AUDIO_SOURCE`), tái lập được và so thẳng với số máy tính; (b) phát qua loa cho điện thoại thu bằng micro, vài câu để kiểm thực tế.
- **Chấm:** `adb pull` chữ nhận được về máy tính, dùng đúng `server/voice/wer.py` và `wer_compare` (chỉ in số và mã câu), so với số `large-v3-turbo` hiện có.
- **Ghi thêm:** độ trễ từ hết lời tới có chữ cuối, RTF, pin % và nhiệt độ sau 30 phút nghe liên tục.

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
3. **Nhận dạng giọng nói:** (1) Android bản trên máy, không giữ được luật im 5 s/"xong"; (2) whisper.cpp `small` trong máy, giữ đúng cách nghe hiện tại nhưng có thể chậm và tốn pin; (3) dịch vụ shop, tốn tiền? (đề xuất: đo cả (1) và (2) ở A2 rồi chọn theo số đo; (3) chỉ khi cả hai không đạt)
4. **Điện thoại:** hãng, model, phiên bản Android, RAM.
5. **Ưu tiên:** làm song song với bản máy tính ngay, hay đợi bản máy tính xong ba ngày dùng thử GĐ4?
6. **Bộ giọng đọc mẫu của bạn (`data/wer`):** cho chép sang điện thoại để đo nhận dạng không? Không cho thì team dùng câu tổng hợp và một buổi bạn đọc trực tiếp vào điện thoại.
