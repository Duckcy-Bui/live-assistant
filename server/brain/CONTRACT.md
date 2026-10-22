# T2.2 — hợp đồng brain và điều phối lượt, nháp v1

la-brain, 22/10/2026. Đưa la-lead gộp vào docs/contracts/brain.md (la-lead sở hữu docs/contracts/). Đây là thiết kế chờ duyệt GĐ1; chưa triển khai vòng hội thoại async, hedge/speculative STT hay bộ giữ ngân sách chung. Adapter spike hiện tại là đồng bộ, chỉ dùng trong bench.

## 1. Ranh giới và API đề xuất

`server/app/` của la-frontend nhận WebSocket và binary, kiểm tra kích thước/seq, sở hữu transport và frame_request. `server/voice/` xử lý mic/VAD/STT/TTS. `server/brain/` sở hữu model, context, chọn model, điều phối lượt và chi phí (L-02).

```python
class BrainSession:
    # emit chuyển sự kiện nội bộ tới transport; transport map sang websocket.md.
    def __init__(self, config, voice: VoiceSession, emit, profiles: ProfileCatalog, budget): ...
    async def on_voice(self, event: VoiceEvent) -> None: ...
    async def set_frame(self, frame: Frame | None) -> None: ...
    async def set_vision(self, enabled: bool) -> None: ...
    async def select_profile(self, profile_id: str) -> None: ...
    async def interrupt(self, reason: str) -> None: ...
    async def close(self) -> None: ...

class AsyncProvider:
    def stream(self, request: ModelRequest) -> AsyncIterator[BrainEvent]: ...
    async def close_request(self, request_id: str) -> None: ...
```

Mỗi lượt có `session_id`, `turn_id` (số nguyên map vào wire turn), `trace_id`, `attempt_id` riêng cho chính/dự phòng; `generation` tăng khi huỷ. Định danh do server tạo, không lấy giá trị trong ảnh/lời model. Một BrainSession chỉ có một lượt trả lời còn hiệu lực, với tối đa hai attempt tranh chữ đầu nếu hedge được duyệt. Thuộc tính `turn_id` và `generation` chặn token/audio/usage tới muộn đi sang lượt mới; usage tới muộn vẫn được ghi sổ cho attempt cũ.

`ModelRequest`: profile snapshot, user_text, system_prompt, summary + tối đa 4 lượt gần nhất, 0 hoặc 1 ảnh mới nhất (bytes MIME, frame_seq, captured_at_ms, received_mono_ns), model, max_output_tokens, timeout policy. Không đưa initial_prompt của Whisper vào request model.

Sự kiện nội bộ: `brain.text_delta {turn_id, attempt_id, text}`, `brain.usage {attempt_id, usage, pricing_version, cost_status}`, `brain.hedge {turn_id, primary_attempt_id, hedge_attempt_id, reason}`, `brain.done {turn_id, outcome}`, `brain.error {turn_id, code, retryable}`. outcome = completed/cancelled/failed. Lỗi công khai dùng mã, không echo body upstream, key hoặc prompt. Transport quyết định thông điệp tiếng Việt dựa trên ui-copy của la-po; không thêm tên kỹ thuật vào luồng người dùng nếu không cần.

## 2. Luồng voice và hồ sơ

1. Lúc tạo phiên: `load_profiles(profiles_dir)`, chọn default chung; gọi `voice.set_stt_prompt(profile.initial_prompt)` trước khi nhận mic. System prompt ghép đúng L-08. Loader đã có code và test, chưa tích hợp VoiceSession.
2. `user.speech_start`: nếu có lượt THINKING/SPEAKING thì `interrupt('barge_in')`. Voice tự dừng phần phát; brain huỷ HTTP đang chạy và bỏ hàng đợi text/TTS. Transport gửi frame_request theo L-03, voice không gửi WS.
3. `user.utterance` hợp lệ ở speech_end: chốt profile snapshot và khung hiện tại, giữ ngân sách, tạo turn, `speech = voice.speak(turn_id)`, gọi provider. Kết quả STT bị loại không đi vào LLM.
4. Text delta tới: phát cho transport và `speech.feed(delta)`. Splitter/TTS do voice sở hữu. Không tự phát câu đệm để làm đẹp số đo.
5. Stream done: `speech.end()`. Chờ `SpeechResult`; lưu phần `spoken_text` được ack, thêm chú thích bị ngắt khi completed=false. Không lưu toàn bộ phần model chưa được đọc như thể người dùng đã nghe. Text hiển thị nhưng chưa nghe có thể giữ riêng trong bộ nhớ phiên, không đưa vào lịch sử đã nói.
6. Đổi hồ sơ khi đang có utterance/lượt trả lời: xếp pending, chỉ áp dụng sau lượt kết thúc hoặc huỷ. Cặp profile/system/STT prompt chốt theo cùng epoch; không đổi giữa đoạn mic. ID lạ báo lỗi và giữ hồ sơ cũ. Summary/history tách theo profile, không mang ghi nhớ NestWidget sang Chung.

