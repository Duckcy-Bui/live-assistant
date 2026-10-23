# Vận hành team Live Assistant

## Sau reboot

1. Đăng nhập, kiểm tra máy đã có mạng, rồi mở terminal và chạy `herdr`. Bộ khôi phục chờ Herdr tối đa 20 phút; có thể hiện lời nhắc mở Herdr.
2. Chờ các agent trở lại. Bộ khôi phục thử lại lỗi mạng khởi động có giới hạn, trên cùng pane. Không cần tự mở thêm pane hoặc chạy thêm bản agent.
3. Xem nhật ký của lần khởi động máy hiện tại:

   ```sh
   journalctl --user -u la-team.service -b --no-pager -n 80
   ```

`WAIT` là đang chờ Herdr. `BOOTSTRAP_RETRY` là đang thử lại lỗi mạng. `FORK_WAIT` là đã gửi yêu cầu tách phiên Codex bị khóa; `FORK` là đã xác minh và lưu phiên mới. `SUBMITTED` là đã báo la-lead, **chưa có nghĩa mọi agent đã làm việc bình thường**; la-lead cần kiểm tra output mới.

**Nhờ la-lead xử lý tay** nếu có `BLOCKED`/`Failed`, hết thời hạn chờ, agent đứng ở hộp thoại, hoặc không thấy agent hoạt động trở lại. Gửi tên agent và các dòng nhật ký liên quan. Những trường hợp như phiên khác chiếm pane, thiếu cờ nhưng agent đang làm việc, không thoát về shell hoặc không xác minh được phiên fork đều được dừng an toàn để lead kiểm tra.

Không tự xóa khóa Codex, đóng pane lạ hay khởi động lại service liên tục. Nếu đã quá 20 phút mới mở Herdr, báo lead để kiểm tra và chạy lại bộ khôi phục.

Bản sửa T4.90b đã qua test giả; vẫn chờ một lần reboot thật để xác nhận. Hướng dẫn kỹ thuật cho lead: [TEAM-UP.md](TEAM-UP.md).
