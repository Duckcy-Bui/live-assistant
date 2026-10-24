# L-57 "STT tạm": đưa bản nghe tạm tới brain sớm hơn (phần voice)

la-voice, 24/10/2026, việc của la-lead lúc 11:42. Offline, CPU, không GPU, không API. **Không đổi mặc định:** cờ mới `vad.stt_hint_ms = 0` là tắt.

## 1. Hiện trạng

Phần "dùng kết quả nghe tạm khi sau đó chỉ im lặng" (T5.68) **đã có** trên main. `server/brain/T5.70-L57-STATUS.md` (933506d) cũng ghi vậy. Cụ thể:

| Mốc tính từ lúc hết tiếng | Việc | Mã |
|---|---|---|
| 450 ms (`early_stt_ms`) | `speech_pause`: chạy STT tạm, báo `user.turn_pending` | `session.py` `_on_vad` |
| 450 ms + thời gian Whisper (khoảng 480 ms) | `user.transcript_preview`: bản tạm. Bridge chuyển mọi sự kiện cho brain qua `hooks.emit` | `_early_stt` |
| ≥ 700 ms (`settle_ms`) và bản tạm xong | `user.utterance_partial`: brain soạn sẵn câu trả lời (L-22) | `_maybe_partial` |
| Chốt (im 5 s, Enter, "xong") | Không có tiếng mới thì dùng lại bản tạm, không chạy Whisper lần hai. `stt_source` / `stt_wait_ms` / `stt_early_busy_at_commit` / `voice_after_pause_ms` có sẵn trong `user.utterance` | `_final`, `_may_reuse_early` |

Còn thiếu ở **phía brain**: brain chưa chép 4 trường trên vào `timing` (mục 2 của STATUS). Việc này không thuộc voice.

## 2. Chỗ còn có thể nhanh hơn ở phía voice

- Brain chỉ có chữ tạm sớm nhất ở mốc **450 ms + Whisper ≈ 930 ms** sau khi hết tiếng.
- Whisper luôn đệm audio lên khung 30 s, nên tốn khoảng 476 ms cộng 3,4 ms cho mỗi giây audio (T5.68). Chạy phần đuôi riêng không rẻ hơn.
- Vì vậy chỉ còn một cách: **bắt đầu STT tạm sớm hơn**.
- Không được tự hạ `early_stt_ms`, vì nó còn quyết định `speech_pause`, `turn_pending` và luật L-17/L-22 (lead: "giữ 450 ms").

## 3. Đề xuất: STT tạm sớm sau cờ `vad.stt_hint_ms`

Đặt `stt_hint_ms` lớn hơn 0 và nhỏ hơn `early_stt_ms`, vd 250:

1. **VAD:** khi im được `stt_hint_ms`, phát sự kiện mới `speech_hint` kèm audio và `voice_sample` (mốc giọng cuối). Mỗi lần im chỉ phát một lần; có tiếng lại thì lần im sau được phát tiếp. Không đổi `speech_pause`, `speech_settle`, `speech_resume`, `speech_end`.
2. **Phiên:** gặp `speech_hint` thì chạy STT trên audio đó.
   - Tới `speech_pause`, nếu `voice_sample` còn y nguyên (không có tiếng mới) thì **dùng lại** kết quả, không chạy Whisper lần hai. `transcript_preview` và `utterance_partial` dùng kết quả này.
   - Nếu người dùng chốt (Enter / "xong") sau hint nhưng trước `speech_pause`, phiên cũng dùng lại kết quả hint (`stt_source = 'hint'`).
   - Có tiếng mới thì bỏ kết quả hint.
3. **Đo:** khi bật cờ, `user.utterance` có thêm `stt_hint_used`. Khi tắt cờ, sự kiện y như cũ, không thêm trường nào.

**Được gì (với Whisper khoảng 480 ms):**
- Bản tạm và bản soạn sẵn đến brain sớm hơn khoảng `early_stt_ms − stt_hint_ms`, tức **khoảng 200 ms** với 250. Test thời gian thực với Whisper giả chậm 300 ms đo được chênh 120–320 ms.
- Nếu bấm Enter trong khoảng 250–450 ms sau khi hết tiếng, kết quả đã chạy từ mốc 250.
- Không đổi gì khi chốt bằng im 5 s: lúc đó bản tạm đã xong từ lâu.

**Mất gì:**
- Một lần chạy Whisper phí mỗi khi người dùng ngừng trong khoảng `stt_hint_ms`–`early_stt_ms` rồi nói tiếp (ngừng ngắn giữa câu).
- `Stt` chỉ có một thread, nên lần chạy phí có thể làm lần STT kế tiếp phải chờ thêm tới khoảng 480 ms.

**Ước lượng chi phí từ trace G2** (`data/traces/g2-retake.jsonl`): chỉ có xác suất VAD, không có âm thanh hay chữ. Phát lại bằng `StreamingVad.replay` với cấu hình VAD sản phẩm:

| `stt_hint_ms` | Lượt | `speech_pause` | `speech_resume` | `speech_hint` | Dùng lại | Chạy phí |
|---|---|---|---|---|---|---|
| 0 (tắt) | 11 | 13 | 2 | 0 | – | – |
| 250 | 11 | 13 | 2 | 14 | 13 | **1** |
| 300 | 11 | 13 | 2 | 14 | 13 | 1 |

