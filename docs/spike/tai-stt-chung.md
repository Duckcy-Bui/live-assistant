# Tải Whisper khi trang PC và điện thoại cùng nghe

la-voice, 24/10/2026, việc của la-lead lúc 12:20. **Mới chạy CPU-mock; chưa chạy GPU** (cần GO slot). Lead chốt: `stt_hint` giữ tắt cho tới khi có số giọng thật qua cáp (A4/L-61) và số tải của bài này.

## 1. Câu hỏi

- Khi bật `/stt` (L-61), một tiến trình máy chủ có **hai `VoiceSession`**: trang PC và điện thoại qua cáp.
- Mỗi phiên có thread STT riêng, nhưng cả hai **dùng chung một `WhisperModel`** (`stt.get_model`, `num_workers = 1`), nên các lần Whisper của hai phiên phải xếp hàng chờ nhau.
- Cần biết khi hai người dùng (hoặc hai thiết bị) nói chồng lên nhau:
  - mỗi bên phải chờ thêm bao lâu: bản tạm tới brain, và từ lúc Enter tới lúc có chữ chốt;
  - GPU dùng bao nhiêu % và bao nhiêu MiB;
  - cờ `stt_hint_ms = 250` làm tình hình tệ thêm bao nhiêu.

## 2. Harness `server/voice/spike/tai_stt_chung.py`

- **Cấu trúc:** một tiến trình; mỗi phiên là một `VoiceSession` thật với VAD Silero thật; brain và TTS giả.
- **Âm:** câu tổng hợp trong `tests/fixtures/tts`; phiên PC dùng câu chẵn, phiên điện thoại dùng câu lẻ. Đưa vào theo thời gian thực, gói 20 ms.
- **Mỗi phiên lặp:** 0,3 s im → câu → im `--enter-s` (0,8 s) → Enter → nghỉ `--nghi-s` (3 s, như lúc trợ lý trả lời) → câu sau.
- **Kịch bản:**
  - chỉ có phiên PC;
  - hai phiên, điện thoại bắt đầu sau trang 0 / 0,5 / 1 / 2 s;
  - mỗi kịch bản chạy với `stt_hint` 0 và 250.
- **Số đo cho từng phiên:**
  - hết tiếng → `transcript_preview`: p50/p90;
  - Enter → `user.utterance`: p50/p90;
  - thời gian từng lần Whisper (gồm cả lúc chờ phiên kia) và tổng số lần.
  - Ở `--gpu` có thêm `nvidia-smi` mỗi 200 ms: % GPU p50/p90 và MiB lớn nhất.
- **Chế độ:**
  - `--mock`: model giả có **khoá chung** (giả lập GPU chỉ chạy một lần một lúc), mỗi lần 476 ms + 3,4 ms/giây audio (số đo T5.68).
  - `--gpu`: Whisper large-v3-turbo thật, beam 5, prompt hồ sơ Chung.
- **Riêng tư:** không mở cổng, không gọi API, không dùng `data/wer`. File kết quả có các mốc thời gian và nguồn STT; tóm tắt không chứa chữ nhận được.
- **Test:** `server/voice/tests/test_tai_stt_chung.py`. Ở mock, tăng tốc 4 lần: một phiên thì không phải chờ; hai phiên cùng lúc thì lần Whisper sau dài hơn vì phải chờ.

## 3. Số CPU-mock (dự đoán, không phải đo GPU)

Bốn câu mỗi phiên, Enter sau 0,8 s im. Lệnh: `python -m server.voice.spike.tai_stt_chung --mock --so-cau 4`.

