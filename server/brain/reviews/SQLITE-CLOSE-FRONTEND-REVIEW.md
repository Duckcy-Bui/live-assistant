# Review SQLite closing voice — ĐẠT source/CPU

Làm thay cho la-brain. Candidate `4745fda9ef4f346118be7803cab8bfb9b7e1919a`, nền `62d1e604`; cherry-pick sạch lên main `0d42ef3ec1176c7d9492eeed4019d8f28fc604e3` ở privatebranch `la-review-sqlite-close` thành `d1438795`. Probe reviewer `7392add9`; bốn file target khớp byte candidate. Không sửa source peer, không main merge.

Không có góp ý cần sửa trong phạm vi giao:

- `t540_guards.py:25`, `t570_entrypoint.py:57`: chỉ thêm import và wrapper closing, URI vẫn `resolve().as_uri() + '?mode=ro', uri=True`. Own AST tháo đúng wrapper/import rồi so toàn module với nền: logic còn lại giữ nguyên. Reserved vẫn đếm mọi ngày, remaining lấy số tiền ngày hiện tại; không đổi GO/giá/CLI/tiền.
- Hai truy vấn chỉ đọc, không cần commit DML. Kết nối đóng khi trả về, lỗi truy vấn đầu/cuối, day callback lỗi và trước khi đổi số tiền lỗi; lỗi gốc vẫn truyền. Test peer kiểm close đúng một lần và kết nối thực sự không dùng lại được; thiếu DB readonly không tạo tệp, URI có #/? được escape.
- `test_observe_budget.py:152`: `with closing(connect(...)) as conn, conn` giữ context transaction bên trong; commit/rollback diễn ra trước close. Assertion ngân sách legacy còn nguyên, thêm assertion connection đã đóng. Own probe thực thi đúng AST with này, thay body bằng DML fixture thành công/lỗi: commit giữ 1 dòng, rollback giữ 0, cả hai đều đóng. Không thay fixture sản phẩm.
- Own probe trên SQLite thật cố UPDATE từ callback của cả hai reader đều bị `readonly`, tiền fixture không đổi và connection đã đóng. Toàn bộ DB trong tmp_path.

## Kết quả reviewer

| Lượt | Kết quả | Thời gian | Audit |
|---|---|---|---|
| Focused peer lifetime + observe budget + own probe | 28 PASS (12 + 11 + 5) | 2,21s | [] |
| Brain suite thường | 799 PASS + 3194 subtest; 4 SKIP sẵn có, 0 lỗi | 132,67s | [] |

Bốn skip là lịch tích hợp opt-in, không thêm skip. JUnit3997 gồm cả3194subtest và4skip, không gọi3997test độc lập. Chạy bằng guard CPU `sqlite_close_voice_cpu.py`, CUDA_VISIBLE_DEVICES rỗng, HF/Transformers offline; không PYTHONPATH workaround. Lệnh full từ root worktree:

```sh
CUDA_VISIBLE_DEVICES= HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1 VOICE_SQLITE_REVISION=$(git rev-parse HEAD) /home/duckcy/work/live-assistant/.venv/bin/python server/brain/reviews/sqlite_close_voice_cpu.py -q -p no:cacheprovider -o faulthandler_timeout=120 server/brain -m 'not gpu' --junitxml=/tmp/la-frontend-sqlite-brain.xml
```

Không thêm CPU hog hoặc chạy lượt có tải chủ động. Uptime gần đầu14:39:06:3,90/5,33/5,31; cuối14:41:46:5,44/5,71/5,46 (máy dùng chung). Quy tắc mới load1phút<4/chỉ1agent/hai mốc áp dụng cho lượt có tải, lượt này chỉ thường theo giao việc.

Bằng chứng stdout/JUnit nén, summary/pins/SHA tại `server/brain/reviews/sqlite-close-frontend/`. Guard audit tiến trình pytest chặn đường key/dữ liệu chính và remote I/O; không kế thừa đầy đủ vào subprocess, không thay sandbox hệ điều hành. Không key/API/GPU/adb hoặc run thật. Kết luận dành cho nguồn và CPU SQLite tạm, không tuyên bố nghiệm thu lượt trả tiền/thiết bị. Lead lấy candidate riêng, chỉ pick probe/report reviewer (không lấy lại candidate từ nhánh review).
