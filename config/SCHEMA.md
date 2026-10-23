# Config chung v1 (L-24)

`server.brain.config.load_config(path) -> AppConfig`. Loader dùng tomllib, không đọc key, không gọi API, không nạp model. Lỗi ConfigError chỉ nêu trường, không echo giá trị. `cfg.as_dict()` trả dict cho `VoiceConfig.from_toml`; `cfg.policy` và `cfg.session_policy` là dataclass đã kiểm tra.

| Mục | Sở hữu | Quy tắc |
|---|---|---|
| version | brain | 1 |
| app | frontend | host đúng127.0.0.1, port1..65535, mặc định8770; các khoá transport khác do app kiểm tra |
| brain | brain | key_path đúng một trong ~/.config/shopaikey/live-assistant.key hoặc ~/.config/shopaikey/live-assistant-brain.key (T4.69); mặc định giữ key hiện tại; profiles_dir tương đối repo; log_text/save_frames=false |
| brain.model_key_paths | brain | Một model → một tệp key trong allowlist 2 đường dẫn; L-49: mọi model dùng live-assistant.key; key thứ hai chỉ giữ trong allowlist cho tương lai. Không tự đổi sang key khác |
| brain.model_requests | brain | Bảng model Claude → tham số Anthropic Messages; tối đa64 model, chỉ thinking={type="disabled"} và output_config={effort="low"/"medium"/"high"}; cấm temperature/top_p/top_k và khoá lạ. Haiku5.5 bắt buộc thinking disabled; Haiku4.5 mặc định không thêm tham số |
| brain.policy | brain | Policy + SessionPolicy; khoá lạ bị từ chối; timeout text≤8s, chờ chọn chữ đầu≤12s; total_after_text_timeout_s mặc định30, >=total_turn_timeout_s và <=30 (từ request thắng), max_drafts≤4, settle_ms≥700, speculative_cap_vnd≤40 (L-27); voice_commands, observe và memory: boolean, mặc định false, chỉ bật sau nghiệm thu/duyệt tương ứng; frame_change_hint: boolean, mặc định trong code false, main bật true từ e36b5af (T4.41, đo cùng prompt v4 ở lần B); thêm gợi ý ảnh đổi/giống bằng metadata, không thêm ảnh |
| voice / voice.vad / voice.stt | voice | Giữ dict thô, VoiceConfig.from_toml kiểm tra/nạp mặc định; bản đầu chép config.example.toml b2ac9dd |
| tts / tts.chain | voice | key_path đúng~/.config/shopaikey/live-assistant.key, base_url đúngshop; adapter voice chọn chuỗi và nạp mặc định |
| cost | brain | daily_vnd≤20000, credit_to_vnd>0, /pricing cố định, ledger_path/trace_path trong cây chính, claude_group mặc định cho model không có override; model_groups là bảng model Claude → tên nhóm giá; adjustment cấu hình được |

Trong worktree, đường dẫn profiles tương đối gốc worktree; ledger/trace tương đối cây chính để các phiên dùng cùng sổ tiền. Không có hai file policy: brain-policy.toml đã chuyển vào brain.policy. `brain.json` và haiku55-bench.json chỉ còn phục vụ spike lịch sử.

`await RuntimeFactory.load(config_path)` lấy giá nhóm mới, tạo ledger, profile và callable dùng làm brain_factory(ctx,voice). Nếu không có giá/model tương ứng thì không mở phiên trả tiền. Factory không tự chạy server/service. Lệnh app do frontend nối: `python -m server.app --config config/config.toml`, `--fake` mới dùng fake.


T5.6 thêm `[brain.observe]` (ObservePolicy). Toàn bộ ngưỡng có giá trị mặc định trong config.toml và chỉnh được sau duyệt Q1–Q4: cửa sổ 3600 s, nghỉ xem/nói 60/180 s, rảnh người/trợ lý 5/10 s, candidate 120 s, khung chờ/tươi 2 s, ổn định 2000 ms, đổi 800 bp hoặc 100 bp + ô 2500 bp, lưới 4, 2 mẫu <100 bp; 12 nhóm xem, 6 lượt nói, 24 khung (2/nhóm), quỹ quan sát 400đ trong quỹ giờ chung 7000đ, giữ chỗ LLM/TTS 20/25đ. JSON tối đa 128 token, một câu 12 từ/160 ký tự, nhãn 64 ký tự, prompt 1600 byte, tối đa 4 nhãn RAM, nhánh gợi ý sau 90 s. Schema từ chối NaN/inf, bool thay số, số không dương, khoá lạ, tỷ lệ >10000 bp và quỹ không nhất quán.

