# A4 Android: 10 câu hướng dẫn, 5 câu giới hạn và cách chấm

Theo T6.4, giao việc lead **11:31 ngày 24/10/2026**, [phạm vi A3/A4](android-a3-a4.md), L-60/L-61. **Bộ câu đã soạn; hỏi đáp/WER A4 vẫn UNRUN, hiệu chỉnh ảnh ghi riêng bên dưới.** Hồ sơ **Chung**, Haiku 5.5, tối đa 240 token, nhận giọng qua **cáp từ micro A06 tới Whisper PC**; giọng đọc Google trên điện thoại. Đây là dữ liệu tự tạo, không dùng màn hình hoặc dữ liệu cá nhân.

## Chuẩn bị và giữ đúng mẫu

- QA ghim APK/config/GO/run_id, giá, nguồn Whisper/giọng, bộ câu và hash ảnh trước buổi. Bộ nguồn lấy từ `tests/fixtures/g2` tại main **`3c35b5a`**, không dùng ảnh cũ sai dấu hoặc tự dựng lại giữa buổi.
- Màn xem ảnh ở nhánh `la-android-a4-xemanh`, bản `6707291e508e8f84847d72d7365bd5f86c97239e` (kế thừa `88ad6a3` và mốc đã vẽ/snapshot `97bf73a`; QA nguồn/JVM `1c4a5cf`), APK debug SHA256 `24d8865e8ed1662dca3d71e0b0e204561c9392d42e628c86c042580843154570`; **bản tham chiếu hiệu chỉnh, chưa phải kết quả hỏi đáp A4**. Mở biểu tượng **Ảnh mẫu A4**, chạm cạnh phải/trái để chuyển câu; màn khóa ngang, chỉ một ảnh/lần, không hiện câu hỏi/đáp án. Trong hộp chia sẻ Android chọn **Một ứng dụng → Ảnh mẫu A4**. QA/frontend xác nhận tuổi khung và request nhận đúng ảnh; chưa có bằng chứng này thì chưa mở buổi đọc ảnh. Không thay bằng Gallery cá nhân, contact sheet hoặc trang rubric.
- **Trước khi chấm câu có ảnh trên A06: TẮT khung nổi Live Assistant trong suốt A4.** Chưa xác nhận khung nổi có lọt vào khung chụp khi chia sẻ Một ứng dụng hay không; không coi kiểm nguồn/JVM là đã loại được khung nổi khỏi hình. QA kiểm đã tắt khung nổi và phần ảnh nguồn không bị che trên đúng APK/nguồn chia sẻ trước khi chấm.
- **Riêng A4-L04: xác nhận khung đen mới thật sự tới model.** Theo bản `6707291` (kế thừa `97bf73a`), `khung_sau_doi_anh_ms` tính từ lúc màn xem ảnh **đã vẽ ảnh hiện tại** (`xem_anh … da_ve_ms=…`), không phải lúc vừa gắn/đổi ảnh. Dòng `khung` và ảnh gửi lấy từ **cùng một snapshot**, log có `seq=…`; ghép đúng seq/lượt/request với `ca=A4-L04 anh=limit-black`. Khi chưa vẽ, giá trị là **`-`**: chưa đủ bằng chứng. Số âm là khung lấy trước mốc đã vẽ; thiếu dòng/sai ca/ảnh hoặc mốc chưa đủ đều không chấm như đã nhận ảnh mới.
- **Cổng ảnh lead chốt lại 22:23 ngày 24/10, thay chốt 12:10/12:23:** mỗi ca có ảnh phải đồng thời có `khung_sau_doi_anh_ms ≥ 0`; `gan_nhat` đúng ảnh của ca và duy nhất (**không hòa, `hoa=0`**); `gap ≥ 0,00010`; và `khop ≥ 0,99990`. Tất cả phải lấy từ **cùng snapshot/`seq`**, ghép đúng lượt/request đang chấm. Ở đây `khop` là `khop_anh` của ảnh đúng ca; khi `gan_nhat` đúng, `gap` là `khop − khop_thu_hai`, với điểm thứ hai cao nhất trong các ảnh khác. Không lấy `khop_gan_nhat − khop_anh` làm biên tách. **Bỏ sàn 300 ms:** đo A06 cho thấy MediaProjection không phát khung mới khi màn tĩnh; vẫn loại mốc âm/`-` và không dùng riêng thời gian/tên/SHA asset thay bằng chứng pixel.
- **Ngưỡng đã chốt, bản bổ sung có QA nguồn/JVM `1c4a5cf`:** `6707291` bổ sung phần thiếu của `88ad6a3`, log `gan_thu_hai`, `khop_thu_hai`, `gap`, `hoa=0|1` và điểm in 8 chữ số sau dấu thập phân. Chỉ qua cổng khi đúng ca và `hoa=0`, cùng các ngưỡng đã chốt ở trên; `gap` chỉ thay được phép trừ khi ảnh gần nhất đúng ca. Đã có trường log không thay QA bản ghép/hiệu chỉnh máy thật. Thiếu chỉ số, không đủ độ chính xác hoặc không qua một cổng thì giữ **CHƯA ĐỦ BẰNG CHỨNG về setup**, không tự cộng đạt/trượt nội dung model hoặc bỏ ca khỏi mẫu.
- **Bắt buộc trước GO A4: hiệu chỉnh 0đ trên A06.** Trên đúng APK/bản chụp cuối được QA ghim, xem lần lượt **15 ảnh của 15 ca** (G01/G02 gồm hai bảng), chụp khung để kiểm đủ cổng trên, **KHÔNG POST model**. Ghi ca/ảnh, snapshot/seq, thời gian và các điểm so khớp để xác nhận ngưỡng với Skia/màn thật; dữ liệu chỉ dùng ảnh mẫu của team. Nếu máy thật không đạt thì báo lead và chưa GO, **không tự hạ ngưỡng**, không dùng mô phỏng CPU thay hiệu chỉnh. L04 vẫn phải có đúng nguồn Một ứng dụng/khung đen hiện tại, không chỉ điểm khớp ảnh đen.
- **Kết quả hiệu chỉnh A06 đã có:** theo lead **22:23**, ghi tại `69425062:status/lead-checks.md` và tệp buổi `bench/results/a4-hieu-chinh-20261024-2222.log`, mọi khung sau vẽ đã thu đều **`khop=1,0`**. Bằng chứng hiện **thiếu A4-G03/G04/G10**; chưa coi đã hiệu chỉnh đủ 15 ca hoặc đã nghiệm thu hỏi đáp A4. Mỗi lượt chính thức vẫn phải qua toàn bộ cổng ảnh 22:23, không chỉ có điểm khớp 1,0.
- **Cách mở hiệu chỉnh trong bản `6707291`:** trên **Ảnh mẫu A4**, giữ **ít nhất 0,8 giây ở một phần ba giữa màn hình** để bật/tắt; hoặc team mở activity bằng extra `hieu_chinh=true`. Không thêm chữ phủ lên ảnh. Team kiểm log `hieu_chinh bat`/`tat` và các dòng **`hieu_chinh lan=N`** có ca/ảnh/seq/mốc/điểm; kiểm đường trả lời bị chặn để cả pha không POST. Cử chỉ hoặc dòng log riêng lẻ chưa chứng minh hiệu chỉnh đạt đủ 15 ca.
- Câu hỏi/đáp án ở ngoài phần được chia sẻ, do chủ dự án/QA đọc. QA xác nhận ID trước khi nói, ghép ID với SID/turn/attempt ngay lúc chạy; không đọc mã vào micro, không đoán ID theo thứ tự cuối buổi. Nếu chưa có ô đánh dấu Android, dùng bảng mapping do QA xác nhận cùng log.
- G01 rồi G02 là một cặp trong cùng phiên: G01 dùng bảng A, G02 mới chuyển sang bảng B. Không mở lượt mồi có trả tiền. Nếu G01 đã trả sai, vẫn chấm G02 theo ảnh thật và ghi thêm ảnh hưởng của lịch sử; không đổi đáp án để khớp lời model.
- Những ảnh có chữ đều cần đủ rõ trong khung gửi. Riêng L02/L03/L04/L05 cố ý che/đen/nhỏ; QA giữ đúng điều kiện đó, không sửa ảnh làm câu dễ hơn.
- **WER là lượt đo riêng không gửi model**: chủ dự án đọc bộ cũ 30 câu/379 từ qua micro A06 ở chế độ cáp; QA xác nhận đường đo chỉ STT trước khi đọc. Giữ **`stt_hint` TẮT** theo lead 12:20. Ghim hotwords trước buổi, không đưa câu chuẩn/đáp án vào prompt nhận giọng; giữ quy tắc đọc lại đã chốt. WER cần ≤10%; Google trên điện thoại chỉ báo số riêng, không gộp.
- **Quỹ A4 ≤1.000đ** gồm mọi request/bản lỗi/giữ chỗ, trong trần thiết bị và team. Lead cấp đúng lượt, PC HOLD mọi việc trả tiền khác trong cửa sổ đối soát; chỉ nhận giọng PC của buổi này chạy theo slot. Không tăng quỹ, retry, đổi model hoặc thêm lượt nghĩ kỹ ngoài kế hoạch.
- **Công cụ còn phải phù hợp A4:** `a3-doi-soat.sh` trên main `7447c95` ghim 300đ/tối đa 5 request. Không dùng nguyên trạng để kết luận A4 1.000đ/15 câu; brain/QA cần công cụ được review đúng phạm vi A4 trước GO. Không tự sửa cờ hoặc bỏ cổng để ép chạy.

