# A2 Android: nhận dạng và giọng đọc tiếng Việt trên Galaxy A06

la-voice, 23/10/2026. Đo trên điện thoại thật của chủ dự án theo L-58/L-59 (Samsung SM-A066B, Dimensity 6300, Android 16 API 36, RAM 3,4 GB). App `vn.live.assistant` màn "A2 giọng", **không quyền INTERNET**, không lưu âm thanh. 0đ, không GPU.

## Kết luận ngắn

- **Nhận dạng tiếng Việt trên máy chạy được** sau khi tải gói vi-VN (chủ dự án bấm 1b, tải 100%). Bộ nhận dạng nghe được cả âm đưa từ file (`EXTRA_AUDIO_SOURCE`).
- **Độ đúng kém Whisper khá xa.** Trên cùng 27 câu tổng hợp, chấm bằng cùng `server/voice/wer.py`:

  | Bộ nhận dạng | WER tổng (lỗi / từ) | Trung vị từng câu |
  |---|---|---|
  | Google trên A06 (vi-VN on-device), **chấm trên kết quả tạm cuối** | **0,344** (124/360) | 0,25 |
  | Whisper large-v3-turbo, RTX 3050, không prompt | 0,150 (54/360) | 0,10 |
  | Whisper large-v3-turbo, có prompt hồ sơ | 0,117 (42/360) | 0,00 |

  Số Whisper lấy từ `docs/spike/voice-bench/stt_float16_beam1.json` (cùng 33 file), chỉ tính 27 file A06 nghe được.
- **Lỗi chủ yếu ở từ kỹ thuật tiếng Anh:** README → "ready", PATH → "part", node_modules → "nốt under sky mode". Phần tiếng Việt thường nghe đúng. Câu sai nhiều nhất là giọng `tts-1 nova` (WER 0,64–0,90).
- **Kết quả cuối (`onResults`) rỗng ở cả 27 câu** dù kết quả tạm đúng nội dung. WER ở trên vì vậy là **tạm tính trên kết quả tạm cuối** (`partial_last`), có thể thiếu vài từ cuối so với kết quả cuối thật. Chưa rõ nguyên nhân; bản `831549a`+ ghi nguồn chữ và thử chế độ phân đoạn (mục 5).
- **Chốt câu chậm:** kết quả đến khoảng 1,6 s sau khi hết tiếng (p50 1584 ms, p90 1602 ms), gần đúng bằng 1,5 s im lặng app chèn sau mỗi câu. Bộ nhận dạng tự chờ im lặng mới chốt, chưa điều khiển được như L-17 trên máy tính.
- **Giọng đọc Google trên máy đủ nhanh:** âm đầu khoảng 0,1 s, ngang VieNeu trên máy tính. Riêng lần đầu sau khi khởi tạo engine mất khoảng 1 s, nên làm nóng engine khi mở phiên.

## 1. Cách đo

- App A2 (`android/app/src/main/java/vn/live/assistant/a2/`):
  - nút 1 kiểm hỗ trợ (`checkRecognitionSupport`);
  - nút 1b tải gói (`triggerModelDownload`);
  - nút 2 bộ câu: PCM 16 kHz qua pipe `EXTRA_AUDIO_SOURCE`, theo nhịp thời gian thực, thêm 1,5 s im;
  - nút 3 giọng đọc;
  - nút 4 đọc trực tiếp qua micro.
- Bộ câu: 33 file tổng hợp `tests/fixtures/tts` (6 câu s0–s5 do nhiều giọng TTS đọc). **Không dùng `data/wer`.**
- Chấm: `android/tools/a2-keo.sh` → `android/tools/a2_wer.py` (dùng `server.voice.wer.score`). Kết quả thô ở `android/a2-ket-qua/` (không commit).

| Lượt | Giờ dùng máy | APK | Việc |
|---|---|---|---|
| 1 | 22:40:27–22:44:09 | 40471fb | kiểm hỗ trợ, bộ câu, giọng đọc |
| 2 | 23:18:36–23:23:05 | b146da5 (lead cài) | tải gói vi-VN, bộ câu, giọng đọc |
| 3 | 23:27:55–23:31:34 | 01ab151 (gồm 831549a) | bộ câu dùng lại recognizer + log sự kiện; đọc trực tiếp |

## 2. Gói nhận dạng

- Trước khi tải: `isOnDeviceRecognitionAvailable=true`. `installed_on_device` chỉ có `en-US`. `vi-VN` nằm trong `supported_on_device` (cùng 29 ngôn ngữ khác).
- Tải: `triggerModelDownload` + `ModelDownloadListener` → `success`, 100%, lúc 23:20:17. Việc tải do dịch vụ Google làm; app không có INTERNET.
- Sau tải: `installed_on_device = [en-US, vi-VN]`.

## 3. Bộ câu qua pipe (nút 2)

