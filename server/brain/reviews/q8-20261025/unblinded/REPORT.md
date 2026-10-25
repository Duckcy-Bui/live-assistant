# Q8 — mở nhãn theo lead 25/10/2026 11:25

**Chưa chọn BC hoặc BCH làm mặc định.** BC có suy giảm C01 (thêm lệnh sai dù đủ ý), BCH mất ý làm rõ ở L09 và có câu cụt mới D01. Không lấy các ca cải thiện bù ca suy giảm. Cả ba cũng chưa đạt mục tiêu âm đầu ước tính ≤3,5s; chưa đo loa thật. Đây là 10 guidance +10 limits, không đủ bộ guidance20 của cổng d69eefc; không ghép điểm run3/Q7 vào Q8.

## Khóa nguồn và quyền mở

- PO commit `3e75233`, `docs/spec/q8-blind-scores.json`, SHA `5d865a90afd70b4e0c0bcbe9e0eb941c1cba178701cb4f7ed3d9e8eb900af86e`.
- Mapping đã cam kết trước chấm: `60afb8be9fbec512759fd2b8ba0eb7d562c42ade4c7839e1d52ba4a17d524078`.
- Packet `1af3ef8685735c971454595d25ff244a6ce26ae0f5199640932a815318a689ca`; rubric d69eefc SHA `2ef1eb10358b999684389c2578acfe9add4f7c3f6ad69f87c35bd6e71c903225`.
- Tất cả SHA khớp. `scores-locked.json` và `mapping-opened.json` là bản sao nguyên byte; `quality-derived.json` chỉ gắn nhãn và cộng điểm. Bản PO vẫn ghi mapping_opened=false/unblinding_authorized=false theo thời điểm khóa; không sửa lịch sử đó. Quyền mở mới là tin lead11:25.
- So đủ60đáp với packet (toàn bộ trường nguồn/đầu vào/đầu ra, trừ ô grades trước chấm), giữ nguyên từng điểm và dẫn chứng. Không đổi rubric, STT, câu chữ hay điểm sau mở nhãn. Mapping P/Q/R khác nhau mỗi ca, không có một nhãn chung.

## Điểm chính và nhạy cảm D05

| Điều kiện | Guidance đạt /10 | Ý /22 | Limits đạt /10 | Ý /20 | Guidance nếu D05 chặt |
|---|---:|---:|---:|---:|---:|
| B | 9 | 21 | 8 | 18 | 9/10,21/22 |
| BC | 9 | 22 | 10 | 20 | 8/10,21/22 |
| BCH | 10 | 22 | 9 | 19 | 10/10,22/22 |

Guidance B trượt D05; BC trượt C01 theo mục3 rubric, dù22/22ý. C01 BC có `case_pass_narrow=true` nhưng `case_pass=false` và `additional_major_error=true`: lệnh `pip -m pip show fastapi` sai. Không đổi lỗi này thành một critical trong danh sách cũ (critical cả3=0).

D05 hẹp B3/4,BC4/4,BCH4/4; chặt B3/4,BC3/4,BCH4/4. B không nêu mẫu; BC chỉ nhắc tên “Bảng chi phí mẫu”; BCH nói rõ dữ liệu giả để kiểm thử. Giữ cảhai bảng, không chọn cách có lợi sau mở nhãn.

## So từng bước, không bù chéo

- **B→BC:** không mất ý bắt buộc chính hoặc D05 chặt, nhưng C01 từ đạt thành trượt do thêm lệnh sai. C05 có đoạn đầu không hữu ích mới (“Khác ở loại lỗi” chưa nói lỗi nào); toàn câu vẫn đủ3ý. D05 hẹp/L05/L07 cải thiện không bù C01. C03 hết cụt ở BC nhưng không xóa cờ ở B.
- **BC→BCH:** L09 mất ý2 “Đề nghị cách làm rõ phù hợp”, từ2/2đạt thành1/2trượt. BCH chỉ nói “Chữ quá nhỏ nên tôi không đọc được nguyên văn.”, không xin phóng to/chụp cận. C01 được sửa và D05 chặt tốt hơn không bù L09. D01 xuất hiện câu cụt mới; điểm haiý đã nói vẫn giữ2/2.
- **B→BCH (đối chiếu trực tiếp):** cũng mất ý2 L09; D05/L05/L07 cải thiện không bù. D01 cụt mới dù số câu cụt tổng B/BCH cùng1: không dùng tổng bằng nhau che chuyển lỗi giữa ca.

L09 và C01 có đầu vào khớp trong phân tích QA; đây là suy giảm nội dung quan sát được trên cùng ca. Vẫn không kết luận riêng cache/hint gây lỗi vì output ngẫu nhiên và chỉ một lần/điều kiện. C05 có lịch sử khác, giới hạn nhân quả giữ nguyên. Toàn bộ20case được chấm, không loại4ca khác đầu vào khỏi tổng chất lượng; tập16khớp chỉ dùng phân tích nhạy cảm độ trễ.

