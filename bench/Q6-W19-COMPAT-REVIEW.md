# Review Q6 /stt — khởi tạo profile lười

2026-10-25T00:18:33+07:00. Pin **c64256173b16cbdb2eaa41112202089696785a8e**, cha **cf3e793d9e1d601cb650a0c51580766c896ecbd9**, detached QA riêng. **ĐẠT source/CPU, không blocker mới**, có thể gộp phạm vi này. Diff production đúng một dòng `_Phien.__init__`: `owner.default_profile` → `None`; còn lại là tài liệu.

`usb_stt.py:262–279`: trước hello hợp lệ, chưa tạo STT/VoiceSession và chưa nhận audio. Binary/lệnh profile/listen làm frame đầu bị close4400/hello, không feed hay ghi âm. Hello hợp lệ tạo VoiceSession rồi gọi **doi_ho_so(hello.get('profile')) đồng bộ trước ready và trước vòng nhận audio**. Vì vậy không có đường thật dùng profileNone để nhận dạng/ghi metadata. STTfactory lỗi, disconnect/timeout trước hello cũng không dùng profile; các nhánh này không đổi.

`doi_ho_so:319–322`: tên hợp lệ theo prompts được chọn; thiếu/null/sai kiểu/tên lạ về đúng **owner.default_profile**, không hardcode'chung'. Phép chọn và set_stt_prompt giữ nguyên. ProfileNone chỉ tồn tại trước giai đoạn hello, phù hợp fixture `_Phien(None,None).emit(rejected)` W19 không cần owner.

Hai nơi đọc thuộc tính: speech_start ghi record_context (sau feed của voice đã cấu hình), record_utterance dùng snapshot context cũ. Các event rejected/partial/final không đọc profile và không đổi wire/log. ACKrecording, opt-in, privacy/log_text, guard/recorder/startup, prompt/VAD/STT thực và chính sách L17 không đổi.

## Bằng chứng QA

**39 PASS /0,71s**, audit ghim CWD+HEAD, chặn socket/DNS/bind, key thật/mainledger/data; chỉ cho subprocessGit để lấy source cũ. `blocked_attempts=[]`. Không uvicorn/listener/GPU/model/key/API/adb; kho âm nếu dùng là tmp và audio số0/fixture, không âm owner.

- **13 ca QA so vi sai**: biên dịch lớp `_Phien` từ cha cf3e793d, cùng WS/STT/voice giả với candidate. Hello thiếu profile, ba tên hợp lệ và sai kiểu/tên lạ; audio640byte/profile/listen trước hello; đổi'tai-lieu' rồi sai tên về default; contextQ6 cho speech đầu. Fixture cố tình default='code' (khác'chung'), assert chọn prompt trước ready trước feed. Wire/thứ tự prompt/feed/commit/close và context profile sau hello bằng cha.
- **26 ca scoped hiện có**: `test_w19_diagnostics_review.py`, `test_usb_stt_fixed_review.py`, `test_cap_audio_session.py`. Bao gồm fixture W19 ownerNone từng lỗi, log chỉ mã/số và wire unchanged; route/khung/proto/nhịp fake; ACKopt-in/contextprofile/cleanup recorder giả. Đây không phải chạy bộ test_usb_stt có listener thật. Không lấy642test owner báo thành số QA.

Fixture mới `tests/fixtures/q6-compat-review/qa_profile_compat.py`. Lệnh: từ detachedc642561, env CUDA_VISIBLE_DEVICES= HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 QA_REVIEW_ROOT=<detached> QA_REVIEW_REV=c642561…; gọi `tests/fixtures/t540-semantic-review/qa_offline_audit.py` với pytest-q/-pno:cacheprovider/-c<detached>/pytest.ini và ba file scoped +fixtureQA.

Giới hạn: đây là kiểm đường gọi và giao thức với stubs, chưa đo nhận dạng/cáp/A06/GPU hay nội dung tiếng thật. Phần initNone không đổi đường hợp lệ so cha theo source và13ca vi sai; không dùng kết luận này để nghiệm thu WER hoặc mở ghi âm Q6. Lead00:13 đã mở băng/hết HOLDkey, nhưng review không tự cấp quyền API/run mới.
