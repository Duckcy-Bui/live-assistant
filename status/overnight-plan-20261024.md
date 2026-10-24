# Kế hoạch đêm 24→25/10 (owner ngủ ~22:47, "tự lên plan và làm hết")

Quyết định nền:
- Chỉ la-lead chạy Claude Opus 5.5 xhigh.
- la-voice và la-frontend chuyển sang Codex gpt-6.1-sol high, theo continuity file.
- A06 đã rút, nên đêm nay không có việc nào trên điện thoại.
- Chạy trả tiền trên PC chỉ khi có GO của lead (L-43): mỗi run có trần riêng, mỗi lúc một run, cả đêm ≤ 2.000đ.
- Không dùng key cũ. Máy chủ chỉ nghe 127.0.0.1.

| # | Việc | Ai | Điều kiện / trần |
|---|------|----|------------------|
| 1 | Chuyển voice + frontend sang Codex, cập nhật sessions.json | lead | sau checkpoint |
| 2 | Gộp vào main ứng viên A4 997188a (A3 fix + viewer + khop_anh + cáp preview + mốc lượt + GUID + bắt tay) | lead | sau QA ĐẠT + test CPU |
| 3 | W19 bị rejected: tìm luật/ngưỡng; giảm lỗi từ kỹ thuật (branch/heading/pdf/traceback/websocket/word) qua prompt hồ sơ; đo lại bằng câu tổng hợp | voice → brain review | GPU 0đ, slot lead |
| 4 | Đo lại tải GPU, lệch 1 s, shared_lock tắt/bật (8c6e3e8 + b566ee2/4b0cd08) | voice | GPU 0đ, slot lead, sau việc 3 |
| 5 | T5.40 đo cache: mở CLI qua commit đã review, snapshot giá, plan + GO JSON + SHA | brain → QA → lead GO | 3 POST, trần 60đ |
| 6 | T5.70 A/B câu đầu ngắn | brain → QA → lead GO | chỉ khi việc 5 sạch và plan đã review; trần 1.500đ (750/arm) |
| 7 | Review mọi thay đổi, giữ CPU suites xanh | qa (+brain chéo) | — |
| 8 | Báo cáo sáng status/morning-report-20261025.md + câu hỏi owner (owner-questions-20261025.md) | po + lead | trước 07:00 |

Cần owner buổi sáng:
- A4 trên A06: 15 ca, trần 1.000đ.
- Thử lại 30 câu cáp sau khi sửa việc 3.
- Tắt USB debugging và bật lại Auto Blocker.
