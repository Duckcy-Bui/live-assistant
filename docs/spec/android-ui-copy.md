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

### 3.1. Hai chế độ nhận giọng theo L-61

Chốt theo lead **10:44 ngày 24/10**. Khi cắm cáp tới máy tính của chủ dự án, dùng Whisper trên máy tính; khi dùng riêng điện thoại, dùng Google trên điện thoại. Đây là câu cho chức năng đang được nối, chưa phải kết quả đo hoặc xác nhận đã sẵn sàng.

| Vị trí / trạng thái | Câu chốt |
|---|---|
| Nhãn nhóm | Nhận giọng |
| Chế độ cáp | Qua máy tính (cần cắm cáp) |
| Giải thích chế độ cáp | Dùng Whisper trên máy tính của bạn để nhận giọng. Giữ điện thoại cắm cáp vào máy tính khi dùng. |
| Chế độ không cáp | Trên điện thoại |
| Giải thích chế độ điện thoại | Không cần cáp. Có thể nhận sai nhiều hơn, nhất là từ kỹ thuật. |
| Đã xác nhận đường nhận giọng qua cáp | Nhận giọng qua máy tính |
| Đã xác nhận đường nhận giọng Google trên điện thoại | Nhận giọng trên điện thoại |
| Đang kiểm đường cáp, chưa sẵn sàng | Đang kiểm tra nhận giọng qua cáp… |
| Chưa kết nối được đường cáp | Chưa kết nối nhận giọng qua cáp. Kiểm tra cáp và máy tính. |

Nhãn chế độ phải theo đường nhận giọng đang dùng thật, không chỉ theo việc phát hiện có cáp. Khi mất cáp hoặc chuyển chế độ, cập nhật nhãn và câu riêng tư theo đường đã xác nhận; chưa sẵn sàng thì không báo “Đang nghe”. Không âm thầm dùng nhận dạng qua mạng ngoài hoặc shop. Mốc 46% WER ở 5 câu kỹ thuật là chẩn đoán của lần đọc ngắn, không phải mức sai cố định hoặc kết quả WER A4.

## 4. Câu riêng tư theo đường xử lý thật

### Bản hội thoại A3 qua cáp: Whisper trên máy tính, giọng Google trên điện thoại

Chỉ dùng sau khi xác nhận đường cáp tới máy tính của chủ dự án, Whisper xử lý trong máy tính và giọng Google đọc trong điện thoại:

> Âm thanh được chuyển qua cáp tới máy tính của bạn để Whisper nhận giọng, không gửi lên mạng ngoài để nhận giọng. Giọng Google đã tải đọc câu trả lời ngay trên điện thoại. Chữ câu hỏi và hình cần thiết từ phần bạn đã chọn chia sẻ được gửi tới ShopAIKey để tạo câu trả lời. Live Assistant không lưu ảnh màn hình thành tệp hay vào album.

Phần “không gửi lên mạng ngoài” chỉ nói về âm thanh để nhận giọng; model trả lời vẫn nhận chữ/hình qua ShopAIKey. Nhận giọng qua cáp không phải nhận giọng ngay trên điện thoại. Đường cáp dùng kết nối chuyển tiếp USB; máy chủ máy tính chỉ nghe `127.0.0.1`. Không dùng câu này cho Tailscale, Wi-Fi hoặc STT shop; các đường đó chưa được làm theo L-61.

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

**Chữ ngắn trong Cài đặt:** Nhận giọng: Qua máy tính (cần cắm cáp) **hoặc** Trên điện thoại · Giọng đọc: Google offline · Trả lời: ShopAIKey · Ảnh màn hình: không lưu. Chỉ hiện chế độ nhận giọng thực tế đang dùng, không ghép hai lựa chọn thành một trạng thái. Mỗi nhãn lấy từ trạng thái thực; phần chưa sẵn sàng ghi rõ chưa sẵn sàng, không dùng giá trị mẫu làm thật. Tên dịch vụ không kèm key, header hoặc thông tin tài khoản trong thông báo/log.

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

### 6.2. Lỗi trả lời Android — đã khớp bảng mã `f6054e6`

Theo lead **00:16 ngày 24/10**, đối chiếu `f6054e65a870e9e2a40833679b38446485ca955a:android/app/src/main/java/vn/live/assistant/brain/STREAM.md`. Phần mã và câu dưới đây đã khớp bảng đóng, không còn chờ đặt tên mã. Đây là chốt câu chữ; kết quả review mới và giới hạn runtime ghi ở cuối mục, không coi là Android thật đã chạy đúng.

Lỗi ngay tại `start` lấy từ **`StartRejected.code.wire`**; kết quả sau khi bắt đầu giữ **`completed`/`reason`**, cùng `httpStatus` và `budgetReason` nếu có. Không dùng chuỗi exception hoặc bắt mọi lỗi lập trình làm lỗi người dùng. Các mã trong bảng là để frontend ánh xạ, không hiện nguyên mã trên trang.

| Mã / dữ liệu kèm theo | Câu người dùng thấy |
|---|---|
| `invalid_frame` hoặc `request_too_large` qua `StartRejected.code.wire` | Chưa chuẩn bị được câu hỏi hoặc hình hợp lệ để gửi. Nhờ team kiểm tra bản thử. |
| `invalid_model` hoặc `invalid_price` qua `StartRejected.code.wire` | Cấu hình dịch vụ trả lời chưa sẵn sàng. Nhờ team kiểm tra bản thử. |
| `chua_co_luot_thu` — app chưa có cấu hình lượt thử được duyệt | Chưa có lượt thử được duyệt nên câu hỏi chưa được gửi tới dịch vụ trả lời. |
| `transport_stalled` qua `StartRejected.code.wire` | Yêu cầu trước chưa kết thúc. Chưa thể gửi câu hỏi mới. |
| `budget_denied`, hiện `budgetReason=UNKNOWN` (wire `unknown`) | Quỹ còn lại không đủ cho câu trả lời mới. Phiên vẫn bật. |
| `key_unavailable` | Chưa lấy được key cho dịch vụ trả lời. Nhờ team kiểm tra cấu hình key. |
| `invalid_key` — kiểm key trong app, không phải HTTP 401 | Key cho dịch vụ trả lời chưa hợp lệ. Nhờ team kiểm tra lại. |
| `permission_denied` — thiếu quyền kết nối trước gửi nội dung | App chưa được phép kết nối dịch vụ trả lời. Nhờ team kiểm tra bản app. |
| `dns_error`, `connect_error`, `tls_error`, `connect_timeout` | Chưa kết nối được dịch vụ trả lời. |
| `http_error` + `httpStatus` (số HTTP hoặc null) | Dịch vụ trả lời báo lỗi. Chưa trả lời được câu này. |
| `network_error` — đã bắt đầu gửi nội dung | Kết nối tới dịch vụ trả lời bị lỗi. Câu trả lời có thể chưa đầy đủ. |
| `header_timeout` | Dịch vụ trả lời chưa phản hồi kịp. Chưa có câu trả lời cho lượt này. |
| `first_text_timeout` | Dịch vụ trả lời chậm. Chưa có câu trả lời cho lượt này. |
| `total_turn_timeout` | Đã hết thời gian chờ mà chưa có câu trả lời. |
| `total_after_text_timeout` | Câu trả lời chưa xong đã hết thời gian chờ. Phần đã nhận có thể chưa đủ. |
| `final_audio_timeout` | Đã hết thời gian chờ phát câu trả lời. |
| `not_sse`, `invalid_sse` | Dịch vụ trả lời gửi dữ liệu chưa đọc được. Chưa trả lời được câu này. |
| `upstream_error`, `truncated_stream` | Chưa nhận được câu trả lời đầy đủ từ dịch vụ. |
| `empty_response` | Dịch vụ chưa trả về nội dung trả lời. Câu hỏi này chưa được trả lời. |
| `idle_30s`, `drain_90s`, `pool_full` | Đã ngừng chờ dịch vụ trả lời. |
| Notice `llm_drain_cost_unknown` | Chưa xác định được tiền của một yêu cầu đã gửi. Khoản giữ chỗ vẫn tính vào trần tiền. |

