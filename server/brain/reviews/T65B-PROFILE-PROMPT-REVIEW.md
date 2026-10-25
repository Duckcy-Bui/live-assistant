# Review T6.5b — ĐẠT nguồn/CPU, chưa kiểm thiết bị

Pin `257526db447cdda434011720cfd1e525afdb534f`, nhánh frontend
`la-android-a5-profile-prompt`, nền `24739b6c`. Ngày 25/10/2026.
Không có lỗi chặn trong phạm vi review. Không sửa mã frontend, không gộp main,
không adb/cài/API/GPU, không đọc key hoặc kho riêng của owner.

## Kết quả chính

| Điểm kiểm | Bằng chứng tại pin |
|---|---|
| Byte prompt đúng PC | `android/tools/sinh_prompt_ho_so.py:16–44` đọc rb, decode UTF-8, Python strip hai đầu, ghép hai LF; giới hạn raw và merged. Đối chiếu loader thật và vector ghim nền24739b6c, không dùng vector Android v1/v2 cũ thay nguồn hiện tại. |
| Không normalize | Cùng file `:22–27`, `:32`, `:40–42`; `PromptHoSo.kt:23–31` lấy nguyên String, UTF-8 và kiểm SHA/size, không trim/NFC/NFD/newline conversion. Probe32 biến thể giữ CRLF bên trong, NFD, BOM; Python whitespace ngoài được strip như loader. |
| Chung giữ nguyên | Generator `:47–51` chặn drift khỏi catalog Android cũ. `PromptHoSo.kt:34`, `:41–45` kiểm byte và trả chính object Chung cũ. JVM kiểm body flag-off/flag-on Chung bằng nhau, không chỉ tên hồ sơ. Asset catalog cũ đóng vào APK giữ nguyên byte. |
| Giới hạn2400 | Python kiểm raw trước strip và tổng UTF-8; Android kiểm1..2400 + SHA. Probe chấp nhận đúng2400, chặn2401, raw quá2400 dù có whitespace, UTF-8 hỏng. |
| Mặc định tắt | `CoPromptHoSo.kt:15–37`: thiếu/sai/false/cấu trúc sai → false; file thường0600/cùng UID/1link/parent không symlink. Không có file bật cờ trong cây nguồn hoặc APK. `PromptHoSo.kt:42` cờ tắt không đọc prefs/asset mới. Không coi cờ là GO tiền. |
| Chốt đầu phiên | `NguonShop.kt:67–75` gọi layHoSo một lần, chốt object rồi xóa lịch sử đầu phiên; `:85–92` chụp profile cho lượt, `:109` dùng profile đó. `PhienChung.kt:139–143` đọc ID đã lưu, không radio chưa lưu. JVM đổi ID giữa hai lượt vẫn dùng profile cũ; phiên kế mới dùng profile mới, không mang history cũ. |
| Sai ID/asset | `PromptHoSo.kt:9`, `NguonShop.kt:69/:87`: không đoán profile; profile_unavailable trước chayNen/start/reserve/key. JVM kiểm không có body/key/cost event. Client được dựng ở đầu phiên nhưng chưa kết nối hay đọc key. |
| STT/tiền/GO/model/token | Không đổi tệp `brain/`, `giong/`, `CauHinhGo.kt`, `CauHinhTraLoi.kt`, Manifest. `PromptHoSo.kt:31` giữ initialPrompt Chung; `PhienChung` đường cáp vẫn profile Chung. `NguonShop.kt:101–111` giữ cổng RunBudget/TurnBudgetGate, H5.5/cap240 và history. Prompt khác có thể tăng input/giữ chỗ theo công thức cũ; không đổi giá hoặc chính sách tiền. |

Kích thước từ loader PC, vector, generator, parser JVM và asset APK đều khớp:

| Hồ sơ | UTF-8 byte | SHA256 |
|---|---:|---|
| Code | 2123 | 8961cbb5bc782645542e2a47546b3b2bb9ac65b7c8a2cb1e84764d5f91896918 |
| NestWidget | 2390 | c8e0a347aec3be1b9d08c885ad1a0bbfab4bb94dcbeab26b4121f1fc28694012 |
| Viết tài liệu | 2341 | 3b122ca5a7a1def78b8a04c94515a7ff62713a29599637d8f4d5c19fe41ce818 |
| Chung | 2047 | 6211d184b27314bb3693c6c0672caa8f8d2579a6bf76ad82cb9da6303f0f84c2 |

## Kiểm đã thực chạy

- Archive từ đúng commit: chỉ android/, profiles/, server/brain/profiles.py;
  không có .git, không dùng build output của frontend. Gradle `--offline
  --no-daemon --max-workers=2 clean :app:assembleDebug :app:testDebugUnitTest`:
  **BUILD SUCCESSFUL24s;333 JVM test,0 fail/error/skip**, kiểm từ XML.
- Hai file Python generator của candidate: **15 pass/0,22s**.
- Probe độc lập `t65b_prompt_review.py`: **4 pass/5,725s**, gồm32 biến thể
  Unicode/CRLF, biên raw/merged2400, kiểm git blob SHA loader/6 nguồn/vector,
  so phạm vi diff và không có cờ bật được đóng gói. Audit key/network của probe
  `[]`. JVM dùng các HTTP server giả loopback có sẵn; không nhận là0socket.
- Đọc ZIP APK: system-prompts.json đúng byte generated asset;4 prompt đúng
  base64 vector; catalog cũ không đổi; không chứa vector JVM hay file bật cờ.
  Manifest không đổi so nền. APK SHA256:
  `dabbe76fcabc907d36759cfbea379f168753d648cb7f8533d75d0dba79882934`.
- Lệnh Gradle đầu tiên gõ nhầm cwd repo không có gradlew, thoát127 trước build;
  không tính vào kết quả. Lần đúng cwd archive/android là số nêu trên.

Chứng cứ: `t65b-257526db/python-review.json`, `build-evidence.json`, danh sách
XML suite + SHA, log gzip, `manifest.json`. Chạy probe tại nhánh review bằng
venv chính với CUDA_VISIBLE_DEVICES rỗng/PYTHONDONTWRITEBYTECODE=1; không cần
model hoặc kết nối ngoài. Tệp production của candidate giữ nguyên.

## Giới hạn

Chưa kiểm Prefs/PosixFileAttributes/filesystem Android, thao tác Cài đặt,
vòng đời phiên trên A06; chưa chấm câu trả lời hoặc WER. JVM không chứng minh
cờ đã bật trên máy, không cấp GO, không nghiệm thu A5 hoặc chất lượng hồ sơ.
Default vẫn tắt; quyết định bật và chạy thật thuộc lead/owner.
