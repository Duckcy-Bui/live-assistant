# Bảng việc

Trạng thái: `todo` / `doing` / `blocked` / `review` / `done`. Giờ ghi lấy từ lệnh `date`.

## Ngày 0: dựng nền (22/10)
| ID | Việc | Người làm | Xong khi | Trạng thái |
|---|---|---|---|---|
| T0.1 | Repo git, thư mục, worktree từng agent, sinh agent vào các pane herdr | la-lead | 5 agent chạy trong workspace `live-assistant`, mỗi agent một worktree | doing |
| T0.2 | Viết `ops/watchdog.sh` cùng mẫu nhận biết hết quota, và systemd user timer chạy mỗi 10 phút (Q1–Q6) | la-qa | Chạy thử, trong `ops/watchdog.log` có dòng phân loại đủ 7 agent (đang chạy / rảnh / bị chặn / hết quota / treo). Gửi la-lead review trước khi bật timer | done (c749ebe; lead review 36 test + systemd observe, timer đã bật) |
| T0.2b | Bổ sung quota Claude weekly/opus/session, Asia/Saigon, reset tương đối Codex + test | la-qa | Commit parser/test, la-lead review/gộp vào code timer cây chính | review (dd82422; 76 test pass) |
| T0.3 | Viết `ops/team-up.sh`, `ops/team.toml`, `ops/sessions.json` và `la-team.service`, để bật máy lại thì team tự chạy (Q7) | la-brain (xong T1.3 rồi mới làm) | Đọc được `team.toml`, resume đúng phiên kèm model và effort, tự xử lý hộp thoại tin cậy. la-lead thử khởi động lại máy một lần | review (la-brain; 12 test giả; chờ lead review/reboot) |
| T0.3b | team-up: (1) chờ herdr server và herdr khôi phục pane xong rồi mới hành động (poll `herdr status`/`agent list` tối đa 20 phút, danh sách ổn định 2 lần liên tiếp); (2) nếu herdr chưa chạy thì `notify-send` nhắc chủ dự án mở terminal herdr; (3) ghi log BLOCKED rõ ràng; (4) test cho các nhánh này. la-lead đã tạo `ops/herdr.env` | la-brain (sau T2.2) | herdr chưa chạy thì không lỗi ngay; có test; la-lead review rồi mới bật `la-team.service`; bài thử khởi động lại máy cần chủ dự án đồng ý giờ | doing |

## GĐ0: thử từng linh kiện (sáng 23/10)
| ID | Việc | Người làm | Xong khi | Trạng thái |
|---|---|---|---|---|
| T1.1 | Tạo `.venv`, cài faster-whisper + CUDA, đo trên RTX 3050. Thử VAD Silero. Đo tiếng vọng khi dùng loa và khi dùng tai nghe Bluetooth | la-voice | Báo cáo `docs/spike/voice.md`: tốc độ nhận dạng câu 5 s (mục tiêu ≤1 s), VRAM dùng, độ đúng với tiếng Việt có lẫn từ kỹ thuật tiếng Anh (mẫu do TTS tạo, sau đó thêm mẫu thật của chủ dự án) | review (thiếu đo tiếng vọng + mẫu giọng thật, cần chủ dự án) |
| T1.2 | Thử các TTS tiếng Việt mà key gọi được. Mỗi giọng xuất một file mẫu để chủ dự án nghe | la-voice | Các file trong `tests/fixtures/tts/`, kèm bảng độ trễ ra tiếng và chi phí. Tổng chi phí thử ≤2.000đ | review (chờ chủ dự án nghe, chọn giọng) |
| T1.3 | Viết khung adapter nhà cung cấp (kiểu Anthropic qua shop, kiểu OpenAI cho Gemini): streaming, đọc `usage`, quy đổi ra credit và VND, công cụ đo độ trễ | la-brain | Có `server/brain/providers.py` và bench. Đo lại Sonnet 5.5, Haiku 4.5, Gemini flash-lite có ảnh. Cách tính chi phí khớp trang usage của shop (hệ số 0,5) | done (609d41e, la-lead đã review 22/10) |
| T1.4 | Làm prototype trang Firefox: getDisplayMedia (cửa sổ + con trỏ), lấy khung hình khi màn hình đổi, micro bằng AudioWorklet ra PCM 16 kHz, phục vụ tĩnh ở 127.0.0.1 | la-frontend | Trang chạy được, có hướng dẫn mở thử, ghi số khung hình mỗi phút và kích thước JPEG. Kết quả ở `docs/spike/frontend.md` | done phần agent (`032c8f6`); thử màn hình thật gộp vào nghiệm thu GĐ2 (L-06) |
| T1.5 | Viết tiêu chí nghiệm thu GĐ2–4, bản nháp hồ sơ việc v1 (Code, Nghiên cứu NestWidget, Viết tài liệu, Chung), câu chữ tiếng Việt cho giao diện | la-po | `docs/spec/acceptance.md`, `profiles/*.md`, `docs/spec/ui-copy.md` | done (ee827a5, la-lead đã review 22/10) |
| T1.6 | Dựng khung test (pytest), cấu trúc `bench/`, quy ước số đo | la-qa | `pytest` chạy xanh với test mẫu. `bench/README.md` | done (01dca56; lead review 36 test toàn bộ khung) |

## GĐ1: thiết kế (23/10), la-lead gộp từ kết quả GĐ0
| ID | Việc | Người làm | Trạng thái |
|---|---|---|---|
| T2.1 | Interface module voice | la-voice | done-nháp (fe321df, e759ce7) |
| T2.2 | Interface module brain | la-brain | done (c4cedd2, gộp 39aaa9b) |
| T2.3 | Giao thức WebSocket | la-frontend | done-nháp (df90354, la-voice đã đối chiếu e759ce7) |
| T2.7 | Tầng `/ws` phía máy chủ ở `server/app/` (quyết định L-02) | la-frontend | doing: khung + voice/brain giả xong (`8701535`, 35 test); chờ contract brain để nối module thật |
| T2.4 | Prompt hồ sơ v1 | la-po | done (dbfe4fa, la-lead đã review và gộp) |
| T2.4b | Đổi từ vựng sản phẩm NestWidget, soạn bản trình duyệt GĐ1 một trang | la-po | done (a7a4e61, la-lead đã review và gộp) |
| T2.4c | Rút gợi ý Whisper NestWidget còn bốn tên, chờ WER giọng thật | la-po | review (34f250d; giữ ba hồ sơ khác và bộ lời chuẩn) |
| T2.5 | Kế hoạch test | la-qa | done (32fab7a, gộp 68c9fdd) |
| T2.6 | Gộp thành `docs/architecture.md` và đưa chủ dự án **duyệt** | la-lead | review: docs/architecture.md đã gửi chủ dự án duyệt |

## GĐ3 chuẩn bị
| ID | Việc | Người làm | Trạng thái |
|---|---|---|---|
| T3.1 | Danh sách lệnh nói (`docs/spec/voice-commands.md`) | la-po | done (985add6) |
