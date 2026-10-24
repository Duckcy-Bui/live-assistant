# Review mã rejected bài thử cáp Android

la-voice/Codex, 2026-10-24T23:01:04+07:00.

**ĐẠT phần source/CPU/JVM**, không có góp ý cần sửa trong phạm vi commit `6f08bc8c1c17c07115b878c4fd8a8cecb21458ae`, nhánh `la-android-cap-lydo`, nền `a4a32632`. Không chạy thiết bị hoặc API.

Đã đọc toàn bộ diff 6 file và đường gọi: SuKienCap.BoQua → BaiDocCap.ghi → KetQuaCauThu.lyDo → A2 JSON ly_do → cap_wer. Android chỉ giữ sáu mã STT; rejected lạ/thiếu trở thành unknown, các loại khác null. Tool chỉ nhận allowlist; đầu vào không hợp lệ báo tên trường, không chép giá trị. File cũ thiếu/null vẫn null và đếm khong_ghi_nhan. Mọi rejected được chấm với hypothesis rỗng trên đủ 30 câu, không suy lý do W19 lịch sử. Gói rejected của server giữ nguyên type/turn/reason nên tương thích bản chẩn đoán server 74de9c65.

Bằng chứng reviewer tự chạy:

- `CUDA_VISIBLE_DEVICES= /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider android/tools/tests/test_cap_thu.py`: **14 passed in 0.16s**.
- `ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 GRADLE_USER_HOME=/home/duckcy/.gradle ./android/gradlew -p android --offline --no-daemon --max-workers=2 :app:testDebugUnitTest --tests 'vn.live.assistant.giong.BaiDocCapTest'`: BUILD SUCCESSFUL, 7s; số test lấy từ XML bên dưới.
- `git show --check` sạch; HEAD đúng commit, worktree sạch sau kiểm.
- SHA256 APK `3444605ad424090ca51fa5c416b4e9c9072057b90a6f4b7b28801606e5c97939` khớp frontend báo. Chưa chứng minh APK đã cài/chạy A06 hoặc micro/cáp/loa thật.

Suite toàn bộ 304 JVM và lint 0 lỗi/9 cảnh báo là frontend báo; reviewer chỉ chạy nhóm BaiDocCap và 14 Python ở trên. Không gọi các số frontend là kết quả tự chạy của reviewer.

XML BaiDocCap: tests=7, failures=0, errors=0, skipped=0.
