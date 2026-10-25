# Hướng dẫn dùng Live Assistant hằng ngày

**Giao diện L-53 đã gộp vào main `e4db245`, ngày 23/10/2026.** Cài đặt, Nghe thử và Thu gọn có trong bản này; GĐ2–4 chưa nghiệm thu. Khung thu gọn luôn nằm trên ứng dụng khác vẫn cần kiểm trên màn hình thật. API vẫn cần **GO và trần riêng của la-lead**, mỗi lúc một lần chạy trả tiền; tài liệu không cấp quyền chạy thử.

Nhật ký dùng thử đã có trên main (T5.65). Trước buổi nghiệm thu, kiểm micro, chọn đúng cửa sổ và thực hiện các bước đo trong [kịch bản G2 bù](g2-retake.md).

Bản xem nhanh/in: [thẻ một trang “Dùng hằng ngày”](daily-use-card.md).

## Mục lục

1. [Nhận biết giao diện mới](#nhận-biết-giao-diện-mới)
2. [Bật và tắt app](#bật-và-tắt-app)
3. [Chọn việc và trò chuyện](#chọn-việc-và-trò-chuyện)
4. [Lệnh nói và nút điều khiển](#lệnh-nói-và-nút-điều-khiển)
5. [Cài đặt trên trang](#cài-đặt-trên-trang)
6. [Thu gọn và mở rộng](#thu-gọn-và-mở-rộng)
7. [Phím tắt ngoài trang](#phím-tắt-ngoài-trang)
8. [Đọc bảng tiền](#đọc-bảng-tiền)
9. [Khi gặp lỗi](#khi-gặp-lỗi)
10. [Đổi model hoặc sửa cấu hình](#đổi-model-hoặc-sửa-cấu-hình)
11. [Nhật ký dùng thử](#nhật-ký-dùng-thử)
12. [Nhật ký số liệu trong máy](#nhật-ký-số-liệu-trong-máy)
13. [Nhớ về riêng tư](#nhớ-về-riêng-tư)
14. [Ô thẻ G2 — chỉ dùng trong buổi nghiệm thu](#ô-thẻ-g2--chỉ-dùng-trong-buổi-nghiệm-thu)

## Nhận biết giao diện mới

Trang dùng nền tối. Dải trên cho biết **Phiên, Nghe, Nhìn, Xử lý, Model và Chi phí**. Bên trái là **Hội thoại**, có dải trạng thái của lượt đang diễn ra. Bên phải là **Điều khiển**, gồm **Hồ sơ việc** và các nút nghe/nhìn/Hủy/Dừng phiên; dưới đó là ô thẻ G2 khi được mở, **Màn hình đang chia sẻ** và **Kiểm micro và loa**. Cửa sổ hẹp có thể xếp cột phải xuống dưới Hội thoại. Đọc cả chữ trạng thái, đừng dựa vào màu.

| Dòng đang thấy | Bạn cần biết |
|---|---|
| Đang nghe | Micro sẵn sàng nhận lời. Trong lượt thử Q12 trên PC/web, im khoảng 3 giây sau khi nói xong, hoặc dùng Gửi ngay. Ngoài lượt thử, xem thời gian chờ trên trang. |
| Đang chờ bạn nói tiếp | Còn trong lượt cũ; nói tiếp sẽ đặt lại đếm ngược. Bản soạn trước có thể bị bỏ và vẫn tính tiền. |
| Đang chuẩn bị câu trả lời… | Câu hỏi đã gửi, đang chờ câu trả lời; không phải đếm ngược để nói tiếp vào lượt cũ. |
| Đang nói | Trợ lý đang phát lời. Dùng loa thì bấm Hủy câu trả lời/Esc để ngừng; đừng nói Dừng để ngắt. |
| Bạn vừa nói chen | Chỉ có khi dùng tai nghe, nói chen hoạt động và lời cũ đã dừng. Bạn tiếp tục câu đang nói. |
| Đã tạm dừng nghe | Lời lúc này không thành câu hỏi; phiên vẫn bật. Bấm Tiếp tục nghe khi muốn nói. |

**Gửi** cạnh ô **Gõ câu hỏi** gửi chữ bạn gõ; Enter trong ô cũng gửi chữ. **Gửi ngay** là nút khác để chốt câu nói đang chờ. Xem tiền theo lượt để biết model/giọng thực dùng, không suy từ tên trong ô cài đặt chưa lưu.

## Bật và tắt app

Sau khi được phép dùng thật, mở terminal và chạy:

```bash
cd /home/duckcy/work/live-assistant
bin/live-assistant
```

Lệnh tự chờ hệ thống sẵn sàng rồi mở Firefox tại [http://127.0.0.1:8770/](http://127.0.0.1:8770/). Chọn hồ sơ việc, bấm **Chia sẻ cửa sổ** nếu cần nhìn và [chọn đúng một cửa sổ trong hộp thoại Firefox/GNOME](#chọn-một-cửa-sổ-trong-hộp-thoại-gnome). Sau đó bấm **Bắt đầu**, cho phép micro khi Firefox hỏi; nếu đã cấp quyền thì có thể không hỏi lại. Giữ trang mở; có thể chuyển sang tab khác.

### Lời nhắc mức thu micro khi Bắt đầu

Nếu máy chủ đọc được mức thu khác mức **50%** đã chốt, trang nhắc **“Lúc bắt đầu phiên, mức thu micro mặc định của máy là …%, khác mức 50% đã chốt.”** Số hiện theo phần trăm, chẳng hạn **100%**, không phải hệ số 1,00. Trang **chỉ nhắc, không tự đổi mức thu hoặc bật micro**.

Thông tin và các lệnh dưới đây áp dụng cho **micro mặc định của máy**. Nếu Firefox dùng micro khác, kiểm tra đúng thiết bị trước khi chỉnh. Để đặt mức thu về 50%, có thể chép lệnh trang hiển thị:

```bash
wpctl set-volume @DEFAULT_AUDIO_SOURCE@ 0.5
```

Nếu trang báo micro mặc định bị tắt tiếng, lệnh bỏ tắt tiếng là:

```bash
wpctl set-mute @DEFAULT_AUDIO_SOURCE@ 0
```

Lời nhắc giữ tới lần **Bắt đầu** sau, khi thông tin được kiểm lại; không theo dõi mức thu liên tục. Chép lệnh không có nghĩa lệnh đã chạy hoặc micro đã được chỉnh. Nếu không đọc được mức thu, trang không hiện lời nhắc; **không có lời nhắc chưa chứng minh micro đang ở 50%**. Trước buổi đo giọng, người phụ trách vẫn kiểm mức thu và ghi số đo thực tế.

Theo L-34, phiên chạy tới khi bạn bấm **Dừng phiên**; nếu đã bật lệnh nói, “dừng phiên”/“kết thúc phiên” cũng dừng. Im lặng lâu hoặc hết tiền không tự tắt phiên. **Dừng phiên tắt cả nguồn chia sẻ**, không chỉ micro và loa. Muốn mở lại, bấm **Chia sẻ cửa sổ** và chọn nguồn lại nếu cần nhìn, rồi **Bắt đầu trên trang**; phím tắt ngoài trang không mở phiên đã dừng.

Để tắt app, bấm **Dừng phiên**, rồi **Ctrl+C trong terminal đã khởi động máy chủ**. Đợi lệnh thoát; đừng mở thêm bản khác khi đang dừng. Đóng tab chỉ đóng trang. Nếu launcher báo máy chủ đã chạy sẵn, nó chỉ mở trang: nhờ la-lead xác định cách dừng máy chủ đó. Với bản chạy bằng `live-assistant.service`, nhờ người phụ trách dừng dịch vụ; Ctrl+C ở terminal chỉ mở trang không dừng dịch vụ.

**Bản thử:** `bin/live-assistant --fake` chỉ khởi tạo bộ nghe/trả lời/đọc giả khi nó mở máy chủ mới. Nếu máy chủ đã chạy sẵn, thêm `--fake` không đổi máy chủ đó sang giả. Cờ này cũng không tự thay nguồn micro/hình của trang. Nhờ la-lead chuẩn bị bản thử và dữ liệu mẫu; không dùng lệnh này để mở thêm trên cổng đang soak hoặc tự suy mọi trang đang mở đều không gọi API.

## Chọn việc và trò chuyện

Chọn **Code**, **Nghiên cứu NestWidget**, **Viết tài liệu** hoặc **Chung**. Trợ lý chỉ xem và hướng dẫn; bạn tự bấm/gõ. Chỉ chia sẻ nội dung cần hỏi; đóng thông báo hoặc nội dung riêng trước khi chọn nguồn.

### Chọn một cửa sổ trong hộp thoại GNOME

1. Mở riêng cửa sổ bạn muốn hỏi. Bấm **Chia sẻ cửa sổ** trên trang Live Assistant; hộp thoại Firefox/GNOME sẽ hiện ra.
2. Chọn mục hoặc thẻ **Cửa sổ / Window** nếu có, rồi chọn **ảnh thu nhỏ hoặc tên đúng cửa sổ đó**. Đừng chọn hình toàn bộ desktop hay mục **Màn hình / Screen / Entire Screen** nếu chỉ muốn chia sẻ một cửa sổ. Tên mục có thể khác theo ngôn ngữ của máy.
3. Kiểm lại lựa chọn rồi bấm **Chia sẻ / Share** hoặc nút cho phép tương ứng. Không tìm thấy cửa sổ thì bấm **Hủy / Cancel** và nhờ người phụ trách kiểm, không cần chọn cả màn hình để tiếp tục.
4. Mở **Đo đạc → Nguồn**, đọc loại nguồn và kiểm đã chọn đúng **Cửa sổ** và ảnh **Khung gửi gần nhất** khi đã có hình mới. Nếu thấy **Toàn màn hình** hoặc lộ cửa sổ khác, bấm **Tạm dừng nhìn**, rồi **Chọn lại cửa sổ**. Kiểm loại nguồn vừa chọn trước, bấm **Tiếp tục nhìn** rồi kiểm lại ảnh mới. Ảnh gửi trước lần đổi nguồn chưa chứng minh nguồn mới đúng; chưa có ảnh hoặc chưa rõ loại nguồn cũng không có nghĩa đã chọn đúng.

**Chia sẻ cả màn hình khác chia sẻ một cửa sổ:** mọi thứ đang hiện trên màn hình được chọn, kể cả thông báo và cửa sổ vừa mở đè lên, có thể xuất hiện trong hình gửi cho trợ lý. Đóng nội dung riêng trước khi chọn nguồn. Trang đã có lời nhắc khi nhận ra cả màn hình, nhưng không chặn lựa chọn chia sẻ chung. Trên Wayland, dòng **“screen theo mediaSource, chưa rõ”** chưa phân biệt cửa sổ/cả màn hình; tự kiểm lại lựa chọn trong hộp thoại. Cảnh báo chưa rõ không có nghĩa đã chọn sai hoặc đã chọn đúng. Bạn vẫn tự chọn phạm vi. Không thấy lời nhắc không có nghĩa nguồn đã an toàn hoặc chắc chắn là một cửa sổ. Sau Dừng phiên, phải chia sẻ và kiểm lại nguồn nếu cần nhìn tiếp.

### Nói và gửi câu hỏi

Nói tự nhiên. Trong lượt thử Q12 trên PC/web, bạn có thể nói tiếp trước khi hết đếm ngược **3 giây**; máy sẽ đặt lại thời gian chờ khi nhận lời nói tiếp. Ngập ngừng lâu hơn có thể làm câu hỏi bị gửi sớm. Muốn gửi ngay bằng lời: **ngừng một nhịp rồi nói rõ “Xong.”, sau đó im**; nếu chưa thấy gửi thì bấm **Gửi ngay** khi đang đếm ngược. “Hết.” cũng là từ kết thúc nếu được nhận đứng riêng. Dùng phím: bấm vào chỗ trống trên trang rồi nhấn **Enter/Space**. Nếu dùng Tab để chọn một nút, Enter/Space sẽ thao tác nút đó; ô chọn hoặc tiêu đề mục cũng giữ cách dùng phím riêng. Trong ô nhập, Space vẫn là dấu cách, Enter gửi câu gõ. Câu “công việc chưa xong” không phải lệnh gửi. Có thể gõ câu hỏi trong ô rồi bấm **Gửi** hoặc Enter.

**Phạm vi Q12:** chủ dự án đồng ý thử PC/web theo L-67; Android giữ nguyên, không đổi thời gian nhận giọng trên điện thoại hoặc chữ trong APK. Đây là thử thời gian chờ gửi, không hứa câu trả lời phát ra trong 3 giây hoặc nhanh hơn đúng 2 giây. Lượt đo gọi dịch vụ vẫn cần GO/trần riêng của la-lead.

Ví dụ: hỏi “Lỗi này nói gì?”, ngừng một nhịp rồi nói “Xong.” Muốn phân tích kỹ hơn, mở đầu chính câu hỏi bằng **“Nghĩ kỹ…”/“Nghĩ kĩ…”**. Mặc định hiện tại theo L-50: lượt thường dùng **Haiku 5.5**, lượt nghĩ kỹ dùng **Haiku 4.5**; Sonnet qua shop hiện chưa dùng được. Câu nghĩ kỹ không cấp quyền mở thêm lần chạy trả tiền.

Trên thanh trạng thái, mục **Model** hiện **“Theo cài đặt: {tên model}”**. Nếu lượt vừa rồi dùng model khác, có thêm **“(lượt vừa rồi: {tên khác})”**. “Theo cài đặt” là giá trị đã lưu ở máy chủ, chưa tự chứng minh model đó đã áp dụng hoặc vừa trả lời; xem thông báo áp dụng và **Chi phí từng lượt** để biết model thực tế. Chưa xác định được tên theo cài đặt thì trang có thể chỉ hiện **“Lượt vừa rồi: {tên}”** hoặc **“Theo cấu hình máy chủ”**; không tự đoán tên model.

**Tôi đang dùng tai nghe:** chỉ tích khi thực sự đeo tai nghe. Dùng loa thì để trống: trợ lý tạm không nghe lúc đang nói và thêm khoảng **0,3 giây** sau đó để tránh tiếng vọng. **Chờ trợ lý nói xong một nhịp rồi hỏi tiếp.** Ô không tự kết nối/chọn tai nghe và không giữ qua lần tải lại trang. Chờ chế độ được xác nhận; nói chen trên thiết bị thật còn cần đo GĐ3. Khi cần dừng lời cũ, dùng **Hủy câu trả lời/Esc**.

## Lệnh nói và nút điều khiển

Lệnh nói **tắt mặc định**; giữ tắt trong buổi GĐ2 theo cấu hình bàn giao. Khi dùng hằng ngày sau buổi GĐ2, bật bằng **Cài đặt → Bật lệnh nói → Lưu cài đặt**. Chờ xác nhận; thay đổi áp dụng **từ lượt mới**, không đổi lượt đang xử lý. Nếu chưa bật hoặc báo chưa có hiệu lực, dùng nút/phím. Ô chọn lệnh nói đã có; tự quan sát/nhớ còn đợi mở cờ tổng sau buổi GĐ2.

| Việc cần làm | Nút/phím luôn nên biết | Khi lệnh nói đã bật |
|---|---|---|
| Đổi việc | Chọn Hồ sơ việc | “Chuyển sang chế độ code” hoặc tên hồ sơ cần dùng |
| Nhắc lại | Xem câu trả lời trên trang | “Nói lại” |
| Hủy lời cũ, giữ phiên | Hủy câu trả lời / Esc | “Thôi”, “dừng”, “dừng lại”, “im đi” khi trợ lý đang nói, **chỉ khi dùng tai nghe và nói chen đã hoạt động** |
| Ngắt/tiếp tục nhìn | Tạm dừng nhìn / Tiếp tục nhìn | “Tạm dừng nhìn” / “Tiếp tục nhìn”, khi micro còn nghe |
| Ngắt micro | Tạm dừng nghe | “Tạm dừng nghe”; bật lại bằng nút/phím vì micro đã ngừng |
| Dừng cả phiên | Dừng phiên | “Dừng phiên” / “Kết thúc phiên” |

Tiền tố nghĩ kỹ/kĩ trong câu hỏi và dấu gửi xong/hết hoạt động cả khi lệnh nói tắt. Nói riêng “nghĩ kỹ đi” để đặt ý định cho câu sau cần bật lệnh nói. Khi dùng loa, trợ lý không nghe lúc đang phát nên hãy dùng Esc/nút; đừng dựa vào lệnh nói để ngắt. [Danh sách lệnh](voice-commands.md) có thêm các ca dễ nhầm.

## Cài đặt trên trang

Bấm **Cài đặt** ở đầu trang: trang cuộn tới panel Cài đặt phía dưới, không mở trang khác. Bấm **Về phiên** ở đầu panel để đóng panel; muốn đọc tiếp thì cuộn về **Hội thoại**. Phiên vẫn bật khi mở/đóng panel. Các phần đúng tên trên trang là **Model trả lời**, **Giọng đọc**, **Chi phí**, **Tự quan sát và nhớ**, **Máy và quyền riêng tư**, **Phím tắt**. Nút **Lưu cài đặt** ở đầu panel.

Với các mục cấu hình, mở **Cài đặt**, chọn rồi **Lưu cài đặt**. Riêng ô hiện Nhật ký dùng thử lưu ngay trên trình duyệt như ghi bên dưới. Các thay đổi được lưu trong máy. **Đã lưu** khác **đã có hiệu lực**; nếu báo phần nào chưa áp dụng, tiếp tục dùng trạng thái cũ và nhờ la-lead kiểm tra.

| Mục | Cách dùng |
|---|---|
| Model trả lời → Lượt thường | Chọn model rồi **Lưu cài đặt**; “Theo cấu hình” dùng mặc định do máy chủ trả. Chờ áp dụng thành công, model mới dùng từ lượt mới, không đổi câu đang soạn/nói. Chỉ đổi lượt thường, không đổi model nghĩ kỹ. Lựa chọn bị khóa có lý do ở cạnh tên; không tự gọi thử một model đang lỗi. Tiền cạnh tên là **ước tính phần model cho một lần gọi**, chưa gồm giọng đọc hoặc lần gọi dự phòng; tiền thực tế xem bảng từng lượt |
| Giọng VieNeu trong máy | Khi có danh sách, chọn đúng tên trong [25 giọng](vieneu-voices.md); mặc định **Ngọc Huyền**. Giọng mới dùng cho câu được chuẩn bị sau khi máy chủ đã áp dụng; không đổi đoạn đã chuẩn bị/đang phát hoặc giọng shop/Piper dự phòng. “Theo cấu hình” dùng giọng mặc định của cấu hình |
| Giữ máy thức | Theo L-40, giữ **Chỉ chặn tự ngủ; màn hình vẫn có thể tự khóa** (b). Chỉ khi trang xác nhận đang giữ máy thức mới coi là đã chặn. Dừng phiên bỏ chặn; không chặn khóa/ngủ thủ công |
| Bật lệnh nói | Tắt mặc định; giữ tắt trong buổi GĐ2. Khi dùng hằng ngày, lưu lựa chọn; có hiệu lực từ lượt mới khi được xác nhận |
| Tự quan sát / Ghi nhớ qua các buổi | L-38/L-39 đã duyệt, **chỉ mở sẵn sau buổi nghiệm thu GĐ2** theo L-41. Hiện báo “Đã duyệt, sẽ bật sau buổi nghiệm thu GĐ2.” Sau khi mở sẵn vẫn tắt mặc định; dùng nút riêng để bật/tắt tự quan sát theo phiên hoặc nhớ theo hồ sơ |
| Nhật ký dùng thử | Tích **Hiện khung Nhật ký dùng thử**. Chỉ ẩn/hiện trên trình duyệt này, lưu riêng ngay khi tích/bỏ tích, **không cần Lưu cài đặt**. Muốn nghỉ phải bấm **Nghỉ** trước; ẩn khung không dừng ghi thời gian |
| Về mặc định | Bỏ **mọi thay đổi ở mục Cài đặt**, dùng lại cấu hình ban đầu; gửi yêu cầu ngay khi bấm. Chờ kết quả trước khi coi là đã khôi phục |

### Nghe thử và chọn giọng

1. Chờ không có câu đang nói/xử lý, mở **Cài đặt → Giọng đọc** và chọn giọng cần nghe mẫu.
2. Bấm **Nghe thử**, chờ mẫu phát. Mẫu cố định là “Xin chào. Đây là giọng đọc bạn đang nghe thử.” Chỉ dùng VieNeu **trong máy, 0đ**, không chuyển sang giọng của shop nếu mẫu lỗi. Mỗi lần cách nhau ít nhất 3 giây; Hủy câu trả lời/Esc để ngừng mẫu.
3. Chờ dòng **Đang phát mẫu…** và tự nghe xác nhận; **Đang chuẩn bị mẫu…** chưa có nghĩa đã phát. Khi báo lỗi, không tự chuyển sang dịch vụ đọc trả tiền để thử.
4. **Nghe thử chưa đổi giọng đã lưu.** Muốn dùng giọng này, bấm **Lưu cài đặt**, chờ xác nhận; đoạn đang phát/đã chuẩn bị vẫn có thể dùng giọng cũ. Báo chưa sẵn sàng thì đợi và nhờ người phụ trách kiểm, đừng bấm liên tục.

Câu riêng tư ở đầu trang và trong Cài đặt lấy cùng thông tin giọng đọc do máy chủ gửi: **chỉ trong máy** thì không có câu gửi shop; **có shop** thì hiện tên dịch vụ thật và chữ câu trả lời có thể gửi ra ngoài để tạo giọng; **chế độ giả** được ghi rõ. Chưa có đủ thông tin thì câu giữ dạng **“Khi dùng giọng trong máy…”**, không tự kết luận là chỉ trong máy. Xem thêm dấu gửi chữ ở bảng tiền. Mẫu Nghe thử 0đ không có nghĩa mọi lời trả lời đều 0đ hoặc toàn app chạy ngoại tuyến.

Khi phần nhớ đã được mở, bạn yêu cầu tóm tắt, xem/sửa rồi xác nhận lưu bản nháp; app không tự lưu cuối mọi buổi. Ghi chú tách theo hồ sơ, giữ 30 ngày/tối đa 20 bản mỗi hồ sơ; có xem/sửa/xóa trong mục Ghi nhớ. Tệp nhớ ở máy, nhưng tạo tóm tắt vẫn có thể gửi chữ tới model. Tự quan sát cũng có thể tốn tiền dù quyết định im lặng. Hai chức năng đã được duyệt chính sách, chưa có nghĩa đã nghiệm thu.

## Thu gọn và mở rộng

Bấm **Thu gọn** ở đầu trang. App dùng **picture-in-picture** làm cách mở chính; nếu trình duyệt không hỗ trợ, từ chối hoặc nạp không được thì thử **cửa sổ bật lên dự phòng**. Bấm lại khi đang mở không tạo thêm khung. Chưa kiểm khung luôn nằm trên ứng dụng khác trên màn hình thật.

Giữ **trang chính mở**. Khung nhỏ có trạng thái, hồ sơ/model, tiền phiên và **Câu vừa trả lời**: chỉ câu đầu, tối đa 160 ký tự/hai dòng; dấu **(bị ngắt)** hiện riêng. Có **Tạm dừng nghe**, **Tạm dừng nhìn**, **Hủy** và nút **Mở rộng**. Thu gọn không mở thêm phiên hoặc tự dừng nghe/nhìn.

Bấm **Mở rộng** để trở về trang chính. Để kết thúc phiên, mở rộng rồi bấm **Dừng phiên** trên trang chính; **Hủy** chỉ ngừng câu trả lời. Nếu không mở được khung nhỏ, đọc lời nhắc quyền cửa sổ bật lên và tiếp tục dùng trang chính. Đóng khung nhỏ không thay cho Dừng phiên.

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

**Thu tiền ở nền đã bật (L-52):** khi shop chưa trả phản hồi ban đầu, app có thể chờ ở nền tới mốc **30 giây từ lúc gửi** để lấy số liệu tiền. Tối đa **4 yêu cầu nền cùng lúc**, giữ chỗ **≤40đ mỗi yêu cầu, ≤160đ mỗi phiên**, vẫn nằm trong trần ngày; thiếu số tiền cuối thì giữ là chưa xác định. Hạn chờ trả lời vẫn **8 giây**; chỉ khi nhóm nền đầy mới có thể chậm thêm **tối đa 1 giây**.

**Cảnh báo cố định trên thanh trạng thái:**

| Mức tiền ngày | Câu trên trang và việc cần biết |
|---|---|
| **Từ 80% trần** — với trần 20.000đ hiện tại là **16.000đ** | **“Đã tới mức cảnh báo chi phí. Phiên vẫn bật.”** Chưa phải dừng phiên; kiểm ngân sách còn lại, tránh gửi dồn hoặc thử thêm ngoài GO |
| **Chạm 100% trần** — hiện tại **20.000đ** | **“Đã chạm trần tiền. Phiên vẫn bật nhưng chưa thể trả lời.”** Không mở cuộc gọi trả tiền mới; vẫn có thể dùng tạm dừng/Dừng phiên và nghe câu báo bằng giọng trong máy nếu được phát |

Không tăng trần hoặc coi việc chưa thấy cảnh báo là số tiền đã đối soát xong. Các khoản chưa xác định vẫn được giữ; khi nhận cập nhật mới, tiền một lượt có thể đổi. Tiếp tục theo dõi bảng tiền và để người phụ trách đối chiếu với shop.

**L-43 đã chọn key riêng Live Assistant**, không dùng key chung AB Slides nữa. Ảnh usage AB Slides giải thích phần lớn chênh lệch T4.29 cũ (L-42); số thô cũ không đại diện tiền riêng Live Assistant. Vẫn đọc nốt request đã mở để ghi đủ tiền; không tự thử lại kênh Sonnet đang lỗi. Chỉ chụp usage/đo tiền trong GO và khoảng chạy riêng đã được la-lead cấp; [quy trình GĐ2](g2-owner-session.md#đối-soát-tiền-trước-và-sau-buổi) không phải quyền tự gọi API. Mục tiêu GĐ3 ≤7.000đ/giờ và sai lệch shop ≤10% cần bằng chứng riêng.

## Khi gặp lỗi

| Dấu hiệu | Cách xử lý |
|---|---|
| Chờ lâu | Phân biệt đếm ngược 3 giây của lượt thử Q12 với đã gửi. Thời gian chờ khác thì xem số trên trang. Sau khi gửi mà chậm, hủy lời cũ và chờ; tránh gửi liên tục vì có thể mất thêm tiền |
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

Ưu tiên đổi **model lượt thường, giọng và lệnh nói** trong **Cài đặt**. Khi cần sửa tệp, nhờ la-lead kiểm tra: `config/config.toml` là cấu hình gốc, thay đổi đã lưu trên trang có thể ghi đè nó. **Về mặc định** xóa các ghi đè của trang. Không dùng cấu hình bench cũ thay app.

Dừng phiên, đợi phần đang xử lý kết thúc rồi dừng máy chủ. Sao lưu trong dự án, sửa giá trị có trong [schema](../../config/SCHEMA.md), khởi động lại sau khi được phép. Không chạy thử model hoặc gọi shop để kiểm khi chưa có GO riêng.

| Phần | Giá trị cần biết |
|---|---|
| `[[tts.chain]]`, `engine="vieneu_local"` | `voice="Ngọc Huyền"` hoặc đúng tên trong bảng 25 giọng. Giữ dấu/hoa thường; Hải Đăng và bí danh Minh Quân là một giọng |
| `[[tts.chain]]`, `engine="openai"` | Dự phòng `model="gpt-4o-mini-tts"`, `voice="coral"`; giữ Piper, không thêm lại Gemini. Không tự gọi thử ngoài GO |
| `[brain.policy]` | Mặc định `light_model="claude-haiku-5-5"`, `heavy_model="claude-haiku-4-5-20251001"`, trần đầu ra chung **240 token**; Haiku 5.5 tắt thinking. Cài đặt có thể ghi đè model lượt thường; không tự bật/thử Sonnet. `voice_commands` mặc định false; `observe`/`memory` chỉ mở sẵn sau buổi GĐ2 theo L-41 |
| `[voice]` | Lượt thử Q12 trên PC/web theo L-67: `end_of_turn_silence_ms=3000`; cấu hình trước lượt thử là `5000`. Giữ `speculative_stt=true`; dùng ô tai nghe cho phiên, không tự bật nói chen cho loa |
| `[cost]` | Giới hạn đã chốt; không tự tăng khi bị chặn |

Tệp cấu hình chỉ chứa **đường dẫn** tới key; không chứa key. Theo L-43, dùng đường dẫn key riêng `~/.config/shopaikey/live-assistant.key`; không dùng key cũ chung với AB Slides. Không chép key vào lệnh, cấu hình, chat hoặc ảnh báo lỗi.

## Nhật ký dùng thử

Khung **Nhật ký dùng thử** (T5.65, đã có trên main) giúp bạn ghi ba ngày dùng thật theo [mẫu nhật ký GĐ4](g4-trial-log.md); không tự kết luận ngày đạt. [Cách tính ngày, reboot và can thiệp](g4-acceptance-method.md) còn các lựa chọn Q1–Q5 chờ chủ dự án chốt qua la-lead.

### Bật khung và ghi thời gian

1. Mở **Cài đặt**, tích **Hiện khung Nhật ký dùng thử**. Không cần bấm **Lưu cài đặt** cho riêng ô này; lựa chọn chỉ nhớ trên trình duyệt đang dùng. Nếu không thấy lựa chọn, nhờ la-lead kiểm tra bản app và việc bật nhật ký, không tự coi nhật ký đã ghi ngầm.
2. Khi bắt đầu dùng trợ lý cho công việc, bấm **Bắt đầu dùng thật**, chờ báo **Đã ghi: bắt đầu dùng thật.** Chỉ mở app để đó chưa tính là dùng thật. Nút này ghi thời điểm, không thay nút **Bắt đầu** của phiên trợ lý.
3. Khi nghỉ, làm việc khác không dùng trợ lý hoặc bị sự cố làm gián đoạn, bấm **Nghỉ** khi có thể, chờ xác nhận. **Nghỉ chỉ ngừng tính thời gian dùng thật; phiên vẫn bật.** Muốn tắt nghe/nhìn/phát lời, dùng **Dừng phiên**. Khi quay lại làm việc với trợ lý, bấm **Bắt đầu dùng thật** cho khoảng mới.

**Ẩn khung không ngừng bộ đếm.** Nếu quên bấm Nghỉ, app hỏng không bấm được hoặc đã Dừng phiên mà chưa Nghỉ, ghi rõ khoảng cần trừ trong sự cố và báo người theo dõi. Khoảng chưa Nghỉ chỉ là tạm tính tới lúc tổng hợp; không lấy thời gian mở app hay một khoảng bị quên làm đủ 60 phút. Kết nối lại không có nghĩa được cộng cùng khoảng hai lần.

### Ghi lần phải cứu app và sự cố

Khi phải tự làm gì đó để app dùng lại được, chọn **Cách đã cứu**, thêm ghi chú nếu cần, rồi bấm **+1 lần cứu bằng tay**. Chờ **Đã ghi thêm 1 lần cứu bằng tay.** Một lần Ctrl+C rồi chạy lại tính một lần cứu, không bấm hai lần cho hai bước của cùng thao tác.

| Cách chọn trên trang | Khi dùng |
|---|---|
| Ctrl+C rồi chạy lại app | Đã dừng app trong terminal rồi chạy lại để cứu lỗi |
| Tải lại trang | Đã tải lại trang để app dùng được |
| Mở lại Firefox | Đã đóng/mở lại trình duyệt để cứu app |
| Khởi động lại dịch vụ của app | Đã khởi động lại dịch vụ để cứu lỗi |
| Khởi động lại máy | Đã phải khởi động lại máy để cứu app |
| Khác | Ghi rõ đã mở lại bộ nghe/đọc, đổi cấu hình, thiết bị/mức thu hoặc làm gì khác để xử lý lỗi |

Thao tác dùng thường như mở app, chọn cửa sổ hoặc bật/tắt máy bình thường không tự gọi là cứu app; ghi đúng lý do thật. Phân nhóm trên trang không tự quyết ngày đạt hay được miễn thao tác nào khi Q1–Q5 chưa chốt.

Sau khi kiểm lại trong ngày và **chưa có lần nào phải cứu app**, bấm **Hôm nay chưa phải cứu bằng tay (đã kiểm)**. “Chưa ghi lần cứu” khác “đã kiểm không phải cứu”; không bấm chỉ vì chưa nhớ ra. Nút xác nhận không xóa lần cứu đã có. Nếu sau đó phải cứu thì vẫn ghi lần mới.

Trong ô **Sự cố**, ghi ngắn lúc xảy ra, ảnh hưởng gì, đã làm gì, kết quả và gián đoạn bao lâu; bấm **Ghi sự cố**, chờ **Đã ghi sự cố.** Ghi cả lỗi tự hết không cần cứu bằng tay. Ô ghi chú và ô sự cố tối đa **300 ký tự**; nếu dài hơn, ghi mã sự cố và báo la-lead bổ sung biên bản. Giờ app lưu ghi chú có thể khác giờ lỗi xảy ra, nên cần nói rõ trong ghi chú. Chưa lưu được thì giữ nội dung để kiểm lại; không bấm lại một lần cứu khi chưa biết lần trước đã lưu chưa.

### Dữ liệu lưu và cách dùng khi tổng kết

Tệp **`data/logs/trial-<ngày>.jsonl`** nằm trong máy, theo ngày giờ máy, quyền **0600**, chỉ ghi nối tiếp. **Phần chữ chỉ là ghi chú bạn tự gõ trong khung**, không tự chép lời bạn nói hoặc câu trợ lý trả lời, không lưu ảnh/âm thanh. Tệp còn có thời điểm bấm, loại thao tác, mã phiên, hồ sơ việc và trạng thái nhìn/phiên để đối chiếu. Ghi chú này không tự gửi sang model. Không nhập key, mật khẩu hoặc nội dung công việc riêng.

Cuối ngày, kiểm thời gian **đã ghi**, số lần cứu và sự cố; đối chiếu [mẫu nhật ký ba ngày](g4-trial-log.md) với người theo dõi. Mỗi ngày cần ít nhất **60 phút dùng thật, 30 lượt**, có việc nhìn màn hình; vẫn xét lỗi và khởi động lại tay theo cách tính được duyệt. Khung chưa thay toàn bộ mẫu: số lượt lấy từ log lượt, tiền phải đối soát shop, độ đúng/độ trễ và phần chưa ghi cần QA bổ sung. Đủ phút hoặc có ba dòng nhật ký chưa có nghĩa đã nghiệm thu GĐ4.

## Nhật ký số liệu trong máy

App ghi số liệu lượt vào **`data/logs/turns-<ngày>.jsonl`**, ví dụ tên ngày dạng `YYYY-MM-DD`, theo giờ máy. Tệp chỉ lưu mã phiên/lượt, model, trạng thái, các mốc thời gian và chi phí; **không có chữ hội thoại, ảnh hoặc âm thanh**. Đây là nhật ký lượt T5.50, khác với phần ghi chú nhớ qua các buổi.

Tệp nằm trong máy, quyền **0600** cho tài khoản chạy app, không tự gửi đi. Khi báo lỗi, ghi giờ và mã phiên/lượt để la-lead/la-qa tìm đúng số liệu; không cần chép lại câu nói riêng tư. Một lượt có thể có nhiều dòng cập nhật tiền, nên không đếm số dòng thành số lượt hoặc cộng trùng tiền. QA dùng nhật ký này để đối chiếu buổi thử; nó không thay hóa đơn usage của shop hoặc phép chấm lời trả lời đúng/sai. Nếu lỗi ghi tệp, người phụ trách phải ghi nhận phần thiếu, không tự coi log đã đủ.

## Nhớ về riêng tư

- Giọng gốc được nhận dạng trong máy. Chữ tạm, bối cảnh và hình được phép vẫn có thể gửi tới model trong khoảng ngừng.
- VieNeu đọc trong máy; khi chưa mở yêu cầu shop đọc dự phòng thì không gửi thêm chữ để tạo giọng. Khi shop được gọi, trang phải báo việc đã gửi, kể cả VieNeu thắng sau đó. Giọng trong máy không làm toàn ứng dụng thành ngoại tuyến.
- Mỗi câu hỏi có thể dùng ảnh còn hợp lệ trong RAM. Mặc định không lưu ảnh/âm thanh; tạm dừng ngăn phần tương ứng nhận/gửi mới, không thu hồi dữ liệu đã gửi.
- Chỉ chia sẻ nội dung cần hỏi; gặp nội dung không nên chia sẻ thì **Dừng phiên**. Phép thử cho team dùng dữ liệu mẫu; không gửi key, mật khẩu hoặc màn hình cá nhân cho người review/agy.

## Ô thẻ G2 — chỉ dùng trong buổi nghiệm thu

Chỉ mở theo hướng dẫn của lead với địa chỉ có **`?do_g2=1`**. Khung **Đánh dấu thẻ G2** nằm ở cột phải, dưới **Điều khiển**, trên **Màn hình đang chia sẻ**; không cần dùng khung này trong công việc hằng ngày.

1. Chọn **Thẻ hoặc lượt phụ**, bấm **Xác nhận thẻ trước khi nói** và chờ **Đã đánh dấu câu tiếp**. Mã được ẩn sau xác nhận; không đọc mã thành tiếng. Một lần xác nhận chỉ gắn cho một câu hỏi.
2. Nếu chưa hỏi và muốn đổi nhãn, dùng **Bỏ nhãn** rồi chờ xác nhận trước khi chọn lại. Đã hỏi sai thẻ thì báo QA, giữ lượt cũ và xác nhận đúng thẻ trước khi hỏi lại. Tiếng ồn có thể dùng mất nhãn; câu thật không có nhãn thì xác nhận lại đúng thẻ rồi hỏi lại, giữ các lượt cũ.
3. **30 thẻ** và **Lượt phụ** là hai nhóm riêng. Con trỏ sang Y/về X, hai cách nói nghĩ kỹ và thử Hủy đều dùng lượt phụ, không thay thẻ chính.
4. Cuối buổi, bấm **Chép hội thoại (JSON)**, dán vào tệp **0600 QA đã tạo sẵn**. Nếu hiện ô chữ chọn sẵn thì bấm Ctrl+C. Bản chép có hội thoại riêng: chỉ giữ trong máy, không commit hoặc dán vào báo cáo chung.

Trang chặn xác nhận thẻ khi biết bạn chọn cả màn hình. Nếu trình duyệt không báo rõ loại nguồn, trang chỉ cảnh báo: tự kiểm đã chọn đúng cửa sổ viewer. Xem **Đo đạc → Màn hình → Nguồn** phía dưới **Cài đặt** và đọc dòng đó cho lead. Quy trình đủ ở [buổi G2 bù](g2-retake.md); mở khung không tự cấp quyền chạy trả tiền.
