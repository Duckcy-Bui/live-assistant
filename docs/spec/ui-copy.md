# Câu chữ tiếng Việt cho giao diện

Bản nội dung hiển thị, cập nhật T5.14 ngày 22/10/2026. Các mục 8–9 đối chiếu mã giao thức; không thay contract hoặc chứng minh tính năng đã nghiệm thu. Các chỗ trong `{ngoặc}` là giá trị thật do ứng dụng điền; không hiển thị nguyên dấu ngoặc cho người dùng. Thiết kế đã duyệt chưa chứng minh giao diện đã chạy đúng.

## 1. Màn hình ban đầu

| Vị trí | Nội dung |
|---|---|
| Tên ứng dụng | Live Assistant |
| Mô tả | Trợ lý giọng nói tiếng Việt, cùng bạn xem cửa sổ đang chia sẻ. |
| Hướng dẫn | Chọn hồ sơ việc, chia sẻ cửa sổ nếu cần, rồi bấm “Bắt đầu”. |
| Phạm vi | Trợ lý chỉ xem và hướng dẫn. Bạn tự bấm và nhập nội dung. |
| Giới hạn quan sát | Trợ lý chỉ thấy hình được gửi từ cửa sổ hoặc màn hình bạn chia sẻ, không thấy mọi thứ trên máy. |
| Riêng tư | Giọng nói được nhận dạng trong máy. Chữ từ lời nói, phần hội thoại cần thiết và hình bạn chia sẻ được gửi tới {nhà cung cấp xử lý}. Chữ câu trả lời được gửi tới {dịch vụ đọc}. Mặc định không lưu hình màn hình trên máy. |
| Chia sẻ an toàn | Nên chọn một cửa sổ và đóng nội dung riêng tư trước khi chia sẻ. |
| Dữ liệu đã gửi | Tạm dừng ngăn gửi dữ liệu mới. Dữ liệu đã gửi trước đó không thể thu hồi. |
| Chưa được phép gửi | Chưa bật gửi dữ liệu ra ngoài. Cần hoàn tất phần cho phép trước khi trò chuyện. |

Chỉ nêu tên nơi nhận đang dùng thật. Không điền tên nhà cung cấp dự phòng như thể đã được phép gửi tới đó. Lời nhắc này phải xuất hiện trước lần đầu gửi dữ liệu; việc xác nhận phải theo thiết kế được chủ dự án duyệt.

## 2. Nút, nhãn và lời gợi ý

| Chức năng | Chữ hiển thị | Lời giải thích ngắn |
|---|---|---|
| Chọn việc | Hồ sơ việc | Chọn cách trợ lý hỗ trợ bạn. |
| Bốn lựa chọn | Code / Nghiên cứu NestWidget / Viết tài liệu / Chung | Đổi hồ sơ để tập trung vào việc đang làm. |
| Chọn nguồn hình | Chia sẻ cửa sổ | Bạn chọn cửa sổ hoặc màn hình trong hộp thoại của Firefox. |
| Đổi nguồn hình | Chọn lại cửa sổ | Chọn nội dung khác để chia sẻ. |
| Mở phiên | Bắt đầu | Bật nghe liên tục; hình chỉ được dùng khi bạn đã chia sẻ và cho phép. |
| Chốt câu hỏi đang chờ theo L-17 | Gửi ngay | Enter/Space trên vùng điều khiển, hoặc nói “xong”/“hết” ở cuối câu để gửi ngay. |
| Kết thúc phiên | Dừng phiên | Dừng nghe, nhìn và lời đang phát; chặn cuộc gọi mới. Tiền đã phát sinh vẫn được tính. Bật lại bằng nút hoặc phím tắt. |
| Ngắt micro | Tạm dừng nghe | Không nhận lời nói mới. Bấm “Tiếp tục nghe” để bật lại. |
| Bật lại micro | Tiếp tục nghe | Trợ lý có thể nghe bạn trở lại. |
| Ngắt nhìn | Tạm dừng nhìn | Ngừng lấy và gửi hình mới. |
| Bật lại nhìn | Tiếp tục nhìn | Dùng hình mới từ cửa sổ đang chia sẻ. |
| Hủy lời đang phát | Hủy câu trả lời | Dừng lời cũ và hủy lượt đang chạy; giữ phiên để bạn hỏi câu mới. Phím Esc có cùng tác dụng. |
| Khu vực lời nói | Bạn nói | Lời nhận dạng có thể sai; hãy kiểm tra khi có tên hoặc số quan trọng. |
| Khu vực trả lời | Trợ lý trả lời |  |
| Cài đặt | Cài đặt | Giọng đọc, hồ sơ việc và giới hạn chi phí. |