**Trần tiền — hiện chỉ dùng câu quỹ chung:** enum có `DAY/HOUR/GO/UNKNOWN` (wire `day/hour/go/unknown`), nhưng producer `f6054e6` chỉ trả `UNKNOWN` cho `budget_denied`. Không suy trần ngày/giờ từ snapshot, số làm tròn hoặc chữ lỗi. Gate quỹ GO chưa có runtime trong client này, không nói app đã kiểm đủ quỹ GO. “Phiên vẫn bật” chỉ hiện khi phiên thật sự còn bật; đã dừng thì bỏ câu này, không tự mở lại phiên/nâng trần/hứa sang giờ hoặc ngày mới được chạy.

**DỰ PHÒNG, chưa dùng ở producer hiện tại:** nếu sau này admission trả lý do có cấu trúc được review, `DAY` dùng “Quỹ hôm nay không còn đủ cho câu trả lời mới. Phiên vẫn bật.”; `HOUR` dùng “Quỹ trong giờ này không còn đủ cho câu trả lời mới. Phiên vẫn bật.” `GO` chưa có câu riêng, dùng câu quỹ chung. Không kích hoạt các câu dự phòng chỉ vì enum đã có.

**Tiền theo từng yêu cầu:** chỉ nối **“Yêu cầu này chưa được gửi nên không phát sinh tiền.”** khi `settlement.sendPhase=NOT_SENT` (wire `not_sent`), `status=FINAL` và `vnd=0` đồng thời đúng. `reserved` cho biết yêu cầu có giữ chỗ hay chưa; nếu chưa reserve thì `status/vnd` có thể null, không tự đổi thành 0 để đạt điều kiện. Lỗi trước `start` bị từ chối chỉ báo theo mã, không dựng hàng tiền hoặc suy cả lượt là 0đ. Không suy 0đ từ `delivery.reason`, tên lỗi mạng hay việc câu trả lời đã ngừng.

`BODY_STARTED` (wire `body_started`) nghĩa là đã bắt đầu gọi ghi nội dung, **không chứng minh shop nhận đủ**. Lỗi sau mốc này giữ tiền chưa xác định theo settlement, không báo chưa gửi/miễn phí. Khi chưa có bằng chứng giai đoạn, dùng **“Kết nối tới dịch vụ trả lời bị lỗi. Chưa trả lời được câu này.”** và giữ khoản chưa rõ. Với HTTP lỗi, dữ liệu lỗi, timeout hoặc rỗng sau gửi, không hứa 0đ/hoàn tiền; khoản chưa xác định dùng **“Chưa xác định được tiền của yêu cầu đã gửi.”**, có số đã chốt thì hiện số thực. Không lấy một yêu cầu 0đ làm tiền cả lượt có nhiều yêu cầu.

**HTTP và câu rỗng:** không còn mã `http_NNN`; HTTP 401 là `http_error` + `httpStatus=401`, khác `invalid_key` kiểm trong app. Không suy HTTP 429 là trần ngày/giờ cục bộ hết. `empty_response` thuộc delivery; outcome có thể `complete` và vẫn tính usage, không đổi thành “đã trả lời” hoặc 0đ. Dữ liệu HTTP/exception chỉ dùng nội bộ đã lọc, không hiện body, key, URL kèm thông tin xác thực hoặc hướng dẫn chép key vào chat.

**Điều khiển và hiển thị:** phần chữ đã nhận ở lỗi sau chữ được giữ với dấu chưa hoàn chỉnh, không tự đọc lại hoặc gửi lại câu hỏi. `user_stop`, `huy`, `dung_phien`, `session_stop`, `barge_in`, `superseded`, `hedge_lost` là điều khiển, không biến thành lỗi shop; tiền muộn vẫn ghi. Ngừng phát/chờ không hủy việc đọc nốt số liệu tiền theo L-36/L-52. Mã cấu hình/vòng đời nội bộ khác, `missing_usage`, `missing_price`, `ledger_error` không hiện nguyên chuỗi và không được coi là cohort sạch. Nút **Thử lại** nhận giọng ở mục 3 không tự là nút gửi lại model; không thêm nút Cài đặt Android chưa có. Callback chữ/completion/error luôn post cùng hàng đợi UI và bỏ sự kiện lượt cũ theo contract, không đổi lời vì thứ tự callback ngẫu nhiên.

**Cập nhật bằng chứng client/JVM lúc 00:44 ngày 24/10:** bản cuối `bb43909a05c26e6a5fd81b8dcc54868971412003` giữ bảng mã/giao diện của `f6054e6`. Theo QA `e5187553f3dab699f8f905a86d3f99d971b176af` (baseline `98f2eb9`, `bench/ANDROID-A3-STREAM-REVIEW.md`), ba P2 thiếu output usage/public future/settlement chờ transport đã đóng ở phạm vi client/JVM; 125 test PASS, không fail/error/skip. Đây là số QA báo, PO chỉ đọc báo cáo, không chạy lại hoặc duyệt ghép.

**Còn chờ thiết bị và bản ghép:** chưa Android HTTP/TLS/SQLite/Keystore, Handler/loa hoặc client + bridge + coordinator thật. Chốt unknown sau hạn drain không chứng minh transport đã thoát; shutdown vẫn chờ transport thật, không dùng timer 90 giây để báo sạch. Android **giữ 240 token như PC** theo đính chính lead 00:12; không có/chờ commit 160. Bảng mã và QA JVM không cấp GO hoặc thay nghiệm thu A3/A4.

### 6.3. Bản nối A3 chưa có key/quyền mạng — `ee7241e`

