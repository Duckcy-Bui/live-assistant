# Nhật ký ba ngày dùng thử GĐ4

Mẫu T4.9, ngày 22/10/2026. Căn cứ G4-01/G4-02 trong [tiêu chí nghiệm thu](acceptance.md), L-18 và cách đo L-21. **Mẫu chưa được điền, chưa có ngày dùng thử hoặc kết quả đạt.**

## Cách ghi

- Chọn **ba ngày làm việc liền**, mỗi ngày **ít nhất 60 phút dùng thật, 30 lượt**, có việc cần nhìn màn hình. Không tính thời gian chỉ mở app để đó. Ghi ngày thực tế; nếu bỏ một ngày làm việc thì báo rõ, không tự nối ngày cho đủ.
- Giờ lấy từ `date '+%Y-%m-%d %H:%M:%S %z'`, theo giờ máy. Nhiều phiên trong ngày thì liệt kê từng khoảng; đừng cộng trùng phút hoặc lượt do kết nối lại.
- `chưa ghi` là thiếu số liệu. Chỉ điền **0** khi đã kiểm tra thực tế không có sự cố/can thiệp/chi phí đó. Tiền thiếu usage giữ là **chưa đối soát**, không đổi thành 0đ.
- Ghi mọi can thiệp để cứu ứng dụng: tải lại trang, khởi động lại máy chủ/service, mở lại tiến trình bị treo, sửa config, đổi thiết bị/mức thu để xử lý lỗi. Thao tác dùng thường như Bắt đầu/chọn cửa sổ/gửi câu hỏi ghi riêng, không gọi là lỗi nhưng không che lần khởi động lại tay.
- Nhật ký chỉ giữ số đo, thời điểm, mã lỗi và đường dẫn log đã kiểm tra. Không chép nội dung công việc riêng, key, audio hoặc ảnh màn hình cá nhân vào bằng chứng.

## Thông tin đợt thử

| Mục | Giá trị thực tế |
|---|---|
| Người dùng, người theo dõi | chưa ghi |
| Ba ngày làm việc dự kiến/thực tế | chưa ghi |
| Commit/bản app và cấu hình đã chốt | chưa ghi |
| Máy, Firefox, thiết bị thu/phát, Capture | chưa ghi |
| Model thường/nghĩ kỹ, giọng chính/dự phòng | chưa ghi |
| Cửa sổ chờ, soạn nền, giới hạn L-22 | chưa ghi |
| Nguồn đo chi phí/ngân sách chung còn lại | chưa ghi |
| Bộ đo roundtrip/đồng hồ và hồi quy GĐ3 | chưa ghi |

## Bảng ba ngày

| Ngày thử | Ngày làm việc | Phút dùng thật | Số lượt | Sự cố | Can thiệp cứu app | API (đ) và tình trạng đối soát | Kết luận ngày |
|---|---|---|---|---|---|---|---|
| Ngày 1 | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa đánh giá |
| Ngày 2 | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa đánh giá |
| Ngày 3 | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa đánh giá |

### Ngày 1 — chi tiết

- Ngày, các khoảng bắt đầu/kết thúc: **chưa ghi**.
- Việc đã dùng: hồ sơ/chức năng chung, có nhìn màn hình hay không: **chưa ghi**.
- Tự khởi động/kết nối lại/khôi phục sau gián đoạn: **chưa ghi**, kèm thời điểm và log.
- Sự cố và thao tác tay: **chưa ghi**, dùng mã ở bảng sự cố bên dưới.
- Tiền app, tiền shop, khoản tạm tính/chưa đối soát: **chưa ghi**.
- Số đo độ trễ/độ đúng và hạn chế còn lại, đường dẫn bằng chứng: **chưa ghi**.

### Ngày 2 — chi tiết

