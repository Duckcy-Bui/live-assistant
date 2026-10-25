# Kiểm dẫn xuất mở nhãn Q7 và tổng run3+Q7

**ĐẠT source/artifact/phép tính, không có blocker mới** trên `d50f1ca4faad01219c564957d3b9a56f04f0629f`, gồm report/artifact `80c90cfa` và packet `efa30fba`. Không chấm lại nội dung hoặc đổi điểm PO; không kết luận nghiệm thu/chọn B.

- Điểm khóa SHA `abc6b99c8612562c0875a74974b37bd3d9c873f907bd18dca935b9ec5355d6e6` bằng nguyên byte file PO ở commit `df09514177ab0797dca10c073143f5d82eec08a8`. Mốc khóa10:38:47 trước lead cho mở10:39 và opened10:40:28. Các cờ lịch sử `mapping_opened=false`/`unblinding_authorized=false` trong bản điểm khóa giữ nguyên, không sửa ngược thời điểm chấm.
- Map đã công bố trong Git SHA `9c8791896a28cd5b1c805d8d54940938d61737f843703b04eb87db4b87a66927`: **P=A,Q=B**. Packet SHA `5ceed505a303bd089aefbee8d45a66e91e151315efdf31ce47b6e4aeb04ef29a`; mọi commitment/binding khớp. QA chỉ đọc mapping-revealed-original đã track, không mở private mapping trong data.
- 25 file manifest khớp bytes/SHA. Gzip giải nén đúng raw SHA `e212c3c68ee7c57cd065ad4869926dd680ab355c6645cca1fa6c746f07be3314`. Hai join theo pair/arm/SID/turn/attempt/row SHA khớp packet và điểm; ảnh request đích đều null. Hai history SHA khác nhau, cờ history không khớp giữ đúng.
- **Thay cả A và B của L02** bằng Q7: hai source đều mới, cả hai DONE/2ý/2, đạt, critical=false, first_segment_useful=true, truncated=false. 29 case còn lại deep-equal run3; nguyên byte quality-derived run3 bằng commit mở nhãn gốc `1f56a12e`, SHA `eac7d1341b33b466a1b9e6291584b70f2eaa1fd7d0e6e0577de1d23d9283d379`.

QA tính lại độc lập đủ bốn biến thể, không gọi helper summarize của brain:

| Bảng | A guidance | B guidance | A limits | B limits |
|---|---|---|---|---|
| Chính |18/20,36/40ý|19/20,39/40ý|9/10,19/20ý|10/10,20/20ý|
| D05 chặt |17/20,35/40ý|19/20,39/40ý|9/10,19/20ý|10/10,20/20ý|
| D01 “Ba mục” phụ |18/20,36/40ý|20/20,40/40ý|9/10,19/20ý|10/10,20/20ý|
| D01 phụ +D05 chặt |17/20,35/40ý|20/20,40/40ý|9/10,19/20ý|10/10,20/20ý|

Không mất ý A→B quan sát theo điểm chính hoặc D05 chặt. Vẫn chỉ **29/30 cặp có hai đầu ra,25 cặp history khớp**. N05A giữ `source_status=FAILED`, `semantic_case_pass=null`; điểm end-to-end0 sẵn có không trở thành chứng minh prompt mất/gain ý. B/C04 và B/D01 đoạn đầu chưa hữu ích, B/D01 cụt trong khi A không có ca cụt; điểm phụ D01 không xóa các cờ này. Gates số lượng B đạt nhưng complete30/useful-first/truncation đều chưa đạt. Giữ **CHƯA ĐỦ CHỌN B**, không đổi mặc định; không suy ACK/TTS proxy thành loa/ngữ điệu hay nghiệm thu3,5s.

[Checker độc lập](../tests/fixtures/q7-unblind-review/qa_verify.py), [kết quả tổng/hash/gates](results/q7-unblind-review/check.json). Checker PASS, audit rỗng; chỉ xuất số/hash, không chép đáp án vào evidence QA.

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/l63-runner-review/cpu_guard.py /tmp/laqa-q7-unblind-d50f1ca -q -p no:cacheprovider server/brain/reviews/test_unblind_q7.py
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/q7-unblind-review/qa_verify.py /tmp/laqa-q7-unblind-d50f1ca /home/duckcy/work/live-assistant/.worktrees/la-qa/bench/results/q7-unblind-review/check.json
```

**5 PASS +3 subtest /0,47s**, audit `blocked_attempts=[]`; không cộng với số owner. Không API/key/GPU/ADB/listener, không mở data Q8 hoặc private mapping; giữ HOLD Q8 đang chạy. Không sửa peer/PO/run3/main.
