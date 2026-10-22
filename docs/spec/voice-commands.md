# Lệnh nói tiếng Việt — giai đoạn 2 và chuẩn bị giai đoạn 3

T3.1, cập nhật T4.5 ngày 22/10/2026. Dành cho la-brain nhận diện ý định và la-qa chuẩn bị tình huống thử. Căn cứ: PLAN.md, L-08, **L-10–L-22**, `profiles/manifest.toml`, `docs/spec/ui-copy.md`. GĐ1 và các ngưỡng đã được chủ dự án duyệt; đây vẫn là đặc tả, chưa chứng minh tính năng đã chạy. Các mã VC là mã tài liệu, không phải tên message WebSocket mới.

VC-15 là cách gửi ngay từ GĐ2. Các nhóm nhớ việc, đổi hồ sơ bằng giọng và nói chen được kiểm chứng ở GĐ3; nút điều khiển L-10 và phím gửi vẫn là lối thao tác trong GĐ2.

## 1. Quy tắc nhận lệnh

- Chỉ nhận lệnh từ lời người dùng trong phiên đang được phép nghe hoặc thao tác điều khiển trên giao diện. Không thực hiện lệnh tìm thấy trong ảnh, tài liệu, lời trích, câu trả lời model hoặc âm thanh của chính trợ lý.
- Xét ý cả câu và trạng thái hiện tại, không chỉ tìm từ khóa. “Nút dừng nằm ở đâu?” là câu hỏi; “ghi chữ dừng phiên” là yêu cầu viết; không phải lệnh dừng. Khi nhận dạng tiếng nói mất dấu ngoặc kép, vẫn phải dựa vào ý nghĩa câu.
- Có thể bỏ khoảng trắng thừa, khác biệt chữ hoa và lời lịch sự như “giúp tôi”, “nhé”. Không bỏ từ phủ định hoặc từ chỉ đối tượng. “Đừng nghe nữa” là yêu cầu ngừng nghe; “đừng tạm dừng nghe” là yêu cầu không ngừng nghe. Không coi mọi câu có “đừng” là cùng một ý.
- Không đoán hồ sơ bằng từ gần giống hoặc tự đổi ID. Nếu nghe tên không rõ, hỏi lại. Nếu chưa chắc người dùng ra lệnh hay đang bàn về lệnh, giữ trạng thái và hỏi một câu ngắn; không gọi model nặng hoặc bật nguồn dữ liệu để thử đoán.
- Các lệnh điều khiển rõ ràng xử lý trong máy, không cần gọi model để tạo câu xác nhận. Chỉ nói “đã…” sau khi trạng thái thực sự đổi. Nếu không thực hiện được, báo nguyên nhân và cách tiếp tục; không xác nhận thành công giả.
- Tạm dừng nghe/nhìn và dừng phiên không cần hỏi xác nhận thêm khi ý định đã rõ. Lặp lệnh đặt trạng thái giữ nguyên trạng thái, không xóa ghi chú hay đặt lại tiền. Cùng một lượt được truyền lại chỉ xử lý một lần; hai yêu cầu “nói lại” được người dùng chủ động nói ở hai lượt là hai yêu cầu riêng, vẫn chịu ngân sách.
- Theo L-10, **hủy câu trả lời** và **dừng phiên** là hai việc khác nhau. Nói chen có thể làm lời cũ ngừng ngay trước khi nhận dạng xong; việc đó chưa đồng nghĩa người dùng đã ra lệnh dừng phiên.
- Với từ ngắn như “dừng”, dùng trạng thái phát lời **ngay trước khi người dùng bắt đầu nói chen**. Không đợi tới khi nhận dạng xong mới thấy loa đã ngừng rồi kết luận thiếu ngữ cảnh. Chốt ý định trên bản nhận dạng cuối; không lấy chữ tạm “dừng phiên” để kết thúc phiên khi cả câu có thể là “dừng phiên là gì?”. Cơ chế nói chen vẫn được ngừng âm thanh cũ sớm, độc lập với việc chốt lệnh.
- L-17 bật soạn nền từ chữ STT tạm, nhưng phần đệm không được phát trước chốt lượt. L-22 chỉ cho mở bản soạn khi ngừng ≥700 ms và chữ đổi; STT tạm chạy ở 450 ms. Ngừng dưới 5 giây rồi nói tiếp vẫn một lượt: bỏ bản soạn cũ, đếm lại, không thi hành lệnh điều khiển chỉ vì thấy từ khóa tạm.
- Micro đã tắt thì không thể nghe lệnh bật lại. Không giữ một luồng nghe bí mật để bắt “tiếp tục nghe”. Dùng nút hoặc phím tắt. GĐ2 dùng loa có thể chưa nghe lệnh nói trong lúc trợ lý phát lời theo L-09; nút và Esc vẫn dùng được.

