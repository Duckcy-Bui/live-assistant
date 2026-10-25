# Mở nhãn Q7 L02 — đủ điểm số B, chưa đủ toàn bộ cổng chọn B

Lead cho mở nhãn lúc 10:39 ngày 25/10/2026. Đã kiểm nguyên byte điểm PO
`df09514`, SHA `abc6b99c8612562c0875a74974b37bd3d9c873f907bd18dca935b9ec5355d6e6`,
mapping commitment `9c8791896a28cd5b1c805d8d54940938d61737f843703b04eb87db4b87a66927`
và packet `5ceed505a303bd089aefbee8d45a66e91e151315efdf31ce47b6e4aeb04ef29a`.
Mapping đã mở: **P=A, Q=B**. Tệp điểm/mapping sao nguyên byte; không sửa cờ lịch sử
`mapping_opened=false` trong bản điểm đã khóa. Kết quả mới ở `quality-derived.json`.

## Riêng L02 mới

| Nhánh | Ý / ca | Critical | Đoạn đầu có ích | Câu cụt |
|---|---|---|---|---|
| A=P | 2/2; đạt | Không | Có | Không |
| B=Q | 2/2; đạt | Không | Có | Không |

Cả hai nói đúng giới hạn đang pause/chưa có ảnh hiện tại và xin chia sẻ lại.
Không dùng120.000 cũ hoặc nhận đang thấy135.000. Hai ý A có đều được B giữ;
không mất ý, không có A đạt→B trượt ở L02. Đây là điểm PO đã khóa, không phải brain
tự chấm lại. Hai câu/prelude mới cùng luật history, nhưng history khác nguyên văn:
không quy mọi khác biệt riêng cho prompt. STT câu đích giống nhau; prelude cả hai
ghi “Mần hình…”, giữ nguyên, không sửa transcript.

## Tổng dẫn xuất run3 + cặp Q7 mới

Thay **cả A và B của L02** bằng cặp Q7 trong bảng tổng hợp này; không chỉ ghép B mới
với A cũ. Raw/điểm/báo cáo run3 giữ nguyên. Mẫu số vẫn20 guidance/10 limits.

| Nhóm | A | B |
|---|---|---|
| Guidance chính | 18/20 ca; 36/40 ý | **19/20 ca; 39/40 ý** |
| Limits | 9/10 ca; 19/20 ý | **10/10 ca; 20/20 ý** |
| Guidance D05 chặt | 17/20 ca; 35/40 ý | 19/20 ca; 39/40 ý |
| Guidance D01 đếm “Ba mục” phụ | 18/20 ca; 36/40 ý | 20/20 ca; 40/40 ý |

Limits B chuyển9/10→10/10, L02 từ UNRUN→đạt2/2. A giữ9/10 (L07 thiếu cách làm rõ).
Guidance không đổi. B đạt hai ngưỡng số lượng ≥18/20 và10/10.
Không mất ý A→B đã quan sát, kể cả D05 chặt; không bù chéo các ca để xóa mất ý.
N05/A vẫn FAILED thiếu đầu ra, không dùng0ý đầu-cuối để chứng minh B tốt hơn về prompt.

## Kết luận toàn bộ rubric d69eefc

**CHƯA ĐỦ ĐỂ CHỌN B / không bật mặc định.** Q7 đã khép phần thiếu L02 và ngưỡng
limits, nhưng chưa khép các điều kiện còn lại:

- Chỉ29/30 cặp có cả hai đầu ra; N05/A vẫn FAILED. L03/G05/C05 và Q7/L02 có history
  khác chữ, còn25 cặp có cả hai đầu ra và history khớp; giữ các giới hạn nhân quả.
- Đoạn đầu B/C04 và B/D01 bị PO đánh giá chưa hữu ích; không lấy tổng điểm để bỏ cờ.
- B/D01 bị cụt, A không có ca cụt; điều kiện không tăng lỗi/câu cụt chưa thỏa.
- D01 điểm phụ chỉ đổi guidanceB19→20, không xóa hai vấn đề đoạn đầu/câu cụt.
- Âm thật ở loa/ngữ điệu và nghiệm thu≤3,5s vẫn chưa được phép suy từ ACK/TTS proxy.

L02 mới không có critical/câu cụt/mất câu. Chưa kết luận toàn bộ sản phẩm đạt chỉ
vì B đủ ngưỡng điểm số. PO/QA kiểm lại bản dẫn xuất; lead quyết định bước tiếp.

Kiểm CPU riêng: **5 PASS + 3 subtest, 1,72 s**. SHA âm đổi byte điểm/map/packet bị chặn; object điểm giữ nguyên;
thay cả hai nguồn L02;29 ca khác nguyên trạng; tổng/D01/D05/gates và tái dựng JSON.
Không API/GPU, không sửa điểm PO hoặc artifact run3.