`brain.policy.observe` là master gate, không tự bật phiên. Mỗi phiên opt-in riêng bằng observe_set; kết nối lại/đổi hồ sơ tắt, pause nguồn giữ lựa chọn nhưng xoá baseline/candidate. Khi master bật, ledger áp dụng quỹ giờ chung cho mọi request mới. Khi master tắt, không thêm hạn mức giờ vào hội thoại, nhưng vẫn tôn trọng khoản giữ chỗ quan sát chưa hết hạn trong cùng ledger nếu có.

Ledger thêm request_clock, observe_groups, observe_frames, observe_seen (chỉ timestamp, số tiền, ID, băm). Các phiên dùng cùng file SQLite; hạn mức và giữ chỗ được cập nhật cùng transaction với sổ ngày. Khoản giữ chỗ cho TTS chưa mở request được trả khi im/kết thúc, request đã mở không release. Dùng tuổi nhỏ hơn giữa monotonic và wall clock để không cho hết hạn sớm khi giờ máy đổi; rollback/reboot chưa xác định được tuổi giữ hạn mức bảo thủ. Request cũ chưa có timestamp được tính vào giờ đầu từ lúc migration; không giả usage giờ bằng 0. Group chưa đóng do crash giữ quỹ tới hết cửa sổ. Không dùng bảng giá tĩnh để giả số đã dùng.

## L-36 / T4.33

`brain.policy.heavy_model` tạm mặc định Haiku4.5 giống light_model; code Sonnet vẫn giữ. Các ngưỡng dương hữu hạn: `header_timeout_s=8`, `stream_idle_timeout_s=30` (byte sau header), `drain_timeout_s=90` (từ khi bỏ output); `max_draining=4` số nguyên 1..4. Nhóm drain độc lập với tối đa hai HTTP phục vụ generation, không chặn lượt mới. Đủ nhóm drain thì đóng cũ nhất, hết idle/deadline cũng đóng; mọi trường hợp ép đóng giữ unknown trần và WARNING/notice không nội dung. Khi phiên đóng, provider chỉ đóng sau khi nhóm drain settle. Kill/reboot giữ reserved/unknown. L-44: timeout chữ8s mỗi attempt và tổng12s chỉ trước khi chọn được chữ đầu; sau đó trần total_after_text_timeout_s (mặc định30, >=total_turn_timeout_s và <=30, dương hữu hạn, không boolean) tính từ lúc attempt thắng gửi request. Hết trần output vẫn drain, không huỷ upstream. Chốt chặn final_audio_timeout12s chưa có audio tính từ turn_final_ms giữ nguyên, kể cả draft đã có chữ. API thật chỉ chạy theo GO riêng của lead (L-43).

Bổ sung L-36 lúc22:49: chỉ ba điều kiện chủ động đóng stream đã có header là idle30s, drain90s, poolfull. Trace `drain_warning` có `reason=idle_30s|drain_90s|pool_full`, `level=WARNING`, model, attempt_id và request_id; không nội dung. Pool đầy phải đóng cũ nhất theo lúc vào drain TRƯỚC nhận stream mới. Notice `llm_drain_incomplete` tối đa một lần/60s mỗi phiên; `drain_notice_interval_s=60`, schema không cho thấp hơn60. Header timeout là trường hợp chưa có stream, tách riêng. Sau message_stop vẫn đọc đến EOF vật lý; SSE/UTF-8/cấu trúc sai thì ngừng parse nhưng tiếp tục drain byte, không tự thêm lý do đóng thứ tư. Nếu EOF mà dữ liệu sai thì unknown. Kill/reboot hoặc upstream tự ngắt nằm ngoài ba điều kiện chủ động này.


## T5.11 — ghi nhớ (chờ duyệt, mặc định tắt)

`brain.policy.memory=false` là cổng chính; không tạo `data/memory` khi tắt. Khi bật,
`RuntimeFactory` dùng `data/memory/v1` trong cây chính, riêng từng hồ sơ có enabled=false
ban đầu. Kho chỉ lưu bản xác nhận, không lưu nháp hay transcript. Test inject
`memory_store=MemoryStore(temp_path)` vào RuntimeFactory/make_brain_factory, tuyệt đối
không bật kho thật để thử. Cấu hình không có đường dẫn key mới.

