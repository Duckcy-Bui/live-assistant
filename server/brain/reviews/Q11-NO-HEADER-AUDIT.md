# Q11 lượt 2–4: lỗi trước header, đối chiếu Q8

Ngày 25/10/2026, sau lead REVOKE và nhả slot lượt 4. **Q11 dừng hôm nay; không lập lượt 5.** Báo cáo chỉ đọc artifact fixture đã có; không GET/POST, không đọc key, không GPU/adb. Nhánh từ `d78023af`. Không thay production, quỹ, timeout, ledger hay raw.

**Kết luận:** chưa đủ telemetry để biết từng attempt lỗi đã kết nối TCP/TLS hoặc gửi xong body chưa. Tuy nhiên, body BCH/D02 dựng lại từ thành phần đã ghim hash **giống từng byte** ở Q8 thành công, Q11 lượt 2 thành công và lượt 3–4 lỗi. Điều này chống lại giả thuyết body BCH mới bị sai cố định; chưa chứng minh shop là nguyên nhân, chưa loại trừ đường mạng, trạng thái cache hoặc tầng phục vụ thay đổi theo thời gian.

## 1. Ba attempt lỗi

Giờ địa phương UTC+7; `start` là lúc engine phát `attempt_start`, không phải giờ socket đã gửi.

| Lượt | Bắt đầu | Ca/điều kiện | Attempt | Thời lượng tới lỗi | Header/TTFT/usage | Unknown giữ nguyên |
|---|---|---|---|---:|---|---:|
| 2 | 16:11:16.889 | L07/B2, đích thứ ba sau 2 mồi + 2 đích thành công | `800cb685-7e05-4c78-b2af-8d8ca25a203b` | 30.011,283 ms | null/null/null | 25,1753125đ |
| 3 | 16:21:50.837 | D02/BCH, mồi đầu | `ddaa21de-c797-41df-a9b7-39872eccae3e` | 30.015,822 ms | null/null/null | 23,3553125đ |
| 4 | 17:31:16.501 | D02/BCH, mồi đầu | `d89f37bf-1e73-4983-955b-f659e5a8c711` | 30.012,428 ms | null/null/null | 23,3553125đ |

Cả ba: `outcome=header_timeout`, `discard_reason=first_text_timeout`, `collect_header=true`, hạn hiệu lực 30s, output 0 byte, không có HTTP status/stop_reason/finish_reason. Không phải HTTP 429/5xx đã nhận. Chữ giao cho người dùng bị dừng theo hạn chữ đầu; request tiếp tục chờ header tới hạn thu muộn.

**TCP đã kết nối? TLS đã xong? Body đã gửi hết? Cả ba câu đều CHƯA ĐO cho từng attempt lỗi.** `attempt_start` ở `engine.py` nằm trước lời gọi generator provider; `request_payloads` ở `t570_binding.py` chỉ hash đối số trước khi generator chạy. Không có trace httpcore về connect/write. Trong `async_provider.py:69–81`, timeout 30s bọc `manager.__aenter__()` tới response header, gồm các pha pool/connect/TLS/write/header; vì vậy không được gọi số 30.012ms là “30s sau gửi hết body”. Timeout connect/write/pool riêng vẫn 8s; HTTPX timeout ở các pha đó bình thường thành `network_error`, khác mã đang thấy. Đây chỉ là dấu hiệu nghiêng về chờ response header, không phải bằng chứng các pha trước đã hoàn tất (đặc biệt chưa có đo độ trễ event loop/transport).

Run 2 có 2 DONE, 1 FAILED, 39 UNRUN; run 3–4 mỗi lần 0 đích, 42 UNRUN. Policy “3 provider_error mới dừng” không vượt cổng tiền: `ArmLedger.mark_unknown` dừng `unknown` ngay; `checkpoint` cũng chặn unknown. Không retry, không tiếp tục sau unknown là đúng thiết kế.

## 2. Payload và đối chứng thành công

Dựng lại 13 body chọn lọc trong RAM bằng `request_body` + serializer HTTPX 0.28.1 đang cài. Mỗi body phải khớp SHA runtime của system/prompt/ảnh/history/prefix trước khi tính byte. Không ghi body/ảnh/key vào evidence. Đây là **byte dẫn xuất**, không phải packet capture hoặc xác nhận phiên bản thư viện của tiến trình lịch sử. AST `request_body` và phần provider trước header giống nhau qua mọi HEAD đã ghim.

