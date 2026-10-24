# Brain runtime — hợp đồng T4.1

Thiết kế GĐ1 đã duyệt. Bản này đồng bộ L-08, L-11, L-13 và L-17..L-28, thay bản nháp T2.2. `server/brain/` sở hữu provider, model, điều phối, context và sổ tiền; `server/voice/` sở hữu STT/TTS; `server/app/` sở hữu WebSocket và cache ảnh.

## 1. API đang triển khai

```python
cfg = load_config("config/config.toml")  # server.brain.config; không đọc key/gọi mạng
factory = await RuntimeFactory.load(cfg.path)  # /pricing công khai, chưa POST LLM
brain = factory(ctx, voice)  # hoặc inject trực tiếp BrainSession(ctx,voice,engine,catalog)
# BrainLike theo server/app/session.py:
brain.welcome_info()
brain.resume_messages()
await brain.on_voice_event(event)
await brain.on_client(message)
await brain.on_disconnect()
await brain.close()
```

`ctx`: id, active, controls, latest_frame(), async request_frame(reason,timeout), next_turn(), async send(dict). `voice`: set_stt_prompt(prompt) trả epoch; speak(turn,prefetch=True,budget=gate) trả SpeechStream có feed/end/done/cancel/promote. `BrainEngine(provider,budget,rates,Policy,trace=callback,reserve_estimator=...)` chạy một generation tại một thời điểm; `generate(prompt,on_text=async_callback,system,image,history,heavy,budget)` trả Generation. Provider inject được, `stream(...)` là async generator của StreamEvent(text|usage|done); AsyncProvider dùng HTTPX async; L-36 giữ pump HTTP độc lập khi caller huỷ và đọc nốt để lấy usage cuối. Không dùng urllib trong vòng hội thoại.

Một BrainSession chỉ có một draft đang hoạt động. Mỗi draft tối đa hai attempt (primary + hedge), toàn session tối đa hai HTTP LLM active phục vụ output và tối đa bốn stream drain nền riêng (L-36). Đóng stream không xong thì engine bị khoá, không mở generation mới. UUID request là định danh ledger, không lấy từ nội dung model. Error chỉ có mã; không echo body upstream/key.

## 2. Soạn sẵn và chốt lượt (L-17/L-22)

Voice chạy STT tạm ở450ms và chỉ phát `user.utterance_partial` sau khoảng ngừng≥700ms, chữ đổi sau chuẩn hoá và tối đa4 bản/lượt. Brain kiểm lại mốc speech_end_mono_ns, chữ và số bản. Chuẩn hoá giống voice: Unicode NFC, lowercase, thay dấu câu/underscore bằng khoảng trắng, gộp whitespace. Một lượt có cùng turn/utt_id qua nhiều lần ngừng.

Partial có turn, utt_id, revision, text, profile_epoch, speech_end_ms, speech_end_mono_ns. Brain mở `voice.speak(turn,prefetch=True,budget=turn_gate)` và LLM; text vào SpeechStream.feed để tổng hợp trước câu đầu. Chữ và PCM chỉ đệm RAM; không assistant_text, tts_start hoặc audio trước final. Voice giới hạn prefetch_segments=1.

`user.speech_resume` huỷ kết quả LLM và prefetch, bỏ buffer; HTTP LLM đã gửi tiếp tục drain theo L-36. Mọi tiền LLM/TTS đã reserve vẫn được ghi. Không dùng lại partial đã bị huỷ. Quá4 bản thì chỉ chạy một generation lúc final. Mỗi draft vẫn có tối đa một hedge.

`user.utterance` có turn_final_ms, from_partial_revision, profile_epoch, commit_by=silence|key|voice_word|max_len. Voice chốt khi im khoảng5000ms hoặc gửi ngay; voice bỏ từ cuối “xong”/“hết”. Nếu revision/chữ/profile/ảnh phù hợp, brain promote draft có sẵn, không gọi LLM lần nữa. Nếu khác hoặc draft đã thất bại, huỷ rồi soạn một bản final. Promote đổi gate cho các request mới sang ngân sách ngày, giữ nguyên chi phí soạn sẵn cũ, xả chữ đúng thứ tự và gọi stream.promote().

L-46: hedge đến hạn mà bị từ chối **chỉ bởi trần soạn sẵn** thì chờ promote, chưa gửi HTTP và chưa giữ tiền. Khi promote, cùng attempt/id đó xin giữ chỗ lại qua ngân sách ngày; ngày hết thì vẫn từ chối. Hedge đến hạn sau promote cũng dùng ngân sách ngày. Ledger phân biệt lý do trong cùng giao dịch; lỗi ngân sách ngày hoặc id trùng không được hoãn. Không thêm attempt thứ ba, không đổi mốc hedge/deadline hoặc trần soạn sẵn. Nếu draft bị bỏ, hết hạn hoặc primary thắng trước khi gửi, dừng việc chờ ngay, không đưa attempt chưa gửi vào nhóm drain và không gửi muộn khi promote. HTTP đã gửi vẫn drain theo L-36. `TurnBudgetGate.reserve_hedge(id,upper_vnd,on_deferred=callback)` dành riêng cho engine; `reserve` của voice/TTS giữ giao diện và cách từ chối hiện tại.

Chỉ thêm user vào history khi final; assistant history chỉ gồm SpeechResult.spoken_text được trang ACK, có interrupted khi chưa hoàn tất. Không thêm câu bị bỏ hoặc chữ model chưa nghe. History RAM, tối đa40 message hiển thị; context tối đa4 lượt/12000 ký tự theo profile. Chưa có summary/ghi nhớ dài hạn. `assistant_done` chuyển nguyên metadata `sentences_total`, `sentences_played`, `deferred`, `failed_segs` từ SpeechResult; field thiếu ở cổng fake/cũ thì `null`. `failed_segs` do voice xác định đoạn không có audio; không suy ra mất câu từ `sentences_total - sentences_played` vì số đã phát phụ thuộc ACK.

T5.68: với câu trả lời đi qua `_finish`, `assistant_done.timing` chép bốn
trường từ **event final** (kể cả khi promote bản soạn): `stt_source`
(`given|full|early|early_short_tail`), `stt_wait_ms` (số hữu hạn ≥0),
`stt_early_busy_at_commit` (bool), `voice_after_pause_ms` (int ≥0). Trường thiếu
hoặc sai kiểu là `null`; giữ đúng `0` và `false`, không suy STT từ độ trễ LLM.
Lượt gõ chữ không có metadata STT thì cả bốn là `null`. Đây chỉ là metadata đo,
không đổi lịch STT/VAD, mở bản soạn, tiền hoặc deadline.

## 3. Hồ sơ, ảnh và quyền nhìn

