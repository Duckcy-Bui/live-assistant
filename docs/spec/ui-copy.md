# Câu chữ tiếng Việt cho giao diện

Bản nội dung hiển thị, cập nhật T5.95 ngày 23/10/2026. Các mục 8–18 đối chiếu quyết định và mã giao thức; không thay contract hoặc chứng minh tính năng đã nghiệm thu. Các chỗ trong `{ngoặc}` là giá trị thật do ứng dụng điền; không hiển thị nguyên dấu ngoặc cho người dùng. Thiết kế đã duyệt chưa chứng minh giao diện đã chạy đúng.

## 1. Màn hình ban đầu

| Vị trí | Nội dung |
|---|---|
| Tên ứng dụng | Live Assistant |
| Mô tả | Trợ lý giọng nói tiếng Việt, cùng bạn xem cửa sổ đang chia sẻ. |
| Hướng dẫn | Chọn hồ sơ việc, chia sẻ cửa sổ nếu cần, rồi bấm “Bắt đầu”. |
| Phạm vi | Trợ lý chỉ xem và hướng dẫn. Bạn tự bấm và nhập nội dung. |
| Giới hạn quan sát | Trợ lý chỉ thấy hình được gửi từ cửa sổ hoặc màn hình bạn chia sẻ, không thấy mọi thứ trên máy. |
| Riêng tư — bản thật | Giọng nói được nhận dạng trong máy. Chữ từ lời nói, phần hội thoại cần thiết và hình bạn chia sẻ được gửi tới {nhà cung cấp xử lý}. {Thông tin giọng đọc theo chuỗi đang dùng} Mặc định không lưu hình màn hình trên máy. |
| Chia sẻ an toàn | Nên chọn một cửa sổ và đóng nội dung riêng tư trước khi chia sẻ. |
| Dữ liệu đã gửi | Tạm dừng ngăn gửi dữ liệu mới. Dữ liệu đã gửi trước đó không thể thu hồi. |
| Chưa được phép gửi | Chưa bật gửi dữ liệu ra ngoài. Cần hoàn tất phần cho phép trước khi trò chuyện. |

**Thông tin giọng đọc — bổ sung theo yêu cầu frontend/lead 13:49, sửa code sau G2:** `{Thông tin giọng đọc theo chuỗi đang dùng}` là đoạn câu chọn theo bảng dưới, không phải tên khóa giao thức mới. Máy chủ xét **toàn bộ chuỗi `[[tts.chain]]` thực sự áp dụng**, không chỉ engine đầu tiên. Việc engine chính là VieNeu không có nghĩa nguồn dự phòng cũng ở trong máy.

| Điều kiện | Câu/giá trị chốt |
|---|---|
| Bản thật, chuỗi có dịch vụ đọc của shop | Khi dùng giọng trong máy, chữ câu trả lời không gửi ra ngoài để tạo giọng. Khi cần dịch vụ đọc dự phòng của shop, chữ câu trả lời được gửi tới {dịch vụ đọc dự phòng}. |
| Tên điền cho `{dịch vụ đọc dự phòng}` | ShopAIKey ({model}) |
| Ví dụ với chuỗi VieNeu → openai coral → Piper | ShopAIKey (gpt-4o-mini-tts) |
| Bản thật, chuỗi chỉ có VieNeu và/hoặc Piper trong máy, không có engine shop | Giọng đọc chỉ chạy trong máy; chữ câu trả lời không gửi ra ngoài để tạo giọng. |
| Chế độ giả `--fake`, giữ giá trị mô tả nơi nhận chữ để đọc | không gửi ra ngoài (chế độ giả) |

Với chuỗi có shop, lấy **dịch vụ shop đầu tiên trong chuỗi đang áp dụng**, cùng model của chính mục đó do máy chủ xác nhận; không lấy model VieNeu ở đầu chuỗi hoặc tên engine `openai` thay tên model. Cụm **ShopAIKey ({model})** chỉ nói nơi có thể nhận chữ để đọc khi được gọi, không xác nhận nguồn đó đã được dùng ở lượt vừa rồi. Việc đã gửi chữ ở từng lượt xem dấu/bảng tiền hiện có; giọng trong máy thắng sau đó không thu hồi được chữ đã gửi.

Với chuỗi chỉ chạy trong máy, thay **toàn bộ đoạn thông tin giọng đọc** bằng câu tương ứng trong bảng, bỏ câu “Khi cần dịch vụ đọc dự phòng của shop…” và phần điền tên shop. Phần trước vẫn nói rõ chữ/hình có thể gửi cho model trả lời; chỉ riêng tạo giọng là ở trong máy, không gọi toàn app là ngoại tuyến.

`--fake` là nhánh riêng, giữ nguyên giá trị **“không gửi ra ngoài (chế độ giả)”**. Khi hiển thị thành câu riêng cho bản giả có thể viết **“Không gửi ra ngoài (chế độ giả).”** Không ghép giá trị này vào sau câu “chữ câu trả lời được gửi tới…” hoặc dùng nó cho bản thật chỉ vì chưa nhận ra engine `vieneu_local`. Bản thật mà chưa rõ chuỗi không được tự gán là giả hoặc chỉ chạy trong máy.

Chỉ nêu nơi nhận có thể được gọi trong cấu hình thật đang áp dụng và đã được duyệt; không điền tên nhà cung cấp dự phòng như thể đã có quyền gửi tới đó. Lời nhắc này phải xuất hiện trước lần đầu gửi dữ liệu; việc xác nhận vẫn theo thiết kế được chủ dự án duyệt. Bổ sung này chỉ chốt câu chữ, chưa xác nhận wiring đã sửa hoặc đã thử giao diện; giữ lệnh máy yên trong G2.

## 2. Nút, nhãn và lời gợi ý

| Chức năng | Chữ hiển thị | Lời giải thích ngắn |
|---|---|---|
| Chọn việc | Hồ sơ việc | Chọn cách trợ lý hỗ trợ bạn. |
| Bốn lựa chọn | Code / Nghiên cứu NestWidget / Viết tài liệu / Chung | Đổi hồ sơ để tập trung vào việc đang làm. |
| Chọn nguồn hình | Chia sẻ cửa sổ | Bạn chọn cửa sổ hoặc màn hình trong hộp thoại của Firefox. |
| Đổi nguồn hình | Chọn lại cửa sổ | Chọn nội dung khác để chia sẻ. |
| Mở phiên | Bắt đầu | Bật nghe liên tục; hình chỉ được dùng khi bạn đã chia sẻ và cho phép. |
| Chốt câu hỏi đang chờ theo L-17 | Gửi ngay | Gửi câu hỏi đang chờ. Có thể bấm vào chỗ trống trên trang rồi nhấn Enter/Space, hoặc nói “xong”/“hết” ở cuối câu. |
| Kết thúc phiên | Dừng phiên | Dừng nghe, nhìn và lời đang phát; chặn cuộc gọi mới. Tiền đã phát sinh vẫn được tính. Chia sẻ cửa sổ lại nếu cần nhìn, rồi bấm Bắt đầu. |
| Ngắt micro | Tạm dừng nghe | Không nhận lời nói mới. Bấm “Tiếp tục nghe” để bật lại. |
| Bật lại micro | Tiếp tục nghe | Trợ lý có thể nghe bạn trở lại. |
| Ngắt nhìn | Tạm dừng nhìn | Ngừng lấy và gửi hình mới. |
| Bật lại nhìn | Tiếp tục nhìn | Dùng hình mới từ cửa sổ đang chia sẻ. |
| Hủy lời đang phát | Hủy câu trả lời | Dừng lời cũ và hủy lượt đang chạy; giữ phiên để bạn hỏi câu mới. Phím Esc có cùng tác dụng. |
| Khu vực lời nói | Bạn nói | Lời nhận dạng có thể sai; hãy kiểm tra khi có tên hoặc số quan trọng. |
| Khu vực trả lời | Trợ lý trả lời |  |
| Cài đặt | Cài đặt | Giọng đọc, giữ máy thức và lệnh nói. |

## 3. Trạng thái luôn nhìn thấy được

Hiển thị riêng nghe, nhìn, xử lý và kết nối: tạm dừng nhìn không đồng nghĩa tạm dừng nghe. Dùng cả chữ hoặc biểu tượng có nhãn, không chỉ đổi màu.

| Tình huống | Nội dung |
|---|---|
| Chưa bắt đầu | Chưa bắt đầu |
| Micro đang nhận | Đang nghe |
| Micro dừng | Đã tạm dừng nghe |
| Đang nhận dạng | Đang nhận lời nói… |
| Đang trong cửa sổ chờ theo cấu hình (3 giây trong lượt Q12 trên PC) | Đang chờ bạn nói tiếp — còn {số giây} giây. |
| Có bản soạn nền, chưa chốt lượt | Đang chuẩn bị câu trả lời, chưa phát. Bạn vẫn có thể nói tiếp. |
| Đã gửi ngay/chốt hết thời gian chờ | Đã gửi câu hỏi. |
| Đã đạt giới hạn soạn nền L-22 | Vẫn đang nghe. Câu trả lời sẽ được chuẩn bị khi bạn gửi. |
| Đang chờ câu trả lời | Đang chuẩn bị câu trả lời… |
| Lượt đã chọn Sonnet theo L-11, khi chính sách cho phép | Đang nghĩ kỹ… |
| Lượt nghĩ kỹ trong chính sách tạm L-36 | Đang xử lý bằng model nhanh (Haiku). Sonnet đang tạm ngừng. |
| Haiku dự phòng đã tạo câu trả lời cho lượt nghĩ kỹ | Lượt này dùng model nhanh dự phòng. |
| Đang phát giọng, nói chen sẵn sàng và đã chọn tai nghe | Đang trả lời — bạn có thể nói chen. |
| Đang phát giọng, dùng loa hoặc nói chen chưa sẵn sàng | Đang trả lời… |
| Có nguồn hình và đang lấy hình | Đang nhìn: {tên cửa sổ} |
| Không có nguồn hình | Chưa chia sẻ cửa sổ |
| Đã tạm dừng nhìn | Đã tạm dừng nhìn |
| Chưa có hình mới | Chưa có hình mới. Trợ lý chưa thể xác nhận nội dung hiện tại. |
| Không thấy con trỏ | Chưa thấy con trỏ trong hình được chia sẻ. Bạn có thể nói tên mục cần xem. |
| Đã đổi hồ sơ | Đã chuyển sang hồ sơ {tên hồ sơ}. |
| Đã hủy lượt trả lời | Đã hủy câu trả lời |
| Đã dừng phiên | Đã dừng phiên. Bấm Bắt đầu để mở lại. |
| Đang nối lại | Mất kết nối. Phiên vẫn bật, đang tự kết nối lại… |
| Nối lại thành công | Đã kết nối lại. |

Không dùng “Đang nhìn” nếu chỉ còn ảnh cũ hoặc nguồn đã dừng. Theo L-34, nối lại giữ lựa chọn nghe/nhìn trước đó; chỉ báo nguồn đã sẵn sàng khi trang thực sự nhận lại nguồn. Nguồn đã mất quyền cần người dùng chọn lại. Khi người dùng chủ động tạm dừng micro, không tự bật hoặc bảo nói “tiếp tục nghe” qua micro đang tắt.

Chỉ hiển thị “bạn có thể nói chen” khi chức năng nói chen đã hoạt động và được kiểm thử. Ở giai đoạn 2, dùng “Đang trả lời…” nếu chức năng này chưa sẵn sàng. Tương tự, chỉ hiện lựa chọn đổi hồ sơ, ghi nhớ và dịch vụ dự phòng khi chức năng tương ứng đã có.

Theo **L-10**, “dừng”, “thôi”, “dừng lại”, “im đi” khi trợ lý đang nói chỉ hủy câu trả lời; không tắt micro hoặc kết thúc phiên. **Chỉ dùng lời nói để ngắt khi đã đánh dấu “Tôi đang dùng tai nghe” và chức năng nói chen đang hoạt động. Dùng loa thì bấm Hủy câu trả lời hoặc Esc**: micro không nhận lời trong lúc trợ lý nói. “Dừng phiên”, “kết thúc phiên” mới dừng toàn bộ phiên khi micro đang nghe. Sau khi hủy, không phát thêm câu xác nhận thành tiếng; sau khi dừng phiên, chỉ hiển thị xác nhận, không gọi TTS mới. Không gắn nhãn “Dừng” chung cho hai nút khác tác dụng.

**Gợi ý khi dùng loa:** “Chờ trợ lý nói xong một nhịp rồi hỏi tiếp.” Micro còn nghỉ khoảng **0,3 giây** sau lời trợ lý để tránh tiếng vọng; đừng báo đã nghe câu mới trong khoảng này. Đây là giới hạn nghe, không phải thao tác tạm dừng của người dùng.

**L-43 đã mở API bằng key riêng, chỉ theo GO/trần từng lần của la-lead, mỗi lúc một lần chạy trả tiền; Sonnet vẫn tạm tắt theo L-36.** Khi xác nhận lệnh nghĩ kỹ cho lượt tiếp theo trong chính sách tạm, dùng “Câu hỏi tiếp theo vẫn dùng Haiku. Sonnet đang tạm ngừng.” Hiển thị model nhanh cho lượt nghĩ kỹ theo cấu hình tạm; không nhận đây là Sonnet hay lời đáp Sonnet dự phòng đã đạt. Chỉ la-lead cấp GO cho từng lần chạy thật. “Đang nghĩ kỹ…” chỉ dùng khi chính sách cho phép và thực sự đã chọn Sonnet theo L-11, không phải xác nhận đã có kết quả. Nếu Haiku dự phòng tạo lời đáp, phải cập nhật đúng; không giữ cách diễn đạt khiến người dùng tưởng Sonnet đã trả lời. Không đọc trạng thái chờ để lấy mốc độ trễ nghe được tiếng. Theo L-13, trả lời tiếp về cùng cửa sổ vẫn có thể dùng khung còn hợp lệ trong RAM dù trang không gửi lại byte ảnh; chỉ báo thiếu hình mới khi thực sự không còn ảnh hiện tại hợp lệ.

Theo **L-17/L-22**, cửa sổ chờ ban đầu là 5 giây. **L-67/Q12 cho thử PC/web chờ im lặng 3 giây** khi máy chủ được cấu hình `end_of_turn_silence_ms=3000`; ngoài lượt thử dùng cấu hình đang được duyệt. Android giữ nguyên trong lần thay đổi này. Hiển thị số còn lại theo đồng hồ thực; người dùng nói tiếp thì đặt lại đếm ngược và bỏ bản soạn cũ. STT tạm ở 450 ms; chỉ mở soạn LLM/TTS khi ngừng ≥700 ms và chữ đổi. Chỉ hiện trạng thái chuẩn bị, không đọc hoặc hiện nội dung câu trả lời đang đệm trước `turn_final_ms`. Mỗi lượt tối đa bốn bản soạn nền/40đ (L-27), mỗi bản hai attempt, mỗi phiên hai request LLM đồng thời. Đạt giới hạn soạn nền không có nghĩa micro đã dừng; vẫn nghe và chốt theo cửa sổ của lượt thử/cấu hình hoặc gửi ngay.

Khi đang đếm ngược, bấm **Gửi ngay**; hoặc bấm vào chỗ trống trên trang rồi nhấn **Enter/Space**. Phím gửi ngay chỉ bắt ở nền trang có lượt chờ: chọn nút bằng Tab thì phím thao tác nút đó, ô chọn/tiêu đề mục/hộp thoại vẫn giữ phím riêng. Trong ô nhập, Space là dấu cách, Enter gửi câu gõ; không chặn nhập tiếng Việt. Tooltip Gửi ngay dùng nguyên văn ở mục 2; không gọi “vùng điều khiển” khiến người dùng nhầm đứng trên nút cũng gửi. “Xong”/“hết” phải là dấu kết thúc có chủ ý, không phải từ trong “chưa xong”, “đọc từ hết”. Bỏ dấu gửi ngay khỏi nội dung câu hỏi; không dùng chúng làm lệnh dừng phiên. Các trạng thái chờ chỉ hiển thị, không gọi TTS để đọc đếm ngược.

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
| Đạt 100% trần | Đã hết ngân sách API phát triển hôm nay: 20.000đ. Phiên vẫn bật, đã ngừng gọi API trả tiền. |
| Khi la-lead tạm dừng API thật | Đang tạm ngừng gọi API thật theo điều phối. Chỉ thử bằng dữ liệu giả tới khi được mở lại. |
| Không đủ tiền cho lần gọi mới | Ngân sách còn lại chưa đủ cho lần gọi tiếp theo. Phiên vẫn bật, chưa thể trả lời. |
| Chưa biết tổng chi phí team | Chưa xác nhận được ngân sách còn lại của cả team. Phiên vẫn bật, tạm ngừng gọi API trả tiền. |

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
| VieNeu đang phát lời trong máy | Đang dùng giọng VieNeu trong máy: {tên giọng}. |
| Giọng trong máy chưa sẵn sàng, đã mở yêu cầu đọc dự phòng của shop | Giọng trong máy chưa sẵn sàng. Đã gửi chữ câu trả lời sang dịch vụ đọc dự phòng của shop. |
| Shop đã thắng và đang phát | Đang dùng giọng đọc dự phòng của shop. Chất giọng có thể khác. |
| Piper đang phát lời | Đang dùng giọng Piper trong máy. Chất giọng có thể khác. |
| Không đọc thành tiếng được | Chưa phát được giọng đọc. Bạn vẫn có thể đọc câu trả lời bên dưới. |
| Mất ghi nhớ | Chưa đọc được ghi chú buổi trước. Bạn có thể nhắc lại việc đang dở. |
| Nhờ bấm/gõ hộ | Tôi có thể chỉ từng bước. Bạn tự bấm và nhập nội dung nhé. |