Chốt theo lead/frontend **02:25 ngày 24/10**, đối chiếu `CauPhien.kt`, `CauLoiTraLoi.kt` và `CauHinhTraLoi.kt` tại `ee7241e`. Bản này có đường nối câu hỏi thật vào client, nhưng chưa có key/quyền mạng để gửi yêu cầu thật. APK mẫu `abba1e4` vẫn dùng chú thích mục 6.1; không thay lẫn hai bản.

| Vị trí | Câu chốt |
|---|---|
| `BAN_THU` của bản nối | Bản nối thử chưa có key và quyền mạng nên câu hỏi bạn nói chưa được gửi tới dịch vụ trả lời. Nút “Thử một lượt trả lời mẫu” vẫn đọc câu có sẵn, không gửi yêu cầu trả lời. |
| Dòng tiền khi đã có số chốt của yêu cầu | Tiền của yêu cầu: {vnd}đ. |
| Câu chung cho lỗi nội bộ chưa có câu riêng, như `missing_usage`, `ledger_error`, `client_closed` | App gặp lỗi khi xử lý yêu cầu này. Nhờ team kiểm tra bản thử. |

**Điều kiện dùng:** chú thích bản nối chỉ đúng khi chưa có key/quyền mạng như bản ghim; không nói câu hỏi đã chuyển tới dịch vụ trong khi chưa gửi. Nút mẫu và câu hỏi thật phải phân biệt rõ; nút mẫu không gửi yêu cầu trả lời. Khi bản có key/mạng đã được duyệt và ghép đúng, thay bằng câu riêng tư theo đường xử lý thật ở mục 4; câu chữ này không cấp quyền mạng, key hoặc GO.

`{vnd}` lấy từ settlement đã có số chốt hợp lệ, không lấy từ khoản giữ chỗ hoặc chỉ từ delivery. Khoản UNKNOWN dùng câu tiền chưa xác định ở mục 6.2; null/thiếu số không tự thành 0. Điều kiện nói chưa gửi/không phát sinh tiền vẫn là NOT_SENT + FINAL + vnd=0. Không cộng một yêu cầu thành tiền cả lượt và không gọi số chốt nội bộ là đã đối soát shop.

Câu chung tả lỗi xử lý trong app, **không quy thành lỗi kết nối** khi chưa có bằng chứng. Giữ nguyên chữ đã nhận và trạng thái tiền tương ứng; thiếu usage/lỗi ledger không xóa khoản chưa rõ hoặc báo đã trả lời/đã đối soát. Câu lỗi mạng thật vẫn theo mục 6.2. Chỉ dùng câu chung trong nhánh lỗi; `complete`/reason null và các mã Hủy/Dừng/điều khiển không thành thông báo lỗi này. Không hiện raw code/exception/key, không tự gửi lại yêu cầu hoặc thêm nút chưa có.

### 6.4. Màn key dịch vụ trả lời — `d5e5643`

Theo lead/frontend **10:22, đính chính hash 10:24 ngày 24/10**. Ghim `d5e5643c1d742d741c5ff70bb0dd7598aa89264d`, gói `vn.live.assistant.bimat`, tệp `CauKey.kt`; **không dùng `55b2af0`** vì bản đó thiếu gói nguồn. Các câu sau chốt phần hiển thị, chưa thay review bảo mật hoặc kiểm trên A06. Bản ghim chưa có INTERNET; không gọi dịch vụ để kiểm key từ lần soạn này.

| Vị trí / mã | Câu chốt |
|---|---|
| Tiêu đề (`TIEU_DE`) | Key dịch vụ trả lời |
| Giải thích (`GIAI_THICH`) | Nhập key Live Assistant để dùng dịch vụ trả lời. Key được lưu mã hóa trên điện thoại này, không sao lưu hoặc chuyển sang máy khác. Key chỉ được gửi tới ShopAIKey khi gọi dịch vụ trả lời. Key đã lưu không hiện lại trên màn hình. Không gửi key qua tin nhắn hay chat. |
| Ô nhập (`O_KEY`) | Key |
| Ô nhãn (`O_NHAN`) | Nhãn phiên bản (ví dụ lak-1) |
| Các nút | Lưu key / Xóa key / Để sau / Nhập key / Nhập lại key |
| Ô màn chính (`O_DICH_VU`) | Dịch vụ trả lời |
| Chưa lưu (`CHUA_CO`) | Chưa có key. |
| Đã lưu, có nhãn (`daCo`) | Đã có key, nhãn {nhãn}. |
| Đã lưu nhưng chưa có nhãn để hiện (`daCo`) | Đã có key. |
| Lưu thành công (`daLuu`) | Đã lưu key, nhãn {nhãn}. |
| Xóa thành công (`DA_XOA`) | Đã xóa key đã lưu trong Live Assistant. |
| Xóa không thành công (`xoa_loi`) | Chưa xóa được key. Thử lại. |
| `rong` | Chưa nhập key. |
| `qua_dai`, `ky_tu_khong_hop_le` | Key chưa đúng dạng. Kiểm tra lại rồi nhập lại. |
| `nhan_khong_hop_le` | Nhãn gồm 1–32 ký tự: chữ A–Z hoặc a–z, số, dấu chấm, gạch ngang hoặc gạch dưới. |
| `nhan_trung_key` | Nhãn không được lấy từ key. Đặt nhãn khác, ví dụ lak-1. |
| Không lưu được, lỗi nội bộ chưa có câu riêng | Chưa lưu được key. Thử lại. |
| Đã có key nhưng chưa có quyền mạng (`BAN_THU_CO_KEY`) | Bản nối thử đã có key nhưng chưa có quyền mạng nên câu hỏi bạn nói chưa được gửi tới dịch vụ trả lời. Nút “Thử một lượt trả lời mẫu” vẫn đọc câu có sẵn, không gửi yêu cầu trả lời. |

**Giải thích phạm vi:** lưu key chỉ lưu bản mã trong vùng riêng của app với khóa mã hóa do Android Keystore giữ; không phải key đã được ShopAIKey xác nhận hoặc đã có GO. Việc lưu/xóa key không tự gửi câu hỏi, kiểm key trên shop hoặc thêm quyền mạng. Chỉ khi dùng dịch vụ trả lời mới gửi key tới ShopAIKey để xác thực; không gửi key tới bên khác. Người dùng tự nhập trên điện thoại, không đưa key thật qua chat, file bàn giao, ảnh chụp hoặc log. Nhãn là tên người dùng đặt, không lấy từ key, một phần key hoặc hash key; không dựng nhãn thay thế từ bí mật khi thiếu nhãn.

**Thông báo đúng kết quả:** chỉ báo đã lưu sau khi lưu thành công; chỉ báo đã xóa khi bản key lưu trong app đã được xóa thành công. Câu xóa chỉ nói về bản lưu của Live Assistant, không tuyên bố key trên dịch vụ đã bị thu hồi. Giữ nguyên thông báo lỗi nếu lưu/xóa không xong; không biến lỗi thành thành công. Bỏ câu “Bộ nhớ tạm đã được xóa”: không hứa mọi bản sao key trong RAM đều được xóa. Nội dung ô nhập được dọn theo xử lý của màn key; không hiện lại key đã lưu để người dùng kiểm.

