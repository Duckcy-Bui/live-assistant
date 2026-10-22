# Hướng dẫn dùng Live Assistant hằng ngày

T5.9, cập nhật ngày 22/10/2026 theo bản đã gộp: L-31, T5.1/T5.2/T5.4. **Tài liệu chưa phải nghiệm thu GĐ2–4.** Nếu đang áp dụng lệnh dừng API thật L-31, chỉ thử `--fake`; la-lead thông báo khi được chạy thật.

## Mục lục

1. [Bật và tắt app](#bật-và-tắt-app)
2. [Chọn việc và trò chuyện](#chọn-việc-và-trò-chuyện)
3. [Lệnh nói và nút điều khiển](#lệnh-nói-và-nút-điều-khiển)
4. [Phím tắt ngoài trang](#phím-tắt-ngoài-trang)
5. [Đọc đồng hồ chi phí](#đọc-đồng-hồ-chi-phí)
6. [Khi gặp lỗi](#khi-gặp-lỗi)
7. [Đổi giọng hoặc model](#đổi-giọng-hoặc-model)
8. [Nhớ về riêng tư](#nhớ-về-riêng-tư)

## Bật và tắt app

Trong terminal, chạy:

```bash
cd /home/duckcy/work/live-assistant
bin/live-assistant
```

Lệnh dùng `config/config.toml`, chờ `/ready`, kiểm chính sách tải nội dung CSP rồi mở Firefox tại [http://127.0.0.1:8770/](http://127.0.0.1:8770/). Cho phép micro, chọn **Chia sẻ cửa sổ** nếu cần nhìn, rồi **Bắt đầu**. Bạn tự chọn nguồn trong hộp thoại GNOME. Thêm `--fake` để thử giả, không gọi API.

Bấm **Dừng phiên**, rồi **Ctrl+C ở terminal đã bật máy chủ** để tắt app. Nếu lệnh báo đã chạy sẵn thì nó chỉ mở trang; nhờ người phụ trách xác định terminal đang giữ máy chủ để tắt. Đóng tab không tắt máy chủ.

**Dừng phiên** kết thúc nghe/nhìn/phát và cuộc gọi mới. Muốn bắt đầu lại, bấm **Bắt đầu trên trang**; `la-ctl` không khởi động lại phiên đã dừng. Khi mở lại trang, kiểm tra trạng thái và chọn lại cửa sổ nếu Firefox yêu cầu.

## Chọn việc và trò chuyện

Chọn **Code**, **Nghiên cứu NestWidget**, **Viết tài liệu** hoặc **Chung**. Bối cảnh hội thoại tách theo hồ sơ; đổi hồ sơ không tự trộn nội dung của việc khác.

Ngừng dưới **5 giây** rồi nói tiếp vẫn cùng lượt; trang đếm lại “Đang chờ bạn nói tiếp”. Muốn gửi ngay, thêm **“xong”/“hết”** ở cuối câu, hoặc **Enter/Space** khi trang đang chờ, ngoài ô nhập/nút/hộp chọn. Ví dụ: “Lỗi này nói gì, xong.” Câu “công việc chưa xong” không phải dấu gửi.

**Ô “Tôi đang dùng tai nghe” đã có, mặc định không tích.** Dùng loa thì để trống: trợ lý không nghe trong lúc đang nói, giúp tránh tự nghe tiếng mình. Khi thực sự đeo tai nghe, tích ô để nghe và nói đồng thời, cho phép nói chen; chờ trang báo chế độ đang áp dụng. Ô không tự kết nối/chọn tai nghe và không lưu qua lần tải lại trang. Khả năng nói chen ≤0,5 giây trên thiết bị thật vẫn phải qua bài đo GĐ3; trước đó dùng **Hủy câu trả lời/Esc**. Trợ lý chỉ hướng dẫn, bạn tự bấm/gõ.

## Lệnh nói và nút điều khiển

**Nhóm lệnh nói T5.1 đã gộp nhưng đang tắt mặc định:** `[brain.policy] voice_commands = false`. Hiện dùng nút, ô chọn và phím tắt. Sau nghiệm thu GĐ2, la-lead mới bật/kiểm nhóm lệnh đổi hồ sơ, nghe/nhìn, nói lại, hủy lời và dừng phiên; không dựa vào “dừng phiên” bằng lời khi cờ còn tắt.

| Bạn muốn | Cách dùng hiện tại |
|---|---|
| Đổi hồ sơ | Chọn hồ sơ trên trang |
| Nghĩ kỹ một câu | Mở đầu chính câu hỏi bằng **“Nghĩ kỹ…”/“Nghĩ kĩ…”**; chọn Sonnet, model dự phòng thắng phải báo rõ |
| Hủy lời cũ, giữ phiên | **Hủy câu trả lời/Esc** |
| Dừng nhìn | **Tạm dừng nhìn**; bật lại bằng **Tiếp tục nhìn** hoặc phím tắt |
| Dừng nghe | **Tạm dừng nghe**; bật lại bằng nút/phím tắt vì micro đã dừng |
| Dừng cả phiên | **Dừng phiên**; bắt đầu lại bằng **Bắt đầu trên trang** |

Tiền tố “nghĩ kỹ/kĩ” trong câu hỏi và dấu gửi **“xong/hết”** vẫn hoạt động khi `voice_commands=false`; đừng nhầm với việc nói riêng “nghĩ kỹ đi” để đặt cờ cho câu sau. [Danh sách lệnh và câu dễ nhầm](voice-commands.md) có cả đặc tả mở rộng, không có nghĩa mọi lệnh ở đó đã bật.

## Phím tắt ngoài trang

`bin/la-ctl` đã gộp, điều khiển app **đang chạy**. Ví dụ lệnh để gán vào GNOME:

```bash
/home/duckcy/work/live-assistant/bin/la-ctl --notify listen toggle
/home/duckcy/work/live-assistant/bin/la-ctl --notify vision toggle
/home/duckcy/work/live-assistant/bin/la-ctl --notify rechoose
```

Hai lệnh đầu tạm dừng/tiếp tục nghe hoặc nhìn; có thể dùng `pause`/`resume` thay `toggle`. `rechoose` chỉ nhắc trên trang: bạn vẫn phải bấm **Chọn lại cửa sổ** để mở hộp thoại. Không bật nguồn đã dừng hoặc chọn cửa sổ hộ.

**Chưa tự gán phím trên máy.** Vào Cài đặt GNOME → Bàn phím → Phím tắt tự tạo, kiểm tra phím còn trống rồi gán lệnh; [README có hướng dẫn và ví dụ Super+Alt+L/V/R](../../server/app/README.md#phím-tắt-gnome-t54). Chỉ dùng các tổ hợp đó sau khi bạn đã gán. Lệnh tự đọc token điều khiển cục bộ do app tạo; không in/chia sẻ token hoặc dùng key shop thay token. Báo chưa có token thì mở app trước; lỗi quyền thì nhờ la-lead kiểm tra.

## Đọc đồng hồ chi phí

**Phiên này** là tiền lần trò chuyện; **hôm nay** là tổng ngày theo giới hạn đang dùng. “Tạm tính/chưa đối chiếu/đang cập nhật” chưa phải tiền cuối; thiếu số liệu không có nghĩa 0đ.

Tiền gồm model, giọng đọc, dự phòng và bản soạn nền đã hủy, kể cả chưa nghe tiếng. Soạn nền tối đa **40đ/bốn bản mỗi lượt** theo L-27; đạt trần thì chờ chốt, vẫn nghe bạn. API phát triển **cả team** tối đa **20.000đ/ngày**, báo ở **16.000đ**. Hết ngân sách thì dừng API thật, nút dừng vẫn hoạt động. Mục tiêu GĐ3 **≤7.000đ/giờ** cần số đo riêng.

Tiền shop được đối chiếu bằng hai lần chụp số usage trước/sau một khoảng không có agent khác gọi API, theo [quy trình GĐ2](g2-owner-session.md#đối-soát-tiền-trước-và-sau-buổi). `unknown` vẫn là tiền chưa chốt, không tự trừ để làm đẹp sai lệch ±10%; chưa đối chiếu được thì giữ chưa đo.

## Khi gặp lỗi

| Dấu hiệu | Cách xử lý |
|---|---|
| Shop chậm/lỗi | Phân biệt đếm ngược 5 giây với đã gửi. Sau khi gửi mà chờ lâu, hủy và thử lại sau; vẫn có thể tốn tiền, tránh bấm liên tục |
| Mất mạng | Chờ nối lại, kiểm tra nghe/nhìn và chọn lại cửa sổ nếu cần; không mặc định nguồn đã tự bật |
| Không nghe bạn | Kiểm tra quyền Firefox, micro đang chọn và nút nghe. Mức thu đã chốt 50%; nhờ người phụ trách kiểm tra thay vì tăng tối đa |
| Giọng thay đổi hoặc không phát | Theo L-31: `gpt-4o-mini-tts` coral chậm thì dùng **Piper trong máy**, giọng có thể khác. Câu đầu chờ 2,5 giây, câu sau 4 giây chưa có audio thì mở Piper; không phải toàn câu trả lời luôn ra tiếng trong thời gian đó. Gemini đã bỏ khỏi chuỗi đang chạy. Nếu vẫn không có tiếng, đọc chữ và kiểm thiết bị phát |
| Không thấy hình | Kiểm tra nguồn và nút nhìn; chia sẻ lại nếu đã dừng nguồn. Ảnh quá cũ phải báo thiếu ảnh hiện tại |
| Lỗi cấu hình/ngân sách | Dừng thử lại, báo la-lead lỗi đã che dữ liệu riêng. Giữ trần tiền, không dán key vào chat/ảnh |

## Đổi giọng hoặc model

L-24 dùng **`config/config.toml`** chung với `[app]`, `[voice]`, `[brain]`/`[brain.policy]`, `[tts]`, `[cost]`; loader/schema do la-brain bàn giao. Không dùng tệp bench cũ thay cho app thật.

Dừng phiên/máy chủ, sao lưu cấu hình trong dự án, sửa **giá trị đã có** theo [schema](../../config/SCHEMA.md), rồi khởi động lại. Chỉ thử câu có API khi la-lead đã cho phép theo L-31; đang dừng API thì dùng fake. Lỗi thì khôi phục bản sao; chưa hỗ trợ đổi nóng trong hướng dẫn này.

| Phần | Giá trị cần biết |
|---|---|
| `[[tts.chain]]` | Trong mục `engine="openai"`, sửa giọng hợp lệ ở `voice` nếu cần; hiện `model="gpt-4o-mini-tts"`, `voice="coral"`. Giữ mục Piper dự phòng; **không thêm/bật lại Gemini** theo L-31 |
| `[brain.policy]` | `light_model`: `claude-haiku-4-5-20251001`; `heavy_model`: `claude-sonnet-5-5`; `voice_commands=false` giữ đến sau nghiệm thu GĐ2 |
| `[voice]` | `end_of_turn_silence_ms=5000`, `speculative_stt=true`, mặc định `half_duplex=true` khi dùng loa; dùng ô tai nghe cho phiên thay vì tự bật nói chen cho loa |
| `[cost]` | Giới hạn đã chốt; không tự tăng khi bị chặn |

Config chỉ chứa **đường dẫn** tới `~/.config/shopaikey/key`, không chứa key. Không chép key vào lệnh, cấu hình hay ảnh báo lỗi.

## Nhớ về riêng tư

- Giọng gốc nhận dạng trong máy; chữ tạm, bối cảnh/hình và chữ trả lời có thể gửi ra ngoài để soạn/đọc ngay trong khoảng ngừng ngắn.
- Mỗi câu hỏi có thể dùng ảnh còn hợp lệ trong RAM. Mặc định không lưu hình; dừng không thu hồi dữ liệu đã gửi.
- Chỉ chia sẻ cửa sổ cần dùng, đóng nội dung riêng/thông báo; thấy nội dung không nên chia sẻ thì **Dừng phiên**.
- Không gửi key, mật khẩu, màn hình cá nhân cho người review/agy. Log mặc định không lưu audio/chữ hội thoại.
