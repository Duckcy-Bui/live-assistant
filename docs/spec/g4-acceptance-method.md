# GĐ4: đo ba ngày dùng thật, không phải cứu app bằng tay

**Đã chốt theo L-56, 23/10/2026 lúc 22:18:** Q1=a, Q2=b, Q3=a, Q4=a, Q5=b. Đây là cách nghiệm thu đã được chủ dự án chọn; **chưa có kết quả dùng thử ba ngày**. Giữ các ngưỡng ở [acceptance mục 5](acceptance.md#5-giai-đoạn-4-dùng-hằng-ngày), L-18, L-57 và S1–S5; không hạ độ đúng, độ trễ hoặc trần tiền vì bước sang GĐ4.

Dùng cùng [nhật ký ba ngày](g4-trial-log.md), khung Nhật ký dùng thử T5.65 và tổng hợp ngày T5.67. Lịch sử câu hỏi ở [owner-questions-g4.md](../../status/owner-questions-g4.md); phương án có hiệu lực là bảng mục 6 dưới đây, không phải các lựa chọn chưa được chọn.

## 1. Một ngày đủ mẫu và chuỗi ba ngày

Đăng ký trước **ba ngày làm việc kế tiếp**, bỏ qua ngày nghỉ đã xác định (Q1=a). Không chọn lại ngày sau khi thấy kết quả xấu. Mỗi ngày cần **≥60 phút dùng thật, ≥30 lượt**, có việc cần nhìn màn hình; chỉ mở app để đó không tính.

- Chủ dự án bấm **Bắt đầu dùng thật/Nghỉ**, ghi các khoảng dùng cho công việc và loại việc chung. QA lấy tổng các khoảng không trùng nhau theo ngày giờ máy; trừ nghỉ và thời gian không dùng được vì sự cố. Không cộng hai phiên đồng thời thành gấp đôi phút.
- Giữ ít nhất 30 lượt dùng thật theo SID/turn; tách có đáp, bị ngắt/bỏ/lỗi. Không đếm bản soạn nền, hedge, tự quan sát hoặc các dòng tiền thành lượt hỏi mới.
- Ghi đã dùng nhìn và đúng quyền; không lưu ảnh, âm thanh hoặc lời công việc riêng để chứng minh thời gian.
- Có nhật ký dùng thử, log lượt, log sức khỏe và ghi nhận lỗi/cứu tay. Thiếu nguồn hoặc chưa xác nhận “hôm nay không phải cứu tay” thì không tự coi bằng 0.

**Đủ mẫu chưa đồng nghĩa đạt.** Từng ngày còn phải đạt mục 3/5. Ngày thiếu phút/lượt không được bù bằng ngày khác. Nếu đổi bản/cấu hình hoặc phải cứu app bằng tay, sau khi sửa bắt đầu đợt ba ngày mới; không ghép hai ngày đẹp ở hai bên sự cố.

## 2. Nguồn bằng chứng và giới hạn đo

| Nguồn trong máy | Dùng để xác nhận | Giới hạn |
|---|---|---|
| `data/logs/trial-<ngày>.jsonl` — T5.65 | Khoảng dùng thật, nghỉ, loại cứu tay, ghi chú sự cố do người dùng bấm/gõ | Không suy phút dùng thật từ phiên đang bật. Khoảng quên Nghỉ là tạm tính, phải xác nhận; không có ghi cứu tay không đồng nghĩa 0. |
| `data/logs/turns-<ngày>.jsonl` — T5.50 | SID/turn, model, mốc, trạng thái và tiền | Không có chữ hội thoại; nhiều bản cost không phải nhiều lượt, không tự chấm nội dung từ log. |
| `data/logs/health-<ngày>.jsonl` — T5.56/T5.61 | Máy chủ/phiên, nối lại, nhịp sống, trần tiền và lỗi app | Không tự xác định ai restart hoặc đủ mọi lỗi voice/brain; cần ghi nhận người dùng đối chiếu. |
| Nhật ký chủ dự án + QA | Lý do reboot, thao tác cứu, thời điểm gián đoạn và kết quả trở lại | Không thay số thiếu bằng trí nhớ hoặc xóa lỗi sau khi cứu. Không chép nội dung công việc riêng vào repo. |

Các log nối tiếp, quyền **0600**; thư mục theo cấu hình. Nhật ký trial chỉ lưu chữ chủ dự án chủ động gõ, không thu thêm hội thoại/ảnh/âm thanh.

**Schema hiện có**, theo [server/app/README](../../server/app/README.md#log-sức-khoẻ-cho-dùng-nhiều-ngày-t556-gđ4): `v=1`, `at_ms`, `event`, `pid`, **`run_id`** cho mỗi lần chạy; `server_start` có **`boot_id`**, `heartbeat_s`. `heartbeat` mặc định khoảng **60–65 giây**. Không dùng mô tả cũ d557703 “chưa có boot_id/heartbeat” làm hiện trạng main.

| Sự kiện | Đối chiếu khi nghiệm thu |
|---|---|
| `server_start`, `server_stop`, `heartbeat` | Commit/port/boot_id/run_id và uptime; phân biệt lần chạy, không chỉ dựa PID. Thiếu stop chưa cho biết người dùng hay hệ thống làm gì. |
| `ws_connect`, `ws_reconnect`, `ws_disconnect` | SID, reason/code, trạng thái phiên. Reconnect không tự là cứu tay; disconnect client không tự chứng minh Ctrl+C. |
| `session_start`, `session_stop`, `session_resume`, `session_expired` | SID và by/active_s/was_active; thao tác phiên bình thường khác restart máy chủ để cứu lỗi. |
| `inhibit_on/off`, `budget_80/100`, `app_error` | Giữ máy thức, cảnh báo tiền, tên lớp lỗi; vắng dòng app_error không chứng minh mọi module đều không lỗi. |

QA có thể dùng `python -m server.app.health_report --day YYYY-MM-DD --json` và công cụ ngày T5.67 theo bản đã ghim. T5.61 đọc các file liên quan, tách phiên qua 00:00, dùng boot_id/heartbeat để báo crash/reboot/unclean/stale và khoảng thiếu; **không cộng trùng thời gian qua nửa đêm**. Các log cũ thiếu trường vẫn cần ghi rõ thiếu bằng chứng.

**Giới hạn quan trọng với Q5:** nhịp heartbeat 60–65 giây **không đủ chứng minh lỗi hồi phục trong ≤30 giây**. Phải có mốc sự cố/phục hồi chi tiết hoặc ghi nhận có giờ đáng tin cậy; thiếu thì kết luận chưa đủ bằng chứng. Báo cáo chỉ ước tính lúc chết theo sự kiện cuối; at_ms có thể nhảy khi chỉnh giờ. Không lấy khoảng mất kết nối thay thời gian sau khi mạng đã có lại.

## 3. Thế nào là cứu bằng tay, reboot được miễn và nối lại tự động?

Ghi hành động, người làm, lý do, giờ và kết quả. Một lần Ctrl+C rồi chạy lại để cứu app là một lần cứu, không đếm thành hai. Mục tiêu là **0 lần cứu app bằng tay**, gồm cả cứu trang theo Q3=a.

| Trường hợp | Cách xét đã chốt theo L-56 |
|---|---|
| Ctrl+C rồi chạy lại; `systemctl --user restart live-assistant.service`; giết/mở lại worker để cứu app | **Cứu tay, không đạt đợt thử**; giữ lỗi/thời gian và bắt đầu ba ngày mới sau khi sửa. |
| Tải lại trang, mở lại Firefox/tab hoặc bộ nghe/đọc để cứu app | **Cũng là cứu tay** (Q3=a); không có ngoại lệ một lần/ngày. |
| Bật app/phiên để bắt đầu công việc; chủ động Dừng phiên khi xong; chọn nguồn theo yêu cầu bình thường của trình duyệt | Thao tác dùng thường. Nếu thực tế nhằm cứu app bị lỗi thì ghi lý do thật và tính cứu tay. |
| Trang/worker/máy chủ tự nối lại hoặc tự hồi phục, không ai cứu | Không tính cứu tay; nếu gây gián đoạn thì vẫn ghi và xét số lỗi/thời gian Q5. |
| Reboot do dùng thường, cập nhật hệ điều hành hoặc mất điện | **Giữ chuỗi** nếu app **tự trở lại đúng, không cần cứu** (Q2=b); ghi lý do, trước/sau, hồ sơ/nghe/nhìn/tiền và các khoảng không dùng. Không tự coi mọi reboot là được miễn. |
| Reboot để cứu app; hoặc sau reboot phải tải lại/chạy lệnh để cứu app | **Không đạt**, dù app có tự chạy được sau thao tác cứu; không xóa công người dùng đã phải can thiệp. |
| Cập nhật app hoặc đổi cấu hình đánh giá trong đợt thử | **Bắt đầu ba ngày mới trên bản/cấu hình mới** (Q4=a), kể cả đổi có kế hoạch. Giữ mốc/hash cả hai bản; team vẫn có thể phát triển ở nhánh khác. |

Không suy cứu tay từ riêng `server_start` hoặc `session_stop.by=button`; cũng không coi `hello` tự nối lại là đủ bằng chứng reboot đã được miễn. Reboot ngoài app chỉ được giữ chuỗi khi lý do và tự trở lại đúng đều có nguồn xác nhận.

## 4. Chủ dự án ghi mỗi ngày, QA chốt từng ngày

**Trước ngày 1:** đăng ký lịch ba ngày làm việc kế tiếp/ngày nghỉ, ghim một bản app + cấu hình (kể cả cài đặt lưu), thiết bị/mức thu/model/giọng và cách mở. QA đặt cách xét theo L-56, không dùng mặc định fixture. Không tự cài service, reboot hoặc gọi API từ spec này.

Mỗi ngày điền [g4-trial-log.md](g4-trial-log.md):

1. Các khoảng dùng thật/nghỉ, loại việc/hồ sơ, có nhìn; không cộng thời gian chỉ mở app.
2. Lượt đã hỏi/có đáp/bị ngắt/bỏ/lỗi, SID/turn và nguồn log.
3. Mỗi sự cố: giờ bắt đầu, giờ dùng lại được, tác động, mạng trở lại lúc nào; tự hồi phục hay đã cứu bằng cách gì.
4. Mọi cứu tay/reboot/đổi bản hoặc thiết bị để cứu, lý do và kết quả. Nếu không có, xác nhận **0 sau khi kiểm**; không để trống rồi hiểu là 0.
5. Tiền app/shop cùng khoảng, unknown/giữ chỗ, cảnh báo trần và tầng giọng dự phòng; giữ phần chưa đối soát.
6. Hash bản/cấu hình, phần log thiếu và người xác nhận. Không đưa nội dung công việc riêng vào báo cáo.

QA lập một dòng/ngày: phút thật không trùng, lượt thật/có đáp/lỗi, cứu tay, sự cố tự hồi phục với từng thời lượng/tổng, reboot được miễn kèm lý do, tiền/unknown và **đạt / không đạt / chưa đủ bằng chứng**. Chỉ sau đó mới xét đủ ba ngày kế tiếp đã đăng ký. Không tự chấm đạt từ uptime hoặc một dòng tổng hợp còn thiếu nguồn.

## 5. Ngưỡng nghiệm thu đã có hiệu lực

| Tiêu chí | Ngưỡng/cách kết luận |
|---|---|
| Cỡ mẫu | 3 ngày làm việc kế tiếp đã đăng ký; mỗi ngày ≥60 phút dùng thật, ≥30 lượt và có nhìn. Không đủ mẫu thì chưa đạt cỡ mẫu. |
| Cứu app bằng tay | **0 lần**; gồm reload/mở lại để cứu theo Q3=a. Có cứu thì không đạt đợt, sửa rồi bắt đầu ba ngày mới. |
| Lỗi tự hồi phục (Q5=b) | **Tối đa 2 lỗi/ngày; mỗi lỗi ≤30 giây; tổng ≤1 phút/ngày; không lỗi nghiêm trọng.** Vượt bất kỳ giới hạn nào thì ngày không đạt. Thời gian gián đoạn không tính vào phút dùng thật. |
| Phục hồi khi mạng đã khả dụng | ≤30 giây theo L-18. Các ca giả 5 lần mất mạng/5 lần nhà cung cấp lỗi vẫn giữ; không tạo lỗi thật trong công việc để đủ mẫu. |
| Bản/cấu hình | Một bản cố định cả đợt (Q4=a); đổi thì bắt đầu đợt mới. Reboot thường/cập nhật OS/mất điện giữ chuỗi chỉ khi đúng Q2=b. |
| Sau gián đoạn | Hồ sơ, nghe/nhìn, tiền không đặt lại sai; không mất/sai dữ liệu hoặc vi phạm riêng tư, kể cả lỗi tự hết. |
| Độ trễ/độ đúng/tiền | Giữ GĐ3: câu đầu thường ≤3,5 giây theo L-57, nghĩ kỹ ≤10 giây, tiền ≤7.000đ/giờ và đủ phép đo/độ đúng đã duyệt. GĐ4 không tự miễn các ngưỡng GĐ3. |
| Trần ngày/riêng tư | Giữ trần/S1–S5. Chặn request trả tiền mới khi hết quỹ; cảnh báo đúng về trần không tự là app crash. Khoảng không còn dùng thật không được đếm bù. |

Lỗi nghiêm trọng, mất/sai dữ liệu hoặc vi phạm riêng tư không được miễn dù khôi phục dưới 30 giây. Thiếu mốc để chứng minh ≤30 giây, thiếu log hoặc chưa xác nhận thao tác tay thì giữ **chưa đủ bằng chứng**, không chọn cách tính nhẹ hơn.

## 6. Bảng quyết định chủ dự án đã chốt

| Mã | Chọn theo L-56 | Quy tắc áp dụng |
|---|---|---|
| Q1 | **a** | Ba ngày làm việc kế tiếp đăng ký trước, bỏ qua ngày nghỉ đã xác định; không bỏ ngày kết quả xấu. |
| Q2 | **b** | Giữ chuỗi khi reboot thường/cập nhật OS/mất điện và app tự trở lại đúng, không cần cứu; reboot để cứu app vẫn không đạt. |
| Q3 | **a** | Mọi tải lại/mở lại/khởi động lại thành phần để cứu app đều tính cứu tay. |
| Q4 | **a** | Cố định app + cấu hình; đổi thì bắt đầu ba ngày mới. |
| Q5 | **b** | ≤2 lỗi tự hồi phục/ngày, từng lỗi ≤30 giây, tổng ≤1 phút/ngày, không lỗi nghiêm trọng. |

Không còn chờ duyệt Q1–Q5. Lịch ba ngày và thời điểm bắt đầu cụ thể vẫn phải được đăng ký; kết quả cuối do la-lead đối chiếu và trình chủ dự án, không phải bộ tổng hợp tự quyết. Tài liệu này chỉ chốt cách đo, chưa phải bằng chứng app đã dùng ổn định ba ngày.
