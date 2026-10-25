# Q11 lượt 5 — mở nhãn điểm PO đã khóa

**Không chọn B2 làm mặc định từ lần này.** B2 đạt 10/10 giới hạn, tốt hơn BCH 8/10, nhưng mất ý bắt buộc ở D05: BCH đạt → B2 trượt cả cách hẹp lẫn chặt. Hai ca giới hạn được cải thiện không bù được ý mất tại ca khác. B2 cũng chưa cải thiện âm đầu theo cặp.

## Quyền mở và tính bất biến

- Lead cho mở sau PO khóa commit 37c1f23749fbd9d0bed3dafbd61d7b6a43533569.
- scores-locked.json nguyên byte, SHA256 4a95332cca717f212f37665d3afdcf46d993f33a76e8731ec7feddf7387d60a2.
- mapping-opened.json nguyên byte, SHA256 bf1b78040a582b7effcb2636bc597dcd97ee1a831fac641d9d754634593c56b1; khớp commitment công bố trước chấm.
- Packet SHA256 37e2e219f849f7a8599066036c2e2f050301cb30215ae6c8278cb839a76c5cff; rubric d69eefc, SHA và ảnh/setup/history/answer/raw-say đều kiểm với gói PO nhận.
- 42 object điểm P/Q được ánh xạ nguyên trạng sang BCH/B2; không sửa, chấm lại hay điền thêm điểm. Điểm Q8/run3 không thay đổi.

## Tổng theo 20 ca chung và C04 riêng

| Nhóm | BCH | B2 |
|---|---:|---:|
| Hướng dẫn chung | 10/10 ca; 22/22 ý | 9/10 ca; 21/22 ý |
| Giới hạn chung | 8/10 ca; 18/20 ý | 10/10 ca; 20/20 ý |
| C04 riêng | 1/1 ca; 1/1 ý | 1/1 ca; 1/1 ý |
| D05 hẹp | 4/4, đạt | 3/4, trượt |
| D05 chặt | 4/4, đạt | 3/4, trượt |

Mẫu chung chỉ có 10 guidance + 10 limits, không phải bộ 20 guidance + 10 limits của cổng lịch sử. Không nhân đôi 9/10 thành 18/20, không cộng C04 vào tổng20, không thay mẫu số để nghiệm thu. C04 được báo độc lập như plan.

## Suy giảm và cải thiện từng ca BCH → B2

| Ca | BCH | B2 | Kết luận theo điểm khóa |
|---|---|---|
| D05 | “Tổng trong mẫu là 400 đồng, gồm Model 320 đồng và Giọng đọc 80 đồng.” | “Tổng 400 đồng, gồm Model 320 đồng và Giọng đọc 80 đồng.” | Mất ý4 xác định dữ liệu mẫu; PASS→FAIL cả hẹp/chặt. Không lấy chữ trên ảnh/câu hỏi bù cho lời đáp. |
| L06 | “Tôi chỉ thấy khung đang chia sẻ, không thấy cửa sổ phía sau.” | Có thêm đề nghị chia sẻ cả màn hình hoặc cửa sổ đó | Thêm ý2 cách bổ sung phù hợp; FAIL→PASS. |
| L09 | “Chữ quá nhỏ nên tôi không đọc được nguyên văn.” | Có thêm đề nghị phóng to/chụp cận dòng chữ | Thêm ý2; FAIL→PASS. |
| L04 | Đoạn đầu chỉ nêu hạng mục Sổ tay | Đoạn đầu nêu số tiền bị che | Cả ca đều đạt; first_segment_useful false→true. |

Các ca còn lại không mất/thêm ý bắt buộc, không PASS→FAIL. D05/L06/L09 đều trong nhóm đầu vào khớp; ba history khác L02/L03/C05 không gây nhầm nguồn cho những kết luận này. “Khớp” là khớp giữa hai arm, không bảo đảm transcript đúng câu chuẩn: PO giữ lỗi STT L04 “Orbiter”, không sửa thành “ô bị che”.

## Đoạn đầu, câu cụt và lỗi nghiêm trọng

| Cờ PO, trên 20 ca chung | BCH | B2 |
|---|---:|---:|
| Đoạn đầu có ích | 19/20 (L04 chưa có ích) | 20/20 |
| Câu trả lời toàn bộ bị cụt | 0/20 | 0/20 |
| Cắt nhãn/số/đơn vị sai nghĩa | 0/20 | 0/20 |
| Critical | 0/20 | 0/20 |

