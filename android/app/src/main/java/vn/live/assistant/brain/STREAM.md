# A3 — Messages/SSE và drain, chưa bật mạng trên Android

Mốc 2026-10-24T00:00:19+07:00, sau a56a659 + 8104bc4 trên la-brain-android-a3.
Phạm vi lead23:39/23:44: client streaming và luật tiền, chưa coordinator/UI.
Không INTERNET trong manifest, không key thật/Keystore, không API trả tiền,
không A06/adb/GPU. HTTP trong test chỉ JDK HttpServer tại127.0.0.1:cổng ngẫu nhiên.

## Interface cho la-frontend

```kotlin
val client = ShopMessagesClient(keyProvider = { /* caller cung cấp khi có quyền chạy */ "fixture-only" })
val handle = client.start(MessagesCall(requestId, profile, text, rate), turnGate) { delta ->
    // Callback chạy trên worker. UI tự post về main, callback phải nhanh.
}
handle.delivery.whenComplete { result, error -> /* hết chữ/ mã lỗi; không đợi tiền */ }
handle.settlement.whenComplete { result, error -> /* ledger đã chốt hoặc giữ unknown */ }
handle.stopDelivery("huy") // hoặc dung_phien/barge_in/superseded/hedge_lost/final_audio_timeout
// Dừng hẳn session: chặn call mới, tắt output các call cũ; vẫn thu usage.
val drained = client.shutdown() // CompletionStage<Void>; chờ trước khi coi đã sạch.
```

`close()` chỉ gọi shutdown bất đồng bộ, không chờ UI và không ngắt pump. Khi cần
bằng chứng dọn xong phải chờ shutdown completion. Không gọi cancel/interruption
vào HTTP. Client riêng từng session; session mới dùng ledger bền vững cũ nhưng
client mới. Nếu Android giết process, khoản reserved/unknown vẫn còn; chưa có
foreground-service coordinator chứng minh sống qua kill/reboot.

`delivery` hoàn tất khi EOF hoặc tắt output. `DeliveryResult.completed=false`
đi kèm mã (first_text_timeout, total_after_text_timeout, user_stop/huy/dung_phien,
...); hủy không tự có nghĩa lỗi shop. `settlement` xong sau ledger; khi ép hết hạn
có thể xong trước pump (xem phần sửa P2 dưới),
trả outcome/status/vnd/usage/headerMs/firstTextMs/effectiveHeaderMs và usage basis.
Các lỗi preflight/start ném `StartRejected(code: StartCode)` trước POST; UI bắt
đúng kiểu này, lấy code.wire, không bắt mọi IllegalStateException làm lỗi người dùng. Key provider chỉ được gọi sau reserve, không
đọc file key trong module. Không log message exception/body/header credential.

## Giữ chỗ và stream

- Body do PromptBuilder tạo từ bản copy image/history, stream=true. Giữ chỗ bằng
  Pricing (UTF-8 + ảnh + history, input/cache giá cao nhất, full output cap).
  Budget từ chối thì không đọc key, không POST, không có row mới.
- Cancel trước gửi: nếu đã reserve thì settle0 final. Key provider lỗi/key sai
  trước POST cũng0 final. Mốc đã gửi chỉ đặt ngay trước output.write(body), SAU connect() và getOutputStream.
  DNS/refused/permission/TLS lỗi trước mốc này final0; sau mốc này mọi lỗi mạng
  vẫn bảo thủ unknown. Timer bắt đầu từ connect, không cộng thêm thời gian kết nối
  vào hạn chờ chữ. Giai đoạn connect có hạn8s riêng, chưa ghi body thì final0.
- Parse SSE tăng dần theo byte, UTF-8 strict; dữ liệu JSON giới hạn event1MB và
  nesting64, bác duplicate keys/bool/fractional token counts/surrogate lỗi.
  Thinking block bị bỏ qua, text_delta gửi từng phần, usage cumulative update
  (không cộng lại cache/input ở message_delta). Không retry hoặc hedge tự động.
- `message_stop` chỉ đánh dấu kết thúc giao thức, vẫn đọc tới EOF HTTP. HTTP lỗi,
  không SSE, JSON lỗi vẫn đọc nốt byte, giữ unknown; không đóng ngay lúc parser lỗi.
