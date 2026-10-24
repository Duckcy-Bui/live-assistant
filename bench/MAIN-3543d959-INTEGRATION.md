# Kiểm tích hợp main 3543d959 trước A4

**ĐẠT phạm vi build/source và CPU**, với một lỗi do wrapper audit của QA đã kiểm riêng bên dưới; R8 giữ kết luận `DAT_TINH_CON_MU`. Không phải nghiệm thu A06, TLS thật, WER, độ đúng hoặc thời gian âm đầu A4. Không adb/API/GPU/Firefox.

Pin `3543d959672c98add1c35e41b2d4db732ca52609`, theo lead 25/10 00:28. Kiểm từ 00:30 đến 00:43 (+07), code sản phẩm không sửa. Bằng chứng và SHA ở [results/main-3543d959](results/main-3543d959/SHA256.json).

## Build sạch

`git archive 3543d959 android` vào thư mục mới, chỉ thêm `local.properties` trỏ SDK; JAVA_HOME `/home/duckcy/Android/jdk-21`. Chạy `./gradlew --no-daemon --offline clean assembleDebug testDebugUnitTest lintDebug`: BUILD SUCCESSFUL 39s; **310 test, 0 fail/error/skip**; lint **0 lỗi, 9 cảnh báo** (giữ danh sách trong JSON). Không sửa Gradle/manifest để build.

APK debug 23.504.273 byte, SHA256 **`54a74b09baf7ff2dc549a9cab71593769f9811ec6a4f05831c0d3591fe735cad`**.

APK giữ tại `/home/duckcy/work/live-assistant/.worktrees/la-qa/.scratch/integration-3543d959-archive/android/app/build/outputs/apk/debug/app-debug.apk`. Không commit binary. Archive SHA và android tree ghi trong `android-build.json`.

So APK đối chứng 997188ae529df90a45f6d383bb765831b74acdcb (SHA7d288a6d…): **binary manifest và compiled NSC giống hệt**; aapt2 permissions và NSC cũng bằng nhau. Tám `uses-permission` gồm bảy quyền Android cũ và một quyền signature tự sinh, không thêm quyền. Base HTTPS/system CA; cleartext chỉ 127.0.0.1; không user CA/debug-overrides. Git diff manifest/NSC/build config rỗng.

## CPU

Chạy tuần tự trên detached đúng pin, CUDA_VISIBLE_DEVICES rỗng, HF/Transformers offline, không cacheprovider; JUnit/log và lệnh đầy đủ trong `cpu-summary.json`. Không hạn chế cổng ephemeral của fixture.

| Bộ | Kết quả |
| --- | --- |
| server/brain, not gpu | 605 PASS + 582 subtest |
| server/app/tests, not gpu, gồm test_voice_that CPU | 191 PASS |
| server/voice, not gpu | 613 PASS, 1 skip, 4 GPU deselect; 1 lỗi audit QA |
| tests/, not gpu and not live_api | 800 PASS + 81 subtest |
| ops | 105 PASS + 27 subtest |
| android/tools | 93 PASS + 22 subtest |
| Node web unit | 193 PASS |
| Node bench + DSP | 119 PASS |

**Lỗi audit QA, không phải kết luận production fail:** `test_usb_stt.py::test_chi_nghe_127_0_0_1` cần resolve hostname máy để kiểm server không nhận kết nối LAN. Wrapper của QA chặn `getaddrinfo` trước assertion, nên lần đầu FAIL RuntimeError. Chạy lại đúng ca nguyên bản trên cùng detached pin bằng pytest thường (CUDA tắt), không wrapper: **1 PASS / 0,38s**. Không đổi test/production, không gọi API; không tuyên bố đã chạy lại toàn bộ voice xanh. Giữ nguyên log đỏ và log targeted.

Audit Python chặn key thật/main data/mạng ngoài, cho loopback/UNIX IPC. Các bộ còn lại blocked=[]; voice có một blocked getaddrinfo nói trên. Hook không tự truyền vào subprocess; không dùng nó để khẳng định mọi subprocess được audit. Ca voice targeted không có hook. Test dùng fixture/model giả, không mở Whisper/VieNeu thật.

## R8

Chạy `bash android/tools/r8-kiem-ke.sh <pin> <run-dir>` từ detached đúng pin, offline. Exit3 là mã kết luận **DAT_TINH_CON_MU** theo tool: 4.877 lớp, 1 DEX, **39 lời gọi mạng, 0 ngoài allowlist**, 0 network-library class, 0 reflection/native trong mã app; **31 callsite reflection/native thư viện chưa phân tích**. Dùng shrink với `-dontoptimize -dontobfuscate` để giữ nguồn caller. Đây là kiểm tĩnh, không chứng minh endpoint runtime hoặc loại được mọi đường reflection/native.

Release unsigned R8: 4.798.035 byte, SHA `16156996abd5332a479def8d0c91b92b0a8c4aab76d5b3e926c16187da5d92c0`. JSON raw giữ nguyên. Debug APK là artifact bàn giao; không cài điện thoại.

## Giới hạn và hàng đợi

Không còn tiến trình build/test QA của lần kiểm này. Không đọc key/ledger thật hoặc thay dữ liệu run. Hàng đợi tiếp là c1427d8 usage/headroom (voice đã báo P2 estimated→final ở1620720c, chưa kết luận đạt), rồi b75796c T5.70 giá/đường ra; các bản này chưa nằm trong pin tích hợp trên.