- Ngày, các khoảng bắt đầu/kết thúc: **chưa ghi**.
- Việc đã dùng: hồ sơ/chức năng chung, có nhìn màn hình hay không: **chưa ghi**.
- Tự khởi động/kết nối lại/khôi phục sau gián đoạn: **chưa ghi**, kèm thời điểm và log.
- Sự cố và thao tác tay: **chưa ghi**, dùng mã ở bảng sự cố bên dưới.
- Tiền app, tiền shop, khoản tạm tính/chưa đối soát: **chưa ghi**.
- Số đo độ trễ/độ đúng và hạn chế còn lại, đường dẫn bằng chứng: **chưa ghi**.

### Ngày 3 — chi tiết

- Ngày, các khoảng bắt đầu/kết thúc: **chưa ghi**.
- Việc đã dùng: hồ sơ/chức năng chung, có nhìn màn hình hay không: **chưa ghi**.
- Tự khởi động/kết nối lại/khôi phục sau gián đoạn: **chưa ghi**, kèm thời điểm và log.
- Sự cố và thao tác tay: **chưa ghi**, dùng mã ở bảng sự cố bên dưới.
- Tiền app, tiền shop, khoản tạm tính/chưa đối soát: **chưa ghi**.
- Số đo độ trễ/độ đúng và hạn chế còn lại, đường dẫn bằng chứng: **chưa ghi**.

## Sự cố và can thiệp tay

Thêm một dòng mỗi sự cố/lần can thiệp; nếu không có, chỉ ghi “không có” sau khi người dùng và log đã được kiểm tra. Không xóa sự cố khi đã sửa xong.

| Mã | Ngày giờ | Dấu hiệu/mã lỗi | Tự phục hồi hay làm tay? | Thao tác và số lần | Có khởi động lại tay? | Kết quả, phút gián đoạn | Bằng chứng |
|---|---|---|---|---|---|---|---|
| chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa ghi | chưa ghi |

Nếu cần dừng vì riêng tư, an toàn hoặc hết ngân sách, ghi lý do và khoảng chưa dùng; không ép tiếp để đủ phút. Một ngày chưa đủ mẫu không được đánh dấu đạt.

## Tổng kết đợt thử

| Điều cần kết luận | Kết quả/bằng chứng |
|---|---|
| Ba ngày làm việc liền, có ngày nào bỏ hoặc chưa dùng thật? | chưa đánh giá |
| Từng ngày ≥60 phút, ≥30 lượt và có việc nhìn màn hình? | chưa đánh giá |
| Tổng phút và lượt, không cộng trùng giữa các phiên? | chưa ghi |
| Tổng sự cố; bao nhiêu tự phục hồi, bao nhiêu cần can thiệp? | chưa ghi |
| Số lần phải khởi động lại tay — mục tiêu G4-01 là không cần lần nào | chưa ghi |
| Tổng tiền đã đối soát; phần còn tạm tính/chưa biết, sai lệch app/shop | chưa ghi |
| Giữ ngưỡng GĐ3 theo acceptance: độ trễ, độ đúng, nói chen đúng thiết bị, tiền/giờ | chưa đánh giá |
| Tự chạy, cài đặt/phím tắt, kết nối lại, dự phòng, giới hạn ngày và riêng tư | chưa đánh giá |
| Lỗi còn mở, người xử lý, bước tiếp theo | chưa ghi |
| Người dùng xác nhận trải nghiệm; la-qa kiểm chứng; la-lead trình nghiệm thu | chưa ghi |

Chỉ cộng tổng tiền khi biết đủ thành phần, kể cả soạn nền/dự phòng/bản hủy. Nếu còn ngày thiếu usage, ghi tổng phần đã biết **và phần thiếu**, không trình như tổng cuối. Độ trễ chính thức = `playback_start_ms − turn_final_ms + device_roundtrip_ms`; giữ riêng số từ speech_end_ms và nhãn measured/estimated/null.

**Quyết định cuối:** chưa đánh giá. Nhật ký đủ ba dòng chưa chứng minh đủ ba ngày dùng thật. la-lead trình chủ dự án: đạt/không đạt/chưa đủ bằng chứng cho G4-01/G4-02 và các mục GĐ4 còn lại; không lấy số phút bù cho lần phải khởi động lại tay.