Đã chốt với la-voice tại commit 4674442: `user.utterance` có speech_end_ms, speech_end_mono_ns, turn_final_ms, turn_final_mono_ns, profile_epoch, from_partial_revision; feed_mic(pcm,t_ms). Mốc nghiệm thu là `speech_end_ms` theo L-01, không phải lúc brain nhận event. set_stt_prompt(prompt) trả profile_epoch và chỉ áp dụng từ speech_start kế tiếp; brain giữ map epoch → profile snapshot để khớp STT/system. Dùng SpeechStream.feed/end/cancel đúng contract voice.

## 3. Ảnh, bối cảnh, dữ liệu riêng

Chỉ giữ một ảnh mới nhất trong RAM. Theo L-13, trang chỉ upload byte khi màn hình đổi; frame_request lúc speech_start có thể trả unchanged. **Mỗi lượt người dùng hỏi** vẫn kèm ảnh cache mới nhất vào LLM, dù byte/hash không đổi so với lượt trước. Lịch sử không giữ ảnh nên không được bỏ ảnh chỉ vì đã dùng ở lượt trước. Lượt tự quan sát ở GĐ3 mới bỏ gọi khi không có thay đổi.

Frame freshness dùng mốc xác nhận mới nhất từ transport: FRAME_IN hợp lệ hoặc unchanged khớp request_id, phiên chia sẻ và frame cache còn tồn tại. unchanged không có cache tương ứng không làm xuất hiện ảnh. Giữ captured_at_ms của ảnh gốc và last_confirmed_mono riêng; không sửa timestamp ảnh thành lúc upload lại. Nếu thiếu mốc xác nhận mới hoặc quá max_frame_age_ms thì bỏ ảnh và báo không có ảnh hiện tại. Transport phải xác nhận trạng thái này; không tin timestamp client tuỳ ý để làm mới ảnh.

Không lưu ảnh vào history, summary, trace hoặc ổ đĩa. Khi vision paused: xoá ảnh RAM, huỷ cả attempt đang mang ảnh và hedge, chặn gửi lại snapshot; không thể thu hồi bytes đã gửi upstream. Resume nhìn chỉ dùng khung nhận sau resume, không dùng lại cache cũ. Ảnh/OCR/user text/ghi chú là dữ liệu không đáng tin; không ghép vào system prompt. System lấy từ profiles đã nạp. Context tối đa 4 lượt và giới hạn ký tự; giới hạn ký tự không phải phép đếm token. Summary/history tách theo profile; ghi nhớ lâu dài ở GĐ3, mặc định chưa ghi text.

## 4. Chọn model và hedge theo L-11; STT sớm chờ duyệt

Cấu hình nháp trong `config/brain-policy.toml`: lượt thường dùng Haiku 4.5 theo bench 8/8 thành công; Haiku 5.5 chưa khả dụng (HTTP 503 model_unavailable); Sonnet chỉ cho lệnh “nghĩ kỹ” hoặc câu được bộ chọn đánh giá khó. Không mặc định gọi Sonnet mọi lượt. UI dùng lời “đang nghĩ kỹ” cho lượt Sonnet; không tính thông báo trạng thái này là câu trả lời có ích trong đo độ trễ. Giai đoạn đầu Sonnet chỉ bật khi người dùng nói “nghĩ kỹ”; chưa tự nâng model dựa trên bộ chọn độ khó trước khi có luật và bằng chứng riêng.

