# T6.5a — Cài đặt và chọn hồ sơ, lát giao diện offline

Nền main `54a9dda3`; câu chữ nguyên mục 6.6 của PO
`026031f4a0a6d0f0c404cdbda73a5c7c50918be0`, không sửa tài liệu PO.

Nút **Cài đặt** trên màn chính mở Activity không export. Tên/ID và mặc định
sinh từ `profiles/manifest.toml` của checkout bằng
`android/tools/sinh_danh_sach_ho_so.py` ở bước Gradle preBuild. Asset UI mới
`settings/profiles.json` chỉ metadata + SHA manifest, không system/initial
prompt. Mô tả tra ID theo PO; ID mới không tự có mô tả giả.

Chọn/Về mặc định chỉ thay bản nháp; **Lưu cài đặt** mới ghi ID hợp lệ vào
SharedPreferences riêng `cai-dat-v1/ho_so_mac_dinh`. Hiển thị bản đã lưu tách
với radio đang chọn. Thiếu bản lưu dùng default_profile; lỗi đọc/ID cũ mất
phải báo chưa xác nhận, không tự ghi đè hoặc báo đã lưu. Lỗi ghi giữ bản cũ.

Đường trả lời/STT vẫn dùng Chung như trước: lát này chưa đọc lựa chọn để đổi
prompt/runtime. Điểm nối để brain làm sau là ID mặc định trong prefs; không
thay catalog prompt cũ, cấu hình brain, ledger, GO, model, mạng hoặc quyền.
Trần chỉ xem từ BudgetLedger.DAY_CAP/HOUR_CAP; giọng giữ engine hiện tại,
chỉ hiện nhãn Google trên máy khi trạng thái giọng đã xác nhận sẵn sàng.

Xóa key dùng chung ở Cài đặt và màn key cũ: **Xóa key** chỉ mở hộp; **Xác nhận
xóa key** mới gọi KhoKey.xoa. Hủy/ra khỏi màn không giữ xác nhận dở. Kiểm lại
trạng thái thật ngay trước xóa; phiên đang chạy/chưa dừng chia sẻ/phát hoặc
đang thu tiền muộn thì chặn, không tự dừng phiên. Chỉ báo thành công khi
KhoKey.xoa trả true, cập nhật trạng thái key; không đọc/log/in key.

Kiểm offline trong bản trích từ Git (không adb/cài/API/GPU):

```bash
# Lead/QA trích đúng commit nhánh vào thư mục mới bằng git archive trước.
cd android
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= \
 ./gradlew --offline --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```

Test Python: từ gốc bản archive,
`/home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider android/tools/tests/test_sinh_danh_sach_ho_so.py`.
Kiểm artifact APK có asset UI từ manifest đúng SHA và các tên, không có prompt
trong asset mới. Chưa kiểm giao diện/SharedPreferences/Keystore trên thiết bị;
JVM/build không thay runtime A06. Cần lượt riêng của lead cho cài/kiểm thật.
