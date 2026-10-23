# Sau G2 đạt: thứ tự các lần đo trả tiền

**Kế hoạch một trang theo lead 23/10, 17:00; chưa có GO cho lần chạy nào.** Chỉ bắt đầu khi chủ dự án chốt G2 đạt, tiền buổi bù đã đối soát và hết request đang chờ/giữ chỗ. Trước mỗi lần, lead duyệt bản chạy, giá, trần tiền, người chạy và slot riêng; kiểm số tiền ngày còn lại. **Mỗi lúc chỉ một lần chạy trả tiền (L-43)**, không gọi thêm để thử hoặc làm nóng.

| Thứ tự / người chạy đề nghị | Điều kiện vào và GO cần | Đo gì / dừng khi nào |
|---|---|---|
| **1. T5.30: mở cờ observe/memory + OBS-A 40 ca.** Lead gộp cờ; QA chạy, brain/frontend hỗ trợ. | G2 đạt; gộp đủ T5.86 brain **và trang**, kiểm offline đường ảnh/con trỏ. L-41 chỉ mở tính năng sẵn sàng, lựa chọn từng phiên/hồ sơ vẫn tắt; không tự gọi tóm tắt nhớ. GO OBS-A riêng, gồm slot thiết bị và lịch bốn khung đo. | 20 ca nên nói, 20 nên im: đạt ≥18/20 và 20/20, phản hồi ≤6 giây từ đủ điều kiện; không bịa/chen/trái quyền. Giữ cửa sổ trượt 12 lần xem/6 lần nói/400đ mỗi 60 phút; chia lịch, không đặt lại quỹ. Dừng khi hết quỹ, metadata ảnh sai, phát trái quyền hoặc không ghi đủ tiền; ca lỗi giữ nguyên, không tự chạy lại. |
| **2. T5.40: probe cache 3 POST.** Brain chạy. | OBS-A đã kết thúc/đối soát; runner, bản giá và SHA kế hoạch được review. GO riêng **60đ**, fence riêng; không GPU/TTS/Firefox. | D02/D02/D03 nối tiếp: token đọc/ghi cache, chữ đầu, tiền; request 3 vẫn đúng ảnh mới. Dừng trước POST nếu giữ chỗ tổng >60đ; lỗi HTTP/usage/unknown thì không gửi tiếp. Đủ 3 POST thì kết thúc; không thêm request nếu chưa thấy cache hit, không tự bật cache sản phẩm. |
| **3. T5.70: A/B câu đầu ngắn.** Brain chạy runner; QA soát, PO chấm mù nhãn. | Runner/gate tiền theo nhánh và telemetry được review; ghim cùng main/config/ảnh/giọng, chỉ đổi câu A→B đã PO chốt. GO riêng **1.500đ, ≤750đ/nhánh**, slot GPU. **Cache của ứng dụng tắt ở cả A/B**, dù probe trước có hit. | 30 cặp (20 hướng dẫn +10 giới hạn), thêm 8 prelude, tổng 68 lượt; giữ Enter/im lặng riêng. Đo chữ đầu→đoạn đầu, final→âm máy chủ, nghĩa/nhãn/số, lỗi và tiền. Dừng mở request mới khi chạm trần, sai bản/setup hoặc tiền không phân bổ được; không chạy bù. Thiếu roundtrip/ACK thật không nhận là độ trễ nghe L-21. |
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

Nguồn: [OBS-A/T5.13](../../tests/fixtures/observe/README.md), các plan trên và L-41/L-43/L-51/L-52. **Thứ tự cache trước A/B theo giao việc mới 17:00**, thay lịch cũ của T5.70; ghi thời điểm/cache read-write vì cache phía shop có thể đã ấm. Không đổi hedge/splitter hoặc dùng probe làm mẫu A/B. Tất cả kết quả hiện **UNRUN**; tài liệu không cấp quyền chạy API.