## 3. Trạng thái luôn nhìn thấy được

Hiển thị riêng nghe, nhìn, xử lý và kết nối: tạm dừng nhìn không đồng nghĩa tạm dừng nghe. Dùng cả chữ hoặc biểu tượng có nhãn, không chỉ đổi màu.

| Tình huống | Nội dung |
|---|---|
| Chưa bắt đầu | Chưa bắt đầu |
| Micro đang nhận | Đang nghe |
| Micro dừng | Đã tạm dừng nghe |
| Đang nhận dạng | Đang nhận lời nói… |
| Đang trong cửa sổ chờ 5 giây | Đang chờ bạn nói tiếp — còn {số giây} giây. |
| Có bản soạn nền, chưa chốt lượt | Đang chuẩn bị câu trả lời, chưa phát. Bạn vẫn có thể nói tiếp. |
| Đã gửi ngay/chốt hết thời gian chờ | Đã gửi câu hỏi. |
| Đã đạt giới hạn soạn nền L-22 | Vẫn đang nghe. Câu trả lời sẽ được chuẩn bị khi bạn gửi. |
| Đang chờ câu trả lời | Đang chuẩn bị câu trả lời… |
| Lượt đã chọn Sonnet theo L-11 | Đang nghĩ kỹ… |
| Haiku dự phòng đã tạo câu trả lời cho lượt nghĩ kỹ | Lượt này dùng model nhanh dự phòng. |
| Đang phát giọng | Đang trả lời — bạn có thể nói chen. |
| Có nguồn hình và đang lấy hình | Đang nhìn: {tên cửa sổ} |
| Không có nguồn hình | Chưa chia sẻ cửa sổ |
| Đã tạm dừng nhìn | Đã tạm dừng nhìn |
| Chưa có hình mới | Chưa có hình mới. Trợ lý chưa thể xác nhận nội dung hiện tại. |
| Không thấy con trỏ | Chưa thấy con trỏ trong hình được chia sẻ. Bạn có thể nói tên mục cần xem. |
| Đã đổi hồ sơ | Đã chuyển sang hồ sơ {tên hồ sơ}. |
| Đã hủy lượt trả lời | Đã hủy câu trả lời |
| Đã dừng phiên | Đã dừng phiên. Bật lại bằng nút hoặc phím tắt. |
| Đang nối lại | Mất kết nối. Đang thử kết nối lại… |
| Nối lại thành công | Đã kết nối lại. |

Không dùng “Đang nhìn” nếu chỉ còn ảnh cũ hoặc nguồn đã dừng. Không dùng “Đã kết nối lại” để ngụ ý micro hoặc chia sẻ màn hình đã tự bật lại. Khi micro dừng, nút và phím tắt là cách tiếp tục; không bảo người dùng nói “tiếp tục nghe” qua micro đang tắt.

Chỉ hiển thị “bạn có thể nói chen” khi chức năng nói chen đã hoạt động và được kiểm thử. Ở giai đoạn 2, dùng “Đang trả lời…” nếu chức năng này chưa sẵn sàng. Tương tự, chỉ hiện lựa chọn đổi hồ sơ, ghi nhớ và dịch vụ dự phòng khi chức năng tương ứng đã có.