| Kịch bản | Whisper p50 / max (ms) | PC: bản tạm p50 / p90 | PC: Enter p50 / p90 | ĐT: bản tạm p50 / p90 |
|---|---|---|---|---|
| hint 0, chỉ PC | 489 / 490 | 1049 / 1068 | 30 / 91 | – |
| hint 0, lệch 0 s | 489 / **862** | 1068 / **1404** | 30 / **464** | 1029 / 1048 |
| hint 0, lệch 0,5 s | 489 / 601 | 1049 / 1068 | 29 / 92 | 1049 / 1120 |
| hint 0, lệch 1 / 2 s | 489 / 492 | 1049 / 1068 | 30 / 91 | 1029 / 1048 |
| hint 250, chỉ PC | 488 / 489 | 810 / 827 | 0 / 0 | – |
| hint 250, lệch 0 s | 488 / 838 | 826 / 1158 | 0 / 218 | 808 / 829 |

Đọc số mock:
- Chỉ khi hai bên **ngừng gần như cùng lúc** (lệch dưới khoảng 0,5 s) thì một bên chờ thêm tới khoảng một lần Whisper (khoảng 370 ms trong mock).
- Lệch từ 1 s trở lên thì gần như không ảnh hưởng.
- Bật hint thêm khoảng 1 lần Whisper cho mỗi 4 câu trong bài này. Bản tạm vẫn sớm hơn cả khi hai phiên chồng nhau.
- Mock **không** biết GPU thật có chạy song song một phần hay không (tách đặc trưng chạy trên CPU, giải mã trên GPU), cũng không biết % GPU và MiB. Phải đo GPU mới biết.

## 4. Kịch bản đo GPU (khi lead cho slot)

1. Kiểm PC trống: `nvidia-smi` khoảng 12 MiB; không có `server.app`; không chạy trang/A3 song song.
2. Chạy, khoảng 10 phút, một tiến trình, không cổng:
   ```
   cd <worktree có tai_stt_chung.py>
   CUDA_VISIBLE_DEVICES=0 .venv/bin/python -m server.voice.spike.tai_stt_chung --gpu --so-cau 4 \
       --ra <scratchpad>/tai-gpu.json
   ```
3. Báo theo bảng mục 3 (thay số mock bằng số GPU), thêm % GPU p50/p90 và MiB lớn nhất từng kịch bản.
4. Tắt sạch: không còn tiến trình, `nvidia-smi` về khoảng 12 MiB.

**Ngưỡng để đọc kết quả (đề nghị, lead chốt):**
- Lệch 0 s mà PC Enter p90 tăng **dưới 500 ms** so với chạy một phiên thì chấp nhận cho dùng song song, không cần hàng đợi ưu tiên.
- Nếu tăng hơn, cân nhắc:
  - ưu tiên lượt đã chốt (Enter) hơn STT tạm;
  - hoặc một phiên nghe thì tạm dừng nghe ở phiên kia (trang PC và điện thoại hiếm khi cần nghe cùng lúc).

## 5. Lượt GPU 12:42–13:08 (la-lead GO 12:42): dừng giữa chừng

Chạy `e13f50a`: một tiến trình, 2180–2264 MiB, không cổng, không API. Sau khi tắt: không còn tiến trình, GPU 12 MiB.

| Kịch bản (hint 0) | Whisper p50 / max (ms) | PC: bản tạm p90 | PC: Enter p50 / p90 | ĐT: Enter p90 | % GPU p90 |
|---|---|---|---|---|---|
| Chỉ PC | 545 / 559 | 1129 | 78 / 129 | – | 0 |
| Lệch 0 s | 495 / **971** | **1508** | 31 / **568** | 56 | 100 |
| Lệch 0,5 s | 490 / 856 | 1397 | 59 / 455 | 0 | 100 |

- So với ngưỡng đề nghị: ở lệch 0 s, PC Enter p90 tăng **+439 ms** (dưới 500 ms nhưng sát). Ở lệch 0,5 s tăng +326 ms.
- **Sự cố ở kịch bản lệch 1 s:**
  - Hai lần `stt lỗi kind=timeout; nạp lại model`: Whisper treo quá 10 s, cơ chế T5.18 nạp lại model.
  - Sau đó tiến trình `nvidia-smi` lấy mẫu không dừng được trong 5 s, harness lỗi. Lệch 1/2 s và toàn bộ hint 250 **không có số**.
  - Cả lượt mất 25 phút, dự kiến khoảng 10.
