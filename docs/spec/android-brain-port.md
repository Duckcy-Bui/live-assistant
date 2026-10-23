# Android: chuyển phần brain và giữ các luật tiền

Bản thiết kế offline theo L-58 (23/10/2026): app Kotlin độc lập trên Samsung
Galaxy A06, làm song song với bản máy tính. **Chưa có code Kotlin, gọi mạng hay kết quả trên điện thoại.** Bộ đầu tiên
38 vector CPU ở `server/brain/android_vectors/v2/`; oracle và giới hạn đọc trong
[README vector](../../server/brain/android_vectors/README.md). Các mục ghi “đề xuất” cần
review; không thay quyết định về micro/màn hình/đưa dữ liệu ra ngoài máy.

Nguồn nội bộ đã đọc: [kế hoạch Android](android-plan.md),
[quyết định](../decisions.md), [contract brain](../contracts/brain.md),
[contract voice](../contracts/voice.md), code Python tại main `e601fbf`.
Bổ sung ledger/TTS ở `4fa46d0` đang chờ review/gộp: không mặc định coi nó đã có
trong main. Khi xuất vector phải ghim lại đúng revision thực sự được chọn.
Tài liệu Android SDK/Keystore cần kiểm chính thức ở A1; bản này chỉ đọc repo,
không tra mạng hoặc khẳng định khả năng phần cứng/giọng offline của máy đích.

## 1. Ranh giới bản A3

Chuyển **luật**, không nhúng máy chủ Python vào APK. Brain Kotlin nhận sự kiện
chữ/ảnh từ các adapter Android; phát chữ/câu cho adapter giọng và trạng thái UI.
Không cần HTTP server 127.0.0.1, WebSocket nội bộ hoặc một máy tính làm trung gian.
A3 dùng hồ sơ Chung; vẫn thiết kế catalog để A5 thêm ba hồ sơ còn lại mà không
đổi cách ghép prompt. Không tự bật nhớ, quan sát, cache hay nhà cung cấp khác.

Đầu vào tối thiểu: `speech_start`, partial có revision và profile_epoch nếu STT
hỗ trợ, `speech_resume`, `utterance_final`, xác nhận khung theo seq/epoch,
controls và thông báo phát giọng. Đầu ra: text delta, trạng thái, câu đọc, notice,
chi phí từng lượt. Mốc thời gian dùng clock được inject; không dùng thời gian
UI đoán để quyết deadline. Android STT nào được chọn ở A2 quyết có partial/VAD
hay không; nếu thiếu thì tắt speculation, không giả mốc 700 ms/5 s đã đạt.

## 2. Bản đồ module

Đường dẫn dưới đây đều tương đối với `server/brain/`.