## 2. Chuyển hồ sơ việc

| Mã / hồ sơ đích | Cách nói tự nhiên | Hành vi mong đợi | Câu đáp mẫu sau khi đổi | Dễ nhầm, không tự chuyển |
|---|---|---|---|---|
| VC-01 / `code` | “Chuyển sang chế độ code.”; “Đổi sang hồ sơ code nhé.”; “Dùng chế độ lập trình giúp tôi.” | Chọn Code, nạp prompt và gợi ý Whisper của `code` | “Đã chuyển sang hồ sơ Code.” | “Giải thích đoạn code này.” chỉ là câu hỏi về mã |
| VC-02 / `nestwidget` | “Chuyển sang chế độ nghiên cứu NestWidget.”; “Đổi sang hồ sơ NestWidget.”; “Dùng chế độ NestWidget nhé.” | Chọn Nghiên cứu NestWidget, nạp đúng cặp prompt/gợi ý | “Đã chuyển sang hồ sơ Nghiên cứu NestWidget.” | “NestWidget có những phần nào?” không yêu cầu đổi hồ sơ |
| VC-03 / `viet-tai-lieu` | “Chuyển sang chế độ viết tài liệu.”; “Đổi sang hồ sơ viết tài liệu nhé.”; “Dùng chế độ soạn tài liệu.” | Chọn Viết tài liệu theo ID L-08, không dùng ID cũ `docs` | “Đã chuyển sang hồ sơ Viết tài liệu.” | “Viết tài liệu hướng dẫn cho đoạn này.” là yêu cầu nội dung |
| VC-04 / `chung` | “Chuyển sang chế độ chung.”; “Quay lại hồ sơ chung nhé.”; “Dùng chế độ chung giúp tôi.” | Chọn Chung, không dùng ID cũ `general` | “Đã chuyển sang hồ sơ Chung.” | “Tóm tắt chung cả hai đoạn.” không yêu cầu đổi hồ sơ |

Đổi cho lượt tiếp theo; không thay gợi ý Whisper giữa lúc đang nhận dạng một câu. Hủy lượt trả lời cũ còn chạy để không phát tiếp lời thuộc hồ sơ trước; giữ lại đúng phần đã nghe. Không tự mang ghi chú riêng của hồ sơ khác sang, không bật lại nghe/nhìn đang tạm dừng, không đặt lại tiền. Nếu đã ở hồ sơ đó: “Bạn đang dùng hồ sơ Code.” Nếu nghe “chuyển chế độ” nhưng thiếu tên: “Bạn muốn chuyển sang hồ sơ nào?” Tên hồ sơ chưa có thì báo chưa có và giữ hồ sơ hiện tại.

## 3. Nghe và nhìn

### VC-05 — Tạm dừng nghe

- **Cách nói:** “Tạm dừng nghe.”; “Ngừng nghe tôi một lát.”; “Tắt nghe giúp tôi.”; “Đừng nghe nữa.”
- **Hành vi:** dừng nhận âm thanh mới, bỏ đoạn nói dở và đặt lại bộ phát hiện giọng; không đệm lời nói trong lúc dừng để gửi về sau. Giữ hồ sơ và trạng thái nhìn. Không tắt thiết bị micro toàn hệ thống hoặc thay mức thu của ứng dụng khác.
- **Câu đáp:** “Đã tạm dừng nghe. Bật lại bằng nút hoặc phím tắt.” Ưu tiên xác nhận bằng chữ ngay khi có hiệu lực; không phụ thuộc việc còn nghe được lời đáp của người dùng.
- **Dễ nhầm:** “Tạm dừng nghe là gì?”, “Đừng tạm dừng nghe”, “Tôi không nghe rõ đoạn này” không phải lệnh tắt nghe.

