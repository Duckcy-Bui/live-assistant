# G2 BÙ — kịch bản ngắn cho chủ dự án

**T5.80 — buổi bù chưa chạy; dự kiến 10–15 phút.** Soát trạng thái theo **main `378d2fb`, ngày 23/10/2026**. T5.83 đánh dấu thẻ, T5.81 đọc hội thoại, T5.89 kiểm drain và công cụ hậu kiểm `4b474d5` đã gộp; source/unit/fixture **không thay nghiệm thu giao diện, clipboard, cửa sổ hoặc loa/micro thật**. QA chuẩn bị trước, không bỏ thẻ/cắt câu để ép giờ. **Không đọc lại WER: đã đạt 9,5%.** Chỉ bắt đầu khi lead xác nhận bản chạy, GO và trần riêng; kịch bản không cấp quyền chạy thử.

1. **QA chuẩn bị.** Tạo thư mục mới `data/acceptance/g2-retake-<mốc>/` quyền **0700**, tệp hội thoại rỗng quyền **0600** (`hoi-thoai.json` để dán bản JSON từ trang); không ghi đè buổi cũ. Đặt [30 thẻ/đáp án](../../tests/fixtures/g2/owner-turns.csv) và bảng đánh dấu ngoài cửa sổ chia sẻ. Ghi hash app/config/bộ mẫu. **Trước usage-before**, lead/QA theo [checklist pre-GO](../../bench/G2-RETAKE-PRE-GO-CHECK.md) xác nhận không còn request/drain cũ và reserved toàn ledger/mọi ngày bằng 0; unknown đã kết thúc vẫn giữ tiền. Không tạo baseline mới rồi dùng `--since` để loại tồn cũ và tuyên bố sạch. Sau cổng này mới chụp usage-before theo GO và [kịch bản đầy đủ](g2-owner-session.md). Dự trù **30 thẻ + 2 câu phụ con trỏ + 2 nghĩ kỹ + 1 câu thử Hủy**.

2. **Kiểm micro 50%.** Xác nhận đúng micro, ghi `capture_volume`; giữ thiết bị/vị trí. **Tắt máy chủ app trước khi đo click.** Không đọc WER lại.

3. **Đo click loa–micro trước hỏi đáp.** Theo [bench/calibration](../../bench/calibration/README.md), chủ dự án chạy lệnh lead cung cấp; agent không tự mở Firefox có giao diện:

   ```sh
   cd ~/work/live-assistant && (timeout 600 python3 -m http.server 8776 --bind 127.0.0.1 --directory bench/calibration >/dev/null 2>&1 &) && firefox http://127.0.0.1:8776/
   ```

   Dùng **127.0.0.1**, không dùng `localhost`. Bấm **Đo 5 click bằng thiết bị thật**, cho phép micro: mỗi lần bấm phát **5 click, khoảng 15 giây, chờ tới khi hiện kết quả**. Chép JSON vào `calibration.json` quyền **0600**. Theo README của bản trên, mẫu hợp lệ cần **PSR ≥8 và correlation ≥0,15**; `no_noise_floor` làm PSR của mẫu đó **null**, không coi là mẫu đạt. Cần ít nhất **3/5 mẫu đạt** mới có trung vị `device_roundtrip_ms`; thiếu thì tổng **null**, không chọn một mẫu đẹp hay nhập 0. Nếu **`weak_match`**, tăng **loa** một nấc rồi đo lại, giữ micro **50%**; không trộn các lần đo. QA/voice đối chiếu thiết bị, vị trí và xử lý âm AEC/NS/AGC với phiên; `conditions_match_session` mặc định null, không tự coi AEC-off khớp AEC-on. Khác điều kiện thì chưa đủ bằng chứng L-21; số giả không thay đo thật. Đóng trang đo để trả micro.

