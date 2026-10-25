# Điều tra SQLite L63 — checkpoint

Theo lead ngày 25/10/2026: chỉ chẩn đoán, không sửa peer/ledger/timeout, không API/GPU/adb. Lần lỗi gốc ở pin `e9d6bc5e103b7e6ec70deeac17169bb8c76aa614`; main đối chiếu `2b5ace4bd850e7c01c76a87005b830038c9d7d5c`.

Đã hoàn tất 250 lần thực thi test vision nguyên nguồn: 50 pin cũ thường, 100 pin cũ dưới tải và 100 main dưới tải. Trace 6.000 kết nối/250 DB tạm riêng; không lỗi SQLite, không kết nối còn mở sau các ca. SQLite `_connect`, observe/memory accounting và file vision không đổi giữa hai pin; fixture SessionTests đã đổi chờ sự kiện nên không coi hai full suite hoàn toàn tương đương.

20 ca barrier giữ transaction reserve thật đang mở, hủy caller rồi đọc snapshot trên WAL đều PASS; callback giữ unknown đủ reserve hoặc final 0 của hedge chưa gửi. 6.000 snapshot đua writer ghi thật/đóng kết nối (3.000 không keeper + 3.000 có keeper control) không BUSY. Keeper chỉ là control, không đề xuất đổi runtime. Control nhân tạo EXCLUSIVE giữ kết nối tạo được SQLITE_BUSY/code5 sau5,004s và đọc lại PASS sau đóng; sản phẩm không đặt chế độ này, không dùng control làm lời giải thích lỗi gốc.

Lượt full main phụ: một lượt bị dừng do guard QA nhận nhầm `data` với dir_fd; lượt sửa guard chạm watchdog600s trước vision, chưa hoàn tất. Không dùng chúng làm verdict full suite/SQLite0. Hai timeout mới quan sát là money_pipeline qua helper final3s và observe provider1s; lead xác nhận thuộc lô frontend sửa, QA không đuổi tiếp. Raw và lỗi guard giữ nguyên.

**Đang chờ đúng một full pin e9d6bc5 có trace/tải theo lead; sau đó DỪNG.** Nếu không tái hiện, kết luận đợt điều tra là “không tái hiện, chưa xác định holder”. Chưa khép giả thuyết holder bằng suy đoán callback hủy; log cũ không có extended code/connection/thread của đúng lần khóa. 5s là timeout driver; log chỉ có cả task5,791s, không phải số đo riêng SELECT.

Probes ở `tests/fixtures/sqlite-lock-diagnosis/`, raw/bằng chứng ở `bench/results/sqlite-lock-diagnosis/` (sẽ đóng SHA/nén khi lượt cuối kết thúc). Checkpoint này chưa là báo cáo cuối.
