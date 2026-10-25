# Q12 / L-67 — chọn PC endpoint 3 giây qua cấu hình

Theo owner L-67 và giao việc lead sau khi mở băng Q11, nhánh `la-voice-q12-3s-enable` từ **5be994b048d1605b7f4166f1a14c4e66942a0fc1** áp đúng patch `f160ec87` đã được QA `30cfe33a` nhận: một dòng `[voice].end_of_turn_silence_ms` **5000→3000**. Các byte cấu hình khác giữ nguyên. Chưa tự gộp main, restart dịch vụ hoặc chạy giọng thật; lead ghép cùng copy PO **7811c9ec52939b540dc179224341fa0d5888d439**.

Mặc định dự phòng của `VoiceConfig()`/`from_dict({})` vẫn5000. Early STT450, settle700, hint0, shared_lock=false giữ nguyên; không đổi Android local timer3500 hoặc recognizer. PC/cáp dùng ngưỡng từ file cấu hình được load. Đây là chọn cấu hình thử, không phải số đo giọng/độ trễ thiết bị.

## Test CPU

**15 PASS / 1,30s**, 0 fail/error/skip:

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python \
  -m pytest -q -p no:cacheprovider -m 'not gpu' \
  server/voice/tests/test_q12_endpoint_enabled.py server/voice/tests/test_vad.py
```

Năm ca Q12 tái dùng harness hành vi từ `f160ec87`, đổi fixture để đọc cấu hình **đã chọn3s** thay vì áp patch vào fixture5s. Bốn kiểm hành vi còn nguyên, helper Node nguyên byte:

- Pause rồi im: pending remaining2550, final3008ms; đối chứng5s final5024ms (khối32ms).
- UI nguồn thật trong Node VM: countdown3→2→1→0; offset/deadline, resume/final và thay timer đúng, UI không tự chốt.
- Nói tiếp trước3s hủy countdown và bắt đầu lại cùng lượt.
- Gửi ngay bằng phím vẫn chốt ở480ms và không final trùng.

STT/TTS/đồng hồ/DOM Q12 giả, backend thật và socket connect/bind bị fixture chặn; không gọi model/API. Mười test VAD hiện có dùng Silero ONNX CPU và fixture giọng TTS công khai qua ffmpeg, không âm owner hoặc GPU. Không CPU hog. Kết quả không phải buổi nghiệm thu giọng3s/cắt giữa câu hoặc mức giảm độ trễ trả lời thật.

`validation.json` ghim base/config/helper/test hash, so toàn TOML và byte cấu hình; stdout/JUnit giữ trong bundle. Không chạy lại để thay lỗi.
