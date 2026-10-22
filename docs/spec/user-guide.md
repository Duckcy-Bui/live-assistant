# Hướng dẫn dùng Live Assistant hằng ngày

T5.23, cập nhật ngày 22/10/2026 theo L-34–L-37. Giọng chính chuyển sang **VieNeu trong máy, mặc định Ngọc Huyền**; phần nối VieNeu vào app đang triển khai ở T4.40. Phiên liên tục và bảng tiền đã có phần triển khai, còn chờ kiểm chạy dài và nghiệm thu. **L-36 vẫn HOLD mọi API thật, kể cả một request thử; hiện chỉ dùng `--fake` tới khi la-lead mở lại.** Sonnet tạm ngừng, nghĩ kỹ dùng Haiku theo chính sách tạm. Tài liệu không xác nhận GĐ2–4 đã đạt.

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
bin/live-assistant --fake
```

Lệnh dùng `config/config.toml`, chờ `/ready`, kiểm chính sách tải nội dung CSP rồi mở Firefox tại [http://127.0.0.1:8770/](http://127.0.0.1:8770/). Cho phép micro, chọn **Chia sẻ cửa sổ** nếu cần nhìn, rồi **Bắt đầu**. Bạn tự chọn nguồn trong hộp thoại GNOME. Lệnh trên dùng nguồn giả, không gọi API. Khi la-lead mở API trở lại mới bỏ `--fake` để dùng model/giọng thật.

Bấm **Dừng phiên**, rồi **Ctrl+C ở terminal đã bật máy chủ** để tắt app. Nếu lệnh báo đã chạy sẵn thì nó chỉ mở trang; nhờ người phụ trách xác định terminal đang giữ máy chủ để tắt. Đóng tab không tắt máy chủ.

Theo **L-34**, sau **Bắt đầu**, phiên phải chạy liên tục tới khi bạn bấm **Dừng phiên**; nếu lệnh nói đã bật, **“Dừng phiên”/“Kết thúc phiên” (VC-12)** cũng kết thúc phiên. Hiện nhóm lệnh nói còn tắt mặc định nên hãy dùng nút. Im lặng lâu, chuyển tab hoặc hết tiền không tự kết thúc phiên. Tạm dừng nghe/nhìn hay Esc chỉ dừng phần tương ứng, vẫn giữ phiên.

Giữ trang Firefox mở; có thể chuyển sang tab/cửa sổ khác. Khi kết nối mất ngắn, máy chủ khởi động lại hoặc máy thức dậy, trang phải tự nối lại; phiên cũ không còn thì mở phiên mới theo lựa chọn nghe/nhìn trước đó. Nguồn chia sẻ mất quyền vẫn cần bạn bấm chọn lại. Chỉ khi trang báo **Đang giữ máy thức** mới xác nhận đang chặn tự ngủ. Chế độ mặc định `suspend` vẫn cho màn hình tự khóa; `idle+suspend` mới chặn cả tự khóa do không dùng. Dừng phiên bỏ chặn. Khả năng chạy liên tục còn cần kiểm, không suy đã đạt chỉ vì máy chủ còn chạy.

**Dừng phiên** kết thúc nghe/nhìn/phát và chặn cuộc gọi mới, không tự nối lại thành phiên bật. Muốn mở lại, bấm **Bắt đầu trên trang**; `la-ctl` không khởi động lại phiên đã dừng.

## Chọn việc và trò chuyện

Chọn **Code**, **Nghiên cứu NestWidget**, **Viết tài liệu** hoặc **Chung**. Bối cảnh hội thoại tách theo hồ sơ; đổi hồ sơ không tự trộn nội dung của việc khác.

Ngừng dưới **5 giây** rồi nói tiếp vẫn cùng lượt; trang đếm lại “Đang chờ bạn nói tiếp”. Muốn gửi ngay, thêm **“xong”/“hết”** ở cuối câu, hoặc **Enter/Space** khi trang đang chờ, ngoài ô nhập/nút/hộp chọn. Ví dụ: “Lỗi này nói gì, xong.” Câu “công việc chưa xong” không phải dấu gửi.

**Ô “Tôi đang dùng tai nghe” đã có, mặc định không tích.** Dùng loa thì để trống: trợ lý không nghe trong lúc đang nói, giúp tránh tự nghe tiếng mình. Khi thực sự đeo tai nghe, tích ô để nghe và nói đồng thời, cho phép nói chen; chờ trang báo chế độ đang áp dụng. Ô không tự kết nối/chọn tai nghe và không lưu qua lần tải lại trang. Khả năng nói chen ≤0,5 giây trên thiết bị thật vẫn phải qua bài đo GĐ3; trước đó dùng **Hủy câu trả lời/Esc**. Trợ lý chỉ hướng dẫn, bạn tự bấm/gõ.

## Lệnh nói và nút điều khiển

**Nhóm lệnh nói T5.1 đã gộp nhưng đang tắt mặc định:** `[brain.policy] voice_commands = false`. Hiện dùng nút, ô chọn và phím tắt. Sau nghiệm thu GĐ2, la-lead mới bật/kiểm nhóm lệnh đổi hồ sơ, nghe/nhìn, nói lại, hủy lời và dừng phiên; không dựa vào “dừng phiên” bằng lời khi cờ còn tắt.

| Bạn muốn | Cách dùng hiện tại |
|---|---|
| Đổi hồ sơ | Chọn hồ sơ trên trang |
| Nghĩ kỹ một câu | Mở đầu chính câu hỏi bằng **“Nghĩ kỹ…”/“Nghĩ kĩ…”**; **L-36 tạm dùng Haiku, không Sonnet**. Trang phải ghi rõ model nhanh; API vẫn đang HOLD |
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

Theo **L-35**, bảng **Chi phí từng lượt** thêm một dòng sau mỗi câu trả lời, mới nhất ở trên: lượt, model thật, token vào/ra, tiền model, tiền giọng theo engine, phần đã hủy, tổng **credit ($)** và **đồng**. VieNeu và Piper đọc trong máy là **0đ tiền API giọng**; lượt vẫn có tiền model và có thể có tiền giọng shop dự phòng. Cột **Trong đó đã hủy** là phần đã nằm trong tổng, không cộng lần hai. Thiếu dữ liệu thì bảng ghi Đang cập nhật, không tự điền số.

Hiện **1 credit = 3.250đ**, lấy từ cấu hình; `$` ở đây là credit shop. **Phiên này** cộng tiền phiên; **Hôm nay** cộng tiền ngày; **Mức dùng quy đổi/giờ** là tốc độ chi phí, chưa phải số đo đủ 60 phút. Nhãn **Ước tính**, **còn khoản chưa xác định**, **Đang cập nhật** đều chưa phải tiền cuối; thiếu dữ liệu không có nghĩa 0đ. Nút **Tải CSV** tải bảng về máy, không gửi ra ngoài; chỉ có số liệu chi phí, không có nội dung hội thoại hay key.

Tiền gồm model, giọng đọc, dự phòng và bản soạn nền đã hủy, kể cả chưa nghe tiếng. Soạn nền tối đa **40đ/bốn bản mỗi lượt** theo L-27; đạt trần thì chờ chốt, vẫn nghe bạn. API phát triển **cả team** tối đa **20.000đ/ngày**, báo ở **16.000đ**. Theo L-34, chạm trần tiền thì **phiên vẫn bật nhưng tạm ngừng trả lời**: ngừng cuộc gọi API trả tiền mới, nghe/nhìn giữ theo lựa chọn của bạn. Không tự tăng trần; bạn vẫn dùng được nút tạm dừng và Dừng phiên. Mục tiêu GĐ3 **≤7.000đ/giờ** cần số đo riêng.

Tiền shop được đối chiếu bằng hai lần chụp số usage trước/sau một khoảng không có agent khác gọi API, theo [quy trình GĐ2](g2-owner-session.md#đối-soát-tiền-trước-và-sau-buổi). `unknown` vẫn là tiền chưa chốt, không tự trừ để làm đẹp sai lệch ±10%; chưa đối chiếu được thì giữ chưa đo.

## Khi gặp lỗi

| Dấu hiệu | Cách xử lý |
|---|---|
| Shop chậm/lỗi | Phân biệt đếm ngược 5 giây với đã gửi. Sau khi gửi mà chờ lâu, hủy và thử lại sau; vẫn có thể tốn tiền, tránh bấm liên tục |
| Mất mạng/máy vừa thức dậy | Trang phải tự nối lại theo L-34, giữ lựa chọn nghe/nhìn. Kiểm tra trạng thái; nếu nguồn đã mất quyền, bấm chọn lại. Sau khi bạn chủ động Dừng phiên, trang không được tự bật lại |
| Không nghe bạn | Kiểm tra quyền Firefox, micro đang chọn và nút nghe. Mức thu đã chốt 50%; nhờ người phụ trách kiểm tra thay vì tăng tối đa |
| Giọng thay đổi hoặc không phát | L-37 dùng **VieNeu trong máy → gpt-4o-mini-tts của shop → Piper trong máy**. VieNeu chưa có audio sau 1,0 giây có thể mở shop; giọng dự phòng có thể khác. Khi yêu cầu shop được mở, chữ câu trả lời được gửi ra ngoài để đọc, kể cả VieNeu thắng sau đó. App tự khôi phục giọng trong máy. Nếu vẫn không có tiếng, đọc chữ/kiểm thiết bị phát. L-36 HOLD API vẫn giữ; không tự gọi shop khi chưa được mở lại |
| Không thấy hình | Kiểm tra nguồn và nút nhìn; chia sẻ lại nếu đã dừng nguồn. Ảnh quá cũ phải báo thiếu ảnh hiện tại |
| Kiểm con trỏ | Khi đang chia sẻ và nhìn bật, bấm **Kiểm con trỏ**, giữ yên nội dung rồi di chuột 5 giây. Phép kiểm tìm chuyển động giống con trỏ trong trang; nhìn ảnh xem trước để xác nhận. Không có kết quả thì nói tên vị trí cần hỏi hoặc thử nguồn chia sẻ khác |
| Hết ngân sách | Phiên vẫn bật nhưng tạm ngừng trả lời. Không bấm gửi lại liên tục hoặc tăng trần; tạm dừng nguồn nếu cần và báo la-lead |
| Lỗi cấu hình/không giữ máy thức được | Báo la-lead lỗi đã che dữ liệu riêng; không dán key vào chat/ảnh. Chưa có trạng thái xác nhận giữ máy thức thì máy vẫn có thể tự ngủ/khóa |

## Đổi giọng hoặc model

L-24 dùng **`config/config.toml`** chung với `[app]`, `[voice]`, `[brain]`/`[brain.policy]`, `[tts]`, `[cost]`; loader/schema do la-brain bàn giao. Không dùng tệp bench cũ thay cho app thật.

Dừng phiên, đợi tác vụ nền kết thúc rồi dừng máy chủ. Sao lưu cấu hình trong dự án, sửa **giá trị đã có** theo [schema](../../config/SCHEMA.md), rồi khởi động lại. Theo L-36, chưa thử câu có API, hiện dùng fake. Lỗi thì khôi phục bản sao; hướng dẫn này dùng cách khởi động lại để áp dụng.

| Phần | Giá trị cần biết |
|---|---|
| `[[tts.chain]]`, `engine="vieneu_local"` | Khi T4.40 đã tích hợp, sửa **`voice = "Ngọc Huyền"`** thành đúng một tên trong [bảng 25 giọng](vieneu-voices.md). Giữ hoa thường/dấu; Hải Đăng và bí danh Minh Quân cùng một giọng. Nếu chưa có mục VieNeu, chờ bản cập nhật từ người phụ trách |
| `[[tts.chain]]`, `engine="openai"` | Giọng shop dự phòng: `model="gpt-4o-mini-tts"`, `voice="coral"`. Chỉ sửa giọng shop hợp lệ khi cần; giữ Piper dự phòng, không thêm lại Gemini. Đổi giọng VieNeu không tự đổi các giọng dự phòng |
| `[brain.policy]` | `light_model`: `claude-haiku-4-5-20251001`; L-36 dùng `heavy_model` tạm cùng Haiku, không tự bật Sonnet; `voice_commands=false` giữ đến sau nghiệm thu GĐ2 |
| `[voice]` | `end_of_turn_silence_ms=5000`, `speculative_stt=true`, mặc định `half_duplex=true` khi dùng loa; dùng ô tai nghe cho phiên thay vì tự bật nói chen cho loa |
| `[cost]` | Giới hạn đã chốt; không tự tăng khi bị chặn |

Config chỉ chứa **đường dẫn** tới `~/.config/shopaikey/key`, không chứa key. Không chép key vào lệnh, cấu hình hay ảnh báo lỗi.

## Nhớ về riêng tư

- Giọng gốc nhận dạng trong máy. Chữ tạm, bối cảnh và hình được phép vẫn có thể gửi tới model để soạn câu trả lời ngay trong khoảng ngừng.
- **Mặc định VieNeu đọc trong máy**, không gửi thêm chữ câu trả lời ra ngoài để tạo giọng. Nếu tầng shop dự phòng được gọi, chữ câu trả lời được gửi tới shop; trang phải thông báo, kể cả sau đó VieNeu phát trước. Giọng trong máy không có nghĩa toàn ứng dụng không dùng mạng.
- Mỗi câu hỏi có thể dùng ảnh còn hợp lệ trong RAM. Mặc định không lưu hình; dừng không thu hồi dữ liệu đã gửi.
- Chỉ chia sẻ cửa sổ cần dùng, đóng nội dung riêng/thông báo; thấy nội dung không nên chia sẻ thì **Dừng phiên**.
- Không gửi key, mật khẩu, màn hình cá nhân cho người review/agy. Log mặc định không lưu audio/chữ hội thoại.
