# Hướng dẫn dùng Live Assistant hằng ngày

T4.64, cập nhật **23/10/2026**, đối chiếu chữ/bước trên trang qua báo cáo frontend `d37eac8` (DOM main `fbd4dad`) và L-43. GĐ2–4 **chưa nghiệm thu**. API chỉ mở bằng **key riêng, GO và trần tiền cho từng lần**, mỗi lúc một lần chạy trả tiền. Không mở máy chủ/lần thử khác khi team đang đo; tài liệu không cấp quyền gọi API hoặc chứng minh đã đo đạt.

Bản xem nhanh/in: [thẻ một trang “Dùng hằng ngày”](daily-use-card.md).

## Mục lục

1. [Bật và tắt app](#bật-và-tắt-app)
2. [Chọn việc và trò chuyện](#chọn-việc-và-trò-chuyện)
3. [Lệnh nói và nút điều khiển](#lệnh-nói-và-nút-điều-khiển)
4. [Cài đặt trên trang](#cài-đặt-trên-trang)
5. [Phím tắt ngoài trang](#phím-tắt-ngoài-trang)
6. [Đọc bảng tiền](#đọc-bảng-tiền)
7. [Khi gặp lỗi](#khi-gặp-lỗi)
8. [Đổi model hoặc sửa cấu hình](#đổi-model-hoặc-sửa-cấu-hình)
9. [Nhớ về riêng tư](#nhớ-về-riêng-tư)

## Bật và tắt app

Sau khi được phép dùng thật, mở terminal và chạy:

```bash
cd /home/duckcy/work/live-assistant
bin/live-assistant
```

Lệnh tự chờ hệ thống sẵn sàng rồi mở Firefox tại [http://127.0.0.1:8770/](http://127.0.0.1:8770/). Chọn hồ sơ việc, bấm **Chia sẻ cửa sổ** nếu cần nhìn và tự chọn nguồn trong hộp thoại Firefox/GNOME. Sau đó bấm **Bắt đầu**, cho phép micro khi Firefox hỏi; nếu đã cấp quyền thì có thể không hỏi lại. Giữ trang mở; có thể chuyển sang tab khác.

Theo L-34, phiên chạy tới khi bạn bấm **Dừng phiên**; nếu đã bật lệnh nói, “dừng phiên”/“kết thúc phiên” cũng dừng. Im lặng lâu hoặc hết tiền không tự tắt phiên. **Dừng phiên tắt cả nguồn chia sẻ**, không chỉ micro và loa. Muốn mở lại, bấm **Chia sẻ cửa sổ** và chọn nguồn lại nếu cần nhìn, rồi **Bắt đầu trên trang**; phím tắt ngoài trang không mở phiên đã dừng.

Để tắt app, bấm **Dừng phiên**, rồi **Ctrl+C trong terminal đã khởi động máy chủ**. Đợi lệnh thoát; đừng mở thêm bản khác khi đang dừng. Đóng tab chỉ đóng trang. Nếu launcher báo máy chủ đã chạy sẵn, nó chỉ mở trang: nhờ la-lead xác định cách dừng máy chủ đó. Với bản chạy bằng `live-assistant.service`, nhờ người phụ trách dừng dịch vụ; Ctrl+C ở terminal chỉ mở trang không dừng dịch vụ.

**Bản thử:** `bin/live-assistant --fake` chỉ khởi tạo bộ nghe/trả lời/đọc giả khi nó mở máy chủ mới. Nếu máy chủ đã chạy sẵn, thêm `--fake` không đổi máy chủ đó sang giả. Cờ này cũng không tự thay nguồn micro/hình của trang. Nhờ la-lead chuẩn bị bản thử và dữ liệu mẫu; không dùng lệnh này để mở thêm trên cổng đang soak hoặc tự suy mọi trang đang mở đều không gọi API.

## Chọn việc và trò chuyện

Chọn **Code**, **Nghiên cứu NestWidget**, **Viết tài liệu** hoặc **Chung**. Trợ lý chỉ xem và hướng dẫn; bạn tự bấm/gõ. Chỉ chia sẻ nội dung cần hỏi; đóng thông báo hoặc nội dung riêng trước khi chọn nguồn.

Nói tự nhiên. Ngừng dưới **5 giây** rồi nói tiếp vẫn cùng lượt; đếm ngược được đặt lại. Gửi ngay bằng **“xong”/“hết” ở cuối câu**, hoặc bấm **Gửi ngay** khi đang đếm ngược. Dùng phím: bấm vào chỗ trống trên trang rồi nhấn **Enter/Space**. Nếu dùng Tab để chọn một nút, Enter/Space sẽ thao tác nút đó; ô chọn hoặc tiêu đề mục cũng giữ cách dùng phím riêng. Trong ô nhập, Space vẫn là dấu cách, Enter gửi câu gõ. Câu “công việc chưa xong” không phải lệnh gửi. Có thể gõ câu hỏi trong ô rồi Enter.

Ví dụ: “Lỗi này nói gì, xong.” Muốn phân tích kỹ hơn, mở đầu chính câu hỏi bằng **“Nghĩ kỹ…”/“Nghĩ kĩ…”**. Theo L-36, hiện vẫn dùng **Haiku, không Sonnet**; câu này không cấp quyền mở thêm lần chạy trả tiền.

**Tôi đang dùng tai nghe:** chỉ tích khi thực sự đeo tai nghe. Dùng loa thì để trống: trợ lý tạm không nghe lúc đang nói để tránh tiếng vọng. Ô không tự kết nối/chọn tai nghe và không giữ qua lần tải lại trang. Chờ chế độ được xác nhận; nói chen trên thiết bị thật còn cần đo GĐ3. Khi cần dừng lời cũ, dùng **Hủy câu trả lời/Esc**.

## Lệnh nói và nút điều khiển

Lệnh nói **tắt mặc định**; giữ tắt trong buổi GĐ2 theo cấu hình bàn giao. Khi dùng hằng ngày sau buổi GĐ2, bật bằng **Cài đặt → Bật lệnh nói → Lưu cài đặt**. Chờ xác nhận; thay đổi áp dụng **từ lượt mới**, không đổi lượt đang xử lý. Nếu chưa bật hoặc báo chưa có hiệu lực, dùng nút/phím. Ô chọn lệnh nói đã có; tự quan sát/nhớ còn đợi mở cờ tổng sau buổi GĐ2.

| Việc cần làm | Nút/phím luôn nên biết | Khi lệnh nói đã bật |
|---|---|---|
| Đổi việc | Chọn Hồ sơ việc | “Chuyển sang chế độ code” hoặc tên hồ sơ cần dùng |
| Nhắc lại | Xem câu trả lời trên trang | “Nói lại” |
| Hủy lời cũ, giữ phiên | Hủy câu trả lời / Esc | “Thôi”, “dừng”, “dừng lại”, “im đi” khi trợ lý đang nói |
| Ngắt/tiếp tục nhìn | Tạm dừng nhìn / Tiếp tục nhìn | “Tạm dừng nhìn” / “Tiếp tục nhìn”, khi micro còn nghe |
| Ngắt micro | Tạm dừng nghe | “Tạm dừng nghe”; bật lại bằng nút/phím vì micro đã ngừng |
| Dừng cả phiên | Dừng phiên | “Dừng phiên” / “Kết thúc phiên” |

Tiền tố nghĩ kỹ/kĩ trong câu hỏi và dấu gửi xong/hết hoạt động cả khi lệnh nói tắt. Nói riêng “nghĩ kỹ đi” để đặt ý định cho câu sau cần bật lệnh nói. Khi dùng loa, trợ lý không nghe lúc đang phát nên hãy dùng Esc/nút; đừng dựa vào lệnh nói để ngắt. [Danh sách lệnh](voice-commands.md) có thêm các ca dễ nhầm.

## Cài đặt trên trang

Mở **Cài đặt**, chọn rồi **Lưu cài đặt**. Các thay đổi được lưu trong máy. **Đã lưu** khác **đã có hiệu lực**; nếu báo phần nào chưa áp dụng, tiếp tục dùng trạng thái cũ và nhờ la-lead kiểm tra.

| Mục | Cách dùng |
|---|---|
| Giọng VieNeu trong máy | Khi có danh sách, chọn đúng tên trong [25 giọng](vieneu-voices.md); mặc định **Ngọc Huyền**. Giọng mới dùng cho câu được chuẩn bị sau khi máy chủ đã áp dụng; không đổi đoạn đã chuẩn bị/đang phát hoặc giọng shop/Piper dự phòng. “Theo cấu hình” dùng giọng mặc định của cấu hình |
| Giữ máy thức | Theo L-40, giữ **Chỉ chặn tự ngủ; màn hình vẫn có thể tự khóa** (b). Chỉ khi trang xác nhận đang giữ máy thức mới coi là đã chặn. Dừng phiên bỏ chặn; không chặn khóa/ngủ thủ công |
| Bật lệnh nói | Tắt mặc định; giữ tắt trong buổi GĐ2. Khi dùng hằng ngày, lưu lựa chọn; có hiệu lực từ lượt mới khi được xác nhận |
| Tự quan sát / Ghi nhớ qua các buổi | L-38/L-39 đã duyệt, **chỉ mở sẵn sau buổi nghiệm thu GĐ2** theo L-41. Hiện báo “Đã duyệt, sẽ bật sau buổi nghiệm thu GĐ2.” Sau khi mở sẵn vẫn tắt mặc định; dùng nút riêng để bật/tắt tự quan sát theo phiên hoặc nhớ theo hồ sơ |
| Về mặc định | Bỏ **mọi thay đổi ở mục Cài đặt**, dùng lại cấu hình ban đầu; gửi yêu cầu ngay khi bấm. Chờ kết quả trước khi coi là đã khôi phục |

Khi phần nhớ đã được mở, chỉ lưu bản nháp sau khi xem/xác nhận. Ghi chú tách theo hồ sơ, giữ 30 ngày/tối đa 20 bản mỗi hồ sơ; có xem/sửa/xóa trong mục Ghi nhớ. Tệp nhớ ở máy, nhưng tạo tóm tắt vẫn có thể gửi chữ tới model. Tự quan sát cũng có thể tốn tiền dù quyết định im lặng. Hai chức năng đã được duyệt chính sách, chưa có nghĩa đã nghiệm thu.

## Phím tắt ngoài trang

`bin/la-ctl` điều khiển app **đang chạy**, không mở phiên đã dừng. Nếu chưa gán phím, vào Cài đặt GNOME → Bàn phím → Phím tắt tự tạo; kiểm tra tổ hợp còn trống rồi gán các lệnh:

```bash
/home/duckcy/work/live-assistant/bin/la-ctl --notify listen toggle
/home/duckcy/work/live-assistant/bin/la-ctl --notify vision toggle
/home/duckcy/work/live-assistant/bin/la-ctl --notify rechoose
```

Hai lệnh đầu tạm dừng/tiếp tục nghe hoặc nhìn. Lệnh cuối chỉ nhắc trên trang; bạn vẫn phải bấm **Chọn lại cửa sổ**. [README có ví dụ Super+Alt+L/V/R](../../server/app/README.md#phím-tắt-gnome-t54); chỉ dùng sau khi đã gán. Chưa tự gán phím trên máy. Lỗi token/quyền thì nhờ la-lead; không in/chia sẻ token điều khiển hoặc dùng key shop thay nó.

## Đọc bảng tiền

**Chi phí từng lượt** ghi model thực tế, token, **Tiền trả lời**, **Tiền đọc theo giọng**, tổng credit và đồng. VieNeu/Piper là **0đ tiền API giọng**; lượt vẫn có thể mất tiền model hoặc giọng shop. **Trong đó đã hủy** đã nằm trong tổng, không cộng lần hai. Hậu tố **Đã gửi chữ sang dịch vụ đọc của shop** ghi việc chữ đã ra ngoài, kể cả giọng trong máy thắng sau đó.

**Hệ số quy đổi do máy chủ cung cấp** (cấu hình đang đối chiếu: 3.250đ cho 1 credit); xem cột `credit_to_vnd` trong tệp **Tải CSV**. Trang không hiện con số hệ số này; `$` là credit shop. **Phiên này**/**Hôm nay** là tổng tương ứng. **Mức dùng quy đổi** có đơn vị credit/giờ và đ/giờ, chỉ là tốc độ hiện tại, không thay phép đo đủ 60 phút. Chưa có số thì hiện “Mức dùng mỗi giờ: chưa đủ số liệu”. **Ước tính**, **còn khoản chưa xác định**, **Đang cập nhật** đều chưa phải tiền cuối; thiếu số không có nghĩa 0đ. **Tải CSV** lưu bảng về máy, không gửi đi; không có hội thoại hoặc key.

Tiền gồm các lần dự phòng và soạn nền đã bỏ, kể cả chưa nghe tiếng. Trần soạn nền **40đ/bốn bản mỗi lượt**; trần phát triển **20.000đ/ngày cả team**, cảnh báo 16.000đ. Chạm trần thì phiên vẫn bật nhưng không gọi trả tiền mới; vẫn dùng được tạm dừng/Dừng phiên. Không tăng trần hoặc gửi liên tục để thử lại. Dừng/hủy không hoàn lại phí đã phát sinh; yêu cầu đã gửi có thể còn được xử lý để ghi đủ tiền, không phát lại kết quả cũ.

**L-43 đã chọn key riêng Live Assistant**, không dùng key chung AB Slides nữa. Ảnh usage AB Slides giải thích phần lớn chênh lệch T4.29 cũ (L-42); số thô cũ không đại diện tiền riêng Live Assistant. Vẫn đọc nốt request đã mở để ghi đủ tiền; Sonnet tạm tắt. Chỉ chụp usage/đo tiền trong GO và khoảng chạy riêng đã được la-lead cấp; [quy trình GĐ2](g2-owner-session.md#đối-soát-tiền-trước-và-sau-buổi) không phải quyền tự gọi API. Mục tiêu GĐ3 ≤7.000đ/giờ và sai lệch shop ≤10% cần bằng chứng riêng.

## Khi gặp lỗi

| Dấu hiệu | Cách xử lý |
|---|---|
| Chờ lâu | Phân biệt đếm ngược 5 giây với đã gửi. Sau khi gửi mà chậm, hủy lời cũ và chờ; tránh gửi liên tục vì có thể mất thêm tiền |
| Mất mạng/máy vừa thức dậy | Để trang tự nối lại; kiểm tra nghe/nhìn. Nguồn mất quyền thì chọn lại cửa sổ. Phiên đã chủ động dừng không tự mở lại |
| Không nghe bạn | Kiểm tra quyền Firefox, micro chọn đúng và nút nghe. Ở mục **Kiểm micro và loa**, sau khi đã **Bắt đầu** và đang nghe, nói thử một câu rồi xem vạch mức. Đang tạm dừng nghe thì bấm **Tiếp tục nghe** trước. Vạch mức chỉ đo âm, chưa chứng minh nghe đúng; không khẳng định mức thu hiện tại là 50% hoặc tự tăng tối đa |
| Báo đang khôi phục nhận giọng nói | Chờ thông báo sẵn sàng rồi nói lại câu bị bỏ; phiên vẫn bật. Nếu lỗi kéo dài, báo la-lead |
| Không nghe trợ lý/giọng đổi | Dùng **Phát âm thử**, kiểm loa/tai nghe. VieNeu có thể chuyển shop/Piper, chất giọng khác. Nếu chưa phát được, đọc câu trả lời trên trang; đừng tự gọi shop ngoài GO |
| Không thấy hình/con trỏ | Kiểm tra nguồn/nút nhìn; chia sẻ lại nếu đã mất nguồn. Bấm **Kiểm con trỏ**, giữ nội dung yên và di chuột 5 giây; mở **Đo đạc → Màn hình**, nhìn ảnh **Khung gửi gần nhất** để xác nhận. Phép kiểm chỉ tìm chuyển động giống con trỏ, chưa chứng minh model thấy nó |
| Cài đặt chưa áp dụng | Đọc phần nào chưa có hiệu lực; tiếp tục dùng trạng thái cũ. Nếu có xung đột, kiểm giá trị vừa tải lại rồi lưu. Không coi “Đã lưu” là đã đổi giọng hoặc giữ máy thức |
| Hết tiền/chi phí chưa rõ | Không gửi lại liên tục hoặc tăng trần. Phiên vẫn bật; tạm dừng nguồn nếu cần và báo la-lead |
| Lỗi cấu hình/không giữ máy thức | Báo lỗi đã che dữ liệu riêng. Chưa có xác nhận giữ thức thì máy vẫn có thể tự ngủ/khóa; không dán key vào chat/ảnh |

Vạch micro và âm thử được xử lý trong trang, không gọi dịch vụ đọc. Khi phiên bật và đang nghe, lời nói vẫn có thể thành câu hỏi gửi tới trợ lý; dùng câu mẫu để thử. “Đã thử phát” vẫn cần chính bạn nghe xác nhận.

## Đổi model hoặc sửa cấu hình

Ưu tiên đổi giọng/lệnh nói trong **Cài đặt**. Khi cần sửa tệp, nhờ la-lead kiểm tra: `config/config.toml` là cấu hình gốc, thay đổi đã lưu trên trang có thể ghi đè nó. **Về mặc định** xóa các ghi đè của trang. Không dùng cấu hình bench cũ thay app.

Dừng phiên, đợi phần đang xử lý kết thúc rồi dừng máy chủ. Sao lưu trong dự án, sửa giá trị có trong [schema](../../config/SCHEMA.md), khởi động lại sau khi được phép. Không chạy thử model hoặc gọi shop để kiểm khi chưa có GO riêng.

| Phần | Giá trị cần biết |
|---|---|
| `[[tts.chain]]`, `engine="vieneu_local"` | `voice="Ngọc Huyền"` hoặc đúng tên trong bảng 25 giọng. Giữ dấu/hoa thường; Hải Đăng và bí danh Minh Quân là một giọng |
| `[[tts.chain]]`, `engine="openai"` | Dự phòng `model="gpt-4o-mini-tts"`, `voice="coral"`; giữ Piper, không thêm lại Gemini. Không tự gọi thử ngoài GO |
| `[brain.policy]` | `light_model` và tạm thời `heavy_model` đều là `claude-haiku-4-5-20251001` theo L-36. Không tự bật Sonnet. `voice_commands` mặc định false; Cài đặt có thể ghi đè. `observe`/`memory` chỉ mở sẵn sau buổi GĐ2 theo L-41 |
| `[voice]` | Chờ `end_of_turn_silence_ms=5000`, `speculative_stt=true`; dùng ô tai nghe cho phiên, không tự bật nói chen cho loa |
| `[cost]` | Giới hạn đã chốt; không tự tăng khi bị chặn |

Tệp cấu hình chỉ chứa **đường dẫn** tới key; không chứa key. Theo L-43, dùng đường dẫn key riêng `~/.config/shopaikey/live-assistant.key`; không dùng key cũ chung với AB Slides. Không chép key vào lệnh, cấu hình, chat hoặc ảnh báo lỗi.

## Nhớ về riêng tư

- Giọng gốc được nhận dạng trong máy. Chữ tạm, bối cảnh và hình được phép vẫn có thể gửi tới model trong khoảng ngừng.
- VieNeu đọc trong máy; khi chưa mở yêu cầu shop đọc dự phòng thì không gửi thêm chữ để tạo giọng. Khi shop được gọi, trang phải báo việc đã gửi, kể cả VieNeu thắng sau đó. Giọng trong máy không làm toàn ứng dụng thành ngoại tuyến.
- Mỗi câu hỏi có thể dùng ảnh còn hợp lệ trong RAM. Mặc định không lưu ảnh/âm thanh; tạm dừng ngăn phần tương ứng nhận/gửi mới, không thu hồi dữ liệu đã gửi.
- Chỉ chia sẻ nội dung cần hỏi; gặp nội dung không nên chia sẻ thì **Dừng phiên**. Phép thử cho team dùng dữ liệu mẫu; không gửi key, mật khẩu hoặc màn hình cá nhân cho người review/agy.