- **Log kernel 12:40–13:10:** không có Xid hay lỗi NVRM. Chỉ có một dòng `nvidia-modeset … ACPI … backlight` lúc 13:07:51, thường do màn hình hoặc nguồn GPU đổi trạng thái.
- **Chưa kết luận được** có cho trang và điện thoại nghe song song hay không (lead 13:09).

### Giả thuyết

- **(a)** Hai thread (hai `Stt`, mỗi cái một `ThreadPoolExecutor`) gọi `transcribe` trên **cùng một** `WhisperModel` (`num_workers = 1`) và bị kẹt bên trong CTranslate2 / faster-whisper. Mock dùng khoá Python nên không tái hiện được.
- **(b)** GPU laptop đổi trạng thái nguồn hoặc màn hình (runtime PM, hiển thị), làm một lần chạy treo lâu. Dòng `nvidia-modeset` lúc 13:07:51 gợi ý hướng này nhưng chưa đủ.
- **(c)** `nvidia-smi -lms 200` chạy liên tục làm nghẽn driver. Chính `nvidia-smi` cũng là cái treo.

### Sửa harness (offline, commit này)

- Mỗi dòng log có giờ. JSON ghi sau **từng** kịch bản, nên lỗi giữa chừng vẫn giữ số đã đo.
- Đếm `stt_timeout` / `voice_error` từng kịch bản. Mỗi lần Whisper ghi giờ bắt đầu và kết thúc, kể cả lần lỗi, để tìm chỗ treo.
- `nvidia-smi` không dừng được thì `kill` và ghi `nvidia_smi_ket`, không làm hỏng harness. Có `--khong-lay-mau` để chạy không lấy mẫu.
- `--khoa-chung` bọc model bằng một `threading.Lock` (thử (a)). `--lap N` lặp cả bộ kịch bản.

### Chạy lại (chỉ khi lead cho GPU, sau A3)

Mỗi lệnh khoảng 3–4 phút, một tiến trình:

```
# 1. Tái hiện, không nvidia-smi (loại (c)):
python -m server.voice.spike.tai_stt_chung --gpu --hint 0 --lech 1.0 --lap 3 --khong-lay-mau --ra <scratch>/tai-1.json
# 2. Cùng kịch bản, khoá chung trong Python (nếu hết timeout thì (a) đúng):
python -m server.voice.spike.tai_stt_chung --gpu --hint 0 --lech 1.0 --lap 3 --khong-lay-mau --khoa-chung --ra <scratch>/tai-2.json
# 3. Sau đó mới đo đủ bộ (có lấy mẫu) với cách đã chọn.
```

### Phương án nếu (a) đúng

| Phương án | Ưu | Nhược |
|---|---|---|
| **Khoá STT chung cả tiến trình** (mọi `Stt` dùng chung một khoá hoặc một executor một thread) | đơn giản; không tăng VRAM; hành vi giống mock (các lượt chờ nhau tối đa khoảng một lần Whisper, lệch 0 s +439 ms) | lượt chồng phải chờ; nên ưu tiên lượt đã chốt (Enter) hơn STT tạm nếu cần |
| **`WhisperModel(num_workers = 2)`** | hai lượt chạy song song thật | có thể nạp thêm bản model (khoảng +2 GB VRAM trên card 6 GB đang có VieNeu); phải đo; chưa chắc nhanh hơn vì GPU đã 100% khi chồng |

Đề nghị: thử (1)(2) trước. Nếu (a) đúng, chọn **khoá chung**: sửa nhỏ trong `server/voice/stt.py`, cờ hoặc mặc định do lead quyết. `num_workers = 2` chỉ xét nếu thời gian chờ khi chồng vượt ngưỡng.

## 6. Không thuộc bài này

- Âm giọng thật của chủ dự án: A4 đo riêng qua cáp.
- VieNeu TTS trên cùng GPU: trang PC dùng VieNeu; điện thoại dùng TTS của Android. Nếu cần đo tải khi VieNeu cùng chạy thì làm một bài riêng.