Hedge là mở thêm đúng một attempt khi model chính chậm, thay cho dự phòng tuần tự cũ. Lượt thường: sau 3,9 s chưa có text thì mở một request Haiku 4.5 thứ hai (p90 mẫu 3,357 s + 0,5 s, làm tròn). Chưa dùng Gemini làm hedge vì đợt này lỗi 4/8. Sau khi Haiku 5.5 khả dụng và có số đo mới có thể cấu hình 4.5 ↔ 5.5. Lượt Sonnet: sau 5 s chưa có text thì mở Haiku. Các mốc này là đề xuất chờ duyệt GĐ1, không phải SLA. Bench hiện vẫn gọi tuần tự từng model, chưa đo hiệu quả hedge thực tế.

- Timer tính monotonic từ trước gửi request (gồm DNS/TLS/header/queue). Chỉ text_delta không rỗng tính là chữ đầu; ping, role, usage và thinking không thắng cuộc đua.
- Tại mốc hedge, kiểm tra generation, chưa có winner, còn quyền nhìn và đủ ngân sách dự phòng. Khoá quyết định winner/khởi động hedge trong một critical section để text tới cùng lúc deadline không tạo dư request. Tối đa 2 attempt cho cùng một turn, 1 hedge, không retry dây chuyền.
- Attempt đầu tiên có text giành winner bằng thao tác nguyên tử. Chỉ text của winner được đưa tới UI/SpeechStream. Huỷ loser ngay và await đóng stream (mục tiêu ≤0,5 s); bỏ mọi token muộn. `asyncio.to_thread` bọc urllib không đủ vì cancel task không đóng thread/network. MVP cần HTTP async có cancel/aclose thật.
- Huỷ phía client không đảm bảo shop ngừng tính tiền. Chi phí cả winner và loser đều ghi nhận; loser thiếu usage giữ reservation unknown. Không gọi thêm request nếu loser chưa đóng; nếu đóng thất bại, ghi sự cố và chặn attempt mới tới khi transport được giải phóng.
- Sau winner đã phát text mà lỗi: dừng và báo lỗi, không nối tiếp bằng loser. HTTP 401/403/cấu hình sai là lỗi cấu hình, không hedge. Lỗi mạng/429/5xx trước text có thể kích hoạt attempt hedge sớm, vẫn cùng giới hạn 2 attempt và ngân sách.
- Tách rõ timer khởi động hedge (3,9/5 s), deadline chữ đầu từng attempt (`attempt_first_text_timeout_s=8`) và deadline toàn lượt (`total_turn_timeout_s=12`). Khi quá deadline chữ đầu thì huỷ attempt đó; nếu cả hai kết thúc mà chưa có winner thì báo lỗi. Timer toàn lượt bao trùm cả hai attempt, không reset khi hedge; không dùng socket timeout 30 s của bench làm timeout hội thoại. Timeout/barge-in/disconnect/stop huỷ cả hai, không tạo request mới. Pause nhìn cũng huỷ attempt có ảnh, xoá ảnh và không gửi lại snapshot qua hedge. Kiểm tra quyền ngay trước gửi từng request.
- Trace: hedge_started, hedge_winner, loser_cancel_requested/closed, hedge_count, loser_cost_estimated/reserved/reconciled, reason; không ghi key/text/ảnh/raw error. UI hiển thị tổng tiền cả hai, không ẩn tiền loser.

### 4.1 Gửi sớm từ STT tạm thời

Đã thống nhất với voice 4674442: phát event `user.utterance_partial {utt_id, revision, text, profile_epoch, t_mono_ns}` sau STT sớm của speech_pause 450 ms; `user.speech_resume` báo nói tiếp trước speech_end. Đây là contract đã đồng ý giữa module; chưa có runtime. set_stt_prompt trả epoch, hiệu lực speech_start sau; partial chỉ phát khi speculative_stt=true, speech_resume luôn phát.