**Chọn chú thích theo bản thật:** bản nối chưa có key/mạng dùng mục 6.3; có key nhưng chưa mạng dùng `BAN_THU_CO_KEY`; bản có quyền mạng theo L-60 dùng mục 6.5. Có key chưa chứng minh đã có INTERNET hoặc đã gọi model thành công. Nút mẫu vẫn chỉ đọc câu có sẵn; lời chốt này không cấp GO/API hoặc thay nghiệm thu A3/A4.

### 6.5. Bản nối có quyền mạng theo L-60 — `5f9ec70`

Chốt theo frontend **10:36 ngày 24/10**, nguồn `la-android-a3-cand` tại `5f9ec70`, tệp `phien/CauPhien.kt` và `bimat/CauKey.kt`. Mục này thay chú thích thiếu quyền mạng của mục 6.3/6.4 khi bản app thực sự đã có quyền đó; không tự xác nhận key hoặc đường nhận giọng/giọng đọc.

| Điều kiện / vị trí | Câu chốt |
|---|---|
| Có quyền mạng, chưa có key (`BAN_THU_CHUA_KEY`) | Chưa có key nên câu hỏi bạn nói chưa được gửi tới dịch vụ trả lời. Nút “Thử một lượt trả lời mẫu” vẫn đọc câu có sẵn, không gửi yêu cầu trả lời. |
| Câu riêng cho nút mẫu (`NUT_MAU_KHONG_GUI`) | Nút “Thử một lượt trả lời mẫu” vẫn đọc câu có sẵn, không gửi yêu cầu trả lời. |

**Có key:** chỉ dùng nguyên văn đoạn riêng tư đúng chế độ ở mục 4 kèm câu nút mẫu khi cả đường nhận giọng và giọng đọc đã được xác nhận. Khi chưa đủ hai điều kiện, ô Bản thử chỉ giữ câu nút mẫu; trạng thái chưa sẵn sàng hiện ở ô tương ứng. Nếu nhận giọng trên điện thoại chưa sẵn sàng, dùng **“Nhận giọng trên máy chưa sẵn sàng.”**; chế độ cáp dùng trạng thái mục 3.1. Nếu chỉ giọng đọc chưa được xác nhận, dùng câu giọng ở mục 3, không báo nhầm thành lỗi nhận giọng. Không suy từ việc có key rằng câu hỏi đã gửi hoặc dịch vụ đã trả lời thành công.

**Lỗi xóa key:** `xoa_loi` dùng câu tại mục 6.4, không hiện thông báo xóa thành công hoặc tự chuyển sang “Chưa có key.” khi chưa xác nhận kết quả. Đây là chốt câu chữ; review bảo mật, kiểm trên máy và GO L-60 do các phần việc riêng quyết định.

**Chưa có cấu hình lượt thử:** chốt theo frontend **10:39**, giao việc lead **10:37**, nguồn `9793b6b` (`phien/CauLoiTraLoi.kt`). Mã `chua_co_luot_thu` dùng nguyên văn câu ở mục 6.2 khi app chặn trước gửi vì chưa có cấu hình lượt thử được duyệt. Câu này không có nghĩa chủ dự án chưa duyệt L-60; bản app vẫn cần cấu hình đúng lượt/quỹ được phép. Không tự thử lại, thêm cấu hình GO hoặc suy tiền cả lượt là 0đ từ thông báo này; dòng tiền giữ theo settlement ở mục 6.2.

### 6.6. Cài đặt và hồ sơ Android — T6.5a

Theo giao việc frontend/lead **11:36 ngày 25/10**: phần giao diện/lưu cục bộ, **chưa nối lựa chọn hồ sơ vào prompt trả lời**. Tên và ID lấy từ `profiles/manifest.toml`; mô tả dưới đây thuộc câu chữ giao diện, không thêm trường hoặc sửa manifest của brain. Các câu chỉ hiện khi nhánh chức năng tương ứng đã có, không phải xác nhận đã kiểm trên A06.

#### 6.6.1. Mở, chọn và lưu cài đặt

| Vị trí / điều kiện | Câu chốt |
|---|---|
| Nút mở / tiêu đề màn | Cài đặt |
| Tiêu đề phần hồ sơ | Hồ sơ |
| Nhãn ô chọn | Chọn hồ sơ |
| Giá trị mặc định | Mặc định: Chung |
| Giá trị đã lưu, không lấy từ ô chưa bấm lưu | Hồ sơ đã lưu: {tên hồ sơ}. |
| Chú thích luôn hiện ở phần chọn hồ sơ trong T6.5a | Bản thử này chỉ lưu lựa chọn trên điện thoại. Chọn hồ sơ chưa đổi cách trợ lý trả lời. |
| Nút lưu / về mặc định / đóng | Lưu cài đặt / Về mặc định / Đóng |
| Đang đọc | Đang đọc cài đặt… |
| Đang lưu | Đang lưu cài đặt… |
| Lưu thành công | Đã lưu cài đặt trên điện thoại này. |
| Hồ sơ vừa lưu thành công, nhắc riêng phạm vi | Đã lưu hồ sơ {tên hồ sơ}. Chưa áp dụng hồ sơ này cho câu trả lời. |
| Chọn mặc định nhưng chưa lưu | Đã chọn mặc định. Bấm Lưu cài đặt để lưu. |
| Đã lưu mặc định thành công | Đã lưu cài đặt mặc định. |
| Không có thay đổi | Chưa có thay đổi. |
| Không đọc được cài đặt | Chưa đọc được cài đặt đã lưu. Thử mở Cài đặt lại. |
| Chỉ khi thực sự đang hiển thị mặc định do chưa đọc được bản lưu | Đang hiển thị mặc định; chưa xác nhận được cài đặt đã lưu. |
| Không lưu được | Chưa lưu được cài đặt. Thử lại. |
| ID hồ sơ đã lưu không còn trong danh sách | Hồ sơ đã lưu không còn trong danh sách. Chọn lại hồ sơ rồi lưu. |

`{tên hồ sơ}` là `name` của ID hợp lệ trong manifest đã ghim, không dựng từ ID hoặc lời người dùng. Mặc định lấy từ `default_profile` (`chung` ở nguồn hiện tại), không coi dòng đầu danh sách là mặc định. Chỉ báo đã lưu sau lưu thành công; lỗi đọc/lưu không tự trở thành xác nhận đã về mặc định. Câu chọn mặc định chưa lưu và câu đã lưu mặc định là **hai mốc khác nhau**, frontend dùng đúng mốc của nút thực tế. Chưa nối brain thì không dùng “Đã chuyển chế độ”, “Đang trả lời theo hồ sơ” hoặc hứa lượt kế tiếp đã đổi. Lưu cài đặt không tự gọi dịch vụ hoặc đổi GO/trần tiền.

