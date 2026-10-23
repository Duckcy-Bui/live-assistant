# Live Assistant: tổng hợp dự án và quy tắc (cập nhật 23/10/2026 theo L-27–L-50 và các thay đổi trong ngày)

Muốn sửa mục nào, chủ dự án chỉ cần nói mã mục, ví dụ "sửa R5…" hay "bỏ Q4". Chi tiết nằm trong `PLAN.md` (kế hoạch kỹ thuật), `TEAM-PLAN.md` (team) và [các quyết định](docs/decisions.md). Mục tiêu đã duyệt chưa phải kết quả nghiệm thu; tiến độ ở mục D.

## A. Dự án
| Mã | Nội dung |
|---|---|
| A1 | Trợ lý **giọng nói tiếng Việt, nói chuyện liên tục**. Phiên chạy tới khi bấm **Dừng phiên**; lệnh nói “dừng phiên”/“kết thúc phiên” chỉ dùng khi đã bật nhận lệnh. Hiện nhóm lệnh điều khiển bằng giọng đang tắt qua G2. Tạm dừng nghe/nhìn không kết thúc phiên (L-34/L-41) |
| A2 | **Nhìn cửa sổ hoặc màn hình đang chia sẻ, thấy cả con trỏ chuột**, vừa hỏi vừa hướng dẫn |
| A3 | Dùng cho **mọi việc**. Mỗi việc có hồ sơ bối cảnh riêng: Code, Nghiên cứu NestWidget, Viết tài liệu, Chung |
| A4 | **Chỉ xem và hướng dẫn**, không tự bấm hay tự gõ hộ |
| A5 | Thư mục `~/work/live-assistant/`. Kế hoạch: `PLAN.md`. Team: `TEAM-PLAN.md`. Tổng hợp: file này |

