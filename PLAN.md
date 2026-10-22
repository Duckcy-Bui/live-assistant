# Kế hoạch xây Live Assistant: trợ lý giọng nói tiếng Việt nhìn màn hình theo thời gian thực

Ngày lập: 22/10/2026. Thư mục dự án: `~/work/live-assistant/`.

## 1. Mục tiêu
- Trò chuyện **liên tục bằng tiếng Việt**: micro luôn mở, không phải bấm giữ phím, nói chen ngang được.
- Trợ lý **nhìn cửa sổ hoặc màn hình đang chia sẻ, thấy cả con trỏ chuột**, vừa hỏi vừa hướng dẫn.
- Dùng cho **mọi việc** khi làm việc: code, nghiên cứu, viết tài liệu, NestWidget… Mỗi việc có một hồ sơ bối cảnh riêng.
- Rẻ, chạy trong máy, kiểm soát được chi phí và riêng tư.
- **Chỉ xem và hướng dẫn**, không tự bấm hay gõ hộ (ít nhất ở bản đầu).

## 2. Kiến trúc đã chốt (hướng "ghép 3 khâu")
```
Firefox (trang http://127.0.0.1:<port>)
  ├─ getDisplayMedia: chia sẻ cửa sổ/màn hình, có con trỏ
  │    → lấy khung hình mỗi ~1 s, chỉ gửi khi màn hình đổi đáng kể (JPEG, cạnh dài ≤1280 px)
  ├─ getUserMedia: micro, bật echoCancellation và noiseSuppression → luồng âm thanh PCM 16 kHz
  └─ loa: phát giọng trả lời, dừng ngay khi bạn nói chen
        ⇅ WebSocket (chỉ 127.0.0.1)
Máy chủ Python chạy trong máy (FastAPI + WebSocket)
  ├─ VAD (Silero): phát hiện lúc bắt đầu và kết thúc câu nói
  ├─ Tai: faster-whisper large-v3-turbo trên RTX 3050 (miễn phí, không gửi giọng nói ra ngoài)
  ├─ Bộ điều phối: hồ sơ việc + tóm tắt hội thoại + vài lượt gần nhất + 1 khung hình mới nhất
  ├─ Não: adapter nhiều nhà cung cấp (kiểu Anthropic hoặc OpenAI), mặc định ShopAIKey
  │    • lượt nhẹ: model nhanh (Haiku / Gemini flash-lite)
  │    • lượt cần suy nghĩ: Claude Sonnet 5.5
  ├─ Miệng: TTS tiếng Việt, đọc từng câu ngay khi model viết xong câu đó
  ├─ Đồng hồ chi phí: tính từ `usage` ra credit rồi ra VND, có giới hạn mỗi ngày
  └─ Ghi chép: log phiên, tóm tắt, ghi chú → thư mục `data/` để Claude Code đọc lại
```
- Cấu hình (`config.toml`): base URL, tên model, hồ sơ việc, giới hạn chi phí. Key đọc từ `~/.config/shopaikey/live-assistant.key` (quyền 600; key riêng từ L-43) và không bao giờ ghi vào log.
- Riêng tư: có nút và câu lệnh "tạm dừng nhìn" / "tạm dừng nghe", đèn báo trạng thái. Mặc định **không lưu khung hình** xuống ổ đĩa.

## 3. Các giai đoạn

### Giai đoạn 0: Thử từng linh kiện (khoảng 0,5 ngày)
| Việc | Đạt khi |
|---|---|
| 0.1 Cài `faster-whisper` vào môi trường Python riêng, thử trên GPU | Câu tiếng Việt 5 s được nhận ra trong ≤1 s; sai ≤ khoảng 1 từ trên 10 từ, kể cả từ kỹ thuật tiếng Anh xen kẽ |
| 0.2 Thử các TTS tiếng Việt có trong key (`gpt-4o-mini-tts`, `tts-1`, Gemini TTS) | Bạn nghe và chọn được 1 giọng; câu đầu ra tiếng trong ≤1,5 s |
| 0.3 Thử VAD và tiếng vọng, có và không có tai nghe Bluetooth | Trợ lý không tự nghe thấy chính giọng mình |
| 0.4 Đã xong: Claude qua shop với ảnh, streaming | Chữ đầu tiên sau khoảng 3–4 s; chi phí khoảng 8–70đ/lượt; cache không ăn |

### Giai đoạn 1: Bản thiết kế chi tiết (khoảng 0,5 ngày) → **bạn duyệt**
Gồm: giao thức WebSocket, luật gửi khung hình, mẫu prompt theo hồ sơ, luật chọn model nhẹ hay nặng, cách nhớ qua các buổi, cách tính chi phí, bố cục giao diện.