Loader profiles theo L-08: system.md + hai xuống dòng + prompt riêng. initial_prompt chỉ truyền STT. Map profile_epoch giữ đúng system tương ứng cả khi đổi hồ sơ giữa một utterance; profile mới có hiệu lực STT từ speech_start kế tiếp. Lịch sử tách theo profile.

L-26: mỗi khi mở draft hoặc bản final mới, brain gọi ctx.request_frame và chờ tối đa2000ms. Trang trả khung mới hoặc unchanged; unchanged cập nhật last_confirmed_mono. Không có ACK thì request LLM không kèm ảnh và có lời “Không có ảnh hiện tại”; vision pause/off không xin và không gửi ảnh. Promote draft đã mở không xin lại và không làm mới deadline.

T4.97/L02: pause/off hoặc không có xác nhận khung của lượt này luôn gửi `image=None`;
không dùng ảnh cache như màn hình hiện tại. Prompt ghi trạng thái “Nhìn đang tạm dừng”/
“Nhìn đang tắt” (nếu có) và “Không có ảnh hiện tại”. System prompt nhắc mô tả màn hình
trong lịch sử chỉ thuộc lượt trước, không xác nhận trạng thái hiện tại; nếu cần nhìn
thì yêu cầu tiếp tục nhìn hoặc mô tả nội dung, không đoán từ ảnh cũ. Không lưu các
chỉ dẫn trạng thái này vào history. `unchanged` khớp request vẫn là xác nhận hợp lệ
(L-26), không bị coi là thiếu ảnh chỉ vì không upload byte mới. Promote chỉ dùng
lại draft nếu trạng thái nhìn vẫn khớp lúc soạn.

Trang chỉ upload khi ảnh đổi, nhưng **mỗi lượt hỏi vẫn kèm ảnh cache mới nhất**. unchanged phải khớp request và phiên chia sẻ mới được xác nhận; không tạo ảnh nếu cache không có. Transport sở hữu last_confirmed_mono và thời điểm nhận ảnh. Brain không lưu ảnh vào history, trace hoặc đĩa. Vision pause/off phải gọi brain.on_client với controls vision=paused/off để huỷ cả request đang giữ snapshot; chỉ xoá cache transport là chưa đủ. Disconnect/stop cũng huỷ. Byte đã gửi upstream không thu hồi được.

T4.41 (ứng viên B chờ đo): config đặt `brain.policy.frame_change_hint=true` theo lead 23/10 01:57; mặc định trong code khi thiếu khoá vẫn false. Khi bật, câu hỏi gửi LLM được thêm đúng một dòng `Ảnh hiện tại khác ảnh lượt trước` hoặc `Ảnh giống lượt trước`, dựa vào `(Frame.epoch, Frame.seq)` của ảnh hiện tại đã được xác nhận và lượt hỏi LLM đã chốt gần nhất trong cùng hồ sơ. ACK unchanged hợp lệ giữ nguyên cặp này; epoch đổi dù seq trùng vẫn là khung khác. Đây là tín hiệu metadata, không phải kết luận phân tích pixel. Lượt đầu, thiếu metadata, không có ảnh được xác nhận, hoặc khác hồ sơ thì không thêm dòng. Bản soạn bị bỏ không đổi mốc; các revision cùng lượt so với cùng mốc trước đó, promote mới cập nhật mốc. Stop/disconnect xóa mốc. Chỉ giữ cặp số và ID hồ sơ trong RAM, không giữ/gửi thêm ảnh cũ, không thêm gợi ý vào transcript/history. Khi bật cờ, promote còn kiểm cặp metadata của ảnh để tránh dùng lại bản soạn từ nguồn khác có byte ảnh giống nhau.

## 4. Model, hedge và deadline

Cấu hình duy nhất `config/config.toml` mục brain.policy. Khi voice_commands=false (mặc định), Haiku4.5 mặc định; tiền tố lệnh “nghĩ kỹ” hoặc “nghĩ kĩ” chọn heavy_model; theo L-36 tạm dùng Haiku4.5, vẫn giữ khả năng cấu hình Sonnet5.5 (L-28: NFC, không phân biệt hoa/thường, bỏ dấu câu đầu câu; phải khớp hai từ đầu), UI báo “Đang dùng model nhanh cho câu hỏi này.” khi heavy_model=light_model; nếu khác thì “Đang nghĩ kỹ” sau final. Không dùng Gemini làm LLM. “Vĩ kĩ…” là lỗi STT, không tự sửa thành lệnh; không nhận lệnh nằm giữa câu.

- Haiku chậm3,9s chưa text: thêm đúng1 Haiku; Sonnet chậm5s: thêm1 Haiku. Lỗi mạng trước text có thể hedge sớm; 401/403/giá thiếu/ngân sách primary bị từ chối thì không retry.
- Text không rỗng đầu tiên chọn winner. Ping/usage không thắng. Chỉ text winner đi vào speaker/UI; loser ngừng phát ngay, đọc nốt stream ở nền (drain). Sau text mà lỗi thì dừng, không nối chữ từ model khác.
- L-44: deadline chữ đầu từng attempt8s; `total_turn_timeout_s=12` chỉ áp tới khi chọn được attempt có chữ. Khi đã chọn, thay deadline12s bằng `total_after_text_timeout_s=30` (>=total_turn_timeout_s, <=30), tính từ lúc attempt thắng gửi request sau reserve, không tính từ lúc có chữ/chốt lượt. Byte idle vẫn theo stream_idle_timeout_s. Trần sau chữ phát lỗi `total_after_text_timeout`, chỉ bỏ output và drain, không đóng HTTP sớm. Timer monotonic. Budget từ chối hedge không làm huỷ primary đang hợp lệ.
- Barge-in, disconnect, stop, pause nhìn, revision mới và deadline chỉ ngừng phát và chuyển HTTP đã gửi sang drain. Drain không chặn generation mới. Session.close hoãn đóng provider tới khi drain xong; không chặn UI. Kill/reboot có thể để ledger reserved/unknown. HTTPX được test qua AsyncByteStream/MockTransport offline, chưa chứng minh hoá đơn shop.

L-25: promote không reset các deadline của generation đã chạy. Draft hết hạn trước final bị loại; final không có draft dùng được thì mở đúng một generation mới với8/12s riêng và quy tắc sau chữ L-44. Draft đã có chữ trước final cũng được chạy tới trần L-44; promote không reset trần tính từ request. Không có deadline brain trước final theo độ dài lời nói. Watchdog độc lập từ turn_final_ms: sau12s chưa tts_first_byte_ms hoặc playback_start_ms thì huỷ mọi tác vụ của lượt, báo lỗi ngắn. TTS byte server chưa chứng minh âm thanh thật sự phát ở loa; nghiệm thu vẫn dùng ACK/calibration L-21.

## 5. Ledger và ngân sách

