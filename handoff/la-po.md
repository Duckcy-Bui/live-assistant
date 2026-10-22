# Bàn giao la-po

Cập nhật: 2026-10-22 22:47:02 +0700.

## Hoàn tất, chờ review

- **T4.36 + cập nhật T4.32: 2e8322727e9878407b1834a12ac210bbe4083d9f**. Hai file docs/spec/t4.36-g2-04-review.md và docs/spec/g2-readiness.md. TASKS cả hai đã review; đã gửi la-lead qua Herdr và đọc lại thấy thông điệp trong hàng đợi, ô nhập trống.
- Nguồn QA **f28a94e**, đã gộp main45257d0, kết quả t4.29-20261022-22.json SHA-256 **b414582939917cf9d9c6aa66b34e7c89cbab4f0d60fc88f000baec07deba04ee**. Đã đọc đúng blob và so với file, không sửa artifact QA.
- Hai mươi ca thường **14/20 qua hai cột hẹp,32/40 ý**, so bộ20ca T4.24 **10/20,25/40 ý**. Hai think riêng **2/2,3/3 ý**; tổng22 là16/22,35/43, không thay mẫu20. Hai prelude không chấm. Không kết luận tăng do prompt vì âm/history/setup cùng đổi.
- N01 STT đã đúng Import nhưng trả lời chưa nói rõ chưa chạy thử: giữ0/1, nêu thận trọng/tiêu chí để review. Nếu QA chấp nhận ý này như tương đương thì15/20 vẫn chưa đạt18/20. N02 đủ ý nhưng critical suy0; D02 chữ số giữ/đổi cả đơn vị30-2 nên0/2, nhãn critical cầnQA review như lần trước. G01 câu chính20k dù câu sau nhắc120k vẫn0/1 vì tự mâu thuẫn. R05/R09/R14/R16 đạt hẹp nhưng có ý thêm sai, không nhận là toàn bộ hướng dẫn đúng.
- C05/G05 đã đúng A-B: prelude cùng phiên turn1, ca B turn2, context_prelude_turn=1; 22session khác nhau. G05 mô tả A không giữ120k nên không đủ ngữ cảnh chữ, không còn đổ lỗi runner chưa gửi A. Hỏi lại thận trọng vẫn0/3 theo bài.
- Think lần mới nhận trigger2/2, trace mở Sonnet rồi hedgeHaiku5s; Haiku thắng2/2. Không giữ nhãn trượtSTTtrigger của tập cũ. Byte10.361/9.810ms, lượt đầu>10s; chưa phải latency loa thật.
- 49seg ca chấm+5segprelude ACKplayed giả lập, không failed/unplayed/interrupted/answer rỗng. 8/22 câu đầu>12từ. Không có bằng chứng mất câu trong metadata, chưa chứng minh tai người nghe đủ.
- G2-02 chưa đạt: D01Enter6918ms là1/20ca thường>6s. G2-03FAIL: shop6840,522đ/ledger456,371188đ lệch93,33%, vượtcaprun2000; chưa có hóa đơn từngrequest để quy toàn bộ choSonnet. G2-01 T4.29 513s/22phiên không thay mộtphiên10phút/30lượt; nguồn676s32lượt T4.12 chỉlịch sử.
- Readiness24dòng/khoảng1trang, đầy đủ5tiêu chí và link T4.12/16/24/25/29/36; phân biệt dự báoT4.25+8,51 với phép đo mớiFAIL. WERgiọngthật/loa-micro/cửa sổ/con trỏ/10giới hạn vẫnchưa nghiệm thu.
- Đề xuấtT4.35 thêm Brief/Canvas/AI Generation chỉ để đo giọngthật sau này; **không sửa manifest**, giữ4tên NestWidget. Không lấy WERcoral8,1% làm WERchủdựán.

## Các phần đã bàn giao trước đó

- T5.14 **e90122d**, bổ sung **d6b4647** đồng bộ rate_limit/retry_at_ms đã chốt. Đã báo frontend/lead quaHerdr; không còn điểm thiếu tín hiệu. Nhãn giờ căn theo ping, không hẹn cứng60phút/không tự bật.
- T5.19 **3796b5c + 5f17259 + 852469d** đã được gộp. ui-copy/user-guide: L-34/L-35 bảng credit/đồng/ước tính/cộng dồn/CSV, hủy là phần trongLLM/TTS không cộng hai lần; phiên liên tục/ngân sách giữ phiên/giữ máy thức theo xác nhận. Ba noticeSTT theo d317755: recovering/recovered/unavailable; stt_error chỉlàreason, dropped chưa córeason thì dùng câu chung. Đã gửi frontend/lead. Bổ sungL-36 HOLD và tạmngừngSonnet theo T4.33đang sửa; không tự nhận tính năng mới đã chạy dài.

## Đã kiểm và bước tiếp theo

- Kiểm offline22hàng/20ID+2think/2prelude riêng, rubric/tổng/tậpcon, source/session/A-B, metadata/8câudài, số đoQA/tiền, SHA/blobGit, bảng/link/anchor/UTF-8/fence/khoảng trắng/git show --check đạt. Worktree sạch saucommit. Chỉdocs, khôngprofiles/manifest/key/token/API/server/STT/TTS/GPU/thiếtbị; chi phíPO0đ.
- **L-36 HOLD mọiAPI, kể cả1request; chỉla-leadmở lại.** Không tự chạy bù hoặcđổi nguồnthử để làmđẹp kếtquả.
- Chờla-lead/QA review N01/nhãncriticalD02 và cảbảng; chưa tuyênbốG2đạt. Chưa cóviệc code/runtime đượcgiaoPO.

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check --stat 2e83227
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show 2e83227:docs/spec/t4.36-g2-04-review.md
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```