#### 6.6.2. Mô tả hồ sơ theo ID

| ID | Tên tại manifest hiện tại | Mô tả ngắn |
|---|---|---|
| `chung` | Chung | Hỏi đáp và hướng dẫn công việc hằng ngày. |
| `code` | Code | Giải thích lỗi, đọc mã và gợi ý cách kiểm tra. |
| `nestwidget` | Nghiên cứu NestWidget | Tìm hiểu NestWidget, phân biệt điều đã thấy với điều cần kiểm chứng. |
| `viet-tai-lieu` | Viết tài liệu | Gợi ý viết, sửa và tóm tắt tài liệu, giữ đúng số và nguồn. |

Frontend có thể tạo danh sách tên từ manifest, tra mô tả bằng ID ở bảng này; không tạo bản sao tên để lấn nguồn `name`. Mô tả nói mục đích hồ sơ khi được nối đầy đủ, **không chứng minh prompt đã áp dụng trong T6.5a**; giữ chú thích chưa áp dụng ngay cùng phần chọn. Không suy mô tả cho ID chưa có; không biến Code thành lời hứa tự chạy lệnh hoặc Viết tài liệu thành tự sửa tệp.

#### 6.6.3. Tiền và giọng — chỉ xem

| Vị trí | Câu chốt |
|---|---|
| Tiêu đề | Trần chi phí |
| Trần ngày theo cấu hình hiện tại | Mỗi ngày: 5.000đ |
| Trần giờ theo cấu hình hiện tại | Mỗi giờ: 7.000đ |
| Ghi chú trần | Chỉ xem, chưa đổi được ở đây. Mỗi lượt thử vẫn cần được duyệt riêng. |
| Tiêu đề giọng | Giọng đọc |
| Đường giọng đã xác nhận offline | Giọng Google trên máy |
| Nếu có tên giọng đã xác nhận để hiện | Giọng đang dùng: Giọng {n}. |
| Ghi chú giọng | Giữ nguyên giọng đang dùng; chưa đổi giọng ở đây. |

Hai con số là **trần**, không phải số tiền đã tiêu, số tiền còn lại hoặc quỹ GO của buổi. Lấy từ cấu hình thực tế đã ghim; chưa đọc được thì dùng **“Chưa đọc được trần chi phí.”**, không dựng số 0 hoặc mở ô sửa. Không đổi giọng chỉ vì mở/lưu Cài đặt. Nhãn giọng và riêng tư vẫn theo mục 3–4: chỉ nói trên máy khi đường offline đã xác nhận, không chọn giọng mạng hoặc suy đủ sáu giọng trên mọi máy.

#### 6.6.4. Xóa key: hai bước và kết quả thật

Giữ câu kết quả `CauKey` đã chốt ở mục 6.4; phần này chỉ thêm lời xác nhận/đang bận. Không tạo lời hứa xóa key trên shop hoặc xóa toàn bộ RAM.

| Vị trí / điều kiện | Câu chốt |
|---|---|
| Nút mở xác nhận, chưa xóa ở bước này | Xóa key |
| Tiêu đề hộp xác nhận | Xóa key đã lưu? |
| Nội dung xác nhận | Xóa key đã lưu trong Live Assistant trên điện thoại này? Sau đó bạn cần nhập lại key để dùng dịch vụ trả lời. Thao tác này không thu hồi key trên ShopAIKey. |
| Nút xác nhận / bỏ qua | Xác nhận xóa key / Hủy |
| Đã hủy trước khi bắt đầu xóa | Đã hủy xóa key. |
| Phiên còn đang chạy | Phiên đang chạy. Bấm Dừng phiên rồi thử xóa key lại. |
| Đang dọn các yêu cầu còn lại sau dừng | Đang dọn các yêu cầu còn lại. Chờ xong rồi thử xóa key. |
| Có thao tác key khác đang xử lý | Đang xử lý key. Chờ xong rồi thử lại. |
| Đã bắt đầu xóa | Đang xóa key đã lưu… |
| Xóa thành công — dùng lại `DA_XOA` | Đã xóa key đã lưu trong Live Assistant. |
| Xóa lỗi — dùng lại `xoa_loi` | Chưa xóa được key. Thử lại. |
| Không có bản key đã lưu — dùng lại `CHUA_CO` | Chưa có key. |

**Hai bước:** bấm Xóa key chỉ mở xác nhận; chỉ thao tác xóa sau khi bấm Xác nhận xóa key và điều kiện an toàn cho phép. Hủy trước khi thực thi không xóa hoặc dừng phiên. Khi phiên đang chạy/đang dọn thì chỉ nhắc, không tự dừng phiên, hủy việc ghi tiền hoặc xóa key để vượt chặn. Câu “Đã hủy” không dùng khi thao tác đã bắt đầu mà chưa biết kết quả. Chỉ hiện đã xóa/Chưa có key sau kết quả thật; xóa lỗi không đổi thành thành công. Không chèn nhãn phiên bản, một phần key hoặc lỗi thô vào hộp xác nhận; nhãn hợp lệ ở ô Dịch vụ trả lời vẫn theo mục 6.4.

#### 6.6.5. Biến thể khi đã bật áp dụng hồ sơ — T6.5b

Theo giao việc lead **25/10**: T6.5b nối hồ sơ vào câu trả lời sau một cờ, **mặc định tắt**. Đây là câu chữ chuẩn bị cho nhánh đó, chưa xác nhận đã gộp hoặc đã kiểm trên A06. Chỉ dùng biến thể bật khi cấu hình thực tế đã bật cờ và đường trả lời đã nối hồ sơ; việc có màn Cài đặt hoặc lưu được ID chưa đủ.

**Khi cờ tắt:** giữ nguyên toàn bộ câu chữ mục 6.6.1–6.6.4, gồm chú thích “Bản thử này chỉ lưu lựa chọn trên điện thoại. Chọn hồ sơ chưa đổi cách trợ lý trả lời.” và kết quả “Đã lưu hồ sơ {tên hồ sơ}. Chưa áp dụng hồ sơ này cho câu trả lời.” Không thay các câu này bằng biến thể bật chỉ vì chọn một hồ sơ khác Chung.

**Khi cờ bật:** thay đúng các câu phụ thuộc phạm vi áp dụng dưới đây. Tên hồ sơ, mô tả, nút, trạng thái đang đọc/lưu, lỗi và xác nhận xóa key còn lại giữ nguyên.