| Lượt | Kết quả |
|---|---|
| 1 (chưa có gói) | 0/33: `language_unavailable` 17, `server_disconnected` 16 |
| 2 (đã có gói) | 14 "ok" nhưng chữ rỗng; `server_disconnected` 16 xen kẽ đều từng câu (tạo recognizer mới ngay sau destroy), `busy` 2, `no_match` 1 |
| 3 (dùng lại 1 recognizer, nghỉ 1 s) | 27 "ok", `busy` 6 (do nút 4 chạy chồng, mục 4). **Cả 27 câu nghe thấy tiếng**: `begin_speech` khoảng 0,3 s, 25–52 kết quả tạm mỗi câu, `rms_max` khoảng 9. Kết quả cuối rỗng ở cả 27 câu; WER trên kết quả tạm cuối 0,344 |

6 câu không có chữ ở lượt 3: `gpt-4o-mini-tts` coral s4/s5, nova s0, sage s0; `speech-2.8-turbo`; `tts-1-hd` nova s0.

## 4. Đọc trực tiếp (nút 4)

- Chủ dự án đọc 5 câu s0–s4 hiện trên màn, qua micro; app không lưu âm.
- Lượt 3 bị **chạy chồng** với nút 2: bắt đầu 23:30:19 khi nút 2 chưa xong. Nhiều khả năng có hai bản A2Activity (`am start` khi app đang mở), mỗi bản tự khoá nút riêng. Vì vậy s0, s2, s3, s4 lỗi `busy`.
- Chỉ có s1: WER 0,45 (9/20). **Một câu, chưa đủ để kết luận**; cần đọc lại 5 câu khi không có gì khác chạy.

## 5. Sửa sau lượt 3 (offline, chưa chạy trên máy)

- `onResults` cuối rỗng thì lấy kết quả tạm cuối và ghi `text_source` (`final` / `segments` / `partial` / `none`), giữ `final_text` riêng.
- Nút 2b: thử `EXTRA_SEGMENTED_SESSION` (kết quả qua `onSegmentResults` / `onEndOfSegmentedSession`), để xem kết quả cuối có ra chữ không.
- Chặn chạy chồng:
  - khoá chung cả process (`AtomicBoolean`);
  - `launchMode="singleTask"` cho A2Activity.
- `a2_wer.py` đếm theo nguồn chữ. File cũ có chữ cuối rỗng thì chấm trên `partial_last`, có ghi rõ.
- Nút 2c (la-lead 23:36): cùng bộ câu, có `EXTRA_BIASING_STRINGS` = 24 từ trong `initial_prompt` của hồ sơ Code + Chung (`profiles/manifest.toml`, danh sách có từ trước), **không chỉnh theo bộ câu đo**.
  - Trùng với bộ câu chỉ 3 từ: commit, branch, API. Không có README, npm, PATH, node_modules hay Docker.
  - Vì vậy nếu biasing có tác dụng, phần lớn sẽ thấy ở 3 từ này, không phải ở các lỗi đã đo.
  - Kiểm danh sách bằng `python3 android/tools/tu_bias_ho_so.py --kiem`.

## 6. Giọng đọc (nút 3)

- Engine: chỉ `com.google.android.tts`.
- 11 giọng vi-VN đã cài: 6 không cần mạng (`vi-VN-language`, `vi-vn-x-{gft,vic,vid,vie,vif}-local`), 5 `*-network`.
- Lượt 2, mỗi giọng 3 câu khác nhau bằng `speak` và 1 câu bằng `synthesizeToFile`:

  | Giọng | Âm đầu khi `speak` (ms) | `synthesizeToFile`: âm đầu / xong (ms) |
  |---|---|---|
  | vi-VN-language | 1032 (lần đầu sau khởi tạo engine), 111, 104 | 108 / 175 |
  | vi-vn-x-gft-local | 90, 122, 110 | 125 / 191 |
  | vi-vn-x-vic-local | 92, 129, 111 | 135 / 221 |

- Đọc hết câu mẫu mất 2,5–3,2 s. Ghi ra file khoảng 3 s âm chỉ mất 0,2 s.
- Lượt 1 đọc lại cùng một câu chỉ mất 5–7 ms (engine cache câu vừa đọc), nên số đó không dùng.

## 7. Hệ quả cho A3

- Nhận dạng trên máy dùng được cho câu thường. Với từ kỹ thuật tiếng Anh thì sai nhiều, nên hồ sơ "Code" trên điện thoại sẽ kém hơn máy tính rõ rệt. Cần báo trước cho chủ dự án, hoặc cân nhắc phương án C (gửi âm thanh về máy tính) cho hồ sơ này.
- Việc chốt câu do bộ nhận dạng tự quyết (khoảng 1,5 s im). Luật L-17 (im 5 s, từ chốt "xong/hết") phải xây lại trên kết quả tạm, nếu muốn giữ.
- Giọng đọc: dùng Google trên máy, chọn trong 6 giọng offline. Làm nóng engine khi mở phiên để tránh câu đầu chậm khoảng 1 s.
- Cần đo thêm khi có máy:
  - đọc lại 5 câu không chạy chồng;
  - chạy nút 2b (phân đoạn) để xem kết quả cuối có ra chữ không;
  - pin và nhiệt khi nghe 30 phút.