- EOF+message_stop+usage hợp lệ → settle estimated theo usage cuối. Zero input+cache
  của request không rỗng dùng inputBound, ghi request_bound_zero_usage. Chỉ có
  message_start usage hoặc thiếu số output cập nhật thì output ước UTF-8/3, basis riêng. Thiếu usage/giá hoặc
  stream bị ép đóng/lỗi → unknown ở đủ reservation; không tự settle0.
- HttpURLConnection: không proxy, không redirect, fixed-length POST. Endpoint
  production duy nhất https://api.shopaikey.com/v1/messages, fixture HTTP chỉ
  127.0.0.1 có port tường minh. Không dependency runtime mới; codec JSON thuần Kotlin.

## Deadline và L-36

StreamPolicy mặc định: header8s; collect header30s khi reserve≤40đ; firstText8s;
totalBeforeText12s; totalAfterText30s tính từ send; idle30s; drain90s; pool4.
Thông số inject để test bằng đồng hồ giả; hạn output và hạn thu usage tách nhau.
Không reset deadline khi caller promote. Hạn12s trước chữ hiện thường bị hạn
firstText8s kết thúc sớm hơn; đây là deadline **request**, chưa phải coordinator
2attempt/lượt hay watchdog final_audio12s. Coordinator sau này phải gọi
stopDelivery(final_audio_timeout) đúng mốc chốt lượt; client vẫn drain.

Sau header chỉ ba trần chính sách được đóng stream: idle_30s, drain_90s,
pool_full. Hết hạn giao chữ chỉ detach, không disconnect. Pool drain tối đa4,
xếp theo thời điểm detach; request mới cần vào pool thì đóng oldest trước.
Tối đa2 request active riêng pool drain, không tính drain vào2 active. Nếu có4
transport đang bị ép đóng mà chưa chịu kết thúc thì start bị transport_stalled,
để không tạo vô hạn worker; không reserve/POST thêm trong tình trạng đó.
Mỗi forced close trace WARNING gồm reason/model/request_id, notice tối đa1/60s.
No-header có hạn8/30s từ lúc bắt đầu kết nối, trace ghi effective_header_timeout_ms;
connect trước body có hạn8s. body_start_ms cho biết lúc bắt đầu ghi body, còn
header/TTFT gồm thời gian kết nối. Không xem kết nối TCP thành bằng chứng đã gửi body.

Heartbeat byte làm mới idle, không gia hạn90s drain. EOF đã về thì watchdog
không đổi request sang unknown trong khi SQLite còn đang settle. Shutdown và
hủy UI không dừng scheduler/drain; chỉ đóng executor sau tất cả settlement VÀ
transport kết thúc. Chốt unknown không được coi là transport đã sạch.
Trace chỉ metadata: ID/model/outcome, usage, cost/basis, elapsed/header/TTFT,
byte count, reserve và lý do bỏ; không text/prompt/ảnh/key.

## Bằng chứng JVM

**107 passed, 0 failure/error/skip**, Gradle offline BUILD SUCCESSFUL8s:
74vector(v1=36,v2=38),10 invariant lõi,6 parser,13 HTTP client,4 DoKhung.
Test HTTP dùng com.sun.net.httpserver của JDK, qua reflection vì Android
bootclasspath của AGP không chứa module jdk.httpserver lúc compile. Không tải
thư viện/test runtime mới, không sửa build.gradle ở mốc stream.

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 \
GRADLE_USER_HOME=/home/duckcy/.gradle ./android/gradlew -p android \
  --offline --no-daemon --max-workers=2 :app:testDebugUnitTest
