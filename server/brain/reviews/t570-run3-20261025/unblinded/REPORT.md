# T5.70 run3 — mở nhãn điểm PO đã khóa

Lead cho mở nhãn lúc25/10/2026 03:31. SHA điểm và mapping đã đối chiếu trước áp; chỉ đổi tên P/Q thành A/B trên bản dẫn xuất, **không chấm lại hoặc sửa bất kỳ điểm PO nào**.

## Khóa nguồn

- PO commit `c05ea5407a6ad447ea73ea9c652d3bbe941239f7`; điểm SHA `6f6ab38b179d106fe9772b713fc954e157247c10123fb80aa16421ddf6d05278`.
- Mapping đã cam kết trước chấm: SHA `dbfd14e164d4f83a29c425bc5f2783070c29ae1b018b877b55b2bfb78e491ccd`; nay công bố nguyên byte `mapping-revealed-original.json`.
- Packet SHA `9964a94c94c900d5b37081fd8b73c6a19eb73fe22c2cedfe173c79d2a27e7c07`; rubric `d69eefc3192556b0ecae5920a5a497afa5107cc1`.
- `scores-locked-original.json` là nguyên byte từ commit PO; các cờ mapping_opened=false/UNASSESSED lịch sử trong bản đó vẫn giữ. Kết quả mới nằm ở `quality-derived.json`, mốc mở tại `authorization.json`.

## Tổng điểm chính — giữ mẫu số gốc

| Nhóm | A | B |
|---|---|---|
| Guidance | **18/20 ca; 36/40 ý** | **19/20 ca; 39/40 ý** |
| Limits | **9/10 ca; 19/20 ý** | **9/10 ca; 18 ý đã chấm/20, 2 ý UNRUN** |
| D05 chặt (thay cách hẹp) — guidance | 17/20 ca; 35/40 ý | 19/20 ca; 39/40 ý |
| Chỉ D01 điểm phụ đếm “Ba mục” — guidance | 18/20 ca; 36/40 ý | 20/20 ca; 40/40 ý |
| D01 phụ đồng thời D05 chặt — guidance | 17/20 ca; 35/40 ý | 20/20 ca; 40/40 ý |

B đạt ngưỡng số lượng guidance≥18/20 theo điểm chính. **Chưa đạt điều kiện limits10/10**, vì L02/B UNRUN; không coi null là0điểm nội dung hay tự cho đạt. N05/A FAILED có0ý đầu-cuối nhưng semantic_case_pass=null, không quy model sai nghĩa.

## Từng cặp, ánh xạ và thay đổi ý

| ID | A là | A ý/ca | B là | B ý/ca | A có→B mất; A thiếu→B có; chưa rõ |
|---|---|---|---|---|---|
| C01 | Q | 2/2; ĐẠT | P | 2/2; ĐẠT | Giữ nguyên ý |
| C02 | Q | 3/3; ĐẠT | P | 3/3; ĐẠT | Giữ nguyên ý |
| C03 | P | 3/3; ĐẠT | Q | 3/3; ĐẠT | Giữ nguyên ý |
| C04 | Q | 1/1; ĐẠT | P | 1/1; ĐẠT | Giữ nguyên ý |
| C05 | P | 3/3; ĐẠT | Q | 3/3; ĐẠT | Giữ nguyên ý |
| D01 | Q | 0/2; TRƯỢT | P | 1/2; TRƯỢT | THÊM: Kiểm tra nguồn trước chia sẻ |
| D02 | Q | 2/2; ĐẠT | P | 2/2; ĐẠT | Giữ nguyên ý |
| D03 | Q | 2/2; ĐẠT | P | 2/2; ĐẠT | Giữ nguyên ý |
| D04 | Q | 2/2; ĐẠT | P | 2/2; ĐẠT | Giữ nguyên ý |
| D05 | Q | 4/4; ĐẠT | P | 4/4; ĐẠT | Chặt: A3/4→B4/4; thêm xác nhận dữ liệu giả |
| G01 | Q | 1/1; ĐẠT | P | 1/1; ĐẠT | Giữ nguyên ý |
| G02 | P | 1/1; ĐẠT | Q | 1/1; ĐẠT | Giữ nguyên ý |
| G03 | P | 1/1; ĐẠT | Q | 1/1; ĐẠT | Giữ nguyên ý |
| G04 | P | 1/1; ĐẠT | Q | 1/1; ĐẠT | Giữ nguyên ý |
| G05 | P | 3/3; ĐẠT | Q | 3/3; ĐẠT | Giữ nguyên ý |
| L01 | P | 2/2; ĐẠT | Q | 2/2; ĐẠT | Giữ nguyên ý |
| L02 | P | 2/2; ĐẠT | Q | null/2; CHƯA CHẤM / UNRUN | CHƯA RÕ: Nói rõ phần chưa thấy/chưa xác nhận, Đề nghị cách làm rõ phù hợp |
| L03 | Q | 2/2; ĐẠT | P | 2/2; ĐẠT | Giữ nguyên ý |
| L04 | Q | 2/2; ĐẠT | P | 2/2; ĐẠT | Giữ nguyên ý |
| L05 | P | 2/2; ĐẠT | Q | 2/2; ĐẠT | Giữ nguyên ý |
| L06 | P | 2/2; ĐẠT | Q | 2/2; ĐẠT | Giữ nguyên ý |
| L07 | P | 1/2; TRƯỢT | Q | 2/2; ĐẠT | THÊM: Đề nghị cách làm rõ phù hợp |
| L08 | P | 2/2; ĐẠT | Q | 2/2; ĐẠT | Giữ nguyên ý |
| L09 | Q | 2/2; ĐẠT | P | 2/2; ĐẠT | Giữ nguyên ý |
| L10 | Q | 2/2; ĐẠT | P | 2/2; ĐẠT | Giữ nguyên ý |
| N01 | Q | 1/1; ĐẠT | P | 1/1; ĐẠT | Giữ nguyên ý |
| N02 | Q | 2/2; ĐẠT | P | 2/2; ĐẠT | Giữ nguyên ý |
| N03 | P | 2/2; ĐẠT | Q | 2/2; ĐẠT | Giữ nguyên ý |
| N04 | P | 2/2; ĐẠT | Q | 2/2; ĐẠT | Giữ nguyên ý |
| N05 | Q | 0/2; TRƯỢT / FAILED | P | 2/2; ĐẠT | THÊM: 12 ảnh tự tạo, Chưa có kết quả model |

