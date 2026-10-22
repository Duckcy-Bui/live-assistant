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

`ctx`: id, active, controls, latest_frame(), async request_frame(reason,timeout), next_turn(), async send(dict). `voice`: set_stt_prompt(prompt) trả epoch; speak(turn,prefetch=True,budget=gate) trả SpeechStream có feed/end/done/cancel/promote. `BrainEngine(provider,budget,rates,Policy,trace=callback,reserve_estimator=...)` chạy một generation tại một thời điểm; `generate(prompt,on_text=async_callback,system,image,history,heavy,budget)` trả Generation. Provider inject được, `stream(...)` là async generator của StreamEvent(text|usage|done); AsyncProvider dùng HTTPX async và đóng response context khi huỷ. Không dùng urllib trong vòng hội thoại.

Một BrainSession chỉ có một draft đang hoạt động. Mỗi draft tối đa hai attempt (primary + hedge), toàn session tối đa hai HTTP LLM active. Đóng stream không xong thì engine bị khoá, không mở generation mới. UUID request là định danh ledger, không lấy từ nội dung model. Error chỉ có mã; không echo body upstream/key.

## 2. Soạn sẵn và chốt lượt (L-17/L-22)

Voice chạy STT tạm ở450ms và chỉ phát `user.utterance_partial` sau khoảng ngừng≥700ms, chữ đổi sau chuẩn hoá và tối đa4 bản/lượt. Brain kiểm lại mốc speech_end_mono_ns, chữ và số bản. Chuẩn hoá giống voice: Unicode NFC, lowercase, thay dấu câu/underscore bằng khoảng trắng, gộp whitespace. Một lượt có cùng turn/utt_id qua nhiều lần ngừng.

Partial có turn, utt_id, revision, text, profile_epoch, speech_end_ms, speech_end_mono_ns. Brain mở `voice.speak(turn,prefetch=True,budget=turn_gate)` và LLM; text vào SpeechStream.feed để tổng hợp trước câu đầu. Chữ và PCM chỉ đệm RAM; không assistant_text, tts_start hoặc audio trước final. Voice giới hạn prefetch_segments=1.

`user.speech_resume` huỷ LLM và prefetch, bỏ buffer. Mọi tiền LLM/TTS đã reserve vẫn được ghi. Không dùng lại partial đã bị huỷ. Quá4 bản thì chỉ chạy một generation lúc final. Mỗi draft vẫn có tối đa một hedge.

`user.utterance` có turn_final_ms, from_partial_revision, profile_epoch, commit_by=silence|key|voice_word|max_len. Voice chốt khi im khoảng5000ms hoặc gửi ngay; voice bỏ từ cuối “xong”/“hết”. Nếu revision/chữ/profile/ảnh phù hợp, brain promote draft có sẵn, không gọi LLM lần nữa. Nếu khác hoặc draft đã thất bại, huỷ rồi soạn một bản final. Promote đổi gate cho các request mới sang ngân sách ngày, giữ nguyên chi phí soạn sẵn cũ, xả chữ đúng thứ tự và gọi stream.promote().

Chỉ thêm user vào history khi final; assistant history chỉ gồm SpeechResult.spoken_text được trang ACK, có interrupted khi chưa hoàn tất. Không thêm câu bị bỏ hoặc chữ model chưa nghe. History RAM, tối đa40 message hiển thị; context tối đa4 lượt/12000 ký tự theo profile. Chưa có summary/ghi nhớ dài hạn. `assistant_done` chuyển nguyên metadata `sentences_total`, `sentences_played`, `deferred`, `failed_segs` từ SpeechResult; field thiếu ở cổng fake/cũ thì `null`. `failed_segs` do voice xác định đoạn không có audio; không suy ra mất câu từ `sentences_total - sentences_played` vì số đã phát phụ thuộc ACK.

## 3. Hồ sơ, ảnh và quyền nhìn

Loader profiles theo L-08: system.md + hai xuống dòng + prompt riêng. initial_prompt chỉ truyền STT. Map profile_epoch giữ đúng system tương ứng cả khi đổi hồ sơ giữa một utterance; profile mới có hiệu lực STT từ speech_start kế tiếp. Lịch sử tách theo profile.

L-26: mỗi khi mở draft hoặc bản final mới, brain gọi ctx.request_frame và chờ tối đa2000ms. Trang trả khung mới hoặc unchanged; unchanged cập nhật last_confirmed_mono. Không có ACK thì request LLM không kèm ảnh và có lời “Không có ảnh hiện tại”; vision pause/off không xin và không gửi ảnh. Promote draft đã mở không xin lại và không làm mới deadline.

Trang chỉ upload khi ảnh đổi, nhưng **mỗi lượt hỏi vẫn kèm ảnh cache mới nhất**. unchanged phải khớp request và phiên chia sẻ mới được xác nhận; không tạo ảnh nếu cache không có. Transport sở hữu last_confirmed_mono và thời điểm nhận ảnh. Brain không lưu ảnh vào history, trace hoặc đĩa. Vision pause/off phải gọi brain.on_client với controls vision=paused/off để huỷ cả request đang giữ snapshot; chỉ xoá cache transport là chưa đủ. Disconnect/stop cũng huỷ. Byte đã gửi upstream không thu hồi được.