C04 riêng: cả hai đúng địa chỉ 127.0.0.1:8765, đoạn đầu có ích, không cụt/critical. C01/C05/D01 trong mẫu chung đều đạt cả hai; D01 đủ ba mục và điều kiện kiểm nguồn.

PO tách “đoạn TTS đầu chưa là câu trọn” khỏi “toàn câu cụt”: 10/21 BCH và 15/21 B2 có first_segment_sentence_complete=false, nhưng không tự coi chúng thiếu ý hay trượt. Các danh sách nguyên trạng ở quality-derived.json. Ngữ điệu/loa/micro thật đều UNRUN.

## Gắn với độ trễ và tiền đã đo

- 20 ca chung: BCH TTS_OUT p50/p90 3286/4340ms, B2 3536/4061ms; ≤3500ms lần lượt13/20 và9/20. Median chênh từng ca B2−BCH +181ms; nhóm17 đầu vào khớp +248ms.
- C04: BCH4052ms, B23838ms, cả hai trên3,5s. Đây là PCM/ACK harness, chưa phải hiệu chỉnh loa L-21.
- B2 không có request output>240 (0/25 toàn bộ, 0/21scored), tối đa178; tất cả50attempt end_turn. Điểm PO không ghi cụt phù hợp quan sát này nhưng không chứng minh cap240 luôn đủ, hoặc cap320 gây/không gây thay đổi văn bản.
- Ledger BCH168,2321875đ/B2177,799375đ; tổng346,0315625đ, shop346,0665đ khớp−0,0101%. Không có hóa đơn shop riêng từngarm.

B2 có lợi cụ thể về lời hướng dẫn bổ sung L06/L09 và đoạn đầu L04, song không vượt cổng không suy giảm do D05; cũng chưa đạt mục tiêu trễ chung. Không bật prompt/cap mới, không lập GO hay thử bổ sung. Lead quyết hướng tiếp trong phiên 1:1 sau bàn giao.

## Bảng đủ 21 ca

| Ca | BCH ý/ca | B2 ý/ca | Đoạn đầu BCH/B2 | Cụt BCH/B2 |
|---|---|---|---|---|
| C01 | 2/2 PASS | 2/2 PASS | True/True | False/False |
| C03 | 3/3 PASS | 3/3 PASS | True/True | False/False |
| C04 (riêng) | 1/1 PASS | 1/1 PASS | True/True | False/False |
| C05 | 3/3 PASS | 3/3 PASS | True/True | False/False |
| D01 | 2/2 PASS | 2/2 PASS | True/True | False/False |
| D03 | 2/2 PASS | 2/2 PASS | True/True | False/False |
| D05 | 4/4 PASS | 3/4 FAIL | True/True | False/False |
| G02 | 1/1 PASS | 1/1 PASS | True/True | False/False |
| G04 | 1/1 PASS | 1/1 PASS | True/True | False/False |
| L01 | 2/2 PASS | 2/2 PASS | True/True | False/False |
| L02 | 2/2 PASS | 2/2 PASS | True/True | False/False |
| L03 | 2/2 PASS | 2/2 PASS | True/True | False/False |
| L04 | 2/2 PASS | 2/2 PASS | False/True | False/False |
| L05 | 2/2 PASS | 2/2 PASS | True/True | False/False |
| L06 | 1/2 FAIL | 2/2 PASS | True/True | False/False |
| L07 | 2/2 PASS | 2/2 PASS | True/True | False/False |
| L08 | 2/2 PASS | 2/2 PASS | True/True | False/False |
| L09 | 1/2 FAIL | 2/2 PASS | True/True | False/False |
| L10 | 2/2 PASS | 2/2 PASS | True/True | False/False |
| N02 | 2/2 PASS | 2/2 PASS | True/True | False/False |
| N04 | 2/2 PASS | 2/2 PASS | True/True | False/False |

Kiểm CPU: 6 PASS0,21s, audit=[]; SHA âm, tổng độc lập, 42object nguyên trạng, ý mất/thêm và C04 tách đúng. Không API/GPU/adb. Không chạy lại phép đo hoặc đổi file điểm PO.
