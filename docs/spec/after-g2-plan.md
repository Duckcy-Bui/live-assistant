# Sau quyết định kết thúc thử nghiệm G2 (L-55)

**Cập nhật 23/10/2026, theo L-55:** chủ dự án kết thúc G2, không tiếp tục bài 30 thẻ. **G2-01/G2-02/G2-05 được miễn đo, không ghi ĐẠT.** Buổi bù có **11 lượt Haiku 5.5, cả 11 UNMARKED**, số làm tròn ban đầu **129,28đ**; **QA đã đối soát tay**: shop **+129,2915đ**, ledger **+129,2785đ**, lệch **−0,01%**, trong ±10%, unknown mới 0đ; xem [báo cáo G2](g2-result.md#86-kết-luận-riêng-buổi-bù). Không gắn ngược nhãn hoặc tự mời đo lại.

**L-55/L-41 mở việc sau G2**, gồm review/gộp mã; không phải GO cho mọi API. Trước từng lần trả tiền: QA kiểm kết quả tiền buổi trước đã chốt và mọi request tồn, lead cấp **GO riêng** với bản chạy, SHA kế hoạch, trần, người chạy và slot, kiểm ngân sách ngày. **Mỗi lúc một lần chạy (L-43)**; GO G2 bù 3.000đ đã kết thúc, không dùng lại cho A/B/cache/OBS-A.

## Việc mở sau G2

| Việc / người làm | Cần làm và điều kiện tiếp theo |
|---|---|
| **T5.86 — gộp phần trang.** Frontend, lead review/gộp. | Brain `896b021` đã ở main; phần trang rebase `bf1cc02` + `7b3c966` còn chờ gộp. Khép ảnh chỉ đổi con trỏ/neo trước khi mở tự quan sát. Gộp code không tự bật model hoặc gọi API. |
| **T5.70 — gộp ứng viên rồi xin GO riêng.** Brain, QA review; lead quyết. | Ứng viên `f7f6e37` + sửa `6558e86` (lead-checks 22:25/22:35) đang QA review trước gộp, gồm C3/guard/readiness/cleanup và CLI sau file GO. QA `f92150e` chỉ review nguồn các fix cũ, không thay kiểm ứng viên cuối. GO A/B và GO cache tách riêng; chưa chạy từ tài liệu này. |
| **T5.30 — tự quan sát/nhớ + OBS-A.** Brain/frontend, QA chạy fixture. | Sau T5.86, lead quyết gộp cờ sẵn sàng theo L-41/L-55; người dùng vẫn chủ động bật theo phiên/hồ sơ. **OBS-A 40 ca phải có GO riêng**, không coi mở cờ là quyền chạy mọi ca hoặc tự gọi tóm tắt nhớ. |

## Mục tiêu GĐ3 đã chốt — L-57 chọn a

Giữ **câu đầu có ích ≤3,5 giây sau chốt lượt**, nghĩ kỹ **≤10 giây**, đo L-21 với thiết bị phù hợp và giữ thời gian từ speech_end_ms để tham khảo. Tối ưu **cache T5.40**, **STT tạm T5.68 khi không có tiếng mới**, **câu đầu ngắn T5.70**. **Không mở hedge sớm hơn**, không chỉ lấy lượt im lặng làm nghiệm thu và không nới riêng Enter; giữ cả hai nhóm/các lượt chậm. Mỗi phép đo trả tiền vẫn cần GO+trần riêng; chưa hứa tối ưu sẽ đủ đạt.

## Các lần đo trả tiền — kế hoạch, chưa phải GO

Thứ tự quan sát → cache → A/B → phiên chi phí giữ theo kế hoạch trước; lead xếp lịch và cấp từng GO sau khi kiểm điều kiện. Việc chuẩn bị/gộp T5.70 có thể làm trước, không đồng nghĩa được chạy A/B ngay.

| Thứ tự / người chạy đề nghị | Điều kiện vào và GO cần | Đo gì / dừng khi nào |
|---|---|---|
| **1. T5.30: mở cờ observe/memory + OBS-A 40 ca.** Lead gộp cờ; QA chạy, brain/frontend hỗ trợ. | L-55 đã mở việc sau G2; gộp đủ T5.86 brain **và trang**, kiểm offline đường ảnh/con trỏ. L-41 chỉ mở tính năng sẵn sàng, lựa chọn từng phiên/hồ sơ vẫn tắt; không tự gọi tóm tắt nhớ. GO OBS-A riêng, gồm slot thiết bị và lịch bốn khung đo. | 20 ca nên nói, 20 nên im: đạt ≥18/20 và 20/20, phản hồi ≤6 giây từ đủ điều kiện; không bịa/chen/trái quyền. Giữ cửa sổ trượt 12 lần xem/6 lần nói/400đ mỗi 60 phút; chia lịch, không đặt lại quỹ. Dừng khi hết quỹ, metadata ảnh sai, phát trái quyền hoặc không ghi đủ tiền; ca lỗi giữ nguyên, không tự chạy lại. |
| **2. T5.40: probe cache 3 POST.** Brain chạy. | OBS-A đã kết thúc/đối soát; runner, bản giá và SHA kế hoạch được review. GO riêng **60đ**, fence riêng; không GPU/TTS/Firefox. | D02/D02/D03 nối tiếp: token đọc/ghi cache, chữ đầu, tiền; request 3 vẫn đúng ảnh mới. Dừng trước POST nếu giữ chỗ tổng >60đ; lỗi HTTP/usage/unknown thì không gửi tiếp. Đủ 3 POST thì kết thúc; không thêm request nếu chưa thấy cache hit, không tự bật cache sản phẩm. |
| **3. T5.70: A/B câu đầu ngắn.** Brain chạy runner; QA soát, PO chấm mù nhãn. | Runner/gate tiền theo nhánh và telemetry được review; ghim cùng main/config/ảnh/giọng, chỉ đổi câu A→B đã PO chốt. GO riêng **1.500đ, ≤750đ/nhánh**, slot GPU. **Cache của ứng dụng tắt ở cả A/B**, dù probe trước có hit. | 30 cặp = 60 lượt đích (20 ca hướng dẫn +10 ca giới hạn ở hai nhánh), thêm 8 prelude; không suy thành số POST cố định; giữ Enter/im lặng riêng. Đo chữ đầu→đoạn đầu, final→âm máy chủ, nghĩa/nhãn/số, lỗi và tiền. Dừng mở request mới khi chạm trần, sai bản/setup hoặc tiền không phân bổ được; không chạy bù. Thiếu roundtrip/ACK thật không nhận là độ trễ nghe L-21. |
| **4. T5.41: phiên chi phí GĐ3 30 phút.** QA chạy. | Chốt cấu hình sau các phép đo trước, hết request tồn; GO riêng **3.500đ** và slot GPU/server. Giữ observe/memory tắt trong phiên đo này theo plan, không bật thêm việc nền. | Một phiên, mục tiêu 120 lượt/30 phút, cách lượt ≥15 giây. Đo tiền shop/ledger đủ unknown, thời gian hoạt động, mật độ, lỗi và TTS dự phòng; quy về đ/giờ. Dừng khi chạm trần, đổi ngày, usage lỗi hoặc lỗi lặp; đủ 30 phút thì chờ lượt đang chạy xong, không hủy để ép mốc. Chưa thay phép nghiệm thu thật đủ 60 phút. |

**Trần tiền đề xuất, chưa phải khoản đã được cấp:**

| Việc | Trần dự trù | Nguồn |
|---|---:|---|
| OBS-A | **1.600đ** | Đề xuất cho cả đợt: 4 khung ×400đ; suy từ [quỹ quan sát đã duyệt](observe-mode.md#5-trần-số-lần-và-tiền), chưa có trần batch riêng trong plan. Lead chốt lịch/trần trước GO. |
| Cache | **60đ** | [T5.40](../../server/brain/T5.40-PLAN.md): cận tham chiếu 58,784375đ; tính lại theo bản/giá mới. |
| A/B | **1.500đ** | T5.70 mục 4, bản `87c90ec:server/brain/T5.70-PLAN.md`; ≤750đ/nhánh. |
| Phiên 30 phút | **3.500đ** | [T5.41 mục 3](../../bench/T5.41-PLAN.md#3-phiên-chi-phí-30-phút-sau-này), trần đề xuất. |
| **Tổng dự trù** | **6.660đ (33,3% trần ngày)** | Còn 13.340đ **chỉ nếu ngày chưa dùng đồng nào**; không phải số dư thực. |

**Ngày và phạm vi đối soát — chốt 17:47 (`502b475`):** mọi lần chạy dùng `day_basis=local_window_cumulative_key`, từ usage-before ngay trước lần chạy tới usage-after sau khi mọi request đã drain xong, **cùng key và cùng ngày ledger theo giờ máy**. Kiểm ngày trước/sau từng GET; từ chối qua nửa đêm. Nếu ngày đổi giữa chừng, ngừng request mới, vẫn drain request cũ; giữ cửa sổ không hợp lệ, không đặt lại baseline để chạy tiếp. **Tiền ngày/trần ngày lấy từ ledger**; shop là tổng cộng dồn của key, chỉ lấy chênh lệch để đối soát lần chạy, không suy ngày hóa đơn (`shop_day=null`).

Lead kiểm **tổng tiền ngày bảo thủ (đã gồm unknown/giữ chỗ) + trần lần sắp chạy ≤20.000đ**, không cộng hai lần shop và ledger, cảnh báo ở 16.000đ; thiếu thì chia ngày, không nâng trần hoặc bỏ unknown. Tiền thu muộn vẫn thuộc lần gốc. Kết thúc mỗi lần: ngừng sinh request → kiểm drain sạch → tắt đúng máy chủ nếu có → usage-after/đối soát → lead mới cấp GO tiếp; lỗi/thiếu bằng chứng thì hoãn. Không hứa cận giữ chỗ bằng hóa đơn cuối.

Nguồn: L-55 và [OBS-A/T5.13](../../tests/fixtures/observe/README.md), các plan trên và L-41/L-43/L-51/L-52. **Thứ tự cache trước A/B theo giao việc mới 17:00**, thay lịch cũ của T5.70; ghi thời điểm/cache read-write vì cache phía shop có thể đã ấm. Không đổi hedge/splitter hoặc dùng probe làm mẫu A/B. Kết quả các lần đo sau G2 nêu trên hiện **UNRUN**; tài liệu không cấp quyền chạy API.

## Bốn việc phát hiện — chưa coi là đã sửa

| Việc | Người nhận / cách giữ bằng chứng |
|---|---|
| Không thấy con trỏ khi chia sẻ cửa sổ | Frontend điều tra ảnh/nguồn thật; không tự quy về lỗi frame-diff cũ hoặc báo G2-05 đạt. |
| Nhãn Primary Monitor gây hiểu nhầm | Frontend sửa theo metadata, không suy loại nguồn từ tên track; lead đã chấp nhận xem trước chỉ viewer lúc 22:03. |
| Trace session_start thiếu SID/ghi trước Bắt đầu | Voice đã sửa 032135f+0f96fdc, QA2a61349, gộp main7bdfca2 theo lead22:29. Giữ lỗi/raw buổi cũ, không tự gán SID ngược. |
| 34 dòng TTS 0đ thiếu kind | Brain sửa ledger4fa46d0, QA còn review theo lead22:29; giữ report BLOCKED/raw0đ. QA đã đối soát tay xong theo L-55; nguồn G2-RETAKE-1-RESULT.md, main9a96704. |