| Vị trí / điều kiện khi cờ bật | Câu chốt |
|---|---|
| Chú thích luôn hiện ở phần chọn hồ sơ | Hồ sơ đã lưu sẽ đổi cách trợ lý trả lời từ phiên sau. Chọn Chung để giữ cách trả lời như hiện tại. Phiên đang chạy không đổi. |
| Hồ sơ khác Chung đã lưu thành công | Đã lưu hồ sơ {tên hồ sơ}. Trợ lý sẽ dùng hồ sơ này từ phiên sau; phiên đang chạy không đổi. |
| Chung đã lưu thành công | Đã lưu hồ sơ Chung. Từ phiên sau, trợ lý giữ cách trả lời như hiện tại. Phiên đang chạy không đổi. |
| Đã lưu mặc định thành công, mặc định là Chung | Đã lưu cài đặt mặc định: Chung. Từ phiên sau, trợ lý giữ cách trả lời như hiện tại. Phiên đang chạy không đổi. |
| Đã lưu mặc định thành công, nếu mặc định hợp lệ sau này khác Chung | Đã lưu cài đặt mặc định: {tên hồ sơ}. Trợ lý sẽ dùng hồ sơ này từ phiên sau; phiên đang chạy không đổi. |

“Phiên sau” là lần **Bắt đầu** tiếp theo sau khi phiên hiện tại đã dừng; không phải câu hỏi tiếp theo, tạm dừng nghe/nhìn hoặc mở lại Cài đặt. Nếu chưa có phiên chạy, lựa chọn đã lưu dùng ở lần Bắt đầu kế tiếp. Lưu cài đặt không tự dừng/bắt đầu phiên hay gửi yêu cầu trả lời.

**Chung giữ hành vi cũ** là hồ sơ Chung trước T6.5b, không phải giữ hồ sơ chuyên biệt vừa chọn trước đó. Không hứa câu trả lời giống nguyên văn hoặc hồ sơ làm model luôn đúng. Chỉ hiện kết quả lưu sau lưu thành công; lỗi đọc/lưu, giá trị mới chưa lưu và lỗi ID vẫn theo 6.6.1. Dòng **Hồ sơ đã lưu: {tên hồ sơ}.** luôn lấy giá trị đã lưu, không lấy chấm chọn chưa lưu hoặc gọi đó là hồ sơ đang áp dụng cho phiên hiện tại. Chọn Về mặc định vẫn cần Lưu cài đặt; lấy ID mặc định từ manifest, không cố định câu mặc định Chung nếu manifest đã đổi.

### 6.7. Xem, sửa và xóa ghi chú Android — T6.5c M3

Chốt câu chữ theo giao việc lead/frontend **25/10**, nền main `2608e9c8`. Chỉ quản lý **ghi chú đã có** trong kho M1; chưa xác nhận UI đã gộp/kiểm A06. Không thêm tạo ghi chú, tạo tóm tắt, model, POST hoặc đọc thành tiếng. Cờ vẫn mặc định tắt; tắt không làm mất quyền xem/xóa ghi chú cũ nhưng khóa sửa/lưu. Câu này không tự mở cờ hay cấp GO.

#### 6.7.1. Mở và xem

| Vị trí / điều kiện | Câu chốt |
|---|---|
| Nút mở / tiêu đề | Xem ghi chú / Ghi chú đã lưu |
| Hồ sơ đang xem, lấy tên theo manifest | Hồ sơ đang xem: {tên hồ sơ}. |
| Nút sửa bản đang xem | Sửa ghi chú |
| Đang đọc kho/danh sách | Đang đọc ghi chú… |
| Danh sách đã đọc thành công và rỗng | Chưa có ghi chú. |
| Ô/mục nội dung không có dữ liệu | Chưa ghi nội dung. |
| Không đọc được kho/danh sách/bản ghi | Chưa đọc được ghi chú. Thử lại. |
| `not_found` khi mở bản đã xóa/hết hạn | Ghi chú này không còn hoặc đã hết hạn. Mở lại danh sách. |
| Nút quay lại / đóng / thử lại | Quay lại / Đóng / Thử lại |
| Phạm vi thao tác, chỉ khi UI thực sự không gọi dịch vụ | Xem, sửa và xóa ở màn này chỉ diễn ra trên điện thoại, không gọi model. |

Không dùng câu trống khi đọc lỗi hoặc chưa đọc xong. Xem kho hồ sơ khác không đổi hồ sơ trả lời của phiên; không dùng “Đã chuyển chế độ”. Không hiện đường dẫn, ID nội bộ, exception thô hoặc nội dung ghi chú trong log/thông báo lỗi. Không dùng câu trống để gợi ý nút tạo note/tóm tắt chưa có trong M3.

#### 6.7.2. Nhãn các trường và lưu sửa

| Trường / vị trí | Câu chốt |
|---|---|
| `title` | Tên việc |
| `goal` | Mục tiêu |
| `done` | Việc đã ghi nhận |
| `pending` | Việc còn dở |
| `next_step` | Bước tiếp theo |
| `uncertain` | Điều chưa chắc |
| `done[].source` | Nguồn ghi nhận |
| `user_reported` / `assistant_said` / `user_confirmed` | Bạn cho biết / Trợ lý đã nói / Bạn đã xác nhận |
| Nút lưu sửa / bỏ sửa | Lưu thay đổi / Hủy |
| Bản sửa chưa lưu | Chưa lưu thay đổi. |
| Đang lưu | Đang lưu thay đổi… |
| Chỉ sau ghi và đọc lại thành công | Đã lưu thay đổi cho hồ sơ {tên hồ sơ}. |
| Lỗi ghi/đọc lại, chưa xác minh được kết quả | Chưa xác nhận được đã lưu. Mở lại ghi chú để kiểm tra. |
| `unsafe_content` | Có nội dung không được phép lưu. Hãy bỏ phần đó rồi thử lại. |
| Nội dung/độ dài/nguồn ghi nhận chưa hợp lệ | Nội dung ghi chú chưa hợp lệ. Kiểm tra các ô rồi lưu lại. |
| `stale_epoch` / `stale_revision` / `file_changed` | Ghi chú đã thay đổi. Mở lại bản mới trước khi sửa hoặc xóa. |
| Hạn lấy từ `expires_at`, hiện ngày địa phương | Hết hạn: {ngày}. |

“Việc đã ghi nhận” không khẳng định mọi việc đã hoàn thành. Luôn giữ/hiện nguồn từng mục; không đổi `assistant_said` thành người dùng xác nhận chỉ vì sửa nội dung. Sửa bản cũ giữ SID/scope/ID gốc, không tạo bản mới hoặc đổi hồ sơ từ form. Lưu thay đổi chỉ dùng khi thực sự xác nhận ghi, không khi mới đóng màn. Xem/Hủy không gia hạn; lưu sửa có xác nhận theo hạn M1. Nếu có hộp bỏ sửa, dùng **“Bỏ các thay đổi chưa lưu?”**, nút **“Bỏ thay đổi” / “Tiếp tục sửa”**; không báo lưu khi bỏ.

#### 6.7.3. Khóa sửa khi cờ tắt

