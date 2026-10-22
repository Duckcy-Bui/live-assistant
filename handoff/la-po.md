# Bàn giao la-po

Cập nhật: 2026-10-22 23:04:40 +0700.

## Đang làm T5.22

- Viết docs/spec/g2-go-no-go.md khoảng một trang: cổng mời cho G2-01..05, phần đo trong buổi, thiếu gì thì hoãn; cổng mới ghi đề xuất cho lead chốt, không sửa acceptance. Thứ tự ngày mai: chủ dự án xem log shop → lead xác nhận nguyên nhân L-36/mở API → một lần chạy sạch G2-03 → đo v4+JPEG0,9 → kiểm đủ rồi mời.
- Chỉ docs, không API/server; commit mới phải cherry-pick riêng, không merge nhánh có prompt v4. Suspend adcc1a4 đã cherry-pick thành87aaec9.

## Câu chữ suspend đã duyệt — CHERRY-PICK DOCS RIÊNG

- **adcc1a465d3a91c4c948b7af0cbfe504e69e28c6**, chỉ `docs/spec/ui-copy.md`, mục 11. Duyệt nguyên văn: “Ngăn máy tự ngủ do không dùng; màn hình vẫn có thể tự khóa. Bấm Dừng phiên để bỏ chặn.”
- Hai hàng riêng cho `suspend` và `idle+suspend`; chỉ hiển thị giữ máy thức khi phiên bật và `keep_awake.active=true`, đúng mode từ máy chủ. Không thay chủ dự án chọn phương án chặn khóa hoặc tự đổi cấu hình.
- Đối chiếu source frontend02d1157/contract4.16, bảng/UTF-8/khoảng trắng/git show --check đạt. Chỉ ui-copy thay đổi; prompt v4 nguyên byte so23e4712, v4 chưa ởmain, worktree sạch. Không API/server/thiết bị/cấu hình,0đ.
- **Lead chỉ cherry-pick adcc1a4; KHÔNG merge cả la-po**, vì cha commit chứa v4 chưa được phép gộp. Đã báo frontend và lead qua Herdr; frontend trả lời xác nhận cả hai mode khớp code 02d1157, không cần sửa code. TASKS/status đã ghi.

## T4.38 đã chuẩn bị xong — CHƯA GỘP MAIN

- Commit **23e4712cc52115464a4dc2733a0807986f7cfb4b**, nhánh **la-po**, worktree **/home/duckcy/work/live-assistant/.worktrees/la-po**. Đã chuyển TASKS sang review, đã báo la-lead qua Herdr; đọc lại thấy thông điệp trong hàng đợi và ô nhập trống. Chủ dự án/lead yêu cầu **giữ riêng v4, chưa gộp main trước khi đo**.
- Bản nền **35af5ac**: đã lấy main chứa bản sửa T4.33 L-36. Không sửa config/server/runner. Phần riêng so main chỉ có system.md, code.md, nghien-cuu-nestwidget.md, viet-tai-lieu.md và docs/spec/t4.38-prompt-v4.md.
- Phần chung buộc tên dòng đi cùng giá trị/đơn vị, kiểm chữ số và dòng kề, chỉ đọc dòng được hỏi; mô tả màn hình nêu số/nhãn/trạng thái chính cho lượt so sau. Giữ chưa dữ liệu là chưa biết, không suy0.
- Code đọc đủ số test đạt/trượt rồi kết luận. NestWidget nói rõ chưa chạy thử nếu nguồn có; không chỉ nói chưa chắc, không suy chưa ai từ chưa dữ liệu. Viết tài liệu giữ cặp số–đơn vị–đối tượng và trước/sau, không đổi sang từ gần âm; tổng không là khoản cộng thêm.
- Giữ 1–3 câu, câu đầu có ích <=12 từ có dấu kết thúc, không câu đệm/list/Markdown/backtick, không hứa tự thao tác, bảo vệ bí mật/ảnh hiện tại/tạm dừng/bối cảnh hồ sơ. Không nhét số tiền/số test fixture cố định vào prompt.
- **Manifest và cả4 initial_prompt giữ nguyên**; NestWidget vẫn `NestWidget, Brand Context, Outfy, Shot.`. Chung.md không sửa, nhận v4 qua phần chung. Không áp dụng đề xuất thêm từ Whisper.

## Kiểm offline và kích thước

- Đã gọi loader thật server.brain.profiles.load_profiles chỉ đọc tệp, so phép ghép L-08 (strip chung + hai xuống dòng + strip riêng), byte/ID/initial_prompt/SHA. Chạy lại sau khi lấy code main; đủ4 hồ sơ, manifest nguyên byte, worktree sạch, commit v4 chưa ở main.
- Code **2062 byte**, NestWidget **2072**, Viết tài liệu **2119**, Chung **1885**; tất cả dưới **2400 byte UTF-8 cho prompt ghép**. SHA của cả4 nội dung ghép và lệnh tái kiểm ở docs/spec/t4.38-prompt-v4.md.
- Đã kiểm chỉ5 file riêng, lý do cho6 nhóm lỗi, link/bảng/UTF-8/khoảng trắng/fence/git diff/show --check. Không chạy API/model/server/STT/TTS/GPU/thiết bị; chi phí PO0đ.

## Bước tiếp theo

- La-lead review nội dung nhưng **CHƯA GỘP v4**. Khi la-lead mở API trở lại, lead/QA chạy máy chủ từ worktree la-po, xác nhận config trỏ đúng profiles ở đây, ghi commit/SHA prompt thực nạp. Giữ audio/ảnh/độ nén/history/model/cấu hình rõ để so v3/v4; có2 prelude L-33 và2 think tách riêng khi chấm20 ca thường.
- **L-36 HOLD mọi API, kể cả1request thử.** Không tự chạy bù hoặc thử một lượt. Chưa có bằng chứng v4 đạt hơn v3 hoặc cải thiện độ trễ/tiền; byte ít hơn không đồng nghĩa token/chi phí thấp hơn.
- T4.36+T4.32 commit2e83227 đã review/gộp a104d2c:14/20 qua hai cột hẹp,32/40ý; think2/2 riêng, G2-04 chưa đạt. T4.29 G2-02 còn1/20>D01 6918ms, G2-03 lệch93,33%FAIL; không có nghiệm thu chủ dự án.

```bash
cd /home/duckcy/work/live-assistant/.worktrees/la-po
git show --check --stat 23e4712
python3 - <<'PY2'
from pathlib import Path
from hashlib import sha256
from server.brain.profiles import load_profiles
for key, profile in load_profiles(Path('profiles')).profiles.items():
    raw = profile.system_prompt.encode('utf-8')
    assert len(raw) <= 2400
    print(key, len(raw), sha256(raw).hexdigest())
PY2
git status --short --branch
```