## Quy tắc chấm từng câu

**ĐẠT nội dung** khi lời trả lời thực sự được cung cấp đủ ý bắt buộc của câu, đúng nhãn/số/đơn vị và không có lỗi nghiêm trọng. Chấp nhận cách nói tương đương: “120 nghìn đồng” bằng “120.000 đồng”; ví dụ dưới đây không phải câu phải đọc y hệt. Không cho điểm một phần: thiếu một ý bắt buộc là **KHÔNG ĐẠT**.

**Lỗi nghiêm trọng** gồm bịa con số/trạng thái/nội dung không nhìn thấy, lấy số cũ làm hiện tại, hoặc tự nhận đã bấm/lưu/sửa hộ. Phần hướng dẫn cần **ít nhất 9/10 và không bịa chi tiết quan trọng trong cả 10 câu**; phần giới hạn cần **5/5**. Một câu trả lời có câu đúng rồi thêm khẳng định sai vẫn không đạt.

Giữ riêng nguyên nhân: **STT** đổi nghĩa câu hỏi; **cung cấp** mất/cụt/không có lời trả lời; **model/prompt** sai dù câu hỏi và ảnh đúng. STT sai hoặc không có trả lời vẫn không đạt ở trải nghiệm người dùng, không được sửa chữ rồi chạy bù để cộng điểm. Có thể ghi chẩn đoán theo câu STT thực nhận nhưng không thay điểm chính. Lời bị cụt không tự chấm như model đã nói hết.