BudgetLedger SQLite WAL, giao dịch BEGIN IMMEDIATE để admission liên tiến trình. Đường dẫn chung ở cây chính lấy từ cost.ledger_path. `await reserve(id,upper_vnd)->bool`; `settle(id,vnd,status)` và `mark_unknown(id)` đồng bộ theo API voice. Reserve chạy trong thread; settle/unknown là giao dịch SQLite ngắn (có thể bị chờ khoá DB, cần theo dõi khi tải thật). ID trùng không mở request mới. Lượt cũ qua nửa đêm vẫn thuộc ngày reserve gốc (Asia/Bangkok).

L-47: request đúng 0đ không bị từ chối vì trần tiền ngày/giờ/bucket, kể cả khi tổng đã vượt trần. Vẫn kiểm id, số tiền hợp lệ và vòng đời/quota số lần của nhóm observe/memory; không cho request trùng id hoặc nhóm đã đóng chạy lại. Mọi khoản lớn hơn 0đ giữ nguyên admission. `local_reply` vẫn đi qua Speaker khi hết tiền: VieNeu/Piper 0đ có thể phát, giọng trả tiền vẫn phải reserve và có thể bị từ chối. Hedge bị hủy trong khi admission chưa trả kết quả chắc chắn chưa gửi HTTP: nếu thread SQLite commit muộn, chốt reservation đó thành 0đ `final`, giữ dòng/id để đối chiếu; không ghi unknown ở mức trần. Các reservation khác bị hủy và HTTP đã gửi vẫn giữ cách tính/drain L-36.

TurnBudgetGate dùng cùng bucket session/turn/utt cho mọi revision và cả LLM/TTS, trần40đ trước promote (L-27, thay mức20đ cũ). Tổng estimated/final + unknown/reserved so với ngày≤20000đ. Từ80% phát notice; admission không đủ tiền thì từ chối trước request. Không xoá request khi huỷ/timeout; settle theo chính sách T4.25 dưới đây. Voice tự settle và phát voice.cost; brain chỉ cộng hiển thị theo ID, không settle lần hai. Theo L-27, voice hoãn câu TTS bị từ chối ngân sách soạn sẵn tới khi promote; không bỏ câu. Sau promote, request mới dùng ngân sách ngày qua cùng gate.

L-36/T4.33 thay chính sách T4.25: không settle ngay theo phần token đã nhận khi huỷ lượt. Stream đã gửi (loser, nói chen, superseded, stop, deadline) được đọc nốt trong pump độc lập; không đưa chữ tới UI/TTS/history. Chỉ settle estimated sau message_stop bằng usage cuối. Nếu input+cache tổng bằng 0 trên request không rỗng, dùng request_bound (UTF-8/envelope/ảnh) với basis input_source=request_bound_zero_usage; output dùng usage cuối, hoặc ước byte/3 nếu chỉ có message_start. Input=0 nhưng cache>0 vẫn giữ usage thật, không tính hai lần.

[brain.policy] header_timeout_s=8: không nhận header đúng hạn thì đóng, unknown ở mức trần. stream_idle_timeout_s=30 tính theo byte sau header (ping/byte chia nhỏ cũng làm mới); drain_timeout_s=90 từ khi chuyển sang nền; max_draining=4 (schema 1..4). Drain đầy thì đóng stream drain cũ nhất trước khi trả quyền mở request tiếp theo. Chạm idle/drain/cap: đóng, giữ toàn bộ reservation unknown, trace drain_warning level=WARNING chỉ model/request_id/outcome và timestamp; notice code llm_drain_incomplete báo có thể đã bị tính tiền. Nếu cổng đóng không xong trong close_timeout_s, engine khoá để không mở quá số HTTP. Lỗi HTTP/mạng/SSE hỏng hoặc thiếu usage cuối cũng unknown. Drain xong cập nhật cost lại, kể cả lượt đã có assistant_done. Không release/xoá request hoặc sửa ledger thật trong test. TTS theo chính sách riêng của voice, không đổi ở T4.33.

Giá mới từ GET /pricing theo claude_code, adjustment=1. Factor0,5 cũ là metadata, không nhân lần nữa. Mỗi factory giữ snapshot giá; khởi động lại factory để nạp bảng mới. Dự phòng LLM dựa byte UTF-8 + envelope, ảnh JPEG≤1280px dự phòng theo diện tích (ít nhất1600 token), max output và giá input/cache cao hơn. Đây là **ước tính admission**, không bảo đảm hoá đơn phía shop có trần cứng; usage vượt dự phòng vẫn ghi đủ và chặn các request tiếp theo theo số đã ghi. Cache không được dùng để dự báo tiết kiệm. Chỉ chủ dự án đối soát usage thật.

Cost wire today/session gồm cả reservation; unknown_vnd và includes_reservations nêu rõ phần chưa đối soát. Các spike đã chạy trước ledger vẫn do lead phân bổ thủ công; không tự nhập số tiền lịch sử chưa xác nhận vào ledger vận hành.

## 6. Thời gian và bằng chứng

Mốc chính L-21: `playback_start_ms − turn_final_ms + device_roundtrip_ms`. Ghi thêm số tính từ speech_end_ms. Các mốc speech_end_ms, turn_final_ms, stt_done_ms, llm_first_text_ms, tts_first_byte_ms, playback_start_ms quy về đồng hồ server. Chưa có calibration/offset thì latency=null, không giả định0; phép đo click/loa thuộc QA. Không suy ra đạtG2 từ TTFT.

Trace allowlist không nội dung: attempt_start/end/selected, speculative_promoted/discarded, model, group, pricing_version, hour Asia/Bangkok, outcome, ttft_ms, cost. Timeout và cancellation giữ nguyên trong log, không xoá đuôi phân bố. File operational.jsonl chỉ chứa metadata; thống kê lỗi theo model/giờ từ các attempt_end.

Test offline: `server/brain/.venv/bin/python -m unittest discover -s server/brain -p 'test_*.py' -v`. Test gồm hedge/timeout/cancel, HTTP close, ledger đồng thời/ngày/ID, promote/discard/cap700ms/4bản/40đ, profile epoch, ảnh lặp và pause nhìn, schema/config/trace. L-36 HOLD: không chạy smoke/API thật cho tới khi la-lead mở lại; test offline không chứng minh phí huỷ tại shop.

## 7. Lệnh nói T5.1 (VC-01–VC-12)

`[brain.policy] voice_commands = false` mặc định và giữ tắt cho tới nghiệm thu G2. Khi tắt, L-11/L-28 giữ nguyên: chỉ tiền tố nghĩ kĩ/kỹ chọn model nặng. Khi bật, parser NFC nhận cả câu theo `docs/spec/voice-commands.md`, bỏ lời lịch sự ở biên, giữ phủ định/đối tượng; không lấy lệnh từ ảnh hoặc đầu ra model. Chỉ thi hành trên final có turn_final_ms; partial điều khiển không gọi LLM/TTS và không đổi trạng thái. Cùng turn final chỉ xử lý một lần.

