# T5.96 — test CPU và hook smoke cho la-ui

Checklist: [UI-REDESIGN-CHECK.md](UI-REDESIGN-CHECK.md). Helper không tự mở Firefox, server,
cổng hoặc thiết bị; frontend import vào smoke-a11y trên `la-ui`. Không sửa phần web của peer.

## CPU — chạy được ngay, không runtime

```sh
node --test bench/tests/ui-redesign-a11y.test.mjs
node bench/ui_redesign_a11y.mjs --style web/style.css
```

Lệnh thứ hai chạy **từ la-ui** (hoặc đưa đường dẫn style.css của cây UI). Exit0 chỉ khi mọi cặp
đạt4,5:1; exit1 khi FAIL, exit2 khi không đọc/kiểm được nguồn. In sourceSHA và ratio từng cặp.
Không lấy exit0 này thay đo vùng bấm/Tab/Firefox hoặc nghiệm thu.

`checkStyleCss(css[, pairs])` → `{ok, errors, pairs, source_sha256, scope}`. Nền chính20cặp:
chu/phu/nhan/do trên nen/khoi/o, chữ nút chính trên nghe, chữ nói/chen trên nền tương ứng và
khoi, chữ nghe trên nghe-nen, chu/phu trên tin-user. Có block `.l53-cd` thì thêm8cặp của
alias cài đặt: chu trên nen/khung/o, phu/nghe2 trên nen/khung, tren-nghe trên nghe. Màu đồ hoạ nghe/noi/chen không tự thành
màu chữ. Token/cặp chữ mới phải được khai rõ, không hardcode màu mới ngoài tập đang kiểm.

Parser cố ý giới hạn theo L-53: một `:root`, dark-only, hex6 đục hoặc alias `var(--token)`;
riêng `.l53-cd` có một block alias scoped. Chỉ cho màu chữ alias trong selector có scope ấy
(mọi nhánh nếu selector list); không cho prefix gần giống hoặc alias dùng ngoài scope. Token
scoped bị thiếu/vòng/định nghĩa lặp/ghi đè ở descendant/root hoặc literal thay alias đều fail.
Không bỏ qua lỗi `uncovered_text_color` để làm xanh stylesheet mới; mỗi alias chữ được đo
thành cặp với nền thực đã khai trong phạm vi parser. Đây chưa phải computed cascade.
Thiếu token/alias vòng/alpha/cú pháp chưa hỗ trợ thì fail, không đoán màu hoặc bỏ cặp. Đây
không phải CSS cascade engine: gradient, alpha, inherited state, CSSOM thực cần smoke/đo thêm.
Không làm tròn ratio trước chấm, không miễn chữ lớn xuống3:1. Existing a11y-style test của
frontend vẫn giữ để kiểm font tự host/CSP/cỡ chữ/focus và các cặp của stylesheet họ sở hữu.

## Hook frontend thêm vào smoke-a11y — chỉ chạy khi lead cấp slot/cổng

```js
import { scanUiRedesign, checkMainTab, MAIN_BUTTONS, STATUS_IDS }
  from '../../bench/ui_redesign_a11y.mjs';

// Sau welcome, chưa mở modal; ff là kết quả moFirefox() của smoke hiện có.
const mainButtons = [...MAIN_BUTTONS]; // bổ sung ID nút chính mới của thiết kế, không xoá nút cũ để test qua
const statusIds = [...STATUS_IDS];
const page = await scanUiRedesign(ff, {
  mainButtons, statusIds,
  expectedStatusText: { 'den-ket-noi': 'Đã kết nối' }, // câu đúng ui-copy và trạng thái fake đang kiểm
});
ghi('UI L-53: vùng bấm44px, tên/aria-label, ID, trạng thái có chữ', page.ok);
const forward = await checkMainTab(ff, { snapshot: page.snapshot });
ghi('UI L-53: Tab tới đủ nút chính đang dùng được', forward.ok);
const backward = await checkMainTab(ff, { snapshot: page.snapshot, reverse: true });
ghi('UI L-53: Shift+Tab tới đủ nút chính đang dùng được', backward.ok);
// Khi fail, giữ errors/missing/order trong artifact smoke (dữ liệu giả), không chỉ số true/false.
```

API:

