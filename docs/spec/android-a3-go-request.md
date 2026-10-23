# Xin duyệt: nối thật A3 Android (model ShopAIKey trên Galaxy A06)

**la-frontend, 24/10/2026, theo lead 00:09.** Gửi chủ dự án duyệt sáng nay. Đây là **đề nghị**, chưa phải GO. Chưa có code nào trong đề nghị này được viết. Sau khi chủ dự án duyệt, lead mới giao việc và cấp GO riêng cho lượt có trả tiền (L-43).

Nguồn: [android-a3-a4.md](android-a3-a4.md) (phạm vi A3, trần, đối soát), [android-ui-copy.md](android-ui-copy.md) mục 4 và 6.2, client stream của la-brain `0f0a948` (`brain/STREAM.md`, `brain/README.md`), L-43/L-47/L-50/L-51/L-52/L-58/L-59.

## Hiện trạng

- **APK A3 (`la-android-a3-ui` `abba1e4`) chưa nối model:**
  - nghe bằng bộ nhận dạng Google trên máy, đọc bằng giọng Google offline;
  - chia sẻ một app, khung nổi;
  - câu trả lời là **mẫu có sẵn**;
  - **không có quyền INTERNET**, không key.
- **Client stream của la-brain (`0f0a948`):** đã có giữ chỗ / chốt tiền, đọc nốt usage, trần ngày/giờ và 107 test JVM. Chưa chạy HTTP thật trên Android, chưa có Keystore, kho SQLite chưa chạy thật trên máy.
- **Vì sao cần duyệt:** muốn trợ lý trả lời thật, app cần bốn thay đổi bên dưới. Cả bốn đều chạm tới quyền, key hoặc tiền.

## Bốn thay đổi xin duyệt

### 1. Thêm quyền INTERNET, chỉ để gọi ShopAIKey

- **Thêm:** `android.permission.INTERNET` trong manifest. Không thêm quyền mạng khác (không `ACCESS_NETWORK_STATE`, không thư viện quảng cáo hay thống kê).
- **Giới hạn bằng code:** Android không có cách cấp INTERNET cho riêng một tên miền. App chỉ có **một** địa chỉ gọi ra: `https://api.shopaikey.com/v1/messages`. Client brain đã chặn sẵn:
  - không proxy;
  - không chuyển hướng;
  - không có tham số hay thông tin đăng nhập trong URL;
  - bản test chỉ được gọi `127.0.0.1`.
- **Thêm `network_security_config`:** cấm HTTP không mã hoá cho mọi tên miền.
- **Kiểm trước khi cài:**
  - `aapt2 dump permissions` chỉ thêm đúng INTERNET;
  - `grep` mã nguồn chỉ có một URL ngoài;
  - không có dependency runtime mới.
- **Không đổi:** nhận dạng và giọng đọc vẫn chạy trong máy (dịch vụ Google), app không gửi âm thanh đi. **Gửi ShopAIKey chỉ có:** chữ câu hỏi đã chốt, khung hình mới nhất của app đang chia sẻ (JPEG, chỉ trong RAM) và tối đa 8 lượt hỏi–đáp trước. Câu riêng tư đổi sang bản A3 đã nối model (android-ui-copy mục 4); bỏ chú thích "Bản thử A3".

### 2. Màn nhập key một lần, lưu bằng Android Keystore

- **Màn "Key dịch vụ trả lời":** chỉ mở khi chưa có key hoặc khi người dùng chọn nhập lại.
  - Ô nhập dạng mật khẩu, tắt gợi ý bàn phím và tự điền.
  - Màn đặt `FLAG_SECURE`: không chụp màn hình được, không hiện trong danh sách app gần đây.
  - Nút "Lưu" kiểm dạng key ngay trong máy (độ dài, ký tự in được), **không** gọi mạng để thử.