## B. Kỹ thuật
| Mã | Nội dung |
|---|---|
| B1 | Ghép 3 khâu: nghe → nghĩ → đọc. Gemini Live là chế độ phụ, làm ở GĐ5 |
| B2 | **Tai:** `faster-whisper large-v3-turbo` chạy trên RTX 3050 của máy. Miễn phí, giọng nói không rời khỏi máy |
| B3 | **Não:** mặc định **Haiku 5.5**, tắt suy luận nền của model; lượt “nghĩ kỹ” dùng **Haiku 4.5**. Chủ dự án đổi model lượt thường trong **Cài đặt**. Sonnet qua shop chưa dùng được ở lần thử hiện có; không dùng Gemini làm model trả lời (L-48–L-50) |
| B4 | **Miệng:** VieNeu chạy trong máy, giọng chính **Ngọc Huyền**. Dự phòng: `gpt-4o-mini-tts` của shop nếu key dùng được → Piper trong máy; không còn Gemini TTS. Key nhóm Max có thể không dùng được giọng shop. Khi đã gửi yêu cầu đọc lên shop, chữ vẫn ra ngoài dù giọng trong máy thắng sau đó (L-37/L-49) |
| B5 | Giao diện là trang web mở trong Firefox, nói chuyện với máy chủ Python chạy ở `127.0.0.1` |
| B6 | Trang chỉ gửi hình lên máy chủ khi màn hình đổi. Mỗi lượt hỏi, model nhận tối đa **một hình mới nhất còn hợp lệ trong RAM**; so với màn hình trước dựa vào lời đã mô tả. Giữ prompt ngắn, tóm tắt lịch sử chữ vì shop không giảm giá cache (L-13/L-33) |
| B7 | Dùng **một key riêng của Live Assistant**, nhóm **Claude Code Max**, tại `~/.config/shopaikey/live-assistant.key` (quyền 600) cho các model; chưa cần tệp key thứ hai. Không dùng key cũ chung với AB Slides. Cấu hình chỉ ghi đường dẫn, không chứa key (L-42/L-43/L-49) |
| B8 | **Chờ im lặng khoảng 5 giây mới chốt lượt**; nói tiếp thì bỏ bản cũ, tiền đã dùng vẫn tính. Gửi ngay bằng “xong”/“hết” cuối câu, nút **Gửi ngay**, hoặc Enter/Space khi không ở ô/nút nhận phím riêng. Tối đa bốn bản soạn nền/**40đ mỗi lượt**. Thiếu quỹ nền thì hoãn giọng đọc/yêu cầu dự phòng tới lúc chốt; sau chốt vẫn phải qua trần ngày (L-17/L-22/L-27/L-46) |
| B9 | Nhận cả “nghĩ kỹ” và “nghĩ kĩ”, báo đúng model thực tế. Bản hiện tại giới hạn câu trả lời **240 token** (T4.103). Mục tiêu GĐ3 từ lúc chốt lượt: thường **≤3,5 giây**, nghĩ kỹ **≤10 giây**; chưa phải số đo đã đạt. GĐ2 lượt thường vẫn **≤6 giây** (L-19/L-21/L-28/L-50) |

**Nhật ký trong máy:** `data/logs/turns-<ngày>.jsonl` ghi mốc, model và tiền từng lượt cho QA; không có chữ hội thoại/ảnh. `health-<ngày>.jsonl` cùng thư mục ghi bật/tắt, nối lại, lỗi và nhịp kiểm sức khỏe; cả hai chỉ ghi nối tiếp, quyền 0600 (T5.50/T5.56/T5.61). Log sức khỏe hỗ trợ đối chiếu gián đoạn, không tự biết ai đã cứu bằng tay; thời gian phiên bật **không phải** phút dùng thật. Xem [cách ghi và tổng hợp](server/app/README.md).

## C. Chi phí
| Mã | Nội dung |
|---|---|
| C1 | Mục tiêu khi dùng thật: khoảng 3.500đ/giờ nếu nói vừa phải; **≤7.000đ/giờ** khi nói liên tục. Ước tính tháng 150–450 nghìn chưa được nghiệm thu. VieNeu/Piper 0đ tiền API giọng; model và giọng shop vẫn tính tiền |
| C2 | Giá tùy **model và nhóm key**; Haiku 5.5 tính nhóm Max, Haiku 4.5 theo giá nhóm Claude Code (L-50/T4.96). 8–70đ/lượt có ảnh chỉ là ước tính ban đầu. Sau mỗi lượt có tiền theo model/giọng, credit và đồng; **1 credit = 3.250đ** theo cấu hình. Ước tính chưa phải hóa đơn đã khớp shop (L-35) |
| C3 | Trần API phát triển **20.000đ/ngày** cho cả team; 80% cảnh báo, 100% chặn khoản trả tiền mới. API chỉ chạy khi **la-lead cấp GO riêng, có trần cho lần chạy**, mỗi lúc một lần (L-43). Sang ngày mới không tự có GO. Chạm trần thì phiên vẫn bật; câu báo cục bộ và giọng trong máy 0đ vẫn dùng được, không mở lại khoản trả tiền (L-34/L-47) |
| C4 | Gemini Live là phương án GĐ5; 18–21 nghìn/giờ là ước tính ban đầu, chưa đo. Chưa triển khai hoặc cam kết chi phí |

**L-52 — thu tiền ở nền:** đã bật T5.85. Yêu cầu chưa có phản hồi ban đầu được chờ ở nền tới mốc **30 giây từ lúc gửi** để lấy số liệu tiền; tối đa **4 yêu cầu cùng lúc**, giữ chỗ **≤40đ/yêu cầu, ≤160đ mỗi phiên**, vẫn tính trong trần ngày. Hạn chờ trả lời phía người dùng vẫn **8 giây**; khi nhóm yêu cầu nền đầy, lượt hỏi có thể chậm thêm **≤1 giây**. Chưa có số tiền cuối vẫn giữ là chưa xác định, không ghi 0đ.

**Tiền trên key dùng chung tối 22/10:** theo L-36 lúc **22:33**, từ 18:40 ghi nhận khoảng **17.450đ**, tương đương **87%** trần 20.000đ. Chưa tách được tiền riêng của Live Assistant hoặc chốt cuối ngày. Không cộng lại các khoản dưới đây vào tổng này.

| Sự cố | Đã biết và còn chưa rõ |
|---|---|
| L-31 — hủy giọng Gemini | Hủy sau byte đầu bị tính **1.911đ và 3.822đ/lần**. Cả thí nghiệm tốn 5.799đ, ngoài đồng hồ ứng dụng. Đã bỏ Gemini TTS |
| L-36 — chênh tiền T4.29 | Shop tăng **6.840,52đ**, ứng dụng chỉ ghi **456,37đ**; lệch **93,33%**. **L-42 xác nhận AB Slides dùng chung key và gọi Gemini lúc 22:25; phần lớn khoản tăng này không phải của Live Assistant. Giả thuyết phí hủy Sonnet gần như chắc sai.** Chưa tách toàn bộ khoản tiền cũ |

Theo L-42, chủ dự án xác nhận các request `gemini-2.5-flash` lúc 22:25 là của **AB Slides**. Không quy toàn bộ số tăng trên key chung thành tiền Live Assistant. Từ L-43 dùng key riêng để đối soát; vẫn đọc nốt yêu cầu đã gửi để ghi tiền, không hủy giữa chừng.

Nguồn: [L-31/L-36/L-42/L-43](docs/decisions.md) và [đối soát T4.29](bench/results/T4.29-REPORT.md). Bỏ một câu trả lời không có nghĩa hết phát sinh tiền: yêu cầu model đã gửi được đọc nốt ở nền để ghi chi phí, kết quả cũ không phát lại. Thiếu số thì giữ “chưa xác định”, không ghi 0đ.

## D. Lộ trình (khởi động 22/10; lịch còn phụ thuộc kết quả đo)
| Mã | Giai đoạn | Dự kiến | Chủ dự án làm gì |
|---|---|---|---|
| D0 | Ngày 0: repo, watchdog, team tự trở lại sau khi bật máy | Đã thử reboot, phát hiện lỗi và sửa; **chưa chốt bài thử lại tự trở lại đầy đủ** (T4.90/T4.90b) | Chọn giờ thử lại theo lịch la-lead |
| D1 | GĐ0: thử từng linh kiện nghe/nghĩ/đọc | Đã có tự test; còn kiểm thiết bị thật | Nghe thử giọng, kiểm loa/micro |
| D2 | GĐ1: thiết kế chi tiết | **Đã duyệt 22/10** (L-17..L-21) | Xong |
| D3 | GĐ2: **đã tự test; buổi giọng thật bắt đầu 23/10, chưa nghiệm thu xong** | WER đầu **16,09%**, chưa đạt ≤10%; chờ đo lại và đủ số hỏi đáp/độ trễ/tiền | Tham gia phần còn lại theo lịch lead; không tự mở thêm lượt đo |
| D4 | GĐ3: thường ≤3,5 giây; nghĩ kỹ ≤10 giây; nói chen dừng ≤0,5 giây; ≤7.000đ/giờ | Sau khi GĐ2 đạt; **chưa đo đủ trên giọng/thiết bị thật** | Nghiệm thu khi đủ bằng chứng; nhớ/quan sát đã duyệt, vẫn tắt qua G2 |
| D5 | GĐ4: dùng thật **ba ngày làm việc liền**, mỗi ngày ≥60 phút/≥30 lượt, không phải khởi động lại tay | Sau khi GĐ3 đạt; **chưa có đợt ba ngày đạt** | Ghi nhật ký, chốt cách tính Q1–Q5 GĐ4 rồi dùng thử và nhận bàn giao |
| D6 | GĐ5 (tuỳ chọn): Gemini Live | sau đó | Quyết định có làm không |

GĐ2 còn phải chốt WER đo lại đủ 30 câu, tiền lệch ≤10%, độ đúng, loa/micro, chia sẻ cửa sổ và con trỏ. Độ trễ L-21 = thời điểm phát tiếng − lúc chốt lượt + thời gian đi-về loa/micro; số ước tính phải ghi rõ, thiếu hiệu chỉnh không thay bằng 0. Byte âm đầu từ thử tự động chưa chứng minh nghe được ở loa theo L-21. Soak dùng model trả lời giả không thay buổi nghiệm thu; lần chạy dài lỗi thì phải sửa và đo lại. [Chi tiết điều kiện mời G2](docs/spec/g2-go-no-go.md).

## Các việc vừa được duyệt

- **L-38 — tự quan sát, Q1–Q4:** duyệt ngưỡng và bộ ca như [observe-mode.md mục 8](docs/spec/observe-mode.md). Quỹ 400đ/giờ, tối đa 12 lần xem/6 lần nói mỗi 60 phút; không chen khi đang nói.
- **L-39 — nhớ qua buổi, Q5–Q8:** duyệt như [memory.md mục 8](docs/spec/memory.md). Nhớ riêng từng hồ sơ; chỉ lưu sau xem/xác nhận, giữ 30 ngày/tối đa 20 bản, không lưu ảnh/âm thanh. Quỹ 200đ/giờ. Hai quỹ đều nằm trong trần 7.000đ/giờ, không cộng thêm.
- **L-40 — đã chọn (b):** khi phiên bật chỉ chặn tự ngủ; màn hình vẫn có thể tự khóa. Dừng phiên thì bỏ chặn. Không chặn thao tác ngủ/khóa thủ công.
- **L-41 — cách mở:** chỉ mở sẵn tự quan sát/nhớ **sau buổi nghiệm thu GĐ2**. Cả hai vẫn **tắt mặc định**; chủ dự án chủ động bật bằng nút của phiên/hồ sơ hoặc trang Cài đặt theo chức năng đã có. Đã duyệt không có nghĩa đã đo đạt.

## Việc đang chờ chủ dự án

La-lead gom câu hỏi và hẹn phần còn lại của G2. Key riêng/nhóm Max đã có, nguyên nhân request AB Slides đã xác nhận; không hỏi lại các việc này. API chỉ chạy theo GO/trần riêng của la-lead (L-43).

| Việc | Cần chốt |
|---|---|
| **Hoàn tất G2** | Đọc lại đủ bộ WER theo quy tắc đã chốt, kiểm mức thu 50% trước đọc; hỏi đáp và xác nhận độ trễ/tiền/chia sẻ/con trỏ. Không thay kết quả giọng thật bằng tự test |
| **Giờ thử lại reboot** | Hẹn giờ để kiểm team tự trở lại đầy đủ sau các bản sửa; lead chuẩn bị/xác nhận trước |
| **Cách tính ba ngày GĐ4** | Chọn lịch ngày, reboot, tải lại để cứu, cập nhật và mức lỗi tự hồi phục theo [bản hỏi Q1–Q5](status/owner-questions-g4.md). Đây là đề xuất **chưa duyệt**, không sửa ngưỡng cũ trước khi có câu trả lời |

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

**Cập nhật 23/10 16:06:** la-lead, la-voice và la-frontend đã về **Claude Code**, lead ở **w1:pH**. `kiro-cli` (`claude-opus-5.5`, effort max) là phương án khi Claude hết quota. Trước khi chuyển, ghi handoff đầy đủ: việc đang làm, hash, phần chưa xong, bước tiếp và lệnh kiểm. Khi quay lại, **resume đúng phiên Claude cũ**, đọc handoff/commit mới và kiểm có output mới. Vai trò, cặp dự phòng và giới hạn công việc giữ nguyên.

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

**Nhắc tạm khi chuyển công cụ:** `la-lead-nhac` gọi `ops/lead-remind.sh` để thay lớp nhắc trong phiên khi cần. Đây là timer tạm, không phải cơ chế cố định hoặc dịch vụ sống qua reboot; watchdog vẫn là lớp chính. Lịch kiểm team mỗi 10 phút và các quy tắc Q1–Q7 giữ nguyên.

## S. An toàn
| Mã | Quy tắc |
|---|---|
| S1 | Key không bao giờ được in ra, ghi vào log hay commit |
| S2 | Máy chủ chỉ chạy ở `127.0.0.1` |
| S3 | Mặc định **không lưu khung hình màn hình**. Có nút tạm dừng nhìn và tạm dừng nghe |
| S4 | Test chỉ dùng ảnh mẫu trong `tests/fixtures/`, không dùng ảnh màn hình cá nhân. Không gửi key hay dữ liệu cá nhân cho agy |
| S5 | Không xoá file của người khác. Không đụng các pane riêng của chủ dự án (w1:pF, w1:pG, w1:pK, w1:p1G) và workspace w2 (team Startup) |
