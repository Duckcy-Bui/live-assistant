# Bàn giao la-ui-2 — la-qa làm thay cho la-frontend

**Xong phần độc lập; C03 mini vẫn BLOCKED chờ quyết định enum của la-lead.**
Chỉ code và unit CPU theo PO điều phối19:02. Bắt đầu snapshot19:06:32; chốt code
**19:17:11**, báo cáo **2026-10-23T19:19:19+07:00**, sớm hơn hạn dừng20:45.
Không gộp main, không duyệt thiết kế hoặc cấp GO.

Nhánh `la-ui-2`, worktree `.worktrees/la-ui-2`, baseline
`425bec0029f29c88bf09b01c317340d2c562718f`; codeHEAD **`246c18b6a4620bf98641b17dc3a3b9daed68f5f4`**.
Đọc handoff/status frontend và audit/câu chữ từ `4778f117badac2af7180837c4fa6ddba086a515f`;
C12 đọc `edc50ab61a0ddfcc9a46e5c7bbc7805d9ed68822` bằng git show, không pick docs.

## Giữ WIP và phân biệt tác giả

Năm file `web/app.js`, `cost-table.js`, `index.html`, `mic-level.js`, `mini-bridge.js`
đã có WIP của frontend trước khi QA vào. **Không nhận đó là mã mới QA.** Snapshot
nguyên byte từng file, binary/full-index diff, diff index (rỗng) và metadata `.venv`
tại `/home/duckcy/work/live-assistant/.worktrees/la-qa/.scratch/frontend-takeover-20261023-1906`. Không reset/stash/clean/xóa. `.venv` vẫn là symlink `../../.venv`.

- Diff WIP gốc SHA256: `52bf8fcaf2dfe6e5f2a07af1b33243929d78d5a03b7e35a3ff4e2e9df964e9b9`.
- Manifest SHA256: `103c6fbb83ac4b81cc168f806bd47f350e04faa98c12045d0a12d7437a688d5c`.
- Commit C03 chỉ lấy hai hunk riêng, giữ WIP khác unstaged. Đối chiếu diff bỏ hunk-offset/
  blobheader khớp nguyên WIP trước và sau commit C03, normalizedSHA
  `0ac74508d29b3eeb03a41bc5fa0528cf94902f3c297249240b93e7c7def98b98`.
- Sau đó kiểm từng nhóm WIP, hoàn thiện chỗ còn thiếu rồi commit riêng có ghi nguồn
  frontend. WIP đã được đưa vào các commit sau kiểm, **không còn WIP code unstaged**;
  bản gốc vẫn trong snapshot. `.venv` là untracked duy nhất, giữ nguyên.

## C03

`9dc88cbee048e27f3eb947d30683c7c93877838e`: phần retry hết20lần thôi hứa “Đang thử”.
Dùng cờ phản ánh vòng thử thực, finally vẽ lại dải/ô Nghe và phát trạng thái. Chữ hết thử
đúng4778f11. Tối đa20attempt, chờ3s giữa19lần; không thêm lần21. Lần lỗi sau khi có stream
cũng dọn stream dở, không mời “Đang nghe”. Phục hồi giữ lựa chọn tạm dừng; Dừng phiên thì
không mở tiếp. Bắt đầu lại không mắc số đếm20 cũ.

**C03 mini chưa đóng.** Giá trị `nghe` hiện chỉ dang_nghe/tam_dung. QA đề xuất thêm
chua_san_sang; PO đã xác nhận đây là mở rộng contract và không duyệt thay lead. Không
đổi enum, không gán tam_dung để che lỗi. Khi main thiếu stream, mini vẫn có thể nhận
trạng thái nghe cũ; đây là giới hạn còn mở, không tuyên bố cả C03 đạt. Lead quyết contract
rồi frontend/agent được giao mới nối producer/allowlist/tiêu đề và kiểm tương ứng.

## Mười P3 trong audit

