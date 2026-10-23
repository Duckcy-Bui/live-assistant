# Câu chữ cho Live Assistant trên Android

**Theo L-53/L-58/L-59, ngày 23/10/2026.** Dùng cho app Kotlin độc lập trên Galaxy A06. Đây là tài liệu câu chữ, **không phải xác nhận tính năng đã chạy hoặc cấp GO gọi API**. Nguồn: [android-plan.md](android-plan.md), [ui-copy.md](ui-copy.md), A2 màn hình `536616c`, A2 giọng `40471fb`/`bbbcd7b` và kết quả lead ghi lúc 22:44.

**Hiện trạng cần giữ rõ:** A2 màn hình không có quyền INTERNET, ảnh chỉ ở RAM; chưa có hội thoại với ShopAIKey. Nhận dạng trên máy có dịch vụ và hỗ trợ tiếng Việt, nhưng gói vi-VN chưa cài ở lần thử đầu (installed chỉ có en-US); chưa đo được chất lượng STT tiếng Việt. Google TTS có 11 giọng tiếng Việt đã cài: 6 không cần mạng, 5 cần mạng; bản A2 chỉ dùng nhóm không cần mạng. Chữ cho bản A3 chỉ hiện sau khi đã nối đúng chức năng, không dùng để hứa A2 đã có.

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
| Đã thấy gói cài trên máy, chưa kiểm câu thử | Đã có gói tiếng Việt. Cần kiểm tra nhận giọng trên máy. |
| Gói đã cài; người dùng đã bật nghe, có quyền micro, chưa nhận được câu thử | Nói một câu để kiểm tra nhận giọng trên máy. |
| Đã xác nhận gói/bộ nhận dạng và nhận được một câu thử | Nhận giọng tiếng Việt trên máy đã sẵn sàng. |
| Có hỗ trợ nhưng chưa cài gói | Chưa có gói tiếng Việt trên máy. Bấm Tải gói nhận giọng tiếng Việt. |
| Không đọc được trạng thái gói | Chưa xác nhận được gói tiếng Việt trên máy. Chưa bật nghe. |
| Thiết bị không hỗ trợ đường trên máy | Máy này chưa hỗ trợ nhận giọng tiếng Việt trên máy. Chưa bật nghe; cần chọn cách nhận giọng khác. |
| Tải lỗi | Chưa tải được gói tiếng Việt. Kiểm tra mạng rồi thử lại. |
| Nút khi dịch vụ nhận giọng ngắt hoặc lỗi nghe cần người dùng thử lại | Thử lại |
| Khóa nhận dạng đang do phiên nghe/lượt thử khác giữ (`nhan_dang_dang_ban`) | Bộ nhận giọng đang được dùng ở màn khác. Kết thúc phiên nghe hoặc lượt thử ở đó rồi bấm Thử lại. |
| Nhãn nhóm giọng | Giọng Google trên máy |
| Tên hiển thị trong danh sách | Giọng {n}, ví dụ Giọng 1…Giọng 6 trên A06 đã đo; không hiện mã như vi-vn-x-gft-local làm tên chính. |
| Nút đọc mẫu | Nghe thử |
| Đang chuẩn bị mẫu / đang phát thật | Đang chuẩn bị mẫu… / Đang phát mẫu… |
| Chưa xác nhận giọng offline | Giọng này chưa được xác nhận dùng không cần mạng. Chọn một giọng đã tải về máy. |
| Không đọc được bằng giọng trong máy | Chưa dùng được giọng trong máy. Kiểm tra gói giọng tiếng Việt rồi thử lại. |

Chốt bổ sung theo lead/frontend **23:52**, bản `ee6a8f5`: lời mời nói một câu chỉ hiện khi người dùng đã bật nghe và quyền micro cho phép. Chưa nhận được câu thử thì chưa dùng câu “Nhận giọng tiếng Việt trên máy đã sẵn sàng.” Nút **Thử lại** dùng lại đường nhận dạng trên máy theo quyền và lựa chọn nghe hiện có, không tự chuyển sang nhận dạng mạng hoặc khẳng định lỗi đã hết.