- Hồ sơ: nạp từ manifest, cập nhật prompt Whisper cho speech_start kế tiếp, gửi profile với by=voice. Câu ghép đổi hồ sơ rồi nghĩ kỹ tạo một câu trả lời nội dung trong hồ sơ mới. Không bật lại nguồn, đặt lại tiền hay chuyển lịch sử khác hồ sơ.
- Nghe/nhìn: gọi ctx.set_controls(by=voice), xác nhận sau hiệu lực. Micro tạm dừng không nhận lệnh bật lại; dùng nút/phím. Tiếp tục nhìn chỉ dùng nguồn sharing.active đã được phép và chờ xác nhận khung; không có khung thì nói đang chờ, không dùng ảnh cũ. Việc chờ khung có thể bị hủy bởi dừng/nói chen.
- VC-09 đứng riêng đặt cờ một câu hỏi nội dung tiếp theo, TTS câu cố định, không LLM. Lệnh điều khiển và partial không tiêu cờ; final nội dung tiêu đúng một lần. Đổi hồ sơ, dừng phiên, mất kết nối xoá cờ. Có câu hỏi kèm theo thì Sonnet trả lời ngay nội dung, không thêm câu đệm. Hedge, deadline và trần soạn sẵn theo config (40đ mặc định), không nâng quyền/ngân sách.
- Nói lại: chỉ đọc phần assistant đã có ACK trong hồ sơ hiện tại; bỏ qua xác nhận điều khiển, không gọi LLM. Câu cuối tách theo dấu kết câu và khoảng trắng; không tách dấu chấm bên trong tên file. TTS dùng sổ tiền chung. Không đủ tiền thì hiện chữ và notice ngân sách.
- Lệnh dừng ngắn dùng user.speech_start.was_speaking trước barge-in; thiếu ngữ cảnh thì hỏi rõ. VC-11 hủy câu trả lời, giữ phiên, chỉ xác nhận chữ. VC-12 gọi ctx.stop_session(by=voice), sau đó mới hiện chữ, không TTS/API mới. Lượt chỉ chữ gọi voice.finish_control(turn_id) khi phiên còn hoạt động; API này không tạo SpeechStream.

Lời xác nhận dùng cùng SpeechStream và BudgetGate với lời nội dung, nhưng không đưa vào context LLM hoặc nguồn tìm lời để nói lại. Đồng hồ llm_first_text_ms của lời cố định là null. Notice chữ dùng code=voice_command. Khóa điều phối cho phép callback on_client từ ctx trong cùng task; các task độc lập vẫn tuần tự. Chưa triển khai VC-13/VC-14, chưa đo nhận lệnh bằng giọng thật.

assistant_done giữ các trường ở cấp đầu: sentences_total, sentences_played, deferred, failed_segs; thêm seg_status, unplayed_segs, reason. Chép nguyên SpeechResult, thiếu ở port giả thì null; không coi thiếu ACK là lỗi TTS. Lý do hủy từ brain (vd final_audio_timeout) được giữ qua task cancellation; nếu voice đã hủy trước, SpeechResult giữ lý do đầu tiên của voice.

## 8. Tự quan sát T5.6 (mặc định tắt)

Contract gốc đối chiếu frontend `be24519`, WebSocket mục 4.14; bổ sung T5.86 đã chốt với frontend ngày 23/10 lúc 15:01. `[brain.policy].observe=false` là master gate; mỗi phiên/kết nối bắt đầu `enabled=false`. Người dùng gửi `observe_set {enabled: bool, by: "page"}`; brain trả `observe_config`, không tự bật nghe/nhìn/chia sẻ. Đổi hồ sơ/disconnect/stop tắt lựa chọn; pause nguồn giữ lựa chọn nhưng bỏ baseline/candidate. Q1–Q4 đã duyệt theo L-38; tính năng vẫn tắt qua G2 theo L-41, code không thay nghiệm thu.

### Trang đo, brain quyết định xin ảnh

`welcome.observe` và `observe_config` gồm available, enabled, paused_reason (null|budget|rate_limit), retry_at_ms (Unix ms server hoặc null), change_bp_min, small_total_bp_min, tile_bp_min, grid, stable_ms_min, stable_delta_bp, stable_samples, candidate_min_gap_ms; giá trị lấy từ `[brain.observe]` qua ObservePolicy. Trang giữ baseline xám thu nhỏ riêng với diff hội thoại. Lập baseline đầu hoặc sau nguồn/resize/resume/reset không gửi model.

- `observe_candidate`: source_epoch, baseline_id, revision (số nguyên); change_bp so baseline, tile_max_bp trong lưới, stable_ms, visual_idle_ms (null nếu không đo được), visible, frame_seq, t_ms. Đổi đủ và đủ mẫu ổn định mới gửi, mỗi bộ ba tối đa một lần. Brain không dùng thao tác phím/chuột trên trang LA để suy người dùng kẹt ở cửa sổ chia sẻ.
- `observe_invalidate`: bộ ba **mới**, reason changed|hidden|source. Hidden/source hủy ngay; changed chỉ hủy khi đổi nội dung vượt cổng T5.86 ở dưới, không đợi ổn định. Brain hủy task cũ và bỏ kết quả tới muộn. Candidate mới thay việc cũ, không xếp hàng; quá 120 giây thì bỏ (đúng 120 còn hợp lệ).
- Chỉ brain gọi `await ctx.request_frame("observe", timeout=…, source_epoch=…, baseline_id=…, revision=…)`. Frame mới dùng JSON frame_meta trước binary (req_id/frame_seq); unchanged mang metadata trực tiếp. Transport ghép đúng req_id/frame_seq; brain kiểm bộ ba, visible, tỷ lệ, ổn định, xác nhận mới ≤2 giây và ảnh cache đúng snapshot. Thiếu metadata thì None, không tái dùng metadata cũ.
- Xét xong/bỏ/hủy: `await ctx.observe_reset(baseline_id, reason, source_epoch=…, revision=…)`. Trang chỉ reset nếu **cả ba** còn khớp; không xóa candidate mới hơn. `await ctx.set_observe(**config)` gửi cấu hình/ngưỡng/trạng thái.

### T5.86 — so với đúng ảnh đã gửi model

Giữ luật ổn định L-38: thay đổi giữa mẫu kế tiếp dưới 100 bp trong 2 giây
(theo `stable_delta_bp`, `stable_ms_min`). Việc gửi khung do con trỏ di chuyển
không tự đặt lại mốc ổn định hoặc hủy quan sát. Cổng đổi nội dung là
`change >= change_bp_min OR (change >= small_total_bp_min AND tile >= tile_bp_min)`;
mặc định **800 bp hoặc 100 bp và ô 2500 bp**, lấy từ config. Đo trực tiếp trên
lưới `observe_config.grid` so với ảnh neo, không dùng `FRAME_IN.diff_bp` so
khung liền trước, không cộng dồn các delta.

