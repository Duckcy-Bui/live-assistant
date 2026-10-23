# Rà race Space/Esc — chỉ đọc ccdc493

Theo lead17:22, chưa chạy Firefox/cổng/GPU/API. Pin:
`ccdc4933f7d399e205318c693601137963d5b59e`.
`web/tests/smoke-a11y-firefox.mjs` SHA256
`86b24baeb74564142f06206503a51d066426d03a6151c4aad4f0018f67456edc`;
`server/app/fakes.py` SHA256
`d0dbb5ec9826328c0a7ea4c194e1c526dc3ad1eb5b0b23fe1d4f745455bb44ed`.
Đây là phân tích source và đề xuất, **chưa xác nhận nguyên nhân bằng tái hiện runtime**.
Đã gửi la-frontend/lead; không sửa file của frontend.

## R1 — vừa: cửa sổ pending hết trước Space

- Smoke dòng17 đặt end_of_turn_silence_ms1500; fake early_stt_ms450
  (`fakes.py:31,239–246`). Từ STT tạm/turn_pending tới auto-final chỉ khoảng1050ms.
- Sau đợi live-region dòng109, test còn5lần gọi BiDi cho các phím112–114, click117,
  đọc focus118, snapshot119 rồi mới Space120. Predicate đã đúng ở lượt gọi trước
  không bảo đảm còn pending lúc phát phím. Máy chậm có thể làm chanSpace=false đúng
  vì lượt đã auto-final; không nhất thiết là lỗi handler Space.
- Dòng122 chỉ đợi dem-nguoc.hidden: auto-final cũng ẩn, nên riêng điều này không chứng
  minh Space gửi ngay. Cần giữ turn và chứng cứ hành động/ACK của cùng lượt.

**Đề xuất frontend:**

1. Đăng ký waiter **trong trang trước** khi gọi noiGia. Dùng Promise + MutationObserver
   (hoặc observer WS metadata của harness) để nhận pending mới; không busy-loop chặn main thread.
2. Predicate gồm SID đang kiểm, turn mới, `__laSoDo().demNguoc.turn`, conMs>0 và
   dem-nguoc không hidden. Ghi turn/conMs để thấy tình huống hụt cửa sổ.
3. Trong cùng callback/evaluation của trang, chạy các phím không bị bắt, click thật
   theo T4.65/focus, rồi Space; không xen5–8lượt round-trip BiDi vào cửa sổ1050ms.
   Thu `defaultPrevented`, focus trước/sau và `dem.guiNgay` tăng đúng1.
4. Sau đó đợi user_text final/turn_final của **chính turn ấy** và kiểm không commit lặp;
   không chỉ thấy countdown ẩn. Harness chỉ ghi type/turn/state/by, không text/key.
5. Nếu pending đã hết trước tác động thì báo precondition thất bại và dừng ca phụ thuộc;
   không tự hỏi lại/retry tới khi xanh. Có thể trả silence về5000ms đúng cấu hình sản phẩm
   để có headroom, nhưng điều đó không thay predicate/atomic dispatch/ACK.

Timeout trong waiter chỉ là **trần liveness**, không phải sleep để đoán trạng thái đã tới.
Luôn dọn observer/timer ở finally để không rò người nghe sang ca Esc/lần chạy sau.

## R2 — vừa: Esc có thể đọc lượt cũ hoặc chạy sau wait thất bại

- Dòng126 gửi câu gõ tiếp khi test trước mới thấy user final, chưa đợi assistant_done/idle.
- Dòng127 đợi tiền tố “Đang trả lời” không có turn, và **không kiểm boolean choDen trả về**.
  Nó có thể đúng cho câu trước, hoặc timeout rồi vẫn chạy128–129. Câu cũ bị thay thế
  (`fakes.py:623–627`) khiến state đổi trong khoảng hai lần đọc/dispatch; FAIL Esc có thể kéo
  theo từ Space hoặc bind nhầm lượt, chưa chứng minh lỗi Esc trên select.

**Đề xuất frontend:**

1. Đợi câu Space terminal đúng SID/turn: assistant_done đã nhận và player không còn tiếng;
   counter dem.xong/loaDangKeu có sẵn để đối chiếu, nhưng không dùng counter toàn phiên một mình
   nếu có nhiều lượt. Lấy turn từ log WS fake hoặc li.user[data-turn] đã chốt.
2. Đăng ký waiter cho câu mới, rồi submit “kể dài”. Ghi turn mới từ user_text final/DOM
   tương ứng; chỉ đợi speaking/tts_start của turn đó, không dùng nhãn đang trả lời chung.
3. Khi predicate đạt, dispatch Escape trên select và đọc trước/sau trong **cùng** evaluation;
   expect defaultPrevented=false, không gửi interrupt/không đổi cancellation cho lượt mới.
   Nếu cần xác minh gửi gì, harness quan sát WS outbound type/reason, không thêm API hoặc sửa DOM.
4. Sau đó Escape trên body: expect defaultPrevented=true, đúng1interrupt(reason=esc),
   đợi tts_stop/cancelled/assistant_done interrupted của cùng turn và phiên còn bật.
5. Mọi wait bắt buộc phải assert/throw khi timeout. Ca sau phụ thuộc trạng thái trước thì
   ghi dependency-failed/UNRUN, **giữ toàn smoke FAIL**, không chạy tiếp để sinh FAIL Esc giả.

Các móc đang có ở bản ghim: `web/app.js:934–960` (pending/guiNgay), `:966–979`
(li.dataset.turn), `:1185–1192` (state+luotHienTai), `:1538–1570`
(counter/loaDangKeu/demNguoc). Không cần thay deadline hoặc sản phẩm để làm đẹp smoke.
Observer/harness phải được frontend review, rồi kiểm nhiều lượt **sau khi có slot**;
lượt rà này không chạy smoke, không công bố đã sửa flaky.
