# G2 BÙ — kịch bản ngắn cho chủ dự án

**T5.80 — chưa chạy; dự kiến 10–15 phút.** Đã soát theo **main `2c40e9a`, ngày 23/10/2026**; QA chuẩn bị trước, không bỏ thẻ/cắt câu để ép đủ giờ. **Không đọc lại WER: đã đạt 9,5%.** Chỉ bắt đầu khi lead xác nhận bản chạy, các bản sửa T5.74/T5.76/T5.79/la-post-g2 đã kiểm, GO và trần tiền riêng. T5.82 đã có trong main được soát, nhưng chưa chứng minh đo loa/micro thật. **Phần đánh dấu thẻ T5.83 dưới bước 5 là nháp, chưa phải tính năng đã có.** Kịch bản không cấp quyền chạy thử.

1. **QA chuẩn bị.** Tạo thư mục mới `data/acceptance/g2-retake-<mốc>/` quyền **0700**, tệp hội thoại rỗng quyền **0600** (`hoi-thoai.json` cho nháp T5.83; hiện tại chép chữ vào `hoi-thoai.txt`); không ghi đè buổi cũ. Đặt [30 thẻ/đáp án](../../tests/fixtures/g2/owner-turns.csv) và bảng đánh dấu ngoài cửa sổ chia sẻ. Ghi hash app/config/bộ mẫu; chụp usage-before mới theo [kịch bản đầy đủ](g2-owner-session.md). Dự trù **30 thẻ + 2 câu phụ con trỏ + 2 nghĩ kỹ + 1 câu thử Hủy**.

2. **Kiểm micro 50%.** Xác nhận đúng micro, ghi `capture_volume`; giữ thiết bị/vị trí. **Tắt máy chủ app trước khi đo click.** Không đọc WER lại.

3. **Đo click loa–micro trước hỏi đáp.** Theo [bench/calibration](../../bench/calibration/README.md), chủ dự án chạy lệnh lead cung cấp; agent không tự mở Firefox có giao diện:

   ```sh
   cd ~/work/live-assistant && (timeout 600 python3 -m http.server 8776 --bind 127.0.0.1 --directory bench/calibration >/dev/null 2>&1 &) && firefox http://127.0.0.1:8776/
   ```

   Dùng **127.0.0.1**, không dùng `localhost`. Bấm **Đo 5 click bằng thiết bị thật**, cho phép micro: mỗi lần bấm phát **5 click, khoảng 11 giây cộng xử lý**. Chép JSON vào `calibration.json` quyền **0600**. Theo README của bản trên, mẫu hợp lệ cần **PSR ≥8 và correlation ≥0,15**; `no_noise_floor` làm PSR của mẫu đó **null**, không coi là mẫu đạt. Cần ít nhất **3/5 mẫu đạt** mới có trung vị `device_roundtrip_ms`; thiếu thì tổng **null**, không chọn một mẫu đẹp hay nhập 0. Nếu **`weak_match`**, tăng **loa** một nấc rồi đo lại, giữ micro **50%**; không trộn các lần đo. QA/voice đối chiếu thiết bị, vị trí và xử lý âm AEC/NS/AGC với phiên; `conditions_match_session` mặc định null, không tự coi AEC-off khớp AEC-on. Khác điều kiện thì chưa đủ bằng chứng L-21; số giả không thay đo thật. Đóng trang đo để trả micro.