Chốt mã `nhan_dang_dang_ban` theo lead **23:58**, nguồn khóa chung `99dd68d`: dùng câu riêng ở bảng trên, không đổi thành lỗi mạng, thiếu gói hoặc thiếu quyền micro. Khóa có thể còn được giữ khi phiên kia tạm dừng nghe; vì vậy không hứa chờ hết một câu là dùng được. Người dùng kết thúc phiên nghe/lượt thử giữ khóa rồi bấm **Thử lại**; app không tự dừng phần đang dùng khóa hoặc mở nhận dạng chạy chồng.

### Ánh xạ trạng thái cho frontend — không hiển thị tên API như lời lỗi

Theo review la-voice và lead chốt **23:12**. `checkRecognitionSupport` phải trả kết quả hợp lệ; lỗi đọc trạng thái đi vào câu chưa xác nhận, không tự coi là máy không hỗ trợ.

| Sự kiện/điều kiện | Dùng câu ở bảng trên / bước tiếp |
|---|---|
| `isOnDeviceRecognitionAvailable=false` | Máy này chưa hỗ trợ nhận giọng tiếng Việt trên máy. Chưa bật nghe; cần chọn cách nhận giọng khác. |
| Có tiếng Việt trong `installed_on_device` | Đã có gói; kiểm một câu khi người dùng cho bật micro/nghe. Chỉ báo đã sẵn sàng sau khi nhận dạng được câu thử; không bật micro ngầm vì tải xong. |
| Chưa cài, có tiếng Việt trong `pending_on_device` | Đang chờ dịch vụ Google tải gói tiếng Việt… |
| Chưa cài/chưa pending, chỉ có tiếng Việt trong `supported_on_device` | Chưa có gói tiếng Việt trên máy. Bấm Tải gói nhận giọng tiếng Việt. |
| Kết quả hợp lệ nhưng không có tiếng Việt trong các nhóm trên | Máy này chưa hỗ trợ nhận giọng tiếng Việt trên máy. Chưa bật nghe; cần chọn cách nhận giọng khác. |
| Không kiểm được hỗ trợ / API trả lỗi | Chưa xác nhận được gói tiếng Việt trên máy. Chưa bật nghe. |
| `triggerModelDownload.onProgress` | Đang tải gói tiếng Việt: {phần trăm}%. |
| `triggerModelDownload.onScheduled` | Đang chờ dịch vụ Google tải gói tiếng Việt… |
| `triggerModelDownload.onSuccess` | Đã tải xong. Đang kiểm tra nhận giọng tiếng Việt trên máy…; gọi lại checkRecognitionSupport rồi theo bước kiểm câu thử. Không báo sẵn sàng ngay từ callback tải xong. |
| `triggerModelDownload.onError` | Chưa tải được gói tiếng Việt. Kiểm tra mạng rồi thử lại. |

**Lỗi nhận dạng khi thiếu gói:** A2 `40471fb` ghi `language_unavailable` ở 17 câu và `server_disconnected` ở 16/33 câu; chưa có gói không phải bằng chứng mất mạng. Nếu trạng thái hiện tại xác nhận thiếu gói, dùng chung **“Chưa có gói tiếng Việt trên máy. Bấm Tải gói nhận giọng tiếng Việt.”** cho cả hai lỗi; không dịch `server_disconnected` thành “mất kết nối mạng”. Khi đã có gói hoặc chưa biết nguyên nhân, dùng **“Dịch vụ nhận giọng trên máy vừa ngắt. Thử lại.”**, không tự khẳng định thiếu gói. Chỉ câu **Tải lỗi** mới hướng dẫn kiểm tra mạng.

