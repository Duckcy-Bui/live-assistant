# Rà trước buổi bù và dry-run hậu kiểm — 23/10/2026

Theo lead16:59: CPU nhẹ, không GPU/877x/Firefox/API. **Chỉ chạy fixture và rà checklist**;
không khảo sát trạng thái cổng, GPU, key, ledger hoặc log buổi thật. Các ô dưới đây **chưa tick**,
không phải xác nhận máy sạch hoặc GO. Lead cấp quyền/runtime revision/trần riêng khi bắt đầu.

## Dry-run đã kiểm

- Code QA `bdd2ef1b6a7443711c45b544020e1cbfacf12547`, đã được lead gộp main `4b474d5`.
  Tại lần rà, diff main→QA của script/docs/bộ fixture hậu kiểm rỗng; không merge nhánh WIP.
- Bắt đầu/kết thúc theo đồng hồ máy: **2026-10-23T17:00:13+07:00** (cùng giây).
- Gọi `bench.g2_retake_after.main(['--dry-run', '--out-dir', NEW])` dưới OFFLINE_GUARD,
  audit chặn mọi socket.bind/connect/sendto và subprocess.Popen. Không mở cổng, đọc key hoặc GET.
- Thư mục mới trong worktree QA:
  `data/acceptance/qa-retake-after-dry-20261023-170013/`.
  Raw evidence giữ ở `/home/duckcy/work/live-assistant/.worktrees/la-qa/` + đường dẫn này.
  Có `qa-confirmation.json`; không ghi đè một đợt trước.
- `result.json` SHA256:
  `8cd3b52c44469c3c0a742fcb4b5f3c8206cfe4b23d75bbe9dcd570c4352e944d`.

| Điểm kiểm fixture | Kết quả |
|---|---|
| Chuỗi và exit | 7 bước đúng thứ tự, COMPLETE_DRAFT, exit0, get_count0 |
| Cổng T5.89 | CLEAN_AT_SNAPSHOT, pending=[], reserved_count0 |
| Tiền | Ledger7,25đ, shop7,25đ; within_10pct=true **chỉ là dữ liệu giả** |
| Giữ unknown | Unknown TTS4đ; LLM recovered-known3,25đ, không hoàn/trừ unknown |
| Nội dung | 3 thẻ NEEDS_REVIEW, 27 UNRUN, 0 tự PASS/FAIL; 1 UNMARKED, 1 phụcancel riêng |
| Timing | 5 lượt giả, rawp50/p90=200/200ms; không calibration nên measured0/L-21null |
| LLM summary | 1 cohort cuối/1attempt; stopping và final trùng không cộng đôi; LLMunknown0 không xoá TTSunknown4đ |
| Quyền và nguồn | Dir0700, mọi file0600; mọi hash output bước1..7 khớp report |
| Nghiệm thu | Cả5 dòng ghi FIXTURE — KHÔNG NGHIỆM THU |

Đây là một lần CLI fixture mới sau khi lead gộp, không phải chạy lại toàn bộ unit hoặc buổi G2.
Hướng dẫn CLI/manifest: [G2-RETAKE-AFTER.md](G2-RETAKE-AFTER.md).

## Checklist pre-GO — cần lead xác nhận lại sát giờ thật

