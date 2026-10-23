# Câu chữ cho Live Assistant trên Android

**Theo L-53/L-58/L-59, ngày 23/10/2026.** Dùng cho app Kotlin độc lập trên Galaxy A06. Đây là tài liệu câu chữ, **không phải xác nhận tính năng đã chạy hoặc cấp GO gọi API**. Nguồn: [android-plan.md](android-plan.md), [ui-copy.md](ui-copy.md), A2 màn hình `536616c`, A2 giọng `40471fb`/`bbbcd7b` và kết quả lead ghi lúc 22:44.

**Hiện trạng cần giữ rõ:** A2 màn hình không có quyền INTERNET, ảnh chỉ ở RAM; chưa có hội thoại với ShopAIKey. Nhận dạng trên máy có dịch vụ nhưng gói vi-VN chưa sẵn sàng ở lần thử đầu; chất lượng giọng thật chưa nghiệm thu. Google TTS đã tìm được giọng tiếng Việt không cần mạng. Chữ cho bản A3 chỉ hiện sau khi đã nối đúng chức năng, không dùng để hứa A2 đã có.

## 1. Cách dùng câu chữ

- Giữ tên **Live Assistant**, nền/chữ/màu theo L-53; mọi trạng thái có chữ, không chỉ đổi màu. Lời ngắn, tiếng Việt tự nhiên; không nói trợ lý sẽ tự bấm/làm thay.
- Hộp xin quyền do Android hiển thị có chữ riêng theo máy. Bảng dưới là **lời giải thích của app trước khi mở hộp hệ thống**, không yêu cầu sửa chữ Android hoặc giả hộp xin quyền.
- Chỉ xin quyền lúc người dùng bật phần cần quyền đó. Không gộp bốn quyền thành lời hứa “cho toàn quyền điện thoại”. L-59 là phạm vi thử máy của team, không thay đồng ý chia sẻ/nghe trong app.
- Câu khẳng định nhận dạng/giọng đọc trên máy chỉ dùng khi engine, ngôn ngữ và giọng thực tế đã được xác nhận. Không suy từ việc có dịch vụ Google, có nút Tải gói hay đã ưu tiên offline.

## 2. Giải thích trước khi xin quyền

| Phần | Tiêu đề | Nội dung app | Nút chính / nút phụ |
|---|---|---|---|
| Micro | Cho phép dùng micro | Live Assistant cần micro để nghe câu hỏi khi bạn bật nghe. Bạn có thể tạm dừng nghe hoặc Dừng phiên bất cứ lúc nào. | Cho phép micro / Để sau |
| Chia sẻ | Chọn một ứng dụng để chia sẻ | Chọn ứng dụng bạn muốn trợ lý xem trong hộp thoại Android. Chỉ nội dung bạn đồng ý chia sẻ mới được dùng để trả lời. | Chọn ứng dụng / Để sau |
| Khung nổi | Cho phép khung nổi | Hiện khung điều khiển Live Assistant trên ứng dụng khác để xem trạng thái và dừng nhanh. Quyền này không tự bật micro hoặc chia sẻ hình. | Mở cài đặt khung nổi / Để sau |
| Thông báo | Cho phép thông báo phiên | Hiện trạng thái phiên để bạn biết khi nào trợ lý đang nghe hoặc xem. | Cho phép thông báo / Để sau |

Với chia sẻ, nhắc ngay trước hộp hệ thống: **“Ưu tiên chọn một ứng dụng thay vì toàn màn hình.”** Giao diện hệ thống có thể dùng chữ “Một ứng dụng”; người dùng tự chọn đúng app, không có app được chia sẻ sẵn. Chọn nguồn không tự cho phép bấm hoặc điều khiển app đó.

Với khung nổi: **“Trong Cài đặt Android, bật quyền cho Live Assistant rồi quay lại.”** Không đưa người dùng tới quyền của app khác hoặc yêu cầu mở ảnh, danh bạ hay tệp cá nhân.

