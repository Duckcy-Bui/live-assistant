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
- Tìm thêm (review la-brain 743c33b): DNS và đường mạng Android (`InetAddress`/`Inet4Address`/`Inet6Address`, `android.net.Network`, `SSLCertificateSocketFactory`, `bindProcessToNetwork`).
- **Chỗ mù của kiểm tĩnh** (reflection `Class.forName`/`Method.invoke`/`Constructor.newInstance`/`ClassLoader.loadClass`, native `System`/`Runtime.loadLibrary`/`load`, `Runtime.exec`/`ProcessBuilder`, `DexClassLoader`/`PathClassLoader`/`InMemoryDexClassLoader`):
  - trong mã app (`vn.live.assistant`) → không đạt;
  - trong thư viện → liệt kê ở `mu_tinh_thu_vien`, chưa phân tích.
- **Danh sách cho phép** (lớp gọi phải đúng lớp hoặc lớp con `$`, không nhận lớp chỉ trùng tiền tố như `ShopMessagesClientEvil`):
  - `ShopMessagesClient` gọi `URL`/`URLConnection`/`HttpURLConnection`, với chuỗi `https://api.shopaikey.com/v1/messages` và `127.0.0.1` (bước kiểm endpoint fixture lúc dựng client, không gọi tới);
  - `KetNoiWs` gọi `Socket`/`InetSocketAddress`, `InetAddress.getByAddress` (dựng loopback từ byte, không DNS), `isLoopbackAddress`, với chuỗi `127.0.0.1`.
- Chuỗi URL ngoài danh sách nằm trong lớp **không có lời gọi mạng** nào thì ghi `chi_chuoi` (thông tin, không tính lỗi).
- **Kết luận và mã thoát:**
  - `DAT` (0): không có gì ngoài danh sách và không còn chỗ mù.
  - `DAT_TINH_CON_MU` (3): không có gì ngoài danh sách, nhưng thư viện còn chỗ mù chưa phân tích.
  - `KHONG_DAT` (1): có mục ngoài danh sách, hoặc chỗ mù nằm trong mã app.
  - Lỗi (2): APK không có `classes*.dex`, hoặc `dexdump` không đọc ra lớp nào (không tự ĐẠT khi danh sách rỗng).
- Thư mục tạm nằm trong `android/build/` (gitignore). Gỡ worktree tạm không được thì giữ nguyên và in đường dẫn, không `rm -rf`.
- Test: `.venv/bin/python -m pytest -q android/tools/test_r8_kiem_ke.py` (dexdump giả + ZIP tổng hợp; 4 ca theo 3 P2 review).

## Kết quả `228bb39` (la-android-a3-cap)

**DAT_TINH_CON_MU.**
- 4.822 lớp, 39 chỗ gọi API mạng, **0 ngoài danh sách**.
- 0 chỗ reflection/native trong mã app; **31 chỗ trong thư viện** chưa phân tích: AndroidX lifecycle/savedstate/startup/emoji2/versionedparcelable/compose/tracing, Kotlin coroutines/internal, một `System.loadLibrary` của `androidx.graphics.path`.
- JSON: `results/r8-kiem-ke/r8-kiem-ke-228bb39.json` (sha256 `211490844049e6d1f303a1fa40b7ab35966eebe367f8204993a3924180df5b86`).
- APK release R8 chưa ký: 4.308.791 byte, sha256 `806a366b847f00b95c101d06b8281adadf3a588282ced7ba013258d756107d8f`.

Chi tiết:
- **`ShopMessagesClient`:**
  - `<init>` dựng `URL` và kiểm các thành phần của URL;
  - `openConnection$lambda` là chỗ duy nhất gọi `URL.openConnection`;
  - `pump` đặt header, `connect`, ghi body, đọc phản hồi;
  - `abort`/`detach` gọi `disconnect`.
- **`KetNoiWs`:**
  - `<clinit>` dựng `LOOPBACK` bằng `InetAddress.getByAddress(127.0.0.1)`;
  - `Companion.noiCong` tạo `Socket` và `connect(InetSocketAddress(LOOPBACK, port))`, kiểm loopback sau khi nối;
  - `docMai`/`dong` gọi `close`.
  - `noiCong` là hàm `internal` nhận cổng; ngoài test, chỉ `noi()` gọi nó, luôn với 8771.
- **Không còn trong DEX sau shrink:** `URL.openStream` của kotlin.io, `FastServiceLoader`, `DatagramSocketWrapper`, `TrafficStatsCompat`, `LinkifyCompat`/`WebView.findAddress` (các đường QA thấy trong DEX debug). Không có OkHttp, WebView, NIO, `DownloadManager`, không tra DNS.
- **5 chuỗi chỉ là thông điệp lỗi/tài liệu** trong lớp không gọi mạng: `issuetracker.google.com` ×2, `goo.gle/compose-feedback` ×2, `youtrack.jetbrains.com`.

**Lần chạy đầu** (chỉ `-dontobfuscate`, có tối ưu) cùng commit cho KHÔNG ĐẠT, nhưng chỉ vì R8 gộp/inline lớp. `KetNoiWs.noi` nằm trong `kotlin.text.CharsKt`, lambda `openConnection` của `ShopMessagesClient` nằm trong `MainActivityKt$$ExternalSyntheticLambda0`. Tập lời gọi giống hệt; chỉ không quy được tên lớp. Vì vậy bản kiểm kê dùng `-dontoptimize`.

## Giới hạn

- Kiểm tĩnh theo lớp/hàm gọi, **không theo dòng dữ liệu tới endpoint**: không chứng minh `ShopMessagesClient` chỉ nối `api.shopaikey.com`. Điều đó dựa vào kiểm URL lúc dựng client và review mã/test của la-brain.
- Reflection/native trong thư viện (31 chỗ ở 228bb39) chưa phân tích từng chỗ. Mã app không có chỗ nào.
- Cấu hình R8 ở đây chỉ để kiểm kê. Bản phát hành thật cần quy tắc giữ lớp và chữ ký riêng; khi có, chạy lại tool trên commit đó.
