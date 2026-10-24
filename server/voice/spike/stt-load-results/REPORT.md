# Đo lại tải STT lệch 1 giây, tắt/bật shared_lock

la-voice/Codex, 2026-10-24T23:11:14+07:00. **Xong phép đo; đã trả slot GPU.** GO lead23:03 đến23:50, hai arm chạy tuần tự, 0đ API, không cổng/âm owner.

Nguồn `26c82ea0aae32c7bef8b7f7270b3f71900dc487e`, nền a4a32632. Harness lấy nguyên từ1fd711a1 (gồm8c6e3e8), blob `ff05ed776149e7f39b361525de364e1942f8f87f`; stt.py/config.py trên nền main khớp4b0cd083 (git diff không có thay đổi). TestCPU trước chạy:12PASS/11,10s (3harness +9khoá).

Bốn câu tổng hợp mỗi phiên từ tests/fixtures/tts/manifest.json; VAD thật, STT thật cùng model/1process, brain/TTS giả. Hint0, Enter sau0,8s, nghỉ3s, tốc độ1x, 3lần lặp baseline một phiên rồi hai phiên lệch1s. Arm tắt23:03:45–23:06:51; bật23:07:02–23:10:08. Mỗi arm thêm warmup một câu trước các kịch bản, bỏ khỏi bảng. Không dùng wrapper --khoa-chung, chỉ bật SttConfig.shared_lock bằng --shared-lock.

| Arm | Kịch bản | co_utt/câu | Timeout/lỗi | PC Enter p50/p90 ms | PC preview p50/p90 ms | ĐT Enter p50/p90 ms | ĐT preview p50/p90 ms |
|---|---|---:|---:|---:|---:|---:|---:|
| unlocked | baseline | 12/12 | 0/0 | 32/104 | 1044/1056 | — | — |
| unlocked | offset_1s | 24/24 | 0/0 | 20/84 | 1036/1063 | 0/14 | 1029/1052 |
| shared-lock | baseline | 12/12 | 0/0 | 14/107 | 1053/1057 | — | — |
| shared-lock | offset_1s | 24/24 | 0/0 | 28/90 | 1037/1064 | 0/12 | 1031/1044 |

Phân vị tính trên hàng câu gộp đủ3lần, theo đúng hàm p của harness: sort rồi chọn floor(q*n), giới hạn n−1; không lấy trung bình p90 từng lần. Mỗi ô PC/ĐT có12câu. Preview tính từ hết tiếng đến chữ tạm; Enter tính từ gọi commit tới utterance, không phải tiếng loa/model trả lời.

**Không tái hiện timeout cũ:** cả hai arm tổng72/72câu đủ chữ, không timeout/voice_error. Lệch1s: p90 Enter PC tắt84ms, bật90ms (chênh+6ms); riêng baseline104/107ms. Số mẫu nhỏ và khung nhịp này chưa gây tranh chấp rõ; không suy khoá gây chậm/cải thiện có ý nghĩa. Không chứng minh lỗi treo cũ do hai thread, không khẳng định shared_lock đã chữa treo, không quyết định bật cờ mặc định. Giữ cờ hiện tại, chờ lead quyết bước tiếp.

Không lấy mẫu nvidia-smi liên tục (theo GO, tránh biến đã từng liên quan treo), nên %GPU p50/p90 và VRAMpeak **chưa đo**. DoGoi đo bên trong shared_lock khi bật, nên thời gian model wrapper không gồm chờ khoá; so sánh chính bằng Enter/preview của VoiceSession. Không đo VieNeu đồng thời, hai người thật, lệch0s hoặc hint250 ở đợt này.

Hai tiến trình thoát0. Giữa arm:23:06:51 không compute/60MiB (util62% là mẫu vừa kết thúc); kiểm23:07:02 60MiB/0%. Sau23:10:12: GPU60MiB/0%, không compute/harness; không còn giữ GPU, đã báo lead. Không tự bật dịch vụ hay chạy thêm.

Lệnh đã chạy (arm tắt; arm bật thêm --shared-lock):

```
CUDA_VISIBLE_DEVICES=0 HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 timeout --signal=TERM --kill-after=10 480 /home/duckcy/work/live-assistant/.venv/bin/python -m server.voice.spike.tai_stt_chung --gpu --hint 0 --lech none 1.0 --lap 3 --so-cau 4 --khong-lay-mau --ra /tmp/la-voice-w19/tai-unlocked.json
```

Các SHA256 (JSON đã giữ nguyên byte; log còn tại/tmp/la-voice-w19, chỉ số/mã, không chữ):

- `tai-unlocked.json`: `9e6f80bcf1d828ea2c891ad9474fa98664631f4567d51a9c3733cd18ac97ad40`
- `tai-unlocked.log`: `dcd4b49d9ecc3533b82d57b1bba2154484c4c122165dc8d1eb9ce8002adcb0b8`
- `tai-shared-lock.json`: `76ff1b5652fc6ba8252f1ad3abff38730c68f4078504b267364c74034d7d042c`
- `tai-shared-lock.log`: `90e6ab4ff0980947b677b29b110ffeba7420fabd3d7a0a813b25159d9b038306`

## Review cleanup và sửa nguồn sau phép đo

QA `5a12711f6c188f7315026f1597465c6709023144` đối chiếu SHA/phân vị của72hàng đúng,3mockPASS; phát hiện P2 ở source2f76c687: feed/commit lỗi có thể bỏs.close, gather không huỷ/chờpeer, harness còn chạy kịch bản sau. Dữ liệu raw đợt này khôngloi_harness; giữ nguyênbyte/hash, không suy lỗi đã phát sinh trong72câu sạch.

Sửa riêng sau review, không GPU lại: mot_phien try/finally close; kich_ban tạo task rồi cancel/gather(return_exceptions=True) tất cả peer trước khi thoát; gặp lỗi harness/voice thì ghi stopped_after_error và dừng toàn bộrun/exit1. Dừng thêm kịch bản vì task Python đã đóng không bảo đảm kernel CUDA/thread native đã dừng. Đây là source/CPU; chưa là bằng chứng cleanup native khiGPU thật treo.

TestCPU mới: feedexception luônclose, peerexception chờcleanup cóawait, lỗi đầu không chạy scenario sau. Chạy lại probeQA nguyênnguồn5a12711f cho kết quả session_close_called=true, peer_still_pending_after_error=false; khôngGPU/model/API.
