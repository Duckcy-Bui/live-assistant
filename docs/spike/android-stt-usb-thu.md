# Bài thử chế độ cáp trên A06 (L-61)

la-voice, 24/10/2026, việc của la-lead lúc 11:21. Đây là kịch bản để chạy khi chủ dự án cắm máy và lead cho lượt máy (L-59). **Chưa chạy trên máy.** Thiết kế: [android-stt-usb.md](android-stt-usb.md).

## 1. Mục tiêu

- Đo WER nghiệm thu ở đường cáp: chủ dự án đọc bộ WER của dự án vào micro A06, âm thanh qua cáp tới Whisper trên PC. Ngưỡng A4 là **WER ≤ 10%** trên **30 câu / 379 từ** ([android-a3-a4.md](../spec/android-a3-a4.md)). Không dùng số WER PC cũ thay cho lần đo này.
- Đo độ trễ chốt lượt bằng **đồng hồ điện thoại**.
- **Chỉ đi qua màn A2 nút 5: chỉ nhận dạng.** Đường này chỉ gửi âm tới `/stt` (127.0.0.1:8771 qua cáp) và nhận chữ về. Không gọi brain, không POST model, **0đ, không cần GO trả tiền**. Test `BaiDocCapTest.duongNut5KhongChamBrainHayShop` kiểm điều này trong mã. Việc kiểm nhãn của app A3 không thuộc bài này.

## 2. Cần có trước

| Thứ | Ở đâu |
|---|---|
| APK có màn A2 nút 5, `KetNoiWs` khoá 127.0.0.1:8771, quyền INTERNET và NSC chỉ 127.0.0.1 | la-frontend build từ `la-android-a3-cap` sau khi pick commit của bài này; ghi sha256 |
| Máy chủ PC có `/stt` và hook | `main` (đã có `/stt`); thêm `la-voice-stt-bind` và `la-voice-cap-noi` nếu đã gộp |
| Config bật `/stt` | bản tạm: chép `config/config.toml`, đặt `[app.usb_stt] enabled = true`. Không sửa file gốc |
| Bộ câu | `docs/spec/g2-wer-script.tsv` (30 câu, chỉ chữ mẫu). Không dùng `data/wer` |
| Công cụ | `android/tools/cap-noi.sh`, `android/tools/cap-thu.sh`, `android/tools/cap_wer.py` |

## 3. Các bước

Ghi giờ từng bước vào `status/` theo `date`.

1. **Kiểm PC trống.** `nvidia-smi` khoảng 12 MiB, không có gì nghe ở 8770 và 8771 (`ss -ltn`).
2. **Chạy máy chủ một tiến trình GPU**, brain và TTS giả nên không tốn tiền:
   ```
   .venv/bin/python -m server.app --config <config-tam>.toml --brain fake --tts fake
   ```
   Chờ `curl -s http://127.0.0.1:8770/ready` trả `"ready":true` và `/health` có `"usb_stt":"on"`.
3. **Cài APK** (xin lead trước): `adb install -r <apk>`, ghi sha256.
4. **Nối cáp:** `android/tools/cap-noi.sh`. Lệnh này `adb reverse` **chỉ** tcp:8771 và chép token qua stdin. Kết quả phải in "Đã nối cáp".
5. **Đẩy bộ câu:** `android/tools/cap-thu.sh day`. Kết quả phải in "Đã đẩy 30 câu". Câu được ghi vào thư mục riêng của app (`files/a2/in/wer-30.tsv`) bằng `run-as` qua stdin, không qua bộ nhớ ngoài.
6. **Không mở app A3 trong bài này** (QA review bbfc8dd, lead 11:44). Câu hỏi nói vào A3 đi tới client shop trên **điện thoại**; brain giả trên PC không chặn được, và từ A3 máy có thể có khóa. Kiểm nhãn "Qua máy tính (cần cắm cáp)" / rơi về của A3 là việc riêng, cần lead quyết về khóa và GO.
7. **Đọc 30 câu (chủ dự án):** vào màn A2, bấm **"5. Đọc 30 câu qua cáp (Whisper trên máy tính)"**.
   - Màn hiện "Câu n/30 (Wxx). Đọc to:" kèm câu. Chờ khoảng 1,5 s rồi đọc to, rõ, bình thường, cầm máy cách miệng 20–30 cm.
   - Đọc xong thì **im cho tới khi câu sau hiện**. Máy tính chốt sau 5 s im, theo đúng cách app chạy thật. Muốn nhanh hơn thì bấm "Gửi câu này".
   - Chọn **một** cách chốt cho cả lượt và ghi lại. Cách chốt không đổi WER, chỉ đổi số độ trễ.
   - Đọc vấp thì cứ đọc tiếp, không đọc lại. Câu máy nhận sai vẫn tính; không bỏ câu.
   - Mỗi câu tối đa 30 s. Không nghe thấy gì thì ghi `het_han` và sang câu sau.
   - Cả lượt khoảng 6–7 phút. Xong thì nhật ký hiện "Qua cáp: n/30 câu có chữ".
   - Bài này chỉ gửi âm tới `/stt` trên PC, không gọi brain hay shop.
