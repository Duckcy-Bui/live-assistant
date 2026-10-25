# M3 E-01 — câu rỗng gắn với lần đọc hiện tại

Theo PO `f27bc896` (`docs/spec/m3-copy-source-review.md`), sửa trên `la-android-memory-ui`: `923d68b7902c583810a67d512c0985e4463f75b0` + `0f3d205932965e59e3d0ad66a5dac12014b460e5`, sau M3 `912a823e`. Không đổi copy PO, controller M1, cờ, quyền/manifest, tiền/GO hoặc cơ chế bảo vệ cửa sổ.

`DocDanhSachGhiChu` phân biệt chưa đọc/đang đọc/thành công/lỗi, ràng buộc lần đọc + hồ sơ. Bắt đầu đọc bỏ kết quả cũ trước I/O; lỗi không để lại danh sách rỗng cũ; kết quả của lần đọc cũ/khác hồ sơ không ghi đè lần hiện tại. Activity chỉ vẽ “Chưa có ghi chú” từ thành công rỗng của trạng thái này và không bận. Khi thao tác mới bắt đầu cũng bỏ thông báo cũ. Thử lại/đổi hồ sơ dùng cùng đường đọc, không biến exception thành danh sách rỗng.

**Archive cuối đúng nguồn0f3d2059**, `/tmp/la-frontend-memory-e01-0f3d2059`, android+profiles/không.git, ba file sửa khớp byte: assembleDebug + testDebugUnitTest + lintDebug **SUCCESS55s**, 54task/53executed, **410 JVM/0fail-error-skip**, lint **0error/9warning**. Có **8 regression test mới**: ban đầu, rỗng cũ→retry chờ, →lỗi, →thành công rỗng, đổi hồ sơ, kết quả cũ cùng hồ sơ, lỗi đọc khác, thành công có note. Không kiểm render Compose/A06 bằng JVM.

APK `/tmp/la-frontend-memory-e01-0f3d2059/android/app/build/outputs/apk/debug/app-debug.apk`, 23868347byte, SHA256 **0892cab6ea76477568703031c31d0f0678a61297a516aefcfd3547ecc3121abc**. Đây thay APK M3 cũ b1b129a4 cho việc review E-01. TarSHA `0b27c1a41bde5971c2d5f75687552a6e765ed5fe62037f66c52b506f82977ab7`.

Lệnh từ archive/android:

```sh
ANDROID_HOME=/home/duckcy/Android/Sdk JAVA_HOME=/home/duckcy/Android/jdk-21 CUDA_VISIBLE_DEVICES= ./gradlew --offline --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest :app:lintDebug
```

validation.json + JUnit/lint/Gradle nén và SHA256SUMS ghim bằng chứng. Archive923d68b7 trước dòng xóa thông báo cũng410PASS/49s nhưng không dùng làm APK cuối. Cờ mặc định tắt; UI/recents/FS Android/A06 UNRUN, khôngAPI/key/adb/cài/GPU/CPUhog/mainmerge. Đây là fix/source/JVM/build để PO + QA rà lại, chưa tự kết luận PO/QA đã khép E-01.
