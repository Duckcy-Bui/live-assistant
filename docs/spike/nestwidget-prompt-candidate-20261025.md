# Ứng viên prompt NestWidget mở rộng — chưa bật runtime

Đề xuất mở rộng từ4 lên16 cụm công khai, đủ glossary của tám câu NestWidget trong bộ WER. Chưa có số đo nhận dạng bằng prompt này; không thay kết quả cáp10,55% hoặc kết quả Q6offline cũ.

Ứng viên170 ký tự ASCII/170byte:

```text
NestWidget, AI Generation, Brief, Brand Context, Shot, Canvas, Clip versions, Merge, Enhance, Video workflow, UGC, Shopify, Widget shoppable, Instagram, Assistant, Outfy.
```

[JSON ứng viên](nestwidget-prompt-candidate-20261025.json) có trạng thái `PROPOSAL_CPU_ONLY`, runtime_enabled=false, owner_wer_measured=false; mỗi cụm có mãNW01..NW16 và danh sách mã câu công khai. File này không được runtime tự đọc. `profiles/manifest.toml`, cấu hình PC/app, prompt các hồ sơ khác và các cờ sản phẩm giữ nguyên.

| Mã câu | Cụm trong glossary |
|---|---|
| W09 | NestWidget; AI Generation; Brief |
| W10 | Brand Context; Shot; Canvas |
| W11 | Clip versions; Merge; Enhance |
| W12 | Video workflow; UGC; Shopify |
| W13 | Widget shoppable; Instagram |
| W14 | Assistant; Canvas |
| W15 | Outfy |
| W16 | Brief; Shot |

16 cụm khác nhau/19 lần xuất hiện theo câu. Tất cả lấy từ reference cố định `docs/spec/g2-wer-script.tsv`, SHA256 `a8b22d07fbc45d5674fa55ab704df9ca3da25d67fbcfa4cc1ac830669b557dd0`; không lấy thêm từ lời nhận dạng của owner. Manifest baseline SHA256 `fe3f9eb613f476a805372f0a5d83c20fa49dd6b1355028e0180c39ebeb4e3af9`.

Lý do đề xuất: Q6 trước cho thấy11/20 lỗi NestWidget gốc nằm ở vị trí từ kỹ thuật, trong đó nhiều cụm chưa có trong prompt4mục. W11/W09/W13/W16 chiếm17/20 lỗi. Đây là căn cứ chọn từ cho ứng viên, chưa chứng minh prompt mới sẽ cải thiện. Bốn arm trước đã dùng chính bộ30câu này để chẩn đoán; lần đánh giá tiếp cần ghi rõ dữ liệu mới và tránh gọi kết quả là tập kiểm độc lập về nội dung khi vẫn dùng cùng reference.

## CPU/tổng hợp đã kiểm

Lệnh tại worktree ứng viên:

```bash
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q -p no:cacheprovider server/voice/tests/test_nestwidget_prompt_candidate.py server/voice/tests/test_stt_profile_ab.py server/voice/tests/test_q6_multi_replay.py
```

Kết quả **17PASS/0,62s**. Trong đó8 ca ứng viên kiểm:

- Đúng16 cụm/không trùng, tất cả có trong câu chuẩn và đúng mã câu; pin hash reference/manifest, đủ30câu/379từ và tám câu NestWidget/102từ.
- Ba arm × tám câu tổng hợp =24 lần gọi qua `Stt.transcribe_sync` thật, với âm số0 tự tạo và **model giả** trả segment công khai. Kiểm `initial_prompt`, `hotwords`, beam5/temperature0/vi/condition_on_previous_text=false được truyền đúng; real model bị chặn bằng fixture. Không tính WER từ phản hồi giả để báo độ chính xác.
- Echo prompt, câu ảo giác và low_confidence vẫn bị judge chặn đúng mã/ngưỡng. Bản runtime vẫn prompt4mục/hotwords=false/shared_lock=false; đề xuất giữ hint0.
- Chạy lại bốn test harness prompt cũ và năm test Q6multiarm để giữ các quy tắc không tự nạp GPU, rejected tính đủ từ, checkpoint/xoá và giữ câu lỗi.

Không model thật/GPU/API/TTS/listener/âm owner hoặc A06. Không đo WER/độ trễ mới; không phát sinh lại ghi âm. WAV Q6 trước đã xoá xong, không tái sử dụng.

## Đề xuất lần đo tiếp — chưa chạy

Giữ ba arm riêng để phân biệt tác dụng mở rộng từ và tác dụng hotwords:

| Arm | initial_prompt | hotwords |
|---|---|---|
| baseline | bốn mục đang dùng | tắt |
| expanded_prompt | ứng viên16cụm | tắt |
| expanded_prompt_hotwords | ứng viên16cụm | cùng ứng viên16cụm |

Không bật hotwords chỉ vì test CPU xanh. Các hồ sơ khác giữ nguyên; hint0/shared_lock=false, beam5/temperature0/ngưỡng judge giữ nguyên. Lần đọc mới vẫn đủ30câu/379từ, không chọn riêng câu sai: báo tổng, từng hồ sơ, tám câu NestWidget/102từ, rejected+rule và mã cụm NW01..NW16.

Lead ghim APK/main/config/source/reference/ứng viên và cách cấp prompt cho harness trước GO. Nếu owner đồng ý ghi âm lần tiếp và lead cấp A06/GPU, có thể đọc một bộ30câu mới rồi so sánh ba arm trên cùng WAV cục bộ (90decode; các hồ sơ khác là đối chứng). Giải mã đủ ba arm mỗi câu rồi xoá âm/metadata theo Q6. Raw cáp và kết quả offline phải báo riêng vì đường `early`/toànWAV khác nhau. Cần GO riêng cho lần GPU; mọi hiệu quả WER và độ trễ hiện **chưa đo**.