- Chỉ speculate với STT tạm thời đã qua cùng bộ lọc tin cậy và không rỗng; tối đa một speculation/utterance. Giữ nguyên profile và frame epoch.
- Có thể gửi LLM trước speech_end, nhưng đệm text trong RAM; chưa gọi `SpeechStream.feed` hoặc phát audio, chưa phát assistant_text cho tới khi utterance final được chốt. Không nói chen vào chỗ người dùng chỉ đang ngừng lấy hơi.
- Nếu final text khớp partial (so sánh sau chuẩn hoá Unicode NFC và khoảng trắng, giữ nguyên dấu/case/nội dung), cùng revision/profile/frame epoch: promote request/result đang có và xả buffer winner theo thứ tự; không gọi thêm lượt chính.
- Nếu speech_resume, final khác, STT bị loại, đổi hồ sơ, vision paused hoặc người dùng stop: huỷ toàn bộ speculation và hedge, bỏ buffer; chỉ mở lượt mới sau xác nhận đóng các stream cũ. Giữ chi phí của speculation bị bỏ. Không suy đoán lời mới từ partial cũ.
- Speculation và hedge cùng chia giới hạn tối đa 2 HTTP active trong session; không để hai utterance chồng nhau thành 4 request. Trace ghi speculative_started/promoted/discarded, lý do, thời gian tiết kiệm và tiền bị bỏ.
- Đây là thay đổi thời điểm gửi transcript ra ngoài máy so với chỉ gửi final; cần nằm trong phần dữ liệu ra ngoài của bản thiết kế để chủ dự án duyệt theo R2. Config mặc định speculative_stt=false trước khi có duyệt.

Ngân sách độ trễ dùng để chọn model: VAD ~0,7 + STT ~0,5 + TTFT + hoàn thành câu đầu ~0,3 + TTS ~1,25–1,5 s. STT sớm có thể chồng một phần thời gian nhưng cần đo end-to-end. Hedge 3,9 s rồi Haiku ~2,8 s cũng chưa tự bảo đảm ≤6 s; hai request cùng model có thể cùng chậm vì chung shop/channel. Tác dụng giảm đuôi trễ và phần tiền tăng phải đo thực tế sau duyệt, không suy ra độc lập từ bench tuần tự. Báo n, timeout và p90 thực nghiệm, không suy ra SLA từ phép cộng trung bình.

## 5. Chi phí và trần chung

Giá lấy từ GET /pricing: nhóm claude_code đã gồm giá 2/10 cho Sonnet; adjustment=1. Không nhân tiếp hệ số lịch sử 0,5. Gemini group=gemini là suy luận cần đối soát. Mỗi attempt giữ bản giá/pricing_version đã dùng. Usage event Anthropic là tích lũy: thay snapshot, không cộng; OpenAI prompt_tokens trừ cached subset rồi tính. Dù có cache_read, kế hoạch ngân sách vẫn coi không có tiết kiệm cache.

Bộ sổ chung do brain triển khai ở GĐ2/GĐ4: khoá liên tiến trình trong data/ của dự án, giữ khoản dự phòng trước gọi API; tổng confirmed + estimated + reservations của cả LLM và TTS so với trần ngày 20.000đ theo Asia/Bangkok. Cảnh báo ≥80%, từ chối mới khi chạm/vượt 100%. Trước hedge giữ đủ dự phòng attempt hai trong khi attempt một chưa đối soát. Gọi TTS cũng phải xin ngân sách trước từng câu; chỉ nhận voice.cost sau gọi là quá muộn để chặn trần.

Đối soát usage cuối thì settle idempotent theo attempt_id. Huỷ/timeout/mất usage giữ reservation (status unknown), không ghi 0đ hay hoàn lại tự động. Nếu estimate thực tế vượt dự phòng, ghi vượt và chặn request mới; không che giấu khoản đã phát sinh. Chủ dự án xem trang usage để reconcile; bảng giá công khai và unit test không đủ chứng minh khớp ±10%. Các spike hiện phân bổ ngân sách thủ công qua lead, chưa có ledger chia sẻ.

