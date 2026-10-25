# Review Q6 offline ngày 25/10

**ĐẠT trong phạm vi source, số liệu và kiểm CPU; không có blocker mới.** Ghim report `2e1b97087d92538072301ce875a9fc8763a18099`, helper `3710188fd602ec641918b2bd88cd9af3e464e500`. QA không giải mã, mở WAV, dùng GPU/API/key/ADB hay kiểm cổng thật.

## Đối chiếu độc lập

Checker [verify.py](../tests/fixtures/q6-offline-review/verify.py) tính lại 120 dòng câu×arm, 16 ô hồ sơ×arm, 30 dòng cáp gốc và hash năm đầu vào. Các tổng khớp nguyên JSON; baseline được chấm lại từ raw riêng 0600 trong RAM, không chép chữ vào evidence. [Kết quả số](results/q6-offline-review/check.json).

| Arm | S/D/I | Lỗi/379 | WER | Code/100 | Nest/102 | Tài liệu/89 | Chung/88 |
|---|---|---|---|---|---|---|---|
| Cáp gốc | 25/10/5 | 40 | 10,5541% | 10 | 20 | 7 | 3 |
| current | 24/10/4 | 38 | 10,0264% | 10 | 19 | 6 | 3 |
| hotwords | 23/10/5 | 38 | 10,0264% | 10 | 20 | 6 | 2 |
| short | 32/12/5 | 49 | 12,9288% | 12 | 23 | 8 | 6 |
| no_prompt | 31/38/8 | 77 | 20,3166% | 11 | 35 | 13 | 18 |

- Mỗi arm đủ 30 câu/379 từ, không lấy trung bình WER từng câu. Hai rejected W15/W28 của no_prompt giữ đủ 26 từ bỏ; không loại khỏi mẫu. Thứ tự bốn arm xoay đúng mỗi câu, không lặp arm.
- Manifest Nest hiện tại chỉ **bốn mục**: NestWidget, Brand Context, Outfy, Shot. Source `q6_multi_replay.py:112` và `stt.py:271` cho thấy hotwords dùng cùng prompt hồ sơ; không dùng glossary16. Short là 7/2/5/3 mục theo bốn hồ sơ. Không suy hotwords mở rộng không hiệu quả từ thí nghiệm bốn mục này.
- Diagnostic không chứa hypothesis: QA kiểm whitelist trường, thuật ngữ phải thuộc reference cố định, tính lại alignment và vị trí từ kỹ thuật từ raw trong RAM. Glossary16 đúng bộ chuẩn; Nest có 11 lỗi thay/bỏ ở vị trí kỹ thuật + 4 chèn + 5 lỗi khác =20. Thí nghiệm glossary16 vẫn **UNRUN**.
- W19 là tài liệu/13 từ/0 lỗi ở cả năm tập, không giải thích ngược rejected cũ. Current chỉ khác cáp gốc W09/W20 mỗi một lỗi; cả 30 WAV dài hơn audio STT `early` gốc. **Giữ WER A4 cáp gốc 40/379**, không thay bằng 38/379; 38/379 cũng vượt 10%.

## Xoá âm và riêng tư

Source `q6_multi_replay.py:124–129` checkpoint sau từng arm rồi mới xoá WAV và metadata sau đủ bốn arm. `AudioStore.delete` ở `cap_audio.py:129` xác minh tên/quyền rồi unlink đúng file trong thư mục; lỗi giữa câu giữ dữ liệu câu chưa xong, không tự giải mã lại. Chỉ kết quả đo/từ có trong bộ chuẩn được xuất; sentinel chữ ngoài bộ chuẩn không lọt checkpoint trong test.

QA kiểm manifest metadata trước xoá: 30 bản ghi, 60 tên file. Kiểm thư mục thực bằng `os.listdir(fd)` chỉ đọc, không gọi `AudioStore.records()` vì hàm đó có cleanup: lúc kiểm thư mục 0700 có **0 entry**, cả 60 tên đã vắng. Không mở audio hoặc tạo bản sao. Đây là xác nhận file không còn trong kho đã ghim, không phải chứng minh xoá vật lý khỏi ổ đĩa hay rà backup. Các số GPU/cổng trong `post-clean.json` là snapshot của voice, QA không chạy lại census.

## Kiểm CPU và giới hạn

Lệnh đã chạy trên checkout tách đúng pin:

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/l63-runner-review/cpu_guard.py /tmp/laqa-q6-2e1b970 -q server/voice/tests/test_q6_multi_replay.py server/voice/tests/test_cap_audio.py -p no:cacheprovider
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/q6-offline-review/verify.py /tmp/laqa-q6-2e1b970
```

**38 passed / 0,37 s**, audit `blocked_attempts=[]`; checker PASS, audit rỗng. Test dùng âm tổng hợp/model giả, gồm checkpoint trước xoá, lỗi giữ câu, pin prompt/config, file riêng tư và không lưu transcript. Không chạy Whisper thật. Vì WAV đã xoá theo Q6, QA không tái tạo 120 kết quả nhận dạng; chỉ kiểm tính nhất quán, baseline chấm lại, source và bằng chứng chủ sở hữu. Không suy nghiệm thu A4/độ trễ/hiệu quả glossary mới.