Theo **L-10**, “dừng”, “thôi”, “dừng lại”, “im đi” khi trợ lý đang nói chỉ hủy câu trả lời; không tắt micro hoặc kết thúc phiên. “Dừng phiên”, “kết thúc phiên” mới dừng toàn bộ phiên. Sau khi hủy, không phát thêm câu xác nhận thành tiếng; sau khi dừng phiên, chỉ hiển thị xác nhận, không gọi TTS mới. Không gắn nhãn “Dừng” chung cho hai nút khác tác dụng.

“Đang nghĩ kỹ…” là trạng thái khi đã chọn Sonnet theo L-11, không phải xác nhận đã có kết quả. Nếu Haiku dự phòng tạo lời đáp, phải cập nhật đúng; không giữ cách diễn đạt khiến người dùng tưởng Sonnet đã trả lời. Không đọc trạng thái chờ để lấy mốc độ trễ nghe được tiếng. Theo L-13, trả lời tiếp về cùng cửa sổ vẫn có thể dùng khung còn hợp lệ trong RAM dù trang không gửi lại byte ảnh; chỉ báo thiếu hình mới khi thực sự không còn ảnh hiện tại hợp lệ.

Theo **L-17/L-22**, mặc định chờ im lặng 5 giây, hiển thị số còn lại theo đồng hồ thực; người dùng nói tiếp thì đặt lại đếm ngược và bỏ bản soạn cũ. STT tạm ở 450 ms; chỉ mở soạn LLM/TTS khi ngừng ≥700 ms và chữ đổi. Chỉ hiện trạng thái chuẩn bị, không đọc hoặc hiện nội dung câu trả lời đang đệm trước `turn_final_ms`. Mỗi lượt tối đa bốn bản soạn nền/40đ (L-27), mỗi bản hai attempt, mỗi phiên hai request LLM đồng thời. Đạt giới hạn soạn nền không có nghĩa micro đã dừng; vẫn nghe và chốt theo cửa sổ 5 giây hoặc gửi ngay.

Enter/Space chỉ gửi khi đang ở vùng điều khiển của trang và có lượt chờ; không chặn gõ khoảng trắng/xuống dòng, nhập tiếng Việt hoặc phím trong ô nhập, nút khác hay hộp thoại Firefox/GNOME. “Xong”/“hết” phải là dấu kết thúc có chủ ý, không phải từ trong “chưa xong”, “đọc từ hết”. Bỏ dấu gửi ngay khỏi nội dung câu hỏi; không dùng chúng làm lệnh dừng phiên. Các trạng thái chờ chỉ hiển thị, không gọi TTS để đọc đếm ngược.

## 4. Chi phí

| Vị trí/tình huống | Nội dung |
|---|---|
| Tiền của phiên | Phiên này: {số tiền}đ |
| Số chưa đối chiếu | Chi phí tạm tính: {số tiền}đ |
| Có cuộc gọi chưa tính xong | Đang cập nhật chi phí. Một số cuộc gọi chưa có số tiền cuối cùng. |
| Có yêu cầu dự phòng chạy song song | Tiền gồm cả yêu cầu dự phòng và yêu cầu đã hủy. |
| Có phần soạn nền bị hủy khi nói tiếp | Tiền gồm cả câu trả lời đã soạn sẵn rồi hủy. |
| Chưa có số liệu | Chưa tính được chi phí. Không hiển thị 0đ khi thiếu số liệu. |
| Ngân sách phát triển chung | API phát triển hôm nay, cả team: {đã dùng}đ / 20.000đ |
| Đạt 80% trần | Đã dùng 16.000đ, bằng 80% ngân sách API phát triển hôm nay. Đã báo người điều phối. |
| Đạt 100% trần | Đã hết ngân sách API phát triển hôm nay: 20.000đ. Đã dừng gọi API thật. |
| Không đủ tiền cho lần gọi mới | Ngân sách còn lại chưa đủ cho lần gọi tiếp theo. Đã dừng gọi API thật. |
| Chưa biết tổng chi phí team | Chưa xác nhận được ngân sách còn lại của cả team. Tạm dừng gọi API thật. |

