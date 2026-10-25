# Late-header: đồng bộ clock giả và chốt dọn fixture

Theo lead 10:00/10:02 ngày 25/10, nền `f603d768`. Chỉ sửa test; không sửa
engine, provider, ledger, chính sách header/chữ đầu/idle/drain hay tiền.

## Đường chờ đã tái hiện

`calls.append()` của HTTP giả chạy trước task `first_expired` là thứ tự hợp
lệ. Test thấy một request rồi `step(8.01)`; nếu timer chữ đầu mới bắt đầu
sau đó, `ManualTimers.sleep(8)` đăng ký hạn **16,01**, không phải 8. Test
`await task` không còn bước advance kế tiếp, nên có thể chờ mãi. Không có
sleep thật 30/90s trong đường này: đồng hồ giả chưa được đánh thức.

Probe Event trên nguồn cũ: now=8,01, task còn pending, deadlines
`[12, 30, 16.009999999999998]`. Hồi quy cùng kịch bản FAIL trên lớp fixture
cũ nạp từ `git show f603d768`, PASS trên bản sửa. Đây là một đường treo cụ
thể, **chưa xác nhận trùng lần faulthandler 180s của lead** (không có tên
test/stack coroutine ở lần đó).

## Sửa và kiểm

- `RequestTimers` báo timer chữ đầu đã đăng ký trước khi HTTP fixture công
  bố request. Không thay đổi clock/timer production hoặc ManualTimers chung.
- Ca idle chờ waiter đúng mốc 39 trước khi advance 39,01; bỏ giả định
  “30/50 lần sleep(0) là đủ”.
- 11 test async late-header và teardown có chốt wall-clock 10s. Đây là chốt
  báo FAIL của fixture, không gia hạn deadline nghiệp vụ.
- Teardown mở gate/EOF giả trước cancel/gather/drain; request đi vào mock
  muộn lúc cleanup cũng được trả EOF. Không nhảy clock +1000 để ép dọn.
- Hồi quy timeout giữ body test bị huỷ, engine pending rỗng, provider/client
  đóng, thư mục tạm được dọn. Các kiểm usage/unknown/header/idle cũ giữ nguyên.

Focused: **22 PASS + 6 subtests / 1,14s**. Lệnh:

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider server/brain/test_late_header_fixture.py server/brain/test_late_headers.py server/brain/test_drain_summary.py
```

## Dưới tải và giới hạn còn mở

Hai full trước sửa chạy song song: 729 PASS/3 skip/130,76s và 728 PASS/
1 FAIL/3 skip/130,35s. FAIL thứ hai là source pin đọc file Python tạm vừa
bị fixture tiến trình kia xoá trong cùng worktree; không phải late-header.

Full sau sửa, kèm pytest property tiền chạy song song: **729 PASS, 2 FAIL,
3 skip, 3163 subtests / 164,56s**. Tất cả late-header/hồi quy mới qua. Hai
FAIL frame-hint cũ ở `test_session.final` chờ 3s; log có callback pump chậm
4,720s. Giữ OPEN, không tăng timeout hay sửa frame-hint trong commit này.
Không gọi toàn suite dưới tải là xanh.

Companion hoàn tất bốn vòng (9 PASS + 2570 subtests mỗi vòng). Vòng ba
faulthandler 60s dump lúc đang tính SQL rồi vẫn xong ở 68,55s. Sau khi full
đã qua late-header, owner SIGINT vòng năm để dừng tạo tải; vòng bị ngắt và
các subtest lỗi dây chuyền không dùng làm verdict, không chạy vòng 6–8.
Mọi tiến trình test owned đã thoát. Không API/key/GPU/adb.

Raw log gzip, SHA, probe cũ và số đo: `late-header-fixture/evidence.json`.
`old-timer-probe.py` tự nạp fixture cũ từ git hash đầy đủ `f603d768…`,
không chạy kịch bản lịch sử trên barrier mới.
