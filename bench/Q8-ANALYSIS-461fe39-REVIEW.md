# Kiểm phân tích Q8 và gói mù

**ĐẠT phép tính/source/artifact, không có blocker mới** trên chuỗi `2d6e1dfdc87d8dbfc7217bbc0fe21d5c3b134032` + `461fe399fe75fd125142d2b75f0ff8b39c640402`. Quality vẫn UNASSESSED, không chọn cấu hình mặc định, không gửi thông tin cho PO.

## QA tính lại từ raw

Rawgzip giải nén SHA `729c94e1c66acb003a16e893bb90997cac686149521f45cc82c062b7b426f36d`; **40 artifact SHA** khớp. START10:42:35+07 đúng start-authorized, không dùng10:43 làm tròn. Đủ72 start/selected/end,60scoredDONE +9prelude+3mồi; mồi/prelude không vào phân vị.

Checker độc lập nối **60 winner** bằng SID/turn → segment không rỗng có t_ms bằng first_sentence_ready_ms → winner_attempt_id → payload/selected/end; kiểm revision, arm, played và mốc hữu hạn. Không nối theo vị trí danh sách. Tính lại **324 phân phối** của hai cohort×ba suite×arm/contrast×chín metric,18 bộ đếm≤3500ms và60 dòng CSV: khớp JSON. p50 là median; p90 là phần tử nearest-rank ceil(0,9n), không nội suy hay khoảng tin cậy.

| Đủ20bộ ba phím | B | BC | BCH |
|---|---:|---:|---:|
| Final→TTS_OUT p50 ms |3789,017|3640,666|3553,117|
| Final→TTS_OUT p90 ms |6495,372|6276,609|5832,935|
| TTS_OUT≤3500ms |6/20|7/20|9/20|
| CacheRead /24payload |13|19|19|
| CacheRead /20scored |11|16|16|
| Ledger đ |181,04856250|137,06306250|132,19375000|

Median paired TTS_OUT **BC−B +167,975ms; BCH−BC −225,995ms; BCH−B −181,654ms**. Không lấy hiệu hai median làm median chênh lệch. BC có median tổng thấp hơn B nhưng median chênh theo từng ca lại dương, nên chưa có bằng chứng cache cải thiện latency điển hình trong lần này.

Tập provenance khớp **16/20**, loại riêng L02/L03/C05 vì history và N04 vì STT/prompt khác. Không sửa input cho đẹp. Tập này TTS_OUT p50/p90 B3651/7562, BC3874/7295, BCH3623/6676ms;≤3500 lần lượt6/16,4/16,6/16. Giữ đủ20 trong bảng mô tả/gói quality; tập16 là phân tích nhạy cảm, không thay mẫu chính.

## Cache, hint và tiền

- 72 usage có đủ bốn trường integer≥0. QA cộng lại toàn payload/scored: tokenRead30035/42974/45651 toàn24 và25031/35416/38006 ở20scored. Mọi request usage tính lại theo giá input1/output5/read0,25/write1,25 và tỷ giá3250 khớp trace cost và ledger từng ID.
- Payload B không marker/prefix; BC/BCH có prefix B đúng catalog theo hồ sơ, hint0/0/250. Prefix cache là system cơ sở: ở L01/L02/L03, system request có thêm chỉ dẫn thiếu ảnh ngoài prefix. Assert QA đầu tiên đã so nhầm prefix SHA với toàn system SHA nên dừng; sau khi sửa theo catalog, sáu request này đúng. Không coi lỗi checker đó là lỗi artifact hoặc giấu thành một lần PASS.
- B/BC20/20 sourceearly, hint_used0; BCH20/20 sourceearly nhưng hint_usedtrue. Median paired stt_wait BCH−BC **−229,9ms**, cả20 âm, giảm ít nhất206,4ms. Đây là bằng chứng trace khâu STT trên fixture phím; không ngoại suy giọng thật hoặc cộng thêm lợi cache giả định.
- Tổng ledger **450,305375đ**, shop cuối450,3395đ; chênh−0,007577616…%, unknown/reserved0. Cảnh báo usage_decreased tại+0 và max_seen452,348đ giữ nguyên; raw không bị đổi thành reconciled/operator approval. Shop có tổng cửa sổ, không phải hóa đơn từng condition.
- CacheRead thực có cả ở B dù B không marker; không xem B là “cache tắt tuyệt đối”. Warming/carryover/TTL, output tokens/nội dung khác và prelude history khác vẫn là nhiễu; chênh tiền/latency không được quy toàn bộ cho cache/hint.

## Gói mù, không mở mapping

Packet SHA `1af3ef8685735c971454595d25ff244a6ce26ae0f5199640932a815318a689ca`; commitment map `60afb8be9fbec512759fd2b8ba0eb7d562c42ade4c7839e1d52ba4a17d524078`. Rubric d69eefc và bytes rubric/reference/ảnh khớp. Đủ20case×P/Q/R=60đáp, các grades đều null;60block JSON trong packet.md bằng packet.json.

Whitelist kiểm từng đáp/segment/history/source: không có arm/condition/timing/stream/winner/cache/hint/giá hay prompt/system SHA; case được sắp theo mã, không theo thứ tự chạy hoặc độ dài. Source ID/hash giữ để truy nguyên, không xuất bảng nối nhãn→arm. Các row/source/first-segment/raw-say/history khớp raw, không có câu bị bỏ. Chữ STT/history khác là nội dung bắt buộc cho chấm, không được che để làm input giả khớp.

**Không mở private mapping, không chạy export với private-map thật, không chứng thực digest trực tiếp từ file600 đó.** Chỉ kiểm commitment/packet công khai, schema/allowlist, source shuffle bằng SystemRandom và nội dung đã track. Không gửi report/analysis/raw hoặc tin nhắn nào cho la-po. Chờ PO khóa điểm/lead cho mở nhãn mới xét quality.

## Kiểm CPU và giới hạn

[Checker độc lập](../tests/fixtures/q8-analysis-review/qa_recalculate.py), [tổng/324 phân phối/cache/hash](results/q8-analysis-review/check.json). QA **7 PASS /0,62s**, audit `blocked_attempts=[]`; owner7PASS không cộng lại thành14test. Checker PASS sau sửa assert prefix như đã nêu.

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/l63-runner-review/cpu_guard.py /tmp/laqa-q8-analysis-461fe39 -q -p no:cacheprovider server/brain/reviews/test_q8_analysis.py
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/q8-analysis-review/qa_recalculate.py /tmp/laqa-q8-analysis-461fe39 /home/duckcy/work/live-assistant/.worktrees/la-qa/bench/results/q8-analysis-review/check.json
```

Không API/key/GPU/ADB/listener hoặc runtime mới. TTS_OUT là byte PCM server, playback là harness giả có ACK, device_roundtrip=null; không chứng minh âm loa L-21 hay nghiệm thu3,5s. Mỗi condition chỉ10guidance+10limits, không tự áp thành guidance20 của gate cũ. Kết luận chưa đạt3,5s/quality chưa chấm và chưa chọn mặc định của brain được giữ đúng.