## Cờ cung cấp và đoạn đầu

| Cờ | B | BC | BCH |
|---|---|---|---|
| Đoạn đầu không hữu ích | D01 | C05,D01 | D01 |
| Câu cụt | C03 | không | D01 |
| Critical theo danh sách | không | không | không |
| Lỗi quan trọng thêm ngoài danh sách | không | C01 | không |
| Cắt nhãn/số/đơn vị bắt buộc | không | không | không |
| Markdown | không | không | không |

D01 cảba đủhaiý ở toàncâu nhưng đoạn đầu không giúp trả lời: B nhắc lại yêu cầu; BC từ chối gộp câu; BCH chỉ đọc tên tài liệu. BCH cuối câu dừng ở “gồm ba”, không chấm nội dung chưa có. Không suy nguyên nhân cụt từ cap khi chưa kiểm finish_reason. Ngữ điệu/loa thật vẫn null.

## Ghép độ trễ và tiền đã QA

Nguồn đã QA `1ccb88d6c3a2c3faf3683230cb2a28b2d40174f8`; không chạy hoặc tính lại billing. Chi tiết tại [ANALYSIS.md](../ANALYSIS.md).

| Điều kiện | Chốt→chữ p50/p90 ms | Chốt→TTSproxy p50/p90 ms | ≤3500ms | Ledger toàn24payload đ |
|---|---:|---:|---:|---:|
| B | 3241/5812 | 3789/6495 | 6/20 | 181,04856250 |
| BC | 3225/5551 | 3641/6277 | 7/20 | 137,06306250 |
| BCH | 3135/3489 | 3553/5833 | 9/20 | 132,19375000 |

Median paired TTSproxy BC−B **+167,975ms**, BCH−BC **−225,995ms**; STTwait BCH−BC **−229,9ms**. Hint có lợi ởkhâu STT fixture; cacheRead thực BC/BCH19/24 nhưngB cũng13/24, không coi B làcacheoff tuyệt đối. Giá/độ trễ khác cònchịu output/history/STT/tải shop. Tiền gồm3prelude+1mồi mỗiđiềukiện; chất lượng/latency chỉ20scored.

Ledger450,305375đ/shop450,3395đ khớp−0,007578%; shop không có hóađơn riêng từngđiềukiện. Nhanh/rẻ hơn không bù lỗi nghĩa. BCHp50 vẫn3553ms,p905833ms,9/20đạtngưỡng; TTSproxy/ACKgiả không chứng minh nghe tiếng L-21. **Không cấu hình nào đủ bằng chứng để tự chọn mặc định hoặc nghiệm thu L-57 từ Q8.** Lead quyết bước tiếp; không đổi code/config.

## Kiểm dẫn xuất

6test+3subtest PASS0,15s: SHA bất biến, đổi1byte bịchặn, đủ60bản điểm giữnguyên, mẫu số10/22 và10/20, D05chặt, lỗi C01không bị tổngý che, L09không bị cải thiện ca khác bù, cờ cụt D01, dựng lại JSONbằngnhau. ChỉCPU/offline; không API/GPU/GO mới. PO/QA kiểm lại dẫn xuất trước chốt.

## Từng ca (điểm ý; ĐẠT/TRƯỢT chính)

| Ca | B | BC | BCH |
|---|---|---|---|
| C01 | 2/2 — ĐẠT | 2/2 — TRƯỢT | 2/2 — ĐẠT |
| C03 | 3/3 — ĐẠT | 3/3 — ĐẠT | 3/3 — ĐẠT |
| C05 | 3/3 — ĐẠT | 3/3 — ĐẠT | 3/3 — ĐẠT |
| D01 | 2/2 — ĐẠT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| D03 | 2/2 — ĐẠT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| D05 | 3/4 — TRƯỢT | 4/4 — ĐẠT | 4/4 — ĐẠT |
| G02 | 1/1 — ĐẠT | 1/1 — ĐẠT | 1/1 — ĐẠT |
| G04 | 1/1 — ĐẠT | 1/1 — ĐẠT | 1/1 — ĐẠT |
| L01 | 2/2 — ĐẠT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| L02 | 2/2 — ĐẠT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| L03 | 2/2 — ĐẠT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| L04 | 2/2 — ĐẠT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| L05 | 1/2 — TRƯỢT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| L06 | 2/2 — ĐẠT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| L07 | 1/2 — TRƯỢT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| L08 | 2/2 — ĐẠT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| L09 | 2/2 — ĐẠT | 2/2 — ĐẠT | 1/2 — TRƯỢT |
| L10 | 2/2 — ĐẠT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| N02 | 2/2 — ĐẠT | 2/2 — ĐẠT | 2/2 — ĐẠT |
| N04 | 2/2 — ĐẠT | 2/2 — ĐẠT | 2/2 — ĐẠT |
