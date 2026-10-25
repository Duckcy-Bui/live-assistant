# L-63/Q8 — B / B+cache / B+cache+stt_hint

Ngày 25/10/2026; nguồn mã `2fec5871137012f1ca1971ebe9b74627d0d473b6`. **Thiết kế để QA review, chưa là plan thực thi/GO.** L-63 duyệt 1.000đ/điều kiện, 3.000đ tổng; L-63/Q4–Q5 vẫn giữ hint/shared_lock TẮT khi dùng thường. HOLD GPU/key 08:44 còn hiệu lực. Không GET/POST trong bước lập tài liệu này.

Nguồn: [L57-NEXT-AFTER-RUN3](L57-NEXT-AFTER-RUN3.md), [T5.40](T5.40-RUN-20261025.md), [stt_hint](../../docs/spike/l57-stt-tam-som.md), [rubric](../../docs/spec/t5.70-quality-rubric.md). Không đổi mặc định prompt, cache hay voice vì Q8 được duyệt đo.

## Biến so sánh và tập ca

| Mã điều kiện | Prompt | cache_system_prompt | vad.stt_hint_ms |
|---|---|---:|---:|
| B | B đã PO duyệt | false | 0 |
| BC | cùng B | true | 0 |
| BCH | cùng B | true | 250 |

Chỉ override RAM của harness, ghim vào plan SHA. Giữ shared_lock=false, early_stt_ms450, cách chốt phím, model H5.5/Max/thinking disabled/max240, hedge OFF, history4 lượt/12.000 ký tự, JPEG90, VieNeu-only, observe/memory/voice_commands=false, ngưỡng phẩy25/any_comma=false. Không thêm bắt đầu soạn từ transcript_preview, không thử25→10 và không đổi prompt STT. Nhánh B là đối chứng mới trong cùng lần chạy, không dùng số run3 làm đối chứng trả tiền lần này.

Theo NEXT, cùng **20 ca Enter** cho mỗi điều kiện: C01,C03,C05,N02,N04,D01,D03,D05,G02,G04 và L01…L10. Không đưa10ca im lặng vào mẫu số độ trễ Enter. Câu hỏi/Coral/profile/ảnh/setup lấy nguyên fixture run3; `key` vẫn là chốt ngay khi nhận turn_pending, không dời Enter sớm250ms để làm lợi riêng BCH.

Mỗi điều kiện có20đích +3prelude C05/L02/L03 +1mồi D02:key = **24payload**. Tổng **72payload =60đích+9prelude+3mồi**. Mồi/prelude không chấm, vẫn tính tiền/lỗi. Payload không đồng nghĩa POST: revision có thể phát sinh; admission là cổng tiền cuối. Không phát sinh mồi trả tiền nào khác khi đổi profile, cache miss hoặc gap dài.

Lịch đề xuất đã ghi tường minh trong [JSON](reviews/L63-PLAN-BOUNDS.json): ba mồi B/BC/BCH đầu lịch;20 bộ ba giữ thứ tự ca Enter của run3, thứ tự điều kiện trong từng bộ ba dùng6 hoán vị cân bằng gần đều (4/4/3/3/3/3, seed6308). Không chạy song song. Mỗi điều kiện/ca một SID mới; prelude và đích ở cùng SID như adapter hiện tại. Drain+ACK+quỹ sạch trước đổi điều kiện. Readiness/GPU allowlist kiểm trước mỗi lần chọn điều kiện; ghi gap_s, thời điểm/profile/thứ tự mồi.

History lấy từ prelude mới của chính điều kiện, không cắt hay dùng câu trả lời ghi sẵn. L02 gửi ảnh A → ACK pause → chỉ đổi ảnh B cục bộ; L03 resume đúng SID và không có ảnh mới. C05 dùng đúng ảnh trước. History/STT có thể khác dù setup giống: ghi SHA/bytes và phân tầng cặp/triple đúng provenance; không quy mọi khác biệt cho cache/hint.

## Cache và hint: bằng chứng cần có

Cache chỉ đặt một marker ephemeral5m ở cuối system+profile **của catalog B**; ảnh/câu hỏi/history và suffix động sau breakpoint. Prefix SHA/byte, marker và request_body phải được ghi/pin từ fixture, không suy “đã bật” từ config. Cả BC/BCH giữ nguyên text prefix; không thêm salt hoặc câu vô nghĩa để cố tạo cache hit/miss.

