# Chặn collect basetemp và runtime-data

Theo lead 23:10/23:15/23:17 ngày 23/10/2026. Chỉ thay cấu hình collect và thêm
test hồi quy; không xóa hoặc duyệt nội dung runtime-data cũ.

Trước sửa, `pytest tests` tự chọn tests/pytest.ini, còn các lệnh `pytest
server/app`, `server/voice`, `server/brain` không có configfile. Vì vậy sửa riêng
tests/pytest.ini không thể loại vòng symlink trong runtime-data của brain.

- tests/pytest.ini thêm `.*` và `runtime-data`, giữ mọi mục cũ.
- pytest.ini ở gốc giữ nguyên tập norecursedirs mặc định của pytest và thêm
  `runtime-data`. Không thêm markers/asyncio mode/addopts khác cho server.
- Test mới dùng project giả: hơn 2.000 thư mục basetemp, module bẫy và symlink
  vòng trong runtime-data/hidden basetemp. Hai CLI tự chọn config, không ép -c;
  mỗi lệnh chỉ collect đúng một test, không vào bẫy. Unit **1 pass/0,460s**.
  Không dựng bẫy trong thư mục dữ liệu cũ của team.

## Kiểm đủ bốn bộ CPU

Main ghim **28b12aa94caa0d4742f1d124730f459e42e4cbc5**, checkout detached riêng,
áp đúng ba file config/test của QA. Không sửa hoặc merge main. Mỗi suite chạy
riêng để không tranh CPU cho các ca timing; không đếm lần chạy cũ vào lượt này.

| Bộ | Config thực tế | Thu/chọn | Kết quả cuối | Thời gian pytest |
|---|---|---:|---|---:|
| server/app/tests | pytest.ini gốc | 173/173 | **173 pass**; bỏ đúng test_voice_that.py | 63,31s |
| server/voice/tests | pytest.ini gốc | 482/478 | **477 pass, 1 skip**, 4 GPU deselected | 103,47s |
| server/brain | pytest.ini gốc | 505/505 | **505 pass +449 subtest** | 36,73s |
| tests | tests/pytest.ini | 755/755 | **755 pass +77 subtest** | 37,14s |

App khớp mốc 173; voice giữ đủ 478 ca CPU được chọn (một skip có sẵn vì chưa có
model Piper trong cache máy); tests tăng từ754 lên755 do test hồi quy mới.
Brain ở main này gồm T5.70 và ledger đã gộp, không so nhầm với 407 ca của nhánh
ledger riêng. Không thêm --ignore=runtime-data để lấy số: ini đã loại dữ liệu,
không loại file test nguồn. Markers và cấu hình asyncio trước/sau được so bằng
pytest Config, giữ nguyên; asyncio_mode không đăng ký trong môi trường kiểm này.

Lệnh CPU dùng venv chung, CUDA_VISIBLE_DEVICES rỗng/HF offline, `-p
no:cacheprovider`; app ignore đúng giọng thật, voice chỉ `-m 'not gpu'`.
Basetemp/TMPDIR riêng trong vùng QA; riêng tests đặt basetemp trong checkout
để thỏa guard đường dẫn của các runner. Test app dùng cổng loopback ephemeral,
test voice có worker **giả CPU** và Unix socket; không rào dải cổng pytest.
Guard chặn hai key thật, DNS/HTTP ngoài máy; cho loopback TCP và AF_UNIX cục bộ.
Không API trả tiền, GPU, A06/adb hay phát âm ra thiết bị.

## Các lượt lỗi harness được giữ lại

Pin đầu1583243 được thay bằng pin sau ghép ledger trước khi kết luận. Lượt voice
đầu có 13 lỗi vì guard QA cũ từ chối AF_UNIX, không phải ini/product. Đã sửa
guard và chạy lại toàn bộ voice. Lượt tests đầu trên pin mới có 23 lỗi vì QA
đặt basetemp ngoài project cô lập khiến guard sản phẩm từ chối, cùng một ca
tích hợp timeout; giữ nguyên guard sản phẩm, đặt lại basetemp rồi chạy lại toàn
bộ tests, 755 pass. Không sửa test sản phẩm hoặc lọc thêm ca để đạt kết quả.

Raw logs của cả lượt lỗi và lượt cuối giữ tại `.scratch/ini-evidence*`; không
commit raw log. [Evidence](results/PYTEST-COLLECTION-CHECK-evidence.json) ghim
SHA config/test/log, số suite và config thực tế. Không suy CPU PASS thành
nghiệm thu runtime; các ca GPU/giọng thật vẫn chưa chạy trong kiểm này.