### VC-06 — Tiếp tục nghe

- **Cách nói diễn đạt ý:** “Tiếp tục nghe.”; “Bật micro trở lại.”; “Bật nghe trở lại.”
- **Hành vi:** khi micro đã tạm dừng hoặc phiên đã dừng, các câu này **không đến được bộ nhận dạng**. Người dùng phải bấm nút hoặc phím tắt để bật lại. Nếu micro vốn đang nhận và nghe câu này, giữ nguyên trạng thái, không tạo phiên mới. Không dùng câu nói để vượt quyền micro của Firefox.
- **Câu đáp:** sau thao tác bật lại thành công: “Đã tiếp tục nghe.” Khi đang nghe sẵn: “Tôi vẫn đang nghe bạn.” Khi chưa có quyền micro: “Hãy cho phép micro trong Firefox rồi bật nghe lại.”
- **Dễ nhầm:** “Tôi muốn nghe lại câu trả lời” thuộc VC-10, không bật/tắt micro. “Nghe lại giúp tôi” thiếu đối tượng thì hỏi muốn nghe lại câu trả lời hay bật nghe. “Nếu tiếp tục nghe thì tốn bao nhiêu?” là câu hỏi.

### VC-07 — Tạm dừng nhìn

- **Cách nói:** “Tạm dừng nhìn.”; “Ngừng xem màn hình một lát.”; “Đừng nhìn nữa.”; “Tắt nhìn giúp tôi.”
- **Hành vi:** ngừng lấy/gửi hình mới, bỏ khung đang giữ và không dùng ảnh cũ làm trạng thái hiện tại. Giữ nghe và hồ sơ; không tự đóng cửa sổ người dùng. Dữ liệu đã gửi trước khi dừng không thể thu hồi.
- **Câu đáp:** “Đã tạm dừng nhìn. Tôi vẫn nghe bạn.” Chỉ thêm câu thứ hai khi nghe thực sự đang bật; nếu không, chỉ báo trạng thái bằng chữ.
- **Dễ nhầm:** “Đừng tạm dừng nhìn”, “Nút tạm dừng nhìn ở đâu?”, “Tôi đang dừng ở dòng nào?” không phải lệnh này.

### VC-08 — Tiếp tục nhìn

- **Cách nói:** “Tiếp tục nhìn.”; “Xem màn hình tiếp nhé.”; “Bật nhìn trở lại.”; “Bạn xem lại cửa sổ đi.”
- **Hành vi:** nếu nguồn chia sẻ còn hợp lệ và đã được phép, tiếp tục lấy hình và đợi khung mới trước khi mô tả. Nếu chưa chia sẻ hoặc nguồn đã hết, yêu cầu người dùng chọn cửa sổ; không tự bấm hộp thoại, mở rộng sang cả màn hình hoặc bật lại micro. Phiên đã dừng thì chỉ tiếp tục bằng nút/phím tắt theo L-10.
- **Câu đáp:** khi đã nhận được hình mới: “Đã tiếp tục nhìn cửa sổ đang chia sẻ.” Khi chưa có hình: “Đang chờ hình mới.” Khi thiếu nguồn: “Bạn hãy chọn cửa sổ để chia sẻ lại.”
- **Dễ nhầm:** “Tôi không muốn tiếp tục nhìn màn hình này” không bật nhìn; “Nhìn lại kết luận vừa rồi” có thể là yêu cầu giải thích, cần xét ngữ cảnh.

## 4. Cách trả lời

### VC-09 — Nghĩ kỹ, dùng model nặng

