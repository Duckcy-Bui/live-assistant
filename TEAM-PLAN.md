# Kế hoạch team agent cho Live Assistant (BẢN CHỐT v2)

Chốt ngày 22/10/2026 theo lời chủ dự án: "chốt team agent này… làm liên tục không ngừng nghỉ đến khi xong dự án". Áp dụng cho `~/work/live-assistant/`, đi kèm `PLAN.md`.

## 1. Nguyên tắc chung
1. **Gọn và nhanh.** Chỉ giữ những cổng thật sự cần. Không có nghi thức pin hay ACK như team NestWidget. Quy tắc D-26 của NestWidget **không áp dụng** ở đây.
2. **Chốt giao diện giữa các module trước, rồi làm song song.** Mỗi agent sở hữu một thư mục riêng và không sửa code của người khác.
3. **"Xong" phải có bằng chứng**: test pass, số đo độ trễ và chi phí, ảnh hoặc log.
4. **Chủ dự án chỉ duyệt 4 thứ:**
   - bản thiết kế;
   - giới hạn tiền API khi dev;
   - bất cứ thứ gì gửi dữ liệu ra ngoài máy;
   - nghiệm thu từng giai đoạn.
5. Thời gian trong báo cáo lấy từ `date`, không ước lượng.
6. **Làm liên tục cho tới khi dự án xong** (giai đoạn 4 đã được nghiệm thu). Chỉ dừng khi:
   - chủ dự án bảo dừng;
   - chạm trần tiền API;
   - gặp sự cố an toàn.

## 2. Đội hình: 7 agent

Cập nhật **23/10/2026 lúc 16:06**: la-lead, la-voice và la-frontend đã về **Claude Code**, lead ở **w1:pH**. Tiếp tục gửi theo tên agent `la-lead`.

**Kiro là công cụ dự phòng khi Claude hết quota:** có thể chuyển sang `kiro-cli` (`claude-opus-5.5`, effort max) để tiếp tục phần việc được giao. Trước khi chuyển ghi handoff đầy đủ: đang làm gì, hash/bằng chứng đã có, phần còn thiếu, bước tiếp và lệnh kiểm; giữ status ở cây chính. Khi quay lại, **resume đúng phiên Claude cũ**, đọc handoff/commit mới rồi tiếp tục; kiểm có output mới. Vai trò và cặp dự phòng ở bảng giữ nguyên.

| Agent | Vai trò | Sở hữu | Công cụ / model | Dự phòng khi hết quota |
|---|---|---|---|---|
| **la-lead** | Điều phối, kiến trúc, review, gộp code, báo cáo chủ dự án, **kiểm tra team mỗi 10 phút** | `docs/architecture.md`, `docs/contracts/`, `TASKS.md`, gộp vào `main` | Claude Code · Opus 5.5 · high | **la-po** làm lead tạm thời |
| **la-po** | Yêu cầu, tiêu chí nghiệm thu, câu chữ tiếng Việt, prompt hồ sơ việc, kịch bản thử | `docs/spec/`, `profiles/` | Codex · GPT-6.1 Sol · high | la-lead |
| **la-voice** | VAD, faster-whisper trên GPU, TTS, tiếng vọng, nói chen, đọc từng câu | `server/voice/` | Claude Code · Opus 5.5 · high | **la-brain** |
| **la-brain** | Adapter nhà cung cấp, chọn model nhẹ hay nặng, bối cảnh, tóm tắt, trí nhớ, đồng hồ chi phí | `server/brain/`, `config/` | Codex · GPT-6 Astra · high | **la-voice** |
| **la-frontend** | Trang Firefox: getDisplayMedia (cửa sổ + con trỏ), micro, WebSocket, lấy khung hình khi màn hình đổi, giao diện | `web/`, `server/app/` (L-02) | Claude Code · Opus 5.5 · high | **la-qa** |
| **la-qa** | Test tự động, đo độ trễ và chi phí, rà riêng tư và bảo mật, nghiệm thu | `tests/`, `bench/` | Codex · GPT-6.1 Sol · high (max khi rà bảo mật) | **la-frontend** |
| **la-verify** | Kiểm thử E2E trên trình duyệt (dùng nguồn hình và âm giả), soi lỗi hiển thị, review chéo diff khác họ model; ở GĐ5 nghiên cứu Gemini Live | `tests/e2e/`, `reviews/` | Antigravity (agy), pane w1:pN | la-qa |

- Ghép cặp dự phòng **Claude ↔ Codex** để khi một bên hết quota, bên kia gánh thay.
- **agy chỉ kiểm tra và review, không sở hữu code chính.** Lý do: agy xếp hàng prompt trong lúc đang chạy; muốn dừng phải Escape trước.
- Không gửi key hay ảnh màn hình cá nhân cho agy, vì dữ liệu đi qua Google.

