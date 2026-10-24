# Ba đường nhận dạng giọng nói cho app Android (A06)

la-voice, 23/10/2026, viết offline cho quyết định sáng 24/10. Không gọi API, không dùng máy. Số A06 lấy từ [android-a2-voice.md](android-a2-voice.md). Số Whisper lấy từ `docs/spike/voice-bench/stt_float16_beam1.json`. Giá lấy từ `docs/reference/shopaikey-pricing-20261022.json`, là bảng giá công khai chụp ngày 22/10, có ghi chú giá hay đổi.

## Tóm tắt và đề xuất

| | (1) Google trên máy | (2) Gửi âm về máy tính, Whisper GPU | (3) STT qua ShopAIKey |
|---|---|---|---|
| WER, 27 câu tổng hợp, cùng `wer.py` | **0,344** (tạm, trên kết quả tạm cuối) | **0,150** / 0,117 có prompt | chưa đo |
| Tiền | 0đ | 0đ (điện, GPU máy tính) | ~488đ/lượt nếu whisper-large-v3 tính theo lần gọi; gpt-4o-transcribe chưa rõ |
| Âm thanh rời điện thoại | không | có, sang máy tính của chủ dự án | có, sang shop rồi nhà cung cấp |
| Cần máy tính bật | không | **có** | không |
| Quy tắc 127.0.0.1 | giữ | giữ nếu đi cáp USB; **phá** nếu đi mạng | giữ (gọi ra ngoài như LLM) |
| Quyền app | RECORD_AUDIO | + INTERNET (chỉ nối localhost nếu dùng USB) | + INTERNET |
| Chốt câu / L-17 | bộ nhận dạng tự chốt (~1,5 s im); phải làm lại L-17 trên kết quả tạm | giữ nguyên L-17, STT sớm, lệnh "xong/hết" như máy tính | tự làm VAD trên điện thoại |

**Đề xuất:**
- **Mặc định dùng (1)** cho A3, vì 0đ, âm thanh không rời máy, chạy được khi không có máy tính và không phải đổi quy tắc.
  - Trước khi chốt cần thêm hai số: chủ dự án đọc 5 câu, và thử biasing (mục 4).
  - Phải sửa lỗi kết quả cuối rỗng trước.
- **(2) qua cáp USB** làm chế độ phụ "cắm vào máy tính", cho lúc cần độ đúng cao như hồ sơ Code. Chỉ làm nếu chủ dự án đồng ý cho app quyền INTERNET và cho dùng `adb reverse`.
- **Không đề xuất (3)** lúc này. Lý do: giá theo lần gọi quá cao với cách chia lượt hiện tại, âm thanh rời khỏi máy, và chưa có số độ đúng tiếng Việt.

## (1) Google nhận dạng trên máy

- **Đã đo:**
  - Gói vi-VN tải được, khoảng 1 phút, dịch vụ Google làm, app không có INTERNET.
  - Cả 27 câu đưa vào đều nghe thấy tiếng. WER tạm 0,344, trung vị 0,25, gấp 2,3 lần Whisper không prompt trên cùng câu.
  - Lỗi dồn vào từ kỹ thuật tiếng Anh: README → "ready", PATH → "part", node_modules → "nốt under sky mode". Phần tiếng Việt thường đúng.
- **Chưa biết:**
  - Vì sao kết quả cuối rỗng (đã có bản sửa ghi nguồn chữ và thử chế độ phân đoạn).
  - WER khi chủ dự án đọc thật: mới có 1 câu, WER 0,45.
  - Pin và nhiệt khi nghe liên tục.
  - Bộ nhận dạng có giữ được kết quả khi người nói ngừng giữa câu lâu hơn 1,5 s không.
- **Riêng tư:** tốt nhất trong ba đường. Phải dùng `createOnDeviceSpeechRecognizer`, không dùng bản thường, vì bản thường có thể gửi âm lên Google.
- **Hạn chế:** không có `initial_prompt` như Whisper. Bộ nhận dạng tự chốt câu, nên luật L-17 (im 5 s, "xong/hết", soạn sẵn) phải làm lại dựa trên kết quả tạm và phải đo lại.

## (2) Gửi âm về máy tính chạy Whisper large-v3-turbo

Đây là hướng C trong android-plan. Điện thoại thu micro rồi gửi PCM 16 kHz (32 KB/s) về server hiện có; server chạy STT/VAD như bản máy tính.

**Độ đúng:** như máy tính, WER 0,117–0,150 trên cùng câu; có prompt theo hồ sơ.

**Ba cách nối:**