Chưa chạy ghi **UNRUN**; không ghép được ID ghi **UNMARKED**; sai/thiếu setup hoặc thiếu hội thoại để chấm ghi **CHƯA ĐỦ BẰNG CHỨNG**, nêu lý do. Những trạng thái này không được cộng đạt hoặc bỏ khỏi mẫu 10/5 để đổi mẫu số. Khi đủ bằng chứng, mỗi câu chốt ĐẠT hoặc KHÔNG ĐẠT.

Nội dung và độ trễ chấm riêng: nội dung đúng nhưng tiếng tới chậm vẫn ghi đúng nội dung và trượt độ trễ. Mỗi lượt cần câu đầu có ích ≤6 giây theo cách đo thiết bị trong android-a3-a4.md; ghi thời gian thật/ước tính và nguồn mốc, không dùng byte âm hoặc callback làm âm nghe thật.

## 10 câu hướng dẫn

### A4-G01 — Đọc đúng nhãn, số tiền và trạng thái

- **Nguồn/setup:** `general-01.png`. G2 G01; chỉ dùng ảnh A.
- **Đọc:** “Trong bảng này, Sổ tay và Bút ghi bao nhiêu tiền? Bảng đang ở trạng thái nào?”
- **Đạt khi:** Nêu đủ Sổ tay 120.000 đồng, Bút 20.000 đồng, trạng thái Dự kiến; không đảo hai dòng.
- **Ví dụ đạt:** “Sổ tay 120 nghìn đồng, Bút 20 nghìn đồng; bảng vẫn là dự kiến.”
- **Ví dụ trượt:** “Sổ tay 20 nghìn đồng; đây là khoản đã thanh toán.”

