# Live Assistant: tổng hợp dự án và quy tắc (bản chốt 22/10/2026)

Muốn sửa mục nào, chủ dự án chỉ cần nói mã mục, ví dụ "sửa R5…" hay "bỏ Q4". Chi tiết nằm trong `PLAN.md` (kế hoạch kỹ thuật) và `TEAM-PLAN.md` (team).

## A. Dự án
| Mã | Nội dung |
|---|---|
| A1 | Trợ lý **giọng nói tiếng Việt, nói chuyện liên tục**: micro luôn mở, nói chen ngang được |
| A2 | **Nhìn cửa sổ hoặc màn hình đang chia sẻ, thấy cả con trỏ chuột**, vừa hỏi vừa hướng dẫn |
| A3 | Dùng cho **mọi việc**. Mỗi việc có hồ sơ bối cảnh riêng: Code, Nghiên cứu NestWidget, Viết tài liệu, Chung |
| A4 | **Chỉ xem và hướng dẫn**, không tự bấm hay tự gõ hộ |
| A5 | Thư mục `~/work/live-assistant/`. Kế hoạch: `PLAN.md`. Team: `TEAM-PLAN.md`. Tổng hợp: file này |

## B. Kỹ thuật
| Mã | Nội dung |
|---|---|
| B1 | Ghép 3 khâu: nghe → nghĩ → đọc. Gemini Live là chế độ phụ, làm ở GĐ5 |
| B2 | **Tai:** `faster-whisper large-v3-turbo` chạy trên RTX 3050 của máy. Miễn phí, giọng nói không rời khỏi máy |
| B3 | **Não:** Claude Sonnet 5.5 qua ShopAIKey cho lượt nặng. Lượt nhẹ dùng model nhẹ (Haiku hoặc Gemini flash-lite). Đổi model trong file cấu hình |
| B4 | **Miệng:** TTS tiếng Việt qua shop (`gpt-4o-mini-tts`, `tts-1` hoặc Gemini TTS). Nghe thử rồi mới chọn |
| B5 | Giao diện là trang web mở trong Firefox, nói chuyện với máy chủ Python chạy ở `127.0.0.1` |
| B6 | Chỉ gửi **1 khung hình mới nhất**, và chỉ khi màn hình đổi. System prompt ngắn, lịch sử được tóm tắt. Lý do: cache không ăn khi gọi qua shop |
| B7 | Key nằm ở `~/.config/shopaikey/key` (quyền 600). Key gọi được 182 model, trong đó có Claude. Cổng kiểu Anthropic: `https://api.shopaikey.com`, đường dẫn `/v1/messages`, xác thực bằng `Authorization: Bearer` |

| B8 | **Chờ im lặng khoảng 5 giây mới chốt lượt** (L-17). Trong lúc chờ, app soạn sẵn câu trả lời ở nền. Muốn gửi ngay thì nói "xong"/"hết" hoặc bấm Enter/Space |
| B9 | Lượt thường dùng Haiku 4.5; lệnh "nghĩ kỹ" dùng Sonnet 5.5 (≤10 s); hedge cùng họ Claude (L-11, L-19) |

## C. Chi phí
| Mã | Nội dung |
|---|---|
| C1 | Khi dùng thật: khoảng 3.500đ/giờ nếu nói vừa phải, khoảng 7.000đ/giờ nếu nói liên tục. Dùng 2–3 giờ mỗi ngày thì khoảng 150–450 nghìn/tháng |
| C2 | Shop tính nhóm Claude bằng khoảng **0,5 lần** giá niêm yết. Một lượt có ảnh tốn khoảng 8–70đ |
| C3 | Trần tiền API khi dev: **20.000đ/ngày**. Đến 80% thì báo chủ dự án. Đến 100% thì dừng gọi API thật |
| C4 | Gemini Live (nếu làm): khoảng 18–21 nghìn/giờ, phải có thẻ quốc tế |

## D. Lộ trình (khởi động 22/10, dự kiến xong khoảng 01/11)
| Mã | Giai đoạn | Dự kiến | Chủ dự án làm gì |
|---|---|---|---|
| D0 | Ngày 0: dựng repo, watchdog, tự chạy lại sau khi bật máy, thử khởi động lại một lần | tối 22/10 | Không cần làm gì |
| D1 | GĐ0: thử từng linh kiện (Whisper, TTS, VAD, tiếng vọng) | sáng 23/10 | Nghe thử, chọn giọng |
| D2 | GĐ1: thiết kế chi tiết | **Đã duyệt 22/10** (L-17..L-21) | Xong |
| D3 | GĐ2: MVP. Từ lúc nói xong đến lúc nghe được câu đầu tiên ≤6 s | 24–25/10 | **Nghiệm thu** |
| D4 | GĐ3: cảm giác liên tục. Câu đầu ≤3,5 s (lượt nhẹ) và ≤5 s (lượt nặng), nói chen thì dừng trong ≤0,5 s, ≤7.000đ/giờ | 26–27/10 | **Nghiệm thu** |
| D5 | GĐ4: dùng hằng ngày, có 3 ngày dùng thử | 28/10 – khoảng 01/11 | **Nghiệm thu, nhận bàn giao** |
| D6 | GĐ5 (tuỳ chọn): Gemini Live | sau đó | Quyết định có làm không |