| Ca/điều kiện | System/prefix UTF-8 | Prompt | JPEG | Body JSON dẫn xuất | Max output |
|---|---:|---:|---:|---:|---:|
| D02/BCH: Q8, Q11-2, Q11-3, Q11-4 | 2.535 | 70 | 58.234 | 80.581 | 240 |
| D02/B2 thành công Q11-2 | 3.056 | 70 | 58.234 | 81.102 | 320 |
| L07/BCH thành công Q8 | 2.241 | 36 | 67.117 | 92.097 | 240 |
| L07/B2 lỗi Q11-2 | 2.697 | 36 | 67.117 | 92.553 | 320 |

Đơn vị byte. Ảnh fixture JPEG 1280×720, quality 90, base64 trong JSON; history ở các request này rỗng. D02 là `docs-02.png`, L07 là `limit-occluded-button.png`. B2 L07 lớn hơn control BCH 456 byte system, cùng ảnh/prompt; chưa có đối chứng L07/B2 thành công để loại trừ riêng B2 L07.

SHA body D02/BCH dẫn xuất chung:
`a9f0d073542b407c93d4e2d96016082224e1e3f3f87b75f3d73b9dc79d786984`.

| D02/BCH | Giờ bắt đầu | Header | Cache read/write token | Kết quả |
|---|---|---:|---:|---|
| Q8 | 10:45:03 | 2.880,820 ms | 2634 / 21 | complete |
| Q11-2 | 16:10:17 | 2.392,427 ms | 0 / 2655 | complete |
| Q11-3 | 16:21:50 | null | chưa có usage | header_timeout |
| Q11-4 | 17:31:16 | null | chưa có usage | header_timeout |

Q8 thực hiện 72 attempt = 3 mồi + 9 prelude + 60 đích; cả 72 complete. Toàn bộ attempt Q8 có header p50 2.550,370ms, p90 5.293,880ms (nội suy tuyến tính). D02/B không cache từng chờ 7.922,924ms nhưng hoàn tất. L07 B/BC/BCH đều thành công, header 4.988–5.142ms. Q11-2 còn có B2 D02 (header 3.647,736ms) và B2 L09 (3.489,649ms) thành công trước lỗi: B2/320 không gây lỗi trên mọi request.

## 3. Những gì giống và khác Q8

- Cùng endpoint `/v1/messages`, model `claude-haiku-5-5`, `thinking: disabled`, hedge OFF. Cùng nhóm **giá ghim** `claude_code_max`, ratio 2, pricing version `a42d372ccf0b5dd13ecf71203521f9d2`, binding SHA `5f20050b2ca02240517a94c714513456b2593266276fa99f85c6ee2225b2a671`. Không đo lại routing nội bộ/key group trên shop trong audit này.
- BCH giữ prompt B, marker đúng một `ephemeral/5m` trên prefix system+profile, không marker trên ảnh/history/câu hỏi. BCH D02 prefix SHA `4ff048c535f0531e5221c379a514a7cc3ec95b5f903ea3dd0ccfa11e616d7935` giống Q8. Hint 250ms trong BCH ở cả bốn run, không phải field gửi cho shop. B2 đổi prefix/cap có chủ ý, không dùng để giải thích lỗi BCH.
- Q8 B/BC dùng STT câu D02 có dấu phẩy; BCH Q8 và mọi BCH Q11 dùng dấu chấm + “Giữ” viết hoa. Audit khớp BCH với BCH, không giả toàn bộ ba điều kiện Q8 có cùng prompt.
- Cache read Q8 có thật; Q11-2 miss rồi write vẫn thành công. Cache state ở attempt lỗi không biết do usage null, không suy là hit/miss từ marker.
- Q8 và Q11-2/3 có silence config 5000ms; Q11-4 có Q12 3000ms. Các ca này gửi bằng phím; body BCH D02 vẫn giống. Lỗi đã xuất hiện ở run 3 trước Q12, nên Q12 không là điều kiện cần cho lỗi.
- Provider source Q8→Q11 chỉ thêm đọc finish/stop reason **sau header**; prefix xử lý tạo body/timeout/nhận header giữ nguyên. Model request policy byte giống. Run 2–4 provider source SHA giống nhau.
- Thời điểm, thứ tự mồi/cache sẵn có, phiên/kết nối, môi trường tiến trình khác nhau. Không có packet trace/IP/request-id shop để quy nguồn lỗi. Các request hỏng không phải payload lớn hơn mọi request đã thành công: cùng D02 từng qua, L07 BCH khoảng92KB đã qua Q8.

## 4. Tiền: no-header không đồng nghĩa 0đ