Không đưa key, địa chỉ xác thực, nội dung màn hình hay lỗi máy chủ thô vào thông báo lỗi. Không hứa thử lại miễn phí hoặc tự gọi lại vô hạn. Chỉ nói “Đã lưu ghi chú” sau khi lưu thành công; nếu chưa lưu, dùng “Chưa lưu được ghi chú buổi này”.

Theo **L-37**, chuỗi mới **VieNeu trong máy → gpt-4o-mini-tts của shop → Piper trong máy**, mặc định VieNeu **Ngọc Huyền**. T4.40 đã gộp; chỉ hiện trạng thái đúng với engine thực tế. Khi VieNeu chưa có audio sau 1,0 giây, tầng shop có thể được mở; đây không phải cam kết toàn lượt ra tiếng trong 1 giây. Nếu request shop đã mở thì chữ đã gửi ra ngoài, kể cả VieNeu thắng sau đó. Thông báo đã dùng giọng shop chỉ hiện khi shop thực sự được phát; báo gửi chữ riêng ngay khi có bằng chứng request đã mở. Không tự coi thông báo dự phòng là bằng chứng độ trễ đạt. Quyền gọi shop vẫn theo GO/trần từng lần của la-lead (L-43), không vì lỗi giọng trong máy mà tự cho phép thêm lần gọi.

## 6. Câu lệnh nói gợi ý (gửi ngay ở GĐ2, các lệnh khác theo tính năng đã có)

- “Tạm dừng nhìn.” / “Tiếp tục nhìn.”
- “Tạm dừng nghe.” Khi đã dừng, bật lại bằng nút hoặc phím tắt.
- “Chuyển sang chế độ code.”
- “Chuyển sang chế độ nghiên cứu NestWidget.”
- “Chuyển sang chế độ viết tài liệu.” / “Chuyển sang chế độ chung.”
- “Nghĩ kỹ đi.”
- “Lỗi này nói gì, xong.” / “Chỉ bước tiếp theo, hết.” để gửi câu hỏi ngay.
- “Nói lại.”
- “Dừng.” / “Thôi.” khi trợ lý đang nói **(chỉ khi dùng tai nghe và nói chen đang hoạt động)**: chỉ hủy câu trả lời. Dùng loa thì bấm **Hủy câu trả lời** hoặc **Esc**.
- “Dừng phiên.” / “Kết thúc phiên.” Bật lại bằng nút Bắt đầu.
- “Lần trước mình dừng ở đâu?”
- “Tóm tắt buổi.”

Biến thể tự nhiên, hành vi và các câu dễ nhận nhầm nằm ở `docs/spec/voice-commands.md`. Khi dùng loa, nhắc **“Chờ trợ lý nói xong một nhịp rồi hỏi tiếp.”** Không khuyên nói lệnh khi micro đang tạm dừng hoặc đang nghỉ để tránh tiếng vọng.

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
| `enabled=true`, `paused_reason="rate_limit"` | **“Tự quan sát đã chạm giới hạn số lần trong 60 phút gần nhất. Đã tạm ngừng nhắc tự động.”** Không coi đây là hết ngân sách chung hay dừng phiên. |
| `retry_at_ms` hợp lệ, đã căn giờ bằng ping | **“Có thể kiểm tra lại sau {giờ địa phương}.”** Chỉ hiện mốc máy chủ gửi, không tự hẹn thêm 60 phút. |
| Đổi hồ sơ / phiên mới / nối lại, máy chủ xác nhận `enabled=false` | “Tự quan sát đang tắt.” Không tự bật lại theo trạng thái của buổi trước. |
| Chưa hiểu `paused_reason` mới | “Tự quan sát đang tạm ngừng.” Giữ nguyên trạng thái được máy chủ xác nhận, không coi là sẵn sàng. |

**Trần giờ:** “giờ này” là 60 phút trượt, không hứa mở lại đúng đầu giờ. Bật/tắt hoặc đổi hồ sơ không đặt lại tiền/số lần. Chỉ hết quỹ quan sát không đồng nghĩa nghe/nhìn hay cả cuộc trò chuyện đã dừng. Khi đang tắt, nhãn chính vẫn là tắt; nếu đồng thời hết quỹ có thể hiện lời giải thích riêng. Khi máy chủ trả `paused_reason=null` cũng phải kiểm điều kiện trang trước khi báo sẵn sàng.

**Thứ tự trạng thái chính:** cổng không khả dụng → ẩn; `enabled=false` → tắt. Khi đã bật: phiên dừng → tạm dừng nghe → tạm dừng nhìn → nguồn không hợp lệ → trang ẩn → lý do chặn `budget`/`rate_limit`/lý do chưa biết → đang trò chuyện → đủ điều kiện. “Đang cập nhật” là thông báo thao tác riêng, không tự đổi nhãn bật/tắt đã xác nhận. Lý do ngân sách/giới hạn vẫn có thể hiện ở dòng phụ nếu đang tạm dừng nguồn.

**Tín hiệu trần giờ đã chốt trong 4.14:** `paused_reason` gồm `null`, `budget`, `rate_limit`; không suy từ im lặng và không dùng hết tiền thay chạm trần số lần. `retry_at_ms` là mốc giờ máy chủ; trang căn theo offset ping rồi hiển thị giờ địa phương. `null`, thiếu mốc hoặc chưa căn được giờ thì bỏ dòng hẹn, chỉ giữ lý do tạm ngừng. Qua mốc đó chưa bảo đảm sẽ lên tiếng: vẫn chờ trạng thái máy chủ và đủ điều kiện quan sát/ngân sách. Không tự bật lại tính năng đang tắt.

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

## 10. Bảng tiền từng lượt (T5.19, L-35)

Đây là yêu cầu mới theo [L-35](../decisions.md), đang triển khai ở T5.15/T5.16; câu chữ không phải bằng chứng bảng đã chạy. Bảng có tên **Chi phí từng lượt**, mới nhất ở trên. Sau `assistant_done`, thêm đúng một dòng cho lượt; tin `cost.last` đến sau hoặc cập nhật thì sửa đúng dòng, không cộng lặp. Chưa có `last` thật hiển thị **Đang cập nhật**, không tự điền 0 hay dùng tiền lượt trước.

| Cột | Nhãn và cách đọc |
|---|---|
| Lượt | **Lượt** — số lượt của phiên. |
| Model đã dùng | **Model thực tế** — model trả lời và các model dự phòng thực sự đã được gọi; không ghi Sonnet đã trả lời nếu Haiku thắng. |
| Số token | **Token vào / ra** — lượng chữ quy đổi để tính tiền. Số chưa biết hiện “Chưa rõ”; số suy ra phải có nhãn ước tính. |
| Tiền model | **Tiền trả lời (đ)** — gồm các lần gọi chính, dự phòng và bản soạn đã hủy của lượt. |
| Tiền giọng đọc | **Tiền đọc theo giọng (đ)** — tách theo engine thật; VieNeu/Piper hiện **“VieNeu: 0đ”** / **“Piper: 0đ”** khi đã dùng. Model và shop dự phòng vẫn có thể tính tiền; không suy cả lượt miễn phí. Giọng chưa có tên thì chỉ hiện tên engine đã xác nhận. |
| Phần hủy | **Trong đó đã hủy (đ)** — phần tiền của bản soạn/yêu cầu đã hủy, đã nằm trong tiền trả lời/tiền đọc. **Không cộng khoản này lần hai** vào tổng. |
| Credit của lượt | **Tổng credit ($)** — `{credit}` credit. Chữ `$` là ký hiệu credit shop, không tự đổi theo tỷ giá USD. |
| Tiền của lượt | **Tổng (đ)** — `{số tiền}đ`, gồm LLM và TTS của tất cả request thuộc lượt, mỗi request tính một lần. |
| Mức xác nhận | **Trạng thái chi phí** — câu chữ theo bảng dưới. |

| Trạng thái dữ liệu | Nhãn |
|---|---|
| Có khoản `estimated` | **Ước tính** — tiền chưa đối chiếu shop. |
| Có khoản `unknown` | **Ước tính — còn khoản chưa xác định**. Không ghi 0đ hoặc bỏ phần đang giữ chỗ. |
| Đang chờ dữ liệu của lượt | **Đang cập nhật**. Tổng chưa đủ thì không trình bày như số cuối. |
| Usage đã đầy đủ nhưng chưa đối soát shop | **Đã có số liệu sử dụng — chưa đối soát shop**. `final` không tự có nghĩa đã khớp hóa đơn. |
| Có đối soát thật bằng `shop_usage` | **Đã đối soát shop: {khoảng thời gian} — lệch {tỷ lệ}%**. Chỉ gắn cho phạm vi đã đo; không coi mọi dòng là hóa đơn riêng từng request. |

Dùng `cost.credit_to_vnd` thực tế: hiện **1 credit = 3.250đ**, credit = tiền đồng / hệ số. Tính từ số gốc trước làm tròn; nhãn ước tính đi cùng cả credit và đồng. Thiếu hệ số thì **“Chưa quy đổi được credit”**, không tự dùng tỷ giá khác.

| Dòng cộng dồn / nút | Chữ hiển thị |
|---|---|
| Tổng phiên | **Phiên này: {credit} credit · {số tiền}đ** |
| Tổng ngày | **Hôm nay: {credit} credit · {số tiền}đ / {trần ngày}đ** |
| Tốc độ chi phí từ `hour_rate` có dữ liệu | **Mức dùng quy đổi: {credit} credit/giờ · {số tiền}đ/giờ**. Đây là tốc độ quy đổi, không phải tiền chắc chắn sẽ dùng hoặc đủ bằng chứng nghiệm thu 60 phút. |
| Chưa có số theo giờ | **Mức dùng mỗi giờ: chưa đủ số liệu** |
| Tải bảng trong máy | Nút **Tải CSV**. Gợi ý: “Tải bảng chi phí đang hiển thị về máy, không gửi ra ngoài.” |
| Tải thành công / lỗi | **Đã tải bảng chi phí.** / **Chưa tải được bảng chi phí. Thử lại.** Chỉ báo tải thành công khi đã tạo lượt tải. |
| Chú thích dưới bảng tiền (T4.48) | Mỗi ô trên trang làm tròn riêng; tổng tính từ số chưa làm tròn. |
| Dòng chú thích cuối CSV (T4.48) | `# Mỗi ô trên trang làm tròn riêng; tổng tính từ số chưa làm tròn. Số trong file này là số gốc, chưa làm tròn.` |

Hai câu làm tròn được duyệt nguyên văn theo frontend `a52be6f`. “Số gốc” là số ứng dụng đang có trước khi làm tròn để hiển thị, không có nghĩa đã khớp hóa đơn shop; giữ nhãn ước tính/chưa xác định. Dòng bắt đầu `#` ở cuối CSV là chú thích, không phải một lượt tính tiền. Mỗi dòng giữ hệ số quy đổi đã dùng cho chính dòng đó, không áp hệ số mới vào dòng cũ.

Dòng cộng dồn lấy đúng tổng phiên/ngày của máy chủ; không cộng các bản cập nhật của cùng lượt. Bảng giữ số liệu thiếu/ước tính rõ ràng. CSV có cùng nhãn, số gốc, hệ số quy đổi và trạng thái để so lại; không xuất key/token xác thực, câu hỏi, câu trả lời hay ảnh. Các cột token vào/ra chỉ là số lượng tính tiền, khác token xác thực. Phiên mới sau nối lại phải có nhãn **Phiên mới**; không biến số phiên cũ thành tiền phiên mới hoặc đặt tiền ngày về 0.

## 11. Phiên liên tục, nối lại và giữ máy thức (T5.19, L-34)

Yêu cầu L-34 đang triển khai ở T5.17/T5.18. Chỉ hiển thị trạng thái thành công khi có xác nhận thực, không dùng câu chữ thay bằng chứng chạy dài. Phiên giữ bật khi im lặng, tab ở nền, mạng lỗi ngắn hoặc chạm trần tiền. **Dừng phiên** (hoặc VC-12 khi nhóm lệnh nói được bật) mới là thao tác kết thúc; **Tạm dừng nghe/nhìn** và **Hủy câu trả lời/Esc** vẫn giữ phiên.

| Điều kiện | Chữ hiển thị / hành động |
|---|---|
| Phiên đã bật | **Phiên đang bật — chạy đến khi bạn bấm Dừng phiên.** |
| Tab chạy nền | **Phiên vẫn bật khi bạn chuyển sang cửa sổ khác.** Không suy điều này chỉ từ kết nối WebSocket nếu nguồn đã mất. |
| Mất kết nối | **Mất kết nối. Phiên vẫn bật, đang tự kết nối lại…** Không hiện như đang nghe/nhìn nếu chưa có nguồn hoạt động. |
| Đã nối lại đúng phiên | **Đã kết nối lại. Tiếp tục phiên trước.** Giữ trạng thái nguồn thật và lựa chọn tạm dừng của người dùng. |
| Máy chủ khởi động lại / máy vừa thức dậy | **Đang khôi phục kết nối… Phiên vẫn được yêu cầu bật.** |
| Không còn nối lại được phiên cũ, tạo phiên mới thành công | **Phiên mới — phiên trước không còn để nối lại. Đang tiếp tục với lựa chọn nghe/nhìn trước đó.** Không nói đã khôi phục lịch sử khi máy chủ không còn lịch sử đó. |
| Nguồn chia sẻ đã đóng / mất quyền | **Cửa sổ đã ngừng chia sẻ. Bấm Chọn lại cửa sổ để nhìn tiếp.** Dùng nút **Chia sẻ cửa sổ** nếu chưa có nguồn. Không tự mở hộp thoại hay chọn nguồn hộ. |
| Phiên bật; `keep_awake.active=true`, `mode="suspend"` | **Đang giữ máy thức trong lúc phiên bật.** Gợi ý: **“Ngăn máy tự ngủ do không dùng; màn hình vẫn có thể tự khóa. Bấm Dừng phiên để bỏ chặn.”** |
| Phiên bật; `keep_awake.active=true`, `mode="idle+suspend"` | **Đang giữ máy thức trong lúc phiên bật.** Gợi ý: “Ngăn máy tự ngủ hoặc tự khóa do không dùng. Bấm Dừng phiên để bỏ chặn.” |
| Chặn ngủ chưa thành công / không hỗ trợ | **Chưa giữ được máy thức. Máy vẫn có thể tự ngủ hoặc tự khóa.** Không hiển thị trạng thái thành công; báo người phụ trách kiểm tra. |
| Dừng phiên và đã bỏ chặn | **Đã dừng phiên. Đã bỏ giữ máy thức.** Nếu chưa xác nhận bỏ chặn: **Đã dừng phiên. Đang bỏ giữ máy thức…** |
| Hết trần tiền ngày | **Phiên vẫn bật — đã chạm trần tiền hôm nay, tạm ngừng trả lời.** Gợi ý: “Nghe/nhìn giữ theo lựa chọn hiện tại. Không có cuộc gọi API trả tiền mới. Bạn vẫn có thể tạm dừng hoặc Dừng phiên.” |