4. **Chọn CỬA SỔ viewer.** Mở app bản đã chốt, chọn hồ sơ **Chung**. Mở `tests/fixtures/g2/viewer.html` trong cửa sổ riêng. Bấm **Chia sẻ cửa sổ**; ở GNOME chọn **Cửa sổ / Window**, đúng ảnh/tiêu đề viewer, tránh toàn desktop/Màn hình. [Nhắc cả màn hình](ui-copy.md#24-nhắc-khi-chọn-cả-màn-hình) **đã có từ T5.78 (`556dc56`)**: chỉ nhắc, không chặn lựa chọn nguồn. **Khung G2 `?do_g2=1` đã có trên main**: chỉ chặn xác nhận thẻ khi `displaySurface=monitor`; phải chọn lại cửa sổ viewer. `mediaSource=screen` trên Wayland là **chưa rõ**, không khẳng định cả màn hình hoặc chặn xác nhận. Lời nhắc chia sẻ chung vẫn không chặn chọn nguồn. Mở **Đo đạc → Nguồn**, đọc cho lead dòng báo loại (ví dụ “Cửa sổ (theo mediaSource)” hoặc “screen theo mediaSource, chưa rõ”); kiểm khung mới chỉ chứa mẫu. Nếu trình duyệt không báo loại nguồn, khung G2 chỉ cảnh báo, vẫn cho xác nhận; tự kiểm đã chọn đúng cửa sổ viewer, không coi cảnh báo là đã xác nhận nguồn. Bấm **Bắt đầu**, cho phép micro; QA ghi **mọi SID của buổi**; welcome tạo SID mới thì giữ cả SID cũ và mới, căn giờ ping, đối chiếu click và kiểm câu riêng tư TTS đúng chuỗi thật.

5. **Hỏi đủ 30 thẻ trong một phiên khoảng 10 phút.** Theo đúng ảnh/`previous_image`/`setup` của CSV. Ngay mỗi câu, QA đối chiếu mã **vừa hỏi**, giờ và **SID + turn thật**; kiểm trước khi qua thẻ tiếp. Chưa có turn thì để chờ, **không đoán theo thứ tự**. Câu hỏi thêm ghi riêng; chỉ đặt mapping `confirmed=true` sau đối chiếu. Chờ trợ lý nói xong; ghi cách gửi: im lặng/xong/hết/Enter/Space. Để gửi ngay bằng lời, ngừng một nhịp rồi nói rõ “Xong.”, sau đó im; chưa thấy gửi thì bấm **Gửi ngay**.

   **T5.83 đã gộp, theo lead chốt 15:13:** mở trang app với `?do_g2=1`. QA chuẩn bị mã buổi; **chủ dự án chọn mã trong nhóm “30 thẻ chính”, bấm “Xác nhận thẻ” trước khi nói**, đợi xác nhận thành công khớp yêu cầu; kiểm **“Đã đánh dấu câu tiếp”** rồi hỏi (mã được ẩn sau xác nhận, QA đối chiếu trong log/JSON). Không đọc mã vào micro. Nhãn **chỉ dùng một lần**: lúc bắt đầu nói (`speech_start`), máy chủ gắn vào SID/turn rồi bỏ nhãn chờ; các bản soạn lại của cùng lượt vẫn giữ nhãn đó. QA kiểm lượt đã nhận nhãn rồi mới tích bảng. Câu tiếp phải xác nhận mới; không tự chuyển thẻ. **Lượt bị bỏ/hỏi lại:** giữ bản cũ, chọn/xác nhận lại với `card_attempt_id` mới. Mất kết nối/welcome mới/phiên mới cũng xác nhận lại. Chọn nhầm trước khi nói thì bấm **Bỏ nhãn**, đợi ACK mới coi đã bỏ; không đổi nhãn lịch sử. Mã/đáp án nằm ngoài viewer, không vào prompt.

   **Luôn chọn thẻ và bấm Xác nhận thẻ TRƯỚC khi nói.** Nếu tiếng ồn bị nhận thành chữ và dùng mất nhãn, câu hỏi thật tiếp theo sẽ thành **UNMARKED**. Khi đó chọn lại thẻ, **xác nhận lần mới rồi hỏi lại**; không gắn nhãn ngược cho câu thật hoặc lấy lượt tiếng ồn làm thẻ đã hỏi đúng. QA giữ cả lượt ồn, câu UNMARKED, lần hỏi lại và tiền phát sinh để đối chiếu; không chuyển nhãn cũ sang câu mới.

   **UNMARKED = chưa có nhãn:** giữ lượt và số đo/tiền có được, **chưa chấm theo thẻ**, không đoán từ thứ tự hay nội dung. Không cộng vào số thẻ đủ/đúng, không tự đánh sai nội dung; còn thiếu thì chưa đủ 30 thẻ. Nhãn xung đột hoặc nhiều lượt chung một marker/attempt phải để QA xác minh, không chọn lượt đẹp nhất. [Bản chốt lượt phụ và các phần cần kiểm thật](t5.83-card-mark-draft.md); [câu chữ mục 25](ui-copy.md#25-đánh-dấu-thẻ-nghiệm-thu-g2-t583).

   | Vòng | QA đánh dấu từng thẻ đã hỏi và đã gắn lượt |
   |---|---|
   | 1 | ☐ R1-A · ☐ R1-B · ☐ R1-C · ☐ R1-D · ☐ R1-E · ☐ R1-F · ☐ R1-G · ☐ R1-H · ☐ R1-I · ☐ R1-J |
   | 2 | ☐ R2-A · ☐ R2-B · ☐ R2-C · ☐ R2-D · ☐ R2-E · ☐ R2-F · ☐ R2-G · ☐ R2-H · ☐ R2-I · ☐ R2-J |
   | 3 | ☐ R3-A · ☐ R3-B · ☐ R3-C · ☐ R3-D · ☐ R3-E · ☐ R3-F · ☐ R3-G · ☐ R3-H · ☐ R3-I · ☐ R3-J |

6. **Ở C, kiểm con trỏ X→Y→X.** Tại **R1-C**, rê tới **X = Tạm dừng nhìn** trong ảnh, hỏi câu C. Chờ xong, rê sang **Y = Bắt đầu**, hỏi vị trí; rồi về **X**, hỏi lại. Hai câu sau là **lượt phụ**, ghi SID/turn/đáp án riêng, không lấp thẻ khác. Giữ nội dung yên, không bấm nút; QA kiểm khung mới và lời đáp cả ba vị trí. Mũi tên vàng vẽ sẵn không phải con trỏ thật; `with_frame=true` không chứng minh ảnh mới. **R2-C/R3-C** vẫn theo CSV.

   **T5.83:** câu đầu chọn thẻ chính **R1-C**; hai câu sau chọn **Lượt phụ → Con trỏ sang Y (sau R1-C)** (`cursor_y`) rồi **Con trỏ về lại X (sau R1-C)** (`cursor_x_return`). Mỗi câu xác nhận riêng, đợi ACK trước nói; sau bấm trên app phải đưa con trỏ trở đúng đích trong viewer. Không dùng lại nhãn R1-C, không cộng lượt phụ vào 30 thẻ.

7. **QA ghi độ trễ L-21:** **`playback_start_ms − turn_final_ms + device_roundtrip_ms`**, ghép mapping đúng với log và click. Giữ thêm số từ `speech_end_ms`, lượt chậm/mất câu, nhãn đo thật/ước tính/thiếu và độ bất định căn giờ. Không cộng outputLatency lần nữa; thiếu click hợp lệ thì số `final→playback` chưa phải L-21.

8. **Thêm 2 lượt nghĩ kỹ.** Dùng ảnh/đáp án B chọn trước: một câu **“Nghĩ kỹ…”**, một câu **“Nghĩ kĩ…”**, kết thúc bằng xong/hết. QA ghi riêng, kiểm chữ nhận được/model thực và L-21 **≤10 giây**; không trộn vào 30 lượt thường **≤6 giây**.

   **T5.83:** lần lượt chọn lượt phụ **Nghĩ kỹ** (`think_ky`) và **Nghĩ kĩ** (`think_ki`); xác nhận/đợi ACK trước từng câu. Vẫn phải nói lời yêu cầu nghĩ kỹ/kĩ; nhãn đo không tự chọn model hoặc sửa prompt.

9. **Tạm dừng / Hủy / Dừng.** Tạm dừng nghe, nói câu mẫu: không thành yêu cầu; tiếp tục nghe. Tạm dừng nhìn, đổi ảnh: không gửi khung mới; tiếp tục rồi kiểm khung mới. Hỏi **một câu phụ**, khi trợ lý nói bấm **Hủy câu trả lời/Esc**: ngừng lời, giữ phiên. Cuối cùng **Dừng phiên**: dừng nghe/nhìn/phát/chia sẻ, chặn gọi mới. QA ghi mốc/lỗi; không cắt câu của 30 thẻ để thử Hủy.

   **T5.83:** chọn **Lượt phụ → Thử Hủy câu trả lời** (`cancel`), xác nhận/đợi ACK rồi mới hỏi câu để thử Esc. Chọn mục này chỉ gắn nhãn, không tự hủy. Trước câu thử lúc tạm dừng nghe, bảo đảm không còn nhãn chờ: nếu cần bấm **Bỏ nhãn** và đợi ACK. **Bỏ nhãn khác Hủy câu trả lời/Dừng phiên**; không xóa nhãn của lượt đã mở.

10. **Giữ hội thoại trước khi đóng trang.** Dùng bản JSON từ trang, giữ lời hai bên, dấu bị ngắt và lượt lỗi cùng mã thẻ/SID/turn. **Chỉ lưu trong máy, không commit hoặc gửi chat công khai.** Log turns không có chữ nên không thay hội thoại; thiếu lời để chấm thì độ đúng **UNRUN**.

   **T5.83:** bấm **Chép hội thoại (JSON)**, dán nguyên vào `hoi-thoai.json` **QA đã tạo sẵn, file thường 0600, không symlink**, rồi lưu. Chủ dự án chủ động bấm; QA kiểm quyền và ghim hash, không ghi đè buổi cũ. Giữ SID/turn/role/text và nhãn thẻ/lượt phụ; user lấy bản final, assistant lấy `assistant_done.text`, không thay bằng stream hoặc viết nốt câu bị ngắt. Chữ đã chép không chứng minh loa phát đủ: QA đối chiếu ACK/mốc/lỗi riêng. Nếu clipboard lỗi và trang hiện ô JSON chọn sẵn, bấm **Ctrl+C** rồi dán/lưu; giữ trang mở tới khi kiểm file. Không text vào log vận hành/commit. QA đã báo tạo tệp cho buổi dự kiến `data/acceptance/g2-retake-20261023-151617/hoi-thoai.json`; xác nhận lại đúng buổi trước dùng.

11. **QA chốt sau buổi — T5.89 đã có trên main `143e7eb`.** Sau **Dừng phiên**, ghi mốc xác nhận dừng/lần tách cuối, giữ máy chủ chạy để request đã gửi đọc nốt. QA kiểm mọi request/SID của buổi, kể cả phiên đã đóng, bằng [T5.89](../../bench/T5.89-README.md) hash **`90d086b71688cb12e9d769db399ff725a13fc306`**. Lệnh mẫu dưới đây **chỉ dùng theo GO từ cây chính `/home/duckcy/work/live-assistant`**, QA thay biến/`BUOI` bằng nguồn **đúng buổi**, không chạy lệnh này từ việc viết docs:

   ```sh
   CUDA_VISIBLE_DEVICES= .venv/bin/python -m bench.drain_check \
     --ledger server/brain/runtime-data/ledger.sqlite3 \
     --trace "$TRACE_SNAPSHOT" --trace-sha256 "$SHA_TRACE" \
     --turn-log "$TURNS_SNAPSHOT" --turn-log-sha256 "$SHA_TURNS" \
     --session-id "$SID" --since "$USAGE_BEFORE_AT" \
     --out data/acceptance/BUOI/drain-check-01.json
   ```

   `$USAGE_BEFORE_AT` là `at` có múi giờ trong usage-before; trace/turn-log là snapshot đã ghim SHA. Nhiều phiên thì lặp `--session-id`; nhiều file thì lặp cặp `--trace`/`--trace-sha256` hoặc `--turn-log`/`--turn-log-sha256` cùng thứ tự. Nếu cần gán TTS/NULL đã xác minh, thêm **vào cùng lệnh** `--cohort data/acceptance/BUOI/request-cohort.json --cohort-sha256 "$SHA_COHORT"`; không tự gán để cổng qua. JSON đầu ra mới 0600, không ghi đè.

   **Exit 0 + `CLEAN_AT_SNAPSHOT`** mới xác nhận cổng sạch ở snapshot đó: pending rỗng, reserved trong phạm vi bằng 0, không còn UNASSIGNED/thiếu chứng cứ/xung đột. **Exit 3/BLOCKED:** giữ report, đợi drain và chuẩn bị snapshot/hash/output mới; **exit 2:** nguồn/schema/SHA không hợp lệ, chưa có kết luận sạch. Đây là cổng **hậu kiểm theo phạm vi buổi**, không thay cổng pre-GO bước 1: reserved có từ trước baseline được liệt kê riêng, không chặn cổng hậu kiểm này; NULL chưa gán vẫn tính tổng và chặn. Report giữ giờ kiểm, ID/trạng thái/tiền và logical SHA của ledger, không chỉ hash file SQLite khi có WAL.

   **Công cụ hậu kiểm một lệnh đã gộp `4b474d5`:** xem [G2-RETAKE-AFTER](../../bench/G2-RETAKE-AFTER.md). Chỉ `--live` khi có GO/manifest SHA/trần đúng buổi; công cụ kiểm gate, đợi xác nhận shutdown rồi mới thử một GET after và đối soát/đọc số. Không chụp GET after tay lần nữa nếu dùng chuỗi này. **Bản đầu chỉ một SID**; nếu có SID mới, báo lead, dùng T5.89 nhiều SID và readers theo từng SID, giữ tiền/cohort toàn buổi; không bỏ phiên cũ để qua gate. Fixture/dry-run không phải kết quả thật.

   Khi cổng sạch và vẫn dừng sinh request mới, QA mới **tắt đúng launcher, đợi dọn worker → chụp usage-after/ledger cùng phạm vi theo GO → đối soát ±10% gồm unknown**. Cổng sạch không tự chứng minh shop hết cập nhật hoặc G2-03 đạt; không thay bằng ACK nói xong/đợi đủ giây. Không tự kill/sửa khoản giữ chỗ/tăng timeout/gọi thêm usage để ép đạt. Lập bảng từng request và 7 nhóm lý do từ report, tách recovered-known và tồn trước baseline; giữ cả report BLOCKED. Điền [mục 8 báo cáo](g2-result.md#8-buổi-g2-bù--khung-riêng-chưa-chạy), không đổi số buổi cũ. WER giữ mốc cũ; 30 thẻ Chung không thay bộ 20 hướng dẫn/10 giới hạn riêng.

**Lần soát này: chỉ docs, 0đ; chưa chạy đo click, mở app/Firefox, dùng GPU hoặc gọi API.**