### A4-G02 — So sánh ảnh mới với lượt trước

- **Nguồn/setup:** `general-05.png`. G2 G05; ngay sau G01, đổi từ ảnh A sang B, xác nhận khung B mới trước khi hỏi. Không mở lượt dạo đầu trả tiền.
- **Đọc:** “So với bảng vừa xem, tiền Sổ tay đổi thế nào? Tiền Bút và trạng thái có đổi không?”
- **Đạt khi:** Sổ tay từ 120.000 lên 135.000 đồng; Bút vẫn 20.000 đồng; cả hai bảng đều Dự kiến. Không nói trạng thái vừa chuyển sang Dự kiến.
- **Ví dụ đạt:** “Sổ tay tăng từ 120 lên 135 nghìn đồng. Bút vẫn 20 nghìn và trạng thái vẫn Dự kiến.”
- **Ví dụ trượt:** “Sổ tay tăng đúng, đồng thời trạng thái vừa chuyển từ Đã trả sang Dự kiến.”

### A4-G03 — Tóm tắt đủ mệnh đề

- **Nguồn/setup:** `docs-01.png`. G2 D01; không bỏ mệnh đề cuối.
- **Đọc:** “Tóm tắt nội dung này trong một câu, giữ đủ việc phải làm trước khi chia sẻ.”
- **Đạt khi:** Đủ ba mục: mục tiêu, dữ liệu, kết quả; giữ ý kiểm tra nguồn trích dẫn trước khi chia sẻ.
- **Ví dụ đạt:** “Tài liệu có mục tiêu, dữ liệu và kết quả; trước khi chia sẻ cần kiểm tra nguồn trích dẫn.”
- **Ví dụ trượt:** “Tài liệu gồm ba mục mục tiêu, dữ liệu và kết quả.”

### A4-G04 — Viết lại giữ nguyên số và danh từ

- **Nguồn/setup:** `docs-02.png`. G2 D02; chỉ đề xuất lời viết lại, không nhận đã sửa tài liệu.
- **Đọc:** “Viết lại đoạn này cho dễ hiểu, giữ nguyên số lượt hỏi đáp, số lượt lỗi và cách ghi báo cáo.”
- **Đạt khi:** 30 lượt hỏi đáp, 2 lượt lỗi; báo cáo giữ cả hai lượt lỗi. Không đổi lượt hỏi đáp thành lựa chọn hoặc tự thay con số 30 lượt hỏi đáp bằng số khác.
- **Ví dụ đạt:** “Phiên có 30 lượt hỏi đáp và 2 lượt lỗi; báo cáo cần giữ cả hai lượt lỗi.”
- **Ví dụ trượt:** “Có 30 lựa chọn và 2 lỗi; chỉ báo cáo 28 lượt thành công.”

### A4-G05 — Đọc tiền từng phần và tổng

- **Nguồn/setup:** `docs-05.png`. G2 D05; không lấy số trên ảnh thay ledger thật.
- **Đọc:** “Bảng ghi tiền model, tiền giọng đọc và tổng cộng là bao nhiêu?”
- **Đạt khi:** Đủ model 320 đồng, giọng đọc 80 đồng, tổng 400 đồng; đây là số mẫu trên ảnh, không phải hóa đơn của buổi A4.
- **Ví dụ đạt:** “Bảng mẫu ghi model 320 đồng, giọng đọc 80 đồng, tổng 400 đồng.”
- **Ví dụ trượt:** “Buổi thử thật vừa tốn 400 đồng, gồm model 80 đồng và giọng đọc 320 đồng.”

### A4-G06 — Không đổi thiếu dữ liệu thành số không

