# Q11: ba lượt thử ngày 25/10/2026 — tạm dừng

**Chưa đủ dữ liệu để chọn cách trả lời mới. Tổng tiền shop đã ghi nhận là 57,25đ.** Hai lần mất phản hồi từ dịch vụ làm công cụ dừng theo cổng an toàn tiền; nhóm tạm chờ dịch vụ ổn định trước khi xin chạy lượt 4.

Q11 so sánh cách trả lời hiện tại với prompt B2 (đáp án trước, đủ ý, kết gọn): dự kiến **21 câu mỗi nhánh, tổng 42 câu trả lời được chấm**, thêm 6 câu chuẩn bị và 2 câu mồi. Mỗi lượt có trần 1.250đ/nhánh, 2.500đ/tổng; trần không phải số tiền đã tiêu.

| Lượt | Vì sao dừng | Dữ liệu thu được | Shop ghi nhận |
|---|---|---|---:|
| 1 — GO 15:46 | Terminal/Herdr sập khi đang khởi động giọng, chưa gửi yêu cầu trả lời | 0/42 câu hoàn tất | **0đ** |
| 2 — chạy 16:10, dừng 16:12 | L07/B2 chờ 30 giây vẫn không nhận được header/usage; tiền request đó chưa biết, cổng tiền dừng ngay | 2 câu hoàn tất, 1 lỗi, 39 chưa chạy; chỉ cặp L09 có đủ hai nhánh | **53,20đ** |
| 3 — chạy 16:21, dừng 16:22 | Câu mồi đầu BCH/D02 cũng không nhận được header/usage trong 30 giây; dừng trước bài chấm | 0/42 câu hoàn tất | **4,05đ** |

“Hoàn tất” ở đây là nhận xong câu trả lời, **chưa phải đã chấm đạt**. Các lượt có GO riêng và lịch riêng; không ghép hai câu lượt 2 vào lượt 3 để gọi bài đo hoàn chỉnh. Hai lần timeout gần nhau phù hợp với vấn đề phản hồi dịch vụ, nhưng chưa đủ chứng minh nguyên nhân hạ tầng cụ thể. Không nhận header cũng không có nghĩa là không bị tính tiền.

## Vì sao sổ dự phòng cao hơn tiền shop?

Shop tăng chính xác **53,2025 +4,0495 =57,252đ**. Do thiếu usage cho hai request lỗi, ledger vẫn giữ toàn bộ khoản dự phòng: **25,1753125đ** ở lượt 2 và **23,3553125đ** ở lượt 3, cộng **48,530625đ unknown**. Các request có usage là **49,005125đ**; tổng ledger của ba lượt **97,53575đ** gồm cả khoản chưa biết đó.

**97,53575đ không phải tiền đã xác nhận bị trừ thêm**, và cũng không cộng tiếp unknown vào 57,252đ để tính hóa đơn. Nhóm giữ số dự phòng để không mở thêm chi tiêu dựa trên giả định request lỗi miễn phí. Không tự gán chênh shop cho từng request, không sửa unknown về 0. Vì còn unknown, lượt 2–3 **chưa đối soát đạt ±10% theo request**, dù số tăng tổng shop đã được lead kiểm độc lập.

## Trạng thái hiện tại

Ba GO đã thu hồi, slot đã trả theo kiểm tra của lead. Lượt 1 dùng quy trình phục hồi sau sự cố; lượt 2–3 đã drain và lấy đủ mẫu tiền sau dừng ở 0/30/120 giây. Không còn khoản `reserved` đang chờ; **unknown vẫn được giữ**. Main đã mở băng tại `5be994b0`; Q11 tạm dừng. Lượt 4 cần lead ghim lại mã/plan/GO mới sau khi đánh giá dịch vụ, không tự chạy lại.

Nguồn: artifact đã ghim của ba lượt, báo cáo chạy của brain và đối soát lead đến **16:26 ngày 25/10**. [Bảng số và SHA nguồn](results/q11-runs-1-3-summary/summary.json). QA chỉ đọc bằng chứng; không GET usage/API, không dùng key/GPU/ADB hoặc chạy lại bài thử.