- **Cách đưa key vào:** chủ dự án gõ hoặc dán key của Live Assistant (L-43/L-49).
  - **Không** đẩy key qua adb, tệp trên `/sdcard`, tin nhắn hay chat.
  - Nếu dán từ bộ nhớ tạm thì xoá bộ nhớ tạm ngay sau đó, vì Android 13+ có hiện xem trước.
- **Lưu trữ:**
  - Khoá AES-GCM sinh trong **Android Keystore**, không xuất ra được.
  - Key đã mã hoá nằm trong `noBackupFilesDir` của app.
  - `allowBackup="false"` (đã có), thêm `dataExtractionRules` loại mọi dữ liệu khỏi sao lưu và chuyển máy. Đây cũng là cảnh báo lint hiện còn.
- **Phiên bản key:** app lưu một nhãn do chủ dự án đặt (ví dụ `lak-1`) để lead ghi vào GO. Không lưu hay hiện bất kỳ phần nào của key, kể cả 4 ký tự cuối hoặc mã băm.
- **Không log:**
  - key chỉ được đọc ở luồng gửi, sau khi đã giữ chỗ tiền (client brain đã làm vậy);
  - không có trong logcat (`LA-A3` chỉ ghi số), không có trong exception, trace hay báo cáo.
- **Xoá key:** nút "Xoá key" xoá bản mã hoá và khoá Keystore. Gỡ app cũng xoá hết.

### 3. Trần tiền trên máy và kiểm usage shop

- **Trần trên máy, luôn bật, không tắt được trong app:**
  - **5.000đ/ngày** theo giờ Việt Nam (Asia/Bangkok);
  - **7.000đ trong một giờ trượt**, độc lập (lead 22:55).
  - Giữ chỗ trước mỗi yêu cầu. Tính mọi lần gửi, kể cả bản bị bỏ. Đọc nốt usage rồi mới chốt (L-36/L-52). Thiếu usage thì giữ "chưa xác định" ở đủ số đã giữ chỗ, không chốt 0đ (L-51).
  - Khoản 0đ vẫn qua sổ (L-47).
- **Lead chốt giữ 5.000đ/ngày + 7.000đ/giờ (00:11).** Lưu ý: 7.000đ lớn hơn trần ngày, nên trong một ngày trần ngày luôn chặn trước. Trần giờ chỉ có tác dụng quanh nửa đêm, khi ngày mới vừa mở lại.
- **Sổ tiền bền:** dùng kho SQLite của brain trong vùng app.
  - **Điều kiện trước GO:** QA chạy kiểm trên máy (instrumentation) phần mở lại sổ sau khi app bị tắt. Khoản đã giữ chỗ hoặc chưa xác định phải còn nguyên.
- **App phải sống đủ lâu để đọc nốt usage:**
  - Sau **Dừng phiên**, dịch vụ nền của phiên giữ app chạy tới khi client brain `shutdown()` xong (tối đa 90 s đọc nốt).
  - Thông báo trong lúc đó ghi trạng thái đang dừng.
  - Không dùng "buộc dừng" app để kết thúc.
- **Lead kiểm usage shop:**
  - một lần usage-before sát buổi và một lần usage-after khi mọi yêu cầu đã chốt (android-a3-a4 mục 7);
  - trần cả team **20.000đ/ngày** tính chung với máy tính;
  - sổ Android và sổ máy tính **không tự đồng bộ**: trong cửa sổ chạy Android, máy tính HOLD mọi lượt trả tiền trên cùng key (mỗi lúc một lần chạy, L-43).
- **Lỗi tiền hiện cho người dùng** theo android-ui-copy mục 6.2 (đang NHÁP, chờ bảng mã đóng của brain). "Không phát sinh tiền" chỉ hiện khi brain xác nhận chưa gửi và đã chốt 0đ.

### 4. Lượt thử A3: 5 lượt, trần 300đ

Theo android-a3-a4 mục 3.

