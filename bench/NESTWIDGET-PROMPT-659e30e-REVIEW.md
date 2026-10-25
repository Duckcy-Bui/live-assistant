# Review đề xuất prompt NestWidget 16 cụm

**ĐẠT phạm vi đề xuất/source/CPU, không có blocker mới.** Pin `659e30e5655eb8393907f4eea2cffaa82bfd8db2`, cha report Q6 `2e1b97087d92538072301ce875a9fc8763a18099`. Không phải duyệt bật runtime hay GO đo tiếp.

## Kết quả kiểm

- Diff đúng ba file: JSON đề xuất, tài liệu, test. Không đổi `profiles/manifest.toml`, config, `Stt`, app Android, cờ hint/hotwords/shared_lock. Runtime Nest vẫn **NestWidget, Brand Context, Outfy, Shot.** Tên file đề xuất chỉ được tham chiếu trong test, không có đường runtime nạp nó trong source app/server/config/profiles đã rà.
- JSON có `status=PROPOSAL_CPU_ONLY`, `runtime_enabled=false`, `owner_wer_measured=false`; prompt 170 ký tự ASCII/170 byte. Checker độc lập xác nhận NW01..NW16 duy nhất, đủ 16 cụm/19 lần xuất hiện theo tám câu Nest/102 từ. Mỗi `reference_ids` khớp phép tìm theo từ trong reference cố định; hash reference/manifest đúng. Không đọc raw, transcript hay âm owner để kiểm ứng viên.
- Ba arm đề xuất tách baseline bốn mục / expanded16 không hotwords / expanded16 với cùng nội dung hotwords. Giữ đủ 30 câu/379 từ, hint0, shared_lock=false, beam5/temperature0. Runtime vẫn tắt; chưa có harness đo mới trong commit này.
- 24 lời gọi test qua `Stt.transcribe_sync` dùng âm số0 và model giả trên tám reference công khai, kiểm kwargs prompt/hotwords và cấu hình. Test cấm nạp model thật; echo/hallucination/low_confidence không bị nới. Không lấy WER của model giả làm kết quả nhận dạng.
- Tài liệu nêu rõ bộ cũ đã dùng để chẩn đoán, nên âm mới với cùng reference không trở thành tập nội dung độc lập; chưa chứng minh cải thiện. Bốn arm Q6 chỉ có bốn hotwords Nest, toàn glossary16 **UNRUN**. Giữ WER cáp gốc 40/379 và Q6 current 38/379, không thay bằng số giả.

## Bằng chứng QA

[Checker](../tests/fixtures/nestwidget-proposal-review/verify.py), [kết quả](results/nestwidget-proposal-review/check.json). Candidate JSON SHA256 `fc1817bd2d7a26dbcfede7be1b5df0190834749fbac4242ab34fff3f9381e268`.

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/l63-runner-review/cpu_guard.py /tmp/laqa-nest-proposal-659e30e -q server/voice/tests/test_nestwidget_prompt_candidate.py server/voice/tests/test_stt_profile_ab.py server/voice/tests/test_q6_multi_replay.py -p no:cacheprovider
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/nestwidget-proposal-review/verify.py /tmp/laqa-nest-proposal-659e30e
```

**17 passed / 0,24 s**, audit `blocked_attempts=[]`; checker PASS. Số này là QA chạy độc lập, không cộng với 38 test Q6 thành một bộ duy nhất. Không GPU/model thật/API/key/ADB/listener/âm owner. WER và độ trễ của ứng viên16 chưa đo; cần lead ghim harness/prompt/input và GO riêng, đồng ý ghi âm mới nếu đo tiếp. Không tự dùng lại âm Q6 đã xoá.