`Frame.observe` thêm ba trường (JSON trên `frame_meta`/`frame_unchanged`,
không đổi binary):

```json
{"candidate_ref":{"seq":7,"source_epoch":1,"baseline_id":2,"revision":3},
 "candidate_change_bp":1,"candidate_tile_max_bp":100}
```

- Neo là **khung trả lời yêu cầu observe đầu tiên có bộ ba hiện tại khớp**,
  tức ảnh thực sự đưa vào LLM; `observe_candidate.frame_seq` chỉ là gợi ý,
  không phải neo. FRAME_IN mới neo vào seq đó; mẫu xám được vẽ thẳng từ
  video, không lấy từ canvas JPEG. Vì hai lần lấy mẫu không hoàn toàn đồng
  thời, `change_bp` có thể lệch một chút khi con trỏ đang di chuyển; mẫu xám
  không được coi là bản thu nhỏ chính xác của JPEG. Lần lập neo mới trả 0/0.
  Nếu lần đầu trả unchanged, neo vào seq khung
  cache và mẫu xám đã lưu khi gửi thành công khung đó, không lấy mẫu hiện tại.
  Request lệch bộ ba không được lập neo.
- Neo giữ nguyên qua recheck/user_spoke/khung tự gửi cho cùng bộ ba. Hai số
  so mẫu hiện tại lúc trả với mẫu neo. Chưa có neo thì cả ba trường null.
  Reset hợp lệ, invalidate, đổi nguồn/bộ ba hoặc tắt observe xóa neo. Trước
  khi lập neo, invalidate changed so với mẫu lúc gửi candidate; sau đó so neo.
- Chiều rộng ảnh xám thu nhỏ thay đổi trong khoảng 160–320 theo `videoWidth`.
  Khi kích thước mẫu đổi, neo cũ không còn so sánh được: mức đổi trả 10000 bp
  và lượt quan sát đang chờ bị bỏ. Đây là hành vi an toàn đã chấp nhận;
  không nội suy mẫu cũ để giữ lượt quan sát.
- Ref đúng bốn khóa trên, giá trị số nguyên không âm, không nhận bool;
  hai bp là số nguyên 0..10000, không nhận bool. App gặp sai dạng đặt cả ba
  thành None, giữ các metadata còn lại. Brain kiểm ref khớp seq ảnh LLM và
  bộ ba candidate, không giao phép so này cho app.
- FRAME_IN tự gửi (`req_id=0`) có thể được kèm một `frame_meta {req_id:0,
  frame_seq,...}` ngay trước. App chỉ giữ một chỗ, gắn vào khung req_id=0
  kế tiếp nếu seq khớp; **bất kỳ FRAME_IN nào cũng xóa chỗ chờ**. Đổi kết nối
  hoặc dừng phiên cũng xóa. Không có meta đúng thì Frame.observe=None.
- Trước phát lời: JPEG khác chỉ được chấp nhận khi cùng epoch nguồn, ref
  đúng, trang còn visible/ổn định và mức đổi so neo dưới cổng trên. Thiếu/sai
  ref hoặc đổi vượt cổng thì bỏ lời đang chờ; tiền/quota đã dùng vẫn tính.
  JPEG giống hệt và cùng epoch giữ đường cũ, không bắt buộc ba trường mới;
  các cổng quyền, bộ ba hiện hành và tuổi xác nhận vẫn áp dụng.
- Tuổi ảnh tính theo xác nhận gần nhất của khung mới nhất còn hợp lệ. Khung
  chỉ đổi con trỏ vừa được xác nhận không buộc xin lại chỉ vì ảnh LLM đã hơn
  2 giây. Nếu cần xin lại, vẫn giữ ref của ảnh LLM ban đầu; không neo lại theo
  seq mới. Không đủ xác nhận hoặc recheck sai ref thì bỏ, không gọi lại LLM.

### Điều phối và quyền

Không xin frame/LLM/TTS nếu phiên/nghe/nhìn/nguồn/trang không hợp lệ; không chạy khi voice không idle, người dùng đang nói/chờ chốt, engine bận hoặc draft chưa xong. Đồng thời cần rảnh từ người dùng 5 giây và từ trợ lý 10 giây. Mọi số là config. User speech_start/resume/partial, text_in, interrupt, controls, stop/profile/disconnect hủy quan sát trước khi xử lý lượt hỏi. Dùng chung BrainEngine: quan sát một Haiku, không hedge/retry/Sonnet, không thêm engine riêng để lách giới hạn hai HTTP.

Mỗi nhóm xin tối đa 2 khung: khung trước Haiku; nếu sau JSON xác nhận quá cũ thì xin thêm một khung cùng bộ ba, kiểm so với neo theo T5.86. Chỉ gửi một ảnh vào LLM, không mở request LLM thêm khi xin khung xác nhận. Ảnh đã dùng cho câu hỏi hoặc đã xét quan sát được đánh dấu bằng hash; cùng ảnh không gọi lại trong cửa sổ. Dấu hiệu đã thực sự đọc cũng băm chống lặp theo profile (bảo thủ cả khi đổi nguồn), không lưu ảnh/chữ trên đĩa. Nhánh gợi ý kẹt cần visual_idle_ms và thời gian không có lời người dùng ≥90 giây; thiếu thì không dùng nhánh đó.

JSON được tích đủ rồi kiểm đúng ba khóa quyet_dinh/dau_hieu/cau, từ chối khóa trùng, Markdown/list, sai kiểu, nhiều câu hoặc vượt ngưỡng. Im phải rỗng nhãn/câu; JSON sai/lỗi/timeout giữ im, không sửa bằng LLM. Một câu hợp lệ đưa vào `SpeechStream.feed_sentence(text)` rồi end/promote, không stream JSON và không cắt dấu phẩy/chấm phẩy thành nhiều request (voice c46e13b). Ngân sách TTS vẫn áp cho mọi attempt/dự phòng. Lời đã ACK mới vào history với kind/source observe.

Quan sát dùng ID riêng observe_id và số turn cho transport âm thanh; **không tạo user_text hoặc turn_final_ms giả**. assistant_text/assistant_done thêm source="observe", observe_id; timing có observe_eligible_ms, llm_first_text_ms và mốc TTS/ACK. Không coi thời gian tự quan sát là latency lượt hỏi L-21.

### Cửa sổ trượt và ledger

Nghỉ nhóm xem ≥60 giây, nghỉ từ kết thúc lời quan sát ≥180 giây. Tối đa 12 nhóm xem, 6 lượt cho phép TTS, 24 request khung trong 3600 giây; nhóm lỗi/timeout/hủy vẫn tiêu lượt. Lượt nói tính từ lúc reserve TTS đầu tiên, không tính sớm từ lúc bắt đầu nhóm; không hết hạn sớm ở biên giờ. Mọi phiên dùng chung SQLite; toggle/profile/nguồn/reconnect không đặt lại đếm.