| Khi chưa có quyền / quyền bị thu hồi | Câu dùng |
|---|---|
| Chưa cấp micro | Chưa có quyền micro. Bấm Cho phép micro để bật nghe. |
| Micro bị thu hồi hoặc không mở được | Micro chưa sẵn sàng. Kiểm tra quyền micro của Live Assistant rồi thử lại. |
| Người dùng hủy hộp chia sẻ | Chưa chia sẻ ứng dụng. Bạn có thể chọn lại khi cần trợ lý xem. |
| Android dừng nguồn chia sẻ | Chia sẻ đã dừng. Chọn lại ứng dụng nếu muốn trợ lý tiếp tục xem. |
| Chưa cho khung nổi | Chưa bật khung nổi. Bạn vẫn có thể mở Live Assistant để dùng các điều khiển đã có. |
| Chưa cho thông báo | Thông báo của Live Assistant đang tắt. Bạn có thể bật trong Cài đặt để theo dõi phiên. |

Không báo “Đang nghe” khi chưa có micro, “Đang xem” khi chưa có nguồn hoặc “Khung nổi đã bật” chỉ vì vừa mở Cài đặt. Không suy từ việc từ chối thông báo rằng phiên/micro đã dừng; hiển thị theo trạng thái thật. Nút Để sau không đổi thành đồng ý.

## 3. Tải gói tiếng Việt và chọn giọng trong máy

| Mốc | Câu / nhãn |
|---|---|
| Nút tải | Tải gói nhận giọng tiếng Việt |
| Giải thích trước tải | Cần tải gói tiếng Việt để Google nhận giọng ngay trên điện thoại. Việc tải dùng mạng qua dịch vụ Google; chỉ bật nghe khi đã kiểm tra gói trên máy sẵn sàng. |
| Đang tải, có số thật | Đang tải gói tiếng Việt: {phần trăm}%. |
| Dịch vụ chưa báo tiến độ | Đang chờ dịch vụ Google tải gói tiếng Việt… |
| Dịch vụ báo tải xong, chưa kiểm lại | Đã tải xong. Đang kiểm tra nhận giọng tiếng Việt trên máy… |
| Đã xác nhận gói và bộ nhận dạng trên máy | Nhận giọng tiếng Việt trên máy đã sẵn sàng. |
| Chưa có gói / chưa kiểm được | Chưa xác nhận được gói tiếng Việt trên máy. Chưa bật nghe; kiểm tra kết nối rồi thử lại. |
| Thiết bị không hỗ trợ đường trên máy | Máy này chưa hỗ trợ nhận giọng tiếng Việt trên máy. Chưa bật nghe; cần chọn cách nhận giọng khác. |
| Tải lỗi | Chưa tải được gói tiếng Việt. Kiểm tra mạng rồi thử lại. |
| Nhãn giọng | Giọng Google trên máy: {tên giọng} |
| Nút đọc mẫu | Nghe thử |
| Đang chuẩn bị mẫu / đang phát thật | Đang chuẩn bị mẫu… / Đang phát mẫu… |
| Chưa xác nhận giọng offline | Giọng này chưa được xác nhận dùng không cần mạng. Chọn một giọng đã tải về máy. |
| Không đọc được bằng giọng trong máy | Chưa dùng được giọng trong máy. Kiểm tra gói giọng tiếng Việt rồi thử lại. |

Bước tải gói không phải quyền gửi âm thanh lên dịch vụ nhận dạng trực tuyến. **Không tự rơi sang nhận dạng mạng của Google hoặc STT shop** khi thiếu gói. Phương án nhận dạng khác cần quyết định về dữ liệu/chi phí, không đổi âm thầm câu riêng tư. Không báo chắc nhận giọng đúng hoặc giữ được luật im lặng 5 giây của máy tính: Android có thể tự chốt câu, phần đó còn phải đo.

