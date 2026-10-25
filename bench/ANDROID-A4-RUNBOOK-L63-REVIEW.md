# Review runbook A4 theo L-63

**ĐẠT docs/source** trên `e00e467b25333b51f6b79c4b812c18c1d959648a` (la-android-a4-runbook-l63, nền main2fec5871). Diff đúng một file `docs/spec/android-a4-runbook.md`, ba dòng thay; DocSHA **ce5a3797e54bc848a4cc7fc48d764c557c3de2250592f5e8147ba47dc66b5c31**. Không blocker mới trong phần đổi. Không phải GO cài/chạy A4.

- L-63 có trong candidate; runbook ghi Q1 duyệt trần1.000đ nhưng vẫn cần lead cấp GO/slot A06 riêng, quỹ/headroom/key/ngày và chốt bản. Không biến owner đồng ý thành quyền chạy ngay.
- A4_APK ghim rõ artifact tại `/home/duckcy/work/live-assistant/.worktrees/la-android-cap-audio/android/app/build/outputs/apk/debug/app-debug.apk`. QA đọc file tại đường này: **23.504.273byte**, SHA256 **54a74b09baf7ff2dc549a9cab71593769f9811ec6a4f05831c0d3591fe735cad**, đúng binary đã QA ở lần3543d959.
- Cây `android/app` ở6033e62b, main2fec5871 và candidate đều **b9f9d96fc6c865b6ac8a2b0be0457706f17a1775**. Các tệp Gradle/wrapper cũng không đổi. So toàn android/ với6033 chỉ khác bốn tệp exporter dưới android/tools; không gọi toàn bộ Android tree là giống nhau.
- Lệnh SHA và install cùng dùng `"$A4_APK"`; không còn install từ app/build giả định có trong main. Step5 ghi riêng commit nguồn APK và main PC, đòi SHA khớp trước cài. Nếu build lại main, phải chuyển biến sang APK mới và ghim SHA/QA lại như step4; không dùng chứng nhận binary cũ cho binary khác.
- Runbook vẫn29dòng; QA kiểm **17đoạn shell bằng bash-n**, **5liên kết nội bộ** tồn tại ở đúng candidate. Chỉ phân tích cú pháp, không thực thi Gradle/install/usage/collect/compare hay câu lệnh trong runbook. Phần còn lại giữ nguyên so base; không đổi script/cổng/mạng hoặc điểm nghiệm thu.

Bằng chứng: `bench/results/a4-runbook-e00e467-review/check.json`, `shell-fragments.json`, `SHA256.json`. Không build/adb/API/key/GPU. `ĐẠT` ở đây là tài liệu khớp nguồn/artifact tại mốc kiểm; bước cài vẫn kiểm SHA lại theo runbook và phải có slot lead giao. Chờ plan Q7/Q8 của brain như việc chuẩn bị08:38, không tự mở lần chạy nào.
