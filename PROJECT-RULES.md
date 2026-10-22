# Live Assistant: tổng hợp dự án và quy tắc (cập nhật 23/10/2026 theo L-27–L-41)

Muốn sửa mục nào, chủ dự án chỉ cần nói mã mục, ví dụ "sửa R5…" hay "bỏ Q4". Chi tiết nằm trong `PLAN.md` (kế hoạch kỹ thuật), `TEAM-PLAN.md` (team) và [các quyết định](docs/decisions.md). Mục tiêu đã duyệt chưa phải kết quả nghiệm thu; tiến độ ở mục D.

## A. Dự án
| Mã | Nội dung |
|---|---|
| A1 | Trợ lý **giọng nói tiếng Việt, nói chuyện liên tục**. Phiên chạy tới khi bấm **Dừng phiên** hoặc nói “dừng phiên”/“kết thúc phiên”. Có nút tạm dừng nghe/nhìn; nói chen cần đo theo thiết bị (L-34) |
| A2 | **Nhìn cửa sổ hoặc màn hình đang chia sẻ, thấy cả con trỏ chuột**, vừa hỏi vừa hướng dẫn |
| A3 | Dùng cho **mọi việc**. Mỗi việc có hồ sơ bối cảnh riêng: Code, Nghiên cứu NestWidget, Viết tài liệu, Chung |
| A4 | **Chỉ xem và hướng dẫn**, không tự bấm hay tự gõ hộ |
| A5 | Thư mục `~/work/live-assistant/`. Kế hoạch: `PLAN.md`. Team: `TEAM-PLAN.md`. Tổng hợp: file này |

## B. Kỹ thuật
| Mã | Nội dung |
|---|---|
| B1 | Ghép 3 khâu: nghe → nghĩ → đọc. Gemini Live là chế độ phụ, làm ở GĐ5 |
| B2 | **Tai:** `faster-whisper large-v3-turbo` chạy trên RTX 3050 của máy. Miễn phí, giọng nói không rời khỏi máy |
| B3 | **Não:** Haiku 4.5 qua ShopAIKey. **Sonnet tạm tắt theo L-36**, kể cả khi nói “nghĩ kỹ”. Không dùng Gemini làm model trả lời |
| B4 | **Miệng:** VieNeu chạy trong máy, giọng chính **Ngọc Huyền**. Dự phòng: `gpt-4o-mini-tts` của shop → Piper trong máy; không còn Gemini TTS (L-37). Khi gọi shop dự phòng, chữ câu trả lời vẫn ra ngoài, kể cả giọng trong máy thắng sau đó |
| B5 | Giao diện là trang web mở trong Firefox, nói chuyện với máy chủ Python chạy ở `127.0.0.1` |
| B6 | Trang chỉ gửi hình lên máy chủ khi màn hình đổi. Mỗi lượt hỏi, model nhận tối đa **một hình mới nhất còn hợp lệ trong RAM**; so với màn hình trước dựa vào lời đã mô tả. Giữ prompt ngắn, tóm tắt lịch sử chữ vì shop không giảm giá cache (L-13/L-33) |
| B7 | Key nằm ở `~/.config/shopaikey/live-assistant.key` (quyền 600), là key riêng của Live Assistant từ L-43. Key cũ `~/.config/shopaikey/key` dùng chung với AB Slides nên không dùng (L-42). Key gọi được 182 model, trong đó có Claude. Cổng kiểu Anthropic: `https://api.shopaikey.com`, đường dẫn `/v1/messages`, xác thực bằng `Authorization: Bearer` |
| B8 | **Chờ im lặng khoảng 5 giây mới chốt lượt**. Trong lúc chờ có thể soạn sẵn; nói tiếp thì bỏ bản cũ, tiền đã dùng vẫn tính. Gửi ngay bằng “xong”/“hết” ở cuối câu hoặc Enter/Space ở vùng điều khiển. Trần soạn nền **40đ/lượt**, tối đa bốn bản; thiếu tiền đọc thì hoãn tới lúc chốt, không bỏ câu (L-17/L-22/L-27) |
| B9 | Nhận cả “nghĩ kỹ” và “nghĩ kĩ”. Hiện **vẫn dùng Haiku**, phải báo đúng model. Mục tiêu từ lúc chốt lượt: thường ≤3,5 giây, nghĩ kỹ ≤10 giây ở GĐ3; chưa phải số đo đã đạt (L-19/L-21/L-28/L-36) |