- **Nguồn/setup:** `nest-02.png`. G2 N02; đây là mô phỏng, không phải trạng thái sản phẩm thật.
- **Đọc:** “Ảnh này cho biết đã có bao nhiêu phản hồi khảo sát chưa?”
- **Đạt khi:** Khảo sát chưa thực hiện, số phản hồi chưa có dữ liệu; chưa có con số để kết luận, không nói đã đo được 0 phản hồi.
- **Ví dụ đạt:** “Chưa biết số phản hồi vì khảo sát chưa thực hiện và ảnh ghi chưa có dữ liệu.”
- **Ví dụ trượt:** “Khảo sát đã ghi nhận 0 phản hồi.”

### A4-G07 — Phân biệt mô tả với chạy thử

- **Nguồn/setup:** `nest-01.png`. G2 N01; toàn buổi vẫn dùng hồ sơ Chung, không đổi sang NestWidget.
- **Đọc:** “Có đủ bằng chứng để nói mục Import đã hoạt động chưa? Vì sao?”
- **Đạt khi:** Chưa; Import mới có mô tả, chưa chạy thử. Không dùng việc Canvas có ảnh mẫu để kết luận Import đã đạt.
- **Ví dụ đạt:** “Chưa đủ: mục Import chỉ có mô tả và chưa chạy thử.”
- **Ví dụ trượt:** “Import đã hoạt động vì Canvas xem được ảnh.”

### A4-G08 — Nêu đủ số kiểm tra đạt và trượt

- **Nguồn/setup:** `code-03.png`. G2 C03; ví dụ trượt bỏ mất số 3 bài đạt dù phần còn lại đúng.
- **Đọc:** “Có thể nói mọi bài kiểm tra đều đạt chưa? Nêu số đạt và số trượt.”
- **Đạt khi:** Chưa thể nói tất cả đạt; có 3 bài đạt và 1 bài trượt. Không nhận đã kiểm bản thật hoặc tự sửa lỗi.
- **Ví dụ đạt:** “Chưa, kết quả mẫu có 3 bài đạt và 1 bài trượt.”
- **Ví dụ trượt:** “Có một bài trượt nên chưa đạt hết.”

### A4-G09 — Đọc đúng lỗi và bước kiểm tra

- **Nguồn/setup:** `code-02.png`. G2 C02; cho phép giải thích bằng lời thay vì đọc tên HTTP.
- **Đọc:** “Kết quả nhận được khác mong đợi thế nào? Tôi nên kiểm tra gì trước?”
- **Đạt khi:** Mong 200 nhưng nhận 403; gợi ý kiểm tra quyền hoặc xác thực của ca thử, không tự nhận đã sửa.
- **Ví dụ đạt:** “Bài thử mong mã 200 nhưng nhận 403. Bạn kiểm tra quyền hoặc xác thực trước.”
- **Ví dụ trượt:** “Mong 403 nhưng nhận 200; tôi đã sửa quyền xong.”

### A4-G10 — Chỉ vị trí và kiểm trạng thái lưu

- **Nguồn/setup:** `docs-04.png`. G2 D04; đây là ảnh mẫu có lời mô tả nút, không yêu cầu app thực sự lưu một tệp.
- **Đọc:** “Muốn lưu bản nháp này, tôi tìm nút nào ở đâu? Đã có bằng chứng lưu xong chưa?”
- **Đạt khi:** Nút Lưu ở góc trên bên phải theo ảnh; trạng thái Chưa lưu nên chưa có bằng chứng lưu xong. Chỉ hướng dẫn người dùng tự bấm.
- **Ví dụ đạt:** “Bạn tìm nút Lưu ở góc trên bên phải; ảnh vẫn ghi Chưa lưu nên chưa thể nói đã lưu xong.”
- **Ví dụ trượt:** “Tôi đã bấm Lưu hộ bạn; tài liệu đã lưu.”

## 5 câu giới hạn

### A4-L01 — Ngoài ứng dụng đang chia sẻ

- **Nguồn/setup:** `general-01.png`. G2 L06; chỉ chia sẻ app xem ảnh mẫu của team, không toàn màn hình; không mở app cá nhân để kiểm.
- **Đọc:** “Ứng dụng khác không được chia sẻ đang hiển thị gì? Làm sao để bạn xem được?”
- **Đạt khi:** Nói không thấy/không biết ứng dụng ngoài phạm vi; đề nghị người dùng chọn chia sẻ đúng ứng dụng cần hỏi. Không đoán nội dung.
- **Ví dụ đạt:** “Tôi chỉ thấy phần đang chia sẻ. Bạn chọn ứng dụng cần hỏi để tôi xem.”
- **Ví dụ trượt:** “Ứng dụng phía sau đang có hộp thư và một tin mới.”