**Gợi ý giữ máy thức đã duyệt theo frontend `02d1157`, contract mục 4.16:** dùng đúng `keep_awake.mode` máy chủ xác nhận, chỉ báo đã giữ khi `active=true`. Chế độ `suspend` chỉ chặn tự ngủ, không hứa ngăn tự khóa; không dùng câu của `idle+suspend` cho chế độ này. Đây là duyệt câu chữ theo chế độ đang dùng, không thay quyết định của chủ dự án về việc chặn tự khóa hoặc tự đổi cấu hình.

Hết tiền không tự tăng trần, lách sang provider khác hay gọi TTS xác nhận; chỉ báo chữ. Mất kết nối không tự bật lại nguồn người dùng đã tạm dừng. Nguồn đã bị Firefox thu hồi phải có người bấm chọn lại. Sau Dừng phiên, không tự khôi phục phiên/nguồn hoặc lấy lý do mạng nối lại để gọi model. Theo L-36, dừng/hủy ngừng phát và bỏ kết quả cho người dùng; stream LLM đã gửi có thể còn được đọc nốt ở nền để tính đủ tiền, không phát kết quả muộn hoặc mở request mới. Không ghi “mọi kết nối API đã đóng” khi chỉ mới dừng phát. Các mã sự kiện mới cho nối lại/inhibit do frontend/brain chốt trong contract; đây chỉ quy định chữ và điều kiện hiển thị, không tự đặt mã.

## 12. Nhận giọng nói lỗi và khôi phục (bổ sung T5.19)

Căn cứ T5.18 **`d317755`**, [voice.md mục 13](../contracts/voice.md). Chỉ thông báo bằng chữ; không gọi LLM/TTS để đọc lỗi. Các câu dưới thay câu tạm trong `bridge.STT_NOTICES`; la-voice cập nhật code, la-po chỉ chốt nội dung.

| Mã / dữ liệu thật | Câu chữ chốt |
|---|---|
| `notice code=stt_recovering`, `level=warn` | **Nhận giọng nói gặp lỗi. Đang khôi phục; phiên vẫn bật. Chờ thông báo sẵn sàng rồi nói lại.** |
| `notice code=stt_recovered`, `level=info` | **Nhận giọng nói đã hoạt động lại. Bạn có thể nói lại câu vừa bị bỏ.** |
| `notice code=stt_unavailable`, `level=error` | **Chưa khôi phục được nhận giọng nói. Phiên vẫn bật, đang tự thử lại.** |
| Voice bỏ lượt vì `reason=stt_error`; trang nhận `user_text {final:true, dropped:true, text:""}` | Thông báo lượt: **Đã bỏ câu vừa rồi vì lỗi nhận giọng nói. Hãy chờ khôi phục rồi nói lại.** Chỉ dùng khi biết đúng nguyên nhân STT; xóa chữ nhận dạng không còn hợp lệ của lượt theo contract. |
| `user_text dropped=true` nhưng chưa có nguyên nhân xác nhận | **Câu vừa rồi chưa nhận được rõ. Bạn nói lại nhé.** Không tự quy mọi lượt bỏ vì tiếng ồn/nhận dạng không tin cậy thành STT hỏng. |

**Phân biệt mã:** `stt_error` là lý do bỏ lượt phía voice, **không phải notice mới**. Bridge v1 trong `d317755` chỉ chuyển ba notice `stt_recovering`, `stt_recovered`, `stt_unavailable`; `user_text dropped` chưa mang `reason`. Vì vậy trang dùng câu bỏ lượt chung khi chưa biết lý do, đồng thời hiện notice khôi phục; không tự ghép một notice không có ID lượt vào mọi dòng bị bỏ. `voice.error code=stt_failed` là chi tiết vận hành, không đưa mã lỗi/CUDA/đường dẫn ra giao diện.

Chỉ báo khôi phục xong sau `stt_recovered`, không khi vừa nhận micro hoặc hết một khoảng chờ. Khôi phục bộ nhận dạng không tự bật lại nghe nếu bạn đã Tạm dừng nghe/Dừng phiên; đèn nghe tiếp tục theo nguồn thật. Trong lúc khôi phục, lượt mới có thể bị bỏ nên không mời nói liên tục hoặc hứa sẽ xử lý lại câu cũ. Không tự gọi lại model cho lượt bị bỏ; tiền bản soạn đã phát sinh vẫn ghi, không hứa lượt lỗi miễn phí.

Thông báo khôi phục chưa thành công dùng khi máy chủ thực sự phát `stt_unavailable` (T5.18 gửi ở lần thử 1 và 3); không tự tạo đếm ngược hoặc lặp cảnh báo theo từng gói micro. Không bảo người dùng gõ vào ô hỏi nếu trang chưa có ô đó. Nếu lỗi kéo dài, nhờ người phụ trách kiểm tra; không tự kết thúc phiên hoặc yêu cầu bấm Bắt đầu lại khi phiên còn bật.

## 13. Giọng chính VieNeu và riêng tư (T5.23)

Theo L-37; T4.40 đang tích hợp, không coi câu chữ là bằng chứng đã chạy. Giọng mặc định **Ngọc Huyền**, chọn trong [25 giọng VieNeu](vieneu-voices.md); giữ đúng tên từ danh sách engine. Nhãn gợi ý khi chọn: **“Giọng VieNeu trong máy”**, **“Giọng đang chọn: {tên giọng}”**. Chỉ hiện chọn giọng trên trang khi chức năng đã có; hiện hướng dẫn đổi cấu hình trong user-guide.

| Điều kiện | Câu chữ |
|---|---|
| Chỉ đọc bằng VieNeu, chưa mở request shop | “Câu trả lời được đọc trong máy, không gửi thêm chữ ra ngoài để tạo giọng.” |
| VieNeu đang khôi phục theo trạng thái máy chủ | “Đang khôi phục giọng VieNeu trong máy.” Không nhận đã khôi phục xong hoặc tự suy shop đang được dùng. |
| Có yêu cầu shop dự phòng đã mở | “Đã gửi chữ câu trả lời sang dịch vụ đọc dự phòng của shop.” Không chờ tới lúc shop thắng mới thông báo việc gửi chữ. |
| Đã chuyển sang engine dự phòng, có tên đã xác nhận | “Đang dùng giọng đọc dự phòng {tên giọng}. Chất giọng có thể khác.” Nếu chưa biết tên, dùng “Đang dùng giọng đọc dự phòng. Chất giọng có thể khác.” |
| Đã chuyển sang Piper | “Đang dùng giọng Piper trong máy. Chất giọng có thể khác.” Chỉ dùng khi engine xác nhận là Piper. |
| VieNeu đã sẵn sàng trở lại | “Giọng VieNeu trong máy đã sẵn sàng.” Không suy mọi đoạn sau đã dùng VieNeu nếu còn giọng khác đang phát. |
| Engine `unknown`, có khoản tiền | **“Chưa rõ giọng: {số tiền}đ (chưa xác định)”** — duyệt nhãn của frontend `2654680`. Đây là khoản TTS chưa xác định, không nhận đã chọn giọng hoặc giá đã chốt. |
| Engine/chi phí chưa đủ dữ liệu | “Chưa rõ giọng: đang cập nhật chi phí.” Không thay số thiếu bằng 0đ. |

Tên Ngọc Huyền là mặc định dự án; Hải Đăng là mặc định của gói, Minh Quân là bí danh Hải Đăng. Không tự đổi tên đang chọn theo mặc định của thư viện. Không gọi toàn ứng dụng “không gửi dữ liệu ra ngoài”: model vẫn nhận chữ/bối cảnh/ảnh được phép; riêng TTS chỉ ở trong máy khi chưa mở tầng shop. Các câu trên dựa vào dữ liệu thực; không tự đặt mã notice mới ngoài contract la-voice/frontend chốt.

## 14. Kiểm con trỏ trong trang (T5.21)

Đối chiếu frontend `ce2f456`, `docs/spike/g2-05.md` mục 2. Nút **Kiểm con trỏ**; gợi ý: **“Di chuột trong cửa sổ đang chia sẻ để kiểm hình có con trỏ không. Phép kiểm chạy trong trang, không gửi thêm hình để kiểm.”** Chỉ bật khi có nguồn đang chia sẻ và nhìn chưa tạm dừng.

| Trường hợp | Câu chữ chốt |
|---|---|
| Đang kiểm | “Di chuột qua lại trong cửa sổ đang chia sẻ trong 5 giây…” |
| Phát hiện vùng nhỏ di chuyển giống con trỏ | **“Phát hiện chuyển động giống con trỏ. Hãy nhìn ảnh xem trước để xác nhận.”** |
| Không thấy | “Chưa thấy con trỏ trong hình. Trợ lý có thể không biết bạn đang chỉ vào đâu; hãy nói rõ vị trí (ví dụ ‘dòng thứ ba’), hoặc thử chia sẻ cả màn hình.” |
| Nội dung đang đổi nhiều | “Cửa sổ đang thay đổi nên chưa kiểm được con trỏ. Giữ yên nội dung rồi thử lại.” |
| Chưa đủ hình | “Chưa lấy đủ hình để kiểm. Thử lại.” |
| Chưa chia sẻ | “Chia sẻ cửa sổ trước rồi mới kiểm được con trỏ.” |
| Đang tạm dừng nhìn | “Đang tạm dừng nhìn. Bấm ‘Tiếp tục nhìn’ rồi kiểm lại.” |

**Lý do sửa câu dương:** thuật toán chỉ tìm vùng ảnh nhỏ di chuyển qua nhiều vị trí, chưa nhận dạng hình dạng con trỏ; nội dung nhỏ chuyển động vẫn có thể giống con trỏ. Vì vậy không dùng câu chắc chắn “Đã thấy con trỏ chuột…” chỉ từ kết quả tự kiểm. Trong buổi G2 vẫn nhìn ảnh xem trước bằng mắt và hỏi model theo kịch bản; nút này không tự chấm G2-05 đạt.

Phép kiểm không gửi thêm khung, không gọi model hoặc lưu ảnh để kiểm. Luồng chia sẻ bình thường vẫn theo trạng thái nghe/nhìn đã chọn; không dùng gợi ý “không gửi đi” để ngụ ý toàn phiên không còn gửi hình. Thông báo thiếu mẫu/nội dung đổi không phải bằng chứng không có con trỏ. Không dùng phép kiểm để tự bật nguồn đã tạm dừng hoặc mở hộp thoại chia sẻ.


## 15. Cài đặt hằng ngày (T5.24, chốt T5.25)