## C. Chi phí
| Mã | Nội dung |
|---|---|
| C1 | Mục tiêu khi dùng thật: khoảng 3.500đ/giờ nếu nói vừa phải; **≤7.000đ/giờ** khi nói liên tục. Ước tính tháng 150–450 nghìn chưa được nghiệm thu. VieNeu/Piper 0đ tiền API giọng; model và giọng shop vẫn tính tiền |
| C2 | Giá Claude khoảng **0,5 lần** giá niêm yết; 8–70đ/lượt có ảnh chỉ là ước tính ban đầu. Sau mỗi lượt có tiền theo model/giọng, credit và đồng; **1 credit = 3.250đ** theo cấu hình. Số “ước tính” chưa phải hóa đơn đã khớp shop (L-35) |
| C3 | Trần API phát triển **20.000đ/ngày** cho cả team; 80% cảnh báo, 100% dừng gọi thật. **L-36 đang dừng mọi API thật**, kể cả một lần thử; chỉ la-lead mở lại. Sang ngày mới không tự gỡ dừng. Chạm trần thì phiên vẫn bật, không trả lời trả tiền mới (L-34) |
| C4 | Gemini Live là phương án GĐ5; 18–21 nghìn/giờ là ước tính ban đầu, chưa đo. Chưa triển khai hoặc cam kết chi phí |

**Tiền trên key dùng chung tối 22/10:** theo L-36 lúc **22:33**, từ 18:40 ghi nhận khoảng **17.450đ**, tương đương **87%** trần 20.000đ. Chưa tách được tiền riêng của Live Assistant hoặc chốt cuối ngày. Không cộng lại các khoản dưới đây vào tổng này.

| Sự cố | Đã biết và còn chưa rõ |
|---|---|
| L-31 — hủy giọng Gemini | Hủy sau byte đầu bị tính **1.911đ và 3.822đ/lần**. Cả thí nghiệm tốn 5.799đ, ngoài đồng hồ ứng dụng. Đã bỏ Gemini TTS |
| L-36 — chênh tiền T4.29 | Shop tăng **6.840,52đ**, ứng dụng chỉ ghi **456,37đ**; lệch **93,33%**. **Nghi do chương trình khác dùng chung key; nghi phí huỷ Sonnet chưa xác nhận.** Vẫn dừng API thật |

Theo ảnh usage chủ dự án do la-lead báo lại lúc 00:32 ngày 23/10, lúc 22:25 có nhiều request `gemini-2.5-flash` dùng cùng key. Live Assistant không gọi model này. Đây là dấu hiệu cần đối soát, chưa xác nhận toàn bộ 6.840đ đến từ chương trình khác.

Nguồn: [L-31/L-36](docs/decisions.md) và [đối soát T4.29](bench/results/T4.29-REPORT.md). Bỏ một câu trả lời không có nghĩa hết phát sinh tiền: yêu cầu model đã gửi được đọc nốt ở nền để ghi chi phí, kết quả cũ không phát lại. Thiếu số thì giữ “chưa xác định”, không ghi 0đ.

