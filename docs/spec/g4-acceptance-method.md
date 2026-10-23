# GĐ4: đo ba ngày dùng thật và việc phải khởi động lại tay

**T5.59 — 23/10/2026.** Tài liệu chốt cách thu và đối chiếu bằng chứng; **chưa có kết quả dùng thử ba ngày**. Các ngưỡng đã duyệt giữ theo [acceptance mục 5](acceptance.md#5-giai-đoạn-4-dùng-hằng-ngày), L-18 và S1–S5. Những cách xử lý chưa được chủ dự án quyết nằm ở mục 6, không được tự coi là đã duyệt.

Dùng cùng [nhật ký ba ngày](g4-trial-log.md). Log sức khỏe T5.56 đọc theo schema **d557703** của la-frontend, `server/app/README.md`, mục “Log sức khoẻ cho dùng nhiều ngày (T5.56, GĐ4)”; frontend xác nhận **chưa gộp main tại lúc bàn giao schema**. Trước đợt thử, QA ghi đúng bản đã gộp/cấu hình thực tế, không lấy schema dự kiến làm bằng chứng đã chạy.

## 1. Một ngày có đủ mẫu để xét

**Đã duyệt:** ba ngày **làm việc liền**, mỗi ngày **≥60 phút dùng thật, ≥30 lượt**, có việc cần nhìn màn hình. Không tính ngày chỉ mở app để đó; không cộng ba ngày rời rạc cho đủ. Lịch ngày làm việc/ngày nghỉ còn cần chủ dự án chốt ở Q1.

Một ngày có đủ mẫu khi có đủ các phần sau để đối chiếu, không chỉ có tiến trình chạy:

- Chủ dự án ghi ngày theo giờ máy, các khoảng thực sự dùng trợ lý cho công việc và loại việc chung. Trừ giờ nghỉ, để app chạy không dùng, thời gian không thể tiếp tục công việc vì sự cố. Nhiều khoảng trong ngày lấy **tổng không trùng nhau**, không cộng hai phiên dùng đồng thời thành gấp đôi phút.
- Có **ít nhất 30 lượt dùng thật** đối chiếu bằng mã phiên/lượt. Báo riêng số lượt đã hỏi, có câu trả lời, bị ngắt/bỏ/lỗi; không coi mọi `assistant_done` là câu trả lời hữu ích. Không đếm bản soạn nền, request dự phòng, tự quan sát hoặc các dòng cập nhật tiền như lượt hỏi mới.
- Có việc dùng nguồn hình thật được chọn đúng quyền. Chỉ ghi loại việc và đã dùng tính năng nhìn, **không lưu ảnh/câu nói/nội dung công việc riêng** để chứng minh thời gian.
- Có log lượt, log sức khỏe và ghi chú sự cố/can thiệp, hoặc ghi rõ phần bị thiếu. Không có log đủ tin cậy thì không tự điền “0 sự cố/0 can thiệp”. Tiền thiếu usage giữ là chưa đối soát.

**Đủ mẫu chưa đồng nghĩa ngày đạt.** Vẫn phải xét lỗi, khởi động lại tay, độ đúng/độ trễ/tiền kế thừa GĐ3 và trạng thái sau gián đoạn. Ngày thiếu phút/lượt không được bù bằng ngày khác nhiều hơn; giữ rõ ngày đó chưa đủ mẫu.

## 2. Ba nguồn bằng chứng và tên sự kiện

| Nguồn | Dùng để xác nhận | Không được suy ra |
|---|---|---|
| `data/logs/health-<YYYY-MM-DD>.jsonl` — T5.56 | Vòng đời máy chủ/phiên, kết nối, giữ máy thức, trần tiền, lỗi tầng app | Không đo phút làm việc thực tế; không tự biết người hay systemd mở máy chủ; không có mọi lỗi voice/brain |
| `data/logs/turns-<YYYY-MM-DD>.jsonl` — T5.50 | Mã phiên/lượt, model, mốc, trạng thái và tiền | Nhiều dòng cost không phải nhiều lượt; không có chữ hội thoại nên không tự chấm nội dung đúng từ log |
| Nhật ký chủ dự án + ghi nhận QA | Khoảng dùng thật, nguyên nhân gián đoạn, thao tác tay và kết quả công việc | Không thay số liệu bằng trí nhớ khi log thiếu; không sửa hoặc xóa lỗi cũ sau khi đã cứu app |

Hai log ở máy, quyền **0600**, chỉ ghi nối tiếp; không ghi chữ hội thoại hoặc ảnh. Tên tệp theo ngày giờ máy lúc ghi. QA lấy đủ tệp ngày liên quan; giữ mã phiên/lượt và phạm vi cần thiết khi tổng hợp, không chép nội dung riêng vào repo.

**Schema sức khỏe đã hỏi và được frontend xác nhận:** mọi dòng có `v=1`, `at_ms` (epoch ms giờ máy chủ), `event`, `pid`; phiên có `session_id`. Không có `run_id` hoặc `boot_id` ở bản d557703.

| `event` đúng theo T5.56 | Trường cần đọc / cách đối chiếu |
|---|---|
| `server_start` / `server_stop` | Start có `commit`, `port`; stop có `uptime_s`. Đối chiếu từng cặp và mốc start, không dùng PID đơn lẻ như định danh xuyên reboot. Không có trường nói server_start do người dùng hay systemd |
| `ws_connect` / `ws_reconnect` | Có `session_id`, `session_active`; connect có thể có `reason="resume_expired"`. Reconnect là nối lại đúng phiên cũ; connect mới không tự chứng minh là người dùng đã khởi động lại app |
| `ws_disconnect` | `reason`: client/idle/replaced/shutdown/error, `code`, `connected_s`; dùng cùng ghi nhận mạng và thao tác người dùng, không coi reason client là bằng chứng đã Ctrl+C máy chủ |
| `session_start` / `session_stop` | Start `by`: button/hotkey/hello; stop có `by` và `active_s` (gồm button/hotkey/voice/page_reload/server theo frontend). Button/hotkey là thao tác phiên, **không tự đồng nghĩa khởi động lại máy chủ**; hello có thể do trang nối tự động |
| `session_resume` / `session_expired` | Resume nối lại khi phiên vẫn bật; expired có `was_active`, `active_s`. Ghi phiên cũ/mới và trạng thái nghe/nhìn/hồ sơ/tiền, không cộng hai lần thời gian cũ |
| `inhibit_on` / `inhibit_off` | `mode`, mốc bật/tắt giữ máy thức; đối chiếu phiên và L-40. Không suy đây là log reboot hoặc chứng minh máy luôn thức |
| `budget_80` / `budget_100` | Có `session_id`; mỗi mức một lần/ngày/phiên, dựa notice brain. Dùng log lượt/ledger để chốt số tiền; vắng notice không chứng minh còn ngân sách |
| `app_error` | `where`: message/health_poll; `error` là tên lớp lỗi, có session_id nếu biết. Giữ từng lần và tác động; không có nội dung lỗi và không bao trùm mọi lỗi bên trong voice/brain |

Công cụ tổng hợp là `python -m server.app.health_report --day YYYY-MM-DD --json` (có thể lặp `--day`). Các số `server_starts`, `server_stops`, `unclean_restarts`, `still_running`, `session_active_s`, `session_list`, nối lại/lỗi/inhibit/budget chỉ là **đầu vào đối chiếu**. T5.59 không chạy công cụ hoặc đọc log phiên thật.

### Giới hạn phải xử lý trước khi tin tổng ba ngày

- **Không có heartbeat/boot_id:** thiếu server_stop rồi có start mới chỉ cho biết dừng không sạch; chưa phân biệt crash, kill, reboot hay mất điện. Nếu máy chủ chết mà chưa có start mới, `still_running=1` vẫn có thể xuất hiện. Không coi đây là bằng chứng máy chủ còn sống, 0 crash hay 0 thao tác tay.
- **Phiên qua nửa đêm:** bản d557703 có thể cắt ngày đầu tại sự kiện cuối, rồi ngày sau lấy active_s toàn phiên, làm tổng ngày bị trùng. **Không cộng thẳng báo cáo ngày** thành 60 phút/ngày hoặc tổng ba ngày. QA phải đối chiếu khoảng dùng thật đã tách theo ranh giới ngày; phần không tái dựng chắc được giữ thiếu số, không bù uptime.
- **Khoảng chết không biết chính xác:** phiên bị cắt ở sự kiện cuối của PID (`end="cut"`) có thể thiếu thời gian. Thời gian app ngừng và thời điểm mạng khả dụng trở lại cần ghi riêng; không dùng khoảng ws_disconnect→ws_reconnect thay thời gian phục hồi sau khi mạng đã có lại.
- **Đồng hồ/lỗi ngoài tầng app:** at_ms có thể nhảy khi đồng hồ máy chỉnh giờ; lỗi worker STT/TTS tự hồi phục có thể không lên app_error. Ghi thêm mốc, mã lỗi/log máy chủ cần thiết và xác nhận người dùng; không tự kết luận hết lỗi vì health không có dòng lỗi.

Đề nghị kỹ thuật cho **la-lead/QA/frontend**: trước khi tự động chốt tổng ngày, xử lý tính thời gian qua nửa đêm và việc xác định lần chạy/đoạn thiếu (ví dụ boot_id, định danh lần chạy, heartbeat hoặc nguồn giám sát tương đương). Đây là phần triển khai cần review, **không phải câu hỏi thay đổi ngưỡng nghiệm thu của chủ dự án**. Khi chưa có bổ sung, chỉ kết luận những khoảng đủ chứng cứ, không coi công cụ hiện tại đã đo được hết.

## 3. Ghi gì là khởi động lại tay hoặc can thiệp tay?

Ghi **hành động**, **ai làm**, **lý do**, **thời điểm** và **app có tự trở lại không**. Đừng suy người đã làm từ riêng dòng server_start. Một thao tác dừng rồi mở lại để cứu app là một lần khởi động lại, không đếm Ctrl+C và lần chạy lại thành hai lần cứu.

| Trường hợp | Cách ghi khi thu bằng chứng | Cách xét G4-01 |
|---|---|---|
| Người dùng Ctrl+C rồi chạy lại `bin/live-assistant`/máy chủ để cứu app | Khởi động lại máy chủ bằng tay; ghi lệnh đã dùng, lý do, start/stop tương ứng | **Có khởi động lại tay**, không được ghi 0 |
| Người dùng chạy `systemctl --user restart live-assistant.service`, hoặc dừng/bật dịch vụ bằng tay để cứu app | Khởi động lại dịch vụ bằng tay; một lần cứu và thời gian gián đoạn | **Có khởi động lại tay**, kể cả sau đó dịch vụ trông bình thường |
| Bật app/phiên để bắt đầu làm việc bình thường, chọn lại nguồn theo yêu cầu trình duyệt, chủ động Dừng phiên khi xong | Thao tác dùng thường; ghi khoảng dùng và nguồn/phiên | Không tự gọi là khởi động lại máy chủ hoặc lỗi. Nếu thao tác này thực tế dùng để cứu lỗi, phải ghi lý do thật và xét theo hàng liên quan |
| Trang tự nối lại (`ws_reconnect`/`session_resume`), không ai tải lại/chạy lệnh | Phục hồi tự động; ghi trước/sau, thời gian và có mất trạng thái không | **Không phải khởi động lại tay**; sự cố/mất thời gian vẫn phải xét, không mặc nhiên là không lỗi |
| Máy chủ/worker tự khởi động lại sau lỗi, không có thao tác cứu của người | Phục hồi tiến trình tự động; cần bằng chứng ngoài server_start để xác nhận tự động | Không tự cộng vào số lần **tay**; vẫn là sự cố, chưa tự cho đạt độ ổn định |
| Người dùng tải lại trang, đóng/mở lại tab/Firefox hoặc giết/mở lại worker để cứu app | **Can thiệp cứu app bằng tay**; ghi riêng với restart máy chủ | Có tính tương đương “khởi động lại tay” hay không: **Q3**, không tự loại để báo đạt |
| Reboot máy, dù để cứu lỗi, dùng thường, cập nhật hay mất điện | Ghi lý do, chủ động/tự động, giờ tắt/bật và app có tự trở lại; không suy từ unclean_restarts | **Q2** quyết cách tính; chưa có quyết định thì không tự ghi miễn trừ hoặc chốt đạt |
| Chủ động restart để nâng cấp/đổi cấu hình trong đợt thử | Ghi thay đổi bản/cấu hình và khoảng bị ảnh hưởng | Ngoại lệ/đếm lại chuỗi ngày: **Q4**, không tự coi ngoài bài đo sau khi đã xảy ra |

Nút Dừng phiên/Bắt đầu, hotkey điều khiển nghe/nhìn hoặc `session_stop.by=button` **không đủ để đếm khởi động lại tay**. Ngược lại, hệ thống tự chạy sau khi người dùng đã reboot để cứu app không xóa được việc người dùng phải can thiệp.

## 4. Chủ dự án ghi gì mỗi ngày, QA chốt gì?

**Trước ngày 1:** chốt lịch ba ngày, bản/cấu hình, giờ máy, thiết bị/mức thu, mô hình/giọng, cách mở app và các câu hỏi mục 6; bắt đầu sau khi được phép dùng thử. Không tự cài service, reboot hoặc mở lần gọi trả tiền từ spec này.

**Mỗi ngày**, điền [g4-trial-log.md](g4-trial-log.md):

1. Ngày, khoảng bắt đầu/kết thúc dùng thật và khoảng nghỉ/không dùng; hồ sơ/loại việc chung, có dùng tính năng nhìn. Người dùng xác nhận đây là công việc thật, không phải chỉ mở app.
2. Số lượt dùng thật, số có trả lời/số bị ngắt/lỗi, mã phiên/lượt; QA đối chiếu T5.50, không đếm dòng JSON hay request model như lượt mới.
3. Mỗi sự cố: phát hiện lúc nào, ảnh hưởng gì, mạng có trở lại lúc nào, tự hết hay đã làm gì; mọi Ctrl+C/chạy lại/restart/reboot/tải lại/đổi cấu hình hoặc thiết bị để cứu app. Không cần chép nội dung công việc riêng.
4. Mọi thao tác cứu bằng tay và số lần; nếu không có, ghi **0 sau khi đã kiểm**, không để trống rồi hiểu là 0. Tách thao tác dùng thường khỏi cứu lỗi.
5. Tiền app/shop cùng khoảng, phần ước tính/chưa xác định, cảnh báo 80%/100%, có giọng shop/soạn bỏ; tổng đang thiếu thì giữ thiếu, không lấy 0đ API của soak giả làm tiền dùng thật.
6. Bản app/cấu hình trong ngày có đổi không; đường dẫn các health/turns log và phần log thiếu; người dùng xác nhận trải nghiệm, QA xác nhận số, la-lead trình chủ dự án.

QA lập **một dòng tổng hợp cho mỗi ngày**: phút thực không trùng, lượt thực/có đáp/lỗi, manual_restart xác nhận, can thiệp tay khác, tự phục hồi, gián đoạn đã biết/chưa biết, lỗi, tiền/unknown và trạng thái **đạt / không đạt / chưa đủ bằng chứng**. Sau đó mới xét ba ngày liền, không ghép ngày rời rạc hoặc xóa ngày có sự cố.

## 5. Ngưỡng đã có và ngưỡng chưa được phép tự đặt

| Tiêu chí | Ngưỡng/cách kết luận |
|---|---|
| Cỡ mẫu G4-01/G4-02 | **3 ngày làm việc liền; mỗi ngày ≥60 phút, ≥30 lượt, có nhìn màn hình** — đã duyệt; thiếu một ngày/mẫu thì chưa đạt cỡ mẫu |
| Khởi động lại tay để cứu app | Mục tiêu đã chốt là **0 lần**; có trường hợp rõ ở mục 3 thì không ghi G4-01 đạt. Các trường hợp ranh giới phải chờ Q2–Q4 |
| Phục hồi sau khi mạng khả dụng trở lại | **≤30 giây**, đã duyệt L-18; giữ ít nhất 5 lần mất mạng/5 lần nhà cung cấp lỗi bằng dữ liệu giả như acceptance. Không tạo lỗi thật trong công việc người dùng để đủ mẫu, không tự chuyển dữ liệu sang nơi chưa được phép |
| Trạng thái sau gián đoạn | Hồ sơ, nghe/nhìn, tiền không đặt lại sai theo G4-06; mất dữ liệu phải báo, không dựng lại giả |
| Độ trễ/độ đúng/tiền khi dùng thật | **Giữ các ngưỡng GĐ3**, không hạ vì đây là GĐ4; tiền tính đủ mọi thành phần và unknown, đối soát shop đúng khoảng |
| Trần tiền/riêng tư | Giữ C3/S1–S5; chạm trần phải chặn cuộc gọi mới, không tăng trần để hoàn thành ngày. Chạm trần có chủ đích đúng không tự là app crash; khoảng không còn dùng thực tế không được đếm bù |
| Số lỗi tự phục hồi hoặc tổng phút gián đoạn được phép | **Chưa có ngưỡng số lượng/tổng thời gian được duyệt — Q5.** Không tự cho 1/5/10 lỗi là đạt, cũng không tự biến một cảnh báo thành chính sách 0 mọi loại lỗi mới |

## 6. Câu hỏi để la-lead gom cho chủ dự án

Các ô quyết định **chưa chốt**; đây là câu hỏi, không phải phương án đã chọn. Không cần duyệt lại cỡ mẫu 60 phút/30 lượt hay 0 khởi động lại tay đã có.

| Mã | Cần chủ dự án quyết định | Trạng thái |
|---|---|---|
| Q1 — Lịch ngày làm việc | Dùng ba ngày theo lịch liên tiếp hay ba ngày làm việc đã đăng ký trước (bỏ qua ngày nghỉ)? Ghi những ngày nào là ngày làm việc để xác định việc “bỏ một ngày”, không tự nối ngày thuận lợi sau khi thấy kết quả. | Chưa chốt |
| Q2 — Reboot máy | Reboot để cứu app có tính vi phạm “không khởi động lại tay” không? Reboot dùng thường/cập nhật hệ điều hành/mất điện, rồi app tự trở lại, có giữ được ngày và chuỗi ba ngày hay phải đo lại? | Chưa chốt |
| Q3 — Cứu bằng tải lại/worker | Tải lại trang, mở lại Firefox hoặc giết/mở lại worker để cứu app có tính như khởi động lại tay, hay có một giới hạn can thiệp tay riêng? Dù chọn cách nào vẫn ghi tất cả lần cứu. | Chưa chốt |
| Q4 — Đổi bản/cấu hình có kế hoạch | Có cho phép cập nhật app hoặc restart có kế hoạch trong ba ngày không? Nếu có, giữ những ngày nào hoặc bắt đầu đợt mới từ bản đã đổi? Không tự tạo ngoại lệ sau sự cố. | Chưa chốt |
| Q5 — Lỗi tự phục hồi và gián đoạn | Ngoài mốc phục hồi mạng ≤30 giây đã duyệt, cho phép bao nhiêu lỗi tự phục hồi mỗi ngày và tổng bao nhiêu phút không dùng được? Lỗi nghiêm trọng làm gián đoạn công việc có được chấp nhận dù tự hồi phục không? | Chưa chốt |

Nếu câu hỏi chưa được trả lời và có ảnh hưởng kết luận thực tế, ghi **chưa đủ cơ sở chốt**, không tự chọn cách tính nhẹ hơn để báo đạt. Kết quả cuối do la-lead trình chủ dự án, không do bộ tổng hợp log tự quyết.

**T5.59 chỉ viết spec, 0đ:** chưa bắt đầu dùng thử, chưa chạy health_report/app/test hoặc đọc log thật; giữ máy yên, không GPU/8770/API/Firefox/smoke/test nặng. Các bổ sung kỹ thuật của T5.56 phải được kiểm ở đúng bản dùng thử trước khi lấy số để chốt nghiệm thu.