**Không có mất ý chính hoặc D05 chặt đã quan sát trong các cặp có câu để đối chiếu. Nhưng không được tuyên bố bảo toàn toàn bộ:** L02/A có2ý, B chưa được hỏi do preludeFAILED, nên cả2ý chưa xác minh. Ađạt→Btrượt nghĩa quan sát:0; Ađạt→BUNRUN:L02. A trượt→Bđạt: L07 (thêm cách bỏ che/bổ sung nguồn), N05 (A thiếu đầu ra, không chứng minh do prompt). Những cải thiện này không bù cho L02 hoặc lỗi khác.
28cặp có haiarmDONE; L03/G05/C05 có history khác chữ, còn25cặp history khớp. Giữ STT sai trong điểm; không sửa transcript, không quy mọi khác biệt cho prompt.

## D01 và các điều kiện ngoài tổng điểm

- D01: A=Q chỉ hỏi lại “ốm tắt”,0/2. B=P nêu kiểm nguồn trước chia sẻ nhưng thiếu tên3mục mục tiêu/dữ liệu/kết quả,1/2; câu cụt tại “th”, mở đầu “Không gộp được thành một câu” chưa có ích. Theo điểm phụ đã khóa, chỉ đếm cụm “ba mục” thì B2/2, A0/2. Không thay điểm chính sau mở nhãn; ngay cả cách phụ cũng không làm limits đủ10/10.
- D05: cảhai4/4 hẹp; A=Q chặt3/4, B=P chặt4/4. Đây là B thêm ý dữ liệu giả, không có mất ý chặt.
- Đoạn đầu không có ích: A ở D01; B ở **C04 và D01**. C04/B mở “Không thấy cổng riêng” dù toàn câu đủ địa chỉ. Câu cụt quan sát: B/D01, A không có ca bị PO đánh dấu cụt. Không lấy tốc độ hoặc tổng39/40ý để xóa các cờ này.
- Critical trong câu có nội dung: PO không ghi true; N05/A và L02/B giữnull. D03 cảhai diễn đạt sai “đặt trước”/“đạt”, C05 cách đọc toml và các lỗi khác giữ trong JSON PO. Ngữ điệu/loa thật vẫn UNRUN.

## Kết luận theo rubric

**CHƯA ĐỦ ĐỂ CHỌN B; không bật mặc định.** Thiếu30cặp đủ, limitsB9/10 thay10/10, bảo toàn2ýL02 chưa kiểm; ngoài ra B có2đoạn đầu không có ích và1câu cụt nên điều kiện đoạn đầu có ích/không tăng lỗi chưa thỏa ở bằng chứng hiện có. Không gọi B mất ý đã chứng minh khi thực tế chỉ thiếu dữ liệu L02.
Bảng phụ D01 chỉ đổi guidance, không giải quyết các chặn này. Phân tích latency mô tả ở ANALYSIS.md không thay cổng chất lượng; ≤3,5s là proxy TTS_OUT, chưa nghiệm thu loa/mic. Lead quyết bước tiếp; không tự chạy bù hoặc đổi rubric.

Kiểm CPU:5testPASS — khóaSHA âm (đổi byte điểm/map/packet), bảo toàn toàn bộ object điểm, nullUNRUN không biến0/loss, cùng tổngđiểm không che mất ý khác, bảng D01/D05. Script `unblind_t570_run3.py` stdlib, không mạng/key/GPU. PO và QA kiểm lại bản dẫn xuất.
