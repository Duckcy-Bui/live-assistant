# G2 bù buổi 1 — đã dừng theo L-55, không chấm thẻ

GO `G2-RETAKE-20261023-2145`, trần 3.000đ. Máy chủ từ main
`a801501a27e55675e34b9ca73161cd7bf95521f5`; SID `s_86094b68938c7400`.
Chủ dự án dừng thử nghiệm; lead xác nhận L-55 lúc 22:13 ngày 23/10/2026.
Không chạy lại, không mở buổi 2. Giờ dưới đây lấy từ máy, múi giờ +07.

## Kết quả chốt

| Mục | Kết quả |
|---|---|
| Lượt trả lời | 11 `assistant_done`, cả 11 `acceptance=null` → **UNMARKED**, không gán thẻ ngược |
| Model thắng | `claude-haiku-5-5` ở cả 11 lượt; 14 request LLM đã gửi đều model này |
| Âm thanh theo ACK | 32/32 câu có `sentences_played`; không `failed_segs`, không `interrupted` hoặc `reason` lỗi trong 11 bản hoàn tất |
| LLM drain | Cohort 1 `drained`, pending=0, reserved=0, unknown=0, missing_ledger=0, `llm_clean=true` |
| Request LLM | 14 đã gửi/hoàn tất; 3 recovered-known; thêm 1 attempt `cancelled_before_send`, không tạo khoản tiền mới |
| Tiền shop buổi này | **129,2915đ**, bằng 4,31% trần 3.000đ |
| Tiền ledger buổi này | **129,2785đ**, toàn bộ `estimated`; unknown mới **0đ** |
| Lệch ledger − shop | **−0,0130đ**, `diff_pct=-0,01%`, `within_10pct=true` |
| Dọn máy chủ | 8770 không còn listener; launcher 122731, server 122742, worker VieNeu 122901 đều đã mất trước GET after |

ACK là bằng chứng trang báo đã phát, không thay xác nhận nghe thật của chủ dự án.
Đối soát tiền khớp trong cửa sổ này; đây **không phải kết luận nghiệm thu G2**.
11 lượt không nhãn không được tính là đủ 30 thẻ hoặc tự chấm đạt nội dung.

## Trình tự thực tế

1. App cũ 69599 đã tắt, QA kiểm toàn ledger/mọi ngày reserved=0 và pending rỗng
   lúc 21:49:44. Không có lần chạy trả tiền khác theo lệnh đóng băng của lead.
2. App mới 122742 bật 21:58:10, đúng config cây chính, có
   `vad_trace_path=data/traces/g2-retake.jsonl`, `log_text=false`.
   Lead xác nhận chủ dự án trả settings về mặc định trước Bắt đầu; model thực tế
   được kiểm lại từ attempt/turn log, không suy từ dòng chữ trên trang.
3. **22:01:00**: đúng **một GET usage-before**, trước Bắt đầu theo xác nhận của lead.
4. QA theo dõi thụ động; báo ngay 5 lượt đầu UNMARKED lúc 22:08, cập nhật 11 lượt
   UNMARKED và drain sạch lúc 22:11. Không tự thao tác app, thử lại hoặc gán thẻ.
5. Lead 22:13 bỏ bài 30 thẻ theo L-55: không cần hội thoại, cho chủ dự án Ctrl+C;
   đổi sang một lần chụp after trực tiếp sau shutdown. **Không chạy**
   `bench.g2_retake_after --live`, không nhập/xác nhận `SHUTDOWN` thay công cụ.
6. **22:15:25**: 8770 trống và ba PID thuộc buổi đều mất. Kiểm lại 22:15:40,846,
   toàn ledger reserved=0; tạo marker lần thử O_EXCL, rồi gọi CLI snapshot.
7. **22:15:41**: đúng **một GET usage-after** thành công. Tổng cả buổi: hai GET
   (một before, một after), không retry. Sau đó `shop_usage.diff` chỉ xử lý hai tệp
   trong máy, không gọi mạng.

## Đối soát tiền