## 4. Câu riêng tư theo đường xử lý thật

### Bản hội thoại A3: nhận dạng và giọng Google đều trên máy

Chỉ dùng đoạn sau khi đúng cả hai điều kiện trên và đã nối model trả lời:

> Khi gói tiếng Việt đã sẵn sàng, Google nhận giọng ngay trên điện thoại; âm thanh không được gửi đi để nhận dạng. Giọng Google đã tải cũng đọc câu trả lời trong máy. Chữ câu hỏi và hình cần thiết từ phần bạn đã chọn chia sẻ được gửi tới ShopAIKey để tạo câu trả lời. Live Assistant không lưu ảnh màn hình thành tệp hay vào album.

Tải gói/giọng ban đầu cần mạng; “trên máy” mô tả đường nhận dạng/đọc sau khi đã sẵn sàng, **không có nghĩa toàn app không dùng mạng**. Với app chưa xác nhận chế độ nhận dạng, dùng câu **“Nhận giọng trên máy chưa sẵn sàng.”**, không thay bằng câu khẳng định âm thanh không rời máy.

### Khi có giọng dự phòng của shop

Chỉ thêm nếu bản thật có tầng đó và được phép dùng:

> Khi dùng giọng dự phòng của ShopAIKey, chữ câu trả lời cũng được gửi tới dịch vụ này để đọc.

Thông báo đúng lúc bắt đầu thử tầng dự phòng: **“Đang thử giọng dự phòng của ShopAIKey.”** Khi đã xác nhận phát: **“Lượt này dùng giọng dự phòng của ShopAIKey.”** Tiền vẫn nằm trong quỹ chung của bản đo; không ghi “miễn phí” hoặc “tiền tính riêng”. Không khẳng định giọng trong máy đã lỗi chỉ vì tầng dự phòng được mở. Chưa có tầng dự phòng thì không hiện câu này.

### Bản thử A2 chưa nối ShopAIKey

> Bản thử A2 chỉ giữ hình đang chia sẻ trong bộ nhớ, không lưu ảnh và không gửi hình tới ShopAIKey. Nhận dạng và giọng đọc đang được kiểm tra trên điện thoại; chưa có câu trả lời từ model.

Chỉ dùng phần nhận dạng/đọc khi bản A2 đã ghép phần giọng; bản chỉ có chụp màn hình dùng câu đầu. Không bê “không gửi hình đi” sang A3 có model thật.

**Chữ ngắn trong Cài đặt:** Nhận giọng: Google trên máy, sau khi tải gói tiếng Việt · Giọng đọc: Google offline · Trả lời: ShopAIKey · Ảnh màn hình: không lưu. Mỗi nhãn lấy từ trạng thái thực; phần chưa sẵn sàng ghi rõ chưa sẵn sàng, không dùng giá trị mẫu làm thật. Tên dịch vụ không kèm key, header hoặc thông tin tài khoản trong thông báo/log.

## 5. Cảnh báo chọn cả màn hình

| Trường hợp đã được xác nhận | Câu dùng / thao tác |
|---|---|
| Người dùng chọn toàn màn hình | **Bạn đang chia sẻ toàn màn hình. Nội dung đang hiện, kể cả thông tin riêng nếu xuất hiện, có thể được gửi cho trợ lý. Nên chọn chỉ một ứng dụng.** Nút: Chọn lại ứng dụng / Giữ lựa chọn này. |
| Chưa xác nhận được phạm vi | **Chưa xác nhận được bạn đang chia sẻ một ứng dụng hay toàn màn hình. Hãy kiểm tra lựa chọn trong hộp chia sẻ của Android.** Nút: Chọn lại ứng dụng. |
| Nguồn một app đã xác nhận | Đang chia sẻ ứng dụng: {tên nếu có}. Không có tên thì chỉ ghi Đang chia sẻ một ứng dụng. |
| Nguồn cả màn hình đã xác nhận | Đang chia sẻ toàn màn hình. |