```

HTTP fixture kiểm: giữ sau message_stop tới EOF; hủy thua hedge/nói chen/
superseded/huy/dung_phien/final_audio_timeout vẫn settle usage, không phát chữ
muộn; late header8s phục hồi usage; header30/guard8 hết hạn unknown; tổng sau
chữ timeout vẫn drain; idle và90s drain (heartbeat mỗi20s, đúngbiên89999/90000);
4drain+active mới rồi detach evict oldest, notice không lặp; HTTP503/302/khôngSSE/
JSONlỗi/truncated/thiếuusage giữ đủ tiền và khôngretry; hếtquỹ khôngđọckey/POST;
admission hủy chốt0; key exception khônglộmessage; active≤2; zero input basis;
EOF lúc ledger settle đang chờ không bị watchdog cắt lại.

Parser kiểm chunks1/2/3/7/whole, Unicode Việt/emoji, thinking, usage lặp, JSON
multiline/comment, quá dài, bool token, UTF-8/surrogate lỗi. Vector v1/v2 giữ
nguyên artifact Python. Chưa xuất thêm release vector SSE từ Python; các ca
SSE/HTTP ở đây là fixture JVM theo contract, không gắn nhãn Python parity.

Giới hạn: chưa chạy API shop/Android HTTP thực, chưa TLS emulator hoặc SQLite
instrumentation; chưa Keystore, service lifecycle hoặc app ghép. Chưa tự hedge,
chưa selector/per-turn4drafts/coordinator, không tăng quyền manifest. Những kết
quả này không cấp GO trả tiền và không phải A3/A4 nghiệm thu.

## Review V1/V2/T1/T3 — 2026-10-24T00:14:27+07:00

**113 JVM test PASS**, 0fail/error/skip, Gradleoffline9s; gồm107 ca cũ và6 ca
ConnectionBoundaryTest. Ca mới inject HttpURLConnection giả: UnknownHost,
ConnectException, SecurityException, SSLHandshakeException, SocketTimeout trước
body→final0; TLS lùi đến getOutputStream nhưng chưa write cũng0; write đã bắt đầu
rồi lỗi→unknown đủ reserve; hủy/timeout lúc connect không viếtbody; thứ tự
connect→getOutputStream→write; typed StartRejected không đọc key; empty response
vẫn settle usage, delivery báo empty_response. HTTP loopback cũ vẫn chạy.
Không sửa parser/usage ở commit V1/V2; phát hiện QA thiếu output usage làm riêng.

`SettlementResult.sendPhase` là enum NOT_SENT("not_sent") hoặc
BODY_STARTED("body_started"), nghĩa là đã bắt đầu gọi write body (không bảo đảm
mọi byte tới shop). `reserved` cho biết call này đã được giữ chỗ hay chưa;
status/vnd giữ kiểu cũ (null nếu chưa reserve). UI chỉ báo không phát sinh tiền
khi settlement có sendPhase=NOT_SENT, status=FINAL, vnd=0; không suy từ delivery.
Thông tin này cũng có trong attempt_end trace. HTTP 401 của shop là http_error
với httpStatus=401, khác key_unavailable/invalid_key của app trước gửi.

`budgetReason` trong DeliveryResult/SettlementResult có DAY/HOUR/GO/UNKNOWN
(wire day/hour/go/unknown), chỉ khác null khi budget_denied. Gate hiện trả lý do
gộp BUDGET nên producer gửi UNKNOWN; **không suy đoán ngày/giờ từ snapshot**.
Quỹ GO chưa có gate runtime ở client này, không giả đã kiểm. Khi cần cụ thể phải
mở rộng admission transaction, không đoán ở UI; hiện dùng câu quỹ chung của PO.

`whenComplete` có thể chạy đồng bộ dưới lock worker, hoặc ngay trên luồng đăng ký
nếu future đã xong. UI phải **luôn post** cả onText và completion/error vào cùng
Handler, không chạy inline dù đang trên main. Khi đổi lượt phải bỏ delta đã post
của lượt cũ theo identity như DieuPhien. Callback không được chờ ngược pump/main.

Ảnh MessagesCall.image là **JPEG**, PromptBuilder luôn gửi image/jpeg. A2/A3 hiện
576×1280, JPEG90 (TB80KB theo frontend); không đổi kích thước/nén trong client.
Caller kiểm còn nhìn và khung hiện tại hợp lệ; builder không tự lấy ảnh cũ.

Android dùng HttpURLConnection/OkHttp khác JDK: chưa chứng minh connect() hoàn
thành TCP/TLS trên A06 hoặc không dồn handshake vào write. Fixture kiểm cả lỗi ở
connect/getOutputStream; nếu Android trì hoãn lỗi tới write thì vẫn unknown bảo
thủ. Cần instrumentation trước GO, không gọi kết quả JVM là đã sửa đúng runtime
Android. Không xin INTERNET hoặc thử TLS/key thật ở đây.

## Bảng mã đóng cho UI và la-po

Đây là ý nghĩa kỹ thuật để PO soạn câu; không tự đặt câu hiển thị mới. Không đưa
exception.message hệ thống hoặc response body vào UI. Không còn reason=http_NNN:
HTTP luôn http_error, httpStatus là int100..599 hoặc null nếu không đọc được.
Các constructor config/call helper ngoài start vẫn có thể báo lỗi lập trình;
chỉ lỗi từ start được gom StartRejected như bảng dưới.

### Người dùng cần biết (PO ánh xạ câu)

| Mã | Nơi | Ý nghĩa / tiền |
|---|---|---|
| invalid_frame, request_too_large | StartRejected | Chưa giữ chỗ/gửi; ảnh hoặc yêu cầu không hợp lệ |
| invalid_model, invalid_price | StartRejected | Model/giá cấu hình không dùng được; chưa gửi |
| transport_stalled | StartRejected | Transport cũ chưa dừng; không reserve/request mới |
| budget_denied | delivery/outcome | Thiếu quỹ; budgetReason=unknown hiện tại, không POST mới |
| key_unavailable, invalid_key | delivery/outcome | Key trong app không dùng được; chưa body, final0 khi có reserve |
| permission_denied | delivery/outcome | Thiếu quyền trước body, final0; không tự thêm INTERNET |
| dns_error, connect_error, tls_error, connect_timeout | delivery/outcome | Chưa bắt đầu body, final0; không retry ngầm |
| http_error | delivery/outcome | Shop trả HTTP khác200; xem httpStatus, vẫn drain/unknown |
| network_error | delivery/outcome | Lỗi sau mốc body, giữ unknown |
| header_timeout | delivery/outcome | Đã bắt đầu body, chưa header đúng hạn; unknown |
| first_text_timeout, total_turn_timeout, total_after_text_timeout, final_audio_timeout | delivery | Hết hạn giao chữ/tiếng; vẫn có thể thu usage và settle sau đó |
| not_sse, invalid_sse, upstream_error, truncated_stream | delivery/outcome | Dữ liệu stream lỗi; vẫn drain, không tự bỏ tiền |
| empty_response | delivery | EOF/giao thức xong nhưng không có chữ; tiền vẫn theo usage, outcome có thể complete |
| idle_30s, drain_90s, pool_full | delivery/outcome + WARNING | Ép đóng theo L36, unknown đủ reserve |
| llm_drain_cost_unknown | notice | Notice chi phí chưa rõ, tối đa1/60s |

### Mã nội bộ / điều khiển (không hiện nguyên chuỗi)

| Mã | Nơi | Cách dùng |
|---|---|---|
| invalid_request_id, invalid_history, invalid_max_tokens, invalid_body | StartRejected | Caller/config sai; chưa reserve/POST |
| client_closed, active_limit, duplicate_pending | StartRejected | Vòng đời/lập lịch; không thử lại tự động |
| speculative_cap | delivery/outcome | Chưa POST; coordinator có thể hoãn tới promote theo L46 |
| duplicate | delivery/outcome | Ledger đã có ID; không dùng lại để gọi shop |
| cancelled_before_send | outcome (delivery có thể đã là huy/...) | Chưa body, final0 nếu reserve đã có |
| user_stop, huy, dung_phien, session_stop, barge_in, superseded, hedge_lost | delivery | Điều khiển, không tự coi là lỗi nhà cung cấp; settlement muộn vẫn tính |
| consumer_error | delivery | Callback chữ lỗi; bỏ output, vẫn drain/settle |
| missing_usage, missing_price | delivery/outcome | Không đủ bằng chứng chốt tiền; giữ unknown |
| ledger_error | delivery/outcome | Lỗi sổ tiền; không coi cohort sạch hoặc đã đối soát |
| complete | outcome | EOF/giao thức hợp lệ; không thay nghiệm thu/đối soát |
| null | delivery.reason | completed=true; có chữ được xử lý bình thường |

Mặc định Android vẫn240 token theo đính chính lead00:12, giống cấu hình PC hiện
hành; chưa từng commit160 ở nhánh này. Day5000/hour7000 không đổi.


## Ba P2 QA — 2026-10-24T00:23:49+07:00

Nguồn tái hiện: QA `98f2eb94d58712f621f868762935b73e3e368753`, bốn probe
trên `f6054e6`: consumer_error đã đạt; thiếu output usage, future công khai và
forced drain chưa EOF trượt. Commit này sửa theo chốt lead 00:17. Mặc định vẫn
**240 token**, ngày 5.000đ / giờ 7.000đ; không đổi config, manifest hoặc UI.

1. Usage chỉ cập nhật nguồn/mốc byte đầu ra khi event có `output_tokens` rõ ràng.
   `message_delta` thiếu usage hoặc usage rỗng không biến output0 của message_start
   thành số cuối. Khi chưa có số cuối, hoặc output0 trái với chữ đã nhận, dùng
   ceil(UTF8/3), basis `stream_utf8_div3`. Có usage output dương rồi thêm chữ:
   cộng ceil(byte sau watermark/3), basis `usage_plus_stream_utf8_div3`.
   Đây vẫn là **estimated**, không giả số đếm chính xác của shop.
2. `delivery`, `settlement` và mỗi giá trị trả từ `shutdown()` đều là future phụ.
   Caller cancel/complete/ép timeout bản ngoài không sửa future nội bộ, không tắt
   scheduler, không mở cổng shutdown. Chặn output vẫn qua stopDelivery; giữ quy tắc
   callback luôn post vào main, không chặn luồng gọi.
3. Hết hạn header/idle/drain hoặc pool_full: giành quyền chốt **một lần** dưới lock,
   chuyển chốt tiền sang executor riêng; với body đã bắt đầu ghi, markUnknown giữ
   **đủ reserve**, không chờ read/disconnect/EOF. Connect chưa ghi body vẫn final0.
   `disconnect()` chạy luồng khác, best-effort. EOF/usage muộn không settle lại.
   `attempt_end` phát một lần ở chốt tiền, forced path usage/output_bytes=null
   (không đọc parser đang bị worker thay đổi); `transport_end` chỉ phát khi đường
   đọc và disconnect thật sự trở về.

**Settlement xong không phải shutdown xong.** Shutdown vẫn chờ future transport
nội bộ và settlement; socket không chịu đóng có thể khiến shutdown còn pending.
Không báo dọn sạch, không nhả tài nguyên theo future UI bị hủy. Request mắc vẫn
nằm trong pending; đủ bốn transport đang bị ép đóng thì request mới bị
`transport_stalled` trước reserve/POST. Không tạo vô hạn worker để lách cổng này.
Đường đọc dừng vòng lặp sau forced flag; read đang mắc vẫn phụ thuộc transport.
Không khẳng định Android đóng socket được trong thời gian giống JVM.

Bằng chứng owner: **120 JVM test PASS**, 0 failure/error/skip, Gradle offline 8s:
113 cũ + 7 hồi quy. StreamLifecycleRegressionTest lấy bốn probe QA làm gốc, thêm
watermark, future lỗi/timeout và bốn transport mắc. Các ca idle/drain90/pool_full
cũ nay đợi settlement TRƯỚC khi nhả EOF. Ca EOF muộn kiểm tiền vẫn unknown và
attempt_end đúng một lần; shutdown vẫn pending trước EOF. Chưa phải QA độc lập
hoặc runtime Android. Không chạy API, key thật, GPU, adb, không thêm INTERNET.
Lệnh như phần JVM phía trên; chứng cứ máy đọc ở test/resources/brain/
STREAM-P2-JVM-RESULT.json. QA kiểm độc lập hash mới trước khi đóng review.


## L-60: cổng run bắt buộc trước HTTP

Xem RUN-BUDGET.md. Client gọi reserveForPost: không có run hoặc quỹ GO bị từ chối → budget_denied, budgetReason=go, NOT_SENT, reserved=false, không đọc key/không HTTP. Ngày/giờ vẫn unknown reason như trước. Settlement/drain không đổi; mọi row mới được gửi có runId/runCapVnd để đối soát.