## 4. Model, hedge và deadline

Cấu hình duy nhất `config/config.toml` mục brain.policy. Khi voice_commands=false (mặc định), Haiku4.5 mặc định; chỉ tiền tố lệnh “nghĩ kỹ” hoặc “nghĩ kĩ” dùng Sonnet5.5 (L-28: NFC, không phân biệt hoa/thường, bỏ dấu câu đầu câu; phải khớp hai từ đầu), UI báo “Đang nghĩ kỹ” sau final. Không dùng Gemini làm LLM. “Vĩ kĩ…” là lỗi STT, không tự sửa thành lệnh; không nhận lệnh nằm giữa câu.

- Haiku chậm3,9s chưa text: thêm đúng1 Haiku; Sonnet chậm5s: thêm1 Haiku. Lỗi mạng trước text có thể hedge sớm; 401/403/giá thiếu/ngân sách primary bị từ chối thì không retry.
- Text không rỗng đầu tiên chọn winner. Ping/usage không thắng. Chỉ text winner đi vào speaker/UI; loser bị cancel ngay. Sau text mà lỗi thì dừng, không nối chữ từ model khác.
- Deadline text từng attempt8s, deadline cả generation12s. Timer monotonic. Budget từ chối hedge không làm huỷ primary đang hợp lệ.
- Barge-in, disconnect, stop, pause nhìn và revision mới huỷ stream rồi mới mở generation mới. HTTPX response.aclose được kiểm thử bằng AsyncByteStream thật qua MockTransport, chưa phải kiểm thử mất mạng ngoài máy.

L-25: promote không reset các deadline của generation đã chạy. Draft hết hạn trước final bị loại; final không có draft dùng được thì mở đúng một generation mới với8/12s riêng. Không có deadline brain trước final theo độ dài lời nói. Watchdog độc lập từ turn_final_ms: sau12s chưa tts_first_byte_ms hoặc playback_start_ms thì huỷ mọi tác vụ của lượt, báo lỗi ngắn. TTS byte server chưa chứng minh âm thanh thật sự phát ở loa; nghiệm thu vẫn dùng ACK/calibration L-21.

## 5. Ledger và ngân sách

BudgetLedger SQLite WAL, giao dịch BEGIN IMMEDIATE để admission liên tiến trình. Đường dẫn chung ở cây chính lấy từ cost.ledger_path. `await reserve(id,upper_vnd)->bool`; `settle(id,vnd,status)` và `mark_unknown(id)` đồng bộ theo API voice. Reserve chạy trong thread; settle/unknown là giao dịch SQLite ngắn (có thể bị chờ khoá DB, cần theo dõi khi tải thật). ID trùng không mở request mới. Lượt cũ qua nửa đêm vẫn thuộc ngày reserve gốc (Asia/Bangkok).

TurnBudgetGate dùng cùng bucket session/turn/utt cho mọi revision và cả LLM/TTS, trần40đ trước promote (L-27, thay mức20đ cũ). Tổng estimated/final + unknown/reserved so với ngày≤20000đ. Từ80% phát notice; admission không đủ tiền thì từ chối trước request. Không release tiền khi huỷ/timeout. Voice tự settle và phát voice.cost; brain chỉ cộng hiển thị theo ID, không settle lần hai. Theo L-27, voice hoãn câu TTS bị từ chối ngân sách soạn sẵn tới khi promote; không bỏ câu. Sau promote, request mới dùng ngân sách ngày qua cùng gate.

Giá mới từ GET /pricing theo claude_code, adjustment=1. Factor0,5 cũ là metadata, không nhân lần nữa. Mỗi factory giữ snapshot giá; khởi động lại factory để nạp bảng mới. Dự phòng LLM dựa byte UTF-8 + envelope, ảnh JPEG≤1280px dự phòng theo diện tích (ít nhất1600 token), max output và giá input/cache cao hơn. Đây là **ước tính admission**, không bảo đảm hoá đơn phía shop có trần cứng; usage vượt dự phòng vẫn ghi đủ và chặn các request tiếp theo theo số đã ghi. Cache không được dùng để dự báo tiết kiệm. Chỉ chủ dự án đối soát usage thật.

Cost wire today/session gồm cả reservation; unknown_vnd và includes_reservations nêu rõ phần chưa đối soát. Các spike đã chạy trước ledger vẫn do lead phân bổ thủ công; không tự nhập số tiền lịch sử chưa xác nhận vào ledger vận hành.

## 6. Thời gian và bằng chứng