| Điều kiện | Câu chốt |
|---|---|
| `master_disabled` hoặc biết cờ tổng đang tắt | Ghi nhớ đang tắt trên bản này. Bạn vẫn có thể xem hoặc xóa ghi chú đã lưu. |
| `profile_disabled` hoặc biết hồ sơ đang tắt nhớ | Ghi nhớ cho hồ sơ {tên hồ sơ} đang tắt. Bạn vẫn có thể xem hoặc xóa ghi chú đã lưu. |

Khóa nút/ô sửa và Lưu thay đổi khi tắt, nhưng giữ xem/xóa; kiểm lại cờ lúc lưu để chặn trạng thái cũ. Nếu cả hai tắt, ưu tiên câu cờ tổng. Không dùng “Đã xóa ghi chú” để báo tắt, không chỉ dẫn bật một nút chưa có. Không coi đồng hồ lùi là lý do khóa đọc/lưu: M1 dùng `effective_now=max(now,last_seen_at)` theo L-66; không dùng câu “giờ máy lùi nên không sửa được” của nháp review cũ.

#### 6.7.4. Xóa một bản hoặc toàn bộ ghi chú của hồ sơ

| Vị trí / điều kiện | Câu chốt |
|---|---|
| Nút mở xác nhận một bản | Xóa ghi chú |
| Nút mở xác nhận toàn bộ | Xóa toàn bộ ghi chú |
| Tiêu đề xác nhận một bản / toàn hồ sơ | Xóa ghi chú này? / Xóa toàn bộ ghi chú? |
| Nội dung một bản | Xóa ghi chú này khỏi hồ sơ {tên hồ sơ} trên điện thoại? |
| Nội dung toàn hồ sơ, số lượng đã xác nhận | Xóa {n} ghi chú của hồ sơ {tên hồ sơ} trên điện thoại? Hồ sơ vẫn được giữ lại. |
| Ghi chú phạm vi xóa | Không xóa được chữ đã gửi tới ShopAIKey hoặc bản bạn đã chép ra ngoài. Tiền đã phát sinh không đổi. |
| Bước 2 xác nhận / bỏ qua | Xác nhận xóa / Hủy |
| Đang xóa | Đang xóa ghi chú… |
| Chỉ sau xác minh xóa một bản thành công | Đã xóa ghi chú trên điện thoại. |
| Chỉ sau xác minh xóa toàn bộ thành công | Đã xóa toàn bộ ghi chú của hồ sơ {tên hồ sơ} trên điện thoại. |
| Lỗi hoặc chưa xác minh được xóa hết (`delete_failed`/lỗi I/O) | Chưa xác nhận được đã xóa hết. Mở lại danh sách để kiểm tra. |
| Xác nhận cũ/không còn hiệu lực | Xác nhận xóa không còn hiệu lực. Mở lại danh sách rồi xác nhận lại. |

Hai bước là **bấm Xóa để mở một hộp → bấm Xác nhận xóa**, không yêu cầu hai hộp liên tiếp. Hủy trước thực thi không xóa. Xác nhận ràng buộc đúng hồ sơ, tập ghi chú và trạng thái; đổi dữ liệu/đổi hồ sơ không dùng lại xác nhận cũ. Sau lỗi có thể đã xóa một phần: không báo thành công, không coi Hủy là hoàn tác và không tự thử lại bằng trạng thái mới. Không xóa hồ sơ, key hoặc ledger; cờ tổng/hồ sơ tắt vẫn cho xóa ghi chú đã có.

### 6.8. Tự viết ghi chú Android — T6.5c M4

Theo giao việc lead/frontend **25/10**, nền main `4370f9c9`. Chỉ thêm ghi chú **do người dùng tự viết**, lưu cục bộ sau xác nhận; không tóm tắt, model, POST, TTS hoặc tự bật cờ. Câu chữ chuẩn bị cho nhánh M4, chưa xác nhận đã gộp/kiểm A06. Nhãn trường dùng lại 6.7.2.

| Vị trí / điều kiện | Câu chốt |
|---|---|
| Nút mở nháp mới | Tạo ghi chú |
| Tiêu đề màn nháp | Ghi chú tự viết |
| Nhãn bản chưa lưu | Nháp tự viết, chưa lưu. |
| Ghi chú phạm vi | Bạn tự viết nội dung. Chỉ lưu trên điện thoại sau khi xác nhận, không gọi model. |
| Nhãn nguồn của phần tự viết | Tự ghi |
| Nút mở xác nhận lưu / bỏ nháp | Lưu ghi chú / Hủy |
| Tiêu đề hộp xác nhận | Lưu ghi chú này? |
| Nội dung xác nhận | Lưu ghi chú tự viết này cho hồ sơ {tên hồ sơ} trong Live Assistant trên điện thoại? Thao tác này không gọi model. |
| Nút xác nhận / bỏ qua | Xác nhận / Hủy |
| Đang thực hiện ghi | Đang lưu ghi chú… |
| Chỉ sau lưu và đọc lại thành công | Đã lưu ghi chú tự viết cho hồ sơ {tên hồ sơ}. |
| Lỗi tạo/ghi/đọc lại, chưa xác minh kết quả | Chưa xác nhận được đã tạo ghi chú. Mở lại danh sách để kiểm tra. |
| Chưa đọc/kiểm được số ghi chú để cho phép tạo | Chưa kiểm được số ghi chú. Mở lại danh sách rồi thử lại. |
| Hồ sơ đã đủ 20 bản còn hạn, chặn trước ghi | Hồ sơ {tên hồ sơ} đã đủ 20 ghi chú còn hạn. Chưa lưu ghi chú mới; không tự xóa bản cũ. Bạn có thể xóa một bản rồi thử lại. |
| Danh sách/trạng thái đổi từ lúc mở nháp | Danh sách ghi chú đã thay đổi. Mở lại danh sách trước khi lưu. |
| Cờ tổng tắt | Ghi nhớ đang tắt trên bản này. Chưa thể tạo ghi chú mới. |
| Hồ sơ tắt nhớ | Ghi nhớ cho hồ sơ {tên hồ sơ} đang tắt. Chưa thể tạo ghi chú mới. |

**Lưu có xác nhận:** bấm Tạo ghi chú chỉ mở nháp; bấm Lưu ghi chú mở một hộp, bấm Xác nhận mới được ghi. Hủy hộp xác nhận quay về nháp chưa lưu; không tự lưu hoặc xóa ghi chú cũ. Nếu có hộp bỏ nháp, dùng **“Bỏ ghi chú tự viết chưa lưu?”**, nút **“Bỏ nháp” / “Tiếp tục viết”**. Không dùng thông báo thành công khi chỉ mở nháp, tạo ID, đóng hộp hoặc bắt đầu ghi. Sau lỗi chưa rõ kết quả, không tự lặp tạo bản mới; phải đọc danh sách để kiểm.

