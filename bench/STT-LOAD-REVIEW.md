# Review tải STT lệch 1 giây

2026-10-24T23:35:12+07:00. Pin **2f76c687b9cc73143f952fb338d50c4a6691802e**, harness **1fd711a1** blob **ff05ed776149e7f39b361525de364e1942f8f87f**; artifact khai nguồn26c82ea0. Scope spike/report, không sửa STT/config sản phẩm.

**Kết luận:** số liệu và giới hạn báo cáo ĐẠT kiểm lại offline; harness có **P2-CLEANUP cần sửa trước chạy tiếp**. Không coi review CPU là QA chạy GPU/kiểm sức khỏe hiện tại.

## P2-CLEANUP

`server/voice/spike/tai_stt_chung.py:134–164`: `s.close()` chỉ ở cuối đường thành công. Feed/commit lỗi hoặc task bị huỷ bỏ cleanup phiên. `:202–210` dùng gather mặc định, lỗi một nhánh không huỷ/chờ nhánh kia; `:252–256` bắt lỗi rồi tiếp tục scenario sau. Vì vậy lần tiếp có thể chồng phiên/STT cũ, làm sai phép so tải và giữ tài nguyên.

Probe phiên giả `tests/fixtures/voice-load-review/qa_load_cleanup_probe.py`: feed ném RuntimeError → **close_called=false** (mong đợi true). Probe peer giả: một nhánh lỗi → **peer_still_pending=true** (mong đợi false); QA tự huỷ/chờ hết task của chính probe, không còn task probe. Không model/GPU/socket. Cần finally đóng phiên và khi lỗi/cancel thì huỷ/chờ mọi peer trước bước sau. Đã báo voice/lead ngay khi tái hiện. Hai probe là bằng chứng lỗi, không ghi là hai test PASS.

## Số liệu đã kiểm

Tính lại trực tiếp raw JSON: **72/72 câu có utterance**, cả hai arm không timeout/voice_error/loi_harness. SHA raw khớp summary: unlocked9e6f80bcf1d828ea2c891ad9474fa98664631f4567d51a9c3733cd18ac97ad40; shared76ff1b5652fc6ba8252f1ad3abff38730c68f4078504b267364c74034d7d042c. Mọi ô n/p50/p90/đếm của summary bằng kết quả tính lại, dùng sort/floor(q*n) đúng hàm harness, không trung bình phân vị các lần. JSON review giữ bảng đầy đủ. Không đọc log ngoài repo hay chạy lại GPU.

Lệch1s: Enter PC p50/p90 unlocked20/84 ms, shared28/90 ms; điện thoại0/14 và0/12 ms; baseline PC32/104 và14/107. Mỗi ô chỉ12 câu từ bốn câu tổng hợp lặp ba lần. +6ms p90 không chứng minh ảnh hưởng hay nguyên nhân treo. P2 cleanup không tự làm sai artifact hiện tại vì không có đường lỗi được ghi ở các scenario này.

QA chạy `CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 .../.venv/bin/python -m pytest -q -p no:cacheprovider server/voice/tests/test_tai_stt_chung.py` ở detached pin: **3 PASS /6,34s**. Đây chỉ mock + VAD CPU, không mượn số12/72 của owner thành test GPU QA.

## Giới hạn đo

`het_tieng` là cuối frame10ms vượt ngưỡng −40dB của fixture, không âm loa thật. Enter→utterance và preview không phải độ trễ trả lời hay nói chen. Wrapper transcribe nằm trong shared lock nên thời gian wrapper không gồm chờ khoá; báo cáo đã ghi rõ, dùng end-to-end Enter/preview để so. Không nvidia-smi liên tục nên không có VRAM peak hay GPU p50/p90; không VieNeu đồng thời/giọng owner/đường cáp WS thật. Không tái hiện timeout không chứng minh shared_lock chữa lỗi. Cờ mặc định không được tự đổi.

## Phụ lục 2026-10-24T23:37:41+07:00: khép P2 trên eb5248154e0da62cb200130be6ad3641b729749a

Đọc diff2f76c68→eb524815: mot_phien đóng trong finally; kich_ban giữ Task, finally huỷ/chờ các peer; chay dừng sau harness/voiceerror, trả exit1, không mở scenario tiếp. Không đổi model/config/đồng hồ hay raw72. Probe QA NGUYÊN BẢN trên pin mới: **close_called=true; peer_still_pending=false**, cleanup probe hoàn tất. Scoped unit tại detachedfix: **6 PASS/6,32s** (gồm3cũ+3hồi quy), khôngGPU/modelthật/API. Hai JSON raw giữ nguyên SHA so với2f76c68 (kiểm Git byte).

**Kết luận cập nhật: ĐẠT gộp phạm vi spike/report2f76c68 + fixeb524815; P2-CLEANUP khép source/CPU**. Không suy finally Python bảo đảm dừng mọi nativeCUDA: harness đã fail-stop để không mở đo tiếp khi lỗi. Không cấp quyền chạy lại GPU; báo cáo lịch sử72câu và các giới hạn vẫn giữ.