Không suy “toàn màn hình” từ tên track, kích thước ảnh hoặc việc khung nổi đang hiện. Nếu bản chưa nhận được metadata đủ tin cậy, dùng câu **chưa xác nhận**, không dựng bộ phát hiện giả. Cảnh báo không tự đổi nguồn, mở app khác hoặc lấy thêm quyền. Quyền chia sẻ do người dùng đồng ý trong hộp Android; lời nhắc không tạo thêm quyền hoặc tự chặn nguồn đã được đồng ý. Khung nổi không phải bằng chứng đã chia sẻ một app.

## 6. Thông báo phiên và điều khiển tối thiểu

**L-53:** giữ chữ quen thuộc ở bản chính/khung nổi; chỉ có lựa chọn thật mới hiện nút. Các câu nói chen chỉ dùng khi đã xác nhận khả năng nói chen trên đúng thiết bị, không suy từ quyền micro hoặc việc cắm tai nghe.

| Phần | Câu / nhãn |
|---|---|
| Kênh thông báo | Phiên Live Assistant |
| Tiêu đề thông báo | Live Assistant đang hoạt động |
| Chỉ nghe, đã có micro và bộ nhận dạng | Đang nghe câu hỏi. |
| Có nhìn nhưng đã tạm dừng nghe | Đang xem phần bạn đã chia sẻ; đã tạm dừng nghe. |
| Nghe và nhìn đều bật | Đang nghe và xem phần bạn đã chia sẻ. |
| Chuẩn bị / phát lời thật | Đang chuẩn bị câu trả lời… / Đang nói… |
| Micro hoặc nhận dạng chưa sẵn sàng | Chưa sẵn sàng để nghe. |
| Nút trong thông báo, khi đã nối chức năng | Mở Live Assistant / Dừng phiên |
| Phiên | Bắt đầu / Dừng phiên |
| Nghe | Tạm dừng nghe / Tiếp tục nghe |
| Nhìn | Tạm dừng nhìn / Tiếp tục nhìn / Dừng chia sẻ |
| Đang phát câu trả lời | Hủy câu trả lời |
| Khung nổi | Bật khung nổi / Tắt khung nổi / Mở Live Assistant |

**Tắt khung nổi** chỉ ẩn khung, không tự kết thúc phiên. **Hủy câu trả lời** dừng lời hiện tại, giữ phiên. **Dừng chia sẻ** dừng nguồn hình; không ngụ ý micro đã tắt. **Dừng phiên** là thao tác kết thúc nghe/nhìn/phát và chặn lượt trả tiền mới; nếu Android chưa thực hiện đủ thì chưa dùng câu “Phiên đã dừng”. Bản A2 chỉ có chụp hình giữ nút **Dừng chụp**, không đổi thành Dừng phiên để hứa tắt cả phần chưa có.

## 7. Rà trước khi đưa lên app

Frontend/voice đối chiếu quyền bị từ chối/thu hồi, hủy chọn nguồn, khung nổi chưa có quyền, thông báo tắt, gói vi-VN chưa tải/xong nhưng chưa kiểm, giọng đòi mạng và bản A2/A3. Khi hiện đoạn riêng tư A3 phải chứng minh đường STT trên máy, giọng offline, nơi nhận ShopAIKey và không ghi ảnh; thiếu bằng chứng giữ câu chưa sẵn sàng. Không dùng lời xin quyền để cấp GO API.

**Chưa kiểm trong lần soạn:** hộp quyền/nguồn thật trên A06, bản ghép micro+capture+thông báo+khung nổi, chất lượng STT vi-VN sau tải và hành vi nói chen. Chỉ đọc nguồn/viết docs, **0đ**; không build/cài APK, dùng adb/SDK/GPU/micro, mở app, đọc dữ liệu riêng hoặc gọi API. L-59 không được dùng làm lý do đọc nội dung app/tài khoản cá nhân.
