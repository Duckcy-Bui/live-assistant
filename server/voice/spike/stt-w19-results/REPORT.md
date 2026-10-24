# W19: kết quả A/B trên âm tổng hợp

la-voice/Codex, 2026-10-24T23:04:06+07:00. Nền a4a32632; code chẩn đoán74de9c65, harnessc46da053. GO lead22:59 đến23:45 cho 240 giải mã/60fixture TTS. Chạy xong 2026-10-24T23:02:35+07:00; 0đ API, không cổng/owner. Lead23:03 chốt **giữ prompt/cờ hiện tại**.

| Arm | Lỗi/từ | WER (rejected tính rỗng) | Rejected |
|---|---:|---:|---:|
| current | 35/758 | 4.617% | 0 |
| current_hotwords | 34/758 | 4.485% | 0 |
| short | 40/758 | 5.277% | 0 |
| short_hotwords | 38/758 | 5.013% | 0 |

Có **240 lượt chấm điểm + 1 warmup không tính điểm = 241 lần gọi model** trong harness c46da053. Mỗi arm: 60 câu/758 từ. raw WER bằng WER người dùng vì không rejected. Không lấy trung bình tỷ lệ từng câu.

| Nguồn | current | current_hotwords | short | short_hotwords |
|---|---:|---:|---:|---:|
| g2 | 7.124% | 7.124% | 8.179% | 7.652% |
| g2-vieneu | 2.111% | 1.847% | 2.375% | 2.375% |

| Hồ sơ | current | current_hotwords | short | short_hotwords |
|---|---:|---:|---:|---:|
| code | 2.500% | 3.000% | 5.000% | 4.500% |
| nestwidget | 11.765% | 10.784% | 11.765% | 10.784% |
| viet-tai-lieu | 2.809% | 2.809% | 2.809% | 3.371% |
| chung | 0.568% | 0.568% | 0.568% | 0.568% |

Sáu từ **branch, heading, pdf, traceback, websocket, word**: mỗi từ có 2 lần xuất hiện mỗi arm, **0/2 sai** ở cả 4 arm. W19 tổng hợp ở cả hai nguồn và mọi arm đều không bị loại. Các mẫu này không tái hiện lỗi owner, nên không đủ sức chứng minh đã giảm lỗi từ kỹ thuật qua cáp. Không có lý do để hạ guard hoặc thay mặc định. current_hotwords chỉ bớt 1 lỗi/758 từ, không đủ kết luận cải thiện đáng tin cậy.

W19 lịch sử vẫn chưa xác định luật/nguyên nhân do không lưu audio hoặc chỉ số. Không gán nguyên nhân low_confidence/echo từ kết quả tổng hợp. Chẩn đoán server và mã ly_do Android phục vụ lần thử mới vào sáng hôm sau; không thay nghiệm thu owner/A4.

GPU trước23:00:08 và sau23:02:59: 60MiB/0%, không compute process; tiến trình harness đã thoát0. 60MiB là trạng thái nền lần này, không khẳng định12MiB lịch sử. Không lấy mẫuGPU liên tục.

Artifact `profile-ab.json` SHA256 `753435fba067fdc2b3dde7014399f1dd3f8ce6706ff6297ebf5b348dd9d30506`. Đầu vào pin audio/reference/manifest trong JSON; log `/tmp/la-voice-w19/stt-profile-ab.log` SHA256 `6dd92f31623676923c9871cc0a77946df9efa64a2e515212b109a4c41f029874`.

Review brain source/CPU ĐẠT `add461f9e8f8a70455d6bb989c2ef8d9b1d67610`: reviewer báo 22 PASS, so 4.000 tổ hợp judge với nguồn cũ khớp tuple5; không phải runtime GPU của reviewer. Hai điểm thấp: summary cần phân tầng source/profile (báo cáo này đã có, bổ sung JSON dẫn xuất riêng); ghi rõ240chấm+1warmup. Không sửa artifact profile-ab.json đã ghim hash, không đo GPU lại.