| Lượt | Shop cuối +120 | Ledger known | Ledger unknown | Ledger tổng |
|---|---:|---:|---:|---:|
| 2 | 53,202500 | 49,005125 | 25,1753125 | 74,1804375 |
| 3 | 4,049500 | 0 | 23,3553125 | 23,3553125 |
| 4 | ≈4,049500 | 0 | 23,3553125 | 23,3553125 |

Run 2 còn chênh shop−known 4,197375đ; run 3 và 4 chỉ có một attempt no-header mà usage tăng khoảng4,0495đ/lần. Có dấu hiệu shop đã tính tiền dù client không nhận header. Tuy nhiên shop usage là tổng key, có điều chỉnh giảm: +0 hai run cuối 4,823đ → +120 4,0495đ. Không gán phần chênh làm hóa đơn chính xác cho từng request; không đổi unknown thành final/0đ. Tổng ba lượt: shop≈61,3015đ, known49,005125đ, unknown71,8859375đ; ledger120,8910625đ. Các sổ/history không bị sửa.

Run4 đã đủ settle0/30/120, child exit0, pending/reserved0, GPU/cổng đã sạch theo finalizer; lead xác nhận REVOKE+nhả slot rồi mở main. Đây không phải MATCH billing khi vẫn có unknown.

## 5. Đề xuất phân biệt rẻ nhất — CHƯA GO, KHÔNG chạy hôm nay

Trước một lần đo mới, cần bổ sung instrumentation **harness riêng, QA trước GO**: chỉ event tên đóng và elapsed monotonic cho `connect_tcp`, `start_tls`, `send_request_headers`, `send_request_body`, `receive_response_headers`; đánh dấu start/complete/fail và kết nối tái dùng nếu không có connect. Không log args/URL/header/token/body/exception nguyên văn; `send_request_body.complete` chỉ chứng minh transport client ghi xong, không chứng minh upstream xử lý. Giữ drain và các hạn hiện hành. Log bắt đầu request chưa đủ.

Đề xuất tối đa **2 POST tuần tự, không GPU/STT/TTS**, cùng model/key/endpoint/giá đã duyệt, không retry. Cần GO mới với snapshot/preflight/slot/output/fence và chặn unknown như hiện hành:

1. Request tối giản: chữ “Trả lời đúng một từ: OK.”, max_tokens16, không system/ảnh/history/cache. Giữ chỗ theo bảng giá đang ghim **1,438125đ**. Nếu lỗi/unknown: dừng, thu phase telemetry + usage/settle; chưa gửi request2.
2. Chỉ khi request1 complete/usage sạch và GO bao gồm bước này: replay **nguyên body D02/BCH** đã thành công, max240 (không thay cap làm mất đối chứng). Giữ chỗ **23,3553125đ**. Tổng giữ chỗ **24,7934375đ**, đề xuất trần **25đ**; vẫn phải preflight lại theo giá/ngày mới. Chi thật chưa biết, không hứa 0đ/4đ.

Nếu tiny cũng lỗi ở TCP/TLS: nghi đường kết nối; tiny gửi body xong nhưng không header: nghi đường phục vụ shop/upstream hơn là ảnh/prompt. Tiny qua nhưng D02 lỗi: thu hẹp về đường multimodal/cache/prefix/payload hoặc tải khác thời điểm, **chưa chứng minh body sai**. Cả hai qua: sự cố không tái hiện, chưa đủ mở lại cả Q11. Hai request không tách riêng ảnh với cache; chỉ đề xuất bước tiếp sau khi đọc evidence, không tự chạy thêm. Đổi D02 max16 tiết kiệm3,64đ giữ chỗ nhưng phá đối chứng nguyên body nên không chọn.

## Bằng chứng và kiểm

- [Checker](check_q11_no_header_offline.py), [JSON metadata/SHA nguồn](Q11-NO-HEADER-EVIDENCE.json). JSON ghim12 artifact raw/plan/pricing của4run, không chép nội dung hội thoại.
- Lệnh: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m server.brain.reviews.check_q11_no_header_offline` (dùng venv cây chính khi đứng worktree).
- PASS: 13 body khớp toàn bộ hash thành phần; D02/BCH Q11-2/3/4 đều byte-equal Q8; serializer AST/provider pre-header/price binding đồng nhất bốn HEAD; audit `blocked_io=[]`. Không dựng client/provider, không socket/key/ledger. Không chạy suite/GPU hoặc probe thật.
- Cỡ mẫu quá nhỏ và không ngẫu nhiên theo giờ; kết luận nguyên nhân vẫn là giả thuyết. Không biến số dẫn xuất thành bằng chứng TCP/TLS/body thực tế.
