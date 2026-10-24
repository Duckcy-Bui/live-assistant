# Review exporter log A4

2026-10-24T23:33:10+07:00. Pin **4c693cdd1a12b814cab8eaf2dd1094ed6e7cfcc8**, checkout detached riêng `.scratch/a4-export-4c693cd`. Kết luận **ĐẠT phạm vi offline**, không blocker mới. Chỉ bốn file tool/docs/test; không sửa app, bench chấm hay contract. Không cài/adb thật/API/GET/GPU.

- `a4_xuat_log.py:87–125,198–208`: plan chỉ mã + pin + boolean thủ công; ledger cùng run, request ID duy nhất; SID/lượt lấy hậu tố request, không lấy thứ tự ca. `164–195,220–234`: lọc PID/tag/mức I, bắt start/frame/moc trùng, thiếu start/sai TID/khoảng thời gian mâu thuẫn. Đã đối chiếu các dòng phát thực trong `DieuPhien.ghiMoc/batDauLuot`, `NguonShop.hoi`, `BangChungKhung.moTa`, `SoKhungAndroid.moTa` tại pin.
- `238–261`: pixel giữ số của chính request; thiếu ảnh/ca → null, thiếu số vẫn thiếu; không tự nâng setup. SHA timing tính từ bytes mapping cuối. Callback/turn-final đúng đồng hồ A06; thiếu moc/callback là null, không zero; method/uncertainty null, alignment/useful false. Không tự tạo âm vật lý hoặc calibrated_callback.
- `57–84,282–336`: input thường/0600/owner/nlink1/O_NOFOLLOW, giới hạn dung lượng, JSON duplicate/nonfinite bị chặn; bundle mới 0700 và ba file 0600/O_EXCL, không đè. Lỗi CLI chỉ mã cố định, log trạng thái/chữ ngoài allowlist không xuất lại.
- `264–279`: collector chỉ khi `--collect` + serial rõ; pidof đúng package trước/sau, logcat chỉ PID + LA-A3:I; không đọc dữ liệu app khác/key/raw disk. Unit chạy shell với adb giả và kiểm chính xác argv. Đây chưa phải bằng chứng collector A06 thật.

QA chạy lại 5 file bằng `CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 .../.venv/bin/python -m pytest -q -p no:cacheprovider`: **100 PASS + 4 subtest, 0,32 s**. Lần đầu chỉ exporter + test_android_a4: 79 + 4 subtest, 0,29 s; không cộng hai lần thành số ca mới. Python SHA **35087ae788d8589e7b9cd87b57b106766cfa37d92be4a4fb5f17cdb631a77ae6** khớp bàn giao.

Giới hạn: pin APK/plan/hội thoại/rubric và hai xác nhận thủ công phải do operator cung cấp đúng buổi; exporter không xác minh nghĩa, không tự biết clock/tiếng loa. Phải giữ source.json + SHA cùng bundle; sửa mapping sau xuất làm timing cũ không hợp lệ. App đổi PID/restart thì xuất bundle riêng; log mơ hồ giữ BLOCKED. Nghiệm thu nội dung/âm thật/tiền A4 vẫn chưa được suy từ 100 test giả.
