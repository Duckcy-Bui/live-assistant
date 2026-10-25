# Review chéo PC pin/nhiệt — ĐẠT nguồn/offline

Candidate voice `502eeae358a80d80cba2ee6c56030b8a4e54f85a` + report `725f9d0a`, nền63b4908b; reviewer nhánh `la-review-pin-report` từ main `1902b2d0594e7418b3f2f8507f20bdf41b864efb`, pick sạch thành7f247b30/6fd5eed4. Ba file code/test/guide PC khớp byte candidate, không sửa production peer.

Không thấy blocker theo contract PC đã ghi:

- Legacy đúng bốn khóa: không suy mốc từ filename/mtime hoặc số dòng×60s; duration/rate/gap null. V2 đúng7khóa/schema_version2; bool/float/âm/overflow/clock thiếu/JSON lỗi/trùng/khóa lạ được đánh dấu, không âm thầm nối qua dòng lỗi. Field lỗi phục hồi null+issue như guide, không nhận thành số0.
- Duration chỉ elapsed cuối−đầu; tối thiểu2mẫu, delta>0 và không lùi/trùng/nhảy quá cutoff90s. Không sắp lại/bù mẫu/ghép file. Wall lùi không sửa elapsed. Rate cần level đủ, mọi plugged0, không level tăng; đơn vị điểm phần trăm/giờ, không %tương đối hoặc công suất.
- Nhiệt/10, p90 nearest-rank, thermal chỉ thống kê số mẫu/các giá trị có thật; thiếu giữ null. Malformed row chiếm vị trí, lỗi chỉ code/dòng/field allowlist. SHA ghim bytes đọc, không in path/raw lỗi. File đọc thường <=1MiB, symlink/FIFO/parent symlink bị chặn; output mới0600 không ghi đè. Source không có adb/mạng/thu thiết bị.
- Lưu ý contract: wall sai/null có issue và has_issues/exit2, nhưng nếu elapsed vẫn dùng được thì duration/rate theo elapsed có thể còn số; sensor nhiệt lỗi cũng không làm mất phép tính pin độc lập. Đây là phục hồi theo field đã ghi trong guide, **không phải nhận cả dòng/file v2 là hợp lệ** hoặc nghiệm thu phiên. Consumer vẫn phải xem has_issues/reasons, không chỉ nhìn con số hay exit0. Clock elapsed lỗi luôn chặn duration/rate. Không dùng quy tắc PC phục hồi field này thay `MauPin.docJson` strict trong app.

## Tự kiểm reviewer

| Lượt | Kết quả |
|---|---|
| Toàn android/tools trên main1902 + candidate | **207PASS +124subtest**,0failure/error/skip,1,52s |
| Probe riêng | **9PASS**,0failure/error/skip |

Main reviewer mới hơn nền producer nên số toàn tools khác194+22 trong report725; không trộn số hai nền. JUnit tools331 gồm124subtest, không gọi331test độc lập. Probe mới `frontend_pin_report_probe.py`: đọc trực tiếp fixture Kotlin serializer ghim ở725 (120s/60pph/walllùi), chặn os.stat+mọi cờ mở ghi trong đường analyze để chứng minh không lấy mtime/không sửa input; đổi filename/mtime vẫn report như cũ; clock elapsed null/bool/float/âm/overflow đều không tạo rate; cutoff90000/90001; fieldwalllỗi luôn cóissue. Không tự chạy lại JVM/serializer trong lượt review này; nguồn/provenance fixture Kotlin đã do producer ghim.

Lệnh từ root privateworktree, CUDA_VISIBLE_DEVICES rỗng/PYTHONDONTWRITEBYTECODE1:

```sh
/home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider android/tools --junitxml=/tmp/la-frontend-pin-report-tools.xml
/home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider android/tools/reviews/frontend_pin_report_probe.py --junitxml=/tmp/la-frontend-pin-report-own.xml
```

Raw stdout/JUnit nén, sourceSHA/pins/SHA256SUMS tại `frontend-pin-report/`. Không audit-hook toàn tiến trình trong lượt này; fixture hiện hành dùng fake adb/CLI, source reader chỉ input PC tạm/được ghim. Không API/key/adb thật/GPU/CPUhog/thiết bị/dữ liệu owner/merge main. ĐẠT logic CPU theo contract, **không chứng minh đủ30phút hoặc %pin/nhiệt A06**. Lead chỉ lấy commit review/probe này, candidate/report voice lấy riêng.