Trước khung/Haiku giữ cả phần LLM 20đ và TTS 25đ trong quỹ observe 400đ, quỹ giờ chung 7000đ và ngày 20000đ. Transfer hold sang request và kiểm hạn mức trong cùng BEGIN IMMEDIATE. Im/kết thúc chỉ trả hold **chưa mở request**; reserved/unknown của request đã mở luôn giữ. TTS fallback dùng phần 25đ còn lại, không mở thêm khi thiếu. Usage vượt reserve vẫn ghi đủ, chặn lượt kế tiếp. Không lấy trần soạn nền 40đ làm quỹ observe.

Lượt/tiền lưu timestamp wall + monotonic, dùng tuổi nhỏ hơn để chống hết hạn sớm khi giờ máy đổi; clock lùi/reboot chưa xác định tuổi giữ bảo thủ. Request cũ chưa có timestamp tính vào giờ đầu migration; group dở do crash giữ hold tới hết cửa sổ. Đây là admission ước tính, không bảo đảm hoá đơn shop, nhất là request bị hủy (L-31). Test offline dùng clock/provider/TTS/ACK giả; chưa có OBS-B/D/E hoặc nghiệm thu giọng thật. Cờ vẫn false và không gọi API để thử.

Bổ sung L-36 lúc22:49: chỉ ba điều kiện chủ động đóng stream đã có header là idle30s, drain90s, poolfull. Trace `drain_warning` có `reason=idle_30s|drain_90s|pool_full`, `level=WARNING`, model, attempt_id và request_id; không nội dung. Pool đầy phải đóng cũ nhất theo lúc vào drain TRƯỚC nhận stream mới. Notice `llm_drain_incomplete` tối đa một lần/60s mỗi phiên; `drain_notice_interval_s=60`, schema không cho thấp hơn60. Header timeout là trường hợp chưa có stream, tách riêng. Sau message_stop vẫn đọc đến EOF vật lý; SSE/UTF-8/cấu trúc sai thì ngừng parse nhưng tiếp tục drain byte, không tự thêm lý do đóng thứ tư. Nếu EOF mà dữ liệu sai thì unknown. Kill/reboot hoặc upstream tự ngắt nằm ngoài ba điều kiện chủ động này.

## 9. Bảng tiền từng lượt — T5.15 / L-35

`cost.last` là snapshot thay thế của một lượt (`turn`), không phải delta để cộng lần nữa. Gửi khi xong draft/final, khi `voice.cost` đến và khi drain LLM settle. Event có thể đến sau `assistant_done`, có thể cập nhật lượt cũ: trang **upsert theo turn**, không thêm dòng trùng và không tự chốt sau một khoảng chờ. `completed=true` nghĩa là lượt đã có kết quả cuối/control hoàn tất, không có nghĩa tiền đã đối soát. Draft bị bỏ trước final có completed=false nhưng tiền vẫn hiện/cộng phiên. Reconnect cùng BrainSession gửi `cost.rows` là toàn bộ các dòng RAM hiện có để dựng lại bảng; không lưu nội dung hội thoại vào ledger.

```json
{"type":"cost","currency":"VND","session":25,"today":300,"day_cap":20000,
 "hour_rate":180,"hour_window_s":3600,"credit_to_vnd":3250,
 "unknown_vnd":8,"includes_reservations":true,"includes_hedge":true,
 "includes_cancelled_drafts":true,
 "last":{"turn":7,"completed":true,"llm_model":"claude-haiku-4-5-20251001",
   "models":["claude-haiku-4-5-20251001"],"input_tokens":1200,"output_tokens":40,
   "llm_vnd":5,"tts_vnd":8,"discarded_vnd":3,"total_vnd":13,"credit_usd":0.004,
   "estimated":true,"unknown":true,
   "tts_requests":[{"request_id":"tts-id","engine":"openai","vnd":8,"cost_status":"unknown"}],
   "tts_by_engine":{"openai":{"vnd":8,"credit_usd":0.00246153846,"requests":1,"estimated":false,"unknown":true}},
   "llm_attempts":[{"request_id":"uuid","model":"claude-haiku-4-5-20251001",
      "source":"primary","revision":1,"input_tokens":1200,"output_tokens":40,
      "vnd":5,"cost_status":"estimated","discarded":false,"usage_basis":null}]}}
```

- `models` chứa các model thực sự được giữ tiền, gồm mọi revision và hedge; loại trùng tên. `llm_model` là winner của bản được promote, null nếu chưa chọn. `llm_attempts` có từng request, source=primary|hedge, revision hoặc null. Admission bị từ chối không giả thành request có tiền. Khi còn reserve mà chưa có trace start, model/source có thể null.
- Token cộng toàn bộ attempt trong lượt, kể cả hedge/soạn bị bỏ. Input = input_tokens + cache_read_tokens + cache_write_tokens (Anthropic tách cache); không đếm hai lần. Thiếu usage ở bất kỳ request LLM có tiền nào thì tổng tương ứng null, không giả0. Lượt không gọi LLM có token0. `usage_basis` nêu estimate fallback; không coi estimate là tokenizer/hoá đơn thật.
- `llm_vnd` + `tts_vnd` = `total_vnd`. `discarded_vnd` là **phần con đã nằm trong tổng**, gồm LLM và TTS thuộc draft không promote; không cộng thêm. Hedge loser đã nằm trong LLM, không tự tính là draft bị bỏ.
- Tiền lấy từ ledger theo request_id; `voice.cost` cung cấp mapping turn_id/tts_request_id/engine/model. Mỗi TTS ID được xử lý một lần; event đến muộn vẫn gắn đúng draft gốc. TTS vừa reserve chưa có event tạm nằm trong `tts_by_engine.unknown`, chuyển sang engine thật khi có event. Piper final0đ vẫn có bucket/requests kể cả không reserve; không làm tăng tổng. Brain không settle TTS lần hai.
- Bổ sung 23/10 theo lead 22:17: `cost.last.tts_requests` và mỗi `cost.rows[].tts_requests` là array snapshot theo request ID, không phải delta. Mỗi phần tử có đúng `{request_id: string không rỗng, engine: string, vnd: number >= 0, cost_status: reserved|estimated|final|unknown}`; không trường nào nullable. Chưa nhận `voice.cost` thì engine="unknown", không suy đây là provider thật. Tiền/trạng thái lấy ledger; chỉ ngoại lệ event 0đ final không có reserve được giữ như quy tắc cũ. ID bị từ chối reserve không có row thì không liệt kê. Event muộn cập nhật cùng ID, kể cả lượt đã xong; không đếm đôi. Lượt không có request TTS có array rỗng. Dữ liệu phiên bản cũ thiếu trường này nghĩa là thiếu bằng chứng chi tiết, không được suy thành không có TTS. QA dùng ID trong array để bind kind=tts; không cộng array lần nữa vào `tts_vnd`/tổng.
- `requests.bucket` của TurnBudgetGate luôn giữ `{sid}:{turn}:{utt}` sau promote, kể cả TTS 0đ và hedge hoãn. Chỉ admission nền kiểm trần bucket; khoản sau promote chỉ qua trần ngày như cũ. Bảng phụ `unlimited_bucket_requests` đánh dấu khoản sau promote để metadata mới không làm tăng ngược subtotal nền. Không đổi schema 6 cột requests, không sửa dữ liệu lịch sử thiếu SID; hàng cũ có bucket giữ cách kiểm cũ. Không suy kind từ 0đ hay hình dạng ID.
- Mọi credit tính lại bằng VND / `cost.credit_to_vnd`, không hardcode3250 hoặc tin tỷ giá riêng trong event. `estimated=true` nếu có khoản estimated; `unknown=true` nếu còn reserved/unknown. Có thể đồng thời true. Chưa đối soát shop thì không quảng cáo là giá cuối đã xác nhận.
- `session` gồm toàn bộ request của BrainSession, kể cả request ngày trước và quan sát im không có lượt phát. `today`/`unknown_vnd` theo ngày ledger Asia/Bangkok; `hour_rate` là tiền thật đang ghi trong **3600 giây trượt của toàn ledger**, gồm reserved/unknown, không ngoại suy10phút. Clock chống lùi/reboot giống admission. Giữ tiền trong ledger là estimate, không phải cam kết trần phí shop.
- Không đóng phiên khi hết ngân sách (L-34); điều khiển chỉ chữ có dòng0đ. Quan sát có nói gắn cả LLM/TTS vào turn âm thanh; quan sát im không tạo turn giả, vẫn tính phiên/ngày/giờ.

