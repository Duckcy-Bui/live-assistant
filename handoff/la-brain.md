# Bàn giao la-brain

Cập nhật: 2026-10-22T18:51:35+07:00
- Đang làm T1.3 trước, T0.3 sau theo chỉ đạo chủ dự án; đã đọc toàn bộ quy tắc.
- Worktree: `/home/duckcy/work/live-assistant/.worktrees/la-brain`, nhánh `la-brain`.
- Đã đọc probe; chưa có code adapter. Graph MCP không có trong phiên; dùng đọc file trực tiếp.
- Chưa gọi API thật. Chờ la-lead cung cấp mốc ngân sách ngày, giá credit/VND và usage đối soát.
- Tiếp: adapter streaming stdlib với mock test + bench trong `server/brain/`, cấu hình trong `config/`.
- T0.3: đọc sessions cây chính; không bật service, không reboot. Codex phải resume đúng ID/model/effort/cờ sandbox.
- Lệnh test dự kiến: `python3 -m unittest discover -s server/brain -p 'test_*.py'`.
