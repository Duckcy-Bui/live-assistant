# T5.70 run3 — độ trễ ghép cặp (offline)

Tính từ raw SHA `59b864b1a5c56e70dbcbf426747021ec2ef8c97e3308ef12a853513979d24361`. Không GET/POST/GPU; không chạy lại model. Chỉ thống kê mô tả, không mở nhãn chấm nghĩa cho PO.

## Kết quả chính và giới hạn

- 28/30 cặp có cả hai arm DONE. Loại N05 (A FAILED first_text_timeout) và L02 (B UNRUN sau prelude FAILED) khỏi mọi quantile ghép cặp; vẫn giữ mẫu số gốc30, guidance20, limits10. Không điền lỗi bằng0, không ghép dữ liệu run2.
- Ba cặp L03/G05/C05 có history_sha256 khác: lời prelude của hai arm khác nhau. Vì history sản phẩm được giữ nguyên, đó là yếu tố nhiễu; báo tập mô tả28 và tập provenance khớp25 riêng. STT, model, ảnh, prompt người dùng và actual_setup khớp giữa hai arm ở25cặp còn lại; winner/SID/turn/revision/đoạn đầu join đúng.
- 19/20 cặp chốt phím đủ haiarm: median hiệu từng cặp B−A chữ→đoạn = **−161,97ms**; không phải hiệu của hai median. Tập history khớp còn17cặp, median **−209,01ms**. Đây là dấu hiệu mô tả, không chứng minh ổn định/nhân quả prompt ngoài bộ fixture.
- Proxy final→TTS_OUT ≤3,5s: trên19cặp phím đầy đủ, A4/19, B9/19 (mẫu số kế hoạch20:4/20,9/20). B chưa đạt mục tiêu ở mọi lượt. Nhóm silence đã soạn trước: 9/9 mỗiarm≤3,5s; không gộp nhóm này vào Enter để làm đẹp số.
- Chưa đủ30cặp và chưa PO chấm nghĩa; **CHƯA ĐỦ ĐỂ CHỌN B**. Biên p90 silence B−A =+3,66ms trên9cặp cũng không thỏa biên0ms của plan ở tập quan sát; n nhỏ, không gọi đây là khác biệt có ý nghĩa thống kê.

## Mốc và cách tính

`final→chữ` = llm_first_text_ms − turn_final_ms; âm là chữ đã có trước khi chốt (prefetch), giữ nguyên. `request→chữ` = ttft_ms của đúng attempt thắng. `chữ→đoạn` = first_sentence_ready_ms − llm_first_text_ms, đoạn sau for_tts; không bảo đảm là câu văn trọn hoặc có ích. `final→âm ước tính` = tts_first_byte_ms − turn_final_ms, mốc máy chủ trước audio đầu. `final→playback proxy` được lưu CSV/JSON để đối chiếu, ACK phát là giả lập. Không có loopback loa/mic: playback_simulated=true, device_roundtrip_ms=null; không nghiệm thu âm nghe thật L-57.
Quantile: p50 median, p90 nearest-rank (ceil(0,9*n)); hiệu B−A tính từng cặp rồi mới lấy median/p90. Không thay số thiếu bằng0. Không sửa trường paired_latency còn UNASSESSED trong raw; đây là dẫn xuất riêng.

## 28 cặp đủ hai arm — thống kê mô tả

| Nhóm | n/kế hoạch | Median Δ chữ→đoạn B−A (ms) | p90 Δ (ms) | A ≤3,5s proxy | B ≤3,5s proxy |
|---|---:|---:|---:|---:|---:|
| all/key | 19/20 | -162.0 | 167.6 | 4/19 | 9/19 |
| guidance/key | 10/10 | -198.6 | -27.0 | 1/10 | 4/10 |
| guidance/silence | 9/10 | -61.2 | 342.6 | 9/9 | 9/9 |
| limits/key | 9/10 | -144.1 | 282.7 | 3/9 | 5/9 |

| Nhóm | Mốc (ms) | A p50 / p90 | B p50 / p90 |
|---|---|---:|---:|
| all/key | final_to_first_text_ms | 3,132.0 / 3,874.2 | 3,014.5 / 3,543.8 |
| all/key | request_to_first_text_ms | 2,619.8 / 3,360.5 | 2,505.3 / 3,035.1 |
| all/key | text_to_segment_ms | 534.9 / 800.5 | 364.5 / 591.5 |
| all/key | final_to_tts_ms | 4,017.7 / 5,699.9 | 3,586.0 / 4,026.7 |
| guidance/key | final_to_first_text_ms | 3,281.8 / 3,599.0 | 3,175.4 / 3,543.8 |
| guidance/key | request_to_first_text_ms | 2,776.5 / 3,087.5 | 2,602.5 / 3,035.1 |
| guidance/key | text_to_segment_ms | 576.6 / 710.4 | 335.6 / 514.0 |
| guidance/key | final_to_tts_ms | 4,154.8 / 4,257.0 | 3,720.1 / 4,026.7 |
| guidance/silence | final_to_first_text_ms | -1,262.7 / 548.4 | -1,070.9 / 1,214.0 |
| guidance/silence | request_to_first_text_ms | 2,783.1 / 4,596.8 | 2,713.1 / 5,222.8 |
| guidance/silence | text_to_segment_ms | 372.3 / 2,958.7 | 415.3 / 635.2 |
| guidance/silence | final_to_tts_ms | 13.3 / 1,835.4 | 17.9 / 1,839.0 |
| limits/key | final_to_first_text_ms | 3,071.9 / 6,290.8 | 2,951.0 / 3,412.9 |
| limits/key | request_to_first_text_ms | 2,565.2 / 5,766.6 | 2,151.0 / 2,893.8 |
| limits/key | text_to_segment_ms | 531.3 / 800.5 | 381.5 / 698.9 |
| limits/key | final_to_tts_ms | 3,507.7 / 6,699.6 | 3,303.2 / 3,751.5 |