8. **Kéo và chấm:** `android/tools/cap-thu.sh keo`. Lệnh kéo file kết quả mới nhất trong thư mục riêng của app (`files/a2/out/cap-30-*.jsonl`) bằng `adb exec-out run-as … cat`. File trùng `id` hoặc có `id` lạ thì không chấm. Lệnh in:
   - WER tổng (thay + bỏ + thêm / 379), WER theo hồ sơ;
   - các câu không có chữ;
   - độ trễ chốt.

   Bản chấm chi tiết có chữ nhận được nằm ở `android/a2-ket-qua/*.cham.json` (tạo mới quyền 600, thư mục 700; file có sẵn thì lệnh báo lỗi, không ghi đè). **Không commit, không chép chữ vào báo cáo.**
9. **Gỡ:**
   1. `android/tools/cap-noi.sh go`. Lệnh này gỡ `adb reverse tcp:8771` và xoá token trên điện thoại.
   2. Kiểm `adb reverse --list` không còn `tcp:8771`.
   3. Tắt máy chủ (Ctrl-C). Kiểm không còn `server.app`, cổng 8770/8771 đóng, `nvidia-smi` về khoảng 12 MiB.
   4. Báo lead trả máy.

## 4. Cách chấm

- `cap_wer.py` dùng đúng `server.voice.wer` như `wer_session` trên PC: `load_tsv`, `score_row` theo hồ sơ của câu, rồi `summarize`. `summary.overall` là điểm chính.
- Câu không có chữ (`rejected`, `het_han`, `mat_cap`, thiếu) vẫn tính với chữ rỗng, tức mọi từ đều là lỗi bỏ. Danh sách các câu này in riêng để lead xét theo luật thu hỏng / đọc lại đã chốt cho G2. Không tự loại câu nào.
- Từng dòng kết quả có `ly_do`: với `rejected`, chỉ giữ mã `empty`, `too_short`, `no_speech`, `low_confidence`, `hallucination`, `stt_error`; lý do thiếu/lạ từ kênh thành `unknown`, không chép nội dung tự do. Câu khác có `ly_do=null`. `cap_wer.py` ghi mã câu/lý do trong `khong_chu` và `cau`, đếm ở `rejected_theo_ly_do`, in mã câu và lý do. File cũ thiếu trường giữ `null`, được đếm riêng là `khong_ghi_nhan`; không suy ngược lý do cho W19 hoặc dùng mã `hallucination` để kết luận luật con nào đã chặn.
- Mỗi câu, app gửi `profile` theo hồ sơ của câu, nên Whisper dùng `initial_prompt` của hồ sơ đó (như G2). Câu chuẩn không được đưa vào prompt.

## 5. Cách đo độ trễ

Mọi mốc đều tính từ lúc câu hiện, theo đồng hồ điện thoại (`SystemClock.elapsedRealtime`). Không trộn với đồng hồ PC.

| Mốc | Nghĩa |
|---|---|
| `co_tieng_ms` | điện thoại nhận `speech` (PC thấy có tiếng) |
| `het_tieng_ms` | điện thoại nhận `pending` đầu tiên (PC thấy hết tiếng, bắt đầu đếm 5 s) |
| `chot_ms` | điện thoại nhận `final` |
| `gui_ngay_ms` | lúc bấm "Gửi câu này" |

- **Chốt bằng im:** `chot_ms − het_tieng_ms`. Kỳ vọng khoảng 5 s cộng thời gian nhận dạng còn lại; lượt GPU 11:12 đo được STT sớm đã xong trước lúc chốt.
- **Bấm Gửi:** `chot_ms − gui_ngay_ms`. Lượt GPU 11:12 trên PC đo p50 1 ms, max 129 ms, chưa tính đường cáp.

## 6. Riêng tư và an toàn

- Âm thanh không lưu ở đâu cả: app gửi từng khung qua cáp, PC nhận dạng xong thì bỏ. Log PC chỉ có số.
- Chữ nhận được là câu mẫu chủ dự án đọc. Chữ này chỉ nằm trong thư mục riêng của app ở bộ nhớ trong (`files/a2`, đọc bằng `run-as`, không nằm trên `/sdcard`) và `android/a2-ket-qua` (600/700, tạo mới; có sẵn thì lỗi). Không commit.
- Chỉ `adb reverse tcp:8771`, không bao giờ 8770. `cap-noi.sh` từ chối `LA_STT_PORT` khác 8771. Token đi qua stdin, không in ra.
- Không gọi API trả tiền: bài chỉ dùng A2 nút 5. `BaiDocCap` và nút 5 chỉ dùng `KenhCap` (/stt loopback) và micro, không có client brain/shop (có test kiểm). Brain giả trên PC chỉ để máy chủ khởi động không tốn tiền.
