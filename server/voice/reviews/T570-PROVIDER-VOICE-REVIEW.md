# e856425 — ĐẠT phần voice/TTS, source/CPU

Theo lead25/10 lúc02:31, review chéo song song QA. Candidate
`e8564258830563b5f917053e4fa25f943f236a02`, nhánh riêng reviewer
`la-voice-review-provider-policy`. Không thấy blocker mới trong phần voice/TTS,
final_audio_timeout và drain trước arm kế tiếp. Không thay thế review QA toàn
bộ policy hoặc cấp GO chạy thật.

## Những đường đã kiểm

Thay đổi chỉ ở harness brain; diff candidate không sửa `server/voice/`.
`RuntimeBinding.send` chuyển notice provider_error thành bộ đếm có reason từ
draft, nhưng giữ nguyên guard TTS và đường llm_drain_incomplete. Hook trace
final_audio_timeout ở `t570_binding.py:124,151` vẫn đặt stop reason trước notice.
Runner checkpoint vẫn **drain → sync guard/report → kiểm sạch → usage → budget**
(`runner_t570.py:155–164`). Không có nhánh xoá budget.reason.

Probe dùng AppSession, BrainSession/engine/SQLite, VoiceBridge, VoiceSession,
SpeechStream thật. Chỉ provider/TTS và VAD model là fake; PCM được sinh trong
RAM, không Whisper/ONNX/VieNeu/GPU. Không patch driver.run hoặc brain notice
thành một row thành công giả.

| Probe độc lập | Bằng chứng |
| --- | --- |
| Timeout chữ đầu, provider giữ stream rồi trả chữ/usage muộn | Notice đã ra nhưng select arm B bị `previous_arm_still_active`; drain còn chờ. Sau release, drain sạch, ledger estimated0,48750đ fixture, voice idle, không chunk PCM/không gọi TTS. Một provider call. Sau checkpoint usage mới select B được. |
| Ba lỗi provider qua ba phiên voice thật | Count3, `provider_error_limit`; chỉ3 provider calls, arm thứ4 không được select. Không audio muộn. |
| Có text nhưng TTS chưa có audio đến final deadline | Trace giữ reason `final_audio_timeout`; notice không làm nó thành lỗi lẻ được tiếp. Release stream rồi drain sạch, voice idle; select B bị chặn. Provider failure events rỗng cho lỗi này. |
| Audio đã sinh nhưng ACK chưa về | Select B bị `previous_speech_still_active`; drain thấy speech/draft/voice pending, giữ `drain_deadline`. ACK về sau làm sạch tác vụ nhưng không xoá stop reason. |
| Notice fallback Piper muộn sau provider_error | Inject qua hook VoiceBridge, guard giữ `tts_measurement_invalid`; dù usage/drain về sạch, không select B được. Chỉ1 provider call. |

Ở ca ACK, engine không còn pending và ledger không còn reserve **chưa đủ**:
drain vẫn chặn do speech/draft/voice đang chạy. Ở ca provider timeout, usage
muộn vẫn được thu theo L-36; không retry hoặc chuyển chữ muộn thành TTS. Hai
ca này trực tiếp kiểm ranh giới trước lượt kế, thay vì chỉ kiểm số reason.

Các test hiện có bổ sung policy warmup/prelude/UNRUN, dedup, lỗi thứ ba,
unknown/pending/usage và plan ghim. Source vẫn gọi `tts_guard.check_complete`
khi drain sạch; provider-error không bỏ qua TTS evidence. Lỗi TTS/ACK/readiness/
frame/harness không tự trở thành lỗi provider đã phân loại chỉ vì không có âm.

## Lệnh và kết quả do voice chạy

Từ root review worktree, venv cây chính:

```bash
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 \
  /home/duckcy/work/live-assistant/.venv/bin/python \
  -m server.brain.reviews.check_t570_provider_policy_offline --focused
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 \
  /home/duckcy/work/live-assistant/.venv/bin/python \
  -m server.voice.reviews.check_t570_provider_voice
```

- Nhóm candidate policy/runner/entrypoint: **66 PASS +48 subtest,20,21s**,
  audit blocked_attempts=[]; audit chép tại
  `T570-PROVIDER-VOICE-FOCUSED-AUDIT.json`.
- Nhóm voice độc lập và pipeline/guard/readiness có sẵn: **20 PASS +21 subtest,
  5,19s**, audit blocked_attempts=[]; gồm **5 probe mới** trong bảng trên.
  Evidence `T570-PROVIDER-VOICE-EVIDENCE.json` có đủ5 probe, source SHA và
  pending/ledger/PCM/count/stop reason. Lượt đầu test đã xanh nhưng wrapper lấy
  nhầm namespace module nên evidence rỗng; đã sửa wrapper tìm đúng module
  pytest và bắt buộc đủ5 probe, rồi chạy lại để có artifact đầy đủ này.
- `T570-PROVIDER-VOICE-MANIFEST.json` ghim candidate/base, SHA source/probe,
  SHA evidence và kết quả. Không cộng số PASS của các nhóm thành một suite.

Audit độc lập chặn model imports, subprocess ngoài git (kể cả nvidia-smi),
key/main data/SQLite cây chính và socket/DNS/sendto thật. Không GPU/model/key/
API/listener/worker, owner audio hoặc A06. Không chạy lại full69 vì phạm vi
voice đã có probe lỗi/drain cụ thể và bộ focused đã xanh. Không đọc/mutate
ledger/artifact run trả tiền. Không sửa production/main hoặc dùng GO lịch sử.

Kết luận chỉ source/CPU trên SHA trên: chưa chứng minh run3 với API/VieNeu,
latency hoặc chất lượng A/B. Sau gộp vẫn cần plan/GO mới do policy/source đổi.
