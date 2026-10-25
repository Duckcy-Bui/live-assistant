# Q8 — kết quả độ trễ, cache và STT hint

**Chưa đạt mục tiêu ≤3,5s.** Cả 20 bộ ba hoàn tất, nhưng âm đầu ước tính đạt ngưỡng chỉ 6/20 B, 7/20 BC, 9/20 BCH. Hint có ích ở khâu STT (~230ms theo cặp); dữ liệu này chưa chứng minh cache làm nhanh hơn theo cặp. Chất lượng đang chờ PO chấm mù, chưa chọn cấu hình mặc định.

Nguồn: report nguyên byte [SHA256.json](SHA256.json), phân tích có thể dựng lại bằng `python -m server.brain.reviews.analyze_q8` (tham số trong README ở dưới). Mọi số ms lấy từ trace; p50 = median, p90 = nearest rank ceil(0,9×n), không phải khoảng tin cậy. Cỡ mẫu 20 bộ ba, một lần mỗi điều kiện/ca, chỉ thăm dò. Không loại outlier theo độ trễ.

## Độ trễ trên đủ 20 bộ ba phím

60/60 scored DONE; 0 FAILED/UNRUN. Mỗi điều kiện 10 guidance + 10 limits, không phải bộ guidance20 cũ. Nối bằng SID/turn → đoạn đầu đúng first_sentence_ready_ms → winner_attempt_id → payload/attempt_selected/end, không nối theo vị trí danh sách. Mồi/prelude không tham gia phân vị.

| Chỉ số (p50 / p90, ms) | B | BC | BCH |
|---|---:|---:|---:|
| Chốt → chữ đầu | 3241 / 5812 | 3225 / 5551 | 3135 / 3489 |
| Chốt → TTS_OUT đầu (ước tính) | 3789 / 6495 | 3641 / 6277 | 3553 / 5833 |
| Chốt → playback harness | 3790 / 6496 | 3641 / 6277 | 3554 / 5834 |
| Request → chữ đầu | 2718 / 5318 | 2681 / 5053 | 2838 / 3180 |
| Request → header | 2516 / 5311 | 2495 / 4988 | 2614 / 3140 |
| Chữ đầu → đoạn đầu sẵn sàng | 414 / 809 | 386 / 770 | 412 / 710 |
| Đoạn đầu → TTS_OUT | 140 / 146 | 138 / 142 | 137 / 144 |
| Chốt → STT xong | 494 / 517 | 501 / 524 | 269 / 286 |
| stt_wait_ms | 483 / 514 | 488 / 512 | 262 / 276 |
| TTS_OUT ≤3500ms | 6/20 (30%) | 7/20 (35%) | 9/20 (45%) |

TTS_OUT là mốc byte PCM đầu ở server; playback là trình phát giả có ACK. Chưa có thời gian vòng loa/micro, **không phải bằng chứng nghe tiếng thật L-21**. Đúng hạn cũng chưa chứng minh đoạn đầu có ích.

| Chênh lệch từng ca, median (ms; âm = nhanh hơn) | BC−B | BCH−BC | BCH−B |
|---|---:|---:|---:|
| Chốt → chữ đầu | +242 | −234 | −252 |
| Chốt → TTS_OUT | +168 | −226 | −182 |
| Chữ đầu → đoạn đầu | −28 | +94 | +69 |
| Chờ STT | +3 | −230 | −230 |

Không lấy hiệu hai median làm median chênh lệch. Vì vậy BC có median tổng thấp hơn B nhưng chênh lệch theo cặp lại +168ms: chưa có bằng chứng cache cải thiện độ trễ điển hình của từng ca.

## Tập đầu vào khớp và đuôi chậm

16/20 bộ ba khớp STT/model/ảnh/history/prompt/system/setup. Loại riêng L02, L03, C05 (history do prelude trả lời khác); N04 (STT BCH “ghi nghiệp thu”, B/BC “ghi nhịp thu”, kéo theo prompt khác). Không sửa transcript/history để làm khớp. Tất cả vẫn nằm trong bảng mô tả 20 bộ ba và gói chất lượng.

Trên 16 bộ ba khớp: TTS_OUT p50/p90 B3651/7562, BC3874/7295, BCH3623/6676ms; ≤3500ms lần lượt6/16,4/16,6/16. Median paired TTS_OUT BC−B +304ms, BCH−BC −226ms, BCH−B −29ms. Đây là tập nhạy cảm, không thay mẫu chính hay chọn ca để có kết quả đẹp.

