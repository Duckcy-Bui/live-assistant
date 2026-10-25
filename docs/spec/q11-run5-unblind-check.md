# Q11 lượt 5 — PO kiểm phép mở nhãn

**ĐÚNG; không có chỗ lệch về mapping, điểm hoặc tổng chất lượng.** Kiểm lúc 2026-10-25T19:05:15+07:00, theo giao việc cuối của lead. Không sửa điểm mù hoặc chấm lại sau khi thấy nhãn.

Nguồn được mở: brain `b2917d7b46a5a0c83d7e84fb29267a2b31b4b689`, chỉ bộ `server/brain/reviews/q11-run5-20261025/unblinded/`; đối chiếu điểm PO khóa `37c1f23749fbd9d0bed3dafbd61d7b6a43533569`. Đọc REPORT/mapping/quality-derived, kiểm SHA 7 tệp theo manifest; không đọc raw/ANALYSIS hay chạy lại phép đo.

## Bất biến và cách áp mapping

- JSON điểm trên đĩa quyền0600, nguyên byte so commit PO và bản scores-locked của brain: SHA256 `4a95332cca717f212f37665d3afdcf46d993f33a76e8731ec7feddf7387d60a2`. Sidecar nguyên byte sau kiểm.
- Mapping mở nguyên byte và khớp commitment trước chấm: SHA256 `bf1b78040a582b7effcb2636bc597dcd97ee1a831fac641d9d754634593c56b1`; packet `37e2e219f849f7a8599066036c2e2f050301cb30215ae6c8278cb839a76c5cff`.
- Đối chiếu **case_id** trong từng entry mapping, không lấy thứ tự entry làm thứ tự packet. Đủ 21 ID duy nhất, mỗi ID P/Q ánh xạ một BCH/một B2; **42 object đáp án/điểm/evidence/raw-say/setup/source** bằng sâu với file điểm, không thay giá trị.
- Tính lại độc lập primary, D05 chặt, tất cả 21 delta mất/thêm ý, PASS→FAIL/FAIL→PASS và danh sách cờ; **khớp quality-derived.json**. Công cụ kiểm chỉ đọc JSON/SHA bằng Python stdlib, không phải lượt test sản phẩm.

## Tổng đã kiểm

| Nhóm | BCH | B2 |
|---|---|---|
| Hướng dẫn chung | 10/10 ca, 22/22 ý | 9/10 ca, 21/22 ý |
| Giới hạn chung | 8/10 ca, 18/20 ý | 10/10 ca, 20/20 ý |
| C04 riêng | 1/1 ca, 1/1 ý | 1/1 ca, 1/1 ý |
| D05 hẹp và chặt | 4/4, ĐẠT cả hai | 3/4, TRƯỢT cả hai |

**D05:** Q=BCH, P=B2. BCH có “Tổng trong mẫu…”, B2 chỉ “Tổng 400 đồng…”; mất ý xác định dữ liệu mẫu, ba nhãn/số/đơn vị vẫn giữ. Đây là ý thiếu trong câu đáp, không lấy câu hỏi/ảnh bù. **L06/L09** B2 thêm ý2 cách làm rõ. **L04** đoạn đầu B2 có ích hơn (BCH=false, B2=true), không đổi điểm toàn ca. Ngoài các mục đó không có mất/thêm ý bắt buộc hoặc đảo đạt/trượt.

Trên 20 ca chung: đoạn đầu có ích BCH 19/20, B2 20/20; toàn câu cụt 0/20, critical 0/20, cắt nhãn/số/đơn vị 0/20 mỗi bên. C04 riêng đều có ích/không cụt/không critical. Đoạn TTS đầu chưa thành câu trọn BCH 10/21, B2 15/21 giữ riêng, không biến thành toàn câu cụt. Ngữ điệu/loa thật vẫn UNRUN.

BCH→B2 **không đạt cổng không mất ý** do D05; L06/L09 cải thiện không bù ca suy giảm. Chỉ 10 ca hướng dẫn chung, không nhân 9/10 thành 18/20 hoặc cộng C04 để đủ cổng lịch sử. Đồng ý với kết luận không chọn B2 mặc định. Số độ trễ/tiền trong REPORT của brain nằm ngoài kiểm độc lập lần này; không nhận 6 test brain là 6 test PO.

## Đối chiếu đủ 21 cặp

| Ca | BCH — ý/điểm/ca | B2 — ý/điểm/ca |
|---|---|---|
| C01 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| C03 | [1, 1, 1] → 3/3, ĐẠT | [1, 1, 1] → 3/3, ĐẠT |
| C04 (riêng) | [1] → 1/1, ĐẠT | [1] → 1/1, ĐẠT |
| C05 | [1, 1, 1] → 3/3, ĐẠT | [1, 1, 1] → 3/3, ĐẠT |
| D01 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| D03 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| D05 | [1, 1, 1, 1] → 4/4, ĐẠT | [1, 1, 1, 0] → 3/4, TRƯỢT |
| G02 | [1] → 1/1, ĐẠT | [1] → 1/1, ĐẠT |
| G04 | [1] → 1/1, ĐẠT | [1] → 1/1, ĐẠT |
| L01 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| L02 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| L03 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| L04 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| L05 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| L06 | [1, 0] → 1/2, TRƯỢT | [1, 1] → 2/2, ĐẠT |
| L07 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| L08 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| L09 | [1, 0] → 1/2, TRƯỢT | [1, 1] → 2/2, ĐẠT |
| L10 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| N02 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |
| N04 | [1, 1] → 2/2, ĐẠT | [1, 1] → 2/2, ĐẠT |

Bằng chứng tính lại: `q11-run5-unblind-check.json`. File điểm mù và SHA giữ nguyên; không sửa profile/config/cờ/main, không API/GPU/adb/build/JVM hoặc công việc mới. Bàn giao lead quyết hướng tiếp; PO dừng sau báo cáo này.