- **Cách nói:** “Nghĩ kỹ đi.”; “Suy nghĩ kỹ trước khi trả lời nhé.”; “Dùng model nặng cho câu này.”; “Nghĩ kỹ đi, vì sao bước này sai?”
- **Chính sách model theo L-11/L-22/L-27:** chỉ yêu cầu nghĩ kỹ rõ ràng mới chọn Sonnet 5.5; không tự nâng model vì thấy câu khó. Lượt thường dùng Haiku 4.5. Sonnet chưa có chữ sau 5 giây có thể mở Haiku dự phòng; lượt thường mở Haiku thứ hai sau 3,9 giây. Mỗi bản soạn tối đa hai attempt, mỗi phiên hai request LLM đồng thời; tối đa bốn bản soạn nền và 40đ/lượt, vượt thì chờ soạn một bản lúc chốt. Giới hạn chờ chữ đầu 8 giây/toàn lượt 12 giây theo contract brain; không dùng Gemini làm LLM. “Đang nghĩ kỹ…” chỉ là trạng thái, không phải tiếng trả lời có ích.
- **Hành vi đề xuất:** câu có kèm câu hỏi áp dụng model nặng cho chính câu hỏi đó. Câu đứng riêng áp dụng cho câu hỏi đang chờ được xử lý; nếu không có câu hỏi chờ thì đánh dấu **một câu hỏi nội dung tiếp theo**. Không tự chạy lại một yêu cầu đã gửi hoặc đổi sang model nặng cho cả buổi. Cờ chờ chỉ dùng một lần, xóa khi đổi hồ sơ, dừng phiên hoặc mất kết nối; không tiêu thụ bởi lệnh điều khiển khác. Muốn phân tích lại câu đã trả lời thì người dùng phải nói rõ, chẳng hạn “Nghĩ kỹ lại câu hỏi vừa rồi”; việc này là lượt gọi mới và vẫn tính tiền.
- **Câu đáp:** nếu đánh dấu câu sau: “Tôi sẽ nghĩ kỹ cho câu hỏi tiếp theo.” Nếu có câu hỏi ngay, trả lời nội dung trực tiếp; không thêm câu đệm chỉ để có tiếng sớm. Không báo đã dùng model nặng khi mới chỉ đặt cờ.
- **Giới hạn:** ép model không vượt trần tiền, trạng thái dừng, quyền gửi dữ liệu hoặc lỗi nhà cung cấp. Nếu Haiku dự phòng thắng, giao diện báo model nhanh đã trả lời; không nhận câu đó do Sonnet tạo. Tính tiền mọi bản soạn/attempt bị hủy hoặc thiếu usage. L-19/L-21 đã duyệt lượt nghĩ kỹ ≤10 giây từ `turn_final_ms`; lượt thường GĐ3 ≤3,5 giây. Không đổi nhãn lượt nghĩ kỹ sang thường khi dự phòng thắng.
- **Dễ nhầm:** “Đừng nghĩ kỹ, trả lời ngắn thôi” không ép model nặng; “Cụm từ nghĩ kỹ đi có tự nhiên không?” là câu hỏi về cách viết. Độ dài câu trả lời không tự chứng minh đã chọn model nặng.

### VC-10 — Nói lại