T4.33 dùng Timers injectable (`sleep`, `monotonic`, `timeout` trả context có `reschedule(absolute_deadline)`) cho test deadline; production dùng asyncio. Hai test observe frame/cooldown dùng FakeClock và ManualTimers riêng cho deadline LLM để tải CPU không làm sai cửa sổ logic; không dùng test fake làm bằng chứng G2 hoặc phí shop.

## 10. Bộ nhớ T5.11 — contract UI v2 (master tắt)

`[brain.policy].memory=false`; khi chưa được duyệt không tạo kho thật. Khi master bật, prefs enabled riêng bốn profile vẫn false lúc chưa từng bật. `welcome.memory` / `memory_state` có `{available,profiles:{id:{enabled,epoch,count}}}`. Không tự đổi profile hội thoại khi xem kho khác. Mọi thao tác quản lý được phép sau stop, không LLM/TTS; summarize/recall có phát âm chỉ khi phiên hoạt động. Tất cả text hiển thị bằng textContent.

Trang gửi một envelope `memory_request {request_id,op,profile_id,...}`. request_id: 1–64 ký tự ASCII chữ/số/_/-, profile_id đúng bốn ID. App kiểm envelope và chuyển nguyên `await brain.on_client(msg)`, không cần method ctx mới. Brain trả `memory_result {request_id,op,profile_id,ok,code?,message?,...}`. Cùng request_id/payload trả lại kết quả, không gọi/ghi lần hai; đổi payload cùng ID bị conflict. Kết quả đã bị vô hiệu do xóa/tắt không được phát lại từ cache.

| op | Trường thêm | Kết quả ok=true |
|---|---|---|
| list | không | state `{enabled,epoch}`, notes danh sách metadata, warnings |
| get | summary_id | note đầy đủ và draft để sửa (chỉ RAM) |
| set_enabled | enabled bool, expected_epoch int | state mới; tắt hủy tác vụ và vô hiệu nháp cũ, không xóa note |
| draft_new | content | draft RAM từ nội dung ghi tay, không gọi model |
| summarize | speak bool (mặc định false) | đầu tiên pending=true, rồi pending=false + draft; chỉ profile hiện tại/active; không tự lưu |
| save | draft_id, content, expected_epoch, expected_revision, confirmed=true | note, state, removed_count (retention); chỉ báo đã lưu sau ghi/xác minh |
| discard | draft_id | không; bỏ nháp RAM |
| delete_preview | summary_id hoặc null cho toàn hồ sơ | confirm_token, count, titles, expected_epoch; UI hiển thị đúng hồ sơ/số bản rồi hỏi xác nhận |
| delete | confirm_token, confirmed=true | deleted_count, state; token ràng buộc profile/epoch/phạm vi/thời hạn, không nhận đường dẫn |
| recall | speak bool (mặc định false) | text nhắc cục bộ đúng profile/buổi trước, không gọi LLM |

`content` đúng các khóa: `{title,goal,done:[{text,source}],pending:[str],next_step,uncertain:[str]}`. source = user_reported | assistant_said | user_confirmed. Title ≤8 từ/80 ký tự; done≤3, pending≤2, uncertain≤2, next_step≤160; tổng nội dung≤1500 ký tự, JSON lưu≤8192 byte. Khoá lạ/sai kiểu/mẫu secret/binary/transcript rõ ràng bị từ chối, không gửi model để sửa. Đây là bộ lọc tại máy, không phải cam kết nhận ra mọi bí mật ngữ nghĩa; người dùng phải xem trước lưu.

`scope` chỉ đọc: `{kind:available_session|tail_only|manual,start_ms,end_ms,message_count,interrupted_count,missing_ack_count}`. Các mốc ms Unix; nháp thủ công không được nhận là tổng kết toàn buổi. `draft`: `{draft_id,summary_id,profile_id,content,scope,expected_epoch,expected_revision,can_save}`; summary_id do server tạo, revision=0 cho bản mới. Giao diện giữ token từ chính draft, không tự thay expected_epoch bằng epoch mới sau xóa/tắt. Có thay đổi thì báo conflict, yêu cầu thao tác tạo/sửa mới rõ ràng.

`note`: `{version:1,id,session_id,profile_id,revision,created_at,updated_at,expires_at,confirmed:true,content,scope}`; timestamp lưu theo Unix giây UTC, UI hiển thị giờ địa phương. `list.notes` chỉ gồm id/revision/title/scope/updated_at/expires_at. `get` trả đầy đủ. Mỗi session/profile một note hiện hành; save tiếp cần xác nhận và tăng revision, không giữ bản sao cũ. Sửa note cũ giữ session_id và scope.end_ms gốc, không biến thành buổi gần nhất. Các mã lỗi chính: disabled, stopped, busy, budget, conflict, not_found, expired, invalid, unsafe_content, io. Lỗi chỉ có mã/câu cục bộ, không echo dữ liệu từ file/model.

