# Bàn giao la-po

Cập nhật: 2026-10-22 21:00:41 +0700.

## Đang làm và tiến độ

- T4.15 (`374e484`) review đạt, gộp main1adceb5. QA chạy lại16lượt bằng promptmới.
- T5.3 xong đặc tả, chuyển review: `c341a16b86b1f83120fcf19b993676bf94af0157`.
- Nhánh la-po, đã merge main fast-forward tới `da1a819` trước làm; chỉ thêm `docs/spec/observe-mode.md` (168dòng). Worktree sạch, không gộp main/push.

## Nội dung bàn giao

- Chỉ docs, toàn bộ ngưỡng/mặc định/ngoại lệ mới ghi ĐỀ XUẤT CẦN DUYỆT, không nhận là quyết định hay code đã có.
- Gating: active, observeon, visionon, nguồn hợp lệ, trang hiện, đề xuất listenon; không xin/call/phát khi người dùng nói/đangchờ5s/STT/draft/lượt hỏi/TTS bận. Im5s sau người dùng và nghỉ10s sautrợlý, hủy việcquan sát khi có lượt hỏi, đóng an toàn theo contract.
- Dùng nền soảnh xám80px/>24độsáng hiện có; phân biệt upload1%/đổiliêntục3s với quan sát. Đề xuất observe đổi≥8%, hoặc đổi≥1% và một ô4×4≥25%; ổn định2s qua2khoảng; nghỉ nhóm60s, nghỉ phát180s; pending mới nhất≤120s, mốc baseline đầu không gọi.
- request reasonobserve tốiđa2/nhóm,24/60phút (lần2chỉ xác nhận trướcTTS khi cần); unchanged hợp lệ xác nhận ảnh đã đổi từ baseline quan sát, không tạo cớ gọi lại cùngảnh. Dùng snapshot đã phục vụ lượt hỏi thì coi đãxửlý. Thiếu metadata stable/vùngđổi không giả có.
- Lỗi/cảnhbáo đáng nhắc; cuộn/gõ/con trỏ/thayđổithường giữim. “Kẹt90s” chỉ khi có thayđổi chưa xửlý/dấuhiệuvướng cònTTL, không gọi địnhkỳ ảnh đãchấmim; muốnstaticreminder phải sửaL-13.
- Haiku4.5, đề xuất1attempt/khônghedge/retry/Sonnet, max128outputtoken. Promptchung+bốnhồsơ (1008/1056/1012/1013byte≤1600), JSON im/noi +dau_hieu+cau; caunói≤12từ/160ký tự, tốiđa1câu, khôngmarkdown/backtick/hứatựlàm. Chỉ TTS câu sauJSON/gating, không phátJSON.
- Trần12Haiku/6TTS/24frame trên60phúttrượt, poolobserve400đ gồm20đ/LLM+25đ/chuỗiTTS;12×20+6×25=390đ, chỉ phân bổ không phải giáshop. 400làphầncon trong7000đ/giờ tổng, ngày20000đ giữnguyên; tínhreserve/unknown/hủy, khôngreset khiđổi tab/hồsơ/tắt bật/nốilại, restartchưabiếttiềnthìkhôngcall.
- Có nút Tự quan sát riêng, mặcđịnhtắt, không tự bật micro/nhìn, pause/stop≤0.5s, hủy/bỏkếtquảmuộn, khônglưuảnh/logchữ/nguồnnhậnmới.
- OBS-A..E: quyền/điềukhiển,40camodel(5dương+5âm/hồsơ;18/20dương,20/20âm,0bịachi tiếtquantrọng), trần tiền/sốlần, độtrễobserveđềxuất≤6s từobserve_eligible cộngroundtrip, phiên60phúttổng≤7000. Không gán turn_finalgiả; đo20lầnphátchia nhiềukhunggiờkhôngphátrần6/h.
- O01–O17 lànhómcatestđềxuấtdùngfixtureG2+nguồntựtạobổsungdoQA, khôngnhậnđãcóảnh/40ca/chạytest.
- Mục8gomQ1mặcđịnh/chủđộng/listen;Q2ngưỡng/tầnsuất/tiền/nohedge;Q3kẹttrênảnhđứngyên;Q4ngưỡngnghiệmthumới. Leadcầnchốtmetadata/control/quỹgiờvớibrain/frontend; tênfield/configchưacóhiệulực.

## Đã kiểm tra gì

- Đọc PLAN GĐ3, decisionsL-11/13/19/21/22/26/27, websocket/frame và brain contracts, cấu hình hiện tại, phép soảnh cục bộ, acceptance và READMEfixture.
- Python kiểm UTF-8/newline/khoảngtrắng, cấu trúcbảng/fence/link, promptbốnhồsơ≤1600byte, JSONmẫuhợp lệ/câu12từ, sốhọc390≤400<7000<20000, đủO01–17/OBS-A..E/Q1–4, nguồnhìnhG2đangcó.
- git diff --cached --check và git show --check đạt, worktree sạch, đúng1tệp mới.
- Không viết/chạy codechức năng, không API/key/server/browser/thuâm/đổithiếtbị/service. Chưa chạy batest điều khiển/model/âmthật; chưa có sốđo nghiệmthu. Chi phí phầnviệc0đ.

## Lệnh kiểm tra lại

```bash
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --check c341a16b86b1f83120fcf19b993676bf94af0157
git -C /home/duckcy/work/live-assistant/.worktrees/la-po show --stat c341a16b86b1f83120fcf19b993676bf94af0157
git -C /home/duckcy/work/live-assistant/.worktrees/la-po status --short --branch
```

## Bước tiếp theo

- Gửi hash la-lead review/gộp và gomQ1–4 cho chủdựán; không bật quan sát trước duyệt/tích hợp.
- Sau chốt, frontend/brainchốtcontractmetadata/nút/quỹ; QAchuẩnbịfixture/đápán và tách testgiả/model/loa, giữ các mục chưađo.