| Nguồn | Before 22:01:00 | After 22:15:41 | Chênh buổi |
|---|---:|---:|---:|
| Shop, đồng | 3.091,8355 | 3.221,1270 | **129,2915** |
| Ledger ngày, đồng | 3.728,1288 | 3.857,4073 | **129,2785** |
| Unknown ngày, đồng | 751,7851 | 751,7851 | **0** |
| Số dòng `estimated` | 337 | 351 | 14 |
| Số dòng `final` | 697 | 731 | 34, tổng **0đ** |

Unknown 751,7851đ thuộc baseline cũ, vẫn giữ nguyên; không trừ unknown để ép số khớp.
Ledger đã đọc bằng SQLite `mode=ro`/`query_only`, không sửa số tiền hoặc gán lại dữ liệu.
Delta shop quy cho buổi này theo việc lead giữ mọi lần gọi trả tiền khác ở HOLD.

## Vướng mắc công cụ cần sửa sau buổi

Preflight `drain_check` cho `pending=[]`, reserved=0, source_issues rỗng, nhưng
`BLOCKED`: **34 dòng TTS `final` 0đ không có kind**, trong đó **27 dòng bucket NULL
không gán được SID**, 7 dòng có bucket SID nhưng vẫn thiếu kind. Công cụ xem chúng
là thiếu bằng chứng end, không phải đang treo tiền. Đủ 48 dòng ledger mới gồm
14 LLM estimated và 34 TTS final; không bỏ các dòng 0đ khỏi bằng chứng.

Vị trí xử lý hiện có: `bench/drain_check.py:165` chỉ bind kind LLM từ
`cost.last.llm_attempts`; `:265` yêu cầu end khi kind không phải TTS;
`:293`–`:295` chặn unresolved/incomplete. Nguồn cost hiện chưa cấp danh sách ID TTS
để reader bind tương tự. Không sửa admission/ledger/reader trong khi đo.

Lead 22:17 giao sau báo cáo: chờ hash schema từ brain, bổ sung reader
`cost.last.tts_requests` và test giả; **không sửa dữ liệu buổi G2 này**.
File cohort đề xuất vẫn `confirmed=false`, không được dùng để vượt gate.
Hội thoại rỗng không được thay bằng JSON giả; không chấm nội dung theo L-55.

## Bằng chứng riêng trong máy

Thư mục `data/acceptance/g2-retake-20261023-2145/` quyền 0700; các snapshot,
marker, kết quả và file hội thoại đã tạo đều 0600. Không commit log hay chữ hội thoại.

| Tệp | SHA256 |
|---|---|
| `usage-before.json` | `80bf3a9bdeacc77f02d6d5c58adf2c9b7adf2790ad5b79a080415906438da08a` |
| `usage-after.json` | `f0ff1661303f483b56c8a82c9bb6533e0a4357ce889091bcbe3f9c77c8322a85` |
| `close-evidence.json` | `7e19a34e44df737dbf3faeeecd2bb20c172c38e6595f2751991726b2327af3ef` |

`close-evidence.json` ghim thêm SHA của operational/turns/server/VAD sau đóng,
32/32 ACK, tổng kết LLM và cổng bị chặn. `cost-diff.json` lưu nguyên phép đối soát;
`usage-after-attempt.json` lưu thời điểm kiểm port/PID và marker lần thử duy nhất.
Không có manifest live hợp lệ hoặc báo cáo chuỗi tự động COMPLETE_DRAFT: lead đã
đổi đường hậu kiểm trước khi chạy wrapper.

Calibration đã lưu riêng: 105,625ms, 5/5 click, spread 0,33ms; điều kiện ghép với
phiên vẫn null, không tự đổi thành true. Trace có hai mốc `session_start`
21:58:40,978 và 21:58:41,009 (khởi tạo VoiceSession, trước before), half_duplex=true;
không có SID trong trace nên không suy quan hệ 1:1 với SID từ hai mốc này.

Kiểm báo cáo bằng phép tính Decimal, đối chiếu delta/status và SHA tệp thật; không
chạy test/GPU/Firefox hoặc API ngoài hai snapshot được GO. G2-01/02/04/05 chưa
được nghiệm thu qua buổi này; chỉ phép đối soát G2-03 ở trên có số đo khớp.