Các đuôi >5,5s: B L07/C03/D01/L03/C05; BC L07/C03/D01; BCH L07/D01/C01. C01 BCH mất3531ms từ chữ đầu tới đoạn đầu, nên chữ đầu nhanh không bảo đảm tiếng đầu nhanh. Phân tầng guidance/limits có trong JSON: guidance TTS p50 B3723/BC3874/BCH3860; limits B3927/BC3517/BCH3454ms. Không suy giảm p90 giữa các lần chạy là hiệu ứng chắc chắn: tải shop, thứ tự, cache dùng chung và nội dung đáp khác là nhiễu.

## Cache thực và tiền

Các payload BC/BCH ghim marker=true, prefixB trước provider, cùng4 SHA prefix theo hồ sơ (2241–2584 byte); B marker=false. BC hint0/BCH hint250. `request_payloads` giữ chứng cứ từng attempt. Có usage cacheRead thực, không chỉ có cờ.

| 24 payload/điều kiện (gồm3 prelude+1mồi) | B | BC | BCH |
|---|---:|---:|---:|
| Request có cacheRead | 13/24 | 19/24 | 19/24 |
| Token cacheRead | 30035 | 42974 | 45651 |
| Token cacheWrite | 28770 | 15775 | 13073 |
| Token output | 2428 | 2323 | 2565 |
| Ledger (đ) | 181,04856250 | 137,06306250 | 132,19375000 |

Riêng20scored: cacheRead B11/20, BC16/20, BCH16/20; tokenread25031/35416/38006. Cả72 usage đủ4trường; không điền thiếu thành0. B cũng đọc cache từ upstream dù không marker: **B không phải điều kiện “cache tắt tuyệt đối”**. Các điều kiện chạy cùng key/model, prefixB có thể dùng chung cache; thứ tự đã đảo nhưng không loại được warming/carryover/TTL. Không xem 19/24 là tỉ lệ hit đảm bảo khi dùng thật.

Ledger BC thấp hơn B43,9855đ (~24,3%), BCH thấp hơn B48,8548125đ (~27,0%); đồng thời số token output/nội dung khác, chưa quy toàn bộ chênh tiền cho cache/hint. Tổng450,305375đ; shop cuối450,3395đ khớp−0,007578%. Shop chỉ có tổng cửa sổ, **không có hóa đơn riêng từng điều kiện**. TTS VieNeu0đ.

## Hint có ích ở đâu

B/BC20/20 `stt_source=early`, không hintused; BCH20/20 `stt_hint_used=true`, source vẫn `early` vì kết quả hint được dùng lại ở pause/chốt. Median chờ STT BCH−BC = −229,9ms (mọi ca giảm, mức giảm nhỏ nhất206,4ms). Final→STT p50 giảm501→269ms. Đây là bằng chứng lợi ở khâu STT trên fixture phím.

Median paired âm đầu BCH−BC giảm226ms, nhưng BCH vẫn p50 3553ms/p90 5833ms, chỉ9/20≤3,5s. Không cộng lợi cache giả định vào hint, không ngoại suy lợi này sang giọng thật/ngừng ngắn/Whisper phí. Chất lượng N04 STT khác cần người chấm; chưa đo ngữ điệu/loa hay hiệu quả trên im lặng ngoài fixture.

## Gói mù và kiểm

Gói PO ở `analysis/blind/`: P/Q/R đảo độc lập mỗi ca, 20 bộ ba/60 đáp án, đầy đủ STT/ảnh/lịch sử/đoạn raw-say và rubric d69eefc. Mapping riêng600 ngoài Git; chỉ công bố SHA trong commitment, mở sau PO khóa điểm và lead cho phép. Không gửi bảng này/raw/latency cho PO trước khi chấm. Chưa chấm nghĩa, chưa thay điểm run3+Q7, chưa đủ bộ guidance20 để tự nghiệm thu gate cũ.

Kiểm CPU: 7 test PASS0,56s (sửa import test sau một lần collection error; số PASS chỉ lần cuối). Kiểm thứ tự join, FAILED không thành0, thiếuusage/duplicate bị từ chối, mapping bền+scope+600, tiền/cache và phân vị. Không API/GPU/test runtime mới.

Dựng lại (chỉ đọc report + ghi thư mục output mới; private map đã có giữ nguyên):

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m server.brain.reviews.analyze_q8 \
 --root . --report-gz server/brain/reviews/q8-20261025/result.json.gz \
 --output /tmp/q8-analysis-new \
 --private-map /home/duckcy/work/live-assistant/data/t570/20261025-103754-l63-q8-preflight/blind-mapping-private.json
```