### Giai đoạn 2: MVP, vòng nói chuyện cơ bản (khoảng 2–3 ngày)
- Trang Firefox: nút "Chia sẻ cửa sổ", "Bắt đầu" / "Dừng", ô hiện chữ (bạn nói gì, trợ lý trả lời gì), chi phí phiên.
- Vòng: nói → VAD → Whisper → Claude Sonnet (kèm khung hình mới nhất) → TTS → nghe.
- **Đạt khi:**
  - Nói chuyện được 10 phút liên tục không lỗi.
  - Từ lúc bạn nói xong đến lúc nghe được câu đầu tiên ≤6 s.
  - Đồng hồ chi phí khớp với trang usage của shop trong khoảng ±10%.

### Giai đoạn 3: Cho cảm giác "liên tục" (khoảng 2 ngày)
- Đọc từng câu ngay khi model viết xong. Nói chen ngang thì trợ lý dừng ngay.
- Tự quan sát: màn hình đổi nhiều thì model nhẹ quyết định có cần lên tiếng không. Chỉ gọi model nặng khi cần.
- Bộ chọn model nhẹ/nặng, có thể ép bằng câu "nghĩ kỹ đi".
- Hồ sơ việc, chuyển bằng câu "chuyển sang chế độ code"…
- Nhớ qua các buổi: tóm tắt cuối buổi, "lần trước mình dừng ở đâu".
- **Đạt khi:**
  - Câu đầu tiên ≤3,5 s ở lượt nhẹ và ≤5 s ở lượt nặng.
  - Nói chen thì trợ lý dừng trong ≤0,5 s.
  - Chi phí ≤7.000đ/giờ khi nói liên tục.

### Giai đoạn 4: Dùng hằng ngày cho chắc (khoảng 1–2 ngày)
- Chạy nền như dịch vụ người dùng (systemd user service), tự khởi động.
- Phím tắt GNOME để bật/tắt nghe, tạm dừng nhìn, chọn lại cửa sổ.
- Tự kết nối lại khi mất mạng. Shop lỗi thì chuyển sang nhà cung cấp dự phòng.
- Giới hạn chi phí mỗi ngày, có cảnh báo. Có trang cài đặt.
- **Đạt khi:** dùng thật 3 ngày làm việc liền, không phải khởi động lại tay.

### Giai đoạn 5: Tuỳ chọn, sau khi dùng thử 1–2 tuần
- Chế độ **Gemini Live** (độ trễ dưới 1 s, khoảng 18–21 nghìn đồng/giờ), chuyển bằng một nút. Phần giao diện và quay màn hình dùng lại.
- Chỉ làm chế độ được phép hành động (bấm/gõ hộ) nếu thật cần, và phải có xác nhận từng thao tác.

**Tổng thời gian ước tính: khoảng 6–8 ngày làm việc** cho giai đoạn 0–4.

## 4. Chi phí dự kiến khi dùng
| Mức dùng | Ước tính |
|---|---|
| Nói vừa phải, khoảng 120 lượt/giờ | ~3.500đ/giờ |
| Nói liên tục, khoảng 240 lượt/giờ | ~7.000đ/giờ |
| 2–3 giờ/ngày, 22 ngày | ~150.000–450.000đ/tháng |

Phần "tai" (Whisper) miễn phí. Phần "miệng" (TTS) cần đo ở giai đoạn 0.2.

## 5. Rủi ro và cách xử lý
| Rủi ro | Cách xử lý |
|---|---|
| Whisper nghe sai từ kỹ thuật lẫn Anh–Việt | Cho Whisper danh sách từ hay dùng (`initial_prompt`), lấy theo từng hồ sơ |
| Trễ 4–6 s mỗi lượt gây khó chịu | Đọc từng câu, dùng model nhẹ cho lượt đơn giản, có câu đệm ngắn; cuối cùng là chế độ Gemini Live |
| Shop chậm hoặc lỗi (đã thấy một lượt 77 s, không cam kết uptime) | Timeout + thử lại + nhà cung cấp dự phòng trong cấu hình |
| Cache không ăn qua shop | Giữ bối cảnh gọn: system ngắn, tóm tắt lịch sử, chỉ 1 khung hình mới nhất |
| Lộ thông tin cá nhân trên màn hình | Chỉ chia sẻ một cửa sổ, có nút tạm dừng, không lưu khung hình |
| Loa lọt vào micro | Dùng tai nghe; bật khử tiếng vọng của trình duyệt; tắt nghe khi trợ lý đang nói nếu cần |
| Hết VRAM 6 GB | Whisper turbo dùng khoảng 1,5–2 GB; theo dõi bằng `nvidia-smi` |

## 6. Cần bạn quyết định
1. Duyệt kế hoạch này, hoặc sửa thứ tự và phạm vi.
2. Cho phép bắt đầu **giai đoạn 0**: cài `faster-whisper` (tải khoảng 2–3 GB vào thư mục dự án) và thử TTS (tốn khoảng vài trăm đồng).
3. Danh sách hồ sơ việc ban đầu, ví dụ: Code, Nghiên cứu NestWidget, Viết tài liệu, Chung.