| Python | Phần Kotlin cần giữ | Giai đoạn / phần bỏ |
|---|---|---|
| `profiles.py`, dữ liệu `profiles/` | ID hồ sơ, manifest v1, UTF-8, ghép shared.strip + hai newline + riêng.strip; initial_prompt chỉ cho STT | A3 Chung, A5 đủ bốn. Asset đóng gói, không dùng đường dẫn tùy ý từ trang |
| `session.py` | Chốt lượt/draft/promote, profile_epoch, snapshot policy theo lượt, lịch sử có giới hạn, chỉ ghi phần trợ lý thực sự phát; kiểm ảnh còn hiện tại | Giữ state machine, thay ctx/VoiceSession/WebSocket bằng port Kotlin |
| `commands.py`, `command_runtime.py` | Chuẩn hóa NFC, tiền tố nghĩ kĩ/kỹ; local_reply không gọi LLM; cờ nghĩ kỹ một lần khi bật lệnh | Lệnh đầy đủ A5/cờ tắt; không bê các callback của trang máy tính |
| `providers.py`, `request_policy.py` | Request JSON Anthropic, usage, SSE, model options, tách thinking khỏi chữ đọc | A3 chỉ endpoint Anthropic đang dùng; chưa cần adapter OpenAI LLM hay urllib đồng bộ |
| `async_provider.py` | HTTPS stream, incremental UTF-8/SSE, header/byte idle, không redirect/retry ngầm, đợi EOF vật lý | Viết transport Kotlin mới; không gọi lại Python/httpx |
| `engine.py`, `drain_summary.py` | Winner/hedge, tối đa attempt, deadline, detached drain, pool, trace và tổng kết cohort | Coroutine/job do bộ quản lý request giữ, không phụ thuộc vòng đời màn hình |
| `usage_estimation.py`, `costs.py` | Cận trên giữ chỗ, usage thực tế/ước tính có basis, Decimal, giá theo nhóm | Chuyển nguyên công thức, không coi cache hit là chắc chắn khi reserve |
| `ledger.py`, phần clock/admission của `observe_budget.py`, `memory_budget.py` | SQLite transaction, dedup ID, trạng thái tiền, ngày/giờ trượt, hold nhóm | Giữ lõi tiền A3; quota nhóm chỉ bật khi tính năng đó được triển khai |
| `cost_tracker.py`, `model_catalog.py` | Bảng lượt, tts_requests, model/group/credential availability, tiền theo engine/provider | UI Kotlin đọc cùng schema số liệu; không dùng stat đường dẫn Linux |
| `config.py`, `runtime.py`, `credentials.py` | Schema, snapshot giá/model/policy, preflight, inject ports và CredentialStore | Chuyển schema/validation; bỏ worktree/root/Unix key path, loader TOML runtime có thể thay bằng config asset đã xuất |
| `metrics.py` | Lỗi/timeout theo model và giờ, không nội dung | Dùng nhật ký nội bộ Android, không log request body/token khóa |
| `observe*.py`, `memory*.py`, `memory_store.py` | Thiết kế/quota/epoch chống ghi muộn sau xóa | A5, chưa mở trong A3; đường dẫn Linux và chmod thay bằng lưu trữ riêng Android |
| `fallback.py` | Chỉ giữ cấu trúc lỗi và điểm mở rộng | Chưa có provider dự phòng thật được chọn, cờ tắt; không tự chuyển dữ liệu sang nhà cung cấp mới |
| `app_adapter.py` và phần wiring trong `runtime.py` | Không có module tương đương nguyên xi | Bỏ factory Python/server và protocol trang; Android composition root riêng |
| `t570_*`, `runner_t570.py`, `bench_*`, `recost_*`, `audit_no_header.py`, `analyze_t566.py`, `check_t563_offline.py`, `smoke_runtime.py`, `reviews/` | Dùng làm nguồn vector/công cụ đối chiếu trên máy phát triển | Không đóng gói trong APK; GO/slot máy tính không phải quyền chạy Android |
| `testing_timers.py`, `test_*` | Giữ scenario và đồng hồ giả làm oracle | Không chạy pytest trong APK; xuất vector và viết test Kotlin độc lập |

Không chuyển CUDA/Whisper/VieNeu, systemd/herdr/ops, Firefox/DOM hoặc shell probe
vào brain. Việc mic/TTS/MediaProjection thuộc la-voice/la-frontend; brain chỉ
nhận dữ liệu qua port. Không chuyển ảnh/audio/hội thoại của buổi G2 sang máy.

## 3. Prompt, ảnh và lựa chọn model

- Giữ nguyên asset prompt/hồ sơ được PO duyệt; manifest xuất có SHA từng file.
  Giới hạn byte, profile ID, default và lỗi hồ sơ phải khớp `profiles.py`.
  Không gửi `initial_prompt` tới LLM. Không thêm các câu dặn Android tự chế.
- A3 Haiku 5.5 thường, Haiku 4.5 nghĩ kỹ, output 240 theo config hiện tại.
  H5.5 cả hậu tố ngày phải có `thinking: {type: disabled}`. Không tự gửi
  temperature/top_p/top_k. Các Sonnet thử nghiệm không thành mặc định Android.
