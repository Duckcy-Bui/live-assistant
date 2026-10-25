# O0 Android — review chéo voice

**ĐẠT nguồn/archive/JVM trong phạm vi O0; không blocker mới.**

Candidate **8c91807ae5ea57477de4344abc48bcf319057fc7**, tiếp **f8cc0934598437636d6994a466f28380579369d0**, nền **fe76486e443fbd4a3daaf41e0f88304d2a0bcd88**. Rà toàn diff chín file từ nền, không chỉ tip. Review trên nhánh riêng `la-voice-review-observe-o0`; không sửa production brain/main.

## Contract nguồn

- `ObservePolicy` chỉ giữ giá trị bất biến: 12 xem / 6 bắt đầu nói / 24 xin khung trong 3.600.000 ms trượt, tối đa hai khung/nhóm. Nghỉ xem 60.000 ms và nói 180.000 ms. Mốc request kéo dài thời gian tính lượt xem; cooldown nói dùng kết thúc nếu có, giống PC. Hủy/lỗi/timeout không xóa quota; bắt đầu nói 0đ vẫn tính.
- Admission/begin cần cả master và phiên bật, mặc định false; frame/request/speech mặc định false. Finish cho phép khi đã tắt. Danh sách state được copy và bọc unmodifiable, từ chối ID trùng/khung mồ côi. Clock do caller cấp, tuổi `max(0,min(wall_delta,mono_delta))`; clock lùi/reboot giữ quota bảo thủ.
- `holdReason` chỉ so BigDecimal trong khoảng 0–20đ. **ALLOWED chưa giữ tiền và không phải quyền POST/GO.** Lõi không đọc/cập nhật ledger, request thật, cap ngày/giờ/run hoặc số unknown. Admission atomic cùng ledger vẫn là việc O2; không suy bằng chứng kiểm quỹ tiền từ snapshot quota.
- HMAC-SHA256 dùng key riêng ≥32 byte, copy key, đóng khung length big-endian từng thành phần domain/version, IMAGE/LABEL, hồ sơ, phạm vi nguồn, nội dung nguyên byte. Không normalize, không đọc key API/Keystore. Kho dedup riêng chỉ tag+mốc, TTL 60 phút; prune không nhận hoặc sửa quota/ledger. Dấu đã prune không sống lại khi clock lùi; dấu chưa chứng minh hết hạn được giữ bảo thủ. Persistence/lịch dọn Android và nguồn key thật chưa được nối ở O0.
- Chỉ hai file production mới, import thư viện JDK; không đổi manifest/quyền/dependency/config hoặc cờ đang dùng. Chưa nối UI/ảnh/capture/POST/TTS/model. Hai lớp clock/state thuần không đọc clock thật, file hoặc mạng.

## Reviewer chạy sau reboot

Archive `git archive` đúng candidate gồm android/profiles/server/brain/pytest.ini, SHA và chín file candidate được đọc lại trước/sau kiểm. Không dùng lại archive mất ở reboot16:57. Lưu lệnh/môi trường/load đầu-cuối trong bundle.

| Kiểm | Kết quả reviewer |
|---|---|
| Clean assembleDebug + JVM toàn bộ archive nguyên candidate | **632 PASS / 62 suite**, 0 failure/error/skip; trong đó core14 + snapshot174 |
| Rebuild exporter `--check` | **MATCH 174 snapshot + 10 HMAC**, SHA vector `8be570e88d7d729a416cf95f3be0bbcaee2acbe4c68b7f9e1095428973be70d4` |
| Python oracle/pins/biên, SQLite chỉ `:memory:` | **3 PASS / 0,15s**, audit `blocked_attempts=[]` |
| Probe JVM reviewer độc lập | **6 PASS**, 0 failure/error/skip; không tính vào632 của candidate |

Build khởi chạy load1m **3,6973 <4**, kết thúc **4,9580**; không tạo CPU hog. Load gate kiểm trước mỗi lượt Gradle, không tuyên bố load luôn dưới4 trong quá trình build. Lượt probe bắt đầu **3,7124 <4**, kết thúc **3,8311**. Python audit chỉ thuộc tiến trình pytest; Gradle có daemon cục bộ theo cơ chế công cụ, không phải listener sản phẩm.

APK build **4128385a351449d0153b02c3fa2e5be89edc87dc5fbc2f13d86b177c432f4638**, 23.966.651 byte, khớp SHA producer; kiểm ZIP không chứa `observe-policy-v1` của test. Không cài/adb. Artifact JVM/lệnh/log/SHA được lưu trong worktree, không phụ thuộc `/tmp` sau khi đóng bằng chứng.

Sáu probe reviewer dùng dữ liệu tổng hợp: ma trận hai cờ và rejected không mutate; quá quota phải đợi đủ slot và không phụ thuộc thứ tự; request kéo dài quota nhưng không hồi sinh nhóm đã hết hạn; nói/hủy 0đ và cooldown theo end; HMAC UTF-8/NUL/type/key; copy/TTL/prune dedup riêng quota. Chỉ thêm file reviewer vào `src/test` của archive **sau** khi chụp JUnit toàn bộ candidate, chạy focused riêng; chín file candidate giữ byte.

Không API/key/GPU/adb/A06/ảnh hay âm owner/CPU hog/main merge. Chưa kiểm Android runtime, nguồn nhạy cảm, đồng thời SQLite/ledger, callback TTS/POST hoặc nghiệm thu AO/OBS-A. Những phần này giữ ngoài kết luận O0, theo plan và GO riêng.

Bundle `observe-o0-voice/SHA256.json` **fb0d79f4411a265ded81834f327759951390489d53028b43fe1ccbf9399f5106**; 76 file đọc lại khớp. Raw gzip mtime0 có SHA trước nén trong `raw-bytes.json`; JUnit candidate/probe chụp riêng trước ghi đè.