4. **Chọn CỬA SỔ viewer.** Mở app bản đã chốt, chọn hồ sơ **Chung**. Mở `tests/fixtures/g2/viewer.html` trong cửa sổ riêng. Bấm **Chia sẻ cửa sổ**; ở GNOME chọn **Cửa sổ / Window**, đúng ảnh/tiêu đề viewer, tránh toàn desktop/Màn hình. [Nhắc cả màn hình](ui-copy.md#24-nhắc-khi-chọn-cả-màn-hình) **đã có từ T5.78 (`556dc56`)**: trang **nhắc, không chặn**, người dùng tự chọn lại. Kiểm **Đo đạc → Màn hình** báo Cửa sổ, khung mới chỉ chứa mẫu. Bấm **Bắt đầu**, cho phép micro; QA ghi **SID mới**, căn giờ ping, đối chiếu click và kiểm câu riêng tư TTS đúng chuỗi thật.

5. **Hỏi đủ 30 thẻ trong một phiên khoảng 10 phút.** Theo đúng ảnh/`previous_image`/`setup` của CSV. Ngay mỗi câu, QA đánh dấu mã **vừa hỏi**, giờ và **SID + turn thật**; kiểm trước khi qua thẻ tiếp. Chưa có turn thì để chờ, **không đoán theo thứ tự**. Câu hỏi thêm ghi riêng; chỉ đặt mapping `confirmed=true` sau đối chiếu. Chờ trợ lý nói xong; ghi cách gửi: im lặng/xong/hết/Enter/Space.

   **Nháp T5.83, theo lead chốt 15:13 — chỉ áp dụng sau gộp/kiểm:** mở trang app với `?do_g2=1`. QA chuẩn bị mã buổi; **chủ dự án chọn mã trong nhóm “30 thẻ chính”, bấm “Xác nhận thẻ” trước khi nói**, đợi xác nhận thành công khớp yêu cầu; kiểm **“Câu tiếp: <nhãn>”** rồi hỏi. Không đọc mã vào micro. Nhãn **chỉ dùng một lần**: lúc bắt đầu nói (`speech_start`), máy chủ gắn vào SID/turn rồi bỏ nhãn chờ; các bản soạn lại của cùng lượt vẫn giữ nhãn đó. QA kiểm lượt đã nhận nhãn rồi mới tích bảng. Câu tiếp phải xác nhận mới; không tự chuyển thẻ. **Lượt bị bỏ/hỏi lại:** giữ bản cũ, chọn/xác nhận lại với `card_attempt_id` mới. Mất kết nối/welcome mới/phiên mới cũng xác nhận lại. Chọn nhầm trước khi nói thì bấm **Bỏ nhãn**, đợi ACK mới coi đã bỏ; không đổi nhãn lịch sử. Mã/đáp án nằm ngoài viewer, không vào prompt.

   **UNMARKED = chưa có nhãn:** giữ lượt và số đo/tiền có được, **chưa chấm theo thẻ**, không đoán từ thứ tự hay nội dung. Không cộng vào số thẻ đủ/đúng, không tự đánh sai nội dung; còn thiếu thì chưa đủ 30 thẻ. Nhãn xung đột hoặc nhiều lượt chung một marker/attempt phải để QA xác minh, không chọn lượt đẹp nhất. [Bản chốt lượt phụ và các phần cần kiểm khi gộp](t5.83-card-mark-draft.md); [câu chữ mục 25](ui-copy.md#25-đánh-dấu-thẻ-nghiệm-thu-g2-t583).

   | Vòng | QA đánh dấu từng thẻ đã hỏi và đã gắn lượt |
   |---|---|
   | 1 | ☐ R1-A · ☐ R1-B · ☐ R1-C · ☐ R1-D · ☐ R1-E · ☐ R1-F · ☐ R1-G · ☐ R1-H · ☐ R1-I · ☐ R1-J |
   | 2 | ☐ R2-A · ☐ R2-B · ☐ R2-C · ☐ R2-D · ☐ R2-E · ☐ R2-F · ☐ R2-G · ☐ R2-H · ☐ R2-I · ☐ R2-J |
   | 3 | ☐ R3-A · ☐ R3-B · ☐ R3-C · ☐ R3-D · ☐ R3-E · ☐ R3-F · ☐ R3-G · ☐ R3-H · ☐ R3-I · ☐ R3-J |

6. **Ở C, kiểm con trỏ X→Y→X.** Tại **R1-C**, rê tới **X = Tạm dừng nhìn** trong ảnh, hỏi câu C. Chờ xong, rê sang **Y = Bắt đầu**, hỏi vị trí; rồi về **X**, hỏi lại. Hai câu sau là **lượt phụ**, ghi SID/turn/đáp án riêng, không lấp thẻ khác. Giữ nội dung yên, không bấm nút; QA kiểm khung mới và lời đáp cả ba vị trí. Mũi tên vàng vẽ sẵn không phải con trỏ thật; `with_frame=true` không chứng minh ảnh mới. **R2-C/R3-C** vẫn theo CSV.

   **Nháp T5.83:** câu đầu chọn thẻ chính **R1-C**; hai câu sau chọn **Lượt phụ → Con trỏ sang Y (sau R1-C)** (`cursor_y`) rồi **Con trỏ về lại X (sau R1-C)** (`cursor_x_return`). Mỗi câu xác nhận riêng, đợi ACK trước nói; sau bấm trên app phải đưa con trỏ trở đúng đích trong viewer. Không dùng lại nhãn R1-C, không cộng lượt phụ vào 30 thẻ.

7. **QA ghi độ trễ L-21:** **`playback_start_ms − turn_final_ms + device_roundtrip_ms`**, ghép mapping đúng với log và click. Giữ thêm số từ `speech_end_ms`, lượt chậm/mất câu, nhãn đo thật/ước tính/thiếu và độ bất định căn giờ. Không cộng outputLatency lần nữa; thiếu click hợp lệ thì số `final→playback` chưa phải L-21.

8. **Thêm 2 lượt nghĩ kỹ.** Dùng ảnh/đáp án B chọn trước: một câu **“Nghĩ kỹ…”**, một câu **“Nghĩ kĩ…”**, kết thúc bằng xong/hết. QA ghi riêng, kiểm chữ nhận được/model thực và L-21 **≤10 giây**; không trộn vào 30 lượt thường **≤6 giây**.

   **Nháp T5.83:** lần lượt chọn lượt phụ **Nghĩ kỹ** (`think_ky`) và **Nghĩ kĩ** (`think_ki`); xác nhận/đợi ACK trước từng câu. Vẫn phải nói lời yêu cầu nghĩ kỹ/kĩ; nhãn đo không tự chọn model hoặc sửa prompt.

9. **Tạm dừng / Hủy / Dừng.** Tạm dừng nghe, nói câu mẫu: không thành yêu cầu; tiếp tục nghe. Tạm dừng nhìn, đổi ảnh: không gửi khung mới; tiếp tục rồi kiểm khung mới. Hỏi **một câu phụ**, khi trợ lý nói bấm **Hủy câu trả lời/Esc**: ngừng lời, giữ phiên. Cuối cùng **Dừng phiên**: dừng nghe/nhìn/phát/chia sẻ, chặn gọi mới. QA ghi mốc/lỗi; không cắt câu của 30 thẻ để thử Hủy.

   **Nháp T5.83:** chọn **Lượt phụ → Thử Hủy câu trả lời** (`cancel`), xác nhận/đợi ACK rồi mới hỏi câu để thử Esc. Chọn mục này chỉ gắn nhãn, không tự hủy. Trước câu thử lúc tạm dừng nghe, bảo đảm không còn nhãn chờ: nếu cần bấm **Bỏ nhãn** và đợi ACK. **Bỏ nhãn khác Hủy câu trả lời/Dừng phiên**; không xóa nhãn của lượt đã mở.

10. **Giữ hội thoại trước khi đóng trang.** Chủ dự án chép mục **Hội thoại** vào `hoi-thoai.txt` đã chuẩn bị; QA kiểm lại quyền **0600**. Giữ lời hai bên, dấu bị ngắt và lượt lỗi. Bảng mã thẻ/SID/turn lưu riêng. **Chỉ lưu trong máy, không commit hoặc gửi chat công khai.** Log turns không có chữ nên không thay hội thoại; thiếu lời để chấm thì độ đúng **UNRUN**.

   **Nháp T5.83:** thay thao tác chép chữ bằng nút **Chép hội thoại (JSON)**, dán nguyên vào `hoi-thoai.json` **QA đã tạo sẵn, file thường 0600, không symlink**, rồi lưu. Chủ dự án chủ động bấm; QA kiểm quyền và ghim hash, không ghi đè buổi cũ. Giữ SID/turn/role/text và nhãn thẻ/lượt phụ; user lấy bản final, assistant lấy `assistant_done.text`, không thay bằng stream hoặc viết nốt câu bị ngắt. Chữ đã chép không chứng minh loa phát đủ: QA đối chiếu ACK/mốc/lỗi riêng. Nếu clipboard lỗi và trang hiện ô JSON chọn sẵn, bấm **Ctrl+C** rồi dán/lưu; giữ trang mở tới khi kiểm file. Không text vào log vận hành/commit. QA đã báo tạo tệp cho buổi dự kiến `data/acceptance/g2-retake-20261023-151617/hoi-thoai.json`; xác nhận lại đúng buổi trước dùng.

11. **QA chốt sau buổi — nháp chờ công cụ T5.89.** Sau **Dừng phiên**, ghi mốc xác nhận dừng/lần tách cuối, giữ máy chủ chạy để request đã gửi đọc nốt. QA chạy công cụ **T5.89** kiểm **mọi request/engine thuộc buổi, kể cả phiên đã đóng**: `pending=[]`, số khoản và số tiền **reserved đều bằng 0**; giữ ID/trạng thái/mốc kiểm và nguồn ledger/trace. **Lệnh T5.89 chưa có**; QA gửi lệnh mới điền, không tự suy hoặc thay bằng ngủ đủ giây/ACK nói xong. Khi cổng sạch mới **tắt máy chủ sạch → chụp usage-after/ledger cùng phạm vi → đối soát ±10% gồm unknown**. Còn pending/reserved, thiếu mốc hoặc bị kill/cancel thì báo lead/chưa đủ chứng cứ; không tự xóa khoản giữ chỗ, không gọi thêm API ngoài GO. Lập bảng **từng request unknown theo lý do**, tách request đã thu được usage/chốt known; không đếm warning và end thành hai request. Lưu nguồn/mapping/calibration/hội thoại, điền [mục 8 báo cáo](g2-result.md#8-buổi-g2-bù--khung-riêng-chưa-chạy), G2-01..05, theo [review thời điểm chốt](../../bench/T5.85-MEASUREMENT-REVIEW.md) tại main `523f4e6`. Thiếu phần nào ghi phần đó; WER giữ mốc cũ, 30 thẻ Chung không thay bộ 20 hướng dẫn/10 giới hạn riêng.

**Lần soát này: chỉ docs, 0đ; chưa chạy đo click, mở app/Firefox, dùng GPU hoặc gọi API.**
