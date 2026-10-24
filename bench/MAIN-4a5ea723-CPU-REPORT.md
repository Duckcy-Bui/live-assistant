# Kiểm CPU cuối đêm — main 4a5ea723

**ĐẠT tám bộ CPU, không failure/error.** Pin `4a5ea723e4ad201fc3aebfadcb5fb5a4489681a8`, theo lead25/10 lúc03:50. Chạy tuần tự03:53:14–khoảng04:00:27+07:00 trên checkout sạch `/tmp/laqa-cpu-4a5ea723`; không chạy trên HEAD main đang tiếp tục có commit điều phối. Sau chạy, Git diff/status của checkout ghim đều rỗng.

Không adb/cài app, GET/POST/key thật, GPU hay Firefox/smoke. Chỉ testCPU, fixture và IPC cục bộ được phép. API/GPU mới vẫn cần GO riêng.

## Kết quả

| Bộ | Kết quả | Thời gian pytest/Node |
|---|---|---:|
| server/brain, not gpu | **716 PASS +3163 subtest** | 157,37s |
| server/app/tests, not gpu | **191 PASS**, gồm test_voice_that CPU | 69,37s |
| server/voice, not gpu | **634 PASS,1 skip,4 GPU deselect** | 136,36s |
| tests/, not gpu and not live_api | **800 PASS +81 subtest** | 35,83s |
| ops | **105 PASS +27 subtest** | 0,25s |
| android/tools | **93 PASS +22 subtest** | 0,74s |
| Node web unit | **193 PASS**,0fail/cancel/skip | 27,265s |
| Node bench + calibration DSP | **119 PASS**,0fail/cancel/skip | thời gian lệnh3,522s |

Tám lệnh đều exit0, không chạy lại bộ nào để lấy số xanh. Từng command/env/start/duration/exit/JUnit nằm trong `bench/results/main-cpu-4a5ea723/summary.json`; raw console giữ từng file tên suite.

Voice skip `test_stt.py::test_resolve_installed_model_offline`: lý do “máy này chưa có model trong models/” ở **checkout sạch này**; không suy model toàn máy đã mất. Bốn test GPU được deselect đúng yêu cầu. Không bật GPU để bù các ca đó.

Pin không có thư mục `tools/` độc lập trong Git tree, nên không có bộ root/tools riêng để báo PASS. Các test công cụ được collect trong `tests/`, `android/tools` và các module đã nêu; không bỏ thư mục test nguồn có thật. Không có JVM/build/R8 mới trong yêu cầu CPU này.

## Android và APK cho A4

`git diff 3543d959672c98add1c35e41b2d4db732ca52609 4a5ea723 -- android` rỗng. Cả hai revision có **android tree `72f0feed0a2582db8320f7a4c2936d1478c3cbf9`**: nguồn/build config/manifest/NSC trong android/ giống hệt.

APK đã build sạch từ3543d959 ở lần trước vẫn còn, QA đọc lại bytes xác nhận:

- SHA256 **54a74b09baf7ff2dc549a9cab71593769f9811ec6a4f05831c0d3591fe735cad**.
- **23.504.273byte**, đường dẫn `/home/duckcy/work/live-assistant/.worktrees/la-qa/.scratch/integration-3543d959-archive/android/app/build/outputs/apk/debug/app-debug.apk`.
- Vì cây Android không đổi và đúng binary SHA cũ, APK54a74b09 vẫn tương ứng nguồn Android ở pin4a5ea723 cho bài A4 sáng. **Không build lại hoặc cài**, không suy thành nghiệm thu thiết bị/âm thanh mới. Bằng chứng build/lint/310JVM trước đó ở `bench/MAIN-3543d959-INTEGRATION.md`, không tính lại như test vừa chạy.

## Cách cô lập và bằng chứng

Python dùng CUDA_VISIBLE_DEVICES rỗng, HF_HUB_OFFLINE=1, TRANSFORMERS_OFFLINE=1, PYTHONDONTWRITEBYTECODE=1, không cacheprovider. Parent audit chặn key/main data/runtime-data và kết nối ra ngoài, cho loopback/UNIX IPC; sáu bộ Python đều `blocked_attempts=[]`.

Cho phép resolve hostname của chính máy và kết nối tới IP giao diện của chính máy để test `/stt` xác nhận listener chỉ nhận loopback. Không chặn nhầm ca này như lần kiểm3543. Không rào cổng ephemeral của pytest. Audit chặn các lệnh adb thật biết trước; test công cụ dùng adb giả. Hook không tự truyền vào subprocess; không tuyên bố mọi subprocess được hook kiểm. Node là unit thông thường, không gộp nó vào số audit Python.

Runner và guard ở `tests/fixtures/main-cpu-4a5ea723/`. Không sửa source production, test nguồn hay main để qua kiểm. Metadata JUnit phân biệt parent testcase với tổng có subtest; số subtest lấy từ pytest và thuộc tính tests của XML. Sáu XML nguyên byte nén gzip trong kết quả; SHA cả raw/gzip ghi ở `junit-archives.json`; raw XML giữ riêng trong `.scratch/main-cpu-4a5ea723-xml/`. APK không commit lại.

`SHA256.json` ghim báo cáo, runner/guard, console, summary, JUnit gzip và Android metadata. Tiến trình runner/test đã exit; không còn tác vụ QA của lượt này. Không nhận xét trạng thái tiến trình của agent khác. Hết việc kiểm được giao, chờ lead; không tự chạy thêm benchmark hoặc gọi API.
