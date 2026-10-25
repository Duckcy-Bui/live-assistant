# Review dẫn xuất mở nhãn Q11 lượt 5 — b2917d7b

**ĐẠT dẫn xuất offline, không chấm lại hoặc chọn B2 làm mặc định.** Theo việc cuối lead giao bổ sung sau chốt bàn giao. Pin `b2917d7b46a5a0c83d7e84fb29267a2b31b4b689`; điểm PO khóa `37c1f23749fbd9d0bed3dafbd61d7b6a43533569`. Chỉ mở bản mapping-opened đã track sau quyền lead; không đọc private mapping trong data hoặc thay điểm.

| Pin đã tính lại | SHA256 |
|---|---|
| Điểm | `4a95332cca717f212f37665d3afdcf46d993f33a76e8731ec7feddf7387d60a2` |
| Mapping | `bf1b78040a582b7effcb2636bc597dcd97ee1a831fac641d9d754634593c56b1` |
| Packet | `37e2e219f849f7a8599066036c2e2f050301cb30215ae6c8278cb839a76c5cff` |
| Rawrun5 | `8599ab5847ef1f73a18aa0796bd59e210ddeea699cb094ea90b43df202fe9547` |

Score copy nguyên byte với Git37c1f237; packet nguyên byte ở commit gói mù trước chấm `29ca5aec3db0ba9f395404b2c8a73c9613761d61`. Commitment, authorization, rubric và19ảnhSHA khớp. 7artifactSHAunblinded khớp. 21caseID đủ, mỗi permutationP/Q đúngBCH/B2;42objectđiểm nguyên trạng. Đối chiếu packet-answer/SID/turn/winner-attemptIDs/rowSHA với42rawrow đúngarm/case, không chỉ tin tên nhãn trong report.

| Nhóm | BCH | B2 |
|---|---:|---:|
| Guidance20ca chung | **10/10ca;22/22ý** | **9/10ca;21/22ý** |
| Limits20ca chung | **8/10ca;18/20ý** | **10/10ca;20/20ý** |
| C04 riêng | **1/1ca;1/1ý** | **1/1ca;1/1ý** |
| D05hẹp | **4/4,đạt** | **3/4,trượt** |
| D05chặt | **4/4,đạt** | **3/4,trượt** |

Tính độc lập từ mảng ideas0/1 và case_pass, không dùng tổng tác giả trước khi đối chiếu. C04 không cộng guidance20common; mẫu này chỉ10guidance+10limits, không đủ cổng20guidance+10limits lịch sử. Không nhân đôi điểm/mẫu số hoặc ghép Q8/run3.

- **Suy giảm BCH→B2 duy nhất: D05 mất ý4** (xác định dữ liệu mẫu), PASS→FAIL cả hẹp/chặt. Không lấy câu hỏi/ảnh để bù lời đáp; không chấm lại lý do PO đã khóa.
- **Cải thiện:** L06 vàL09 thêm ý2, FAIL→PASS; L04 first_segment_useful=false→true. Không dùng chúng bù mất ýD05. Những kết luận này thuộc cặp provenancekhớp, không phải3historykhácC05/L02/L03.
- Đoạn đầu có ích chung: BCH19/20 (L04false), B220/20;C04true cảhai. Critical/truncated/label_number_unit_cut:0 cảhai trên21ca, do đó0/20chung. First_segment_sentence_complete=false **10/21BCH,15/21B2**; không nhầm mảnh đầu chưa trọn với toàn đáp án cụt hoặc thiếuý. Ngữ điệu/loa/micro thậtUNRUN.
- C01/C05/D01 đều đạt; L04giữSTT thựcnhận như điểmPO, không sửa transcript theo câu chuẩn. Không sửa các điểmrun3/Q8 hoặc file PO.
- Dẫn xuất quality-derived toànJSON dựng lại bằng checker ghim khớp;3ca thay byte score/map/packet bịreject `locked_sha_mismatch`. QA tínhđộc lập mọi tổng/strict/flags/transitions rồi mới so code tác giả; audit `blocked_attempts=[]`,0,027s. Không gọi6ownerpytestca là lượtQA mới; QA trực tiếp kiểm42object/tổng/nguồn và3SHA âm trong checker riêng.

Kết luận **không chọn B2 mặc định** phù hợp cổng không suy giảm doD05; cùng với latency QA trước `de5aeba7` paired+181ms/≤3,5s13vs9 trên20ca, chưa có căn cứ đổi mặc định. Không suy quan hệ nhân quả riêng prompt/cap, không nghiệm thu loa từTTSproxy. Không GO/build/model/API/GPU/ADB/DBlive, không sửa sourcepeer/main. Đã cập nhật bàn giao cuối; sau hash báo lead thì dừng, không mở việc mới.

[Checker độc lập](../tests/fixtures/q11-unblind-review/qa_check.py) · [Evidence](results/q11-unblind-b2917d7b/check.json) · [SHA](results/q11-unblind-b2917d7b/SHA256.json).