Không khôi phục nháp từ đĩa. Khi reconnect còn cùng AppSession, gửi memory_state; UI gọi lại list/get cục bộ. Stop hủy việc tạo/phát nhưng giữ nháp đã có trong RAM để người dùng xác nhận lưu cục bộ. Disconnect/profile change hủy việc đang chạy; đóng BrainSession bỏ nháp. Xóa/tắt đổi epoch bền vững để task/draft trước đó không thể lưu muộn. UI chỉ báo thành công xóa khi brain xác minh xong.


### Ghi chú triển khai T5.11

Kho `MemoryStore` dùng lock + atomic replace/fsync/readback, epoch ghi trước thay đổi;
file lỗi/khác profile/symlink/hardlink không nạp và không tự xóa. Hết hạn được lọc trước
khi đọc; cleanup lúc mở kho và mỗi cleanup_interval_s, không gia hạn do đọc.
Idempotency kiểm lại epoch bền vững trước trả cache, kể cả process khác đã xóa.
Guard epoch khi đang tạo/phát để ngăn output muộn; khi LLM đã gửi, hủy output vẫn drain
theo L-36, không đóng HTTP sớm. Nháp RAM tối đa8, cache thao tác tối đa512/phiên; đầy
thì trả busy, không quên ID để lặp request trả tiền.

Nguồn tóm tắt tách riêng RAM 40 message/12000 ký tự: chỉ user final và spoken_text theo
ACK; không lấy partial, control, memory recall hay soạn chưa promote. `missing_ack_count`
đếm đoạn unacked nếu SpeechResult có seg_status. Phạm vi bị cắt ghi tail_only, không đọc
log để bù. Không tự đưa kho nhớ vào context hỏi đáp. Nhánh phân tích một bản cũ theo yêu
cầu riêng chưa có thao tác chọn/gửi trong v2; VC13 chỉ ghép cục bộ, VC14 chỉ nguồn buổi này.

`RuntimeFactory(..., memory_store=...)` và `make_brain_factory(..., memory_store=...)`
cho QA inject kho tạm. `MemoryStore(now=...)` và ledger.clock inject giờ; controller có
`maintenance=False` cho test chủ động dọn. Brain thật vẫn dùng Engine/Ledger/Store,
không thay bằng model runtime giả. Summary và lời nhắc có dòng cost theo lượt, TTS/drain
muộn upsert đúng run; tiền đã chạy không bị xóa khi xóa ghi chú. Không coi test giả là
MEM-A (9/10 cặp buổi), phí shop hay nghiệm thu thời gian/giọng thật.

Hook T5.24: `brain.apply_settings({'voice_commands': bool}) -> set[str]` (cũng nhận
keyword), copy SessionPolicy riêng mỗi phiên, áp từ lượt kế để draft/final cùng chính
sách. `cost.last/rows.tts_text_sent` giữ dấu voice.notice tts_text_sent theo turn/request;
đó là tín hiệu gửi chữ của voice, không phải xác nhận giá hoặc việc đã phát audio.

T4.51: AsyncProvider nhận timeout_factory (mặc định asyncio.timeout) để test header và byte-idle bằng timer giả cùng engine; watchdog final_audio_timeout dùng timer engine nhưng vẫn tính độc lập từ turn_final_ms. Không đổi giá/quota/usage, ngưỡng hedge hoặc trần drain L-36.

T4.60: giá LLM lấy đúng nhóm `[cost.model_groups].<model>` khi có, nếu không dùng
`cost.claude_group`. Preflight kiểm model primary/hedge đang cấu hình, không tự
tìm nhóm khác khi thiếu. Nhóm giá là giả định chi phí được khai rõ, không phải
tham số điều khiển kênh của shop; quyền gọi model cần probe riêng. Trace group
theo model thực tế của từng attempt, cùng pricing_version; adjustment chỉ nhân một lần.

T4.61: `attempt_end.header_ms: number|null` là thời gian monotonic từ ngay trước
khi mở HTTP stream tới lúc nhận response headers; bao gồm chờ pool/connect/send.
Không có header (timeout/lỗi kết nối hoặc provider fake không báo) thì null;
0 là giá trị đo hợp lệ. Ghi cả request lỗi HTTP và attempt đã chuyển sang drain.
AsyncProvider phát event nội bộ `headers` với elapsed_s; engine chỉ giữ số mili giây,
không gửi raw headers/status body/key vào trace hay UI. TTFT vẫn đo riêng tới chữ đầu.

T4.75: `brain.model_requests` là bảng tham số theo model cho Anthropic Messages.
`AsyncProvider(model_requests=...)` và `request_body(..., model_requests=...)`
chọn mục của model đang gửi, không sửa config chung. Haiku5.5 yêu cầu thinking
disabled, thiếu thì chặn trước key/HTTP; Haiku4.5 mặc định không đổi. Không gửi
temperature/top_p/top_k. Thinking/signature/redacted blocks không thành text,
không chọn winner hay TTFT; usage vẫn tính cả token được upstream báo.


### T4.88 — chọn model lượt thường (L-48)
`model_catalog()` trả list với đúng năm trường `id`, `name`, `available`,
`reason`, `est_vnd_per_turn` theo websocket.md 4.17/11.2. Ba model: Haiku4.5,
Sonnet5.5, Haiku5.5. Thiếu giá nhóm khai trong config → no_price; thiếu tệp key
→ no_key. Catalog chỉ stat file thường không rỗng; không đọc key hoặc gọi API.
Có giá/key không chứng minh shop có kênh. Giá mẫu LLM = 2500 token vào +
max_output_tokens token ra (mặc định160), theo credit_to_vnd/adjustment hiện tại;
chưa gồm hedge hoặc TTS. Giá thiếu là null, không phải0đ.

`apply_settings({'light_model': id | None}) -> set[str]` cũng nhận keyword.
Trả {'light_model'} nếu chấp nhận, set() nếu không dùng được; None về policy config.
Chỉ áp ở lượt mới: đổi đồng thời primary/hedge lượt thường; không thay heavy,
revision/final/hedge đang chạy, policy chung hay phiên khác. Mỗi draft giữ snapshot.
Runtime giữ model→giá và model→key, không thay một biến key toàn cục:
H4.5/Sonnet và model ngoài bảng → live-assistant.key; H5.5 → live-assistant-brain.key. Chỉ hai đường
allowlist, cấm key cũ. TTS giữ key hiện tại. G2-03 chụp usage riêng từng key.
Lỗi đọc key trước HTTP là key_unavailable (không raw OS/path), chốt0đ final và
notice provider_error nói rõ thiếu khóa truy cập; không mở hedge vì lỗi này.
Haiku5.5 có hậu tố ngày cũng bắt buộc thinking disabled, có thể kế thừa entry họ.