- **Cách nói:** “Nói lại.”; “Nhắc lại phần vừa nói.”; “Tôi muốn nghe lại câu trả lời.”; “Nói lại câu cuối giúp tôi.”
- **Hành vi đề xuất:** đọc lại lời trợ lý đã thực sự phát trong hồ sơ hiện tại; câu “câu cuối” chỉ lấy câu cuối đã đọc. Nếu lượt trước bị ngắt, chỉ lặp phần đã nghe, không tự đọc phần bị hủy. Bỏ qua các câu xác nhận điều khiển khi tìm câu trả lời nội dung gần nhất. Không gửi lại câu hỏi cho model để sinh đáp án khác. Có thể dùng âm thanh tạm đã có nếu hợp lệ; nếu phải tạo giọng đọc mới thì vẫn kiểm tra ngân sách và tính tiền TTS.
- **Câu đáp:** phát trực tiếp nội dung cần lặp, không thêm “Tôi xin nhắc lại…” trước mỗi lần. Nếu chưa có: “Chưa có câu trả lời đã đọc để nhắc lại.” Nếu không đủ tiền API, có thể dùng Piper cục bộ theo L-12 khi đã sẵn sàng; nếu không có thì hiển thị phần chữ và báo chưa phát được giọng. Không hứa giọng dự phòng đã hoạt động khi chưa kiểm thử.
- **Dễ nhầm:** “Để tôi nói lại câu hỏi” là người dùng muốn tự nói; “Đừng nói lại nữa” không lặp; “Viết câu nói lại cho dễ hiểu” là yêu cầu biên tập. “Thử trả lời lại bằng cách khác” là yêu cầu nội dung mới, không lặp giọng cũ.

## 5. Hai mức dừng theo L-10

### VC-11 — Hủy câu trả lời, giữ phiên

- **Cách nói khi trợ lý đang phát lời:** “Thôi.”; “Dừng.”; “Dừng lại.”; “Im đi.”
- **Cách nói rõ đối tượng:** “Dừng câu trả lời.”; “Hủy câu trả lời này.”; “Ngừng nói câu này.” Có thể dùng khi lượt còn đang xử lý, chưa phát ra tiếng.
- **Hành vi:** hủy lượt đang chạy, hủy yêu cầu model/TTS còn chờ của lượt đó, xóa hàng đợi âm thanh và bỏ gói lời cũ đến muộn. Giữ phiên, trạng thái nghe/nhìn, hồ sơ và tiền. Lưu lịch sử chỉ phần đã phát. Ánh xạ mức này tới `interrupt`, không tới `session_stop`. Esc cũng hủy lượt.
- **Câu đáp:** không đọc thêm lời xác nhận sau “im đi” hoặc “dừng”. Giao diện có thể ghi “Đã hủy câu trả lời.” Không nói “đã dừng phiên”.
- **Dễ nhầm:** “Dừng phiên” thuộc VC-12; “Nút dừng nằm ở đâu?”, “Đừng dừng lại”, “Dừng ở đoạn này có nghĩa gì?” không hủy bằng cách tìm từ khóa. “Dừng”, “thôi” đứng riêng khi không có lời đang phát và không rõ đối tượng: hỏi “Bạn muốn hủy câu trả lời hay dừng phiên?”; không tự tắt micro. Câu nói thường có thể đã làm lời cũ ngừng do nói chen, nhưng không vì vậy mà đổi trạng thái phiên.

### VC-12 — Dừng phiên

- **Cách nói:** “Dừng phiên.”; “Kết thúc phiên.”; “Kết thúc buổi trò chuyện này.”; “Dừng phiên giúp tôi nhé.”
- **Hành vi:** dừng nghe, nhìn và phát; hủy lượt còn chạy, xóa hình đang giữ và âm thanh chờ; chặn mọi cuộc gọi API mới của phiên, kể cả giọng xác nhận hoặc tóm tắt tự động. Tiền đã phát sinh vẫn cộng; ghi chú và lịch sử xử lý theo chính sách đã được duyệt, không tự xóa. Nút **Dừng phiên** có cùng tác dụng. Ánh xạ tới `session_stop`; `interrupt` riêng lẻ không đủ thực hiện việc này.
- **Câu đáp:** hiển thị “Đã dừng phiên. Bật lại bằng nút hoặc phím tắt.” Không tạo lần gọi TTS mới để đọc câu xác nhận. Chỉ báo đã dừng sau khi hiệu lực dừng đã áp dụng.
- **Dễ nhầm:** “Dừng” khi đang nói thuộc VC-11; “Đừng kết thúc phiên”, “Sau khi kết thúc phiên thì còn ghi chú không?”, “Gõ chữ dừng phiên vào tài liệu” không dừng phiên. “Tóm tắt buổi” cũng không tự kết thúc phiên.
- **Tiếp tục:** phải bấm nút hoặc dùng phím tắt; không thể nói “tiếp tục” qua micro đã tắt. Không tự bật lại nghe/nhìn chỉ vì nối lại mạng.

