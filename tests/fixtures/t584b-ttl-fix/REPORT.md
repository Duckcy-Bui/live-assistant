# T5.84b — sửa P2 kiểm inhibitor trước TTL

Nguồn sau sửa: `e73f9ba7899bca815ac3e21066df7cabc012d12e` trên `la-test-app-waits`, gồm hai commit test-only `eae3b39756e9225e2e9f6282f55d7ccac5e06268` + `e73f9ba7899bca815ac3e21066df7cabc012d12e` sau ứng viên `79f94e4d11a7aabbc74cdce749f45ac7dbde57f1`. Cần lấy cả hai commit sửa. Nền và phạm vi cũ giữ nguyên; không merge main.

## Sửa và bảo toàn ý nghĩa

Tại `server/app/tests/test_inhibit.py:71`: sau detach, điều khiển `detached_mono` và clock riêng của Hub. Gọi GC trên loop server qua `run_coroutine_threadsafe`, kiểm trực tiếp:

- Tuổi 0,5 TTL: session vẫn còn/active và inhibitor vẫn giữ.
- Tuổi 1,5 TTL: session đã bị xoá và inhibitor đã nhả.

`patch.object(ws, "time", ...)` chỉ thay tham chiếu module time của Hub trong phạm vi test; không vá module time toàn cục, không đổi clock asyncio/Inhibitor. Giữ `session_ttl_s=1.0`, `health_poll_s=0.1`, các bước bật/dừng/bật lại và mở trang khi đã dừng. Không dùng sleep để đoán đã hết TTL. So với79f94e4d chỉ một file test trên đổi; không code sản phẩm/tiền/GO.

## Phản ví dụ QA

Chạy lại probe từ `8f83b77ca30909c7f82256359e0f3e20e6c68df0:tests/fixtures/t584b-review/qa_ttl_probe.py`, qua CPU audit của cùng commit. Chỉ đổi ROOT, đường output và revision của guard; giữ nguyên mutation, body, assertion. Có bản nguyên văn và SHA/diff adaptation trong bằng chứng.

Khi mutation gọi GC gốc rồi nhả inhibitor của phiên active detached: test trước542b9b45 FAIL; test sửa FAIL tại `GC trước TTL phải giữ inhibitor`, tuổi real ghi nhận 0,500020s < TTL1s. Probe kiểm cả hai đều bắt mutation đạt **1 PASS /3,23s, audit[]**. PASS của probe nghĩa là test đã từ chối hành vi hỏng; không phải mutation được cho qua. Không sửa production để cài mutation.

## Kiểm trên nguồn cuối

| Lượt | Kết quả | Thời gian pytest |
|---|---|---|
| Focused test_inhibit.py | 8 PASS, 0 fail/error/skip | 3,45s |
| Toàn server/app/tests + tests, thường1 | 991 PASS +81 subtest, 0 fail/error/skip | 103,31s |
| Toàn server/app/tests + tests, thường2 | 991 PASS +81 subtest, 0 fail/error/skip | 155,26s |
| Toàn server/app/tests + tests, tải CPU | 991 PASS +81 subtest, 0 fail/error/skip | 145,98s |

Cả ba lượt full ghim source e73f9ba7. JUnit counter1072 gồm81subtest; số testcase991, không cộng thành1072test độc lập. Hai worker CPU PID2203474/2203476 sẵn sàng trước pytest, cùng affinity10,11, ghi CPU139,56s/134,59s và48569/46849vòng; cả hai dừng/join exit0.

QA độc lập đã khép P2 tại `a02e50750f16bf7443a9a2d3fb044f90feef4338`, phụ lục `bench/T5.84b-79f94e4d-REVIEW.md`: 9unique focused qua hai batch7+2/audit[]; QA không chạy lại full và không nhận full trên79f94e4d thành bằng chứng của e73. Các lượt full trong bảng là frontend tự chạy trên e73. Không còn chờ QA cho P2 này.

Lệnh focused: `CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -c tests/pytest.ini --rootdir=. -q -p no:cacheprovider server/app/tests/test_inhibit.py`.
Lệnh toàn suite: cùng env, chạy `tests/tools/run_t584b.py <output-moi>` hai lần; lượt tải thêm `--cpu-load`.

Bằng chứng trong thư mục này, SHA tại `SHA256.json`. CPU audit chỉ gắn vào tiến trình probe QA, không kế thừa vào mọi subprocess và không phải sandbox hệ điều hành. Các lượt suite là test fixture offline; chưa có runtime/thiết bị/GO. Không API thật, key, GPU hay adb. QA đã khép P2 ở phạm vi source/CPU; không tự gộp.