## D. Lộ trình (khởi động 22/10; lịch còn phụ thuộc kết quả đo)
| Mã | Giai đoạn | Dự kiến | Chủ dự án làm gì |
|---|---|---|---|
| D0 | Ngày 0: repo, watchdog, team tự trở lại sau khi bật máy | Đã chuẩn bị; **chưa thử reboot** | Chọn giờ cho phép khởi động lại máy |
| D1 | GĐ0: thử từng linh kiện nghe/nghĩ/đọc | Đã có tự test; còn kiểm thiết bị thật | Nghe thử giọng, kiểm loa/micro |
| D2 | GĐ1: thiết kế chi tiết | **Đã duyệt 22/10** (L-17..L-21) | Xong |
| D3 | GĐ2: **đã tự test, chưa nghiệm thu**. Mục tiêu nghe câu đầu ≤6 giây từ lúc chốt lượt | 24–25/10 (dự kiến); còn lỗi và thiếu số đo | Chọn giờ G2 sau khi lead xác nhận đủ điều kiện |
| D4 | GĐ3: thường ≤3,5 giây; nghĩ kỹ ≤10 giây; nói chen dừng ≤0,5 giây; ≤7.000đ/giờ | 26–27/10 (dự kiến); cần đo giọng thật và chạy dài lại | Nghiệm thu sau khi đủ bằng chứng; nhớ/quan sát đã duyệt, chưa đo |
| D5 | GĐ4: dùng hằng ngày, **3 ngày dùng thử** | 28/10–khoảng 01/11 (dự kiến), sau khi GĐ3 đạt | Ghi nhật ký dùng thử, nghiệm thu và nhận bàn giao |
| D6 | GĐ5 (tuỳ chọn): Gemini Live | sau đó | Quyết định có làm không |

GĐ2 còn phải đối soát tiền lệch ≤10%, kiểm độ đúng, giọng thật, loa/micro, chia sẻ cửa sổ và con trỏ. Byte âm đầu từ thử tự động chưa chứng minh nghe được ở loa theo L-21. Soak dùng model trả lời giả không thay buổi nghiệm thu; lần chạy dài lỗi thì phải sửa và đo lại. [Chi tiết điều kiện mời G2](docs/spec/g2-go-no-go.md).

## Các việc vừa được duyệt

- **L-38 — tự quan sát, Q1–Q4:** duyệt ngưỡng và bộ ca như [observe-mode.md mục 8](docs/spec/observe-mode.md). Quỹ 400đ/giờ, tối đa 12 lần xem/6 lần nói mỗi 60 phút; không chen khi đang nói.
- **L-39 — nhớ qua buổi, Q5–Q8:** duyệt như [memory.md mục 8](docs/spec/memory.md). Nhớ riêng từng hồ sơ; chỉ lưu sau xem/xác nhận, giữ 30 ngày/tối đa 20 bản, không lưu ảnh/âm thanh. Quỹ 200đ/giờ. Hai quỹ đều nằm trong trần 7.000đ/giờ, không cộng thêm.
- **L-40 — đã chọn (b):** khi phiên bật chỉ chặn tự ngủ; màn hình vẫn có thể tự khóa. Dừng phiên thì bỏ chặn. Không chặn thao tác ngủ/khóa thủ công.
- **L-41 — cách mở:** chỉ mở sẵn tự quan sát/nhớ **sau buổi nghiệm thu GĐ2**. Cả hai vẫn **tắt mặc định**; chủ dự án chủ động bật bằng nút của phiên/hồ sơ hoặc trang Cài đặt theo chức năng đã có. Đã duyệt không có nghĩa đã đo đạt.

## Việc đang chờ chủ dự án

La-lead gom các việc còn lại. **API thật vẫn dừng** tới khi chủ dự án xác nhận nguồn phí hoặc có key riêng và la-lead cho phép mở lại.

| Việc | Cần chốt |
|---|---|
| **Log shop tối 22/10** | Xác nhận chương trình nào dùng cùng key, nhất là log **22:20–22:31** và các request Gemini lúc 22:25. Chưa kết luận nguyên nhân hoặc tự gọi thêm để điều tra |
| **Key riêng cho Live Assistant** | Tạo key chỉ dùng cho Live Assistant để đối soát G2-03 không lẫn chương trình khác. Không gửi key vào chat/log; lead xác nhận cấu hình trước khi mở API |
| **Giờ nghiệm thu G2** | Chọn giờ sau khi lead xác nhận đủ điều kiện mời. Cần giọng thật, loa/micro, cửa sổ và con trỏ của chủ dự án |
| **Giờ thử reboot** | Chọn giờ cho phép khởi động lại máy để kiểm team tự trở lại. Lead chuẩn bị và xác nhận trước; chưa thử thì ghi chưa đo |

Q1–Q8 chính sách đã duyệt ở trên khác các mã Q1–Q7 về giám sát team ở phía dưới.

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