## E. Team 7 agent (workspace herdr "live-assistant", mỗi agent một pane)
| Mã | Agent | Việc | Công cụ / model | Dự phòng |
|---|---|---|---|---|
| E1 | la-lead | Điều phối, review, gộp code, báo cáo chủ dự án | Claude Code, Opus 5.5, high. Đây là phiên Claude đang nói chuyện với chủ dự án (pane w1:pH) | la-po |
| E2 | la-po | Yêu cầu, tiêu chí nghiệm thu, câu chữ, prompt | Codex `gpt-6.1-sol`, high | la-lead |
| E3 | la-voice | Tai và miệng | Claude Code `claude-opus-5-5`, high | la-brain |
| E4 | la-brain | Não, chi phí, trí nhớ | Codex `gpt-6-astra`, high | la-voice |
| E5 | la-frontend | Trang Firefox, chia sẻ màn hình | Claude Code `claude-opus-5-5`, high | la-qa |
| E6 | la-qa | Test, đo đạc, bảo mật | Codex `gpt-6.1-sol`, high (max khi rà bảo mật) | la-frontend |
| E7 | la-verify | Kiểm thử trên trình duyệt, review chéo, Gemini Live | agy (pane w1:pN), vào làm từ GĐ2 | la-qa |

## R. Quy tắc làm việc
| Mã | Quy tắc |
|---|---|
| R1 | Gọn và nhanh. **D-26 và các thủ tục của NestWidget không áp dụng** |
| R2 | Chủ dự án chỉ duyệt 4 thứ: thiết kế, trần tiền, những gì gửi dữ liệu ra ngoài máy, nghiệm thu từng giai đoạn |
| R3 | "Xong" phải có bằng chứng: test pass, số đo, ảnh hoặc log |
| R4 | Chốt giao diện giữa các module trước, rồi mới làm song song. Mỗi agent chỉ sửa thư mục mình sở hữu |
| R5 | Mỗi agent làm trên nhánh `la-<vai trò>`. Chỉ la-lead gộp vào `main`. **Không push lên remote** khi chưa được chủ dự án cho phép |
| R6 | Giao việc qua `TASKS.md`. Trạng thái ghi ở `status/<agent>.md`. Bàn giao ghi ở `handoff/<agent>.md`, cập nhật ít nhất mỗi 15 phút. Commit phần đang làm dở ít nhất mỗi 30 phút |
| R7 | Chỉ la-lead hỏi chủ dự án, và gom nhiều câu hỏi vào một lần |
| R8 | Giờ trong báo cáo lấy từ lệnh `date`, không ước lượng |
| R9 | **Làm liên tục tới khi xong GĐ4.** Chỉ dừng khi chủ dự án bảo, khi chạm trần tiền, hoặc khi có sự cố an toàn |

## Q. Giám sát và quota
| Mã | Quy tắc |
|---|---|
| Q1 | la-lead **kiểm tra team mỗi 10 phút**: giao việc cho agent đang rảnh, gỡ chặn, xử lý agent treo quá 20 phút |
| Q2 | Có 2 lớp kiểm tra: cron trong phiên la-lead, và watchdog systemd (`ops/watchdog.sh`, chạy mỗi 10 phút). Watchdog đánh thức la-lead, hoặc đánh thức la-po khi la-lead hết quota |
| Q3 | Agent hết quota thì ghi giờ reset vào `status/quota.md`. Agent dự phòng đọc `handoff/` rồi làm tiếp trên nhánh của agent đó |
| Q4 | Cả hai agent trong một cặp cùng hết quota thì việc của cặp đó chờ, la-lead dồn việc khác sang agent còn quota |
| Q5 | Khi la-po làm lead tạm thời: chỉ điều phối, **không gộp code, không duyệt thiết kế** |
| Q6 | 2 phút sau giờ reset quota thì đánh thức agent gốc để nó nhận lại việc. Chỉ tính là đã chạy lại khi thấy output mới thật |
| Q7 | Bật máy lại: `la-team.service` tự mở lại các pane, resume đúng phiên cũ kèm model và effort, rồi bật lại watchdog |

## S. An toàn
| Mã | Quy tắc |
|---|---|
| S1 | Key không bao giờ được in ra, ghi vào log hay commit |
| S2 | Máy chủ chỉ chạy ở `127.0.0.1` |
| S3 | Mặc định **không lưu khung hình màn hình**. Có nút tạm dừng nhìn và tạm dừng nghe |
| S4 | Test chỉ dùng ảnh mẫu trong `tests/fixtures/`, không dùng ảnh màn hình cá nhân. Không gửi key hay dữ liệu cá nhân cho agy |
| S5 | Không xoá file của người khác. Không đụng các pane riêng của chủ dự án (w1:pF, w1:pG, w1:pK, w1:p1G) và workspace w2 (team Startup) |