| Cách | 127.0.0.1 trên máy tính | Bảo mật | Độ trễ thêm | Ghi chú |
|---|---|---|---|---|
| **Cáp USB + `adb reverse tcp:8770 tcp:8770`** | **giữ**: server vẫn chỉ nghe 127.0.0.1; điện thoại nối 127.0.0.1 của chính nó, adb chuyển qua cáp | không mở cổng mạng; cần bật gỡ lỗi USB, việc này có rủi ro riêng khi cắm vào máy lạ | dưới 10 ms | phải cắm cáp; app cần quyền INTERNET dù chỉ nối localhost (Android bắt buộc quyền này cho mọi socket) |
| Mạng riêng (Tailscale/WireGuard) | **phá**: phải nghe ở IP của mạng riêng | mạng riêng có mã hóa; vẫn cần token, giới hạn thiết bị, chủ dự án duyệt | khoảng 20–150 ms tùy Wi-Fi/4G, có jitter | dùng được khi đi xa nhưng máy tính phải bật |
| Wi-Fi cùng nhà, không mạng riêng | phá | kém: lộ trong mạng nội bộ | thấp | không đề xuất |

- Độ trễ STT trên máy tính hiện khoảng 0,5 s mỗi câu (`stt_s_mean` 0,525). Truyền qua USB gần như không thêm. Qua 4G có thể thêm 0,1–0,3 s và không ổn định.
- Hạn chế lớn: máy tính phải bật và GPU rảnh. Khi đó lợi ích của app điện thoại so với dùng thẳng máy tính còn ít; giá trị chính là xem màn hình điện thoại và khung nổi.

## (3) STT qua ShopAIKey

Theo bảng giá shop ngày 22/10 (không gọi API; bảng có ghi chú giá thay đổi trong ngày, phải lấy lại và đối chiếu trang usage thật trước khi tính):

| Model trên shop | Cách tính | Quy ra đồng (3.250đ/credit) |
|---|---|---|
| whisper-large-v3, whisper-large-v3-turbo | 0,15 credit **mỗi lần gọi** | **~488đ/lượt**. Có thể chỉ bằng nửa nếu hệ số nhóm 0,5 áp dụng, nhưng mới đo cho nhóm Claude |
| gpt-4o-transcribe | 3 / 12 credit mỗi 1M token (vào / ra) | chưa quy được: không rõ shop đếm token âm thanh thế nào; cần một lần gọi có GO để đo |
| whisper-1 | 36 / 36 credit mỗi 1M token | chưa quy được, cùng lý do |

- Với khoảng 30 lượt mỗi giờ, nếu tính theo lần gọi thì khoảng 14.600đ/giờ, vượt trần 7.000đ/giờ của cả hệ thống.
- Chưa có số WER tiếng Việt trên bộ câu của dự án.
- Âm thanh rời máy, đi qua shop tới nhà cung cấp; phải thêm câu riêng tư và chủ dự án phải đồng ý.
- Mất thêm một chuyến mạng mỗi câu, khoảng 0,5–2 s tùy 4G; kém (1) và (2) về độ trễ.

## Giảm lỗi từ kỹ thuật cho (1)

1. **`RecognizerIntent.EXTRA_BIASING_STRINGS`** (API 33): truyền danh sách từ cần ưu tiên theo hồ sơ (README, npm, PATH, node_modules, GitHub, Docker…).
   - Hỗ trợ tùy dịch vụ nhận dạng; chưa biết bản trên máy của Google có dùng không.
   - **Đề xuất thêm nút thử ở A2** (chạy cùng bộ câu, có và không có biasing) và đo trên A06. Rẻ, 0đ.
2. **Sửa sau nhận dạng theo hồ sơ:** bảng từ hay nghe nhầm → từ đúng, ví dụ "nốt mô đun" → node_modules. Chỉ áp trong hồ sơ Code, chỉ khi khớp cả cụm.
   - Rủi ro sửa sai, ví dụ "ready" là từ thật.
   - Bảng phải lập từ dữ liệu khác với dữ liệu dùng để đo; không được chỉnh theo đúng 27 câu này rồi báo số.
3. **Để brain tự hiểu:** brain đã nhìn màn hình. Khi thấy "file ready" và trên màn có README, nó có thể hiểu đúng. Cần đo bằng chất lượng câu trả lời, không chỉ WER.
4. **Kết hợp với (2):** chỉ hồ sơ Code mới đi đường USB/Whisper, các hồ sơ khác dùng (1).

## Cần chủ dự án quyết

1. Chấp nhận (1) làm mặc định cho A3, với độ đúng từ kỹ thuật kém hơn máy tính?
2. Có muốn chế độ (2) qua cáp USB không? Nếu có, cần cho app quyền INTERNET (chỉ nối localhost) và đồng ý dùng gỡ lỗi USB thường xuyên.
3. (3): giữ ở mức "không dùng" cho tới khi có lý do mới?
