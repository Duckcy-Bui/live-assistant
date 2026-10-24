# Review runbook A4 sáng — 8cb6eb1

**ĐẠT phạm vi docs/source**, không blocker mới; không phải GO/cài máy hoặc nghiệm thu A4. Pin `8cb6eb1a046495ac7d14906d15ba52211e3f4218`, từ mainbd07637d. Chỉ một file29dòng; SHA `56fbf70f3e8b62257d696f3f04bf245729314161c8bfa9746b61fa103263bf5a` khớp.

QA đọc runbook và đối chiếu parser/source trong detached cùng pin:

- GO `--cap-vnd 1000`, collect `--apply --serial --drain-clean`, compare `--expected-cap-vnd 1000 --max-requests 15` có trong `android/tools/a3_doi_soat.py:260–304`; mặc định A3 không bị dùng nhầm. Chỉ GO mới của lead, không overwrite; xác nhận transport/settlement, không suy drain từ reserved0.
- Đường xoá `files/go/a3-run.json` khớp CauHinhGo.TEP=`go/a3-run.json` trong filesDir. Chỉ sau drain và đúng buổi; giữ ledger/key/evidence/app. USB debugging/Auto Blocker được nhắc phục hồi cuối buổi.
- Before sau kiểm quỹ/cáp/hiệu chỉnh0đ và trước lượt model; sau drain/thu sổ mới GET after; cùng key/ngày/tỷ giá, HOLD việc trả tiền khác. Không tuyên bố snapshot bằng nhau là shop đã ghi đủ.
- Exporter cần SID/turn/request/attempt thật, SHA cuối hội thoại/rubric; plan không chữ; collector chỉ đúng PID/tag LA-A3, mơ hồ/restart BLOCKED. Tham số dòng20 khớp `a4_xuat_log.py:304–338`; không ghép đoán.
- Scorer gọi `-m bench.android_a4`, tham số dòng23 khớp `bench/android_a4.py:369–391`; cap1000/maxrequests15 theo rubric. Đáp án chấm nghĩa thủ công, không auto PASS. Callback không thay âm loa; thiếu calibration/binding/xác nhận thì timing UNASSESSED, full_a4_acceptance vẫn UNASSESSED.
- Thứ tự Bắt đầu trước Chọn ứng dụng; tắt overlay, nguồn một ứng dụng, ảnh mẫu/ảnh đen, snapshot/seq và pixel gate giữ ngưỡng đã chốt. Chi tiết bài/hiệu chỉnh dẫn sang docs liên quan; không giả đã đo.

QA kiểm4link đều tồn tại và cú pháp **13 đoạn lệnh thao tác được chọn** bằng `/bin/bash -n -c` (chỉ parse, không execute), đều đạt. Không lấy16 đoạn frontend báo thành số QA. Bằng chứng [results/a4-runbook-8cb6eb1/evidence.json](results/a4-runbook-8cb6eb1/evidence.json) giữ các đoạn đã parse, SHA và kết quả. Không chạy build/test thiết bị, adb, usage/API, key, GPU, Firefox hoặc worker; các lệnh trong runbook chưa được QA thực thi.

Runbook đủ để lead chuẩn bị, vẫn cần GO/slot/quỹ/pin APK cuối và các bằng chứng thật của buổi; review này không cấp chúng.