`[brain.memory]` là `MemoryPolicy`, mọi số phải dương hữu hạn, trường nguyên không nhận
bool/float, khoá lạ bị từ chối. Mặc định: retention_days=30, max_notes=20,
max_content_chars=1500, max_file_bytes=8192, max_title_words=8, max_title_chars=80,
max_done=3, max_pending=2, max_uncertain=2, max_next_chars=160,
max_source_messages=40, max_source_chars=12000, cleanup_interval_s=86400,
window_s=3600, max_generations=3, max_speech_groups=3, memory_vnd=200,
hour_vnd=7000, llm_reserve_vnd=40, tts_reserve_vnd=25, max_output_tokens=512,
confirm_ttl_s=300, epoch_check_s=0.1, max_operations=512, max_drafts=8.
Nội dung/file/đầu ra không vượt 1500 ký tự/8192 byte/512 token; dọn tối thiểu mỗi ngày.
Quỹ LLM+TTS không vượt quỹ nhớ; quỹ nhớ không vượt quỹ giờ chung.

Ledger thêm bảng `memory_groups` (chỉ ID, thời gian, tiền, đếm); mọi request vào ledger
chung một lần, source=memory. Hai attempt dùng chung hold40đ; toàn nhóm TTS dùng chung
hold25đ. Count generation tính khi nhận nhóm kể cả lỗi/hủy; count nhóm TTS trả tiền
bắt đầu ở request có reserve>0. Reserve/unknown vẫn giữ khi đóng nhóm; chỉ trả phần
hold chưa chuyển thành request. L-36 drain áp dụng y như hội thoại, kể cả khi stop/xóa.
Cửa sổ/quỹ dùng SQLite chung nhiều phiên và qua restart; không reset khi đổi hồ sơ.

T4.47/L-42, mở rộng T4.69: `server.brain.credentials.SHOP_KEY_PATH` giữ đường dẫn
key Live Assistant hiện tại. `BRAIN_KEY_PATH` thêm đúng đường dẫn
`~/.config/shopaikey/live-assistant-brain.key`, được khai ở `[brain].key_path` và `[brain.model_key_paths]`.
Chấp nhận dạng `~` hoặc đường dẫn tuyệt đối sau expanduser; từ chối key cũ
`~/.config/shopaikey/key` và mọi đường dẫn ngoài danh sách. `[tts].key_path` và
key_path lồng ở các mục khác vẫn chỉ cho key hiện tại (coral dùng nhóm cheap).
Loader chỉ kiểm tên đường dẫn, không stat/mở file hoặc kiểm nội dung. Runtime
truyền bảng model_key_paths tới AsyncProvider; model có entry dùng đúng key đó,
model ngoài bảng luôn dùng live-assistant.key, không dùng brain.key_path làm dự phòng; provider sync cũng nhận
key_path với cùng allowlist. Đọc key đã chọn khi gọi, không tự thử key còn lại
nếu file thiếu/rỗng/lỗi hoặc model không có kênh. Không ghi đường dẫn/nội dung key
vào trace. L-50: model mặc định light/light hedge là Haiku5.5 thinking disabled; heavy/heavy hedge giữ Haiku4.5. T4.103: trần cấu hình chung light/heavy là 240 token (schema vẫn 1..512).
Không di chuyển, sửa hay xoá key cũ dùng chung với AB Slides.

T4.60: `[cost.model_groups]` tối đa64 mục, tên model bắt đầu `claude-`, giá trị là
tên nhóm không rỗng (chữ/số/gạch dưới/gạch ngang, tối đa128 ký tự). Model không
khai riêng dùng `cost.claude_group` (thiếu thì `claude_code`). Preflight kiểm tất
cả model primary/hedge đang cấu hình: mỗi nhóm và model phải xuất hiện đúng một
lần, giá input/output hữu hạn không âm và tính theo token. Thiếu giá/model trong
nhóm đã khai thì từ chối trước khi tạo ledger/provider; không tự dò nhóm rẻ hơn.
Mapping model chưa dùng chỉ kiểm cú pháp, không bắt buộc có giá lúc khởi động.
L-50 bật Haiku5.5 cho lượt thường; T4.96 khai H5.5→claude_code_max và H4.5→claude_code. Bảng nhóm
giá không buộc upstream định tuyến qua nhóm đó, không chứng minh key có kênh;
phải probe/đối soát theo GO riêng. Trace ghi group riêng theo model + pricing_version.