**Danh sách giọng:** chỉ liệt kê giọng có `isNetworkConnectionRequired=false` và **không có** `KEY_FEATURE_NOT_INSTALLED`. Trên A06 đã đo có sáu giọng đủ điều kiện: hiển thị **Giọng 1…Giọng 6**, giữ mapping ổn định tới mã giọng thật để áp dụng/ghi log, không in mã kỹ thuật làm tên chính. Không liệt kê giọng `*-network`; A2 không có INTERNET, chọn chúng có thể lỗi, không phải tự rơi sang mạng. Số giọng ở máy khác hoặc sau thay đổi gói phải lấy từ danh sách đã kiểm, không dựng đủ sáu giọng nếu thiếu.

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
| Ô Nghe tạm nghỉ để không nhận tiếng trợ lý qua loa | Tạm nghỉ khi trợ lý nói |
| Thông báo phiên/nghe | Chạm để Mở Live Assistant; nút Dừng phiên. Nội dung theo trạng thái nghe/nói thật ở trên. |
| Thông báo chia sẻ hình | Nội dung phạm vi chia sẻ theo mục 5; chạm để Mở Live Assistant; nút Dừng chia sẻ. |
| Phiên | Bắt đầu / Dừng phiên |
| Nghe | Tạm dừng nghe / Tiếp tục nghe |
| Nhìn | Tạm dừng nhìn / Tiếp tục nhìn / Dừng chia sẻ |
| Đang phát câu trả lời | Hủy câu trả lời |
| Khung nổi | Bật khung nổi / Tắt khung nổi / Mở Live Assistant |

Thông báo chia sẻ và thông báo phiên giữ đúng phạm vi điều khiển: **Dừng chia sẻ** không tự tắt micro; **Dừng phiên** dừng cả phiên. “Tạm nghỉ khi trợ lý nói” là nghỉ nghe trong lúc phát, không phải người dùng đã bấm Tạm dừng nghe và không hứa nghe được lệnh nói lúc đó. Lỗi `insufficient_permissions` giữ câu micro chưa sẵn sàng ở mục 2, không đổi thành lỗi mạng.

**Tắt khung nổi** chỉ ẩn khung, không tự kết thúc phiên. **Hủy câu trả lời** dừng lời hiện tại, giữ phiên. **Dừng chia sẻ** dừng nguồn hình; không ngụ ý micro đã tắt. **Dừng phiên** là thao tác kết thúc nghe/nhìn/phát và chặn lượt trả tiền mới; nếu Android chưa thực hiện đủ thì chưa dùng câu “Phiên đã dừng”. Bản A2 chỉ có chụp hình giữ nút **Dừng chụp**, không đổi thành Dừng phiên để hứa tắt cả phần chưa có.

### 6.1. A3 dùng câu trả lời mẫu — chưa nối model

Chốt theo giao việc lead/frontend **23:44**, đối chiếu mã tại `c7123f7` (nhánh `la-android-a3-ui`). Chỉ áp dụng cho bản dùng `TraLoiMau`, chưa gọi model hoặc gửi hình đi; không thay đoạn riêng tư của bản A3 đã nối ShopAIKey ở mục 4.

| Vị trí / điều kiện | Câu chốt |
|---|---|
| Chú thích thường trực ở ô Bản thử (`BAN_THU`) | Bản thử A3 dùng câu trả lời mẫu, chưa nối model. Hình chỉ giữ trong bộ nhớ, không gửi đi. |
| Nút chạy mẫu (`NUT_THU`) | Thử một lượt trả lời mẫu |
| Nhãn câu hỏi do nút thử tạo (`CAU_HOI_MAU`) | Câu hỏi mẫu của bản thử |
| Chữ hiện và đọc bằng giọng trong máy (`TraLoiMau.CAU`) | Đây là câu trả lời mẫu. Bản thử chưa nối model nên chưa xem nội dung bạn chia sẻ. Bấm Hủy câu trả lời để ngừng đọc. |
| Bốn tiêu đề ô | Nghe / Nhìn / Khung nổi / Bản thử |
| Sau khi bấm Dừng phiên, còn chờ nguồn hình hoặc phần khác xác nhận dừng | Đang dừng… |
| Nghe, nhìn và phát đã dừng; đã chặn lượt mới | Đã dừng |

**Không dùng “Đang chạy” cho khoảng đang dừng.** Nếu nguồn chưa xác nhận dừng thì giữ “Đang dừng…”, không tự đổi thành “Đã dừng” vì hết thời gian chờ. Câu này chỉ tả việc đang thực hiện, không thay xử lý lỗi dừng ở mã.