## 6. Nhớ việc và tóm tắt

### VC-13 — Lần trước dừng ở đâu

- **Cách nói:** “Lần trước mình dừng ở đâu?”; “Buổi trước tôi đang làm tới đâu?”; “Nhắc lại việc đang dở lần trước.”; “Mình tiếp tục việc hôm trước từ đâu?”
- **Hành vi:** tìm ghi chú của buổi trước thuộc hồ sơ hiện tại, nêu việc đang dở và bước tiếp theo có căn cứ. Không tự đổi hồ sơ hoặc đọc ghi chú của hồ sơ khác. Nếu có nhiều việc không phân biệt được thì hỏi việc nào; không chọn bừa. Không dùng ảnh hiện tại để bịa lịch sử.
- **Câu đáp:** “Lần trước bạn dừng ở {việc có trong ghi chú}.” Sau đó nói bước tiếp theo. Nếu chưa có: “Chưa có ghi chú buổi trước. Bạn nhắc lại việc đang dở nhé.” Không đọc nguyên dấu ngoặc mẫu.
- **Dễ nhầm:** “Con trỏ đang dừng ở đâu?” là câu hỏi màn hình; “Trong câu này, lần trước mình dừng ở đâu có tự nhiên không?” là câu hỏi biên tập. “Hôm trước ở hồ sơ nào?” chưa đủ để tự đổi sang hồ sơ khác.

### VC-14 — Tóm tắt buổi

- **Cách nói:** “Tóm tắt buổi.”; “Tóm tắt buổi làm việc này.”; “Nhắc ngắn những việc mình vừa làm.”; “Tổng kết cuộc trò chuyện hôm nay giúp tôi.”
- **Hành vi đề xuất:** tóm tắt phần đã có trong phiên/hồ sơ hiện tại: mục tiêu, kết quả có bằng chứng, việc chưa xong và bước tiếp theo. Không mặc định quét tất cả hồ sơ hoặc mọi phiên trong ngày; câu “hôm nay” nếu có nhiều phiên thì hỏi phạm vi. Không tự kết thúc phiên hoặc bật lại nguồn dữ liệu đã tạm dừng. Việc tóm tắt không tự cấp quyền lưu mới; chỉ báo đã lưu khi bộ nhớ đã lưu thành công theo chính sách được duyệt. Nếu cần model, kiểm tra tiền và quyền gửi bối cảnh như lượt thông thường.
- **Câu đáp:** “Buổi này bạn đã {kết quả có căn cứ}.” Tiếp theo nói việc còn lại; không đọc dữ liệu riêng tư không cần thiết. Nếu phiên chưa có nội dung: “Buổi này chưa có nội dung để tóm tắt.” Nếu hết tiền: báo chưa tạo được bản tóm tắt mới, không bịa một bản như đã xử lý xong.
- **Dễ nhầm:** “Tóm tắt buổi họp trong tài liệu này” là tóm tắt nguồn được chỉ định, không phải ký ức phiên; “Đừng tóm tắt buổi này” không tạo tóm tắt. “Tóm tắt rồi dừng phiên” là câu ghép, xử lý theo mục 7.

## 7. Gửi câu hỏi ngay

### VC-15 — Gửi ngay bằng “xong”/“hết” ở cuối câu (L-17)