| Cổng | Phải có trước bước tiếp | Hiện tại |
|---|---|---|
| Quyền và bản chạy | GO mới, trần buổi/ngày, một lần trả tiền, revision/config/profiles/bộ mẫu đã ghim; model/giá/key path đúng Live Assistant. Không dùng grant cũ | CHƯA KIỂM THẬT |
| Drain cũ trên key | Không còn request trả tiền hoặc pump drain từ mọi phiên cũ; pending có end/settle đầy đủ, reserved **toàn ledger/mọi ngày** bằng0. Bằng chứng trace+ledger RO/cảWAL; thiếu telemetry thì chưa xác nhận sạch | CHƯA KIỂM THẬT |
| Cổng, tiến trình, GPU | Lead/agent có phép kiểm fresh PID/worker và8770 trống trước launcher; không mở Whisper/VieNeu thứ hai. Micro được trả sau trang đo click. Cổng click8776 khác app8770; không tự khởi động khi chưa cấp phép | CHƯA KIỂM THẬT |
| Usage-before | Chỉ sau khi drain cũ sạch và mọi agent khác HOLD API. Snapshot mới của đúng key/ngày, ledger-before/by_status/unknown đủ, at có múi giờ, SHA. GET lỗi/đổi ngày/còn request khác thì dừng, không retry tự động | CHƯA CHỤP/CHƯA GO GET |
| Phạm vi buổi | Thư mục0700/tệp hội thoại0600 mới, run_id thống nhất; ghi SID mới khi welcome. Marker dùng một lần; maincard và5lượt phụ riêng; không ghép theo thứ tự | CHƯA KIỂM THẬT |
| Thiết bị/riêng tư | Chủ dự án xác nhận micro50%, click thật/đúng điều kiện AEC/NS/AGC, chọn cửa sổ viewer. Không thấy displaySurface thì vẫn phải tự kiểm nguồn; cảnh báo không chứng minh chọn đúng. Không đưa mã/đáp án vào ảnh | CHƯA KIỂM THẬT |
| Kế hoạch kết thúc | Dừng sinh lượt mới nhưng giữ server sống tới drain sạch; pin trace/turns/logsummary+mapping/cohort. Hậu kiểm được cấp manifestSHA/GOref/trần; gate→shutdown đúng launcher/cleanup→usage-after→diff→readers. Giữ hội thoại trước đóng trang | ĐÃ CÓ CÔNG CỤ/FIXTURE; BUỔI THẬT UNRUN |

**Khác biệt pre-GO và post-session:** T5.89 sau buổi dùng `--since=usage-before.at` và tập SID
của buổi. Khoản reserved trước baseline nằm riêng và không chặn cổng của buổi mới. Vì vậy
`CLEAN_AT_SNAPSHOT` sau khi lọc **không chứng minh** key đã hết drain cũ trước GO. Pre-GO phải
kiểm phần cũ riêng, không tạo usage-before trước rồi dùng bộ lọc thời gian để bỏ nó. Unknown
đã kết thúc vẫn giữ tiền; không yêu cầu xoá unknown lịch sử hoặc đổi thành known/0 để qua cổng.

**Giới hạn công cụ hiện có:** hậu kiểm một lệnh bản đầu hỗ trợ một SID. Nếu buổi bị mất phiên
và có SID mới, không sửa ledger hoặc bỏ SID cũ để ép qua: báo lead và dùng T5.89 nhiều
`--session-id`/nguồn đã ghim, rồi parser/reader theo từng SID với phạm vi tiền toàn buổi được
xác minh. `LLM_DRAIN_SUMMARY` chỉ LLM, không thay gate TTS/mọi phiên. Không lấy một phút chờ
hay `within_10pct=true` làm bằng chứng drain sạch.

**Docs cần đối chiếu hiện trạng:** `docs/spec/g2-retake.md` đầu file/bước4–5/11 còn ghi
T5.83/T5.89 là nháp/chờ gộp; code đã lên main theo lead (`f0411b1`, `143e7eb`, `4b474d5`).
Đã có source/unit/fixture không đồng nghĩa buổi thật đã nghiệm thu. Gửi la-po cập nhật câu
trạng thái, không sửa tài liệu do la-po sở hữu và không bỏ kiểm cửa sổ/ACK/clipboard thật.

Trong lúc chưa GO: **không** chạy lệnh kiểm cổng/GPU, GET usage, app, click hoặc Firefox từ
checklist này. Mọi quyền/nguồn/thời điểm thật vẫn do lead cấp và ghi lại đúng buổi.