- `scanUiRedesign(ff, {mainButtons?, statusIds?, expectedStatusText?})`:
  ff có `chay(expression)` như firefox-bidi. Trả `{ok,errors,checkedButtons,checkedStatuses,snapshot}`.
  Probe đo **rect thật**, tên nút, icon-only cần aria-label; có phát hiện ID trùng/nút chính thiếu,
  enabled tabindex-1/inert, status thiếu chữ hoặc chỉ icon/số/ẩn. Không dùng aria-only/opacity0/
  chữ con display:none để giả chữ đang hiện; không lấy hội thoại/giá trị ô nhập để báo lỗi.
- `expectedStatusText` là map ID→chuỗi nguyên văn đã chốt cho **pha đang kiểm**. ID sai/không nằm
  trong statusIds cũng fail. Default kiểm có chữ nhìn thấy, không tự hiểu nghĩa/duyệt ui-copy.
- `checkMainTab(ff, {snapshot, reverse=false, maxTabs=600})`:
  ff thêm `ctx`, `lenh(method,params)`; phát phím BiDi thật. Trả `{ok,expected,seen,missing,order,reason}`.
  Dừng khi tới đủ, gặp vòng focus trước đủ, hoặc hết bound. Không chỉ đi8Tab và không dùng `.focus()`
  trực tiếp trên từng nút để giả bàn phím đi được. Bound phải là số nguyên1..1000.

Mặc định mainButtons gồm9ID của điều khiển phiên/nguồn/Gửi ngay. statusIds gồm6ID
den-he-thong/ket-noi/phien/nghe/nhin/xu-ly. ID chính phải tồn tại thật; không gắn ID lên wrapper
ẩn để giữ test. Nút hidden/disabled không phải mục bắt buộc Tab **trong pha đó**; nút còn hiện
vẫn phải44×44 và có tên. Không có nút eligible là FAIL, không báo pass bằng tập rỗng.

Frontend cần gọi hook nhiều pha: chưa bắt đầu → phiên bật → đang nghe → chờ chốt/Gửi ngay →
đang nói → nói chen/Hủy → tạm dừng nghe/nhìn → mất/nối lại → lỗi/chạm trần; dùng fake đã có.
Giữ bảng ID đã tới ở từng pha, bảo đảm mỗi nút bị khóa ban đầu được đi Tab khi mở khóa. Các
trạng thái lỗi/warning đang hidden chỉ thêm vào statusIds lúc thực sự được kích hoạt. Pin chữ
theo ui-copy ở từng pha; không ghi sẵn snapshot PASS hoặc thay chữ DOM cho khớp expected.

Cài đặt/thu gọn có tập nút riêng: frontend truyền ID thực, không dùng mainButtons rỗng hoặc
bỏ kiểm main để tránh fail. Kiểm modal có vòng focus riêng và trả focus sau đóng. Helper không
tự mở/đóng panel hoặc đổi trạng thái session, không nhắn request WS và không dùng API.

Giữ smoke-ws và tất cả ID/data-session/data-turn/data-cot, __laTien/__laSoDo, marker G2/export.
Khi test gọi trên UI mới còn thiếu nút/tên/kích thước, giữ FAIL; không skip/nới44 hoặc4,5 để gộp.

## Bằng chứng lượt này

- 34unit CPU PASS31,39ms, Node permission chỉ đọc worktree, không subprocess. Các ca âm:
  màu4,478:1/chữ phụ tối/token thiếu/vòng/alpha, icon tooltip thiếu aria-label, rect43,99px,
  aria-hidden/opacity0/chữ con CSSẩn, ID trùng, status chỉmàu/số, Tab12nút, vòng kẹt, nút vừa
  mở khóa và Shift+Tab. VM DOM/BiDi giả kiểm chính hàm serialize, không dựng snapshot PASS sẵn.
- CLI đọc stylesheet **la-ui M1 e9e2e95**, SHA
  `7500fc7b79cf2415000169db62e89d21e4ea0290228cfbc46dd574b97bf3d91a`:20/20cặp đạt,
  nhỏ nhất4,905257:1 (`nut-chinh-chu/nghe`). Chỉ đọc file peer, không merge WIP/chỉnh web.
- **Chưa chạy Firefox/877x/smoke/thiết bị/API/GPU**; vùng bấm/focus/trạng thái trên DOM UI thật
  vẫn UNRUN. Frontend gắn helper vào nhánh la-ui, lead review/gộp và cấp phép chạy smoke sau.
