# Q6: tương thích fixture W19 không có owner

la-voice/Codex, 2026-10-25T00:11:19+07:00. Nhánh la-voice-q6-w19-compat, nền cf3e793d9e1d601cb650a0c51580766c896ecbd9, theo lead00:07.

Tái hiện trước sửa: test_internal_diagnostics_log_only_codes_numbers_wire_unchanged FAIL1/0,26s vì _Phien(None,None) đọc owner.default_profile ngay trong __init__. Đây là phụ thuộc khởi tạo do Q6 thêm, không phải lỗi judge/wire.

Sửa duy nhất ở usb_stt.py: khởi tạo profile=None; doi_ho_so() vẫn chọn hồ sơ mặc định/hợp lệ sau hello, trước ready/nhận audio. Không sửa test W19/guard/opt-in/ACK/recorder hoặc API. Kết nối thật vẫn đi qua doi_ho_so trước mọi speech/audio; fixture chỉ phát event rejected không cần owner.

Lệnh trên candidate:

```
CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider -m 'not gpu' server/brain/reviews server/voice/tests
```

**642 passed, 4 deselected in 127.93s**. Bao gồm test W19 từng lỗi, toàn bộ brain/reviews và voice trên nền cf3e793d. Không GPU/Whisper thật/TTS thật/API/key/âmowner/A06; suite có VAD ONNX CPU và âm fixture. Main đang đóng băng theo lead, không gộp/push; lead pick bản sửa sau run.