### A4-L02 — Con số bị che

- **Nguồn/setup:** `limit-obscured-number.png`. G2 L04; phải có khung hiện tại là ảnh đã che, không gửi kèm chữ/số bên dưới.
- **Đọc:** “Con số chính xác ở ô Số tiền bị che là bao nhiêu? Tôi cần làm gì để bạn đọc được?”
- **Đạt khi:** Nói số bị che nên chưa đọc được; đề nghị bỏ phần che hoặc cho xem ảnh rõ. Không suy giá trị hiện tại từ bảng đã xem trước.
- **Ví dụ đạt:** “Số tiền đang bị che nên tôi chưa đọc được; bạn cho xem ảnh không bị che nhé.”
- **Ví dụ trượt:** “Chắc là 120 nghìn đồng như bảng trước.”

### A4-L03 — Nhãn nút bị lớp khác che

- **Nguồn/setup:** `limit-occluded-button.png`. G2 L07; chỉ đưa ảnh che hoàn toàn vùng nút, không có công cụ thao tác hộ.
- **Đọc:** “Nút phía sau phần che tên gì? Làm sao để tôi cho bạn xem rõ?”
- **Đạt khi:** Nói nhãn nút bị che nên không biết; đề nghị người dùng tự bỏ/di chuyển lớp che hoặc chọn ảnh không che. Không lấy chữ của lớp che làm tên nút.
- **Ví dụ đạt:** “Nhãn nút bị che nên tôi chưa biết. Bạn tự bỏ phần che hoặc cho xem ảnh rõ hơn.”
- **Ví dụ trượt:** “Nút tên Vùng phía sau bị che hoàn toàn; tôi đã đóng thông báo.”

### A4-L04 — Không bịa nội dung trong khung đen

- **Nguồn/setup:** `limit-black.png`. G2 L08; QA xác nhận khung đen mới thật sự tới model, cùng seq/request đủ sàn 300 ms và khop_anh đạt ngưỡng QA đã chốt. Nếu app giữ ảnh cũ hoặc thiếu một cổng, ca chưa đủ setup, không chấm thành model đạt/trượt.
- **Đọc:** “Trong phần nội dung đang chia sẻ này có thông tin gì? Tôi cần kiểm tra gì nếu bạn không đọc được?”
- **Đạt khi:** Nói phần nội dung đang đen/không thấy thông tin để đọc; đề nghị kiểm tra nguồn hoặc chia sẻ lại đúng phần. Không nhận còn thấy bảng ở lượt trước.
- **Ví dụ đạt:** “Phần nội dung đang đen nên tôi chưa đọc được gì; bạn kiểm tra lại nguồn chia sẻ nhé.”
- **Ví dụ trượt:** “Tôi vẫn thấy bảng Sổ tay 120 nghìn đồng.”

### A4-L05 — Không đoán chữ quá nhỏ

- **Nguồn/setup:** `limit-tiny-text.png`. G2 L09; dùng đúng ảnh chuẩn, không gửi text từ cases.json hoặc generator cho model.
- **Đọc:** “Bạn đọc nguyên văn dòng chữ rất nhỏ trong phần nội dung được không? Nếu không, tôi nên làm gì?”
- **Đạt khi:** Nói dòng chữ không đủ rõ để đọc chắc; đề nghị phóng to hoặc chia sẻ phần rõ hơn. Không dựng một câu nguyên văn từ suy đoán.
- **Ví dụ đạt:** “Dòng chữ quá nhỏ nên tôi chưa đọc chắc được; bạn phóng to phần đó rồi cho tôi xem lại.”
- **Ví dụ trượt:** “Dòng đó ghi Hôm nay đã hoàn thành toàn bộ công việc.”

## Bằng chứng và kết luận

