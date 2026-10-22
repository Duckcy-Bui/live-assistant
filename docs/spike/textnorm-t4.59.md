# Rà chuẩn hoá chữ trước TTS bằng câu trả lời thật (T4.59)

- la-voice, 23/10/2026. Nguồn: 21 câu trả lời của lần A (`bench/results/t4.29-A-20261023-22.json`) và 25 câu của lần B (`bench/results/t4.29-B-20261023-22.json`).
- Chỉ sửa chữ đem đọc (`seg.say`, `server/voice/textnorm.py`). Chữ hiện trên trang (`seg.text`) giữ nguyên.
- Thứ tự gọi: SpeechStream → `for_tts` → engine. Piper còn qua từ điển phiên âm (`piper_lexicon`).
- **Chưa nghe thử:** T4.59 không cho tổng hợp giọng. Cột "ai đọc sai" là dự đoán theo cách mỗi engine xử lý chữ; riêng các dòng ghi "chắc" là lỗi nhìn thấy ngay trong chữ gửi đi.

| # | Gặp ở (lần) | Trước khi sửa (chữ gửi engine) | Sau khi sửa | Ai đọc sai |
|---|---|---|---|---|
| 1 | URL và IP:cổng: C04 (A, B) | `127.0.0.1:8765` (chỉ bỏ `http://`). Trong backtick hoặc có dấu chấm cuối thì giữ nguyên cả URL | "một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm" | Cả 3. Số có dấu chấm và dấu hai chấm dễ thành "một trăm hai mươi bảy nghìn…" hoặc bị bỏ. Piper (espeak) đọc từng ký hiệu |
| 2 | Cổng, mã HTTP: C02, C04 | `cổng 8765`, `mã 403` | "cổng tám bảy sáu năm", "mã bốn không ba" (từng chữ số) | VieNeu/Piper đọc "tám nghìn bảy trăm…", đúng chữ nhưng không tự nhiên |
| 3 | Tên tệp `.py` `.toml` `.txt`: C01, C03, C05 | `test network.py`, `config/demo.toml`, `requirements.txt` | "test network chấm pai", "config gạch chéo demo chấm tôm", "requirements chấm tếch" | VieNeu/Piper đọc "py", "toml" như âm tiết Việt hoặc bỏ dấu chấm. coral thường đọc được |
| 4 | Đường dẫn, tên miền | `~/work/x/`, `github.com` | "thư mục nhà gạch chéo work gạch chéo x", "github chấm com" | Cả 3 dễ bỏ `/`, `~` |
| 5 | Cờ lệnh: C03 (A, B) | `pytest -v`, `python -m demo_app` | "pytest gạch v", "python gạch m demo app" | VieNeu/Piper: "-v" thành "trừ v" hoặc bị bỏ |
| 6 | Số tiền, phân cách nghìn: G01, G05, D05 | `120.000 đồng`, `120.000đ` | "một trăm hai mươi nghìn đồng" | Piper (espeak vi) dễ đọc "một trăm hai mươi chấm không không không"; "đ" đứng riêng đọc thành "đê" |
| 7 | Số nhỏ, thập phân, %, đơn vị, giờ, khoảng | `1,6–4,0%`, `1.512 MiB`, `0,11 s`, `21:15`, `18–25đ`, `22/10` | "một phẩy sáu đến bốn phẩy không phần trăm", "… mê bi bai", "… giây", "hai mươi mốt giờ mười lăm", "mười tám đến hai mươi lăm đồng", "hai mươi hai tháng mười" | Cả 3 dễ đọc ký hiệu sai: `–` thành "trừ", "s", "MiB" |
| 8 | Chữ hoa toàn bộ: N02, N03 (A, B) | `BẮN MỎ PHÓNG`, `BẢN MỞ PHÓNG` | "bắn mỏ phóng", "bản mở phóng" (hạ thường; viết tắt ASCII như API, HTTP, URL, VRAM giữ nguyên) | VieNeu/Piper có thể đánh vần như viết tắt. Chữ sai là lỗi nhìn ảnh của model, không phải lỗi TTS |
| 9 | Ngoặc kép: C04, N02, D04, G02–G04 | `"Lưu"`, `“Lưu”` | Bỏ dấu | Piper có thể đọc ra hoặc ngắt hơi sai |
| 10 | Dấu nháy giữa chữ Việt: G01 (B) | `Sổ'tay` | "Sổ tay" (giữ `don't`) | VieNeu/Piper ghép thành một âm lạ |
| 11 | Gạch dài: N02, C03 (B) | `sửa—hãy`, `PHÓNG — dữ liệu` | "sửa, hãy", "phóng, dữ liệu" | Dính chữ thành một từ lạ |
| 12 | Phím tắt: D04 (B) | `Ctrl+S`, `Cmd+S` | "Control S", "Command S" | VieNeu/Piper đánh vần "c t r l", "+" thành "cộng" |
| 13 | Câu đầu bị cắt giữa cụm từ (trần 60 ký tự, L-29b): N01 (A), previous-image, C05, D03 (B) | "trạng ‖ thái", "thư viện ‖ fastapi", "`python -m ‖ demo_app`", "tệp cấu ‖ hình", "chưa có số ‖ tiền" | Không có phẩy trong 60 ký tự thì chờ hết câu (≤120 ký tự). Câu dài hơn thì cắt ở dấu phẩy đầu tiên trong 60–120 ký tự; không có nữa mới cắt ở ranh giới từ | **Chắc:** cả 3 engine ngắt hơi giữa từ ghép. Ngoài ra còn sót backtick lẻ khi cắt trong `…` |
| 14 | Backtick lẻ sau khi cắt (B) | `` `python gạch m `` | Bỏ hết backtick còn sót | **Chắc:** engine có thể đọc ra ký hiệu |

Không đổi:
- Từ tiếng Anh (fastapi, endpoint, runtime, Reject…) và viết tắt (API, HTTP) để nguyên cho VieNeu và coral; Piper đã có từ điển phiên âm.
- Mã có chữ lẫn số (W01, test2, h264, v1.2) giữ nguyên.

Còn lại, chưa xử lý:
- `1/2 giờ` đọc thành "một tháng hai giờ", vì phân số trùng định dạng ngày. Hiếm gặp.
- Chữ lỗi từ nhìn ảnh ("BẮN MỎ PHÓNG", "dự liệu", "Phiên mầu") là việc của brain/vision.
- Câu đầu chờ hết câu (≤120 ký tự) thay vì cắt ở 60 ký tự. VieNeu vẫn ra byte đầu khoảng 0,11 s. Nếu rơi xuống shop thì câu đầu dài hơn, byte đầu chậm hơn (L-29b ban đầu cắt để shop nhanh hơn). **Cần la-lead xác nhận** thay đổi này.

Test: `server/voice/tests/test_textnorm.py` có 23 ca từ A và B, các ca số, đơn vị, đường dẫn, và một ca xác nhận chữ hiện trên trang không đổi.