Chỉ hiển thị “Đã báo người điều phối” khi đã thực sự báo. Phân biệt ngân sách phát triển của cả team với giới hạn sử dụng hằng ngày người dùng đặt trong cài đặt. Với giới hạn sử dụng, dùng “Chi phí hôm nay: {đã dùng}đ / {giới hạn}đ”; không tự đặt giới hạn mới thay chủ dự án.

## 5. Lỗi và cách tiếp tục

| Tình huống | Nội dung và hành động |
|---|---|
| Không cho phép micro | Chưa được phép dùng micro. Cho phép micro trong Firefox rồi thử lại. |
| Chưa chọn nguồn hình | Bạn chưa chia sẻ cửa sổ. Có thể thử chia sẻ lại hoặc tiếp tục hỏi bằng lời. |
| Dừng chia sẻ từ Firefox | Cửa sổ đã ngừng chia sẻ. Chọn “Chia sẻ cửa sổ” nếu muốn trợ lý nhìn tiếp. |
| Không hiểu lời nói | Tôi chưa nghe rõ. Bạn nói lại câu vừa rồi nhé. |
| Không đọc được chữ | Tôi chưa đọc rõ phần này. Bạn có thể phóng to hoặc đọc lại dòng chữ không? |
| Chờ quá lâu | Câu trả lời đang chậm. Bạn có thể dừng chờ và thử lại. |
| Nhà cung cấp lỗi | Dịch vụ trả lời đang gặp lỗi. Bạn có thể thử lại sau. |
| Dùng dự phòng đã được phép | Dịch vụ chính gặp lỗi. Đang dùng {nhà cung cấp dự phòng}. |
| Chưa được phép dùng dự phòng | Dịch vụ chính gặp lỗi. Chưa có dịch vụ dự phòng được phép dùng. |
| Piper cục bộ đã sẵn sàng và đang dùng | Đang dùng giọng đọc trong máy. Chất giọng có thể khác. |
| Không đọc thành tiếng được | Chưa phát được giọng đọc. Bạn vẫn có thể đọc câu trả lời bên dưới. |
| Mất ghi nhớ | Chưa đọc được ghi chú buổi trước. Bạn có thể nhắc lại việc đang dở. |
| Nhờ bấm/gõ hộ | Tôi có thể chỉ từng bước. Bạn tự bấm và nhập nội dung nhé. |

Không đưa key, địa chỉ xác thực, nội dung màn hình hay lỗi máy chủ thô vào thông báo lỗi. Không hứa thử lại miễn phí hoặc tự gọi lại vô hạn. Chỉ nói “Đã lưu ghi chú” sau khi lưu thành công; nếu chưa lưu, dùng “Chưa lưu được ghi chú buổi này”.

Theo L-31/L-32, giọng chính OpenAI → Piper trong máy; không dùng Gemini TTS. Chỉ hiện thông báo chuyển giọng khi engine đó thực sự được dùng; có thể đổi giọng theo từng câu. Không tự coi thông báo dự phòng là bằng chứng độ trễ đạt.

## 6. Câu lệnh nói gợi ý (gửi ngay ở GĐ2, các lệnh khác theo tính năng đã có)

- “Tạm dừng nhìn.” / “Tiếp tục nhìn.”
- “Tạm dừng nghe.” Khi đã dừng, bật lại bằng nút hoặc phím tắt.
- “Chuyển sang chế độ code.”
- “Chuyển sang chế độ nghiên cứu NestWidget.”
- “Chuyển sang chế độ viết tài liệu.” / “Chuyển sang chế độ chung.”
- “Nghĩ kỹ đi.”
- “Lỗi này nói gì, xong.” / “Chỉ bước tiếp theo, hết.” để gửi câu hỏi ngay.
- “Nói lại.”
- “Dừng.” / “Thôi.” khi trợ lý đang nói: chỉ hủy câu trả lời.
- “Dừng phiên.” / “Kết thúc phiên.” Bật lại bằng nút hoặc phím tắt.
- “Lần trước mình dừng ở đâu?”
- “Tóm tắt buổi.”