Đã thống nhất với voice 4674442: voice.cost có turn_id, tts_request_id UUID riêng mỗi attempt, seg, attempt, engine/model/vnd/cost_status/chars/audio_ms; đúng một event mỗi request, brain vẫn settle idempotent để chịu được retry transport. TTS thiếu usage được đánh dấu estimated; fail/timeout vẫn có thể phát sinh tiền. BudgetGate đã chốt tên: `await reserve(request_id, upper_vnd) -> bool`, `settle(request_id, vnd, status: estimated|final)`, `mark_unknown(request_id)`; reserve bị từ chối thì voice bỏ câu và phát voice.error code=budget. settle/mark_unknown không chặn event loop, triển khai ledger phải serialize cập nhật trong process và khoá liên tiến trình. Các hàm này không release reservation khi chưa rõ billing;, tuyệt đối không dùng release khi chưa biết upstream có tính tiền.

## 6. Chỉ số và ca nghiệm thu cần có

Ghi monotonic cho llm_request_start, first_text, first_sentence_ready, close_started/closed, hedge_start, speculative_started/promoted/discarded; voice/transport ghi speech_end_ms, turn_final_ms, play_start và client_stopped. Theo L-14, tên wire chung: speech_end_ms, turn_final_ms, llm_first_text_ms, tts_first_byte_ms (server gửi byte TTS đầu xuống), playback_start_ms (AudioContext, quy về đồng hồ server qua ping WS), output_latency_ms (theo thiết bị, cần đo click loa/micro). `TTFT = first_text_mono − llm_request_start_mono`; end-to-end = playback_start_ms + output_latency_ms − speech_end_ms. Nếu thiếu calibration/offset thì latency=null, không tự giả định 0. Không trừ chéo hai đồng hồ chưa quy đổi. Trace report số mẫu, timeout/error, p50/p90/max; mẫu timeout không bị xoá để làm đẹp phân bố.

Test giả bắt buộc trước MVP:

- SSE ping/usage/role không tắt timer; hai text tới cùng lúc chỉ có một winner, không trộn text/audio.
- Quá mốc hedge: tối đa 2 request, đúng 1 hedge; winner huỷ loser; close treo không mở thêm request.
- Barge-in/disconnect/pause nhìn đúng lúc deadline: huỷ cả hai và không gửi lại ảnh; token cũ bỏ, usage cũ vẫn ghi đúng attempt.
- Winner đã có text rồi lỗi: không dùng loser nối câu; history chỉ spoken_text đã ack.
- Partial khớp final được promote không gọi thêm; speech_resume/final khác/epoch khác huỷ và bỏ buffer, không phát audio trước final.
- Reservation đồng thời LLM/hedge/TTS không vượt trần; event cost trùng không cộng đôi; timeout giữ unknown; reset ngày không chuyển nhầm chi phí lượt cũ.
- Một ảnh mới nhất, không ghi disk; profile switch giữa utterance áp dụng ở lượt sau; initial_prompt không đi vào LLM.

Bench 8 mẫu/model dùng một ảnh fixture và câu ngắn, không có tải song song; p90 nearest-rank với n=8 bằng max của mẫu. Phải xem số lỗi riêng và ghi rõ đây là spike nhỏ, chưa phải nghiệm thu độ trễ end-to-end.

## 7. Quan sát vận hành theo giờ (đề xuất L-11)

Mỗi attempt ghi timestamp giờ địa phương Asia/Bangkok, model/group/pricing_version, source=primary|hedge|speculative, ttft_ms nếu có, outcome, error_code, first_text_timeout/total_timeout, winner/loser và cost_status; không có nội dung. Tổng hợp theo model + giờ: attempts, successes, errors, timeouts, error_rate, timeout_rate, TTFT p50/p90/max trên mẫu có text kèm n, cùng lượng mẫu thiếu. Không bỏ mẫu lỗi hoặc đánh đồng p90 có điều kiện với p90 toàn bộ. Trace thống kê này là cơ sở đổi config, không tự đổi model hoặc tăng trần ngân sách.

Số đo và đề xuất cụ thể nằm trong `TTFT-REPORT.md`; đây là nguồn của L-11 đã được la-lead chốt ở docs/decisions.md; thiết kế GĐ1 vẫn chờ chủ dự án duyệt.