Mốc chính L-21: `playback_start_ms − turn_final_ms + device_roundtrip_ms`. Ghi thêm số tính từ speech_end_ms. Các mốc speech_end_ms, turn_final_ms, stt_done_ms, llm_first_text_ms, tts_first_byte_ms, playback_start_ms quy về đồng hồ server. Chưa có calibration/offset thì latency=null, không giả định0; phép đo click/loa thuộc QA. Không suy ra đạtG2 từ TTFT.

Trace allowlist không nội dung: attempt_start/end/selected, speculative_promoted/discarded, model, group, pricing_version, hour Asia/Bangkok, outcome, ttft_ms, cost. Timeout và cancellation giữ nguyên trong log, không xoá đuôi phân bố. File operational.jsonl chỉ chứa metadata; thống kê lỗi theo model/giờ từ các attempt_end.

Test offline: `server/brain/.venv/bin/python -m unittest discover -s server/brain -p 'test_*.py' -v`. Test gồm hedge/timeout/cancel, HTTP close, ledger đồng thời/ngày/ID, promote/discard/cap700ms/4bản/40đ, profile epoch, ảnh lặp và pause nhìn, schema/config/trace. Smoke thật dùng `python -m server.brain.smoke_runtime --live --output server/brain/<file-moi>.json`, đúng1 LLM, không TTS; đây chưa phải nghiệm thu mic→loa.

## 7. Lệnh nói T5.1 (VC-01–VC-12)

`[brain.policy] voice_commands = false` mặc định và giữ tắt cho tới nghiệm thu G2. Khi tắt, L-11/L-28 giữ nguyên: chỉ tiền tố nghĩ kĩ/kỹ chọn model nặng. Khi bật, parser NFC nhận cả câu theo `docs/spec/voice-commands.md`, bỏ lời lịch sự ở biên, giữ phủ định/đối tượng; không lấy lệnh từ ảnh hoặc đầu ra model. Chỉ thi hành trên final có turn_final_ms; partial điều khiển không gọi LLM/TTS và không đổi trạng thái. Cùng turn final chỉ xử lý một lần.

- Hồ sơ: nạp từ manifest, cập nhật prompt Whisper cho speech_start kế tiếp, gửi profile với by=voice. Câu ghép đổi hồ sơ rồi nghĩ kỹ tạo một câu trả lời nội dung trong hồ sơ mới. Không bật lại nguồn, đặt lại tiền hay chuyển lịch sử khác hồ sơ.
- Nghe/nhìn: gọi ctx.set_controls(by=voice), xác nhận sau hiệu lực. Micro tạm dừng không nhận lệnh bật lại; dùng nút/phím. Tiếp tục nhìn chỉ dùng nguồn sharing.active đã được phép và chờ xác nhận khung; không có khung thì nói đang chờ, không dùng ảnh cũ. Việc chờ khung có thể bị hủy bởi dừng/nói chen.
- VC-09 đứng riêng đặt cờ một câu hỏi nội dung tiếp theo, TTS câu cố định, không LLM. Lệnh điều khiển và partial không tiêu cờ; final nội dung tiêu đúng một lần. Đổi hồ sơ, dừng phiên, mất kết nối xoá cờ. Có câu hỏi kèm theo thì Sonnet trả lời ngay nội dung, không thêm câu đệm. Hedge, deadline và trần soạn sẵn theo config (40đ mặc định), không nâng quyền/ngân sách.
- Nói lại: chỉ đọc phần assistant đã có ACK trong hồ sơ hiện tại; bỏ qua xác nhận điều khiển, không gọi LLM. Câu cuối tách theo dấu kết câu và khoảng trắng; không tách dấu chấm bên trong tên file. TTS dùng sổ tiền chung. Không đủ tiền thì hiện chữ và notice ngân sách.
- Lệnh dừng ngắn dùng user.speech_start.was_speaking trước barge-in; thiếu ngữ cảnh thì hỏi rõ. VC-11 hủy câu trả lời, giữ phiên, chỉ xác nhận chữ. VC-12 gọi ctx.stop_session(by=voice), sau đó mới hiện chữ, không TTS/API mới. Lượt chỉ chữ gọi voice.finish_control(turn_id) khi phiên còn hoạt động; API này không tạo SpeechStream.

Lời xác nhận dùng cùng SpeechStream và BudgetGate với lời nội dung, nhưng không đưa vào context LLM hoặc nguồn tìm lời để nói lại. Đồng hồ llm_first_text_ms của lời cố định là null. Notice chữ dùng code=voice_command. Khóa điều phối cho phép callback on_client từ ctx trong cùng task; các task độc lập vẫn tuần tự. Chưa triển khai VC-13/VC-14, chưa đo nhận lệnh bằng giọng thật.

assistant_done giữ các trường ở cấp đầu: sentences_total, sentences_played, deferred, failed_segs; thêm seg_status, unplayed_segs, reason. Chép nguyên SpeechResult, thiếu ở port giả thì null; không coi thiếu ACK là lỗi TTS. Lý do hủy từ brain (vd final_audio_timeout) được giữ qua task cancellation; nếu voice đã hủy trước, SpeechResult giữ lý do đầu tiên của voice.
