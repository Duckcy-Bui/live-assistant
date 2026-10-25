# Q11 lượt 5 — B2 so với BCH, độ trễ và telemetry pha

**Chưa có bằng chứng B2 nhanh hơn ở âm đầu.** Trên20ca chung, median chênh lệch từng ca B2−BCH là+181ms; BCH đạt mốc TTS_OUT≤3,5s ở13/20, B2 ở9/20. Chất lượng chưa chấm; không chọn cấu hình mặc định.

Chỉ dùng lượt5 hoàn tất (42scored+6prelude+2mồi). C04 tách riêng, không thêm vào tổng20; không ghép lượt2–4. Raw/artifact ghim ở SHA256.json; phân tích/CSV ở analysis/. Mỗi ca/arm chỉ một mẫu, phân vị chỉ thăm dò. p50=median; p90=nearest-rank ceil(0,9n); không loại outlier theo độ trễ. Chênh theo cặp không phải hiệu hai median.

## 20 ca chung: 10 guidance + 10 limits, đều gửi phím

| Chỉ số p50 / p90 (ms) | Q8 BCH lịch sử | Q11 BCH | Q11 B2 |
|---|---:|---:|---:|
| Chốt → chữ đầu | 3135 / 3489 | 2726 / 3957 | 2815 / 3261 |
| Chốt → TTS_OUT (ước tính) | 3553 / 5833 | 3286 / 4340 | 3536 / 4061 |
| Chốt → playback giả | 3554 / 5834 | 3287 / 4341 | 3537 / 4062 |
| Chốt → request | 291 / 302 | 298 / 320 | 290 / 318 |
| Request → header | 2614 / 3140 | 2379 / 3692 | 2358 / 2633 |
| Header → chữ đầu | 11 / 344 | 8 / 304 | 97 / 511 |
| Chữ đầu → đoạn đầu sẵn sàng | 412 / 710 | 332 / 682 | 540 / 803 |
| Đoạn đầu → TTS_OUT | 137 / 144 | 161 / 168 | 141 / 163 |
| Chốt → STT xong | 269 / 286 | 258 / 279 | 261 / 278 |
| TTS_OUT≤3500ms | 9/20 | 13/20 | 9/20 |

TTS_OUT là mốc PCM đầu lấy khỏi hàng đợi ở server, chưa phải giờ loa phát thật; playback có ACK giả. device_roundtrip_ms=null; không nghiệm thu L-21/L-57 từ proxy này. Đoạn đầu có ích phải chờ PO chấm.

| Chênh theo ca B2−BCH (ms) | median | p90 |
|---|---:|---:|
| Chốt → chữ đầu | -41.1 | +585.8 |
| Chốt → TTS_OUT (ước tính) | +181.3 | +678.3 |
| Chốt → playback giả | +181.1 | +678.1 |
| Chốt → request | -3.3 | +23.3 |
| Request → header | +30.2 | +541.3 |
| Header → chữ đầu | +16.7 | +505.5 |
| Chữ đầu → đoạn đầu sẵn sàng | +124.2 | +456.1 |
| Đoạn đầu → TTS_OUT | -18.0 | +24.3 |
| Chốt → STT xong | -4.9 | +10.3 |

B2 đổi cả prompt lẫn max_tokens320 (control240): so hai cấu hình gộp, không tách nhân quả riêng chữ dặn hay cap. Median chờ đoạn đầu tăng124ms; median chờ sau gửi body tăng28ms. Không cộng các median thành median tổng.

## Đầu vào khớp và lịch sử Q8

L02/L03/C05 khác history_sha256 do câu trả lời prelude khác. STT/model/ảnh/prompt câu hỏi/setup khớp; system/cap khác là điều kiện thử đã chốt. 17cặp còn lại: BCH TTS p50/p90 3339 / 4800ms, B2 3513 / 4157ms; đạt≤3500 là11/17 và8/17. Median paired B2−BCH +247,6ms. Giữ cả3ca trong bảng20 và gói chấm; không sửa lịch sử.

Q8 BCH đủ20ca tương ứng; join theo case_id, không theo thứ tự. Q11 BCH−Q8 BCH median từng ca: âm đầu−179,7ms, chữ đầu−78,1ms, header−171,1ms. Cùng3history khác; trên17đầu vào khớp, âm đầu−253,7ms. Đây là đối chiếu lịch sử khác giờ/tải shop/cache/đáp án, không phải arm đồng thời; không quy cải thiện cho telemetry hay prompt. Q12 silence đổi5000→3000 nhưng bộ này gửi phím; source revision/cấu hình voice vẫn khác, không khẳng định bất biến runtime.

