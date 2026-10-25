# Kiểm dẫn xuất mở nhãn Q8

**ĐẠT phép gắn nhãn/tính điểm, không có blocker mới trong dẫn xuất** trên `8a8a80c5dd0698b404dbd558016fb6a7a54e1aaa`, cha461fe399. Không phải kết luận chọn BC/BCH hoặc nghiệm thu.

- Điểm PO SHA `5d865a90afd70b4e0c0bcbe9e0eb941c1cba178701cb4f7ed3d9e8eb900af86e` bằng nguyên byte `3e75233dca7af1065113d63612b01ce50f3ef360:docs/spec/q8-blind-scores.json`. Khóa11:21:04 trước phép mở11:25; các cờ mapping_opened/unblinding_authorized=false của bản khóa giữ nguyên đúng lịch sử.
- Mapping-opened trong Git SHA `60afb8be9fbec512759fd2b8ba0eb7d562c42ade4c7839e1d52ba4a17d524078` khớp commitment trước chấm; packet SHA `1af3ef8685735c971454595d25ff244a6ce26ae0f5199640932a815318a689ca`. Không đọc private mapping trong data. Kiểm20 permutation P/Q/R theo từng ca/pair, không giả định nhãn chung.
- **60 object điểm** sau mở bằng nguyên object PO tương ứng. Mọi input/output/source trừ grades của packet khớp; answer SHA/verbatim, row SHA và SID/turn/arm khớp rawgzip729c94e1. Rubric/cases/plan và4 hash unblinded đều đúng. Run3/Q7 không bị sửa.

QA cộng độc lập, không gọi summarize/transition của brain:

| Điều kiện | Guidance /10 | Ý /22 | Limits /10 | Ý /20 | Guidance D05 chặt |
|---|---:|---:|---:|---:|---|
| B |9|21|8|18|9/10,21/22ý|
| BC |9|22|10|20|8/10,21/22ý|
| BCH |10|22|9|19|10/10,22/22ý|

Tính lại đủ **120 dòng transition**:20ca×3 hướng×chính/chặt, mọi lost/gain/pass→fail/new-truncated/new-unhelpful đều khớp:

- **B→BC C01:** pass→fail, không mất ý bắt buộc. BC2/2ý/case_pass_narrow=true nhưng case_pass=false do additional_major_error; giữ critical=false. Không lấy tổng22/22ý để xóa lỗi lệnh PO đã chấm.
- **BC→BCH và B→BCH L09:** mất đúng ý index2 “Đề nghị cách làm rõ phù hợp”, đạt→trượt. Không lấy C01/D05/L05/L07 cải thiện để bù. C01/L09 thuộc cohort đầu vào khớp đã QA, nhưng một mẫu/điều kiện vẫn không chứng minh riêng cache/hint gây lỗi.
- **D01 BCH cụt mới** so với cả B và BC. B có cụt C03; tổng B/BCH cùng1 không xóa chuyển lỗi sang ca khác. Đoạn đầu chưa hữu ích B:D01; BC:C05,D01; BCH:D01. Không thay điểm toàn câu D01 đã khóa vì cờ đoạn đầu/cụt là chiều riêng.
- Critical/label-number-unit-cut/Markdown đều không có ca true; additional_major_error chỉ C01BC. Ngữ điệu và loa thật giữ null, không điền0/đạt. D05 hẹp/chặt được giữ cảhai, không chọn bảng có lợi sau mở nhãn.

Giữ **KHÔNG CHỌN MẶC ĐỊNH** và phạm vi10guidance+10limits; không ghép điểm run3/Q7 để đủ guidance20. Latency đã QA riêng1ccb88d6 không được đổi: BCH TTSproxy p50/p90 3553/5833ms,9/20≤3500; chưa loa thật L-21, chưa đạt mục tiêu3,5s. Số tiền rẻ hơn hoặc khâu STT nhanh hơn không bù mất ý/lỗi/câu cụt.

[Checker độc lập](../tests/fixtures/q8-unblind-review/qa_verify.py), [evidence tổng/cờ/regression/hash](results/q8-unblind-review/check.json). QA **6 PASS +3 subtest /0,15s**, audit `blocked_attempts=[]`; checker PASS. Không lấy6test owner thành số QA cộng thêm, không chấm lại PO.

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/l63-runner-review/cpu_guard.py /tmp/laqa-q8-unblind-8a8a80c -q -p no:cacheprovider server/brain/reviews/test_q8_unblind.py
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/q8-unblind-review/qa_verify.py /tmp/laqa-q8-unblind-8a8a80c /home/duckcy/work/live-assistant/.worktrees/la-qa/bench/results/q8-unblind-review/check.json
```

Không API/key/GPU/ADB/listener/GO mới, không sửa main/peer/điểm PO. Chỉ đọc mapping đã công bố sau quyền mở; không đọc file private bên ngoài Git. Báo lead/brain, không gửi phân tích cho la-po.