| Mã | Kết quả và nguồn |
|---|---|
|C04|Có sẵn trong baseline từ4e08bce: số1500→1,5/2000→2. QA chỉ chạy unitso-giay; không nhận là sửa mới.|
|C05/C08/C13|`c50e8b7a7e41ce58f4eea560ce7c24e2dd3019f3`: kiểm WIP tooltip gửi bằng lời/model không hứa chắc/nhật ký35,5%, export phanTram; thêm unit.|
|C06/C07|`cbcf70f821af1e77af670e40780eff1f41cf5d4f`: kiểm WIP loại nguồn từ metadata và thẻ hồ sơ ACK; QA hoàn thiện mini đọc hồ sơ đã ACK thay ô chọn đang chờ. Không đổi field.|
|C09|`122326ef5d61f5702011b226eb54c9baef739ad1`: kiểm/hoàn thiện WIP Nhật ký khung/lý do bằng lời; giữ chữ đóng khi đang nạp, không rawerror.|
|C10|`671bec33d0496ccc9dcd3851e3a063022d8b675c`: hoàn thiện WIP viết tắt TP. HCM/TS./Q.…; bỏ đoán mọi chữ hoa đơn vì làm hỏng ca cũ A. B.→A. B.; sau sửa A. là câu đầu. Không diễn giải lại chữ model, giữ160 và nhãn ngắt riêng.|
|C11|`d8367ae8ac1b8f4d1ae92c46176992bc43c39116`: kiểm nguyên WIP chú thích nguồn dự phòng theo cờ true ở các dòng đang hiển thị; không suy tên model hay cộng lại tiền.|
|C12|`246c18b6a4620bf98641b17dc3a3b9daed68f5f4`: hoàn thiện WIP chỉ log sauACK, xét đủheadphones×barge_in bằng bốn câu PO chốt edc50ab. TrướcACK chỉ ghi đã yêu cầu/chờ, không đổi features hoặc điều kiện nhãn nói chen.|

## Unit CPU và giới hạn

| Nhóm | Kết quả | Thời gian |
|---|---:|---:|
|mic-recovery|6PASS|50,89ms|
|ui-copy-basics + mic-level|7PASS|59,68ms|
|ui-source-profile + share-warn|5PASS|53,27ms|
|mini-abbreviations + mini|30PASS|121,01ms|
|mini-log-copy|3PASS|49,13ms|
|cost-fallback-copy + cost-table + gioi-han|16PASS|26,78s|
|audio-device-copy|5PASS|50,24ms|
|so-giay (baseline)|1PASS|51,48ms|

Lệnh từng nhóm: `CUDA_VISIBLE_DEVICES= node --test web/tests/<tên>.test.mjs …` trong
worktreela-ui-2. VM chạy chính handler/hàm chọn chữ app với DOM/timer giả; không import
app để mở thiết bị. Testmini dùng kênh giả và BroadcastChannel Node, PiP/window giả.
C11 có thêm ca cũ3000dòng trong gioi-han nên riêng ca đó mất26,73s CPU; không lặp lại hoặc
chạy cả bộ nặng. Trước sửa C10, một unit câu đầu gốc FAIL như trên; giữ kỳ vọng gốc,
không sửa test để chấp nhận hồi quy.

Không GPU/API/key thật/worker/cổng877x hoặc cổng khác/Firefox/smoke/model/âm thanh thật.
Chưa xác nhận render, Tab, a11y hoặc smoke sau các sửa này; chỉ giữ ID/cơ chế từ mã và
unit. Lead/frontend review và cấp quyền thử tiếp sau quota; **không tự chạy** theo lệnh
smoke trong handoff cũ. Chưa suy nghiệm thu UI/G2/G3.

[Tệp bàn giao/SHA](results/UI-COPY-LA-UI-2-TAKEOVER.json) giữ snapshot gốc, commit, SHA
nguồn12file và kết quả từng lần unit. Các commit đều ghi “làm thay cho la-frontend”.
Đã ghi status/handoff của cả frontend và QA ở cây chính; PO nhận hash thật. Không chờ
tới20:45 để sửa tiếp, dừng phần được giao ngay sau bàn giao này.