Các nhãn **Chưa bắt đầu / Đang nghe / Đang nói / Bạn vừa nói chen / Đã tạm dừng nghe** dùng theo trạng thái thật ở mục 6 và bản chính. “Bạn vừa nói chen” chỉ hiện khi đã nhận nói chen và ngừng phát đúng lượt. Với mẫu, “Đang nói” chỉ là đang đọc câu có sẵn; ô Bản thử phải giữ chú thích, không tạo cảm giác model đang trả lời theo hình. “Nhìn” cho biết đang lấy hình được chia sẻ, không khẳng định model đã hiểu hình.

Nút thử không tự cấp quyền hoặc bật phiên/nghe/chia sẻ ngoài hành động người dùng đã chọn. Lượt mẫu phải phân biệt được với câu người dùng nói và câu trả lời model; không dùng độ trễ hoặc tiền 0đ của mẫu làm số nghiệm thu A3/A4 trả tiền. Khi nối model thật, bỏ chú thích/câu mẫu và dùng đoạn riêng tư đúng đường xử lý tại mục 4.

### 6.2. NHÁP — lỗi trả lời Android, chờ bảng mã đóng của la-brain

Theo lead **00:05 ngày 24/10**, sau review frontend V2/T2 cho client `0f0a948`. Đây là **nháp câu hiển thị**, chưa là bảng mã giao thức đã chốt. La-brain cần gửi danh sách mã, lý do trần tiền, giai đoạn gửi và kết quả giữ chỗ; frontend mới ánh xạ chính xác. Tên trong cột đầu chỉ là mã đã thấy ở bản này hoặc tình huống cần mã, không tự đặt mã mới.

| Mã / tình huống — chờ khớp bảng đóng | Câu người dùng thấy |
|---|---|
| `budget_denied`, chưa có lý do trần cụ thể | Quỹ còn lại không đủ cho câu trả lời mới. Phiên vẫn bật. |
| `budget_denied`, xác nhận vướng trần ngày | Quỹ hôm nay không còn đủ cho câu trả lời mới. Phiên vẫn bật. |
| `budget_denied`, xác nhận vướng trần giờ | Quỹ trong giờ này không còn đủ cho câu trả lời mới. Phiên vẫn bật. |
| `key_unavailable` — không lấy được key trước gửi | Chưa lấy được key cho dịch vụ trả lời. Nhờ team kiểm tra cấu hình key. |
| `invalid_key` — key không hợp lệ ở bước kiểm trong app | Key cho dịch vụ trả lời chưa hợp lệ. Nhờ team kiểm tra lại. |
| HTTP lỗi từ shop, ví dụ `http_401`, `http_429`, `http_503` | Dịch vụ trả lời báo lỗi. Chưa trả lời được câu này. |
| `not_sse` — dịch vụ trả về sai dạng dữ liệu cần dùng | Dịch vụ trả lời gửi dữ liệu chưa đọc được. Chưa trả lời được câu này. |
| `first_text_timeout` — chưa nhận được chữ đầu trong hạn chờ | Dịch vụ trả lời chậm. Chưa có câu trả lời cho lượt này. |
| Tổng thời gian chờ hết trước khi có chữ; tên hiện có `total_turn_timeout` | Đã hết thời gian chờ mà chưa có câu trả lời. |
| Tổng thời gian chờ hết sau khi đã có chữ; tên hiện có `total_after_text_timeout` | Câu trả lời chưa xong đã hết thời gian chờ. Phần đã nhận có thể chưa đủ. |
| Model kết thúc nhưng không có chữ trả lời; **chưa có mã rỗng được chốt** | Dịch vụ chưa trả về nội dung trả lời. Câu hỏi này chưa được trả lời. |
| Mạng lỗi trước khi gửi nội dung; **chờ mã và bằng chứng chưa gửi** | Chưa kết nối được dịch vụ trả lời. Yêu cầu này chưa được gửi nên không phát sinh tiền. |

