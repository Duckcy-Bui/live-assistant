# T5.85 — chờ im trước chốt và độ trễ sau chốt

**Phiên PC/cáp hiện chờ im5.000ms, không phải700ms.** 700ms là mốc mở bản soạn trước. Giảm700→500 ở mốc này không làm tự chốt sớm hơn; brain còn chặn settle<700, nên chưa phải arm có thể bật chỉ bằng config; giảm thẳng endpoint5.000→500/700 có nguy cơ ngắt giữa câu và làm mất thời gian soạn trước. Chưa đổi bất cứ mặc định/cấu hình runtime nào.

Nhánh `la-voice-t585-endpoint`, nền main mới nhất lúc tạo `daa0e091dbf39b3db665e89a9b15557a4c8e2038`. Phân tích chỉ CPU/source/trace fixture đã ghim,0đ; không GPU/adb/API/key/âm owner.

## Ngưỡng nào đang làm gì?

| Mốc | Hiện tại | Vai trò |
|---|---:|---|
| STT sớm / speech_pause |450ms|Nghe tạm, phát pending; chưa chốt và chưa phát trả lời. Theo khối32ms, toy replay phát ở480ms.|
| Hint trước STT sớm |0=tắt|Có tùy chọn250ms; Q8 riêng arm BCH bật250, B/BC tắt. Không đổi mặc định/Q4. Toy replay250→256ms.|
| speech_settle |700ms|Đủ ngừng để gửi bản soạn sang não nếu STT đã xong; toy replay704ms. Không phải endpoint.|
| Endpoint PC/web/cáp |5.000ms|Tự chốt sau im, hoặc bỏ chờ bằng phím/nói “xong/hết”. Toy replay5.024ms.|
| Android nhận dạng trên máy |3.500ms sau kết quả đoạn cuối|Timer app cộng với thời gian recognizer tự endpoint/ra kết quả; không phải3.500ms từ âm cuối. Code ghi số lịch sử recognizer≈1,5s, không phải phép đo mới.|