**Nguồn và dữ liệu:** “Tự ghi” là nhãn hiển thị cho dữ liệu do người dùng tự viết trong ghi chú `scope.kind=manual`; wire M1 vẫn giữ `done[].source=user_reported`, không thêm giá trị `self_written` hoặc đổi schema. Không thay nhãn nguồn của note hội thoại ở 6.7: lời trợ lý vẫn là Trợ lý đã nói, không biến thành Tự ghi hoặc Bạn đã xác nhận. Tên hồ sơ lấy từ manifest theo ID của nháp; không lấy ô chọn chưa xác nhận để ghi nhầm hồ sơ.

**Đủ 20 bản:** số lượng là ghi chú **còn hạn của đúng hồ sơ** và phải được kiểm trước ghi theo trạng thái hiện hành. Trong luồng Tạo ghi chú M4, không gọi ghi rồi để kho tự dọn bản cũ cho vừa chỗ; không dùng thành công để che việc đã xóa một bản cũ. Đủ 20 thì từ chối lưu mới, giữ nháp để người dùng quyết định; không tự xóa/ghi đè bản cũ hoặc tăng giới hạn. Dọn bản đã hết hạn theo M1 vẫn là việc riêng, không phải tự xóa bản còn hạn để nhận bản thứ 21.

**Cờ tắt và lỗi:** khóa Tạo ghi chú, mở xác nhận và ghi khi cờ tổng/hồ sơ tắt; kiểm lại lúc xác nhận lưu, không tự bật cờ hoặc lách bằng phiên/kho mới. Vẫn cho xem/xóa ghi chú đã có theo 6.7. Không dùng thông báo đầy kho khi thực ra đọc lỗi/chưa đọc xong. Nội dung không hợp lệ/không được phép lưu dùng đúng câu 6.7.2, không echo nội dung hay exception; không hứa bộ lọc nhận ra mọi bí mật. Đồng hồ lùi xử lý theo L-66, không tự khóa tạo chỉ vì giờ hệ thống lùi.

### 6.9. Ghi chú không hiển thị được — chỉ cho xóa

Theo giao việc lead/frontend **25/10**, nền main `a97beb49`. Áp dụng khi kho trả một mục chỉ có metadata `id/profileId`, không cho đọc nội dung; không tự đọc thêm title/content/scope/session/ngày để dựng hàng. Chỉ chốt câu chữ, chưa xác nhận mã kho/UI hoặc A06. Không tóm tắt, gửi model, khôi phục nội dung hay tự bật nhớ.

| Vị trí / điều kiện | Câu chốt |
|---|---|
| Nhãn hàng, không cần phân biệt nhiều mục | Ghi chú không hiển thị được |
| Nhiều hàng cần phân biệt | Ghi chú không hiển thị được (mục {n}) |
| Mô tả một câu | Không thể hiển thị nội dung ghi chú này; bạn vẫn có thể xóa ghi chú. |
| Hành động duy nhất trên hàng | Xóa ghi chú |
| Xóa toàn hồ sơ, có số lượng xác nhận và ít nhất một mục không hiển thị được | Trong số này có {u} ghi chú không hiển thị được. |

**Đánh số và nội dung:** `{n}` là số thứ tự hiển thị từ **1**, theo danh sách hiện tại; không lấy từ ID, tên tệp, ngày hoặc nội dung, không coi là định danh bền qua lần tải lại. Chỉ dùng một trong hai biến thể nhãn, không thêm `{n}` vào câu mô tả. Không lộ nội dung hoặc lý do chặn chi tiết trong tiêu đề, thông báo, log hay nhãn trợ năng; không hiện “bí mật”, “OTP”, “unsafe” hoặc trích đoạn của bản bị chặn. Không có Xem/Sửa trên hàng này; không dùng Tự ghi, nguồn thông tin, phiên hoặc Hết hạn khi metadata không có dữ liệu đó.

**Xóa hai bước:** dùng nguyên văn **6.7.4**: bấm **Xóa ghi chú** mở một hộp **Xóa ghi chú này?**, nội dung **“Xóa ghi chú này khỏi hồ sơ {tên hồ sơ} trên điện thoại?”**, nút **Xác nhận xóa / Hủy**. Không cần title hoặc nội dung để xác nhận. Controller vẫn phải ràng buộc đúng mục/hồ sơ/trạng thái; số thứ tự trên hàng không thay ID nội bộ. Giữ câu phạm vi xóa, thành công/lỗi/chưa rõ kết quả/xác nhận hết hiệu lực đã chốt; chỉ báo đã xóa sau xác minh. Cờ tổng/hồ sơ tắt vẫn cho xóa mục cũ, không mở quyền sửa/đọc nội dung.

**Xóa toàn hồ sơ:** `{n}` trong nội dung xác nhận ở 6.7.4 là **tổng số mục đã được kho xác nhận thuộc tập xóa**, gồm cả mục không hiển thị được; `{u}` là số mục loại này trong cùng tập. Thêm câu “Trong số này…” ngay sau nội dung xác nhận, không đổi câu chính. Không chỉ đếm mục có nội dung đọc được, không bỏ các mục này khỏi thao tác xóa toàn bộ. Thiếu số lượng/trạng thái hoặc đọc kho lỗi thì không bịa số/điền 0, không hiện lời xác nhận xóa hết dựa trên tập chưa kiểm. Đây là yêu cầu cho kho/controller, chưa phải bằng chứng đã hỗ trợ.

**Phân biệt với lỗi đọc:** nhãn ở đây chỉ dùng cho mục metadata được kho trả về rõ ràng. Lỗi đọc danh sách/bản ghi vẫn dùng câu lỗi 6.7.1, không biến lỗi thành “Chưa có ghi chú” hoặc tự tạo một hàng không hiển thị được. Xóa lỗi có thể đã thực hiện một phần: giữ thông báo chưa xác nhận theo 6.7.4 và đọc lại, không tự thử lại hoặc khẳng định mọi mục đã mất.

## 7. Rà trước khi đưa lên app

Frontend/voice đối chiếu quyền bị từ chối/thu hồi, hủy chọn nguồn, khung nổi chưa có quyền, thông báo tắt, gói vi-VN chưa tải/xong nhưng chưa kiểm, giọng đòi mạng và bản A2/A3. Khi hiện đoạn riêng tư A3 phải chứng minh đường STT trên máy, giọng offline, nơi nhận ShopAIKey và không ghi ảnh; thiếu bằng chứng giữ câu chưa sẵn sàng. Không dùng lời xin quyền để cấp GO API.

**Chưa kiểm trong lần soạn:** hộp quyền/nguồn thật trên A06, bản ghép micro+capture+thông báo+khung nổi, chất lượng STT vi-VN sau tải và hành vi nói chen. Chỉ đọc nguồn/viết docs, **0đ**; không build/cài APK, dùng adb/SDK/GPU/micro, mở app, đọc dữ liệu riêng hoặc gọi API. L-59 không được dùng làm lý do đọc nội dung app/tài khoản cá nhân.