- Giá chọn theo **model → nhóm**, không chỉ nhóm mặc định của key:
  H5.5 → claude_code_max, H4.5 → claude_code; adjustment=1. Hệ số lịch sử 0,5
  chỉ metadata, không nhân thêm. Bảng này là snapshot cần ghim, không giá vĩnh viễn.
  Thiếu model/nhóm/giá bắt buộc hoặc key thì không gửi HTTP.
- Mỗi draft/final xin xác nhận khung mới nhất. `unchanged` làm mới mốc xác nhận;
  tối đa 2 s theo lần xác nhận, không theo thời điểm chụp. Tạm dừng/tắt nhìn,
  nguồn đổi hoặc không xác nhận: **bỏ ảnh**, thêm lời “Không có ảnh hiện tại”
  cùng cảnh báo lịch sử không xác nhận màn hình hiện tại như `session._run`.
  Một request tối đa một ảnh; ảnh ở RAM, không ghi đĩa. Hết quyền MediaProjection
  không được giữ ảnh cũ như màn hình hiện tại. Nếu owner chọn không nhìn ở Q2,
  adapter luôn báo off, không xin quyền/chụp ảnh chỉ để chạy brain.
- Giữ cổng history/context, snapshot hồ sơ và chỉ phần đã phát; không xem việc
  Compose render xong là người dùng đã nghe xong. Adapter TTS phải báo bằng
  tín hiệu phù hợp Android, thiếu thì giữ unacked/unknown, không giả ACK.
- Cache T5.40 tắt mặc định; nếu được bật sau đo thì marker chỉ ở prefix
  system+profile ổn định, ảnh/câu hỏi sau marker. Giữ chỗ theo giá chưa hit.

## 4. Streaming, deadline và drain L-36/L-52

Đề xuất tách `TurnController` (quyết định có phát) và `RequestPump` (sở hữu HTTP
đến EOF/usage), chạy dưới owner sống cùng phiên/service Android. Hủy màn hình,
nói chen, superseded, hedge thua hay bấm Dừng chỉ ngừng phát/chặn request mới,
**không truyền cancellation của UI xuống HTTP đã gửi**. Dừng phiên vẫn cho pump
thu tiền muộn; service dừng hẳn sau khi drain xong. Hành vi foreground service,
app background, Doze và bị hệ điều hành kill phải đo ở A1/A4; không hứa service
luôn sống hoặc dùng WorkManager để gửi lại request đã mất kết quả.

| Luật cần giữ | Bằng chứng Python / vector |
|---|---|
| Tối đa 2 attempt/bản, 2 HTTP active/phiên; hedge thường 3,9 s, không mở sớm hơn vì L-57 | `engine.py`, `test_deferred_hedge.py` |
| Tối đa 4 bản soạn/lượt, chữ đổi sau chuẩn hóa và ngừng ≥700 ms; quỹ nền 40đ, chưa final không phát | `session.py`, `test_session.py` |
| Hedge thiếu quỹ nền thì chờ promote; sau promote vẫn qua trần ngày | `ledger.py` L-46, không bypass daily |
| Chữ đầu 8 s/attempt; tổng 12 s tới winner có chữ; sau đó idle và trần 30 s tính từ request winner | `test_after_text_deadline.py`, không reset khi promote |
| 12 s từ turn_final chưa có âm: lỗi và bỏ output, dù pump còn sống | L-25(4), không nhầm với trần stream sau chữ |
| Thu header muộn: chỉ khi capability/config/hold cho phép; 30 s từ gửi, giữ hạn phát chữ 8 s | `test_late_headers.py`, trace effective_header_timeout_s |
| Drain riêng ≤4 mỗi engine/phiên, không chiếm 2 active; giới hạn giữ chỗ thu header và trần ngày vẫn có hiệu lực | `engine.py`; phiên cũ còn drain cũng phải nằm trong ledger |
| Đóng cưỡng bức chỉ idle_30s, drain_90s, pool_full; pool đầy bỏ cái có drain_start cũ nhất | Không tính 90 s từ header; send0/detach8/header29 thì drain deadline98 |
| Ép đóng → unknown đủ reserve; warning reason/model/request_id, notice ≤1/60 s | `test_runtime.py`, `test_drain_notice.py`, không nội dung |

