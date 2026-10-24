# Đối chiếu lời mời và kế hoạch A3 trước buổi chạy

Theo lead **11:22 ngày 24/10/2026**, nguồn main `7447c95` và ứng viên được chọn `2b40693`. Đã sửa các điểm dưới đây trong hai file điều phối ở cây chính; **không chạy adb, script, API, đọc key hoặc dùng A06**. File điều phối để lead commit; commit PO chỉ chứa báo cáo này.

Số dòng trong cột đầu là **bản trước sửa, đọc lúc 11:22–11:23**, để đối chiếu được lý do thay đổi.

| Chỗ lệch | Nguồn đối chiếu | Đã sửa / còn cần lead |
|---|---|---|
| `status/a3-run-invite.md:7–11` dùng 5 câu khác `status/a3-run-plan.md:20–24` | Kế hoạch đã có 5 câu cố định kèm đáp án kiểm tay | Đồng bộ lời mời theo nguyên văn bộ câu trong kế hoạch, giữ 14 dòng; không đổi bộ câu/đáp án của kế hoạch. |
| `status/a3-run-invite.md:6` mời Bắt đầu ngay, chưa có mốc lead báo sẵn sàng; chỉ chờ hết tiếng, trong khi kế hoạch dòng 16 chờ settlement | `android/tools/A3-DOI-SOAT.md:14–37` — GO được đặt/readback và usage-before trước câu hỏi | Thêm chờ lead báo đã chuẩn bị xong; giữa các câu chờ hết tiếng và lead báo đã ghi tiền. |
| `status/a3-run-plan.md:8,10,55` còn chờ ghép/review binding và INTERNET | QA `62fadaf`, `bench/ANDROID-A3-RUN-SECURITY-REVIEW.md:20–35` | Ghi bản `2b40693` đã QA phần nguồn/JVM/DEX/GO; kiểm cài đúng APK/key/Keystore/TLS trên máy vẫn là bước vận hành, không suy từ JVM. |
| `status/a3-run-plan.md:9,55` chưa ghim APK | Cùng báo cáo QA, dòng 29–30 | Ghim `2b40693`, SHA256 `6200b07d51dd610f7240251aa87a79d800c808688856423580d9990e6020af49`; nhánh cáp L-61 đang review riêng, chưa tự thay bản này. |
| `status/a3-run-plan.md:30–36,59` chỉ tả bước, chưa có lệnh GO/collect/compare và chưa phân biệt schema app với helper | `android/tools/A3-DOI-SOAT.md:8–24,34–38,46–51,66–79`; `a3_doi_soat.py:97–112` | Thêm lệnh tham khảo đúng tham số: GO áp dụng, usage trước/sau `--no-ledger`, `collect --drain-clean`, `compare` dùng chính GO applied. Helper yêu cầu đủ 5 trường/hạn +2 giờ cùng ngày; không dùng GO dry hoặc ví dụ ghi thủ công. Biến run/thư mục/slot vẫn do lead chốt. |
| `status/a3-run-plan.md:49` mô tả theo credit chung, chưa bám trường cents của snapshot | `android/tools/A3-DOI-SOAT.md:71–74`; `a3_doi_soat.py:214–220` | Ghi đúng: hiệu `total_usage_cents` chia 100, nhân `vnd_per_usd`; không nhân lại số vnd hoặc cộng ledger PC. |
| `status/a3-run-plan.md:50` nêu ±10% nhưng thiếu tên kết quả/cổng của công cụ | `a3_doi_soat.py:235–250`; `A3-DOI-SOAT.md:75–79` | Bổ sung cần `status=MATCH`; `within_10pct_arithmetic_only` chỉ là số học. Unknown/pending vẫn tính và chặn kết luận; lead còn xác nhận cùng key, PC HOLD và shop đã cập nhật. |
| Tên nguồn `a3-go-config.md` được giao là “trên main”, nhưng không có trong tree `7447c95` | Có tại `2b40693:android/tools/a3-go-config.md:5–15,19–26`; main có `android/tools/A3-DOI-SOAT.md` | Đã ghi đúng nguồn ứng viên trong kế hoạch. Lead cần giữ đúng nguồn khi chạy; PO không đưa file ứng viên lên main hoặc chọn lệnh ghi đè GO cũ. |

Các điều kiện **5 câu, ≤300đ, hồ sơ Chung, nhìn tắt, Haiku 5.5/240 token, PC HOLD trả tiền, thu usage trước/sau và đối soát ±10%** được giữ. Đọc/cập nhật tài liệu không xác nhận APK đã cài, key đã nhập, GO file đã đặt, drain đã sạch hay buổi chạy đã xảy ra. Không có lệnh thiết bị/GET nào được thực thi trong lần rà này.