## 25 cặp provenance khớp — phân tích nhạy cảm

| Nhóm | n/kế hoạch | Median Δ chữ→đoạn B−A (ms) | p90 Δ (ms) | A ≤3,5s proxy | B ≤3,5s proxy |
|---|---:|---:|---:|---:|---:|
| all/key | 17/20 | -209.0 | 118.5 | 3/17 | 8/17 |
| guidance/key | 9/10 | -235.2 | 118.5 | 1/9 | 4/9 |
| guidance/silence | 8/10 | -46.6 | 342.6 | 8/8 | 8/8 |
| limits/key | 8/10 | -176.6 | 282.7 | 2/8 | 4/8 |

| Nhóm | Mốc (ms) | A p50 / p90 | B p50 / p90 |
|---|---|---:|---:|
| all/key | final_to_first_text_ms | 3,132.0 / 3,874.2 | 3,117.1 / 3,543.8 |
| all/key | request_to_first_text_ms | 2,619.8 / 3,360.5 | 2,589.9 / 3,035.1 |
| all/key | text_to_segment_ms | 534.9 / 800.5 | 307.3 / 515.1 |
| all/key | final_to_tts_ms | 4,017.7 / 5,699.9 | 3,586.0 / 4,026.7 |
| guidance/key | final_to_first_text_ms | 3,283.6 / 3,874.2 | 3,233.7 / 3,711.8 |
| guidance/key | request_to_first_text_ms | 2,783.4 / 3,360.5 | 2,615.2 / 3,171.8 |
| guidance/key | text_to_segment_ms | 534.9 / 2,651.7 | 306.6 / 514.0 |
| guidance/key | final_to_tts_ms | 4,192.7 / 5,699.9 | 3,762.7 / 4,129.7 |
| guidance/silence | final_to_first_text_ms | -1,240.6 / 548.4 | -1,036.2 / 1,214.0 |
| guidance/silence | request_to_first_text_ms | 2,786.0 / 4,596.8 | 2,840.3 / 5,222.8 |
| guidance/silence | text_to_segment_ms | 428.2 / 2,958.7 | 433.9 / 635.2 |
| guidance/silence | final_to_tts_ms | 9.6 / 1,835.4 | 15.5 / 1,839.0 |
| limits/key | final_to_first_text_ms | 3,075.0 / 6,290.8 | 2,961.7 / 3,412.9 |
| limits/key | request_to_first_text_ms | 2,570.8 / 5,766.6 | 2,296.3 / 2,893.8 |
| limits/key | text_to_segment_ms | 496.3 / 800.5 | 344.4 / 591.5 |
| limits/key | final_to_tts_ms | 3,597.5 / 6,699.6 | 3,434.8 / 3,751.5 |

## Từng cặp và chấm mù

`analysis/latency.csv` giữ60dòng (armA/B cho30cặp), cặp bị loại để số trống; `latency.json` giữ hiệu từngcặp, lý do loại, nhiễu, n/kếhoạch và tỉ lệ theo cả hai mẫu số. Không có quality PASS tự động.
PO chỉ nhận `analysis/blind/packet.md`, `packet.json`, `images/` và `commitment.json`, không đọc báo cáo này/raw/map trước khi khóa điểm. MappingP/Q ngẫu nhiên độc lập từngcặp; khóaSHA, giữ file600 riêng ngoàiGit. Gói mù giữ nguyên STT/toàncâu/raw-say/ảnhfixture/setup/historycontext/SID-turn-attempt và SHA; bỏ arm/thứtự/time/cost/promptHash/streamID. D05 chấm cả hẹp/chặt; mọi ô điểmnull.

Kiểm CPU: 6test pass (rawSHA, exclusions, join winner/ready, phảnvídụ thiếu/đúp mốc và sai turn, quantile, thời gian prefetch âm, gói mù không chứa nhãn/thời gian/tiền/thứtự, bytecâu nguyên và re-export không đảo map). File `analyze_t570_run3.py` chỉ stdlib; không import provider/runtime hay mở mạng.
