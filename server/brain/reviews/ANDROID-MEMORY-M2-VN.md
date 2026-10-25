# M2 VN — bổ sung theo PO 923e0ecf

Nhánh la-brain-android-memory-filter, sau 8d02a0ff. Chỉ bộ lọc thuần + vector/test/docs; chưa nối POST/UI/kho, không đổi model/STT/tiền/cờ.

Đủ V01–V16 và C01–C05 (30 biến thể), không dấu/NFD/chữ hoa/“của tôi”/nhãn và giá trị tách dòng. CCCD/CMND, STK, điện thoại có nhãn được chặn; OTP có nhãn không được lọt vì ngắn/dài hoặc viết bằng chữ. Bản bỏ dấu chỉ để phát hiện; khi khớp che cả nguồn, không tự gửi bản che. Nguồn an toàn giữ cách NFC/strip cũ. Thêm ba mã nội bộ IDENTITY/BANK_ACCOUNT/PHONE, chưa có UI hay wire mới.

Bằng chứng owner: 5 test mới trên mã cũ: 4 FAIL, 1 PASS (ca âm); lưu log đỏ. Bản cuối 13 Python PASS, v1 ORACLE_MATCH 65 giữ nguyên byte, v2 103 nguồn + 30 messages khớp Python/Kotlin; full JVM **399 PASS**, 0 fail/error/skip, assembleDebug offline 9 s. Trong đó 14 test M2. APK không chứa vector test, không cài máy. Evidence và SHA ở android-memory-m2-vn-evidence/manifest.json.

Không phải bằng chứng regex ICU/Android runtime hay bảo đảm phát hiện mọi bí mật. Có thể bỏ sót số không nhãn/viết cách điệu và chặn nhầm văn bản mô tả có nhãn/giá trị. canSend=true chỉ nghĩa không thấy mẫu đã định nghĩa. R2 bảo vệ UI, R4 quota và owner AM1–4 còn riêng; không tự mở lát mới.

Lệnh kiểm ở SUMMARY-FILTER.md. Không API/key thật/GPU/adb/model hoặc kho người dùng; không merge main.
