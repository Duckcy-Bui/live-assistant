# Review phân tích Q11 lượt 5 — 65e8d9c

**ĐẠT tính toán offline/source; không blocker mới trong phân tích.** Pin artifact `aa6ce1eb27743b17c52d4957e78b8581a04fdfe4` + analysis `65e8d9c330b64442e9b8aa2ab2b0503de8ca7291`. Không mở private mapping/gói điểm mù, không liên lạc PO. Kết quả không chọn mặc định hoặc nghiệm thu độ trễ loa/chất lượng.

Độc lập đọc Git raw gzip → số đo/tổng tiền bằng stdlib, không dùng helper tác giả ở bước tính độc lập. Sau đó mới nạp checker ghim và dựng lại JSON/CSV byteequal; chạy nguyên assertions10ca checker (gọi trực tiếp, không full pytest collection). Audit cảhai `blocked_attempts=[]`; không mạng/key/DB live/GPU/ADB/production runtime/main commit.

| Chỉ số20ca chung (ms) | BCH | B2 |
|---|---:|---:|
| Chốt→TTS_OUT p50 | 3286,0758 | 3536,4908 |
| Chốt→TTS_OUT p90 | 4340,4670 | 4060,9143 |
| TTS_OUT≤3500 | 13/20 | 9/20 |
| Chốt→chữ đầu p50/p90 | 2725,7046/3956,7173 | 2815,0675/3260,9583 |

**Paired B2−BCH TTS_OUT median +181,3230ms, p90 +678,2664ms**; median paired chữ đầu −41,0614ms. Đây là chênh theo cùng ca, không hiệu hai median. p50 median, p90 nearest-rank ceil(0,9n); không bỏ outlier. Kết luận “chưa có bằng chứng B2 nhanh hơn ở âm đầu” phù hợp dữ liệu; không coi p90 thấp hơn là thắng toàn bộ.

- Đủ42scoredDONE,6prelude,2mồi,50attempt start/end. 21ca mỗiarm =20ca Q8 chung(10guidance+10limits)+C04 riêng. Ghép first segment theo SID/turn/ready timestamp → winner ID → selected/end/start/payload; không zip/thứ tự. Mọi segment scored có played; playback vẫn ACK giả.
- History khác đúng C05/L02/L03; model/ảnh/prompt câu hỏi/STT/setup khớp. **17cặp provenancekhớp:** BCH TTS p50/p90 3338,8953/4800,0510; B2 3512,7700/4157,1326ms; median paired+247,6377ms, ≤3500 là11/17 và8/17. Không loại3ca khỏi bảng chính20/gói chấm.
- **C04 riêng n=1/arm:** BCH4051,8716ms, B23838,2449ms; B2 sớm213,6267ms nhưng cảhai>3500. Không cộng C04 vào10guidance hoặc20common để làm đẹp tỷ lệ.
- Q8 BCH lịch sử rawSHA `729c94e1c66acb003a16e893bb90997cac686149521f45cc82c062b7b426f36d`: tính lại từng row/metric và phân vị/history confounds khớp JSON; đủ20,17historykhớp. Q11−Q8 là so khác thời điểm/tải/cache/cấu hình; không suy nhân quả telemetry/prompt/endpoint. HaiarmQ11 đổi cả prompt và max240/320; không tách riêng hiệu ứng cap.
- **Telemetry500event=50×10:** từngID đủ started/complete của connect_tcp/TLS/request_headers/request_body/response_headers, không failed/trùng/thiếu. Kiểm SID/turn, thứ tự và duration=end−start. Tính lại mọi metric pha của42scored và bảng phân vị khớp; median tỷ lệ chờ sau body/header99,3175% BCH /99,3310% B2. Chờ này gồm mạng/shop/upstream, không chỉ queue/inference; DNS chungconnect; headercomplete là parse xong, không byte wire đầu. Không backfill lượt2–4. Sai số đẳng thức timing tối đa **0,2333914ms**, giữ sai số không ép0.

| Usage25payload/arm | BCH | B2 |
|---|---:|---:|
| Output tổng / lớn nhất | 2492 /197 | 2367 /178 |
| Output>240 | 0/25 | 0/25 |
| end_turn | 25/25 | 25/25 |
| CacheRead requests | 16/25 | 16/25 |
| CacheRead tokens | 37535 | 41155 |
| CacheWrite tokens | 23856 | 25987 |
| Hint dùng ởscored | 21/21 | 21/21 |
| Ledgerđ | 168,2321875 | 177,799375 |

B2 max178<240 đúng; không stopmax_tokens không chứng minh240luôn đủ/câu không cụt. Chờ PO chấm đoạn đầu/đủý/cụt sau khóa mù. Ledger tổng **346,0315625đ**;177row gồm50LLM+127row0đfinal, owners ghép đủ; B2 hơn9,5671875đ. Shopfinal346,0665đ theo raw run, không GET mới/không hóa đơn từngarm; đối soát tổng không phân bổ lại theo shop. Unknown mới0, unknown cũ không được loại khỏi ledger bởi phân tích.

**21 artifactSHA khớp** (16run+5analysis), rawQ11SHA `8599ab5847ef1f73a18aa0796bd59e210ddeea699cb094ea90b43df202fe9547`; outputJSON/CSV tác giả dựng lại byteexact. 10checks gồm phase missing/duplicate/failed/order phải reject; FAILED loại cặp không thành0; thiếu/trùng arm reject; đảo Q8 không đổi kết quả; C04 tách. Chạy bằng mã ghim, không lấy10ownerPASS làm QA nếu chưa chạy; lượt này QA trực tiếp chạy đủ10assertions trong0,926s, độc lập checker0,15s.

TTS_OUT là PCM đầu ra hàng đợi server, playback giả; roundtrip=null. Không có physical/calibrated_audio để nghiệm thu L-21/L-57. Quality vẫn UNASSESSED, không mở nhãn, không gửi phân tích choPO trước khóađiểm. Không đọc file cá nhân hoặc dùng model.

[Recompute độc lập](../tests/fixtures/q11-run5-analysis-review/qa_recompute.py) · [10checker ghim](../tests/fixtures/q11-run5-analysis-review/qa_owner_checks.py) · [Evidence](results/q11-run5-analysis-review/check.json) · [Checks](results/q11-run5-analysis-review/owner-checks.json) · [SHA](results/q11-run5-analysis-review/SHA256.json).