## Tách header bằng telemetry thật mới

50/50 attempt có10event: started/complete của connect_tcp, TLS, request_headers, request_body, response_headers; không failed. Bảng chỉ20scored/arm, mồi/prelude không vào phân vị.

| Pha p50 / p90 (ms) | BCH | B2 |
|---|---:|---:|
| Connect TCP (gồm DNS nếu backend làm) | 6 / 16 | 6 / 8 |
| TLS | 6 / 13 | 6 / 8 |
| Ghi body | 0 / 4 | 0 / 4 |
| Bắt đầu provider → ghi xong body | 15 / 33 | 14 / 19 |
| Ghi xong body → parse xong response headers | 2363 / 3677 | 2342 / 2598 |

Chờ sau gửi body chiếm median tỉ lệ từng request 99.32% BCH / 99.33% B2 của request→header. Kết nối/ghi body nhỏ trong run này; phần còn lại gồm chờ shop/upstream **và mạng**, không đo riêng queue/inference của shop. Không backfill pha cho request lỗi lượt2–4.

Header complete là parser nhận đủ header, không phải byte wire đầu; DNS không có mốc riêng. phase_elapsed dùng đồng hồ monotonic provider; event at_ms là engine. Ghép chốt→request+header+chữ+đoạn+TTS sai số tuyệt đối tối đa0,234ms, ghi từng dòng; không ép0. Median từng pha không có tính cộng.

## C04 riêng (n=1/arm)

| Chỉ số ms | BCH | B2 |
|---|---:|---:|
| Chốt → chữ đầu | 3421.3 | 3410.6 |
| Chốt → TTS_OUT (ước tính) | 4051.9 | 3838.2 |
| Chốt → playback giả | 4052.5 | 3838.9 |
| Chốt → request | 275.8 | 286.4 |
| Request → header | 3137.9 | 2984.1 |
| Header → chữ đầu | 7.5 | 139.9 |
| Chữ đầu → đoạn đầu sẵn sàng | 488.0 | 281.0 |
| Đoạn đầu → TTS_OUT | 142.6 | 146.6 |
| Chốt → STT xong | 254.0 | 267.4 |

C04 B2 âm đầu sớm hơn213,6ms nhưng cảhai>3500ms; n=1 không báo như phân vị quần thể. Chất lượng địa chỉ/đoạn đầu chờ PO riêng, không cộng vào10guidance của20ca chung.

## Output, cache, hint và tiền

| 25 payload/arm (21scored+3prelude+1mồi) | BCH | B2 |
|---|---:|---:|
| CacheRead requests | 16 | 16 |
| Token cacheRead | 37535 | 41155 |
| Token cacheWrite | 23856 | 25987 |
| Token output tổng | 2492 | 2367 |
| Output lớn nhất | 197 | 178 |
| Output>240 | 0/25 | 0/25 |
| Stop end_turn | 25/25 | 25/25 |
| Hint dùng lại ở scored | 21/21 | 21/21 |
| Ledger (đ) | 168,2321875 | 177,799375 |

Riêng B2 scored:0/21output>240; trên20ca chung0/20, C04 0/1. OutputB2 tối đa178; không request nào stop_reason=max_tokens. Không chứng minh cap240 luôn đủ hay cờ câu cụt bằng0: model có thể dừng tự nhiên mà nghĩa chưa trọn, cap cũng ảnh hưởng cách sinh. Không đổi mặc định từ số này.

CacheRead thực16/25 mỗiarm; history/prefix/output khác nên không quy chênh tiền cho riêng một thành phần. B2 thêm9,5671875đ (~5,69%) soBCH ở ledger. Shop chỉ đối soát tổng346,0665đ vs ledger346,0315625đ (−0,0101%), không có hóa đơn từngarm. Unknown mới0; unknown cũ giữ. Lead đã REVOKE/nhảslot theo tin saurun; RUN-REPORT.md/run-summary.json là snapshot nguyênbyte trướcREVOKE, giữ trạng thái lịch sử.

## Kiểm và dựng lại

10test CPU PASS0,91s; audit key/socket/data thật blocked_attempts=[] (audit.json), khôngGET/POST/GPU. Kiểm SHA raw, phân vị/delta độc lập, ghépID, phase thiếu/trùng/failed/order bịchặn, FAILED khôngthành0, C04tách, rebuildJSON/CSVbyteequal. Gói mù commit riêng; quality=UNASSESSED.

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m server.brain.reviews.analyze_q11_run5 --report-gz server/brain/reviews/q11-run5-20261025/result.json.gz --q8-gz server/brain/reviews/q8-20261025/result.json.gz --output /tmp/q11-analysis-new
```