## 3. Cách làm việc hằng ngày
- **Repo:**
  - Git chạy trong máy tại `~/work/live-assistant`. Mỗi agent làm trên một worktree hoặc nhánh `la-<vai trò>`. Chỉ la-lead được gộp vào `main`.
  - Không push lên remote khi chưa được chủ dự án cho phép.
- **Trạng thái luôn nằm trên đĩa**, để agent khác hoặc agent sau khi khởi động lại làm tiếp được ngay:
  - `TASKS.md`: mỗi việc có người làm, tiêu chí "xong", trạng thái và nhánh.
  - `status/<agent>.md`: ghi 1 dòng khi bắt đầu, khi bị chặn, khi xong.
  - `handoff/<agent>.md`: đang làm gì, làm đến đâu, bước kế tiếp, lệnh test. **Cập nhật ít nhất mỗi 15 phút và trước mọi lần dừng.**
  - Commit WIP lên nhánh của mình ít nhất mỗi 30 phút.
- **Giao việc:** la-lead gửi qua `herdr agent prompt` (không dùng send-text + Enter). Sau khi gửi phải kiểm tra ô nhập đã trống.
- **Bàn giao:** gồm diff, test pass, số đo liên quan và đoạn "đã kiểm tra gì". la-lead review, la-qa và la-verify kiểm lại trên bản gộp.
- **Bị chặn:** agent ghi vào `status/` và nhắn la-lead. Chỉ la-lead hỏi chủ dự án, và gom nhiều câu vào một lần.
- **Tiền API khi dev:** trần **20.000đ/ngày** cho cả team, theo trang usage của shop. Đến 80% thì la-lead báo chủ dự án. Đến 100% thì dừng mọi gọi API thật, chỉ chạy test với dữ liệu giả.
- **An toàn:**
  - Key chỉ đọc từ `~/.config/shopaikey/live-assistant.key` (L-42/L-43; key cũ `~/.config/shopaikey/key` dùng chung với AB Slides nên không dùng), không in, không ghi log, không commit.
  - Server chỉ nghe trên `127.0.0.1`.
  - Dữ liệu test lấy từ `tests/fixtures/`, không dùng ảnh màn hình cá nhân.
  - Không `rm` file của người khác.

## 4. Giám sát liên tục và quota

### 4.1 la-lead kiểm tra team mỗi 10 phút
Mỗi vòng, la-lead làm 6 việc:
1. Đọc pane và `status/` của từng agent, phân loại: đang chạy, rảnh, bị chặn, hết quota, lỗi, treo (không có output mới quá 20 phút).
2. Agent **rảnh** thì giao ngay việc tiếp theo trong `TASKS.md`.
3. Agent **bị chặn** thì gỡ chặn, hoặc gom câu hỏi để hỏi chủ dự án.
4. Agent **treo** thì nhắn hỏi một lần. Sau 10 phút vẫn không phản hồi thì coi như hết quota hoặc lỗi và xử lý theo 4.2.
5. Agent **hết quota** thì chuyển việc theo 4.2.
6. Ghi 1 dòng tóm tắt vòng kiểm tra vào `status/lead-checks.md` (giờ lấy từ `date`).

Lịch kiểm tra có 2 lớp, để không phụ thuộc vào một phiên duy nhất:
- **Cron trong phiên la-lead** (CronCreate, mỗi 10 phút).
- **Watchdog chạy nền**: systemd user timer mỗi 10 phút, chạy `ops/watchdog.sh`. Watchdog đọc pane qua herdr và ghi `ops/watchdog.log`. Khi thấy la-lead không kiểm tra quá 20 phút, nó đánh thức la-lead, hoặc nếu la-lead đang hết quota thì đánh thức la-po làm lead tạm thời.

Khi chuyển công cụ có thể dùng timer **tạm thời** `la-lead-nhac.timer`, gọi `ops/lead-remind.sh`, để thay lớp nhắc trong phiên. Timer không phải lịch cố định hoặc dịch vụ sống qua reboot; watchdog vẫn là lớp chính. Không tự bật/tắt timer từ việc sửa tài liệu; lịch kiểm team mỗi 10 phút giữ nguyên.

### 4.2 Hết quota thì chuyển việc
- **Nhận biết:** trong output của pane xuất hiện thông báo giới hạn. Mẫu cụ thể: Claude báo "usage limit reached / resets at …", Codex báo "usage limit … try again at …", agy báo "quota" hoặc "exhausted". Watchdog và la-lead dùng cùng danh sách mẫu đặt trong `ops/quota-patterns.txt`.
- **Ghi lại:** cập nhật `status/quota.md` với tên agent, thời điểm hết quota và **thời điểm reset** nếu thông báo có ghi.
- **Chuyển việc:**
  1. Agent dự phòng (cột "Dự phòng" ở bảng 2) đọc `handoff/<agent>.md`.
  2. Nó checkout nhánh `la-<vai trò>` của agent kia, làm tiếp trên nhánh đó và ghi rõ trong commit là "làm thay cho …".
  3. Nếu cả hai agent trong một cặp đều hết quota, việc đó chờ. la-lead dồn việc khác cho những agent còn quota.