Run3 marker=false vẫn49/68request có cacheRead; cache upstream dùng chung key/prefix có thể làm cả B trúng cache. Đảo thứ tự giảm thiên lệch nhưng không cô lập cache của shop. Ghi cacheRead/cacheWrite/input/output, miss/hit theo usage, prefix/profile/gap/TTL và warmup; báo kết quả theo cấu hình lẫn theo cache thực nhận. Không tự flush cache, thêm request hoặc đợi hết TTL rồi retry; không hứa BC chắc nhanh hơn.

Hint250 có thể làm STT/preview sớm, nhưng Enter hiện theo turn_pending450ms. Đo `speech_end→turn_final`, `turn_final→STT_done`, request/header/chữ/đoạn/TTS_OUT riêng; không tự cộng218ms vào lợi final→âm. Ghi `stt_source` (kể `hint`), `stt_hint_used`, stt_wait_ms, early_busy, voice_after_pause, số decode bắt đầu/dùng lại/phí và thời gian queue nếu hook có. Thiếu telemetry giữ null/chưa đo; muốn thêm hook voice phải phối hợp owner/QA, không suy số decode từ số câu.

## Tiền, giá ghim và điều kiện dừng

Giá dùng lập dự toán là raw run3 `f6857e61…`, binding `5f20050b…`; full SHA và72 lịch ở JSON. Chưa chụp giá hiện tại. Dùng cùng B catalog cho24payload/điều kiện cho khoảng tổng reserve **520,29656250–1.107,55125000đ**, tổng ba điều kiện **1.560,88968750–3.322,65375000đ**. Cận trên gồm history chưa biết; chưa mô phỏng request_body cache/hint sau khi cài. Phải dựng lại preflight từ binding mới trước GO.

Giữ **1.000đ/điều kiện,3.000đ/run** đã duyệt. Cận trên vượt trần, nên không hứa đủ72 lượt. Không cắt history, tăng trần, nhả unknown hay giả cache hit để chạy đủ. Reserve theo max(input/cacheWrite/cacheRead), exposure run không giảm; chi phí thực báo riêng. Ước hóa đơn450–650đ theo run3 chỉ tham khảo, không phải cam kết quỹ. Phần shop vượt chưa gán condition vẫn giữ trong quỹ tổng, không gán tùy tiện để mở quỹ riêng.

Policy đề xuất giữ run3: tối đa3 lượt provider_error trên toàn run (kể mồi/prelude), từng lượt FAILED, không retry; prelude lỗi→đích UNRUN. Mọi budget/unknown/ACK/transport/TTS/giá/GO/ngày/readiness/GPU/thiếu evidence đều dừng ngay trước request tiếp. Không reset bộ đếm lỗi hoặc quỹ khi đổi condition. Giữ tất cả FAILED/UNRUN trong mẫu số20/điều kiện. Lead/QA ghim chính sách này trước GO.

Mỗi lần chạy riêng có plan/code/fixture/condition/schedule/GO JSON SHA/run_paths/fence mới, cùng slot độc quyền key+GPU. Lead kiểm headroom ngày của cả team ≤20.000đ và mọi reserved cũ trước GO. Snapshot giá public chỉ sau cho phép; gate raw provenance + selected_rates_v1/version/ratio như T5.40. Không dùng snapshot đã lưu làm bằng chứng giá hiện hành. Parent GET giá/verify trước key/spawn; con nhận evidence, không GET lại.

Kết thúc hoặc lỗi: ngừng admission, giữ drain L-36; child thoát thật, kiểm worker/harness GPU/socket/listener sạch; parent settle0/30/120. Usage giảm chỉ warning, dưới baseline vẫn lỗi; headroom dùng max_seen/exposure, đối soát mẫu cuối ±10%, giữ unknown. Sau lead REVOKE mới nhả slot bằng công cụ có kiểm. Qua ngày/lỗi GO→dừng, không tự chạy tiếp ngày mới.

## Phân tích và chất lượng