Mẫu này nhỏ (11 lượt, 2,7 phút, buổi đọc câu). Hội thoại tự nhiên có thể ngừng ngắn nhiều hơn. Cần đo lại trên trace hội thoại trước khi bật.

## 4. Off-equivalence (tắt cờ)

- Toàn bộ `server/voice/tests -m 'not gpu'` trên nhánh này: **512 passed**, gồm các test T5.68 / L-17 / L-22 cũ, không sửa test nào.
- Bản sửa review QA (P2: huỷ task cha, giá trị cờ sai) có thêm 10 test; toàn bộ voice 531 passed.
- `test_stt_hint.py`:
  - **VAD:** trên 3 dạng luồng, sự kiện khi bật cờ, sau khi bỏ `speech_hint`, **bằng đúng** sự kiện khi tắt cờ (cả loại lẫn mốc thời gian). Tắt cờ thì không có `speech_hint` nào.
  - **Phiên:** tắt cờ thì không có trường `stt_hint_used`, `stt_source` và số lần Whisper như cũ.
- Phát lại trace G2: số lượt, pause và resume giống hệt khi tắt cờ.

## 5. Test khi bật cờ

Tất cả trong `test_stt_hint.py`, dùng VAD Silero thật và Whisper giả:

| Test | Kiểm |
|---|---|
| `test_vad_hint_truoc_pause_va_cung_voice_sample` | hint đến trước pause, cùng `voice_sample`, audio ngắn hơn |
| `test_bat_co_mot_lan_whisper_dung_lai_o_pause_va_chot` | một câu: Whisper chạy **1 lần**, `stt_source = early`, `stt_hint_used` |
| `test_bat_co_noi_tiep_sau_hint_thi_bo_hint` | ngừng ngắn rồi nói tiếp: hint đầu bỏ, chữ chốt là của cả câu, Whisper 2 lần |
| `test_bat_co_chot_bang_phim_giua_hint_va_pause_dung_hint` | Enter giữa hint và pause: `stt_source = hint`, Whisper 1 lần |
| `test_bat_co_ban_tam_toi_brain_som_hon` | thời gian thực: `transcript_preview` sớm hơn 120–320 ms |

## 6. Đo GPU (la-lead GO 11:58, 0đ)

Harness một tiến trình, không mở cổng. Whisper large-v3-turbo thật (beam 5, prompt hồ sơ Chung). VAD Silero và `VoiceSession` thật (7a9a23c). Brain và TTS giả. Âm `tests/fixtures/tts` đưa theo thời gian thực. Config đọc từ `config/config.toml`, chỉ đổi `stt_hint_ms` trong RAM. GPU 2180 MiB. Dùng máy 11:59:48–12:16:06; sau khi tắt, GPU về 12 MiB.

| Bài | Tắt (0) | Bật (250) | Lợi |
|---|---|---|---|
| A. 33 câu: hết tiếng → `transcript_preview` | p50 1073 / p90 1150 ms | p50 817 / p90 866 ms | theo cặp **p50 256 / p90 315 ms** (147–337, n 32) |
| A. số lần Whisper | 34 | 43 | **+9 lần phí** (≈0,27 lần/câu, ngừng ngắn ở dấu phẩy) |
| B. 12 câu: Enter sau 0,35 s im → `user.utterance` | p50 341 / p90 489 ms | p50 123 / p90 288 ms | p50 khoảng 218 ms; Whisper 12 → 13 |
| C. hai câu, ngừng 0,15 / 0,3 / 0,6 s (6 cặp mỗi loại): số lần Whisper | 6 / 7 / 12 | 9 / 13 / 14 | phí +3 / +6 / +2 |

- Cột "dùng hint" của bài A và C không đọc được: cửa sổ 1,5 s im ngắn hơn ngưỡng chốt 5 s, nên chưa có `user.utterance`. Số lần dùng lại được suy từ số lần Whisper; ở bài A, cả 32 cặp đo được đều có preview sớm hơn.
- Giọng tổng hợp có nhiều chỗ ngừng ngắn ở dấu phẩy, nên tốn hơn trace G2 thật (1 lần phí trên 14).

## 7. Đề nghị

1. **Giữ mặc định tắt.** Lợi đo được là khoảng 200–300 ms cho bản tạm tới brain và cho Enter. Giá là khoảng 0,3 lần Whisper phí mỗi câu trên giọng tổng hợp (mục 6). Bật hay không do lead/PO quyết, sau khi xét tải GPU khi trang PC và điện thoại (đường cáp) cùng nghe.
2. Brain tự quyết có dùng `user.transcript_preview` (sớm hơn `utterance_partial`) để soạn sẵn hay không, sau cờ của brain. Soạn sẵn sớm hơn đồng nghĩa nhiều bản soạn hơn và tốn tiền hơn (L-22 trần 20đ/lượt).
3. Không gộp chung với A/B prompt T5.70. Nếu đo thì làm một nhánh riêng, để không lẫn hiệu ứng (theo mục 3 của STATUS).