- **Cách nói:** “Lỗi này nói gì, xong.”; “Chỉ giúp tôi bước tiếp theo, hết.”; khi đã có câu hỏi đang chờ: “Xong.” hoặc “Hết.”
- **Hành vi:** hiểu từ cuối là dấu người dùng chủ động gửi, chốt ngay thay vì đợi đủ 5 giây. Bỏ đúng từ dấu kết thúc khỏi câu hỏi gửi model và lịch sử nội dung; giữ nguyên phần câu hỏi. Chốt một lần, dùng bản soạn hợp lệ nếu có; không gọi thêm chỉ để lặp yêu cầu đã chuẩn bị. Nếu bản cũ bị hủy hoặc nội dung thay đổi, chỉ phát câu trả lời hợp với nội dung chốt. Không phát trước `turn_final_ms`.
- **Câu đáp:** không đọc “đã gửi”; giao diện hiện “Đã gửi câu hỏi.” rồi phát câu trả lời khi sẵn sàng. Nếu không có câu hỏi đang chờ: “Chưa có câu hỏi đang chờ gửi.” Không gửi marker đơn lẻ thành câu hỏi cho model.
- **Dễ nhầm:** “Công việc chưa xong”, “Dung lượng đã hết”, “Đọc chữ hết”, “Viết câu có từ xong” là nội dung, không tự chốt hoặc xóa từ. “Xong rồi hãy dừng” không có marker ở cuối. Nếu không chắc đó là nội dung hay dấu gửi, không cắt chữ; có thể tiếp tục chờ hoặc hỏi rõ. Lời trích/âm trợ lý/ảnh có chữ xong không chốt lượt. “Hết” không thay cho dừng phiên.
- **Phím tương đương:** Enter/Space trên vùng điều khiển trang khi có lượt chờ. Không chặn thao tác gõ, phím lặp do giữ phím, bộ gõ tiếng Việt hoặc hộp thoại trình duyệt/GNOME; không gửi hai lần cùng lượt. Micro đã tắt thì không thể dùng marker nói để bật lại.

## 8. Câu ghép, trạng thái và chi phí

| Tình huống | Cách xử lý đề xuất cho la-brain |
|---|---|
| “Chuyển sang code rồi nghĩ kỹ câu này: …” | Chọn `code`, dùng gợi ý mới từ lượt nói sau; model nặng trả lời câu hỏi kèm theo bằng hồ sơ code, không gọi hai đáp án |
| “Tạm dừng nhìn, nhưng cứ nghe tôi.” | Chỉ dừng nhìn, giữ nghe; không suy ra cần bật nghe nếu nó đã dừng từ trước |
| “Tạm dừng nhìn rồi tiếp tục nhìn ngay.” | Ý mâu thuẫn: ưu tiên giữ/dừng nhìn, hỏi người dùng muốn trạng thái nào; không tự bật hình trong lúc hỏi |
| “Dừng phiên rồi bật nghe lại.” | Áp dụng dừng phiên; bật lại phải bằng nút/phím tắt, không tự mở micro |
| “Tóm tắt rồi dừng phiên.” | Nếu thứ tự rõ và đủ tiền/quyền, tóm tắt trong phiên còn hoạt động rồi dừng phiên sau khi phát xong. Nếu không tạo được tóm tắt thì báo bằng chữ và dừng phiên. Trong lúc chờ, “dừng phiên ngay” phải hủy ngay; sau khi dừng không gọi thêm model/TTS |
| “Nói lại và nghĩ kỹ hơn.” | Hỏi muốn nghe nguyên câu cũ hay nhận phân tích mới; chưa tạo thêm TTS hoặc gọi model nặng |
| Đã hết ngân sách nhưng người dùng nói “nghĩ kỹ đi” | Không gọi model; nêu giới hạn tiền. Lệnh dừng/tạm dừng vẫn phải hoạt động |
| Lệnh trùng do gửi lại sau mất kết nối | Chỉ áp dụng một lần; không tự bật nguồn, lặp âm thanh hay cộng thêm cuộc gọi |

Các dòng có nhãn **đề xuất** là chi tiết hành vi để la-lead/la-brain đối chiếu contract, không phải ngưỡng đang chờ chủ dự án. L-18 đã duyệt các ngưỡng L-04; ngưỡng nói chen, tạm dừng và thời gian phản hồi theo `acceptance.md`. Không thêm ngưỡng độ tin cậy nhận dạng hoặc thời gian thực thi mới ở tài liệu này.