**Trần tiền:** chọn câu ngày/giờ từ lý do có cấu trúc do brain cung cấp, không suy từ chữ lỗi hoặc số đã làm tròn trên màn hình. Nếu vướng quỹ GO hoặc chưa rõ trần nào, dùng câu quỹ chung. “Phiên vẫn bật” chỉ hiện khi phiên thực sự còn bật; nếu đã dừng thì bỏ câu đó, không khẳng định phiên được mở lại. Không tự nâng trần, hứa tự trả lời lại hoặc hứa sang giờ/ngày mới được chạy khi chưa có GO.

**Tiền theo từng yêu cầu:** lỗi trước gửi chỉ ghi không phát sinh tiền khi brain xác nhận chưa gửi nội dung và khoản giữ chỗ, nếu có, đã được chốt 0đ. Chỉ nối phần “Yêu cầu này chưa được gửi nên không phát sinh tiền.” sau khi có bằng chứng đó; không suy từ lỗi mạng chung, không lấy lỗi một yêu cầu làm 0đ cho cả lượt có nhiều yêu cầu. Khi không rõ đã gửi chưa, dùng **“Kết nối tới dịch vụ trả lời bị lỗi. Chưa trả lời được câu này.”** và giữ tiền chưa xác định.

Với HTTP lỗi, sai dạng dữ liệu, timeout hoặc câu rỗng **sau gửi**, không hứa 0đ/hoàn tiền. Nếu khoản đó chưa xác định, dòng tiền dùng **“Chưa xác định được tiền của yêu cầu đã gửi.”**; có số đã chốt thì hiển thị số thực. Ngừng phát/chờ câu trả lời không tự hủy việc đọc nốt số liệu tiền theo L-36/L-52.

**Giữ câu và quyền riêng tư:** phần chữ đã nhận ở lỗi sau chữ được giữ với dấu chưa hoàn chỉnh, không tự đọc lại hoặc gửi lại câu hỏi. Hủy/Dừng phiên do người dùng không biến thành lỗi shop. Không hiện mã nội bộ, exception, nội dung HTTP, key, URL kèm thông tin xác thực hoặc hướng dẫn chép key vào chat. Hai câu lỗi key không tự suy ra vị trí nút Cài đặt chưa có trong bản Android. Nút **Thử lại** nhận giọng ở mục 3 không tự dùng làm nút gửi lại yêu cầu trả tiền.

**Còn chờ để bỏ nhãn NHÁP:** la-brain chốt mã từ chối ngay lúc bắt đầu (`StartRejected`) và lỗi sau khi đã bắt đầu; phân rõ key kiểm trong app với shop từ chối xác thực, HTTP, mạng trước/sau gửi, hết hạn trước/sau chữ và rỗng. Đặc biệt không suy chỉ từ HTTP 401 rằng key sai, hoặc từ HTTP 429 rằng trần ngày/giờ trong app đã hết. Frontend/QA đối chiếu fixture cùng mã/giai đoạn/số tiền; chưa có bằng chứng Android thật từ lần soạn này.

## 7. Rà trước khi đưa lên app

Frontend/voice đối chiếu quyền bị từ chối/thu hồi, hủy chọn nguồn, khung nổi chưa có quyền, thông báo tắt, gói vi-VN chưa tải/xong nhưng chưa kiểm, giọng đòi mạng và bản A2/A3. Khi hiện đoạn riêng tư A3 phải chứng minh đường STT trên máy, giọng offline, nơi nhận ShopAIKey và không ghi ảnh; thiếu bằng chứng giữ câu chưa sẵn sàng. Không dùng lời xin quyền để cấp GO API.

**Chưa kiểm trong lần soạn:** hộp quyền/nguồn thật trên A06, bản ghép micro+capture+thông báo+khung nổi, chất lượng STT vi-VN sau tải và hành vi nói chen. Chỉ đọc nguồn/viết docs, **0đ**; không build/cài APK, dùng adb/SDK/GPU/micro, mở app, đọc dữ liệu riêng hoặc gọi API. L-59 không được dùng làm lý do đọc nội dung app/tài khoản cá nhân.
