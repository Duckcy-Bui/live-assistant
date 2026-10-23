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

## Rà bản sửa 7a2e745 theo yêu cầu frontend17:33

Pin: `7a2e745411f28b6a063cc9d3e5d792881a2be71c`, smoke SHA256
`7ba3b54d86d3b7cbb21ef65d2b9a6c8b778c10823203fe6afd830321696eb067`.
**Đã cải thiện đúng hướng; còn hai cửa sổ race ở source.** Đây là review tĩnh, không chạy
Firefox/smoke/cổng. Số5lần21/21 là bằng chứng frontend báo, QA không nhận là số tự chạy.

Các phần đã sửa: phím âm/click/Space nằm cùng evaluation trong trang113–134, ghi conMs/turn
và counterguiNgay tăng1; booleanwait đã được dùng, thiếu điều kiện thì không submit câu dài
hoặc dispatchEsc; trước câu dài đợi donecounter tăng và player im146–149. Không còn đường
timeout rồi vẫn thao tácEsc như snapshot trước. Toàn smoke vẫn FAIL nếu điều kiện tiên quyết
thất bại; giữ các gate này.

**S1 — vừa, pending waiter còn được đăng ký sau trigger. `smoke-a11y-firefox.mjs:107–113`.**
noiGia bắt đầu ở107; còn wait live-region109 rồi mới gửi pagePromise113. Nếu khoảng giữa
những lần BiDi bị chậm hơn cửa sổpending~1050ms, promise chưa được cài lúc điều kiện tồn tại;
đến lúc cài thì pending đã hết, đợi6s cũng không khôi phục được ca. Bản sửa loại phần lớn
roundtrip nhưng chưa loại cửa sổ này. Không kết luận5lần đạt của frontend là sai hoặc đã tái
hiện flaky; đây là lịch thực thi vẫn được source cho phép.

Cài waiter trước trigger, hoặc gọi noiGia **trong cùng evaluation** sau khi đăng ký listener/
vòng kiểm; lấy lại live-region lúc pending tới ngay trong callback trước phím/click/Space.
Đừng awaitpagePromise đến xong rồi mới trigger từ một lệnh Node sau đó, vì sẽ tự chờ nhau.

**S2 — vừa, Esc còn tách ready khỏi hành động. `:150–156,158`.**
choDen150–151 trả true vềNode, rồi evaluation152 mới dispatchEscselect. Nếu câu dài xong
trong khoảng hai evaluation, Esc đúng trên select vẫn có thể trượt assertion157 vì không
còn nhãn đang trả lời. Gatefalse đã tránh dispatch khiwaittimeout, nhưng không ngăn trạng
thái đổi sauwaittrue. BodyEsc158 cũng ở một lầnBiDi sau nữa; đừng dùng dangTraLoi cũ để
khẳng định tại lúc đó vẫn đang phát.

Đợi lượt mới và speaking ngay trong callback trang, ghi turn trước, dispatchEscselect + đọc
trước/sau trong callback đó. BodyEsc cần kiểm lại đúngturn/cònđangtrảlời trướcdispatch rồi
đợi trạng thái hủy cùngturn. Precondition trượt thì ghi rõ và FAILca, không retry câu khác.

**S3 — thấp, chứng cứ final chưa gắn chặt cùng lượt. `:141–143`.**
li.user[data-turn] tồn tại cả khi chữ tạm: `app.js:1278–1292` tạo cùngli, chỉ bật class `.tam`
trên span cho finalfalse. Predicate hiện ghép li đúngturn với live-region “Bạn nói:” toàn
trang; nên kiểm span khôngtam và/hoặc user_text.final của đúngSID/turn, không dùng vùng chữ
chung làm định danh final. Với kịch bản đơn luồng hiện tại, các gate trước giảm nguy cơ nhầm;
chưa có bằng chứng runtimefalsePASS, không gọi đây là lỗi người dùng.

Sau sửa source, owner kiểm nhiều lượt trên Firefox khi được cấp slot. Lượt QA này không
import hoặc chạy smoke (top-level của nó spawnserver/Firefox), không đổi test của frontend.