- Đích chính: `turn_final→TTS_OUT` p50/p90/max và tỷ lệ≤3500ms; đây là proxy máy chủ, **không phải tiếng ở loa**. Giữ device_roundtrip=null; nghiệm thu L-57 cần loopback/thiết bị riêng.
- Bước trung gian: speech_end→final, STT_wait, request→header→chữ, chữ→đoạn đầu, đoạn→âm; phân biệt chữ trước final, winner/revision, cut/segment/ACK thật trong harness.
- So BC−B và BCH−BC theo cùng ca; thêm BCH−B. Báo median paired delta, p50/p90 từng condition, cặp đủ riêng và triple đủ riêng. Không điền0 cho timeout, không bỏ lỗi khỏi mẫu số dự kiến; loại cặp thiếu khỏi phân tích paired và nêu tên. n20 chỉ thăm dò, không tuyên bố p90 ổn định hoặc cộng phân vị.
- PO chấm mù ba nhãn P/Q/R, đảo độc lập mỗi ca, khóa mapping SHA trước chấm, khóa điểm rồi lead cho mở. Chấm từng ý/critical/đoạn đầu có ích/câu cụt theo20ca tương ứng của rubric d69eefc, D05 hẹp+chặt và D01 độ nhạy tách riêng. Không chép ngưỡng18/20 guidance vào bộ chỉ10guidance: giữ số ca/ý thực, liệt kê mọi ý B có bị BC/BCH mất, không bù chéo. Đây không phải phép nghiệm thu đủ30cặp của rubric gốc; bổ sung protocol P/Q/R cần PO/QA review trước đo.
- Trước chấm không gọi nhanh là tốt: run3 B có C04/D01 đoạn đầu chưa có ích và D01 cụt. Báo cả chất lượng, chi phí, sốdecode phí/queue và latency; không tự bật mặc định sau số đẹp.

## Mã còn thiếu trước GO — không cài trong commit kế hoạch

| Chỗ hiện tại | Thay đổi cần QA trước chạy |
|---|---|
| `t570_plan.py`/preflight/runner chỉ30cặp A/B,69payload | Manifest study riêng Q7/Q8, schema condition/schedule/warmup/pins, report condition origin; giữ lịch69 cũ tương đương. Q8 phải chạy fake từ entrypoint đủ72payload/9prelude/3mồi, không chỉ thử từng hàm. |
| CLI, approval, budget giới hạn2000 và tên A/B; parent/finalizer báo hai nhánh | Cho study Q8 đã ghim đúng3condition/1000/3000; một quỹ tổng/ngày/slot, không chia thành3run để lách guard. Test âm extra condition/cap/GO mismatch trước key; property exposure không giảm/không gán lại request muộn. |
| `RuntimeBinding` thay `factory.catalog` **sau** khi `RuntimeFactory` dựng cache prefixes từ profile A | Phải dựng provider với prefix catalog B thật và key_provider ghim, cho BC/BCH; không chỉ bật bool rồi thay catalog. Test request_body text B, marker duy nhất đúng ranh giới, suffix/history/image ngoài marker; sai prefix fail-closed, reserve miss không đổi. |
| Một `base_voice_factory` dùng chung cấu hình | Chọn config/session hint0/250 theo condition đã pin, dùng chung model đã load/supervisor owned, không mutation session đang drain; mọi request/telemetry muộn giữ origin cũ. Cần voice review API trước sửa phần voice. |
| `stt_metadata.py` chỉ bốn source, bỏ `hint` và chưa mang `stt_hint_used` | Nối metadata source/boolean mới với SID/turn/condition; null khi thiếu, conflict fail-closed. Thêm provenance decoder/queue nếu được voice duyệt; không coi config flag là hint_used. |
| Phân tích/bộ chấm chỉ A/B | Thêm triple/paired, số mẫu/failure/UNRUN và P/Q/R; SHA input/history/cut/winner, không ghép chéo condition. |

QA tối thiểu: giả toàn72lịch, warmup/prelude missing, provider lỗi thứ3, warmup ACK/mất kết nối, late TTS fallback, usage giảm/estimated→final/no-poll, cancel/drain/cleanup; đổi schedule/condition/raw/giá thật/GO/output/fence→chặn0POST. Readiness GPU0đ chỉ khi lead cấp slot. Sau review và gộp, lead freeze HEAD rồi mới dựng plan/GO thực thi với giá mới; hiện chưa có lệnh `--run` hợp lệ cho Q8.