T4.75/L-50: `[brain.model_requests."claude-haiku-5-5"]`
khai `thinking = { type = "disabled" }`. Thiếu bảng vẫn hợp lệ cho cấu hình cũ
chỉ dùng Haiku4.5; chọn Haiku5.5 mà không có mục disabled thì loader/request_body
từ chối trước key/HTTP. `output_config` không có trong mặc định; nếu khai effort
thì chỉ low/medium/high. Không hỗ trợ bật adaptive/enabled hoặc gửi tham số sampling
qua bảng này. Entry chưa dùng cũng kiểm cú pháp để không giấu cấu hình sai.
RuntimeFactory truyền bảng tới provider; request_body chọn đúng entry model thực tế
(kể cả hedge), không dùng tham số của primary cho model khác. Request có tham số
model này chỉ dùng Anthropic Messages, không tự chuyển sang OpenAI-compatible.
Parser bỏ qua khối thinking/redacted_thinking/signature, không phát/log nội dung;
TTFT/winner vẫn chỉ theo text_delta và usage upstream vẫn giữ đủ để tính tiền.

T4.88/L-48: catalog dùng giá đúng nhóm đã khai và chỉ stat tệp key (file thường,
không rỗng), không đọc nội dung hoặc dò kênh bằng API. Thiếu giá: no_price; có giá
nhưng thiếu key: no_key. Có cả hai chỉ có nghĩa sẵn sàng cấu hình, chưa chứng minh
shop có kênh. Ước tính mỗi lượt là 2500 token vào + max_output_tokens token ra,
nhân adjustment và credit_to_vnd; chưa gồm hedge/TTS. UI đổi cả light_model và
light_hedge_model ở lượt kế, giữ heavy_model; None trả về policy trong config.
Mỗi phiên giữ policy riêng; các revision, final, hedge cùng lượt dùng một snapshot.
Haiku5.5 có hậu tố ngày dùng cấu hình thinking disabled của entry chính nếu không
khai riêng; entry riêng vẫn phải disabled. Mất key trước HTTP: key_unavailable,
settle 0 final, không thử hedge, notice thiếu khóa truy cập. Không ghi lỗi OS/key.
Đối soát G2-03 phải chụp usage trước/sau riêng cho từng key được dùng; không cộng
usage của hai key như thể cùng một tài khoản. TTS luôn dùng live-assistant.key.

T4.96 (đối soát H, nguồn QA8cf6fee): model_groups khai H4.5→claude_code và
H5.5→claude_code_max. Cả hai giá input1/output5 theo nhóm riêng, adjustment1;
không lấy giá Max H4.5 rồi nhân0,5. Hướng dẫn tính lại150,74635đ so shop150,7675đ
(−0,014028%); giới hạn giữ62,3497đ so62,3545đ (−0,007698%). Xem
[phép tính và bằng chứng](../server/brain/T4.96-RECOST-H.md). Không sửa ledger
cũ, model mặc định, key hoặc trần ngân sách trong patch giá dành cho main.

T4.103: ở giá Haiku 5.5 Max và Haiku 4.5 claude_code (output 5 credit/triệu token, tỷ giá 3250), tăng trần 160→240 thêm tối đa 1,30đ phần output mỗi request. Catalog tự dùng trần cấu hình: mẫu 2500 input + 240 output = 12,025đ/model; đây không phải giá giữ chỗ ảnh/lịch sử hoặc tổng LLM+TTS. Trần soạn sẵn vẫn 40đ.

### `[brain.fallback_provider]` — T5.57, nguồn LLM dự phòng (prototype tắt)

`enabled=false` mặc định, chỉ nhận boolean. Chưa có nhà cung cấp/key thật được duyệt; bật bằng config chạy app thật bị từ chối trước GET bảng giá/key. Harness phải inject hai provider và bảng giá fixture qua `RuntimeFactory`/`make_brain_factory`. Không nhận endpoint/key/model trong bảng này. Xem `server/brain/T5.57-PLAN.md` để chốt nguồn và allowlist key với chủ dự án.

