# Kiểm kê đường mạng trong DEX sau R8 (bản release)

la-frontend, 24/10/2026, theo lead 11:21 (điều kiện mạng 10:42, dạng (B) trước bản phát hành và A4). Chạy offline: không cài, không adb, không mạng.

## Cách chạy

```bash
TMPDIR=<thư mục tạm> android/tools/r8-kiem-ke.sh <commit> <thư mục kết quả>
```

- Script dựng worktree tách tại `<commit>`. Chỉ trong bản tách, bật `isMinifyEnabled` cho release với `proguard-android-optimize.txt`, kèm `-dontobfuscate -dontoptimize`.
  - R8 vẫn **shrink**: bỏ mọi mã không ai gọi tới.
  - Không đổi tên, không gộp hay inline lớp, nên mỗi lời gọi quy được về đúng lớp/hàm gốc.
- Build `--offline assembleRelease` (chưa ký, bỏ `lintVitalAnalyzeRelease`), rồi chạy `r8_kiem_ke.py`.
- `r8_kiem_ke.py` chạy `dexdump -d` trên mọi `classes*.dex` và liệt kê:
  - mọi lời gọi `invoke-*` tới API mạng: `java.net.URL`, `URLConnection`/`HttpURLConnection`/`HttpsURLConnection`, `Socket`/`ServerSocket`/`DatagramSocket`/`MulticastSocket`, `InetSocketAddress`, kênh NIO, `SocketFactory`/`SSLSocket*`, `WebView`, OkHttp (`okhttp3`, `com.android.okhttp`), Cronet/`android.net.http`, `DownloadManager`, `java.net.http`;
  - mọi chuỗi hằng dạng URL `http(s)://` hoặc IPv4.
- **Danh sách cho phép:**
  - `ShopMessagesClient` gọi `URL`/`URLConnection`/`HttpURLConnection`, với chuỗi `https://api.shopaikey.com/v1/messages` và `127.0.0.1` (bước kiểm endpoint fixture lúc dựng client, không gọi tới);
  - `KetNoiWs` gọi `Socket`/`InetSocketAddress` với chuỗi `127.0.0.1`.
- Chuỗi URL ngoài danh sách nằm trong lớp **không có lời gọi mạng** nào thì ghi `chi_chuoi` (thông tin, không tính lỗi).
- Mã thoát: 0 khi ĐẠT, 1 khi có mục ngoài danh sách.

## Kết quả `228bb39` (la-android-a3-cap)

**ĐẠT.** 37 chỗ gọi API mạng, 0 ngoài danh sách. JSON: `results/r8-kiem-ke/r8-kiem-ke-228bb39.json` (sha256 `a81259ba6b7403fc963c02dc0e75318908f686d99ffe1349fc66c53b14e8edfc`). APK release R8 chưa ký: 4.308.791 byte, sha256 `806a366b847f00b95c101d06b8281adadf3a588282ced7ba013258d756107d8f`.

- **`ShopMessagesClient`:**
  - `<init>` dựng `URL` và kiểm các thành phần của URL;
  - `openConnection$lambda` là chỗ duy nhất gọi `URL.openConnection`;
  - `pump` đặt header, `connect`, ghi body, đọc phản hồi;
  - `abort`/`detach` gọi `disconnect`.
- **`KetNoiWs`:**
  - `Companion.noiCong` tạo `Socket` và `connect(InetSocketAddress(LOOPBACK = "127.0.0.1", port))`, kiểm loopback sau khi nối;
  - `docMai`/`dong` gọi `close`.
  - `noiCong` là hàm `internal` nhận cổng; ngoài test, chỉ `noi()` gọi nó, luôn với cổng 8771.
- **Không còn trong DEX sau shrink:** `URL.openStream` của kotlin.io, `FastServiceLoader`, `DatagramSocketWrapper`, `TrafficStatsCompat`, `LinkifyCompat`/`WebView.findAddress` (các đường QA thấy trong DEX debug). Không có OkHttp, WebView, NIO, `DownloadManager`.
- **5 chuỗi chỉ là thông điệp lỗi/tài liệu** trong lớp không gọi mạng: `issuetracker.google.com` ×2 (Compose layout), `goo.gle/compose-feedback` ×2 (Compose runtime), `youtrack.jetbrains.com` (kotlin.jvm.internal).

**Lần chạy đầu** (chỉ `-dontobfuscate`, có tối ưu) cùng commit cho KHÔNG ĐẠT, nhưng chỉ vì R8 gộp/inline lớp. `KetNoiWs.noi` nằm trong `kotlin.text.CharsKt`, lambda `openConnection` của `ShopMessagesClient` nằm trong `MainActivityKt$$ExternalSyntheticLambda0`. Tập lời gọi giống hệt; chỉ không quy được tên lớp. Vì vậy bản kiểm kê dùng `-dontoptimize`.

## Giới hạn

- Kiểm tĩnh: lời gọi qua reflection hoặc native thì không thấy được. Mã app không dùng reflection tới API mạng; APK không có thư viện native của bên thứ ba.
- Cấu hình R8 ở đây chỉ để kiểm kê. Bản phát hành thật cần quy tắc giữ lớp và chữ ký riêng; khi có, chạy lại tool trên commit đó.