Header hết hạn mà chưa có stream là nhánh riêng, giữ unknown đủ reserve.
Lỗi JSON/SSE/UTF-8 hoặc message_stop không phải lý do đóng sớm: bỏ phần giải mã
lỗi, vẫn đọc tới EOF vật lý trong hạn. Không đọc khối thinking thành chữ/TTFT.
Không tự retry 400/429/5xx hoặc request đã mất kết quả; hành vi retry phải có
reserve/ID mới và quyết định riêng, không để HTTP client tự lặp POST có tiền.
App/process bị kill: giữ reserved/unknown qua lần mở lại; không giả 0 và không
replay HTTP từ request ID cũ. Đổi mạng/mất Internet phải giữ dấu vết chưa rõ.

## 5. Ledger và các trần tiền

Dùng SQLite riêng trong app, giao dịch serialize tương đương BEGIN IMMEDIATE;
reserve thành công phải bền trước khi gửi. ID UUID duy nhất; không dùng ID lượt
làm ID request. Lưu decimal dưới dạng chuỗi hoặc số nguyên có scale được chốt,
**không Double/Float để admission/settle**. Đề xuất Kotlin BigDecimal từ chuỗi,
không làm tròn mỗi request; chỉ định dạng ở UI. VND/credit tính như Python:
`sum(token × rate) / 1_000_000 × adjustment × credit_to_vnd`.

- Ngày theo Asia/Bangkok như Python; đổi múi giờ hệ thống không được làm rỗng
  quỹ. Giờ là cửa sổ trượt 3.600 s, không “mức dùng nhân sáu”. Lưu wall clock và
  monotonic/boot identity; đồng hồ lùi/reboot xử lý bảo thủ, không giải phóng
  unknown hoặc hold vì không biết tuổi.
- Reserve theo byte UTF-8 + envelope/history + cận ảnh; giá input là max
  input/cacheWrite/cacheRead + output max. Không có giá cache cần thiết thì lỗi,
  không coi miễn phí. Token usage cuối lấy làm tiền estimated, không cộng delta
  usage trùng lần nữa. Input+cache=0 ở request không rỗng dùng request_bound_zero_usage.
- `reserved → estimated/final/unknown`; settle trùng ID cùng tiền là no-op,
  khác tiền là lỗi. Hủy trước khi **chắc chắn chưa gửi**: 0 final (L-47).
  Đã gửi: đọc nốt; không có usage tin cậy hoặc ép đóng thì giữ unknown theo
  chính sách Python. Không biến no-header thành 0 dựa vào một lần shop không tăng.
- 0đ vẫn qua cổng tiền khi ngày/giờ đã đầy; duplicate/ID sai và quota hành vi
  vẫn bị chặn. Giọng local không được tính miễn phí chỉ vì tên engine “local”:
  adapter phải chứng minh engine không mở mạng và phát event theo contract.
- Bucket luôn `{sid}:{turn}:{utt}` kể cả 0đ/sau promote theo `4fa46d0`; chỉ khoản
  nền vào subtotal cap. `unlimited_bucket_requests` tách khoản sau promote để
  giữ nguyên admission. Xuất `cost.last/rows.tts_requests` để nối kind TTS,
  không đoán kind từ UUID/hex, số tiền 0 hoặc bucket null của dữ liệu cũ.
- Row tổng gồm hedge, bản bỏ và event muộn. `discarded_vnd` là phần con, không
  cộng lần hai. Snapshot last/rows upsert request/turn, không cộng như delta.

**Đã chốt bởi lead 23/10 22:55:** Android luôn áp trần **7.000đ/giờ trượt**,
độc lập với observe/memory. Trần cục bộ trong lúc dev là **5.000đ/ngày**.
Đây là khác biệt có chủ ý so với RuntimeFactory Python máy tính (hour gate hiện
phụ thuộc observe/memory/hold); oracle Android dùng lớp mở rộng riêng và vector
riêng, không đổi mặc định sản phẩm máy tính. Khoản 0đ vẫn theo L-47.

