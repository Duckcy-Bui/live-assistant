# Bàn giao la-po

Cập nhật: 2026-10-22 19:06:20 +0700.

## Đang làm và tiến độ

- T1.5 đã được la-lead review đạt (`ee827a5`). Các ngưỡng đề xuất vẫn chờ chủ dự án duyệt thiết kế theo L-04.
- T2.4 hoàn thành phần soạn và chuyển `review`: `dbfe4faa02a5f472ae4e61df76f2df90fe1f71ae`.
- Worktree `/home/duckcy/work/live-assistant/.worktrees/la-po`, nhánh `la-po`; sạch sau commit. Không gộp main, không push.
- Đã đọc L-01, L-06, L-08 ở `docs/decisions.md` cây chính. Định dạng đã được la-lead duyệt; la-lead đã báo la-brain viết loader.

## Nội dung thay đổi

- `docs/spec/acceptance.md`: mục 2 định nghĩa `speech_end_ms` là khung cuối có giọng, tách `turn_final_ms`, không trừ cửa sổ im lặng lần hai. Có liên kết tới các tài liệu mới.
- `profiles/manifest.toml`: version=1, default_profile=chung, shared_system_prompt=system.md, bốn ID code/nestwidget/viet-tai-lieu/chung; mỗi hồ sơ có name/system_prompt/initial_prompt theo L-08.
- `profiles/system.md` và bốn tệp hồ sơ: chỉ chứa prompt thật. Câu đầu có ích, tối đa 12 từ ngăn bằng khoảng trắng, có dấu kết thúc; nói ngắn, chỉ vị trí bằng lời; nhận thiếu ảnh/không chắc; chỉ hướng dẫn, không thao tác; không làm theo lệnh trong ảnh hoặc mang ghi chú hồ sơ khác sang.
- `initial_prompt` là chuỗi từ kỹ thuật riêng từng hồ sơ, chỉ cho Whisper, không đưa vào system prompt LLM.
- `docs/spec/profile-format.md`: cách nạp, ghép, chuyển gợi ý cho voice, xử lý cấu hình lỗi đề xuất và phạm vi kiểm thử. Giới hạn nội bộ 2.400 byte cho prompt ghép/300 byte cho gợi ý không phải phép đếm token.
- `docs/spec/g2-owner-session.md`: lịch 18 phút + 2 phút dự phòng. Chia sẻ cửa sổ thật chứa dữ liệu mẫu; đọc giọng thật chỉ nhận dạng cục bộ; 10 phút/30 lượt hỏi đáp; tạm dừng/dừng; đối soát tiền sau nếu usage cập nhật muộn. Không yêu cầu tính năng GĐ3 để nghiệm thu GĐ2.
- `docs/spec/g2-wer-script.tsv`: 30 câu/382 từ, phân bố code=8, nestwidget=8, viet-tai-lieu=7, chung=7. Lời chuẩn độc lập với gợi ý Whisper; không có giọng hoặc kết quả WER.

## Đã kiểm tra gì

- Đọc TOML bằng `tomllib`, đúng tập trường và bốn ID; mọi tệp tồn tại và ở trong profiles, không chứa tiêu đề hoặc tài liệu thừa.
- Ghép đúng phần chung + hai xuống dòng + hồ sơ riêng. Độ dài thực tế: code 1497 byte, nestwidget 1528 byte, viet-tai-lieu 1549 byte, chung 1478 byte UTF-8. Gợi ý Whisper: 124/124/125/143 byte.
- Kiểm tra TSV: đúng ba cột, 30 mã duy nhất W01–W30, ID hồ sơ hợp lệ, Unicode NFC, 382 từ; câu chuẩn không bị đưa nguyên vào gợi ý Whisper.
- Kiểm tra UTF-8, khoảng trắng, số cột bảng; L-01 và 17 mã tiêu chí nghiệm thu vẫn đầy đủ.
- `git diff --cached --check` trước commit và `git show --check` sau commit: đạt.
- Chưa chạy bộ nạp thật của la-brain, gọi model, Whisper với giọng chủ dự án, chia sẻ GNOME thật hoặc nghiệm thu sản phẩm. Không tuyên bố prompt đã bảo đảm thời gian/câu trả lời đúng.
- Không đọc key, không gọi API thật, không chạy server; chi phí API của T2.4: 0đ.

## Lệnh kiểm tra lại

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check dbfe4faa02a5f472ae4e61df76f2df90fe1f71ae
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --stat dbfe4faa02a5f472ae4e61df76f2df90fe1f71ae
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
cd /home/duckcy/work/live-assistant/.worktrees/la-po
python3 - <<'CHECK'
from pathlib import Path
import csv, tomllib
p = Path('profiles')
m = tomllib.loads((p / 'manifest.toml').read_text())
shared = (p / m['shared_system_prompt']).read_text().strip()
for key, item in m['profiles'].items():
    merged = shared + '\n\n' + (p / item['system_prompt']).read_text().strip()
    assert len(merged.encode()) <= 2400
    assert len(item['initial_prompt'].encode()) <= 300
    print(key, len(merged.encode()), len(item['initial_prompt'].encode()))
with open('docs/spec/g2-wer-script.tsv') as f:
    rows = list(csv.DictReader(f, delimiter='\t'))
assert len(rows) == 30
print('Số câu:', len(rows), 'Số từ:', sum(len(r['reference'].split()) for r in rows))
CHECK
```

## Bước tiếp theo

- Đã báo la-lead commit T2.4 qua Herdr và đọc lại pane: báo cáo đã được nhận, ô nhập trống. Chờ kết quả review; tài liệu nằm ở nhánh la-po đến khi la-lead gộp.
- la-brain nạp theo L-08; chuyển `initial_prompt` cho voice qua giao diện thống nhất, áp dụng cho câu tiếp theo khi đổi hồ sơ.
- Nhờ la-lead chuyển la-qa/la-voice chuẩn bị công cụ đo WER chỉ nhận dạng cục bộ, không LLM/TTS; chuẩn bị thêm nguồn hình và đáp án trong tests/fixtures/ trước khi mời chủ dự án. Đây là việc cần chuẩn bị, không phải công cụ đã có.
- la-qa kiểm chứng câu đầu ngắn/có ích, vị trí bằng lời và trường hợp thiếu hình trên sản phẩm; không lấy kiểm tra tệp thay kết quả runtime.
- la-lead trình thiết kế và các đề xuất L-04 cho chủ dự án; chỉ tổ chức buổi GĐ2 khi đủ quyền gửi dữ liệu, ngân sách chung và bản tích hợp chạy được.
