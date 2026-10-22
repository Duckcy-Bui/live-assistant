# Dùng thử Live Assistant — giai đoạn 2

Buổi thử khoảng **20 phút**; la-lead xác nhận bản thật sẵn sàng, người phụ trách chuẩn bị máy và ghi số đo. Thiết kế đã duyệt; kết quả buổi đo mới quyết định nghiệm thu.

**1. Bật và tắt app.** Trong terminal của dự án, chạy:

```bash
cd /home/duckcy/work/live-assistant
bin/live-assistant
```

Lệnh dùng `config/config.toml`, tự chờ `/ready`, kiểm chính sách tải nội dung **CSP**, rồi mở Firefox tại [http://127.0.0.1:8770/](http://127.0.0.1:8770/). Chờ thông báo sẵn sàng, chọn hồ sơ **Chung**; có lỗi hoặc thiếu CSP thì báo người phụ trách. Khi xong, bấm **Dừng phiên**, rồi **Ctrl+C ở terminal đã bật máy chủ**. Nếu báo đã chạy sẵn, nhờ người phụ trách xác định terminal giữ máy chủ để tắt. Đóng tab không tắt máy chủ. `--fake` chỉ dùng kiểm tra, không nghiệm thu.

**2. Chia sẻ cửa sổ.** Bấm **Chia sẻ cửa sổ**, chọn cửa sổ mẫu team mở sẵn trong hộp thoại GNOME. Đóng nội dung riêng tư và thông báo. Di chuyển con trỏ thật; mũi tên vẽ trong hình không thay cho con trỏ thật.

**3. Nói và gửi.** Cho phép micro, bấm **Bắt đầu**. Khi bạn ngừng, trang hiện “Đang chờ bạn nói tiếp”. Im đủ **5 giây** thì gửi; nói tiếp vẫn cùng câu hỏi và đếm lại. Muốn gửi ngay, nói “Lỗi này nói gì, **xong**” hoặc thêm “**hết**” cuối câu; hai từ này được bỏ khỏi câu hỏi. Cũng có thể bấm **Enter/Space** khi trang đang chờ, ngoài ô nhập, nút và hộp chọn. GĐ2 dùng loa: chờ lời cũ xong rồi hỏi tiếp, hoặc hủy bằng Esc.

Muốn dùng Sonnet 5.5, mở đầu bằng **“nghĩ kỹ”** hoặc **“nghĩ kĩ”**, ví dụ “Nghĩ kĩ, tôi nên kiểm tra gì đầu tiên, xong”. Lượt thường dùng Haiku 4.5. Mục tiêu nghĩ kỹ **≤10 giây sau chốt lượt** (L-19/L-28) cần đo; khi chậm có thể dùng model dự phòng, phải ghi model thật.

**4. Thử theo lịch.**

| Thời gian | Việc bạn làm |
|---|---|
| Phút 0–2 | Mở trang, cho phép micro, chọn cửa sổ và kiểm tra con trỏ |
| Phút 2–5 | Đọc 30 câu chuẩn bằng giọng thường ngày; chỉ nhận dạng trong máy |
| Phút 5–15 | Hỏi đáp liên tục 10 phút, khoảng 30 lượt; thử chờ 5 giây, nói tiếp và gửi ngay theo hướng dẫn |
| Phút 15–17 | Thử hai cách nói “nghĩ kỹ”/“nghĩ kĩ”, ghi riêng lượt và model |
| Phút 17–20 | Thử nghe/nhìn, hủy lời, dừng phiên; xem số đo và góp ý |

Các nút vẽ trong **hình mẫu** không điều khiển ứng dụng. Dùng nút trên trang **Live Assistant**:

| Bạn muốn | Cách làm |
|---|---|
| Hủy câu đang phát, giữ phiên | **Hủy câu trả lời** hoặc **Esc** |
| Không gửi thêm hình | **Tạm dừng nhìn**; bấm **Tiếp tục nhìn** để bật lại |
| Không nhận lời mới | **Tạm dừng nghe**; bật lại bằng nút/phím tắt vì micro đã dừng |
| Kết thúc cả phiên | **Dừng phiên**: dừng nghe/nhìn/phát và cuộc gọi mới; bật lại bằng nút/phím tắt |

**5. Dữ liệu và tiền.** Giọng được nhận dạng trong máy. Khi ngừng ngắn, chữ tạm, bối cảnh và hình có thể gửi qua ShopAIKey để soạn sẵn lời/giọng. Nói tiếp thì hủy phần cũ, nhưng **tiền đã phát sinh vẫn tính**. L-27 giới hạn soạn nền bốn bản/**40đ mỗi lượt**; tiền sau chốt và trần ngày tính riêng. Không phát trước chốt. Mặc định không lưu hình; dừng không thu hồi dữ liệu đã gửi. Trợ lý chỉ hướng dẫn, bạn tự bấm/gõ.

**6. Đo và đọc kết quả.** L-21 tính `playback_start_ms − turn_final_ms + device_roundtrip_ms`: từ chốt lượt đến phát câu trả lời có ích, cộng độ trễ thiết bị đo bằng click loa/micro. Người phụ trách căn chỉnh đồng hồ, đo thiết bị trước buổi. **Không tính 5 giây chờ**; vẫn báo số từ lúc nói xong. Byte TTS đầu chưa phải tiếng ra loa. Số thiếu/ước tính phải ghi rõ, chưa đủ kết luận đạt.

GĐ2 cần 10 phút không lỗi, lượt thường **≤6 giây**; tiền lệch shop **≤10%**; nhận dạng giọng thật sai **≤10%** trên bộ câu chuẩn. Hai lượt nghĩ kỹ được báo riêng theo ngưỡng ≤10 giây. Tiền shop chưa cập nhật thì ghi **chưa đối chiếu**.

**Giới hạn đã biết:** TTS có thể chuyển giọng dự phòng khi dịch vụ chậm/lỗi, làm đổi giọng, thời gian chờ và tiền. Kết quả STT với giọng tổng hợp chưa đại diện cho giọng bạn. [Bản tự thử của la-lead](../spike/t4.6-lead-selftest-20261022.md) chưa đo loa/micro thật; không dùng số đó để hứa kết quả buổi này. Báo mọi lỗi/mất câu; thấy nội dung không nên chia sẻ thì bấm **Dừng phiên**.