- **la-lead hết quota:** la-po làm lead tạm thời. Nó chỉ điều phối và giao việc; **không gộp code vào `main` và không duyệt thiết kế thay la-lead.**

### 4.3 Quota reset thì làm tiếp
- Đến thời điểm reset đã ghi, cộng thêm 2 phút, watchdog hoặc la-lead đánh thức agent gốc. Nếu thông báo không ghi giờ reset, thử lại mỗi 30 phút.
- Agent gốc đọc `handoff/` và các commit mà agent dự phòng đã làm thay, rồi **nhận lại việc của mình**. Agent dự phòng trả lại việc và quay về phần của nó.
- Sau khi reset phải **kiểm tra agent thật sự đã chạy**, tức là có output mới. Không được coi như đã chạy chỉ vì đã gửi prompt.

### 4.4 Tắt máy, bật lại thì tự chạy tiếp
- Một systemd **user service** `la-team.service` (bật sẵn, chạy khi đăng nhập) gọi `ops/team-up.sh`. Script này:
  1. Mở hoặc khôi phục 7 pane herdr theo `ops/team.toml`, gồm tên agent, công cụ, model, effort và thư mục làm việc. Sau khởi động lại herdr mở agent **không kèm flag**, nên script phải truyền lại đủ model và effort.
  2. Resume đúng phiên cũ: Claude `claude --resume <id>`, Codex theo id thread lưu trong `ops/sessions.json`. Script phải xử lý hộp thoại tin cậy thư mục của Claude (Down rồi Enter) và chờ Codex nhả khoá ghi thread.
  3. Bật lại watchdog timer và nhắn la-lead đọc `status/` cùng `handoff/` để giao việc tiếp.
- `ops/sessions.json` được cập nhật mỗi khi một agent bắt đầu phiên mới.
- Test bắt buộc trước khi chạy thật: khởi động lại máy một lần, và cả 7 agent phải tự quay lại làm việc trong vòng ≤10 phút mà không cần bạn đụng tay.

## 5. Lịch làm song song (khoảng 6–8 ngày làm việc)

| Mốc | la-voice | la-brain | la-frontend | la-po | la-qa | la-verify | la-lead |
|---|---|---|---|---|---|---|---|
| **Ngày 0** | | | | | | | Dựng repo, worktree, `TASKS.md`, `ops/` (watchdog, team-up, quota), **thử khởi động lại máy một lần** |
| **Ngày 0,5: GĐ0** | Cài faster-whisper, đo GPU, thử TTS tiếng Việt, VAD | Adapter shop (Claude, Gemini), streaming, quy đổi `usage` ra VND | Prototype getDisplayMedia + con trỏ + micro | Tiêu chí nghiệm thu GĐ2–4, danh sách hồ sơ việc | Khung test + bộ đo | Dựng kiểm thử Firefox với nguồn hình/âm giả | Theo dõi |
| **Ngày 1: GĐ1** | Interface voice | Interface brain | Giao thức WebSocket | Prompt hồ sơ v1 | Kế hoạch test | Review chéo thiết kế | **Gộp thiết kế → chủ dự án duyệt** |
| **Ngày 2–4: GĐ2 MVP** | VAD → STT → TTS | Gọi model kèm khung hình, đồng hồ chi phí | UI chia sẻ, bắt đầu/dừng, ô chữ, chi phí | Thử với chủ dự án | Test tích hợp, đo ≤6 s | E2E + review diff | **Nghiệm thu GĐ2** |
| **Ngày 5–6: GĐ3** | Đọc từng câu, nói chen ≤0,5 s | Chọn model nhẹ/nặng, tự quan sát, trí nhớ | Phát hiện màn hình đổi, nút tạm dừng | Tinh chỉnh câu chữ | Đo ≤3,5 / ≤5 s, ≤7.000đ/giờ | E2E hồi quy | **Nghiệm thu GĐ3** |
| **Ngày 7–8: GĐ4** | Ổn định âm thanh, tai nghe BT | Dự phòng nhà cung cấp, trần chi phí ngày | Trang cài đặt | Hướng dẫn dùng | Rà bảo mật, dùng thử 3 ngày | E2E cuối | systemd, phím tắt, **bàn giao** |
| **Sau đó: GĐ5** | | | | | | Nghiên cứu và làm thử Gemini Live | Chỉ khi chủ dự án muốn |

## 6. Mặc định đã chốt (chủ dự án đổi bất cứ lúc nào)
- 7 agent và model như bảng mục 2.
- Trần tiền API khi dev: 20.000đ/ngày.
- Được tạo git repo chạy trong máy, các worktree, 6 pane herdr mới cộng với dùng lại agy ở pane w1:pN. Được tạo các systemd user service và timer cho watchdog và cho việc tự chạy lại sau khi khởi động máy.
- Không đụng các pane riêng của chủ dự án (w1:pF, w1:pG, w1:pK, w1:p1G) và workspace w2.