Biến thể tự nhiên, hành vi và các câu dễ nhận nhầm nằm ở `docs/spec/voice-commands.md`.

L-17/L-18/L-19/L-21 đã được chủ dự án duyệt: không hiển thị Q1/Q3 là đang chờ trả lời, không hứa phản hồi ≤5 giây cho lượt nghĩ kỹ. Ngưỡng GĐ3 là thường ≤3,5 giây/nghĩ kỹ ≤10 giây, tính từ chốt lượt; GĐ2 ≤6 giây. Giới hạn soạn nền theo L-22 vẫn áp dụng khi gửi sớm được bật.

## 7. Cách kiểm tra nội dung

Đọc từng thông báo trong đúng tình huống, kiểm tra nút hành động có thật và trạng thái hiển thị đúng. Thử các trường hợp thiếu hình, micro bị chặn, mất mạng, hết tiền và mở lại phiên. Kiểm tra bằng dữ liệu giả; không lấy màn hình cá nhân làm ảnh minh họa. Các thông báo này là đề xuất nội dung, chưa phải bằng chứng giao diện đã chạy đúng.

## 8. Tự quan sát (T5.14)

Đối chiếu [websocket.md mục 4.14](../contracts/websocket.md#414-tự-quan-sát-t56-đã-chốt-với-la-brain-mặc-định-tắt) và [đặc tả quan sát](observe-mode.md). Mặc định cổng tính năng tắt. Mã trong cột trái dành cho người triển khai; người dùng chỉ thấy câu chữ bên phải. Thông báo chỉ hiện chữ, không gọi TTS và không thay đèn nghe/nhìn.

| Nút / điều kiện thật | Chữ hiển thị và hành động |
|---|---|
| `available=false` hoặc thiếu `welcome.observe` | Ẩn mục Tự quan sát; không cho nút bật vượt cổng cấu hình. |
| Nút `observe_set enabled=true/false` | **Tự quan sát: Tắt** / **Tự quan sát: Bật**. Gợi ý: “Khi màn hình đổi đáng chú ý, trợ lý có thể nhắc một câu. Bạn vẫn tự thao tác.” |
| Đã gửi `observe_set`, chưa được xác nhận | “Đang cập nhật tự quan sát…” Giữ trạng thái cũ tới `observe_config`; không báo đã bật sớm. |
| `observe_config.enabled=false` | “Tự quan sát đang tắt.” |
| `enabled=true`, `paused_reason=null`, đủ điều kiện | “Đã bật tự quan sát cho cửa sổ đang chia sẻ.” Đây là chờ quan sát, không khẳng định đã gửi ảnh hay model đang xem. |
| `enabled=true`, trang đang tạm dừng nghe | “Tự quan sát tạm ngừng vì bạn đã tạm dừng nghe.” |
| `enabled=true`, trang đang tạm dừng nhìn | “Tự quan sát tạm ngừng vì bạn đã tạm dừng nhìn.” |
| Chưa có nguồn chia sẻ hợp lệ | “Chia sẻ cửa sổ để dùng tự quan sát.” Nút: “Chia sẻ cửa sổ”. Không tự mở quyền chia sẻ. |
| Phiên đang dừng / trang đang ẩn | “Tự quan sát tạm ngừng vì phiên đã dừng.” / “Tự quan sát tạm ngừng khi trang không hiển thị.” |
| Người dùng đang nói / trợ lý đang trả lời | “Tự quan sát đang chờ cuộc trò chuyện.” Không chen lời nhắc vào lượt đang chạy. |
| `enabled=true`, `paused_reason="budget"` | **“Đã hết ngân sách tự quan sát trong giờ này.”** Gợi ý: “Đã tạm ngừng nhắc tự động. Bạn vẫn có thể hỏi nếu ngân sách chung còn đủ.” |
| Đổi hồ sơ / phiên mới / nối lại, máy chủ xác nhận `enabled=false` | “Tự quan sát đang tắt.” Không tự bật lại theo trạng thái của buổi trước. |
| Chưa hiểu `paused_reason` mới | “Tự quan sát đang tạm ngừng.” Giữ nguyên trạng thái được máy chủ xác nhận, không coi là sẵn sàng. |

**Trần giờ:** “giờ này” là 60 phút trượt, không hứa mở lại đúng đầu giờ. Bật/tắt hoặc đổi hồ sơ không đặt lại tiền/số lần. Chỉ hết quỹ quan sát không đồng nghĩa nghe/nhìn hay cả cuộc trò chuyện đã dừng. Khi đang tắt, nhãn chính vẫn là tắt; nếu đồng thời hết quỹ có thể hiện lời giải thích riêng. Khi máy chủ trả `paused_reason=null` cũng phải kiểm điều kiện trang trước khi báo sẵn sàng.

**Chạm trần số lần:** câu chữ chuẩn bị là “Tự quan sát đã chạm giới hạn số lần trong 60 phút gần nhất. Đã tạm ngừng nhắc tự động.” Tuy nhiên mục 4.14 **chưa có mã riêng** cho trần số lần xem/nói/khung; chỉ có `null` và `budget`. Không đặt thêm giá trị `paused_reason`, không suy chạm trần từ im lặng, không dùng `budget` thay cho trần số lần. Cần brain/frontend chốt tín hiệu trước khi hiện thông báo này. Không tự gắn giờ đếm ngược khi máy chủ chưa cung cấp.

## 9. Nhớ qua các buổi (T5.14)

Theo [đặc tả nhớ](memory.md) và **nháp contract v2 `9774b5f`, websocket.md mục 4.15**, đang chờ brain chốt. Dùng `memory_request` / `memory_result`, không dùng các message `memory_save`, `memory_state` của nháp cũ. Các ngưỡng giữ dữ liệu 30 ngày vẫn thuộc đề xuất chờ chủ dự án duyệt; cổng tính năng mặc định tắt. Nội dung dưới đây là câu chữ cho triển khai theo contract, không thông báo đã bật cho chủ dự án.

### 9.1 Nút và trạng thái

| Điều kiện / `op` | Chữ hiển thị và hành động |
|---|---|
| `welcome.memory.available=false` | Ẩn mục Ghi nhớ. Không cho nút bật riêng hồ sơ vượt cổng cấu hình. |
| Chọn kho để xem | “Ghi nhớ” — “Hồ sơ: {tên}”. Xem kho khác không đổi hồ sơ trò chuyện. |
| `set_enabled` | “Ghi nhớ cho hồ sơ {tên}”. Gợi ý: “Chỉ áp dụng cho hồ sơ này. Bạn xem và xác nhận trước khi lưu.” |
| `set_enabled ok=true`, `enabled=true/false` | “Đã bật ghi nhớ cho hồ sơ {tên}.” / “Ghi nhớ đang tắt cho hồ sơ này.” Tắt không xóa ghi chú đã lưu. |
| `list` đang chờ / thành công nhưng `items=[]` | “Đang tải ghi chú…” / “Chưa có ghi chú cho hồ sơ này.” Lỗi tải không được hiển thị như danh sách rỗng. |
| Danh sách `list ok` | “{tiêu đề}” — “Đã lưu: {ngày giờ}” — “Hết hạn: {ngày giờ}”. Dùng `saved_at`/`expires_at`, hiển thị giờ địa phương, không tính lại hạn từ lúc mở xem. |
| `get` | Nút **Xem / sửa**; nhãn “Bản đã lưu”. Khi sửa: **“Chưa lưu thay đổi”**. Xem/sửa chỉ tạo nháp trong RAM, không ghi đè bản đã lưu. |
| `draft_new` | Nút **Viết ghi chú**; nhãn **“Chưa lưu”**. Gợi ý: “Bạn có thể viết ghi chú trong máy, không cần gọi model.” |
| `summarize`, `speak=false` từ nút trang | Nút **Tóm tắt buổi**; đang chờ: “Đang tạo bản nháp tóm tắt…” Trước khi gửi: “Tạo nháp dùng phần hội thoại cần thiết của buổi và hồ sơ hiện tại, gửi tới model và có tính phí. Chưa lưu cho buổi sau.” Không tự đọc nháp từ thao tác này. |
| `summarize ok=true` | Tiêu đề **Nháp tóm tắt**; nhãn **“Chưa lưu”**. Gợi ý: “Kiểm tra và sửa trước khi lưu cho buổi sau.” |
| `can_save=false` | “Ghi nhớ đang tắt cho hồ sơ này.” / “Bật ghi nhớ cho hồ sơ {tên} để lưu bản nháp.” Không khóa xem nháp hoặc tự bật tính năng. |
| `scope.kind=tail_only` | “Bản nháp chỉ dựa trên phần cuối buổi, có thể thiếu việc trước đó.” Hiện phạm vi thật `{từ giờ}–{đến giờ}`; không gọi là tóm tắt đầy đủ. |
| `save` | Nút **Lưu cho buổi sau**. Gợi ý: “Lưu ghi chú này cho hồ sơ {tên}.” Bấm là xác nhận lưu; chỉ gửi khi người dùng bấm, có `confirmed=true`. Chưa nhận kết quả: “Đang lưu…” |
| `save ok=true` | **“Đã lưu ghi chú cho hồ sơ {tên}.”** Không báo lưu trước khi có xác nhận; sửa rồi lưu cập nhật bản đang sửa, không giả thành bản mới. |
| `discard` | Nháp mới: **Bỏ bản nháp**. Bản đang sửa: **Bỏ thay đổi**. Hỏi: “Bỏ phần chưa lưu? Ghi chú đã lưu vẫn được giữ.” Nút xác nhận **Bỏ phần chưa lưu** / **Tiếp tục sửa**; thành công: “Đã bỏ phần chưa lưu.” |
| `delete_preview` một bản | Nút **Xóa ghi chú**; hỏi “Xóa ghi chú ‘{tiêu đề}’ của hồ sơ {tên}?” Nút **Xóa ghi chú** / **Giữ lại**. Tiêu đề và hồ sơ phải đúng kết quả xem trước. |
| `delete_preview`, `summary_id=null` | Nút **Xóa tất cả ghi chú của hồ sơ**; hỏi “Xóa {n} ghi chú của hồ sơ {tên}? Các hồ sơ khác được giữ nguyên.” Nút **Xóa {n} ghi chú** / **Giữ lại**. `{n}` lấy từ `count` máy chủ, không từ số hàng đang hiện. |
| `delete` đang chờ / `ok=true` | “Đang xóa…” / **“Đã xóa ghi chú.”** hoặc **“Đã xóa {n} ghi chú của hồ sơ {tên}.”** Chỉ dùng `deleted_count` thật; không nhận đã xóa mọi hồ sơ. |
| Hướng dẫn thời hạn | “Ghi chú được giữ 30 ngày từ lần lưu hoặc sửa rồi lưu gần nhất. Mở xem không gia hạn.” Hiện hạn thật bằng `expires_at`; không hứa giữ vĩnh viễn. |
| Đã xác nhận bản hết hạn | “Ghi chú đã hết hạn 30 ngày và không còn được dùng.” Không suy tất cả đã hết hạn chỉ từ danh sách rỗng hoặc `not_found`. |

Các nhãn nội dung: `title` → **Tiêu đề**; `goal` → **Mục tiêu**; `done` → **Việc đã ghi nhận**; `pending` → **Việc còn dở**; `next_step` → **Bước tiếp theo**; `uncertain` → **Điều chưa chắc**. Nguồn `user_said` → **Bạn cho biết**, `assistant_said` → **Trợ lý đã nói**, `user_confirmed` → **Bạn đã xác nhận**. Không biến lời trợ lý gợi ý thành việc người dùng đã làm.

### 9.2 Mã lỗi và cách tiếp tục

Dùng mã `code` của `memory_result ok=false`. Với `save` lỗi, giữ dòng **“Chưa lưu được ghi chú buổi này.”**; với `delete` lỗi, giữ **“Chưa xóa xong.”**, rồi nêu lý do phù hợp. Mọi trường hợp khác hiện `message` an toàn của brain bằng văn bản thuần theo contract; bảng dưới là câu dự phòng khi không có lời giải thích dùng được. Không hiện mã kỹ thuật hay lỗi thô cho người dùng.

| `code` | Câu dự phòng và hành động |
|---|---|
| `disabled` | “Ghi nhớ đang tắt cho hồ sơ này.” Bật bằng nút nếu tính năng được phép dùng, không tự bật thay người dùng. |
| `invalid` | “Thông tin ghi chú chưa hợp lệ. Kiểm tra nội dung rồi thử lại.” Không nhận đã lưu. |
| `too_long` | “Ghi chú quá dài. Rút gọn trước khi lưu.” Chỉ rõ giới hạn trường thật: tiêu đề 80 ký tự, bước tiếp theo 160, toàn nội dung 1.500; không cắt âm thầm. |
| `conflict` | “Ghi chú hoặc lựa chọn ghi nhớ đã thay đổi. Tải lại và kiểm tra trước khi lưu hoặc xóa.” Không tự gửi lại xác nhận cũ. |
| `not_found` | “Không còn tìm thấy ghi chú hoặc bản nháp này. Tải lại danh sách để kiểm tra.” Không đoán nguyên nhân đã xóa hay hết hạn. |
| `budget` | “Chưa tạo được tóm tắt vì ngân sách còn lại không đủ.” Không nói quản lý ghi chú cục bộ cũng tốn API; có thể chọn Viết ghi chú nếu sẵn sàng. |
| `stopped` | “Phiên đã dừng. Bấm Bắt đầu trước khi tạo tóm tắt.” Không tự bật phiên hoặc gọi model sau dừng. |
| `io` | “Chưa hoàn tất thao tác với ghi chú trong máy. Thử lại sau.” Không khẳng định đã lưu/xóa một phần hay toàn bộ. |
| `busy` | “Đang xử lý yêu cầu trước. Vui lòng chờ.” Không tự gửi lặp yêu cầu. |
| Mã chưa biết / `notice bad_packet` | “Chưa thực hiện được yêu cầu ghi nhớ. Kiểm tra kết nối rồi thử lại.” Không dùng như bằng chứng ghi chú đã mất. |

**Quy tắc hiển thị:** sau Dừng phiên vẫn có thể xem/sửa/lưu nháp đã có và xóa bằng thao tác cục bộ; không tạo tóm tắt LLM/TTS mới. Lưu/xóa chỉ theo kết quả đúng yêu cầu, hồ sơ và phiên bản; phản hồi cũ không được ghi đè hồ sơ đang xem. Khi xóa, hiện đúng dữ liệu `delete_preview` rồi dùng `confirm_token` do brain cấp, không tự dựng số lượng hoặc token. Hủy hộp thoại không gửi `delete`. Các mã/ID/epoch/revision/token chỉ là dữ liệu triển khai, không xuất hiện trong luồng người dùng.

**Riêng tư:** “Ghi chú lưu trong máy, tách theo hồ sơ; không lưu ảnh màn hình hay âm thanh. Xem, sửa, lưu và xóa không gọi model. Đóng trang/app có thể làm mất bản nháp chưa lưu.” Chỉ nhắc lại khi đọc được bản hợp lệ, chưa hết hạn; không tự gửi kho hồ sơ khác lên model. Không ghi nội dung nháp/ghi chú vào log lỗi, không render HTML từ ghi chú hay `message`.