**Trần team:** trước mỗi GO Android, lead kiểm tiền ngày từ shop usage của key
(gồm cả PC) để team không vượt **20.000đ/ngày**; không đồng bộ ledger hai máy
ở giai đoạn này. Shop usage cộng dồn cả key nên cần mốc đầu ngày và mốc trước GO
cùng key, không dùng tổng từ lúc tạo key làm tiền một ngày. Thiếu mốc thì chưa
đủ đối soát để cấp GO. Mọi run vẫn cần GO + trần riêng và slot độc quyền L-43.
Cổng cục bộ 5.000đ không tự chứng minh còn quỹ team; thông tin lead xác nhận
không thay admission từng request. Không tự tạo key hoặc backend đồng bộ.

## 6. Key: Keystore bảo vệ khóa mã hóa, không nhét API key vào APK

Đề xuất `CredentialStore` Android: người dùng nhập key riêng Live Assistant
một lần; sinh khóa mã hóa đối xứng trong Android Keystore, dùng AES-GCM với nonce
mới cho mỗi lần ghi; lưu **ciphertext + nonce + version** trong vùng riêng app.
API token là dữ liệu được mã hóa, không gọi Keystore là nơi cất trực tiếp chuỗi
token. Alias ứng dụng cố định, không chứa token hoặc hash của token. Chi tiết
KeyGenParameterSpec/API level và bảo vệ bằng phần cứng kiểm ở A1 trên A06;
không giả định StrongBox/hardware backing có sẵn.

- Không token trong assets/config/APK/BuildConfig, argv, URL, clipboard tự động,
  crash report, HTTP body log hoặc analytics. Không đưa token vào vector.
- Chỉ giải mã ngay trước request đã reserve, giữ RAM ngắn nhất có thể; Kotlin
  String/HTTP stack không bảo đảm xóa sạch mọi bản sao RAM nên không hứa điều đó.
  Cho phép host HTTPS ShopAIKey đã chốt, không redirect chuyển Authorization;
  không thêm interceptor log header. Không bỏ kiểm chứng TLS.
- Tắt backup/export cho ciphertext, alias metadata và ledger nhạy cảm theo
  chính sách app; không đưa key plaintext vào Android backup. Restore mất khóa,
  khóa bị invalidated, chưa nhập hoặc decrypt lỗi: `key_unavailable`, chặn POST,
  giữ ledger; không rơi về key dùng chung AB Slides hay một key trong APK.
- Catalog chỉ xem trạng thái credential/pricing; không giải mã thử key để hiện
  danh sách. Model → alias/version thay đường dẫn Linux. Cả model và usage của
  một run phải ghim cùng version; đổi key giữa run dừng admission, giữ drain và
  đối soát theo đúng key cũ nếu còn khả dụng, không trộn hai baseline.
- Cần chốt việc yêu cầu mở khóa/biometric với nhu cầu drain nền: không tự thêm
  chính sách khiến request đã gửi mất khả năng đối soát. Test fake Keystore
  trước, rồi instrumented test trên máy; bài này chưa chứng minh an toàn thiết bị.

## 7. Đối soát và nhật ký

Dùng cửa sổ usage-before ngay trước run → usage-after sau mọi request đã gửi
thu xong/unknown được ghi và shutdown sạch, cùng key/version, cùng ngày ledger.
Shop usage là tổng cả key, **không** hóa đơn riêng theo ngày/thiết bị. Nếu PC và
Android cùng key gọi đồng thời thì không gán delta cho riêng app; dừng phép đo
đối soát cho tới khi lead có cách tách. Qua nửa đêm: không mở request mới, giữ
run bị dừng và tiền, không đặt lại baseline để được chạy tiếp.