Căn cứ [websocket.md mục 4.17](../contracts/websocket.md#417-cài-đặt-chạy-t524-gđ4), bản nguồn main `f91f27d`. Câu chữ dưới duyệt nháp `9eb5cb8`/`5bbdc4a` với các chỉnh sửa đã ghi trong [bảng rà T5.25](t5.25-ui-copy-review.md). Đây là duyệt nội dung; không thay kết quả kiểm thử tính năng.

| Vị trí/điều kiện | Nội dung chốt |
|---|---|
| Ghi chú đầu mục | Cài đặt được lưu trong máy. “Về mặc định” bỏ các thay đổi tại đây và dùng lại cấu hình ban đầu. |
| Nhãn giọng | Giọng VieNeu trong máy |
| Lựa chọn giọng mặc định | Theo cấu hình |
| Có tên giọng được máy chủ xác nhận | Giọng đang chọn: {tên giọng} |
| Giữ máy thức | Giữ máy thức khi phiên bật |
| Chế độ chỉ chặn ngủ `suspend` | Chỉ chặn tự ngủ; màn hình vẫn có thể tự khóa |
| Chế độ chặn ngủ và khóa do không dùng `idle+suspend` | Chặn tự ngủ và tự khóa do không dùng |
| Tắt giữ máy thức | Không giữ máy thức |
| Không hỗ trợ giữ máy thức | Máy chưa hỗ trợ giữ máy thức. Lựa chọn được lưu nhưng chưa có hiệu lực. |
| Bật lệnh nói | Bật lệnh nói (ví dụ “dừng phiên”, “đổi hồ sơ”) |
| Gợi ý lệnh nói | Thay đổi có hiệu lực từ lượt mới; không đổi lượt đang xử lý. |
| Tự quan sát/ghi nhớ đã duyệt, chưa mở sẵn trước buổi GĐ2 (L-38/L-39/L-41) | Đã duyệt, sẽ bật sau buổi nghiệm thu GĐ2. |
| Tự quan sát/ghi nhớ đã sẵn sàng sau khi mở cờ tổng (L-41) | Đã sẵn sàng. Dùng nút riêng để bật hoặc tắt. |
| Hai nút | Lưu cài đặt / Về mặc định |
| Đang lưu | Đang lưu… |
| Đã ghi được và không còn phần chờ áp dụng | Đã lưu cài đặt. |
| Có phần chưa áp dụng, kể cả `pending` hoặc `error` | Đã lưu cài đặt. {phần} chưa có hiệu lực ở phiên này. |
| Xung đột, máy chủ đã trả giá trị mới | Cài đặt đã thay đổi ở nơi khác. Đã tải giá trị mới; kiểm tra rồi lưu lại. |
| Không ghi được | Chưa lưu được cài đặt. |
| Giá trị không hợp lệ | Chưa lưu: {lý do dễ hiểu}. |
| Không có danh sách giọng | Chưa có danh sách giọng để chọn. |
| Không đọc được phần đã lưu, đã dùng mặc định | Không đọc được cài đặt đã lưu; đang dùng mặc định. |
| Chưa đổi gì | Chưa có thay đổi. |

“Đã lưu” chỉ xác nhận ghi được cài đặt, không xác nhận giọng mới đã phát hay máy đã được giữ thức. Chỉ báo giữ máy thức theo `keep_awake.active` và mode đã xác nhận ở mục 11. `applied=now` của lệnh nói nghĩa là đã nhận và có hiệu lực từ lượt mới. Không hứa tự có tác dụng vào một thời điểm chưa biết. Khi tắt phiên, các cài đặt vẫn được lưu; không tự mở phiên để áp dụng.

“Về mặc định” gửi yêu cầu bỏ phần ghi đè ngay khi bấm; chỉ báo thành công sau phản hồi. Không hứa hoàn tác các tác động đã xảy ra. Theo L-38/L-39, chính sách tự quan sát/ghi nhớ đã được duyệt. Theo L-41, chỉ mở cờ tổng sau buổi nghiệm thu GĐ2; trước đó dùng nguyên câu “Đã duyệt, sẽ bật sau buổi nghiệm thu GĐ2.”, không giữ câu “Chờ duyệt”. Khi đã mở cờ tổng, chỉ báo “Đã sẵn sàng”, không suy chức năng đang bật hoặc đã lưu ghi chú. Tự quan sát tắt mặc định theo phiên, nhớ tắt mặc định theo hồ sơ; người dùng chủ động bật bằng nút riêng theo giao diện đã có. Đã duyệt/mở sẵn không xác nhận tính năng đã nghiệm thu; giữ điều kiện hiển thị/cho phép đúng contract.

Duyệt hậu tố trong ô tiền giọng **“· Đã gửi chữ sang dịch vụ đọc của shop”** khi `cost.last.tts_text_sent=true`. Thông báo đầy đủ vẫn theo mục 13. Cờ này ghi việc đã gửi, kể cả sau đó giọng trong máy thắng; không suy từ engine đang phát, khoản tiền bằng 0 hoặc lần nối lại. Không hiển thị đường dẫn file, mã khóa cài đặt hay mã lỗi thay cho lời giải thích. Các ID/khóa trong CSV/số đo phục vụ đối soát vẫn giữ nguyên.

## 16. Lỗi, số đo và nhật ký dễ hiểu (T5.25)

Áp dụng cùng một câu khi thông báo đến từ máy chủ hoặc trang; không để nhật ký hiện lại phiên bản thô của thông báo đã được làm rõ. Không đọc lỗi bằng TTS hoặc gọi model để viết lỗi.

| Mã/điều kiện | Nội dung chốt |
|---|---|
| `llm_drain_incomplete` | Chi phí chưa được xác nhận đủ. Đang tạm tính cả khoản dự phòng; cần đối soát với shop. |
| `budget_80`, cảnh báo nhưng chưa chặn | Đã tới mức cảnh báo chi phí. Phiên vẫn bật. |
| `budget_100`, đã chặn | Đã chạm trần tiền. Phiên vẫn bật nhưng chưa thể trả lời. |
| `frame_unavailable` | Chưa có hình mới. Trợ lý chưa thể xác nhận nội dung hiện tại. |
| `server_error` | Máy chủ chưa xử lý được yêu cầu. Bạn có thể thử lại sau. |
| `bad_packet`, không có lý do cụ thể dễ hiểu | Dữ liệu gửi chưa hợp lệ. Thử lại thao tác vừa rồi. |
| `too_large`, dữ liệu chung | Dữ liệu gửi quá lớn nên đã bỏ. Thử lại với nội dung ngắn hơn. |
| Câu hỏi gõ trống | Chưa có câu hỏi để gửi. |
| Câu hỏi gõ quá dài | Câu hỏi quá dài. Giới hạn {số ký tự} ký tự. |
| Không mở được micro, chưa rõ nguyên nhân | Chưa mở được micro. Kiểm tra kết nối, quyền Firefox và micro đang chọn rồi thử lại. |
| Chỉ khi xác nhận thiếu quyền micro | Chưa được phép dùng micro. Cho phép micro trong Firefox rồi thử lại. |
| Không chia sẻ được cửa sổ | Chưa chia sẻ được cửa sổ. Chọn lại nguồn và kiểm tra quyền Firefox. |
| Sức khỏe hệ thống hạn chế | Hệ thống chạy được nhưng có chức năng chưa sẵn sàng. |
| Sức khỏe hệ thống lỗi | Phần nghe hoặc đọc chưa sẵn sàng. Nhờ người phụ trách kiểm tra. |
| Đóng kết nối 4000 | Chưa kết nối được do dữ liệu mở phiên không hợp lệ. Thử tải lại trang. |
| Đóng kết nối 4001 | Phiên này đang được mở ở tab khác. |
| Đóng kết nối 4003 | Trang này chưa được phép kết nối. Mở lại trang Live Assistant của máy. |
| Chưa rõ lý do kết nối bị từ chối | Chưa kết nối được. Kiểm tra trang đang mở rồi chọn Kết nối lại. |
| Lỗi cài đặt không nhận diện được | Chưa lưu được cài đặt. Kiểm tra lựa chọn rồi thử lại. |
| Cài đặt không hợp lệ | Lựa chọn cài đặt chưa hợp lệ. Chọn lại rồi lưu. |
| Giọng không có trong danh sách | Giọng này không có trong danh sách. Chọn lại giọng. |
| Phạm vi ghi chú chưa rõ | Chưa rõ phạm vi dữ liệu của bản nháp. |

Nhãn tiền chốt mục 10: **Tiền trả lời (đ)**, **Tiền đọc theo giọng (đ)**. Giải thích phần hủy: **“‘Trong đó đã hủy’ đã nằm trong tiền trả lời và tiền đọc, không cộng thêm.”** Giữ tên model/giọng thực tế, token và credit vì người dùng cần kiểm tiền; thiếu dữ liệu không tự điền 0. Không hiển thị tên engine lạ: dùng “Chưa rõ giọng”. “Đã có số liệu sử dụng” chưa phải đã đối soát shop.

Trong mục Đo đạc, dùng các nhãn **“Con trỏ do trình duyệt báo”**, **“Ảnh gửi gần nhất”**, **“Dung lượng ảnh trung bình / lớn nhất”**, **“Tần số âm thanh”**, **“Xử lý tiếng micro”**. Giá trị nguồn: “Cửa sổ” / “Toàn màn hình” / “Tab trình duyệt” / “Chưa rõ kiểu nguồn”; phần ghi rõ trường trình duyệt báo theo bảng mục 25. Con trỏ: “Luôn hiện” / “Hiện khi di chuyển” / “Không hiện” / “Trình duyệt chưa báo; kiểm tra ảnh xem trước”. Đây là cài đặt trình duyệt báo, không xác nhận con trỏ có trong ảnh.

Các bộ lọc: **“Khử vọng: {Bật/Tắt/Chưa rõ} · Giảm ồn: {Bật/Tắt/Chưa rõ} · Tự chỉnh mức micro: {Bật/Tắt/Chưa rõ}”**. Nhật ký dùng “Trang đang hiển thị” / “Trang đang chạy nền”, “Đã dừng phiên”, “Đã hủy câu trả lời”, “Đã gửi câu hỏi”, “Cài đặt: đã lưu” / “Cài đặt: chưa lưu được”. Nếu cần nêu bộ phận, dùng “giọng đọc”, “lệnh nói”, “giữ máy thức”; không lộ `tts_voice`/`voice_commands`/`inhibit` hoặc `page`/`voice`/`reason` cho người dùng. Mã trong bản số đo/CSV dành cho đối soát không đổi. Không biến mọi lỗi micro thành lỗi quyền; không đưa nguyên lỗi thư viện, đường dẫn hoặc gói giao thức lên thông báo chính.


## 17. Kiểm micro và loa (T5.26)

Duyệt nháp frontend `32c4e71`: `web/device-check.js` mục `CHU_THIET_BI`, `web/index.html` mục `kiem-tb` và đường phát âm thử trong `app.js`. Chỉ đọc nguồn, không phát thử/nạp model hoặc dùng thiết bị. Các câu dưới thay câu nháp tương ứng; không thay ngưỡng đo hoặc tự chỉnh mức thu của máy.

| Vị trí/trạng thái | Nội dung chốt |
|---|---|
| Tiêu đề | Kiểm micro và loa |
| Ghi chú | Vạch mức và âm thử được xử lý trong trang, không gọi dịch vụ đọc. Khi phiên bật và chưa tạm dừng nghe, lời nói vẫn có thể thành câu hỏi gửi tới trợ lý. |
| Tên micro | Micro: {tên thiết bị} |
| Không có tên micro | Micro: trình duyệt không báo tên |
| Đầu ra mặc định | Loa: thiết bị ra mặc định của hệ thống |
| Trình duyệt xác nhận đầu ra khác | Loa: thiết bị đã chọn trong trình duyệt |
| `chuaBatMic` | Bấm Bắt đầu để bật micro rồi kiểm mức tiếng. |
| `chua_du` | Đang đo mức micro… |
| `chua_ro_tieng` | Chưa nghe rõ tiếng nói so với tiếng nền. Hãy nói thử một câu; nếu vạch vẫn thấp, nói gần micro hơn. |
| `hoi_nho` | Mức tiếng có vẻ hơi nhỏ. Nói gần micro hơn; nếu vẫn nhỏ, tăng mức thu micro trong cài đặt âm thanh của máy. |
| `vua` | Mức micro vừa. |
| `qua_to` | Micro đang thu quá to, tiếng có thể bị méo. Nói xa micro hơn hoặc giảm mức thu micro trong cài đặt âm thanh của máy. |
| `tamNghe` | Đang tạm dừng nghe nên không đo mức micro. |
| Nút | Phát âm thử |
| Gợi ý nút | Phát hai tiếng ngắn tạo trong trang, không gọi dịch vụ đọc. |
| `dangPhat` | Đang phát âm thử… |
| `daPhat` | Đã thử phát hai tiếng “ting”. Bạn có nghe thấy không? |
| `loiPhat` | Chưa phát được âm thử. Kiểm loa hoặc tai nghe rồi thử lại. |
| Nhật ký phát lỗi | Chưa phát được âm thử. Kiểm loa hoặc tai nghe rồi thử lại. |

**Lý do chỉnh:** ghi chú chỉ mô tả phép đo/tạo âm trong trang, không ngụ ý cả phiên ngừng gửi dữ liệu hoặc không tốn tiền. Trong `app.js`, gói micro vẫn theo luồng phiên thường, chỉ ngừng gửi ngắn khi phát âm thử để hạn chế nghe lại âm; không hướng dẫn nói câu riêng tư để thử. “Bắt đầu” mở phiên nghe bình thường, không phải nút mở một phép thử tách biệt.

Mức 50% theo L-20 là thiết lập đã chốt lúc trước; trang không đọc mức Capture hiện tại nên bỏ “đang đặt 50%”. Người dùng có thể đã đổi thiết bị hoặc mức thu. Bộ đo dùng độ lớn và chênh với tiếng nền, không nhận dạng được nội dung hoặc chứng minh tiếng đã méo; vì vậy nói “có vẻ hơi nhỏ”, “có thể bị méo”. “Mức micro vừa” chỉ là đánh giá mức theo ngưỡng tạm, không xác nhận WER/tiếng vọng/G2 đã đạt.

“Đã thử phát” chỉ xác nhận trang đã chạy phép thử, vẫn cần người dùng nghe và trả lời; không tự chấm loa đạt. Giữ hai nhãn đầu ra theo thông tin trình duyệt thực sự có; không tự điền tên loa khi chỉ biết mặc định. Tạm dừng nghe phải ngừng đo theo đường xử lý micro hiện có; không tự bật lại để kiểm. Nhật ký không hiện nguyên `e.name` thay lời giải thích. Các mã trạng thái trong bảng chỉ dành cho người triển khai, không hiển thị cho người dùng.

## 18. Nhãn cho trình đọc màn hình (T5.31)

Chốt theo nháp frontend `1e15342`, ngày 23/10/2026. Các nhãn ẩn dành cho công cụ đọc màn hình; không gọi thêm LLM/TTS của ứng dụng để đọc nhãn. Đây là duyệt câu chữ, chưa kiểm bằng Orca hoặc bàn phím trên thiết bị thật.

| Vị trí/điều kiện | Câu chốt |
|---|---|
| Lời người dùng đã chốt, không bị bỏ | Bạn nói: {lời đã chốt} |
| Trả lời đã xong lượt | Trợ lý trả lời: {nội dung cuối trên trang} |
| Tiêu đề vùng trạng thái | Trạng thái |
| Tiêu đề vùng điều khiển | Điều khiển |
| Ô gõ câu hỏi | Gõ câu hỏi |
| Danh sách hội thoại | Các lượt hội thoại |
| Vùng nhật ký | Nhật ký |
| Tên vạch mức | Mức micro |
| Chưa có mẫu micro | Chưa có số đo |
| Có mẫu nhưng mức ≤−60 dBFS | Mức âm rất thấp |
| Có mẫu, mức >−60 dBFS | {n} đề xi ben so với mức tối đa |
| Ô việc ghi nhận | Việc đã ghi nhận {n} |
| Ô chọn nguồn | Nguồn thông tin của việc {n} |
| Ô việc còn dở | Việc còn dở {n} |
| Ô điều chưa chắc | Điều chưa chắc {n} |

Tiền tố “Bạn nói” chỉ đọc ở bản chốt; không đọc mỗi lần chữ tạm đổi hoặc gọi câu bị bỏ là câu đã nhận. Tiền tố trợ lý đọc một lần khi xong lượt, lấy đúng nội dung cuối; nếu bị ngắt phải giữ dấu báo bị ngắt, không nhận đã phát đủ. Nếu lời không phát thành tiếng được nhưng còn chữ trên trang, vẫn có thể đọc chữ đó qua công cụ đọc màn hình; không đổi thành xác nhận loa đã phát.

Trong form, `{n}` bắt đầu từ **1**, khớp đúng hàng và ô chọn nguồn tương ứng. “Nguồn thông tin” nói về “Bạn cho biết / Trợ lý đã nói / Bạn đã xác nhận”, không phải đường dẫn tệp; “đã ghi nhận” chưa có nghĩa việc đã hoàn thành hoặc đã được xác nhận.

Với micro, không dùng “Chưa có tiếng” chung cho cả chưa nhận mẫu và tín hiệu rất nhỏ. `{n}` ở giá trị mức là số có dấu đã làm tròn theo thang dBFS hiện tại, không phải độ ồn phòng đo bằng máy đo âm; không đổi thang số khi đổi cách đọc đơn vị. Không biến vạch đo thành vùng tự đọc liên tục mỗi 0,5 giây. Giữ đếm ngược đọc lúc bắt đầu, không đọc lại từng giây. Cần thử bằng công cụ đọc màn hình thật để kiểm cách đọc số, tiếng Việt và việc đọc chồng lên giọng trợ lý; test nguồn/không giao diện chưa chứng minh phần này đạt.

## 19. Chọn model trả lời lượt thường (T4.88, L-48)

Chốt câu chữ theo nháp frontend **beb989a**, trang Cài đặt và bổ sung contract `websocket.md` mục 4.17/11.2 trong commit đó. Duyệt nội dung, không xác nhận hook model đã gộp hoặc đã đo bằng API thật. Chỉ đổi model lượt thường; lựa chọn này không đổi model của lệnh nghĩ kỹ.

| Vị trí/điều kiện | Câu chốt |
|---|---|
| Nhãn ô chọn | Model trả lời lượt thường |
| Lựa chọn mặc định, có tên được máy chủ xác nhận | Theo cấu hình ({tên model mặc định}) |
| Chưa có tên mặc định | Theo cấu hình |
| Model dùng được, có số ước tính | {tên model} — khoảng {X}đ/lượt |
| Model dùng được, chưa có số ước tính | {tên model} — chưa ước tính được tiền |
| Không dùng được, `reason=no_key` | {tên model} — chưa dùng được: chưa có khóa truy cập cho model này |
| Không dùng được, `reason=no_price` | {tên model} — chưa dùng được: chưa có bảng giá của shop cho model này |
| Không dùng được, lý do khác/chưa biết | {tên model} — chưa dùng được: chưa sẵn sàng |
| Giá trị máy chủ trả trong `settings.values.light_model` | Theo cài đặt: {nhãn model như trên} |
| Ghi chú dưới ô chọn | Ước tính chỉ gồm tiền model cho một lần gọi, chưa gồm giọng đọc và lần gọi dự phòng. Ảnh hoặc câu dài có thể tốn hơn. Sau khi lưu và áp dụng thành công, model mới dùng từ lượt tiếp theo. |
| Máy chủ từ chối vì model chưa dùng được | Model này chưa dùng được. Chọn model khác. |
| ID không có trong danh sách model | Model này không có trong danh sách. Chọn lại model. |
| Chưa có danh sách để chọn | Chưa có danh sách model để chọn. |
| Tên phần trong thông báo chưa có hiệu lực, khóa `light_model` | model trả lời |

**Điều kiện hiển thị:** danh sách/tên/trạng thái dùng được/tiền ước tính lấy từ `settings.models` của máy chủ; không viết cứng tên hoặc tự tính tiền ở trang. `{X}` dùng số Việt Nam theo cách hiển thị tiền đã có; số 0 được xác nhận vẫn hiện 0đ, `null`/thiếu số không thay bằng 0. Nhãn “khoảng” không phải trần tiền hoặc cam kết mọi lượt bằng nhau, không xác nhận tiền đã đối soát shop. Theo thông tin la-brain do frontend xác nhận sau commit 4b3eb52, `est_vnd_per_turn` hiện tính **một request LLM với 2.500 token vào/160 token ra**, không gồm TTS hoặc hedge. Đây là cơ sở ước tính nội bộ, không ghi cứng số token ở trang và không gọi khoản này là tổng tiền cả lượt; tiền thực tế xem bảng tiền từng lượt. Model `available=false` không chọn được; giữ đúng mã lý do giao thức, chỉ đổi lời người dùng thấy, không lộ đường dẫn key hoặc mã lỗi nội bộ.

**Lưu và áp dụng:** dùng **“Theo cài đặt”**, thay câu nháp **“Đang dùng”**; đây là giá trị từ máy chủ, không đổi dòng này theo lựa chọn chưa lưu. Khi đổi ô chọn phải bấm **Lưu cài đặt**; chỉ báo thành công sau phản hồi. `applied.light_model=now` nghĩa là đã nhận để dùng từ lượt mới; không đổi lượt đang soạn/nói. Nếu `pending` hoặc `error`, dùng câu mục 15: **“Đã lưu cài đặt. Model trả lời chưa có hiệu lực ở phiên này.”** (viết hoa ở đầu câu) Không báo model mới đang trả lời khi chưa áp dụng. Model thực sự được gọi/thắng ở từng lượt xem bảng tiền mục 10, không suy từ ô chọn.

Khi máy chủ chưa có hook (`models=null`), giữ cách ẩn ô chọn theo contract, không hiển thị một danh sách giả hoặc mời người dùng gọi thử. “Theo cấu hình” dùng model mặc định do máy chủ trả, không viết cứng Haiku 4.5 trong nhãn. Các câu lỗi/lý do ở trên thay nháp tương ứng trong trang hoặc máy chủ; không đổi key `light_model`, mã `invalid`, điều kiện ngân sách hay quyền gọi API theo L-43.


## 20. Model trên thanh trạng thái và cảnh báo trần cố định (T5.44)

Duyệt câu chữ từ nháp frontend **9c6ea23**, có sửa phần tên model theo cài đặt. Đây là duyệt lời hiển thị, chưa xác nhận code đã áp hoặc đã thử giao diện; giữ hạn chế của buổi G2, không chạy Firefox/smoke/API để duyệt câu.

| Vị trí/điều kiện | Câu chốt |
|---|---|
| Nhãn mục trên thanh trạng thái | Model |
| Đã xác định model lượt thường theo cài đặt máy chủ | Theo cài đặt: {tên model} |
| Model thực tế lượt vừa rồi khác model theo cài đặt | Theo cài đặt: {tên model} (lượt vừa rồi: {tên khác}) |
| Chưa xác định được model theo cài đặt, đã biết model lượt vừa rồi | Lượt vừa rồi: {tên model} |
| Chưa xác định được cả hai | Theo cấu hình máy chủ |
| Cảnh báo cố định `budget_80` | Đã tới mức cảnh báo chi phí. Phiên vẫn bật. |
| Cảnh báo cố định `budget_100` | Đã chạm trần tiền. Phiên vẫn bật nhưng chưa thể trả lời. |

**Ý nghĩa và nguồn:** “Theo cài đặt” lấy giá trị máy chủ đã lưu, không lấy ô chọn chưa lưu, không tự xác nhận giá trị đã áp dụng thành công. Giữ thông báo pending/error mục 15/19. Chỉ phần “lượt vừa rồi” nói model thực tế từ `cost.last.llm_model`; không dùng tên model theo cài đặt để điền thay khi thiếu số liệu lượt. Nếu hai model cùng ID thì không lặp phần ngoặc. Tên lấy từ danh sách máy chủ xác nhận, không viết cứng Sonnet/Haiku hoặc suy từ tên nhóm giá. Khi chưa có danh sách/tên hợp lệ để xác định model theo cài đặt, dùng các câu dự phòng trong bảng; không lấy một tên đoán làm model đang trả lời. Loại bản giả `fake` khỏi tên model thật.

**Cảnh báo trần:** dùng nguyên văn hai câu mục 16, không thêm câu khác hoặc đổi ý nghĩa ngưỡng. Câu cảnh báo xuất hiện cố định không chứng minh đã chạm trần thật; việc gộp tín hiệu cost/notice/state và dọn trạng thái theo ngày/phiên do frontend kiểm theo contract. Không dùng lần gọi thật để thử cạn ngân sách. Việc này chỉ bổ sung lời hiển thị, không đổi ngưỡng tiền, mã giao thức, quyền gọi API hoặc các câu mục 16/19.


## 21. Nhắc mức thu micro lúc Bắt đầu phiên (T5.49, L-20)

Chốt từ nháp frontend **8fe29dd** (`web/mic-level.js`), gồm nhắc mức thu, tắt tiếng và ghi chú nguồn. Đây là duyệt câu chữ, chưa xác nhận giao diện đã áp/đã kiểm. Chỉ đọc thông tin máy chủ gửi; **trang không tự chạy lệnh đổi âm thanh**.

| Vị trí/điều kiện | Câu chốt |
|---|---|
| Máy chủ xác nhận mức thu cần nhắc, khác mức 50% đã chốt | Lúc bắt đầu phiên, mức thu micro mặc định của máy là {phần trăm}%, khác mức 50% đã chốt. Bạn có thể chỉnh bằng lệnh dưới đây. |
| Máy chủ xác nhận micro đang tắt tiếng | Lúc bắt đầu phiên, micro mặc định của máy bị tắt tiếng. Bạn có thể bật lại bằng lệnh dưới đây. |
| Ghi chú nguồn dưới lời nhắc | Thông tin và các lệnh trên áp dụng cho micro mặc định của máy; nếu Firefox dùng micro khác, hãy kiểm tra đúng thiết bị trước khi chỉnh. |
| Ghi chú việc tự chỉnh và thời điểm kiểm lại | Trang không tự đổi mức thu hay bật micro. Thông tin được kiểm tra lại ở lần Bắt đầu tiếp theo. |
| Không đọc được thông tin đáng tin cậy | Không hiện lời nhắc; không tự ghi 50%, không suy micro đang bật hoặc mức thu đúng. |

**Lệnh đặt mức thu 50%** — hiện trong khối code riêng để chép, không tự thực thi:

```sh
wpctl set-volume @DEFAULT_AUDIO_SOURCE@ 0.5
```

**Lệnh bỏ tắt tiếng** — hiện khi có trạng thái tắt tiếng được xác nhận, cũng chỉ để người dùng tự chép/chạy:

```sh
wpctl set-mute @DEFAULT_AUDIO_SOURCE@ 0
```

**Định dạng số:** hiển thị phần trăm, không hiện hệ số thô: `Volume: 1.00` → **100%**, `0.50` → **50%**, `0.35` → **35%**. Phần lẻ nếu có dùng dấu phẩy tiếng Việt; không làm tròn một mức được báo cần nhắc thành “50%” rồi vẫn báo khác 50%. Số 0 được xác nhận vẫn là 0%, không coi là thiếu số. Không tự thêm ngưỡng cảnh báo phía trang; dùng kết quả xác nhận của máy chủ theo contract.

**Điều kiện giữ lời nhắc:** đây là ảnh chụp trạng thái *lúc bắt đầu phiên*, không phải mức được theo dõi liên tục. Giữ tới lần Bắt đầu sau rồi đánh giá lại theo tin mới; không báo người dùng đã chỉnh thành công chỉ vì họ chép lệnh. Khi tắt tiếng, dùng lời nhắc tắt tiếng và lệnh tương ứng trước; tăng âm lượng không thay thao tác bỏ tắt tiếng. Đúng mức/không tắt tiếng thì không hiện lời nhắc. Thiếu thông tin không được trình bày như đã kiểm đạt.

Mức `wpctl` là nguồn mặc định của hệ thống; không suy đó là mức thu của micro khác Firefox đã chọn hoặc chỉ số Capture phần cứng. Vì lời nhắc cũng có thể xuất hiện khi mức thu thấp, bỏ câu nháp “Mức cao dễ…” áp cho mọi trường hợp. Không hứa đặt 50% là WER đạt hoặc hết rè. Phần vạch mức micro/âm thử ở mục 17 vẫn là phép kiểm riêng; không dùng vạch đó để tự đặt giá trị cho thông báo này. Các lệnh ở trên **chưa được chạy** khi soạn/duyệt tài liệu.


## 22. Nhật ký dùng thử hằng ngày (T5.65, GĐ4)

Chốt lời từ nháp frontend **ea7499d** (`web/trial.js`, `web/index.html`, `server/app/trial_log.py`), đối chiếu [nhật ký ba ngày](g4-trial-log.md) và [cách đo GĐ4](g4-acceptance-method.md). Chỉ duyệt câu chữ; chưa xác nhận code đã áp, giao diện đã thử hoặc có ngày dùng thử đạt. Giữ nguyên mã giao thức/loại sự kiện; Q1–Q5 GĐ4 **chưa được chủ dự án chọn**. Bổ sung theo bản sửa **17e1e7e** (mất kết nối, lưu thất bại, kết quả trùng và chặn khoảng quên Nghỉ); đây vẫn là duyệt lời, chưa xác nhận giao diện đã chạy.

### Nút, ô nhập và hướng dẫn

| Vị trí | Câu chốt |
|---|---|
| Nhãn trong Cài đặt / tiêu đề khung | Nhật ký dùng thử |
| Ô tích trong Cài đặt | Hiện khung Nhật ký dùng thử |
| Ghi chú ô tích | Chỉ ẩn hoặc hiện khung trên trình duyệt này. Ẩn khung không dừng ghi thời gian; muốn nghỉ, bấm “Nghỉ” trước. |
| Giới thiệu khung | Bấm khi bắt đầu dùng thật hoặc nghỉ, ghi mỗi lần phải cứu app bằng tay và sự cố. Nhật ký lưu thời điểm bạn bấm và ghi chú tự nhập; không tự chép nội dung hội thoại. |
| Nhắc riêng tư dưới ô nhập | Chỉ ghi ngắn thời điểm, dấu hiệu, việc đã làm và thời gian gián đoạn. Không nhập khóa truy cập hoặc nội dung công việc riêng. |
| Bắt đầu tính khoảng dùng thật, `use_start` | Bắt đầu dùng thật |
| Gợi ý nút bắt đầu | Ghi thời điểm bạn bắt đầu dùng trợ lý cho công việc; chỉ mở app chưa tính là dùng thật. |
| Ngừng tính khoảng dùng thật, `use_stop` | Nghỉ |
| Gợi ý nút Nghỉ | Ngừng tính thời gian dùng thật. Phiên trợ lý vẫn bật; muốn tắt nghe, nhìn và phát lời, bấm “Dừng phiên”. |
| Nhắc khoảng chưa kết thúc | Nhớ bấm “Nghỉ” khi không dùng hoặc khi có sự cố. Khoảng chưa bấm “Nghỉ” là tạm tính, cần kiểm lại trước khi tổng kết. |
| Nhãn loại can thiệp | Cách đã cứu |
| Dòng đầu ô chọn | Chọn cách đã cứu… |
| Nhãn ghi chú can thiệp | Ghi chú |
| Gợi ý ô ghi chú | Ngắn, không bắt buộc; tối đa 300 ký tự |
| Ghi một lần can thiệp, `rescue` | +1 lần cứu bằng tay |
| Gợi ý nút ghi can thiệp | Ghi việc đã làm để cứu app. Một lần dừng rồi chạy lại tính một lần, không bấm hai lần cho cùng việc. |
| Xác nhận đã kiểm, `rescue_none` | Hôm nay chưa phải cứu bằng tay (đã kiểm) |
| Gợi ý xác nhận không cứu | Chỉ bấm sau khi đã kiểm tra. Xác nhận này không xóa lần cứu đã ghi và không có nghĩa cả ngày sẽ không còn sự cố. |
| Nhãn ô sự cố | Sự cố |
| Gợi ý ô sự cố | Lúc nào, ảnh hưởng gì, đã làm gì, gián đoạn bao lâu |
| Nhắc giới hạn ô sự cố | Tối đa 300 ký tự. |
| Nút lưu sự cố, `incident` | Ghi sự cố |

Hai ô ghi chú giữ giới hạn **300 ký tự** theo bản nháp, không tự đòi ghi cả hội thoại hoặc thêm trường bắt buộc chưa có. “Bắt đầu dùng thật”/“Nghỉ” là thao tác nhật ký, khác nút **Bắt đầu**/**Dừng phiên** của trợ lý. Không gọi ẩn khung là tắt nhật ký hoặc dừng phiên. Khi máy chủ chưa cung cấp chức năng, giữ cách ẩn lựa chọn theo contract, không hiện khung với số giả.

### Loại cứu bằng tay — giữ sáu mã hiện tại

| Mã giữ nguyên | Chữ hiển thị |
|---|---|
| `ctrl_c` | Ctrl+C rồi chạy lại app |
| `reload_page` | Tải lại trang |
| `reopen_firefox` | Mở lại Firefox |
| `restart_service` | Khởi động lại dịch vụ của app |
| `reboot` | Khởi động lại máy |
| `other` | Khác |

Chỉ ghi ở đây khi thao tác **để cứu app**; bật/tắt máy hoặc mở app bình thường không tự thành một lần cứu. Với **Khác**, ghi rõ đã mở lại bộ nghe/đọc, đổi cấu hình, đổi thiết bị/mức thu hoặc làm gì khác; không cần thêm mã mới trong lần chốt chữ này. Một sự cố có nhiều lần cứu thật thì ghi từng lần, nhưng không bấm lặp để xác nhận một yêu cầu chưa có phản hồi.

### Trạng thái, phản hồi và lỗi

| Điều kiện | Câu chốt |
|---|---|
| `using=true`, có `since_ms` hợp lệ | Đang ghi thời gian dùng thật từ {HH:MM}. |
| `using=false` được máy chủ xác nhận | Đang nghỉ. |
| Tổng thời gian hôm nay | Hôm nay đã ghi: {thời lượng} dùng thật |
| Đã ghi `rescues>0` | cứu bằng tay {N} lần |
| Chưa có lần cứu, `rescue_none_checked=true` | đã kiểm: chưa phải cứu bằng tay |
| Chưa có lần cứu, chưa có xác nhận kiểm | chưa ghi lần cứu bằng tay nào |
| Đã ghi sự cố, `incidents>0` | đã ghi {N} sự cố |
| Đang gửi/lưu yêu cầu | Đang ghi… |
| `use_start` thành công | Đã ghi: bắt đầu dùng thật. |
| `use_stop` thành công | Đã ghi: nghỉ. |
| `rescue` thành công | Đã ghi thêm 1 lần cứu bằng tay. |
| `rescue_none` thành công | Đã ghi: hôm nay chưa phải cứu bằng tay. |
| `incident` thành công | Đã ghi sự cố. |
| Chưa chọn loại cứu — kiểm ở trang hoặc máy chủ | Chọn cách đã cứu app trước khi ghi. |
| Sự cố rỗng — kiểm ở trang hoặc máy chủ | Nhập vài chữ mô tả sự cố. |
| Máy chủ báo loại sự kiện không hợp lệ | Chưa ghi được thao tác này. Tải lại trang rồi thử lại. |
| Máy chủ chưa bật nhật ký | Máy chủ chưa bật nhật ký dùng thử. |
| Có lý do người dùng hiểu được từ máy chủ | Chưa ghi được: {lý do} |
| Chưa có lý do rõ | Chưa ghi được. Thử lại. |
| Chưa giao được tin cho kết nối, chưa đặt yêu cầu chờ | Chưa gửi được vì trang đang mất kết nối. Thử lại khi đã kết nối. |
| Đã gửi nhưng quá 5 giây chưa có xác nhận, hoặc nối lại khi còn yêu cầu chờ | Chưa nhận được xác nhận nên chưa chắc đã ghi. Xem dòng trạng thái trước khi bấm lại. |
| Máy chủ trả `write_failed` — phần lý do | máy chủ không ghi được tệp nhật ký trong máy |
| Câu đầy đủ khi `write_failed` | Chưa ghi được: máy chủ không ghi được tệp nhật ký trong máy. |
| `duplicate=true`, `ok=true` — đã lưu ở lần gửi trước | Thao tác này đã được ghi trước đó; không ghi thêm lần nữa. |
| `duplicate=true`, `ok=false` — trả lại kết quả lỗi cũ | Lần gửi trước chưa ghi được: {lý do} |
| Trường hợp lỗi trùng nhưng thiếu lý do rõ | Lần gửi trước chưa ghi được. Kiểm lại trước khi thử lần mới. |

Ghép trạng thái theo thứ tự: **{đang ghi/đang nghỉ} Hôm nay đã ghi: {thời lượng} dùng thật · {cứu bằng tay}{ · đã ghi N sự cố}.** Thời lượng dùng dạng **{Y} phút** hoặc **{X} giờ {Y} phút**, theo giờ máy; số phút bỏ phần giây theo bản hiện tại, không làm tròn lên để đủ mẫu. Có cứu thật thì ưu tiên hiện số lần, dù trước đó đã bấm xác nhận chưa phải cứu. Không có dòng sự cố không được diễn đạt là đã kiểm không sự cố.

Thiếu trạng thái/số tin cậy thì không tự thay bằng 0 hoặc “Đang nghỉ”; dùng **Chưa có số liệu nhật ký dùng thử.** Đây là số **đã ghi theo thao tác**, chưa xác nhận đủ thời gian làm việc hữu ích: quên Nghỉ hoặc app gián đoạn có thể làm dư thời gian. Nối lại/ẩn rồi hiện khung không được cộng thêm khoảng cũ lần nữa.

Chỉ báo **Đã ghi** sau phản hồi xác nhận lưu thành công, không ngay khi bấm hoặc mới gửi tin. Dùng `request_id` đúng lần gửi; không xóa ô ghi chú khi lưu lỗi. “Tải lại trang” trong câu lỗi ghi nhật ký là cách khôi phục trang, không có nghĩa được miễn ghi can thiệp nếu thực tế dùng để cứu app. Không in nguyên exception, mã nội bộ hay đường dẫn key trong `{lý do}`.

**Mất kết nối khác thiếu xác nhận:** tin chưa giao được thì dùng “Chưa gửi được”; tin đã gửi có thể đã lưu dù trang chưa nhận kết quả, nên quá 5 giây/nối lại không được báo chắc chắn thất bại hoặc thành công. Giữ ghi chú; xem trạng thái mới, nếu vẫn không rõ thì nhờ người theo dõi kiểm nhật ký trước khi bấm lại một lần cứu/sự cố. Dòng tổng số chỉ hỗ trợ đối chiếu, không tự chứng minh đúng yêu cầu đang chờ đã lưu.

**Trùng yêu cầu:** dùng phản hồi đúng `request_id`. Chỉ nói “đã được ghi trước đó” khi `duplicate=true` **và** `ok=true`; không dùng “Đã ghi thêm 1 lần” cho phản hồi này. `duplicate=true` với `ok=false` là kết quả lỗi trước, chưa có dòng lưu mới; giữ lý do đã duyệt hoặc câu dự phòng. Không lộ mã `duplicate` cho người dùng. Bản 17e1e7e nhớ tối đa 200 yêu cầu gần nhất trong máy chủ; không hứa chống mọi lần đếm trùng qua khởi động lại hoặc khi người dùng bấm lần mới (mã mới). Ghi lỗi thật `write_failed` không xóa ghi chú hoặc biến thành xác nhận thành công.


### Dòng tổng hợp cho người đọc báo cáo

| Phần | Câu chốt |
|---|---|
| Thời gian trong `health_report` | Dùng thật theo thao tác đã ghi: {X} giờ ({N} phút, {K} khoảng). |
| Khoảng còn mở của hôm nay, chưa có mốc dừng | Còn khoảng chưa bấm “Nghỉ” từ {HH:MM}; đang tạm tính tới lúc báo cáo, cần xác nhận. |
| Khoảng quên Nghỉ đã bị chặn ở mốc dừng, `kind=cut` | Khoảng từ {giờ bắt đầu} chưa bấm “Nghỉ”; tạm tính đến mốc phiên hoặc máy chủ dừng ({giờ dừng}), cần xác nhận. |
| Khoảng quên Nghỉ chưa có mốc dừng, báo cáo ngày đã qua | Khoảng từ {HH:MM} chưa bấm “Nghỉ” và chưa có mốc dừng; tạm tính đến hết ngày này, cần xác nhận. |
| Có ghi cứu | Cứu bằng tay: {N} lần (khởi động lại: {a}, can thiệp khác: {b}). |
| Đã kiểm, không có lần cứu | Cứu bằng tay: 0 lần, đã kiểm. |
| Chưa ghi cứu, chưa xác nhận kiểm | Cứu bằng tay: chưa ghi; không coi là 0. |
| Số sự cố | Sự cố đã ghi: {n}. |
| Không có nhật ký ngày đó | Chưa có nhật ký dùng thử cho ngày này. |

{giờ bắt đầu}, {giờ dừng} và {HH:MM} đều hiển thị giờ-phút theo giờ máy. Nếu giờ bắt đầu thuộc ngày khác với ngày đang báo cáo, kèm ngày để không hiểu nhầm cùng ngày. Chỉ dùng “tới lúc báo cáo” cho khoảng **còn mở của hôm nay**, không dùng cho ngày cũ hoặc khoảng đã chặn. Mốc dừng từ log/nhịp sức khỏe có thể là mốc ước tính, không biến thành giờ chết chính xác. Chặn khoảng ở mốc dừng **không thay việc bấm Nghỉ hoặc xác nhận dùng thật**; các khoảng `unconfirmed` vẫn phải kiểm, trừ phần không dùng và giữ thiếu bằng chứng khi chưa rõ. Không vì có `cut` mà tự cho ngày đạt hoặc dùng toàn bộ thời gian đó làm đủ mẫu.

Nhóm `manual_restart` ở nháp gồm `ctrl_c`, `restart_service`, `reboot`; nhóm còn lại gồm `reload_page`, `reopen_firefox`, `other`. Đây là **phân nhóm thao tác để đối chiếu**, chưa quyết định ngày đạt. Không lấy `manual_restarts=0` làm bằng chứng không cần cứu app: vẫn có các can thiệp khác hoặc khoảng chưa ghi; Q2/Q3 về reboot/tải lại còn chờ chọn. Giữ loại gốc và ghi chú để áp cách tính được duyệt sau này, không đổi dữ liệu cũ cho đẹp báo cáo.

### Đối chiếu trường với g4-trial-log.md

| Trường mẫu nhật ký ba ngày | Nguồn T5.65 / phần cần bổ sung |
|---|---|
| Ngày, các khoảng bắt đầu/kết thúc; phút dùng thật | `use_start`/`use_stop`, ngày giờ máy và `use_s`/`use_intervals`; người dùng kiểm quên Nghỉ, trừ nghỉ/sự cố. Không thay bằng giờ phiên bật hoặc uptime |
| Can thiệp cứu app; thao tác, số lần; có khởi động lại tay không | `rescue`, loại, ghi chú, `rescues`/`rescues_by_kind`; `rescue_none` chỉ xác nhận đã kiểm. Phân loại theo quyết định GĐ4 khi đã được chọn |
| Ngày giờ, dấu hiệu, kết quả, phút gián đoạn của sự cố | `incident.note` và mốc lưu; ô hiện tại là văn bản ngắn, chưa có trường riêng cho giờ xảy ra/phút gián đoạn. Ghi rõ trong chú thích nếu khác giờ lưu; không tự suy downtime từ mốc bấm |
| Bằng chứng/log, tự phục hồi hay làm tay, lỗi còn mở | Mã lỗi/mã sự cố/đường dẫn log cần thiết trong ghi chú hoặc biên bản QA; nếu không cứu tay vẫn ghi sự cố tự phục hồi, không xóa sau khi sửa |
| Số lượt | **Không lấy từ T5.65**; ghép đúng `session_id`/`turn` trong log turns, không đếm bản soạn hoặc dòng cost là lượt mới |
| Tiền app/shop, tạm tính/chưa đối soát | **Không lấy từ ghi chú để giả lập**; ledger/usage đúng khoảng, gồm mọi thành phần, giữ unknown và trạng thái đối soát |
| Hồ sơ/chức năng, có nhìn; bản/cấu hình/thiết bị; độ trễ/độ đúng | Bổ sung theo mẫu đợt thử và QA; khung T5.65 chưa thu đủ các trường này |
| Kết luận từng ngày và cả đợt | Chủ dự án/QA/la-lead đối chiếu đủ mẫu và Q1–Q5 đã chốt; không tự gắn Đạt chỉ vì có ba dòng nhật ký |

Nội dung ghi chú tự nhập được lưu cục bộ trong `data/logs/trial-<ngày>.jsonl`, theo nháp quyền 0600/chỉ ghi nối tiếp; không tự gửi sang model. **Không ghi đè/xóa lỗi cũ khi có kết quả mới.** Khung này hỗ trợ điền mẫu, không thay toàn bộ mẫu hay ngưỡng đã duyệt: mỗi ngày ≥60 phút dùng thật/≥30 lượt, ba ngày làm việc liền, 0 lần cần khởi động lại tay theo cách tính chủ dự án chốt. Cách sửa bản ghi nhầm và quyết định Q1–Q5 cần la-lead xử lý theo phân công, không tự hứa nút xóa/sửa chưa có.


## 23. Nguồn trả lời dự phòng (T5.57)

Chốt câu chữ cho prototype **6a09501**, tiếp **f421eb1** (T5.63), theo giao la-lead 13:19. Đây là **nguồn model trả lời**, khác nguồn giọng đọc dự phòng ở mục 13. Chức năng hiện **tắt**, nguồn/model/key thật chưa được chọn; chưa có lần chuyển nguồn thật hoặc bằng chứng nghiệm thu. Câu chữ không cấp quyền bật cờ hay gửi dữ liệu sang dịch vụ mới.

### Thông báo và dấu theo lượt

| Điều kiện/vị trí | Câu chốt |
|---|---|
| `notice`, `code=llm_provider_fallback`, `level=warn`; yêu cầu dự phòng đã được nhận để bắt đầu thử | Nguồn trả lời chính đang lỗi. Đang thử nguồn dự phòng; tiền vẫn tính trong trần ngày chung. |
| Dấu cố định bên lượt đã xác nhận có dùng nguồn dự phòng | Lượt này dùng nguồn dự phòng |
| Lời giải thích cho dấu | Yêu cầu của lượt này đã được chuyển sang nguồn trả lời dự phòng. Điều này chưa xác nhận câu trả lời đã thành công; tiền vẫn nằm trong trần ngày chung. |
| Chức năng tắt, không có lần chuyển ở lượt này | Không hiện thông báo, dấu hoặc dòng nguồn dự phòng. Giữ mục Model và các lời báo lỗi thông thường như khi chưa có chức năng. |

Notice dùng khi **đã bắt đầu thử**, không chỉ vì có cấu hình dự phòng, dự tính chuyển, gặp một lỗi hoặc vừa giữ chỗ thất bại. Không dùng “đã trả lời”, “đã khôi phục” hay hứa nhanh hơn: nguồn dự phòng vẫn có thể lỗi/chậm. Nếu cả hai nguồn lỗi hoặc hết hạn, giữ thông báo lỗi thật của lượt; không đổi dấu chuyển nguồn thành báo thành công. Không phát lại notice thành lời gây chen câu trả lời nếu contract chưa yêu cầu.

Thay hẳn câu nháp **“chi phí được ghi riêng”** bằng lời trong bảng. Tiền có thể phân theo nguồn để đối chiếu, nhưng **tất cả vẫn cộng vào tổng lượt/phiên và trần ngày chung**, gồm nguồn chính đã lỗi, nguồn dự phòng, phần bỏ và khoản chưa xác định. Không mô tả hai quỹ hoặc hai trần, không cộng các dòng phân nguồn lần nữa vào tổng. Chưa có usage không có nghĩa miễn phí; hết tiền thì không tự mở nguồn dự phòng để vượt trần.

**Dấu theo lượt phải độc lập với số lần hiện notice.** Prototype giới hạn notice một lần mỗi 60 giây/phiên; lượt dự phòng tiếp theo vẫn cần dấu dù không hiện cảnh báo mới. Giữ dấu cùng đúng mã phiên/lượt khi thêm câu mới, cập nhật tiền hoặc nối lại; không mang dấu sang lượt thường kế tiếp. Nếu bản soạn đã bị bỏ có phát sinh tiền dự phòng, giữ chi tiết tiền ở đúng lượt; không lấy nó làm bằng chứng nguồn đó đã tạo câu trả lời người dùng nghe.

### Tên nguồn trong mục Model

Giữ nguyên nhãn **Model** và câu **Theo cài đặt…** ở mục 19/20: đó là model lượt thường đã lưu. Bổ sung trạng thái nguồn dự phòng theo **lượt thực tế**, không đổi cài đặt model để giải thích một lần chuyển nguồn.

| Điều kiện | Câu bổ sung trong mục Model |
|---|---|
| Đang thử dự phòng, có tên nguồn được máy chủ xác nhận | Đang thử nguồn dự phòng: {tên nguồn} |
| Đang thử dự phòng, chưa có tên hiển thị tin cậy | Đang thử nguồn dự phòng |
| Đã xác nhận nguồn dự phòng tạo câu trả lời của lượt vừa rồi, có tên nguồn | Nguồn của lượt vừa rồi: {tên nguồn} (dự phòng) |
| Đã xác nhận nguồn trả lời là dự phòng nhưng chưa có tên | Nguồn của lượt vừa rồi: nguồn dự phòng |
| Lượt thử đã kết thúc nhưng không có câu trả lời thành công, biết tên nguồn đã thử | Lượt vừa rồi đã thử nguồn dự phòng: {tên nguồn} |
| Trường hợp trên nhưng thiếu tên nguồn | Lượt vừa rồi đã thử nguồn dự phòng |
| Không có bằng chứng chuyển nguồn hoặc cờ tắt ở lượt mới | Không thêm dòng dự phòng. Không dùng tên giả thay cho tên thiếu. |

`{tên nguồn}` là tên nhà cung cấp/dịch vụ đã được máy chủ xác nhận để hiển thị, **không phải tên model, nhóm giá, đường dẫn key hoặc URL nội bộ**. Chưa chọn nguồn thật thì không viết cứng tên một nhà cung cấp vào giao diện; `fixture_backup` chỉ là mã kiểm thử, không đưa nguyên mã này cho người dùng như nguồn thật. Nếu cùng một model có thể chạy ở hai nguồn, vẫn giữ phân biệt model và nguồn. Khi chưa biết nguồn nào tạo đáp án, không suy từ model đã chọn hoặc nguồn có tiền lớn hơn.

### Dữ liệu cần chốt với brain/frontend

Nhánh hiện có `cost.last.llm_attempts[].provider`, `cost.last.llm_by_provider` và thông tin tương tự trong `rows`. Chúng giúp phân tiền theo nguồn; **không tự chứng minh nguồn nào tạo đáp án**, vì có thể chứa bản soạn bị bỏ hoặc yêu cầu thất bại.

Notice hiện tại trong `session.py` chỉ có `type/level/code/message`, chưa có mã lượt/tên nguồn. Để làm đúng dấu và dòng Model ở trên, la-lead/brain/frontend cần chốt dữ liệu cho: **mã phiên/lượt**, **nguồn đã thực sự bắt đầu thử**, **nguồn tạo đáp án hoặc kết quả thất bại**, **tên nguồn được phép hiển thị**. Đây là yêu cầu dữ liệu, **chưa đặt thêm khóa giao thức trong ui-copy**. Không gắn notice vào “lượt đang mở” theo phỏng đoán hoặc coi tất cả lượt sau một notice là dự phòng. Thiếu dữ liệu thì chưa đánh dấu nguồn cho lượt, ghi phần UI còn thiếu để xử lý; không tuyên bố đã triển khai xong.

Khi `[brain.fallback_provider].enabled=false`, không thêm câu “Dự phòng đang tắt”, không hiện tên dự phòng, không có dấu trên lượt thường và không thay lỗi nguồn chính bằng lời đã chuyển nguồn. Metadata phân giá có trường provider không đủ để tự bật lời báo. Việc tắt/bật không được sửa lại lịch sử tiền; trường hợp xem lại lượt đã dùng dự phòng phải giữ đúng sự kiện của lượt đó, không suy từ cấu hình hiện tại.

**Kiểm lời trước khi gộp UI:** một lượt chuyển thành công, một lượt dự phòng cũng lỗi, hết ngân sách không gửi dự phòng, hai lượt dự phòng trong khoảng hạn chế notice, lượt thường sau đó và cờ tắt. Dùng dữ liệu giả; chưa chạy UI/API từ việc chốt tài liệu này, giữ lệnh máy yên của la-lead.


## 24. Nhắc khi chọn cả màn hình

**Đề xuất theo la-lead 14:06 ngày 23/10/2026**, sau buổi G2 đã chọn cả màn hình thay vì cửa sổ mẫu. Chỉ chốt lời hiển thị, chưa xác nhận code đã có hoặc đã thử GNOME/Firefox. Trang **không chặn** lựa chọn này và không yêu cầu duyệt thêm từ lời nhắc.

| Vị trí/điều kiện | Câu đề xuất |
|---|---|
| Nguồn chia sẻ hiện tại có `displaySurface=monitor` | Bạn đang chia sẻ cả màn hình. Hình gửi cho trợ lý sẽ gồm mọi thứ đang hiện trên màn hình này, kể cả thông báo và cửa sổ khác. Nên bấm “Chọn lại cửa sổ” để chỉ chia sẻ một cửa sổ. |
| Không rõ loại nguồn, `mediaSource=screen` (Wayland, lead 16:39) | Trình duyệt chưa cho biết bạn đang chia sẻ một cửa sổ hay cả màn hình. Nếu đang chia sẻ cả màn hình, hình gửi cho trợ lý sẽ gồm mọi thứ đang hiện. Nên bấm “Chọn lại cửa sổ” và chọn một cửa sổ. |
| Hành động đổi nguồn | Dùng nút **Chọn lại cửa sổ** đã có; người dùng tự chọn trong hộp thoại Firefox/GNOME |

**Hiển thị:** đọc loại nguồn từ video track hiện tại sau mỗi lần chọn nguồn. Giữ lời nhắc trong lúc nguồn đó được xác nhận là `monitor`; dọn khi đổi sang `window`/`browser` hoặc ngừng nguồn chia sẻ. Không suy loại nguồn từ tiêu đề, tên track, kích thước ảnh hay việc có/không có con trỏ. Theo lead **16:39** và bản `c7f34d2`, ưu tiên `displaySurface`; nếu không xác định được thì chỉ dùng `mediaSource=window` hoặc `browser` để nhận loại. **`mediaSource=screen` là chưa rõ** trên GNOME Wayland, không chứng minh đang chia sẻ cả màn hình. Khi đó dùng lời nhắc chưa rõ ở bảng, không dùng lời khẳng định cả màn hình hoặc chặn xác nhận thẻ G2. Ô Đo đạc giữ giá trị thô theo mục 25; không đoán loại nguồn từ chữ `screen`.

Lời nhắc chỉ mô tả phạm vi hình **khi được gửi theo trạng thái nhìn/quyền hiện có**; không có nghĩa mọi khung video được gửi liên tục, không tự bật nhìn hoặc gọi model. Nguồn monitor vẫn dùng được nếu người dùng giữ lựa chọn; không tự đóng track, đổi nguồn hoặc mở hộp thoại để ép chọn cửa sổ. Gợi ý thử cả màn hình khi kiểm con trỏ ở mục 14 không bỏ qua lời nhắc riêng tư này.

Trong hộp thoại GNOME, hướng dẫn chọn **Cửa sổ / Window** và ảnh thu nhỏ/tiêu đề đúng cửa sổ; tránh hình toàn desktop hoặc **Màn hình / Screen / Entire Screen**. Nhãn có thể khác theo ngôn ngữ. Xem [hướng dẫn dùng](user-guide.md#chọn-một-cửa-sổ-trong-hộp-thoại-gnome) và [bước chọn nguồn G2](g2-owner-session.md#chọn-đúng-một-cửa-sổ-mẫu-trong-hộp-thoại-gnome). Không nói kịch bản đã thử cửa sổ riêng khi thực tế dùng monitor. Lần soạn này không mở Firefox/portal, không chụp màn hình cá nhân hoặc thử nguồn thật.

## 25. Đánh dấu thẻ nghiệm thu G2 (T5.83)

**Chốt lời theo lead 15:13 và nháp frontend 15:15 ngày 23/10/2026.** Chỉ hiện khi **`?do_g2=1`**, mặc định ẩn. Cách làm đã chốt; **chưa coi T5.83 đã gộp hoặc chạy thật**. Nhãn đo không vào prompt/ảnh chia sẻ, không tự đổi model, gửi câu hỏi, Hủy hoặc Dừng phiên.

Bổ sung theo lead **16:13** và review mã **93bcd14**: nhãn chưa chắc vì ACK còn chờ/mất không được hiện như đang sẵn sàng hỏi thẻ cũ; khung G2 chặn xác nhận thẻ khi nguồn chia sẻ là cả màn hình. Các câu bổ sung chưa là bằng chứng code đã sửa/gộp.

**Chốt thêm theo frontend 16:28, đọc bản sửa `03eca064`:** sau ACK thành công dùng năm câu ẩn mã ở bảng dưới; reset ô chọn về chỗ trống theo cách frontend đã bàn giao. Vẫn giữ đầy đủ nhãn trong `acceptance` của log/JSON để QA map, không xóa metadata khi ẩn chữ. Câu chờ ACK trước thành công vẫn dùng nhãn như đã chốt. Theo lead 16:30 và bản `b83633c`, chỉ chặn khi xác định là cả màn hình; chưa rõ loại thì cảnh báo riêng và vẫn cho xác nhận. Câu đề xuất trước đó ngụ ý bị chặn được thay bằng câu đã chốt dưới đây.

| Vị trí/điều kiện | Câu chốt |
|---|---|
| Tiêu đề | Đánh dấu thẻ G2 |
| Hướng dẫn | Chọn thẻ hoặc lượt phụ, bấm “Xác nhận thẻ”, chờ xác nhận rồi mới hỏi. Không đọc mã thẻ thành tiếng. Mỗi lần xác nhận chỉ gắn cho một câu hỏi. |
| Nhãn ô chọn | Thẻ hoặc lượt phụ |
| Hai nhóm | 30 thẻ chính / Lượt phụ |
| Mã buổi | Mã buổi: {run_id} |
| Mã buổi trong địa chỉ sai định dạng | Mã buổi trong địa chỉ chưa hợp lệ. Dùng 1–64 ký tự: chữ A–Z hoặc a–z, số 0–9, dấu - hoặc _. |
| Chặn xác nhận thẻ G2 khi nguồn là cả màn hình (lead 16:13) | Không thể xác nhận thẻ G2 khi đang chia sẻ cả màn hình. Chọn lại cửa sổ viewer rồi xác nhận. |
| Đang chia sẻ nhưng chưa xác định được loại nguồn — chỉ cảnh báo, vẫn cho xác nhận | Không xác định được kiểu nguồn; chỉ chia sẻ cửa sổ viewer. |
| Đo đạc → Nguồn, đã xác định loại | {Cửa sổ / Toàn màn hình / Tab trình duyệt} (theo {displaySurface / mediaSource}) |
| Đo đạc → Nguồn, có giá trị mediaSource nhưng chưa xác định loại | {giá trị} theo mediaSource, chưa rõ |
| Đo đạc → Nguồn, không có giá trị để báo | Chưa rõ kiểu nguồn (trình duyệt không báo displaySurface hay mediaSource) |
| Ba nút | Xác nhận thẻ / Bỏ nhãn / Chép hội thoại (JSON) |
| Tooltip Bỏ nhãn | Bỏ nhãn đang chờ cho câu tiếp; không hủy câu trả lời hoặc dừng phiên. |
| Ghi chú chép | Bạn tự chép và dán vào tệp QA đã tạo sẵn. Chỉ lưu trong máy; thao tác chép không gửi bản JSON lên máy chủ. |
| Chưa có nhãn chờ / nhãn vừa dùng hết | Chưa đánh dấu |
| Dòng cố định khi đang chờ ACK đặt/bỏ nhãn | Đang chờ xác nhận |
| Dòng cố định khi đã mất ACK / hết thời gian chờ, chưa rõ nhãn | Chưa rõ nhãn câu tiếp |
| Gợi ý khi chưa có nhãn | Câu hỏi lúc này sẽ không có nhãn. Chọn thẻ hoặc lượt phụ rồi bấm “Xác nhận thẻ” trước khi hỏi. |
| Đang chờ ACK đặt nhãn | Đang xác nhận {nhãn}… Chưa hỏi câu tiếp. |
| ACK đặt nhãn thành công — dòng cố định, ẩn mã | Đã đánh dấu câu tiếp |
| Báo xác nhận thành công | Đã đánh dấu câu tiếp (lần {n}). Bây giờ hãy hỏi. |
| Ô chọn khác nhãn đã xác nhận | Đang chờ hỏi câu đã đánh dấu. Bấm “Xác nhận thẻ” để chuyển sang {nhãn mới}. |
| Đã nhận `card_turn` đúng phiên/lượt | Đã gắn nhãn (lần {n}) cho lượt {turn}. Xác nhận thẻ hoặc lượt phụ trước câu tiếp. |
| Lượt mang nhãn bị bỏ | Lượt {turn} có nhãn đã bị bỏ. Chọn lại đúng thẻ vừa hỏi và bấm “Xác nhận thẻ” để xác nhận lần mới rồi hỏi lại. |
| Đang chờ ACK clear | Đang bỏ nhãn… Chưa hỏi câu tiếp. |
| ACK clear thành công | Đã bỏ nhãn. Câu hỏi tiếp theo sẽ không có nhãn. |
| Mất kết nối | Đã bỏ xác nhận vì mất kết nối. Kết nối lại rồi chọn thẻ và xác nhận lại trước khi hỏi. |
| Welcome/kết nối mới | Đã bỏ xác nhận vì kết nối lại. Chọn thẻ và xác nhận lại trước khi hỏi. |
| Phiên mới | Phiên mới bắt đầu. Chọn thẻ và xác nhận lại trước khi hỏi. |
| Phiên dừng | Phiên đã dừng. Bấm “Bắt đầu”, rồi chọn thẻ và xác nhận lại trước khi hỏi. |
| Chưa kết nối, chưa gửi yêu cầu | Chưa kết nối máy chủ nên chưa xác nhận được thẻ. |
| ACK đặt nhãn trả lỗi | Chưa xác nhận được {nhãn}. |
| ACK clear trả lỗi | Chưa bỏ được nhãn. Chưa hỏi câu tiếp. |
| Không nhận ACK đặt nhãn / hết thời gian chờ | Chưa nhận được xác nhận, chưa chắc nhãn đã được đặt. Chưa hỏi câu tiếp. |
| Không nhận ACK clear / hết thời gian chờ | Chưa nhận được xác nhận đã bỏ nhãn. Chưa hỏi câu tiếp. |
| Gợi ý cho `session_stopped` | Phiên đã dừng. Bấm “Bắt đầu” rồi xác nhận lại. |
| Gợi ý khi máy chủ trả `duplicate_request` | Yêu cầu này bị trùng. Xác nhận lại với một lần mới trước khi hỏi. |
| Mã lỗi khác/không biết | Dữ liệu đánh dấu chưa hợp lệ. Chưa hỏi câu tiếp; nhờ QA kiểm tra. |
| Clipboard thành công | Đã chép {n} mục hội thoại (JSON). Dán vào tệp QA đã tạo sẵn; chỉ lưu trong máy. |
| Không có dữ liệu để chép | Chưa có lượt nào để chép. |
| Clipboard lỗi và đã hiện ô JSON chọn sẵn | Chưa chép tự động được. Bấm Ctrl+C để chép phần đã chọn, rồi dán vào tệp QA đã tạo sẵn. |
| Không chuẩn bị được JSON | Chưa chuẩn bị được hội thoại để chép. Giữ trang mở và nhờ QA hỗ trợ. |
| Nhãn trợ năng ô JSON chép thủ công | Bản chép hội thoại (JSON) |

Tên lượt phụ dùng nguyên văn:

| `auxiliary_id` | Tên trong ô chọn |
|---|---|
| `cursor_y` | Con trỏ sang Y (sau R1-C) |
| `cursor_x_return` | Con trỏ về lại X (sau R1-C) |
| `think_ky` | Nghĩ kỹ |
| `think_ki` | Nghĩ kĩ |
| `cancel` | Thử Hủy câu trả lời |

`{nhãn}` là **“thẻ R1-A”** đến **“thẻ R3-J”**, hoặc **“lượt phụ {tên ở bảng trên}”**. Sau ACK thành công dùng **“Đã đánh dấu câu tiếp”**, không nhắc lại mã thẻ/tên lượt phụ đã xác nhận trong trạng thái. Chỉ lấy từ danh sách được phép, không chèn lỗi máy chủ/nội dung người dùng vào nhãn. `{n}` ở câu xác nhận/gắn nhãn là số lần xác nhận của thẻ/lượt phụ, không thay `card_attempt_id` trong dữ liệu QA. `{n}` ở câu chép là số phần tử `messages`, không phải số dòng vật lý JSON hoặc số thẻ đạt.

Nếu nhãn lịch sử không có số lần đáng tin cậy thì bỏ cụm **“(lần {n})”**, giữ câu còn lại; không đoán số từ thứ tự lượt. Khung G2 chỉ chặn xác nhận thẻ khi `displaySurface=monitor`; `mediaSource=screen` không đủ để chặn (lead 16:39). Khi chưa rõ loại, hiện cảnh báo ở dòng nguồn riêng, không che trạng thái ACK và không khóa nút vì lý do này. Người dùng vẫn phải tự kiểm đã chọn đúng cửa sổ viewer. Lời nhắc chia sẻ chung ở mục 24 không chặn hoặc tự đổi nguồn.

Ở ô Đo đạc, ví dụ **“screen theo mediaSource, chưa rõ”** giữ nguyên giá trị trình duyệt báo để lead kiểm; không dịch `screen` thành “Toàn màn hình”. Đây là thông tin đo đạc, không phải xác nhận đã chọn đúng cửa sổ.

**Đúng mốc mới báo đúng lời:** đặt nhãn chỉ thành công khi `card_mark_result` khớp request đang chờ, `ok=true` và có `marker_id`; clear cần ACK khớp, `ok=true`, `marker_id=null`. ACK cũ/khác request không chuyển sang sẵn sàng. Đổi ô chọn không tự đặt nhãn. Thiếu ACK không suy yêu cầu chưa tới máy chủ hoặc tiếp tục mời nói theo trạng thái cũ. Chỉ dùng câu lỗi trùng khi máy chủ thực sự trả `duplicate_request`: plan cho phép gửi lại kết quả khi trạng thái còn khớp, và không hồi sinh nhãn đã dùng.

**Ưu tiên lời chưa chắc:** khi chờ ACK dùng dòng cố định **Đang chờ xác nhận**; khi hết thời gian chờ dùng **Chưa rõ nhãn câu tiếp**, đồng thời giữ câu mất ACK tương ứng ở bảng. Các lời này và lỗi ACK phải được ưu tiên trước câu **“Đang chờ hỏi câu đã đánh dấu…”** khi ô chọn khác thẻ đã xác nhận. Không xóa snapshot của lượt đã mở hoặc tự coi nhãn cũ đã bị bỏ chỉ để đổi chữ hiển thị.

Sau `speech_start`, nhãn chờ dùng hết: hiện **Chưa đánh dấu** cho câu tiếp, giữ nhãn trên đúng lượt đã nhận; revision cùng lượt không tiêu thụ lần nữa. Lượt bị bỏ không tự gắn lại; xác nhận mới tạo attempt mới. Không đoán lý do “chưa nghe rõ” nếu chỉ biết lượt bị bỏ. Bỏ nhãn không xóa lịch sử/tiền. **UNMARKED** là thiếu nhãn để chấm theo thẻ, không tự đánh sai nội dung hoặc cộng vào 30 thẻ; năm lượt phụ cũng không cộng vào 30 thẻ.

Chỉ báo đã chép sau clipboard thành công; hiện ô JSON chọn sẵn thì hướng dẫn Ctrl+C, không báo đã chép. Không tự lưu file/chmod hoặc text vào log vận hành. Chủ dự án dán vào file 0600 QA tạo sẵn; chép không chứng minh câu trợ lý đã phát đủ. **Không hướng dẫn tải lại/đóng trang khi lỗi đánh dấu**, vì hội thoại còn trong RAM. [Kịch bản G2 bù](g2-retake.md), [bản chốt/cần kiểm](t5.83-card-mark-draft.md).

**Ca kiểm lời khi triển khai:** đặt/clear thành công, ACK sai/mất, đổi lựa chọn chưa xác nhận, speech_start rồi revision, STT loại rồi hỏi lại, kết nối lại, đủ năm loại phụ, UNMARKED, chép thành công/rỗng/clipboard bị chặn. Lần soạn này chỉ docs, chưa chạy các ca; **0đ**.

## 26. UI mới theo L-53 (T5.95)

Chốt chữ cho bốn [artboard đã duyệt](../design/ui-l53/README.md): Main, States, Settings, Mini, bản main được đọc **`1bbd8f5` ngày 23/10/2026**. Chỉ là nội dung cho nhánh UI; **chưa coi UI mới đã gộp hoặc nghiệm thu**. Giữ ID giao diện, tên nút và các câu đang dùng bởi smoke/a11y/T5.83; không đổi mã giao thức từ tài liệu này. Các mô tả mới bổ sung cho trạng thái thật, không phát thành tiếng để lấy mốc độ trễ.

### Dải trạng thái trên hội thoại

| Khi nào hiện | Tiêu đề | Mô tả / thao tác |
|---|---|---|
| Phiên bật, micro sẵn sàng nhận lời (ví dụ Q12 trên PC: 3000 ms) | Đang nghe | Nói xong, im khoảng 3 giây để gửi. Muốn gửi sớm, bấm Gửi ngay. |
| Có lời đang chờ chốt, vẫn còn thời gian nói tiếp | Đang chờ bạn nói tiếp | Bạn có thể nói tiếp; còn {n} giây trước khi gửi. |
| Đúng trạng thái trên, thực sự đang soạn nền | Đang chờ bạn nói tiếp | Trợ lý đang soạn sẵn. Bạn nói tiếp thì bản soạn được bỏ. |
| Âm trả lời đang phát, dùng loa | Đang nói | Bấm Hủy câu trả lời hoặc Esc để ngừng lời này. |
| Âm trả lời đang phát, tai nghe và nói chen sẵn sàng | Đang nói | Bạn có thể nói chen, hoặc bấm Hủy câu trả lời hay Esc. |
| Đã nhận nói chen và xác nhận lời cũ dừng; tai nghe, micro còn bật | Bạn vừa nói chen | Đã ngừng câu trả lời trước. Bạn cứ nói tiếp. |
| Người dùng chủ động tạm dừng nghe | Đã tạm dừng nghe | Lời nói lúc này không thành câu hỏi. Phiên vẫn bật. |

Mô tả Đang nghe ở bảng là ví dụ cho lượt Q12 trên PC 3000 ms; sản phẩm lấy số thật từ máy chủ, không ghi cứng 3 giây. Cấu hình 5000/1500 ms vẫn phải hiện 5/1,5 giây. Không đổi cấu hình hoặc chữ Android từ ví dụ này.

Đếm ngược dùng **“Còn {n} giây”** theo đồng hồ thật, nói tiếp đặt lại như mục 3; không gán số 3 cố định từ artboard. Khi đã chốt nhưng chưa phát, dùng **“Đang chuẩn bị câu trả lời…”** đã có, không tiếp tục mời nói vào lượt cũ. Thiếu quyền micro/kết nối/dừng phiên phải hiện trạng thái tương ứng, không giữ “Đang nghe”. Nút ở trạng thái tạm dừng là **Tiếp tục nghe**.

**Tai nghe/loa:** giữ ô **Tôi đang dùng tai nghe**. Chỉ hiện “Bạn vừa nói chen” khi chức năng nói chen được bật và có sự kiện đúng lượt; không suy từ việc tích ô, mức micro hoặc chữ người dùng gõ. Chưa xác nhận lời cũ đã dừng thì không báo “Đã ngừng”. Dùng loa không hiện trạng thái này; **“Dừng.” / “Thôi.” trong lúc trợ lý nói không được micro nghe**. Hướng dẫn dùng **Hủy câu trả lời/Esc**; sau lời trợ lý nhắc **“Chờ trợ lý nói xong một nhịp rồi hỏi tiếp.”** Khoảng nghỉ tránh vọng hiện tại khoảng 0,3 giây, không đổi lựa chọn tạm dừng nghe. Hai điều kiện này cũng đã bổ sung ở mục 3 và 6.

Giữ câu chỉ cách gửi bằng lời: **“Ngừng một nhịp rồi nói rõ ‘Xong.’, sau đó im; nếu chưa thấy gửi thì bấm Gửi ngay.”** Không hứa nói liền từ xong vào cuối mọi câu đều gửi được.

### Các thẻ ở dải trên

| Nhãn | Giá trị / quy tắc chữ |
|---|---|
| Phiên | Chưa bắt đầu / Đang chạy / Đã dừng, theo trạng thái đã xác nhận. Hết tiền vẫn Đang chạy nếu phiên chưa dừng. |
| Nghe | Đang nghe / Đã tạm dừng nghe. Khi dùng loa đang phát và micro nghỉ tránh vọng, mô tả **Tạm nghỉ khi trợ lý nói** nếu biết trạng thái này; không báo người dùng đã bấm tạm dừng. |
| Nhìn | Chưa chia sẻ cửa sổ / Đã tạm dừng nhìn / Cửa sổ: {tên} / Toàn màn hình: {tên} / Tab trình duyệt: {tên}. Chỉ dùng tên loại khi metadata đã xác định; `browser` dùng **Tab trình duyệt: {tên}**. Chưa rõ thì **Đang chia sẻ — chưa rõ kiểu nguồn**, giữ lời nhắc mục 24/25; không suy loại từ tên cửa sổ hoặc tab. |
| Hồ sơ việc | Chung / Code / Nghiên cứu NestWidget / Viết tài liệu, đúng ID hồ sơ đang áp dụng. |
| Model | Giữ **Theo cài đặt: {tên}** và dấu model/nguồn lượt vừa rồi theo mục 20/23; không lấy ô chưa lưu làm model đang chạy. |
| Chi phí phiên | {số tiền}đ, đúng tổng phiên; phần ước tính/chưa xác định dùng nhãn mục 4/12. |
| Hôm nay | {đã dùng}đ / {trần ngày}đ. Giữ cảnh báo 80%/100% mục 16, gồm tiền chưa xác định/giữ chỗ theo nguồn thật. |

**Ô gõ chữ:** nhãn **Gõ câu hỏi**, nút **Gửi** (hoặc Enter trong ô) để gửi câu đã gõ. **Gửi ngay** là nút riêng để chốt câu nói đang chờ; không đặt tên Gửi ngay cho nút của ô gõ. Giữ hai thao tác rõ cả ở bản đầy đủ và thu gọn.

Trong hội thoại giữ **“Lời nhận dạng có thể sai; kiểm lại tên và số quan trọng.”** Dấu **Có kèm ảnh** chỉ nói lượt có ảnh, không chứng minh hình mới hoặc con trỏ thấy được. Không dùng viewer.html, tên model, mức micro hay số tiền trong bản vẽ làm giá trị cố định.

### Cài đặt

| Phần / nhãn | Câu chốt và giới hạn |
|---|---|
| Điều hướng / nút | Về phiên / Cài đặt / Lưu cài đặt / Về mặc định. Giữ kết quả lưu/chưa áp dụng/lỗi từ mục 15/19. |
| Model trả lời lượt thường | Giữ danh sách, tiền **chỉ phần model**, nguồn tên và lý do chưa dùng được theo mục 19. Đổi model có hiệu lực từ lượt mới; không hứa model nào cũng sẵn sàng. |
| Khi nói “nghĩ kỹ” | Dòng thông tin **Dùng {model theo cấu hình máy chủ}**. Chỉ làm ô chọn nếu server thật có hỗ trợ lưu lựa chọn này; không dựng từ hai tên mặc định trên artboard. |
| Giọng chính (trong máy) | {tên giọng}. Giữ **Theo cấu hình** / **Giọng đang chọn: {tên}** như mục 15; chỉ gọi trong máy khi engine đã xác nhận. |
| Giọng dự phòng / riêng tư | Dùng nguyên đoạn **Thông tin giọng đọc** ở mục 1, xét cả chuỗi thật. Với shop: **Khi dùng giọng trong máy, chữ câu trả lời không gửi ra ngoài để tạo giọng. Khi cần dịch vụ đọc dự phòng của shop, chữ câu trả lời được gửi tới {dịch vụ đọc dự phòng}.** Tên ví dụ: ShopAIKey (gpt-4o-mini-tts). |
| Nút nghe mẫu, sau khi T5.93 gộp/kiểm | Nghe thử / Đang chuẩn bị mẫu… / Đang phát mẫu… / Chưa phát được mẫu giọng. **Mẫu chỉ đọc trong máy, 0đ. Nghe thử chưa đổi giọng đã lưu.** Theo contract voice mục17, không dùng shop/Piper dự phòng cho mẫu; chưa có âm không báo đang phát. |
| Chi phí | Trần mỗi ngày / Đã dùng hôm nay. **Cảnh báo ở 80%. Chạm trần thì phiên vẫn bật nhưng chưa thể trả lời.** Chỉ cho sửa trần nếu server hỗ trợ; không tự tăng 20.000đ từ UI mới. |
| Tự quan sát màn hình | Có thể nhắc khi thấy việc đáng chú ý trong cửa sổ đang chia sẻ. Giữ nút tắt và trạng thái tạm ngừng/quỹ theo mục 8. |
| Nhớ qua các buổi | Bạn yêu cầu tóm tắt, xem và duyệt trước khi lưu theo từng hồ sơ. Không mô tả là tự lưu cuối mọi buổi; giữ xem/sửa/xóa/hết hạn 30 ngày theo mục 9. |
| Quan sát/nhớ: cờ tổng còn tắt trước G2 đạt | Đã duyệt, sẽ bật sau buổi nghiệm thu GĐ2. |
| Quan sát/nhớ: cờ tổng đã mở sau G2 | Đã sẵn sàng. Dùng nút riêng để bật hoặc tắt. Không tự bật từng phiên/hồ sơ. |
| Máy và quyền riêng tư | Giữ máy thức / Lệnh bằng giọng nói; lựa chọn và ghi chú dùng mục 15. Với chế độ `suspend`: **Chỉ chặn tự ngủ; màn hình vẫn có thể tự khóa.** |
| Ghi chú riêng tư | Không tự lưu ảnh màn hình hoặc âm thanh. Nên chỉ chia sẻ một cửa sổ và đóng nội dung riêng tư. Giữ mô tả nơi nhận chữ/hình theo mục 1; không gọi toàn ứng dụng là chạy ngoại tuyến vì giọng đọc ở trong máy. |
| Nhật ký dùng thử | Giữ ô **Hiện khung Nhật ký dùng thử** và hướng dẫn mục 22; không mất lựa chọn này khi đổi bố cục. |
| Phím tắt | Tạm dừng / tiếp tục nghe; Tạm dừng / tiếp tục nhìn; Hủy câu trả lời. **Phím tắt hệ thống cần được gán trong GNOME. Esc dùng khi trang app nhận phím.** Super+Alt+L / Super+Alt+V chỉ là ví dụ nếu chưa xác nhận đã gán. |

Không mặc định nêu mọi giọng là VieNeu/Ngọc Huyền hoặc mọi lượt là Haiku 5.5: lấy cấu hình/nguồn phát thật. Chuỗi chỉ giọng trong máy dùng câu riêng mục 1; đã gửi shop rồi giọng trong máy thắng vẫn giữ dấu gửi chữ. Cờ tắt không thành đã được bật chỉ vì UI có ô chọn.

### Nghe thử — chốt theo T5.93

Nguồn: `2f373ae:docs/contracts/voice.md` mục17, phần voice đã làm, app/UI còn chờ tích hợp. Câu cố định gửi cho nghe thử: **“Xin chào. Đây là giọng đọc bạn đang nghe thử.”** Không dùng nội dung hội thoại làm mẫu. Chỉ khi phiên rảnh, tối đa một lần mỗi 3 giây; không tự bật lại hoặc gọi dịch vụ trả tiền khi mẫu lỗi.

| Tình huống | Câu chốt |
|---|---|
| `busy` | Đang có lượt nói hoặc trả lời. Chờ xong rồi nghe thử. |
| `rate_limited` | Chờ ít nhất 3 giây rồi bấm Nghe thử. |
| `bad_voice` | Giọng này không có trong danh sách. Chọn lại giọng. |
| `no_local_tts` / `tts_local_unavailable` | Giọng trong máy chưa sẵn sàng. Chưa phát được mẫu giọng. |
| `bad_text` / `no_turn` hoặc lỗi khác | Chưa phát được mẫu giọng. |

Dùng **Hủy câu trả lời/Esc** để ngừng mẫu; đợi âm thật mới báo đang phát. Mẫu 0đ không thay lời riêng tư của câu trả lời bình thường: chuỗi trả lời có shop vẫn có thể gửi chữ theo mục1. Không báo “đã đổi giọng” từ kết quả nghe thử.

### Thu gọn nổi

| Vị trí | Câu chốt |
|---|---|
| Nút vào / ra | Thu gọn / Mở rộng |
| Gợi ý Thu gọn | Mở khung điều khiển nhỏ gọn. Phiên vẫn bật. |
| Nhãn trạng thái | Dùng cùng trạng thái và điều kiện tai nghe/loa của bảng trên; không hiện vừa nói chen khi dùng loa. |
| Micro mất hoặc chưa mở lại được khi phiên còn bật | Ô Nghe và mini: **Micro chưa sẵn sàng**; dải: **Micro chưa sẵn sàng.** Khi còn tự thử: **Đang thử mở lại; phiên vẫn bật.** Khi đã ngừng tự thử: **Chưa mở lại được micro. Kiểm tra micro rồi bấm Dừng phiên và Bắt đầu để thử lại.** Không giữ Đang nghe hoặc Đang thử khi trạng thái đó đã hết; không coi là người dùng chủ động tạm dừng. |
| Mẫu Nghe thử ở khung thu gọn | **Đang chuẩn bị mẫu…** khi đang chờ; **Đang phát mẫu…** chỉ khi mẫu đang phát có xác nhận preview. Cùng câu với Cài đặt, không hiện Đang nghe khi micro đang nghỉ vì mẫu. **Hủy** dừng riêng mẫu, giữ phiên; không tự chuyển sang giọng shop khi mẫu lỗi. |
| Chạm trần tiền, `CHU.hetTien` | Đã chạm trần tiền. Phiên vẫn bật nhưng chưa thể trả lời. |
| Không mở được cửa sổ thu gọn, gồm bị trình duyệt chặn | Chưa mở được cửa sổ thu gọn. Kiểm tra quyền mở cửa sổ bật lên cho trang Live Assistant rồi bấm Thu gọn lại. Bạn vẫn có thể dùng trang chính. |
| Câu đầu ở khung thu gọn (lead 17:38) | Nhãn **Câu vừa trả lời**; nội dung là **câu đầu tiên của câu trả lời**, giới hạn **≤160 ký tự**, hiện **tối đa hai dòng**. Giữ chữ thật; nếu câu đầu dài hơn giới hạn thì cắt kèm dấu …, không viết lại nghĩa. Chưa có thì **Chưa có câu trả lời.** Câu bị ngắt giữ dấu **(bị ngắt)**. |
| Hồ sơ / model / tiền | {hồ sơ} · {model thật}; **Phiên {số tiền}đ**, giữ nhãn ước tính/chưa xác định. |
| Ngắt lời | **Hủy câu trả lời**, hoặc nhãn ngắn **Hủy** kèm tên truy cập **Hủy câu trả lời**. Giữ tác dụng khác Dừng phiên. |
| Dừng phiên / nghe | Giữ điều khiển Dừng phiên và Tạm dừng nghe / Tiếp tục nghe hoặc đường mở lại dễ dùng; thu gọn không ngừng nghe/nhìn và không dừng phiên. |

Định nghĩa **câu đầu** theo lead **17:38** là câu đầu tiên của lời trợ lý; cần lấy đúng câu trước khi áp giới hạn 160 ký tự/hai dòng. Dấu **(bị ngắt)** là trạng thái riêng, không xóa để làm vừa trích câu. Đối chiếu câu có nhiều dấu chấm/số khi ghép, không tự viết lại câu cho ngắn.

Hai câu trên chốt theo lead **17:27**, đối chiếu `5933a1b:web/mini-bridge.js` (`CHU.hetTien` ở dòng19, hàm mở cửa sổ ở162–164). Giữ câu trần tiền giống mục16; chỉ hiện khi phiên thực sự bật và chạm trần. Kết quả mở cửa sổ trả null chưa chứng minh lý do bị chặn, nên dùng “Chưa mở được…” thay lời khẳng định nguyên nhân. Lỗi mở khung không tự dừng phiên hoặc mở phiên khác.

Theo kế hoạch T5.94, khung thu gọn dùng cửa sổ phụ cùng trang chính; không gọi là luôn nằm trên mọi ứng dụng khi chưa có hỗ trợ đó trên Firefox. Giữ trang chính mở để điều khiển phiên. Bản vẽ có dạng khung và viên thuốc; cùng trạng thái, tiền và nút phải có cùng nghĩa, không tạo thêm một phiên. Trạng thái mất kết nối/trần tiền/tạm dừng nghe ưu tiên hơn trích câu gần nhất; màu chỉ bổ trợ chữ.

**Kiểm khi triển khai, chưa chạy trong T5.95:** năm trạng thái có chữ đúng, hai chế độ loa/tai nghe, đuôi vọng, cờ quan sát/nhớ trước/sau G2, chuỗi giọng có/không shop, model chưa lưu/khác model thắng, 80%/100%/unknown và thu gọn/mở rộng giữ phiên. Giữ smoke/a11y/đánh dấu thẻ; không coi đọc artboard là nghiệm thu UI thật. **0đ, chỉ docs.**

### Nhật ký sau xác nhận tai nghe/loa (C12)

Chỉ ghi sau ACK `audio_device` của máy chủ. Chọn câu theo cả `headphones` và `barge_in` trong ACK; không suy thiết bị từ riêng `barge_in` hay ô tích chưa được xác nhận. Bảng này chỉ chốt lời hiển thị, không đổi cách bật chức năng hoặc contract.

| `headphones` | `barge_in` | Câu nhật ký |
|---|---|---|
| `true` | `true` | Đang dùng tai nghe: cho phép nói chen. |
| `true` | `false` | Đang dùng tai nghe; nói chen chưa sẵn sàng. |
| `false` | `false` | Dùng loa: không nghe khi trợ lý đang nói. |
| `false` | `true` | Đang dùng loa; máy chủ cho phép nói chen. |

Trường hợp cuối chỉ ghi điều máy chủ xác nhận; không tự đổi các điều kiện hiển thị “Bạn vừa nói chen” hay hướng dẫn dùng loa ở mục 3, 6 và 26.
