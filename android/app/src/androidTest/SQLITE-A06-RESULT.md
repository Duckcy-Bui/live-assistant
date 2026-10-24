# A3 SQLite — kết quả A06 24/10/2026

**ĐẠT trên A06 cho phạm vi SQLite được giao:** 5/5 instrumentation test,
seed và verify đều đạt; verify chạy ở PID khác. Không thay source sau review
để chạy: `ff99743bd297ad92ad9dffcc111071022315b9af`, nền `1e7be6b`.
GO lead 10:26 theo L-59. Máy SM-A066B, Android 16, API 36.

## Giờ và trả máy

Nhận slot theo tin lead **10:26 +07**, đọc thông số thiết bị và build sạch
trên máy tính. Chạy các bước cài/kiểm/gỡ từ **2026-10-24T10:28:04.958355+07:00** tới
**2026-10-24T10:28:18.159297+07:00**; cài app bắt đầu **10:28:05**, cài test **10:28:11**,
suite **10:28:13**, seed **10:28:15**, verify **10:28:16**.

Đã `adb uninstall vn.live.assistant.test` → `Success`; kiểm lại không còn
package test. App `vn.live.assistant` vẫn có package path, **không uninstall,
clear-data hoặc xóa dữ liệu app**. Trả slot **10:28:18 +07**, đã báo lead/QA/
frontend; không dùng máy thêm để viết báo cáo này. Fixture restart tổng hợp
còn trong cache riêng theo token, không đọc kho tiền thật.

## Build và APK

`--offline clean assembleDebug assembleDebugAndroidTest`: **BUILD SUCCESSFUL
39s**, 63 task. Không chạy lại unit suite (frontend đã báo 203/0 trên nguồn).

| APK | SHA256 |
|---|---|
| app-debug.apk | `6861c94fa8080f6626f838e50eb4b95dd8f93fb0cf68f9f03402a89e1dbd997c` |
| app-debug-androidTest.apk | `ccc3973735a61321105e14a7cec17225ca18d7aa321cf277edd6b74d3fd1bdb5` |

SHA test khớp bản brain/ frontend build trước. Aapt permissions trước cài:
app giữ 6 quyền như nền, test không thêm quyền; cả hai không INTERNET. Cài
cả hai bằng `install -r`, không đổi thiết lập hệ thống hoặc quyền ngoài app.

## Kết quả đã quan sát

- Admission hai helper cùng DB: hai yêu cầu 3.000đ cùng bắt đầu, một nhận,
  một bị chặn, tổng 3.000đ; transaction Android giữ trần ngày 5.000đ.
- INSERT rồi ném lỗi: rollback không còn row.
- Settle lặp estimated/final không cộng hai lần; final mâu thuẫn bị từ chối;
  reserved/bucket gốc giữ; markUnknown muộn không thay final.
- Unknown đủ 5.000đ qua đóng/mở helper, chặn khoản trả tiền tiếp, vẫn cho
  0đ qua và chặn ID trùng.
- Qua ngày theo clock fixture, cap giờ 7.000đ vẫn tính khoản trước nửa đêm.

Raw suite: `failures=0`, `tests=5`, `OK (5 tests)`. Instrumentation code `-1`
là Activity.RESULT_OK; không dùng riêng exit code adb để kết luận.

Seed: PID **31488**. Verify: PID **31522**, tự kiểm khác PID seed. Ba row
reserved 20đ, unknown 30đ, final 7,125đ (reserved gốc 40đ), bucket và trạng
thái tồn tại sau tiến trình trước kết thúc sạch; tổng **57,125đ**. Đây là
**tiền giả trong DB fixture**, không API/chi phí shop. Cả hai `OK (1 test)`.

## Giới hạn

Chứng minh adapter Android dùng SQLite thật và mở lại sổ sau tiến trình kết
thúc sạch trên thiết bị này. Chưa kiểm kill giữa transaction, mất điện,
reboot điện thoại, hỏng DB hoặc timestamp roundtrip đầy đủ. Không phải GO
LLM/TTS/key/Keystore; không đọc key, không mạng, không thay guard sản phẩm.

## Bằng chứng

Raw log và `device-result.json`: [results/20261024-SQLITE](results/20261024-SQLITE/).
`SHA256.json` ghim toàn bộ tệp bằng chứng còn lại. JSON ghi argv, giờ thực,
return code và SHA log từng bước. [SQLITE-LEDGER.md](SQLITE-LEDGER.md) mô tả
fixture/runner; `SQLITE-BUILD.json` là mốc build-only trước khi cấp lượt, nên
trạng thái UNRUN trong artifact cũ được giữ nguyên.