Danh sách cohort cần SID/turn/revision/request_id/kind/provider/model/group,
pricing_version, reserved/amount/status, usage/basis, header/first-text/done,
discard/drain reason, effective header deadline. Snapshot cuối phải chỉ rõ
pending và reserved: `within10` số học không chứng minh đã drain. Giữ unknown
trong mẫu số/tổng G2-03 theo L-51; không tự sửa ledger cho khớp hóa đơn.
Lịch [0,30,120] chỉ đã duyệt cho T5.70 PC, Android cần GO nêu lịch riêng hoặc
lead cho phép dùng lại rõ ràng. Usage GET lỗi không retry/bù số 0.

Log vận hành không có prompt/transcript/ảnh/âm/token; chỉ xuất bộ metadata người
dùng chọn. Không chép data/acceptance hoặc data/wer vào test vector. Ledger lưu
khi crash; request dở được chỉ rõ reserved/unknown, không báo “đã đối soát”.

## 8. Test vector Python → JSON → Kotlin (đã xuất đợt 1, phần mở rộng còn đề xuất)

Bản sửa v2 nằm trong `server/brain/android_vectors/v2/` (brain sở hữu). 38 ca gồm
ledger, giá/giữ chỗ, prompt, đối soát và quỹ trước GO; chưa có SSE/drain/session/
Keystore. Bảng dưới là phạm vi đầy đủ để xuất dần, không phải tất cả đã chạy. Exporter Python
chỉ dùng provider/clock/key/TTS fixture và SQLite tạm; không đọc key thật, không
GET giá/usage, không mở app hay model. Kotlin chạy cùng đầu vào bằng clock giả
và fake transport, so **kết quả đã ghim do Python xuất**, không tự viết oracle
Kotlin rồi tự đối chiếu nó. QA review vector để tránh hai bên cùng giữ một lỗi.

Manifest ghi schema_version, Python commit đầy đủ + SHA code, config/pricing/
profile/fixture SHA, generator version, danh sách file và SHA từng file.
Nếu baseline chưa có `4fa46d0` thì không xuất expected tts_requests như thể có.
Vector mới thay phiên bản có review; không tự regenerate golden khi test fail.

Mỗi vector có id, nhóm, settings, initial_state, input_events có thứ tự và
clock, expected_output_events, expected_ledger, expected_error hoặc null.
Tiền là chuỗi decimal; thời gian int ms/ns theo clock giả; null khác absent;
usage phải int ≥0, bool không phải int. JSON UTF-8, duplicate key từ chối.
Request so JSON canonical, nhưng thứ tự messages/content/delta giữ nguyên;
không so bí mật header. Dữ liệu byte SSE ghi base64 để tái hiện chunk cắt giữa
UTF-8; ảnh chỉ fixture kèm SHA, không ảnh riêng tư.