Mọi lần gọi model/TTS phát sinh từ nghĩ kỹ, nói lại, nhớ việc hoặc tóm tắt đều chịu ngân sách chung, kể cả thử lại. Không gọi model chỉ để tạo câu xác nhận điều khiển rõ ràng. Khi cần báo dừng mà không còn được gọi TTS, dùng chữ trên giao diện; không đọc key hoặc dữ liệu riêng tư thành tiếng.

## 9. Bảng đối chiếu cho người triển khai

| Ý định | Đích xử lý | Ràng buộc |
|---|---|---|
| VC-01–04 | Chọn hồ sơ, nạp dữ liệu theo manifest L-08 | ID `code`, `nestwidget`, `viet-tai-lieu`, `chung`; prompt và gợi ý khớp nhau |
| VC-05–06 | Điều khiển nghe | Không nhận lệnh qua micro đã tắt; không tự mở quyền thiết bị |
| VC-07–08 | Điều khiển nhìn | Không dùng ảnh cũ, không tự mở rộng nguồn chia sẻ |
| VC-09 | Chọn model cho một câu hỏi | Không vượt tiền; phân biệt cờ chờ với model đã thực sự dùng |
| VC-10 | Phát lại phần lời đã nghe | Không gọi lại model như câu hỏi mới |
| VC-11 | `interrupt` theo L-10 | Hủy lượt, giữ phiên; Esc cùng tác dụng |
| VC-12 | `session_stop` theo L-10 | Dừng nguồn và chặn gọi mới; chỉ bật lại bằng nút/phím tắt |
| VC-13 | Ghi chú buổi trước của hồ sơ hiện tại | Thiếu ghi chú thì nói rõ, không bịa |
| VC-14 | Tóm tắt phiên hiện tại | Không tự lưu hoặc kết thúc phiên |
| VC-15 | Chốt lượt gửi ngay | Marker cuối câu có chủ ý; bỏ marker, không gửi trùng, không nhầm với dừng phiên |

la-brain chuyển yêu cầu điều khiển cho tầng kết nối và voice; không chỉ yêu cầu model nói “đã dừng” mà bỏ qua thay đổi trạng thái thật. Tên trường và xác nhận trên dây theo contract do la-lead gộp; các tên mới ngoài L-10 cần đối chiếu contract, không suy ra trực tiếp từ mã VC.

## 10. Chuẩn bị kiểm thử

Với mỗi VC, la-qa chuẩn bị ít nhất một cách nói chuẩn, một biến thể tự nhiên, một câu phủ định/nhắc đến lệnh và trạng thái trước/sau. Chấm **ý định và tác động thật**: đúng câu trả lời mẫu mà không đổi đúng trạng thái vẫn là lỗi. Dùng hồ sơ, âm thanh giả và ảnh mẫu trong `tests/fixtures/`; không dùng màn hình cá nhân.

Kiểm tra riêng: “dừng” khi đang phát và khi im; “dừng phiên” khi đang phát hoặc đang chờ; gói lời đến muộn sau hủy; lệnh bật nghe khi micro tắt; tiếp tục nhìn khi nguồn đã hết; nghĩ kỹ chỉ một câu; nói lại sau bị ngắt; thiếu ghi chú; hết ngân sách; câu trích dẫn từ ảnh; lệnh lặp sau nối lại; câu ghép mâu thuẫn. Đo thời gian bằng các mốc đã chốt trong acceptance, không dùng câu xác nhận nhanh làm bằng chứng tác động đã xảy ra.

VC-15 cần thử cả xong/hết có chủ ý và thuộc nội dung, marker đơn lẻ có/không có câu chờ, nhấn Enter/Space ở vùng điều khiển và trong ô nhập. Thử ngừng dưới 5 giây rồi nói tiếp, nhiều lần STT ra cùng chữ, đạt 4 bản soạn hoặc 40đ theo L-27, hủy khi có byte TTS tới muộn: không phát trước chốt, không gửi trùng, ghi đủ tiền mọi bản bỏ.

T3.1 chỉ bàn giao đặc tả. Chưa có số đo nhận đúng lệnh, chưa có kiểm thử giọng thật và chưa nghiệm thu GĐ3.