| Mục | Đề nghị |
|---|---|
| Số lượt | 5 lượt hỏi thường trong một phiên, chủ dự án nói |
| Trần lần chạy | **300đ** (`--max-run-vnd 300` tương đương trên máy). Đây là đề xuất, lead tính lại cận giữ chỗ theo giá trước GO. |
| Model | `claude-haiku-5-5`, thinking tắt, hồ sơ Chung. **`max_tokens` 160 trên Android, lead chốt 00:11.** Máy tính hiện dùng 240 (T4.103); brain đổi mặc định Android trong commit riêng, vector Python vẫn truyền 240 tường minh. |
| Nguồn hình | Một app thử của team (không có dữ liệu riêng), chủ dự án tự chọn trong hộp Android |
| Dừng ngay khi | Số đã dùng + giữ chỗ không còn đủ cho lượt mới; lỗi quyền, ảnh, nhận dạng hoặc usage. Không tự thử lại, không chạy bù. |
| Ghi lại | Hash APK, nhãn phiên bản key, GO ref; mọi yêu cầu (ID, lượt, có ảnh hay không, tuổi khung, tiền, trạng thái); usage-before/after; sổ Android trước/sau |
| Không tính | Lượt mồi làm nóng (không có), số TTS/callback như độ trễ câu trả lời thật |

**Cổng trước lượt thử** (android-a3-a4 mục 2):

- nghe micro trực tiếp ra một câu không rỗng;
- app chia sẻ có hình mới;
- giọng offline đọc được;
- test giả cho quyền, trạng thái và ngân sách đã đạt.

Lượt máy sáng nay bằng APK `abba1e4` (chưa có mạng) lấy các bằng chứng này trước.

## Việc phải làm sau khi duyệt (chưa bắt đầu)

| Ai | Việc |
|---|---|
| la-frontend | Manifest INTERNET + `network_security_config` + `dataExtractionRules`; màn key + kho Keystore. Nối client brain vào phiên: mỗi phiên một client, `stopDelivery` theo Hủy/Dừng phiên, lỗi trả lời tách khỏi lỗi giọng đọc, luôn post về luồng chính; giữ dịch vụ phiên tới khi `shutdown()` xong. Pick la-voice `6adae6b` (đọc chữ theo dòng). |
| la-brain | Bảng mã đóng + `StartRejected` + `SendPhase` (not_sent / body_started kèm trạng thái giữ chỗ) + `empty_response`; chốt 0đ khi lỗi trước khi ghi body (đang sửa). Lý do trần (ngày / giờ / quỹ GO) hiện là UNKNOWN vì cổng ngân sách chưa tách; chưa tách thì UI dùng câu quỹ chung. `max_tokens` 160 mặc định Android. Kho SQLite chạy thật trên Android, nối đọc key từ Keystore qua `keyProvider`. |
| la-qa | Kiểm instrumentation sổ tiền trên A06; kiểm vector; công cụ đọc sổ Android cho đối soát. |
| la-po | Bỏ NHÁP mục 6.2 khi có bảng mã; câu màn key; câu riêng tư A3 có model. |
| la-lead | Review, cấp GO (ref, trần, slot máy), usage-before/after, HOLD máy tính trong cửa sổ chạy. |

## Câu hỏi cho chủ dự án

1. Đồng ý thêm quyền INTERNET, chỉ gọi `api.shopaikey.com`, kèm các giới hạn ở mục 1?
2. Đồng ý tự nhập key Live Assistant một lần trên điện thoại (gõ hoặc dán), lưu bằng Keystore, không qua adb?
3. Đồng ý trần trên máy 5.000đ/ngày + 7.000đ/giờ trượt (lead đã chốt giữ), cùng việc lead kiểm usage shop trước và sau?
4. Đồng ý lượt thử A3: 5 lượt, trần 300đ, Haiku 5.5 với `max_tokens` 160, sau khi lượt máy sáng qua cổng?

**Chỉ tài liệu, 0đ:** khi soạn không dùng A06/adb, không build, không gọi API hay xem usage.