Nguồn ở HEAD nền: [config.py:27](../../../server/voice/config.py#L27), [:148](../../../server/voice/config.py#L148), [config.toml:163](../../../config/config.toml#L163), [:175](../../../config/config.toml#L175). `VadConfig.end_silence_ms=700` là mặc định cấp thấp; [VoiceSession:94](../../../server/voice/session.py#L94) **ghi đè** bằng `end_of_turn_silence_ms=5000`. `/stt` dùng chính VoiceSession và ACK [silence_ms:281](../../../server/voice/usb_stt.py#L281). [PhienNgheCap:70](../../../android/app/src/main/java/vn/live/assistant/giong/PhienNgheCap.kt#L70) không áp timer3.500ms của [PhienNghe:48,203](../../../android/app/src/main/java/vn/live/assistant/giong/PhienNghe.kt#L48).

Hint và settle đều không gửi trả lời trước chốt. [session.py:393–412](../../../server/voice/session.py#L393) bắt đầu STT450/hint, rồi chỉ mở partial ở settle; nói tiếp thì bỏ bản soạn, tiền đã phát sinh vẫn tính. [L-17/L-21/L-22](../../decisions.md) giữ khoảng suy nghĩ5s, mốc nghiệm thu sau chốt và giới hạn soạn trước; rút ngưỡng là đề xuất cần lead/owner chọn, không phải sửa đã duyệt.

## Trace đã có: đo từng lượt rồi mới lấy phân vị

Ba khoảng dưới đây dùng **cùng từng lượt**: `pre=turn_final−speech_end`, `post=tts_first_byte−turn_final`, `total=tts_first_byte−speech_end`. Tính total từng lượt rồi lấy p50/p90, không cộng các median. Đơn vịms; p50=median, p90=nearest-rank. Đây là proxy VAD→PCM máy chủ, chưa phải âm cuối/nghe tiếng đầu trên thiết bị.

| Run/arm/cách chốt | N DONE | pre p50/p90 | post p50/p90 | total p50/p90 |
|---|---:|---:|---:|---:|
| Q8/B/key |20|480/512|3.789/6.495|4.269/7.008|
| Q8/BC/key |20|480/512|3.641/6.277|4.137/6.757|
| Q8/BCH/key |20|480/512|3.553/5.833|4.049/6.312|
| run3/A/key |20|480/512|3.999/4.341|4.495/4.821|
| run3/B/key |19|480/513|3.586/4.027|4.066/4.507|
| run3/A/silence |9|5.024/5.056|13/1.835|5.038/6.859|
| run3/B/silence |10|5.024/5.055|16/218|5.042/5.242|

Bảng là mô tả **mọi scored DONE theo arm/mode**, không phải cặp A/B cùng provenance. Q8=60DONE, run3=58DONE. Run3 N05A FAILED/L02B UNRUN giữ trong excluded, không gán0 hoặc bỏ âm thầm. Vì bảng này dùng cả20A/key và19B/key, p50A khác bảng paired19 của QA; không suy chênh A/B từ hai mẫu số này.

Q8 tất cả là key; [harness](../../../bench/live_selftest.py#L426) gửi turn_commit ngay khi nhận turn_pending. Khoảng480ms không đại diện thời gian phản ứng bấm của owner hoặc endpoint tự động. Run3 silence xác nhận khoảng trước chốt5.023–5.056ms. Ở đó số post rất nhỏ chủ yếu nhờ STT/LLM/TTS chạy trong cửa sổ5s; không được dùng13–16ms làm toàn bộ độ trễ người dùng.

PCM đầu từ backend đã sẵn trước final ở **7/9A,8/10B** lượt silence. Nhưng thời điểm sẵn sàng tính từ speech_end có p50 **4.290/4.393ms**, min **3.248/3.545ms**; không lượt nào trong19 DONE sẵn trước3.000ms. Nếu giữ nguyên lịch STT/LLM/TTS cũ, tự chốt ở3.000/2.000/700/500ms vẫn phải đợi PCM đó. Đây là kiểm điều kiện từ trace, **không phải dự báo nhân quả** khi thay endpoint: promote, prompt, lịch xử lý và nội dung có thể đổi.

Ghim Q8 `2d6e1dfdc87d8dbfc7217bbc0fe21d5c3b134032`, rawSHA `729c94e1c66acb003a16e893bb90997cac686149521f45cc82c062b7b426f36d`; run3 `2532f11f6f6ba4259c9d251ab61885a7c5dccf1c`, rawSHA `59b864b1a5c56e70dbcbf426747021ec2ef8c97e3308ef12a853513979d24361`. Helper xác minh raw và config tại measurement_revision đều khớp pin; cả hai config endpoint5.000/settle700/hint nền0. Q8 BCH250 là override theo arm, không phải mặc định sản phẩm.

## A3/A4 và giới hạn số đo

A3 báo cáo owner đã đạt nội dung/tiền nhưng ghi độ trễ nghe thật chưa kết luận; không có mẫu endpoint tách riêng để cộng vào bảng. A4 `a4-20261025-0904` có3/15slot quan sát,12UNRUN; QA summary vẫn `latency_status=UNASSESSED`. Không suy endpoint từ số slot/request hoặc dùng A3 ĐẠT thay bằng chứng latency A4.

[Bản lọc metadata](device-evidence.json) chỉ giữ hash nguồn, số slot/trạng thái và endpoint=null. Không mở conversation.json/âm, không xuất chữ owner. Không cần/không đọc private blind mapping. `device_roundtrip_ms` và first-audible thực chưa có trong phép tính này, giữ chưa đo.

## Đề xuất thử riêng, chưa bật

1. **Tách hai nút chỉnh.** Ý tưởng ArmS: endpoint5.000 giữ nguyên, settle700→500, hint0. CPU replay chỉ chứng minh mốc VAD settle sớm192ms (704→512), endpoint vẫn5.024. **Chưa thử được bằng config hiện tại:** [brain/session.py:287](../../../server/brain/session.py#L287) bỏ partial đến trước policy700; [brain/config.py:185](../../../server/brain/config.py#L185) từ chối policy<700. Chỉ sửa voice có thể mất bản soạn trước; không coi192ms là lợi LLM/TTS. Nếu lead/owner muốn thử, phải thiết kế và review đồng bộ gate L-22 ở cả hai tầng trước, rồi đo riêng. Mở soạn sớm hơn có thể tăng bản bị hủy/tiền; giữ4revision/40đ/trần ngày, không gộp cache/hint mới.
2. **Nếu owner muốn tự chốt nhanh:** thử endpoint5.000→3.000 trước; chỉ xét2.000/1.500 sau khi đủ ca nối tiếp. Không chọn500/700 làm mặc định từ dữ liệu hiện có. Phím/xong/hết vẫn là cách nhanh có chủ đích, không thu hẹp khoảng suy nghĩ của người đang nói. Thay5000 là thay trải nghiệm L-17; settle700 cũng thuộc L-22, cần chốt riêng.
3. **Rủi ro cụ thể:** dừng ở dấu phẩy, đọc code/tên tiếng Anh, lấy hơi/suy nghĩ rồi nói tiếp; bị tách thành hai lượt, mất đuôi/câu phủ định, trợ lý chen tiếng, tốn thêm lượt; WER có thể thấp giả nếu chỉ chấm một mảnh thay vì cả câu. Nếu endpoint500 nhưng settle700 giữ nguyên, code [VAD:168](../../../server/voice/vad.py#L168) kết thúc trước nhánh settle: bản soạn trước không mở theo đường đó. Giảm endpoint có thể làm post tăng, không trừ thẳng số ms vào total.

**Cách đo an toàn:** bắt đầu bằng fixture công khai + nhãn đoạn nối tiếp, một yếu tố mỗi arm; baseline5000/700/hint0 và ArmE3000/700/0. ArmS5000/500/0 chỉ thêm sau khi rào chắn brain được thiết kế/review riêng, chưa có thay đổi đó trong task này. Dùng khoảng ngừng có chủ ý≈0,25/0,5/0,65/0,7/1/1,5/2,5/4s giữa hai phần **cùng câu**, kèm ca kết thúc thật; giữ lời phủ định/từ kỹ thuật ở vế sau. Đo false-final trước phần nối, số split/merge, mất từ S/D/I, rejected và tổng đủ30/379; không chỉ chấm câu đầu, không bỏ lượt xấu hoặc chọn best run.

Replay phải tiếp tục toàn câu sau endpoint đầu và thu **mọi** lượt sinh ra, không dừng file khi có final đầu tiên. Với WAV owner mới, chỉ ghi khi có Q6/GO đúng lượt; mỗi câu chạy đủ mọi arm rồi xóa âm/metadata theo chính sách Q6, không dùng lại WAV cũ đã xóa. Đầu tiên STT/VAD offline, não/giọng giả0đ; Whisper thật cần slot GPU riêng của lead, chưa có GO trong task này. Đo có não trả tiền/giọng thật cần GO/trần và slot riêng; không chạy cùng run khác.

Log chỉ mã câu/mốc/số; phân tầng key/word/silence và routePC-cáp/Android-local. Đánh dấu mốc hết tiếng thật, VAD-end, pending, final, STTdone, request, PCMfirst và first-audible cùng đồng hồ tương ứng; không trộn đồng hồ PC/điện thoại hoặc bù device_roundtrip bằng0. Báo p50/p90 **pre**, **post** và **total** trên cùng lượt. Cửa sổ ngắn chỉ được cân nhắc nếu giảm total mà không tăng cắt giữa câu/WER, không phát trước final và vẫn giữ ngân sách; chưa có kết quả owner để chọn ngưỡng mới.

## Bằng chứng CPU hiện tại

**8PASS/0,20s** ([log](cpu.txt)): defaults, phân giải32ms, hint, settle700→500 không đổi endpoint, endpoint500 cắt trước vế nối ở gap640ms, endpoint700 cắt ở704ms, preempt settle, số nguồn/exclusion, quantile total và brain loader thật bác settle500. **60 ca gap tổng hợp** là logic trên chuỗi xác suất VAD giả, không phải tỷ lệ cắt/WER của giọng người. Không nạp Silero/Whisper/TTS/GPU.

```bash
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider server/voice/tests/test_t585_endpoint.py
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.voice.spike.t585_endpoint --out /tmp/t585-new.json
```

[Evidence số từng lượt/nhóm/replay](evidence.json), [helper](../../../server/voice/spike/t585_endpoint.py), [tests](../../../server/voice/tests/test_t585_endpoint.py). EvidenceSHA `4327aca3480c8c3acd5dc9d2149a587a924000a98e38d9fee388af3cb3d87fd2`. Chỉ thêm helper offline/tests/docs; không đổi runtime/default hoặc tiêu chí L-57/T5.80, không gọi API/GPU/adb/model/thiết bị thật.

- Đối chiếu Android tại main `7e02e22f`: `imGuiMs = 3500` (`PhienNghe.kt:48,203,222`); `DieuPhien.kt:79,172` truyền cấu hình mặc định, đếm từ lúc có kết quả đoạn cuối.
- Trên máy, bộ nhận dạng kết thúc đoạn và trả kết quả trước khi app đếm thêm 3.500 ms; comment lịch sử p50 = 1.584 ms giải thích tổng xấp xỉ 5 s, chưa phải phép đo hiện tại hoặc 3.500 ms từ âm cuối.
- Qua cáp, PC chờ 5.000 ms; `PhienNgheCap.kt:70` không dùng bộ đếm 3.500 ms. Giữ L-17 chờ owner chọn, không làm ArmS 700→500 và không đổi code.