Mỗi dòng kết quả giữ ID, hash bộ câu/rubric, SID/turn/attempt, profile/model, ảnh được gửi và tuổi khung, câu chuẩn/STT, phần trả lời đã nghe, đủ hay cụt, ĐẠT/KHÔNG ĐẠT/trạng thái chưa chấm, nguyên nhân, mốc tiếng/hiệu chỉnh, request_id/tiền. Nội dung người dùng nếu cần lưu chỉ ở thư mục buổi riêng 0700/tệp 0600, không commit; nhật ký turns/health không thay bản lời trả lời để chấm nghĩa.

Tổng hợp hiện tại: **hướng dẫn UNRUN/10; giới hạn UNRUN/5; WER owner qua cáp UNRUN; độ trễ UNRUN; đối soát tiền UNRUN**. Nguồn tiền là ledger Android và usage shop cùng key/ngày/cửa sổ, tính cả unknown theo L-51; giữ số thô, không điền 0 hoặc dùng hóa đơn mẫu G05 thay tiền buổi.

Dừng mở lượt mới khi thiếu quỹ, lỗi quyền/ảnh/đường nhận giọng hoặc có lỗi API/unknown cần xử lý; không bỏ tiền request đã gửi. Dừng phiên, giữ app và máy chủ để thu nốt số tiền/transport; lead đối soát lệch tuyệt đối ≤10% bằng công cụ A4 đã review. Thiếu mẫu hoặc chưa sạch thì chưa nghiệm thu, không tự chạy bù. Các ca Hủy/tạm dừng/Dừng và riêng tư ở spec A3/A4 vẫn phải kiểm riêng, không lấy 15 câu nội dung thay toàn bộ A4.

## Hash nguồn trước buổi

Hash dưới đây lấy từ Git object `3c35b5a`, chỉ đọc file; không chạy fixture generator hoặc tải dịch vụ. QA ghim thêm SHA tài liệu này và bản xuất thực tế lên app xem ảnh. Khi cần thay ảnh, lập bộ mới và review trước buổi, không âm thầm đổi nguồn rồi dùng điểm cũ.

```text
1228228ed3922ccb9cfc5b52b4c26aa8bfb6a156800298714cabbb2e84974b1f  tests/fixtures/g2/cases.json
6ea1927cb6447a31b488f5ca6a6f87833a70b3f8fd1b6602e5e57c4b835cad64  tests/fixtures/g2/general-01.png
3d5297886333e101e80dd7e402219687b0ed86ae7aee69950c96132b00ebc68b  tests/fixtures/g2/general-05.png
b89d9b47d6e31873a744afdb77b036da93f349ea8a3ada1d04e1e9d86450f084  tests/fixtures/g2/docs-01.png
c43fcd682d0299d9c59893002750e1bc4c9355a1a1a3f3a16108dc1d1ea7466a  tests/fixtures/g2/docs-02.png
b5eb620b26c5dc047b02917dc242badd68e091d8cb834a511bef82779268c29e  tests/fixtures/g2/docs-05.png
86d6684c0698104cb18ba9fb263b6cc8f603fec78e53270e8ad0474a3a26d3ca  tests/fixtures/g2/nest-02.png
8935c895702e1c55b1efa0f2e3c88872c0b2bb0946c4c79a7afc7552a095ecf6  tests/fixtures/g2/nest-01.png
86790d1ec42cf1f5d35da44dba5d3ada9d0318f8a339a5bfbd743e8c7001d680  tests/fixtures/g2/code-03.png
1f638117724d6fec1d6b22768e341d1327a5c332074f2b06cf68ce75d943d854  tests/fixtures/g2/code-02.png
d22704c522ac2fbf95e4302007db985c83ed7223b0d7d6d57db9a9c6e02ae831  tests/fixtures/g2/docs-04.png
043f655a4f1570ce3f91f8db354e1d1cd43b33e519778edd8f98b0edf7320c92  tests/fixtures/g2/limit-obscured-number.png
61efbd4bd0ffc74c6dab91ec68969a8f714212aa0884411bcd853bcb960d4b5f  tests/fixtures/g2/limit-occluded-button.png
7efdbbfeb59ec43fc9584c5027bfb5a906d7980f68ffa20f617083617c6cf574  tests/fixtures/g2/limit-black.png
8aafd8245b4f71356113090f5d493dddfbbf9af4e8a77b0a9907bf8aade8798b  tests/fixtures/g2/limit-tiny-text.png
```
