# Hướng dẫn dùng Live Assistant hằng ngày

T4.7 — chuẩn bị GĐ4, ngày 22/10/2026, theo L-17–L-24. **Lệnh chạy, cấu hình và service đã được la-lead chốt; la-po chưa chạy thử bản thật hoặc nghiệm thu GĐ4.**

## Mục lục

1. [Bật và tắt app](#bật-và-tắt-app)
2. [Chọn việc và trò chuyện](#chọn-việc-và-trò-chuyện)
3. [Lệnh nói và nút điều khiển](#lệnh-nói-và-nút-điều-khiển)
4. [Đọc đồng hồ chi phí](#đọc-đồng-hồ-chi-phí)
5. [Khi gặp lỗi](#khi-gặp-lỗi)
6. [Đổi giọng hoặc model](#đổi-giọng-hoặc-model)
7. [Nhớ về riêng tư](#nhớ-về-riêng-tư)

## Bật và tắt app

Mở Firefox tại [http://127.0.0.1:8770/](http://127.0.0.1:8770/). Cho phép micro, chọn **Chia sẻ cửa sổ** nếu cần nhìn, rồi **Bắt đầu**. Bạn tự chọn cửa sổ trong hộp thoại GNOME.

Khi service GĐ4 đã được cài và kiểm thử:

```bash
systemctl --user start live-assistant.service
systemctl --user stop live-assistant.service
```

Hoặc từ `/home/duckcy/work/live-assistant`, trong môi trường Python của dự án:

```bash
python -m server.app --config config/config.toml
```

Lệnh trên dùng module thật; thêm `--fake` để thử giả. Chạy bằng terminal thì bấm **Dừng phiên**, rồi `Ctrl+C` tại terminal đó để tắt máy chủ. Nếu chưa nhận `--config` hoặc chưa có service, nhờ la-lead kiểm tra bản bàn giao; các lệnh chưa được la-po chạy thử.

**Dừng phiên** kết thúc nghe/nhìn/phát và cuộc gọi mới. Đóng tab chỉ làm mất kết nối, máy chủ có thể còn chạy. Khi mở lại, kiểm tra trạng thái và chọn lại cửa sổ nếu Firefox yêu cầu.

## Chọn việc và trò chuyện

Chọn **Code**, **Nghiên cứu NestWidget**, **Viết tài liệu** hoặc **Chung**. Mỗi hồ sơ giữ bối cảnh riêng; đổi hồ sơ không tự chuyển ghi chú riêng của việc khác sang.

Ngừng dưới **5 giây** rồi nói tiếp vẫn cùng lượt; trang đếm lại “Đang chờ bạn nói tiếp”. Muốn gửi ngay, thêm **“xong”/“hết”** ở cuối câu, hoặc **Enter/Space** tại vùng điều khiển. Phím trong ô nhập vẫn để gõ. Ví dụ: “Lỗi này nói gì, xong.” Câu “công việc chưa xong” không phải dấu gửi.

Nói chen chỉ dùng khi đúng thiết bị đã qua kiểm thử GĐ3; nếu chưa, dùng **Hủy câu trả lời/Esc**. Trợ lý hướng dẫn, bạn tự bấm/gõ.

## Lệnh nói và nút điều khiển

| Bạn muốn | Cách nói hoặc bấm |
|---|---|
| Đổi hồ sơ | “Chuyển sang chế độ code/viết tài liệu/nghiên cứu NestWidget/chung.” |
| Nghĩ kỹ một câu | “Nghĩ kỹ đi, {câu hỏi}.” Chọn Sonnet; dùng Haiku dự phòng phải báo rõ |
| Nghe lại | “Nói lại.” / “Nói lại câu cuối.” |
| Hủy lời cũ, giữ phiên | **Hủy câu trả lời/Esc**; khi đang nói và hỗ trợ nói chen: “thôi/dừng/dừng lại/im đi” |
| Dừng nhìn | **Tạm dừng nhìn** hoặc câu cùng tên; **Tiếp tục nhìn** để bật lại |
| Dừng nghe | **Tạm dừng nghe** hoặc câu cùng tên; bật lại bằng nút/phím tắt vì micro đã dừng |
| Dừng cả phiên | **Dừng phiên** / “Kết thúc phiên”; bật lại bằng nút/phím tắt |
| Nhớ việc cũ | “Lần trước mình dừng ở đâu?” |
| Tổng kết | “Tóm tắt buổi.” Không tự kết thúc phiên hoặc xác nhận đã lưu |

Lệnh giọng nói cần chức năng đã được bàn giao. Thiếu hình/ghi chú phải báo rõ. Xem [biến thể và câu dễ nhầm](voice-commands.md).

## Đọc đồng hồ chi phí

**Phiên này** là tiền lần trò chuyện; **hôm nay** là tổng ngày theo giới hạn đang dùng. “Tạm tính/chưa đối chiếu/đang cập nhật” chưa phải tiền cuối; thiếu số liệu không có nghĩa 0đ.

Tiền gồm model, giọng đọc, dự phòng và bản soạn nền đã hủy, kể cả chưa nghe tiếng. Soạn nền tối đa **20đ/bốn bản mỗi lượt**; đạt trần thì chờ chốt, vẫn nghe bạn. API phát triển **cả team** tối đa **20.000đ/ngày**, báo ở **16.000đ**. Hết ngân sách thì dừng API thật, nút dừng vẫn hoạt động. Mục tiêu GĐ3 **≤7.000đ/giờ** cần số đo riêng.

## Khi gặp lỗi

| Dấu hiệu | Cách xử lý |
|---|---|
| Shop chậm/lỗi | Phân biệt đếm ngược 5 giây với đã gửi. Sau khi gửi mà chờ lâu, hủy và thử lại sau; vẫn có thể tốn tiền, tránh bấm liên tục |
| Mất mạng | Chờ nối lại, kiểm tra nghe/nhìn và chọn lại cửa sổ nếu cần; không mặc định nguồn đã tự bật |
| Không nghe bạn | Kiểm tra quyền Firefox, micro đang chọn và nút nghe. Mức thu đã chốt 50%; nhờ người phụ trách kiểm tra thay vì tăng tối đa |
| Không phát giọng | Đọc phần chữ, kiểm tra thiết bị phát. Dự phòng theo thiết kế: coral → Gemini TTS → Piper trong máy; chỉ coi đã chuyển khi có xác nhận |
| Không thấy hình | Kiểm tra nguồn và nút nhìn; chia sẻ lại nếu đã dừng nguồn. Ảnh quá cũ phải báo thiếu ảnh hiện tại |
| Lỗi cấu hình/ngân sách | Dừng thử lại, báo la-lead lỗi đã che dữ liệu riêng. Giữ trần tiền, không dán key vào chat/ảnh |

## Đổi giọng hoặc model

L-24 dùng **`config/config.toml`** chung với `[app]`, `[voice]`, `[brain]`/`[brain.policy]`, `[tts]`, `[cost]`; loader/schema do la-brain bàn giao. Không dùng tệp bench cũ thay cho app thật.

Dừng phiên/máy chủ, sao lưu cấu hình trong dự án, sửa **giá trị đã có** theo schema, rồi khởi động lại và thử một câu ngắn trong ngân sách. Lỗi thì khôi phục bản sao; chưa hứa thay nóng.

| Phần | Giá trị cần biết |
|---|---|
| `[tts]` | `engine`, `model`, `voice`; mặc định `openai`, `gpt-4o-mini-tts`, `coral`. Chọn giọng hợp lệ, giữ chuỗi dự phòng đã duyệt |
| `[brain.policy]` | `light_model`: `claude-haiku-4-5-20251001`; `heavy_model`: `claude-sonnet-5-5`. Gemini chỉ làm TTS, không LLM |
| `[voice]` | `end_of_turn_silence_ms=5000`, `speculative_stt=true`; `half_duplex=false` chỉ khi nói chen đã đạt trên đúng thiết bị |
| `[cost]` | Giới hạn đã chốt; không tự tăng khi bị chặn |

Config chỉ chứa **đường dẫn** tới `~/.config/shopaikey/key`, không chứa key. Schema/launcher chưa bàn giao thì nhờ la-lead xác nhận trước khi sửa.

## Nhớ về riêng tư

- Giọng gốc nhận dạng trong máy; chữ tạm, bối cảnh/hình và chữ trả lời có thể gửi ra ngoài để soạn/đọc ngay trong khoảng ngừng ngắn.
- Mỗi câu hỏi có thể dùng ảnh còn hợp lệ trong RAM. Mặc định không lưu hình; dừng không thu hồi dữ liệu đã gửi.
- Chỉ chia sẻ cửa sổ cần dùng, đóng nội dung riêng/thông báo; thấy nội dung không nên chia sẻ thì **Dừng phiên**.
- Không gửi key, mật khẩu, màn hình cá nhân cho người review/agy. Log mặc định không audio/chữ; M3 chỉ ghi câu mẫu và tắt log sau buổi.
