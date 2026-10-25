# T6.5b — prompt hồ sơ sau cờ thử riêng

Mặc định tắt. Không API/adb/cài trong phát triển. Không thay model, token,
trần tiền, GO, key, STT hoặc giọng. Chọn hồ sơ không cấp phép gọi API.

- Cờ `files/a5/in/profile-prompt.json`, chỉ `{"profile_prompt":true}`, file
  thường0600/cùng UID/1link, parent không symlink, tối đa256byte. Thiếu/sai/
  false thì dùng đường Chung cũ. App không tự tạo/ghi cờ; lead đặt riêng theo
  slot máy, chưa có quyền đặt cờ từ task này. Xóa cờ có hiệu lực ở phiên kế.
- Ở mỗi Bắt đầu, chốt ID đã lưu trong KhoCaiDatAndroid. Không lưu thì Chung;
  ID lạ/lỗi đọc/asset lỗi khi bật không gửi yêu cầu, mã profile_unavailable.
  Không lấy radio chưa Lưu, không thay prompt/lịch sử giữa phiên; dừng rồi
  Bắt đầu kế mới áp dụng lựa chọn/cờ mới. Tạm dừng nghe/nhìn không là phiên mới.
- Cờ tắt không đọc prefs/asset mới. Cờ bật chọn Chung trả chính BrainProfile
  cũ, byte body giữ nguyên. STT cáp/Google và initialPrompt giữ Chung.
- preBuild sinh `profiles/system-prompts.json` bằng Python: đọc rb/decode
  UTF8, shared.strip()+hai LF+private.strip(), từng rawfile và merged≤2400byte.
  Không normalize newline/Unicode/NFC/NFD/BOM, Android không trim lần nữa.
  Asset chỉ system prompt/name/ID/bytes/SHA; không chứa initial_prompt.
- Build từ chối nếu Chung khác catalog Android cũ. Vector tại
  app/src/test/resources/caidat/prompt-pc-24739b6c.json ghim loader SHA,
  HEAD24739b6c, SHA6nguồn và4system byte/base64/SHA từ load_profiles PC thật.
  Python đối chiếu lại oracle hiện tại; JVM so byte và body cho4hồsơ.
- Copy bật dùng nguyên văn PO33f226d4 §6.6.5; copy tắt giữ nguyên §6.6 cũ.
  Settings đọc cờ khi onResume; dòng đã lưu không nhận là hồ sơ phiên hiện tại.

Kiểm từ archive sạch của commit (cần android+profiles+server/brain/profiles.py
cho oracle Python, không .git):

```bash
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= \
 ./gradlew --offline --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```

Tại root archive: dùng pytest cho android/tools/tests/test_sinh_prompt_ho_so.py
và test_sinh_danh_sach_ho_so.py. FakeShop chỉ loopback/fixture, không key thật.
UI/Prefs/filesystem/nhịp phiên/âm thoại trên A06 chưa đo; source/JVM không
chứng minh chất lượng hồ sơ hoặc quyền chạy thật.
