# Ghi âm bài thử cáp cục bộ — candidate, chờ owner Q6

Nền d442e210, việc lead23:19 ngày24/10. Main đóng băng theo lead23:20; chỉ code/test trên nhánh riêng, không bật runtime.

Hợp đồng trước code:

- [voice.cable_recording] enabled=false và owner_q6_approved=false mặc định. Chỉ lead cấu hình sau owner Q6 đồng ý; không suy GO từ việc gộp code.
- Chỉ /stt có hello record_test=true và profile.case_id thuộc W01..W30. Phiên A3 thường không có dấu hiệu nên không ghi. Android hiện chưa gửi hai trường này; frontend sở hữu điểm nối, không tự sửa trong nhánh voice.
- Mỗi câu chốt (có chữ hoặc rejected) lưu WAV PCM s16le mono16k của đoạn VAD đầy đủ. Metadata chỉ mã câu/hồ sơ/commit/STT source/chỉ số, không text, prompt hoặc token. Tên file ngẫu nhiên với thời điểm tạo, không chứa chữ. Giới hạn30file/phiên,120giây/câu; vượt giới hạn bỏ bản ghi, không cắt âm rồi giả là đầy đủ.
- Full VAD audio có thể dài hơn đầu vào STT tạm được dùng lại; lưu audio_ms của STT và số mẫu của WAV, không tuyên bố tái hiện byte đầu vào STT tạm chính xác.
- Thư mục700, file600, cùnguid, từ chối symlink/hardlink/loại file khác hoặc quyền lỏng. Tạo mới O_EXCL, không ghi đè file có sẵn. Không log đường dẫn/chữ/ngoại lệ tự do.
- Retention N nguyên1..7ngày (Q6 tối đa7), hạn theo thời điểm tạo trong tên file, không kéo dài bởi mtime. Dọn file thuộc recorder khi mở store và định kỳ khi server hoạt động, kể cả cờ ghi tắt nhưng thư mục cũ còn tồn tại; không tạo thư mục khi tắt. Khi PC/process không chạy, không có tác vụ xoá; lần mở sau dọn trước đọc. Không thêm service/timer hệ thống trong candidate này.
- Script replay mặc định chỉ kiểm/hiện mã và số, không model/GPU/mạng. Phân tích thật cần flag riêng xác nhậnQ6 và GO slotGPU củalead. Whisper local_files_only, không API; không lưu/in chữ nhận dạng. Sau mỗi câu phân tích thành công, xoá WAV/metadata ngay; câu lỗi/chưa phân tích giữ đến hạn để lead xử lý, không tự thử lại. Có cleanup-only không nạp model.

Test CPU dùng tmp_path/âm tổng hợp, có kiểm các nhánh tắt, chưaQ6, thiếu test marker/case_id, final/rejected, lỗi I/O không đổi STT/wire, quyền/symlink/hardlink, retention/cleanup, playback không model khi chưa flag và xoá sau phân tích. Không đọc kho âm thật/không GPU/API/A06.

Cập nhật điểm nối (lead23:22 đồng ý): `hello` thêm boolean `record_test:true`; mỗi lần `profile` trước nghe câu thêm `case_id:"W19"` tương ứng. Case/profile/hash được ghim ở speech_start, không lấy case mới sau awaitSTT. Mỗi case chỉ ghi một lần/connection; thiếu marker, case sai, chưaQ6, hoặc nghe đã tắt thì bỏ ghi. Mã chốt/gói phản hồi STT giữ nguyên.

Metadata giữ hash prompt/cấu hình STT (không giữ prompt), replay từ chối nếu manifest/cấu hình đổi. WAV lưu toàn đoạn VAD; replay toàn đoạn, không coi là byte-identical của bản STT tạm. Script tính WER trên bộ câu chuẩn công khai theo case_id, rejected tính chữ rỗng, chỉ xuất số/mã/từ kỹ thuật, không transcript. Inventory/cleanup không cần cổngGO GPU vì không nạp model; `--analyze --owner-q6-approved` chỉ chạy sau slot lead/Q6 thật.

Lệnh CPU (không chạy lại nếu mã chưa đổi): `CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider -m 'not gpu' server/voice/tests`.

Lệnh dùng sauQ6, trên thư mục lead chỉ định (hiện không chạy): `python -m server.voice.spike.cap_audio_replay --directory /home/duckcy/.local/share/live-assistant/cap-audio` chỉ kiểm kê; thêm `--cleanup-only` dọn quá hạn; thêm `--analyze --owner-q6-approved` phân tích trên GPU với slot mới củalead. Không có cờ giữâm sau thànhcông.

## ACK và điểm nối Android (23:30)

- `KenhCapWs.mo(recordTest=false)` gửi hello.record_test=true chỉ khi cờ riêng A2 được bật sauQ6; không áp A3/thuCapAndroid. Hello không có true thì server không gắn callback ghi âm.
- Khi hello.record_test=true, ready thêm boolean record_test: true khi hai cờserver đúng và AudioStore mở an toàn; false khi chưađượcphép/khohỏng. True chỉ là armed, chưa có WAV nào, vẫn đợi profile.case_id hợp lệ. App phải coi ACK thiếu/false là chưaghiâm; không tự đoán từ opt-in đãgửi.
- Khi khôngopt-in: ready không thêm trường mới. Final/rejected giữ nguyên wire; không ACK riêng từngfile, kết quả ghi có thể thất bại cục bộ với mãlog cap_recording_write_failed.
- case_id gửi cùng profile trước listen=true cho mỗi câu, không gắn vào message A3. Sai/thiếucase thì khôngghi, khônglàmlỗi STT. Case/profile/hash đượcghim speech_start để tin muộn khônglàmđổi mãW19 thànhW20.

## P2 review và sửa cancellation (2026-10-24T23:49:19+07:00)

Brain ca93981ffec018dfa0495d9bc17886e18effb596 chưaĐẠT de3defa9+906f1139 vì haiP2CPU: cancel lần2 làm mấtshield/drainthread; cancel startup/starthook bỏdọnrecorder/server. Sửa trongcommit mới (khôngamendpin cũ): helperawait_task_settled lặpshield qua mọi lần huỷ caller, chỉ trảcancel sau tasksettled; start đóng kếtquảstoremởmuộn; save/cleanup khôngthảlock/đóngFDsớm; close đượcbọcdrainresilient. Startup/stop dùngcleanupchung, huỷ/chờservertask rồifinallyđóngrecorder,kểcảcancel/constructorlỗi.

Thêm4regressionCPUEvent/fakeStore/fakeuvicorn: cancel3lầnkhiopen/save vàcancel2lầnkhiclose/startup; assertthreadresumedFDcònmở,close_before_thread_finished=false,opened=closed=1,khôngpendingservertask; constructorlỗivẫndọn. Probe startup gốc của brain chạylại nguyênhàm: recorderstart/close,server_task_pending=false. Hai probe thread gốc giữ release ở finally SAU awaittask; drainđúng sẽchờrelease, nên testregression chủđộngrelease khiđãxácnhận taskvẫnchờ để tránhdeadlockfixture; khôngchạymodel/GPU/socket/khoowner.

Giữ lưýđộtrễ: fsync trước final/rejected khi bật Q6 cộngI/Ovàowire; cờtắtcallbackNonegiữđườngcũ, chưađoI/Othiếtbị/độtrễgiọngthật. Mainfreeze c8f6bf2 theo lead23:48, khônggộp/chạyGPU/API.