- `failure_threshold=3`, `rate_limit_count=3`: số nguyên 1..10, không nhận boolean.
- `failure_window_s=60`, `open_s=60`, `max_open_s=300`, `rate_limit_min_s=30`, `notice_interval_s=60`: số dương hữu hạn ≤3600; `open_s ≤ max_open_s`, `rate_limit_min_s ≤ failure_window_s`, `notice_interval_s ≥60`.
- Khi bật prototype: tối đa hai attempt tuần tự (không hedge), 5xx/header timeout hoặc 429 kéo dài mới đủ điều kiện; phải kết thúc HTTP nguồn chính và chưa có chữ. Không reset deadline/trần tiền. Circuit dùng chung RAM trong một factory, không có probe nền.
- Khoá lạ bị từ chối để tránh cấu hình endpoint/key không có hiệu lực nhưng bị hiểu nhầm là đã dùng.
- Ledger thêm bảng metadata `request_providers`; chi phí `llm_attempts[].provider`, `llm_by_provider` là phần phân rã của `llm_vnd`, không cộng thêm vào tổng. Backup fixture dùng giá/tỷ giá riêng; đơn vị credit chung trên trang vẫn là quy đổi từ VND, không phải hoá đơn nguồn khác.
T5.40 thêm `[brain].cache_system_prompt` (boolean, mặc định `false`). Khi bật,
RuntimeFactory truyền bốn prefix system+profile nguyên văn cho AsyncProvider.
Chỉ prefix khớp trọn block mới được đánh dấu `cache_control={type="ephemeral",
ttl="5m"}`; phần system nối thêm (vd thiếu ảnh), history, ảnh và câu hỏi ở phía
sau, không có marker. Không thêm automatic cache_control cấp request, padding
hoặc keepalive. Không khớp hồ sơ thì không yêu cầu cache. Đổi hồ sơ/prompt đổi
prefix. Giá/ledger dựa usage thật; reserve vẫn dự phòng cache miss. Chưa bật trong
config sản phẩm cho tới khi probe qua shop và được lead duyệt.

## T5.85 — thu header muộn, prototype L-51

`brain.policy.collect_late_headers` (boolean, schema mặc địnhfalse;
config ứng viên G2 bù bậttrue, chưa phải quyền chạy). Khi bật riêng để thử,
request ở provider có capability và giữ chỗ không quá
`header_collect_max_reserved_vnd=40` (số dương hữu hạn, tối đa40) được chờ
response header tới `header_collect_timeout_s=30` giây từ lúc gửi (>= cả
header_timeout_s và attempt_first_text_timeout_s, tối đa30; ràng buộc khoảng
này chỉ kiểm khi cờ bật, kiểu số dương hữu hạn luôn kiểm). Connect/write/pool
vẫn8s; giao chữ đầu vẫn8s, tổng chờ chữ12s, chốt chặn chưa audio12s không đổi.
Sau khi bỏ giao kết quả, pump vẫn thu header/EOF/usage; không POST thêm.
Nhóm drain chung max4, oldest eviction và idle30s/drain90s giữ L-36. Phần
no-header đủ điều kiện trong drain giữ tối đa4×40=160đ **mỗi engine/phiên**;
phiên cũ còn drain khi mở phiên mới thì tổng có thể lớn hơn160đ. Không giải phóng tiền
cho tới settle, trần ngày/bucket vẫn kiểm như cũ. Request >40đ giữ timeout
header cũ. Không bật cùng `brain.fallback_provider.enabled` trong prototype
này: nhà cung cấp dự phòng cần EOF/đóng trước khi mở nguồn mới (T5.57).
Không có provider thật mới, không sửa giá hay tự trừ unknown. Cờ tắt giữ
request body, thứ tự trace nghiệp vụ và ledger theo corpus off-equivalence T5.63
(bỏ các trường metadata mới khi so với bản cũ). Bật đo thật
cần review/GO riêng; số thu được usage muộn trên dữ liệu thật hiện chưa đo.

`attempt_start`/`attempt_end` thêm `collect_header` boolean và
`effective_header_timeout_s` số giây hoặc null:30 khi đủ guard thu muộn,
hạn header cũ khi bị guard/fallback/capability chặn. Null nếu không gửi hoặc
provider không có interface deadline, không giả biết hạn của provider đó.
Trường này là hạn chờ response header; connect/write/pool vẫn theo hạn cũ.
Header timeout không có warning riêng; QA phân loại theo outcome +hạn này,
không gắn mọi header_timeout thành30 chỉ vì config bật.