| Nhóm vector | Nội dung và kết quả cần so | Nguồn test Python |
|---|---|---|
| Profile/prompt | Chung/bốn profile, newline/UTF-8/limit, initial_prompt không sang LLM, cache breakpoint off/on | `test_profiles.py`, `test_prompt_cache.py` |
| Body/model | H5.5 hậu tố ngày, disabled, giá thiếu/key thiếu, history/ảnh tối đa một, ảnh pause/noACK | `test_request_policy.py`, `test_model_catalog.py`, `test_frame_hint.py`, `test_vision_context.py`, các test frame trong `test_session.py` |
| SSE/usage | CRLF, nhiều data line, chia byte tùy ý, thinking/ping, message_start/delta lặp, message_stop chưa EOF, truncated/invalid UTF-8/JSON | `test_providers.py`, `test_header_timing.py`, `test_cancel_cost.py` |
| Tiền | Tất cả giá token/cache, reserve trước hit, output UTF-8/3 khi cần ước tính, rate missing/null/NaN | `test_providers.py`, `test_prompt_cache_budget.py`, `test_cancel_cost.py`, `test_prompt_cache.py` |
| Admission/ledger | Đồng thời hai reserve gần cap, 0đ, duplicate, unknown, settle lặp, cancel trước commit, promote/deferred hedge | `test_zero_budget.py`, `test_deferred_hedge.py`, `test_tts_request_metadata.py` ở 4fa46d0 |
| Clock/quota | Biên ngày/3600 s, clock lùi/reboot, holds nhóm, hour gate Android riêng | `test_observe_budget.py`, `test_memory_budget.py`; ca Android riêng theo lead 22:55 |
| Deadline/drain | winner chậm EOF12,5s; draft có chữ +12,8s; final_audio12s; 4drain+1active; no-header8/30; chỉ ba lý do ép đóng | `test_after_text_deadline.py`, `test_runtime.py`, `test_drain_notice.py`, `test_late_headers.py` |
| Session | partial trùng/NFC, nói tiếp, tối đa4draft, profile đổi, promote không phát sớm, stop/close không hủy HTTP | `test_session.py`, `test_commands.py`, `test_drain_summary.py` |
| Cost/UI | last/rows, event TTS muộn, engine unknown, tiền0/kind, không cộng discard và llm_by_provider lần hai | `test_cost_tracker.py`, `test_money_pipeline.py` |
| Đối soát | before/after cùng key/ngày, GET lỗi, delta giảm, reserved chưa hết, unknown giữ nguyên | `test_t570_finalize.py`, `test_t570_live_ports.py` trên ứng viên T5.70; chỉ trích luật, không bê runner vào APK |
| Credential | Chưa nhập, decrypt lỗi, rotation sau reserve, host/redirect sai, không key trước reserve | Fake CredentialStore; instrumentation Android riêng, không lấy key thật làm vector |

Ví dụ minh họa cấu trúc (chưa phải golden đã chạy):

```json
{
  "schema_version": 1,
  "id": "ledger_zero_at_daily_cap",
  "settings": {"day_cap_vnd": "10", "day": "2026-10-23"},
  "initial_state": {"spent_vnd": "10"},
  "input_events": [
    {"at_ms": 0, "op": "reserve", "request_id": "local-1", "upper_vnd": "0"},
    {"at_ms": 1, "op": "settle", "request_id": "local-1", "vnd": "0", "status": "final"},
    {"at_ms": 2, "op": "reserve", "request_id": "paid-1", "upper_vnd": "1"}
  ],
  "expected_output_events": ["reserved", "settled", "budget"],
  "expected_total_vnd": "10",
  "expected_paid_posts": 0
}
```

Chú ý khi chuyển ngôn ngữ: Python đếm code point ở len(str), Kotlin String
đếm UTF-16; công thức token dùng **byte UTF-8**, không dùng String.length.
Regex `\w`, khoảng trắng Unicode, NFC, trim và emoji cần vector riêng. Decimal
đổi scale không được làm sai bằng nhau về tiền; thứ tự causal event đồng thời
phải do scheduler giả quy định, không dùng sleep thật để mong kết quả giống.

## 9. Các cổng trước khi gọi app Android là đạt

1. Áp hour gate 7.000đ và local day 5.000đ đã chốt; lead kiểm quỹ team trước
   mỗi GO, chốt credential/key và các câu A0 còn thiếu; không tự thay lựa chọn STT để ép giữ deadline máy tính.
2. QA/brain pin baseline rồi xuất vector, review expected âm/dương; Kotlin
   chạy toàn bộ không mạng. Báo số vector đạt/thất bại, không nói runtime PASS.
3. Test Android riêng: Keystore/backup/rotation, kill/restart giữa reserve-POST-
   usage, đổi mạng, foreground/background, SQLite race, clock/reboot và ảnh
   pause/nguồn đổi. CPU vector không chứng minh các phần này.
4. A2 đo nhận dạng/giọng/capture trên A06; A3/A4 trả tiền phải có GO và trần
   riêng. Android chưa đo latency, G2/G3, hóa đơn hay pin/nhiệt.

Bản tài liệu này không mở cờ, không tạo APK, không chọn thư viện Kotlin hay
phiên bản SDK, không cấp GO và không thay đổi hành vi Python.
