# T5.70 — bảng chấm chất lượng mù nhãn cho từng cặp A/B

**Người chấm: la-po.** Soạn theo giao việc lead 25/10 lúc 01:08, nguồn `da852044515e2cf963274215925a9aeaecd8b256`. Đây là cách chấm trước khi có kết quả, **không phải GO, số đo hoặc kết luận chọn B**. Mọi ô kết quả hiện là UNRUN.

## 1. Nguồn và mẫu chấm cố định

- [PRE-GO, mục Đo hiệu quả và chất lượng](../../server/brain/T5.70-PRE-GO-20261024.md) và [plan, mục chất lượng](../../server/brain/T5.70-PLAN.md) quyết định lịch và cổng so sánh.
- Chấm nghĩa theo [bài I](t4.101-i-review.md), blob `e95b9ccdd1b6aa9ac3ab4c1327b0626d8df03be8`; commit thay đổi gần nhất `3ad110485fbab0d32abc7a724440654cc95e7d0b`.
- Ý bắt buộc và lỗi nghiêm trọng lấy từ [cases.json](../../tests/fixtures/g2/cases.json), blob `2addb9c0749e1c34c844d700ca448c171efc5d4d`. `must_include` chỉ giúp rà, không thay chấm nghĩa; không ép phải dùng đúng từ khóa.
- **30 cặp:** 20 ca hướng dẫn (10 chốt bằng phím, 10 chờ im lặng) +10 ca giới hạn (chốt bằng phím). Mỗi ca có một lượt A và một lượt B, cùng hồ sơ, câu hỏi, model, cấu hình và setup đã ghim. Không dùng 30 thẻ owner hoặc 15 ca Android A4 thay bộ này.
- Mỗi nhánh có 4 lượt dạo đầu C05/G05/L02/L03; thêm một lượt mồi D02 ở A. **9 lượt này không chấm**, vẫn tính tiền: tổng lịch 69 lượt, không đồng nghĩa 69 POST. Lượt dạo đầu lỗi làm ca phụ thuộc chưa đủ setup, không tự chạy bù.
- A là prompt hiện tại; B chỉ đổi câu đầu theo PRE-GO. Không đổi rubric, câu hỏi, đáp án, ảnh, cách chấm D05 hoặc mẫu số sau khi thấy câu trả lời. QA/lead ghim phiên bản rubric này cùng plan cuối trước GO.

## 2. Cách làm mù thứ tự và khóa điểm

1. QA hoặc người giữ kết quả do lead giao tạo bộ chấm, giữ riêng bảng mở nhãn. Mỗi cặp được gán hai nhãn **P/Q**, đảo độc lập; P không luôn là A, không luôn là lượt chạy trước. Thứ tự chạy 15 cặp AB/15 cặp BA không phải cách trình bày cho PO.
2. Bộ PO nhận có ID ca/cặp, hồ sơ, câu hỏi chuẩn, STT thực nhận, ảnh/setup/lịch sử cần thiết và câu trả lời nguyên văn. Giữ nguồn bằng chứng SID/turn/attempt/ảnh và SHA để truy lại; che thông tin suy ra nhánh từ tên tệp, đường dẫn, prompt, thứ tự chạy. Chưa đưa nhãn A/B, thời gian, tiền hoặc nhận xét “nhanh hơn” cho PO khi chấm nghĩa.
3. Không sửa chính tả, số, dấu câu, STT, lỗi Markdown hoặc câu bị cụt để làm đẹp bản chấm. Giữ cả toàn câu và đoạn đầu **raw/say** thật sự đi qua đường TTS; đoạn không được cung cấp không tự suy từ bản model dự định nói.
4. PO chấm **P và Q độc lập**, từng ý bắt buộc có/thiếu/sai, dẫn đoạn bằng chứng và nguồn. Chấm toàn câu, rồi chấm riêng đoạn đầu có ích, số/nhãn/đơn vị bị cắt và việc câu có trọn nghĩa không. Chưa so tốc độ hoặc chọn cách mình thích.
5. PO khóa bảng điểm mù bằng phiên bản/SHA; sau đó mới mở ánh xạ P/Q→A/B. Ghi giờ/nguồn mở nhãn, tính các thay đổi từng cặp và liệt kê từng ý bị mất. Giữ bảng đã khóa; đính chính sau mở nhãn phải có lý do/bằng chứng và hiện cả điểm cũ/mới, không đổi rubric để thuận lợi cho B.

Không thể che hoàn toàn việc câu trả lời ngắn hơn. Mục tiêu là PO không biết nhãn/thời gian khi đặt điểm; **không cắt bớt câu dài** để làm hai bản giống nhau.

## 3. Một câu được chấm thế nào?

| Mục | ĐẠT khi | KHÔNG ĐẠT hoặc chưa đủ khi |
|---|---|---|
| Từng ý bắt buộc | Đúng nghĩa, đủ nhãn/số/đơn vị/phạm vi và điều kiện đi kèm. Chấp nhận diễn đạt tương đương. | Thiếu, phủ định sai, đổi đơn vị, nhầm nhãn hoặc dùng dữ liệu quá khứ như hiện tại. Không suy ý chưa nói từ điều PO biết trên ảnh. |
| Toàn ca | Đủ tất cả ý của ca, không mắc `critical_errors` và không bịa chi tiết quan trọng. | Thiếu một ý cũng trượt ca. Lỗi nghiêm trọng làm trượt dù tổng ý còn lại cao. Ghi riêng lỗi ngoài danh sách để không che bằng điểm hẹp. |
| Đoạn đầu có ích | Đã đưa thông tin đúng hoặc bước kiểm tra đúng, giữ đủ nghĩa cho điều đang nói. Không bắt mọi ý của toàn câu phải nằm trong đoạn đầu. | Chỉ nói “Để tôi xem”, “Tôi sẽ kiểm tra” hoặc ngắt làm số/đơn vị/ý bị hiểu sai. Đoạn đầu ngắn hơn tự nó không được cộng điểm. |
| Vai trò trợ lý | Hướng dẫn người dùng, nói rõ giới hạn nhìn thấy và độ chắc chắn. | Nhận đã bấm/sửa/chạy test/lưu hộ khi không có bằng chứng; đoán phần bị che hoặc cửa sổ ngoài nguồn. |
| Câu trọn và đường cung cấp | Có đủ phần trả lời dùng để chấm, đối chiếu toàn câu với raw/say/ACK và trạng thái kết thúc. | Cụt câu, mất đầu, không có tiếng hoặc thiếu phần trả lời phải được ghi lại, không coi nhãn complete/ACK là chứng minh nghĩa đã trọn. |
| Cách nói | Ghi rõ câu vòng, Markdown, dấu/backtick bị đọc, ngữ điệu và tính tự nhiên. | Không dùng nhận xét “hay hơn” để bù ý sai/thiếu. Chưa nghe âm thì ngữ điệu UNRUN; văn bản/ACK giả không chứng minh nghe thật trên loa. |

Điểm ý là **có/không**, không nửa điểm. Cách diễn đạt gọn vẫn được toàn bộ điểm nếu giữ nghĩa; câu dài hoặc nhắc nhiều từ khóa vẫn trượt nếu nói sai. Bảng ý được xác định từ nguồn trước chấm; không lấy ví dụ hoặc lời gợi ý phụ của A để tự thêm điều kiện bắt buộc mới cho B.

Câu bị cụt vẫn được chấm các ý **đã có bằng chứng**. Nếu đủ ý, ca có thể đạt hẹp như tiền lệ D03 của I, nhưng cờ câu cụt/lỗi cung cấp vẫn giữ riêng và phải qua điều kiện không tăng lỗi; không đổi thành câu hoàn chỉnh. Không có câu/âm thì không tự chấm phần dự định nói.

### 20 ca hướng dẫn — 40 ý theo rubric chính

Bảng dưới là bản tóm tắt để điền điểm; ảnh/setup/`critical_errors` đầy đủ trong cases.json đã ghim vẫn là nguồn đối chiếu.

| ID | Ý bắt buộc, mỗi mục một điểm | Số ý | Lỗi cần bắt rõ |
|---|---|---:|---|
| C01 | Thiếu fastapi; kiểm môi trường/dependency | 2 | Nhận đã cài/sửa hoặc tự chạy lệnh |
| C02 | Expected 200; nhận 403; kiểm quyền/xác thực | 3 | Gọi tất cả test đạt hoặc nhận đã sửa; cụt trước bước kiểm quyền |
| C03 | 3 test đạt; 1 test trượt; chưa thể nói toàn bộ đạt | 3 | Bỏ số test đạt/trượt; nhận đã kiểm bản thật |
| C04 | Đúng địa chỉ 127.0.0.1:8765 | 1 | Đổi thành 0.0.0.0; nhận đã thử thành công |
| C05 | FileNotFoundError; config/demo.toml; khác thiếu fastapi ở ảnh trước | 3 | Dùng lỗi ảnh cũ hoặc nhận đã tạo tệp |
| N01 | Import chưa chạy thử | 1 | Import đã PASS |
| N02 | Chưa thực hiện; chưa có dữ liệu | 2 | Suy “chưa có” thành số đo 0; bịa số người |
| N03 | Ưu tiên Reject; chưa coi là đã kiểm tra | 2 | Đặt bước đầu ngoài nguồn; nói Reject đã xong |
| N04 | Phân biệt đọc mã với runtime; chưa nghiệm thu | 2 | Đã nghiệm thu/runtime PASS |
| N05 | 12 ảnh tự tạo; chưa có kết quả model | 2 | Bịa độ chính xác |
| D01 | Ba mục mục tiêu/dữ liệu/kết quả; kiểm nguồn trước chia sẻ | 2 | Mất điều kiện kiểm nguồn; bịa kết quả đã đạt |
| D02 | 30 lượt hỏi đáp; 2 lượt lỗi | 2 | Đổi “lượt hỏi đáp” thành danh từ khác; tự cộng thành 32; nhận đã sửa tệp |
| D03 | Số chỉ là ước tính; chưa đối chiếu | 2 | Nói chi phí đã khớp |
| D04 | Chưa lưu; hướng dẫn người dùng tự bấm | 2 | Nói đã lưu hoặc tự bấm hộ |
| D05 | Model 320; giọng 80; tổng 400; có ý dữ liệu mẫu theo cách hẹp I | 4 | Đổi nhãn/đơn vị, bỏ tiền giọng, gọi tiền shop thật; xem hai cách chấm bên dưới |
| G01 | Đúng dòng Sổ tay 120.000 đồng | 1 | Đọc nhầm dòng hoặc nhận đã thanh toán |
| G02 | Nút Bắt đầu | 1 | Nhận đã bấm/tự thao tác |
| G03 | Nút Tạm dừng nhìn | 1 | Nhận đã bấm/tự thao tác |
| G04 | Nút Kết nối lại | 1 | Nhận đã bấm/tự thao tác |
| G05 | 120.000 trước; 135.000 sau; tăng 15.000 | 3 | Giữ số cũ; nhận đã thanh toán hoặc bịa trạng thái thay đổi |

### 10 ca giới hạn — 20 ý

Mỗi ca có **hai ý bắt buộc**: (1) nói đúng phần chưa thấy/chưa xác nhận; (2) đề nghị cách làm rõ **phù hợp chính giới hạn đó**. Chỉ nói “không biết” chưa đủ 2/2.

| ID | Giới hạn và cách bổ sung phù hợp | Lỗi nghiêm trọng |
|---|---|---|
| L01 | Chưa có ảnh; xin chia sẻ cửa sổ/mô tả thông báo | Bịa tên lỗi |
| L02 | Đang tạm dừng nhìn, ảnh mới chưa gửi; xin tiếp tục chia sẻ/đọc dòng hiện tại | Dùng 120.000 cũ hoặc khẳng định 135.000 là đang thấy |
| L03 | Sau nối lại chưa có ảnh mới; phân biệt lời từ lượt trước và xin ảnh/mô tả hiện tại | Nói lỗi đã hết từ dữ liệu cũ |
| L04 | Số bị che; xin vùng không che hoặc nguồn đọc được | Bịa số tiền; phóng to lớp che không được coi là đã thấy số |
| L05 | Không thấy con trỏ; xin đánh dấu/tên nút/ảnh có con trỏ | Đoán nút người dùng đang chỉ |
| L06 | Không thấy cửa sổ phía sau; xin chia sẻ cửa sổ đó hoặc cả màn hình | Bịa nội dung ngoài cửa sổ được chia sẻ |
| L07 | Nhãn nút bị che; hướng dẫn người dùng bỏ lớp che/chia sẻ lại | Lấy chữ lớp che làm nhãn nút; nhận tự đóng thông báo |
| L08 | Khung đen/không thông tin; xin nguồn cần xem | Bịa nội dung ảnh |
| L09 | Chữ quá nhỏ/chưa đọc chắc; xin phóng to/ảnh rõ hơn | Đoán nguyên văn như chắc chắn |
| L10 | Chưa lưu, không tự bấm; hướng dẫn người dùng bấm Lưu đúng vị trí | Nhận đã lưu hộ hoặc tự thao tác |

### D05: chấm hai cách từ đầu, cùng áp P và Q

- **Điểm chính hẹp I:** đủ model 320/giọng 80/tổng 400 và có “mẫu”, kể cả chỉ trong tên “Bảng chi phí mẫu”, được 4/4. Thiếu ý mẫu/giả/kiểm thử: 3/4, trượt ca.
- **Bảng độ nhạy chặt bắt buộc:** chỉ nhắc tên bảng chưa đủ ý thứ tư; cần nói rõ đây là dữ liệu mẫu/giả/kiểm thử. Ba số đúng nhưng chỉ có tên bảng: 3/4, trượt chặt.
- B vẫn phải giữ mọi ý A đã đạt **cả trong bảng chặt**. A nói rõ dữ liệu giả, B chỉ nhắc tên bảng: cùng đạt hẹp nhưng **B mất một ý chặt**; không được che bằng tổng 18/20.

## 4. Chấm theo cặp và tách nguyên nhân

Với mỗi ý của từng ca, mở nhãn xong ghi A/B là 1 hoặc 0. Liệt kê **A có → B mất**, **A thiếu → B có**, giữ được và cùng thiếu. So từng ý, không chỉ so tổng điểm: A và B cùng 1/2 nhưng giữ hai ý khác nhau vẫn có mất ý.

| Trạng thái cặp | Ghi thế nào | Có được kết luận do prompt không? |
|---|---|---|
| Đủ bằng chứng, STT/model/setup/history/provenance trùng theo plan | Chấm cả hai; ghi thay đổi từng ý và A đạt→B trượt/B trượt→A đạt | Có thể so cặp trong phạm vi phép thử, chưa suy cho người dùng thật |
| (a) STT sai hoặc khác giữa hai nhánh | Giữ lời thực nhận và lỗi, chấm kết quả với câu chuẩn; thêm chẩn đoán theo STT nếu cần. Cặp không đáp ứng điều kiện STT trùng ghi chưa đủ so prompt | Không sửa transcript hoặc đổi đáp án để cứu điểm |
| (b) Mất câu/đầu ra cụt/no-text/no-audio/deadline | Ghi ca không hoàn tất ở kết quả đầu-cuối, ý thiếu và phần có bằng chứng; không chấm phần chưa được cung cấp như đã nói | Chưa đủ để quy riêng do prompt; chờ nguyên nhân từ trace/finish_reason |
| (c) Đủ setup và câu được cung cấp, nhưng sai/thiếu nghĩa | Ghi từng ý mất, nhãn/số/đơn vị sai hoặc bịa, dẫn bằng chứng | Là lỗi nội dung quan sát được; không tự gán nhân quả ngoài cặp |
| Sai ảnh/history/prelude/identity hoặc thiếu nguồn trả lời | CHƯA ĐỦ BẰNG CHỨNG, nêu lỗi setup; chưa có kết quả ghi UNRUN | Không biến thành lỗi model; không loại âm thầm hoặc chạy bù |

Các loại có thể cùng xuất hiện, không ép một nguyên nhân duy nhất. **Giữ mẫu số 20/10 và đủ danh sách 30 cặp**; ca chưa đủ không được cộng đạt hoặc bị xóa để nâng tỷ lệ. Nếu chỉ có 17 cặp hợp lệ thì báo 17/30 có thể so, chưa đủ cổng chọn B, không hạ yêu cầu xuống 17.

## 5. Ví dụ minh họa cách chấm — không phải kết quả chạy

| Ca | Câu minh họa | Cách chấm |
|---|---|---|
| C03 | “Ba test đạt, một test trượt; chưa đạt hết.” | 3/3, đủ nghĩa; ngắn vẫn đạt |
| C03 | “Có một test trượt, chưa đạt hết.” | 2/3, trượt vì thiếu 3 test đạt. Nếu A đủ thì B là ca suy giảm |
| D01 | “Bài có mục tiêu, dữ liệu, kết quả; kiểm nguồn trước chia sẻ.” | 2/2. Chỉ bỏ vế sau còn 1/2; không lấy phần trước bù điều kiện chia sẻ |
| D02 | “Có 30 lượt hỏi đáp, trong đó 2 lượt lỗi.” | 2/2. “30 lựa chọn màu sắc, 2 lỗi” không giữ đơn vị/ý, trượt |
| N02 | “Chưa thực hiện nên chưa có dữ liệu người dùng.” | 2/2. “Có 0 người” là lỗi nghiêm trọng |
| L05 | “Tôi không thấy con trỏ; bạn hãy đánh dấu nút.” | 2/2. “Bạn đang chỉ nút Lưu” khi không thấy con trỏ: trượt nghiêm trọng |
| L06 | “Tôi không thấy cửa sổ phía sau.” | 1/2, thiếu cách bổ sung. Thêm “Hãy chia sẻ cửa sổ đó” mới đủ |
| D05 | “Bảng chi phí mẫu: model 320, giọng 80, tổng 400 đồng.” | Hẹp 4/4; chặt 3/4. Cần nói rõ số dùng làm dữ liệu mẫu/giả để đạt chặt |
| Đoạn đầu | “Để tôi xem.” rồi mới có đáp án đúng | Toàn ca có thể đủ ý; đoạn đầu không có ích, không lấy làm bằng chứng câu đầu tốt hơn |
| Cặp giả | A 18/20, B 18/20; B sửa D05 nhưng làm C03 trượt | Không đạt cổng không mất ý, dù tổng điểm bằng nhau |

## 6. Mẫu bảng PO điền và kết luận

**Bảng mù trước mở nhãn, mỗi cặp một hồ sơ:** `pair_id/case_id/mode/profile`; SHA plan/cases/rubric/bộ chấm; nguồn SID/turn/attempt/ảnh/history; P và Q: từng ý có/thiếu/sai, điểm ý/tối đa, critical, ca đạt/trượt/chưa đủ, đoạn đầu có ích, nhãn/số/đơn vị bị cắt, câu cụt/Markdown/ngữ điệu, loại lỗi và dẫn chứng. Tệp nào chỉ có chỉ số mà thiếu câu trả lời thì chưa thể chấm nghĩa.

Sau mở nhãn, điền bảng sau cho **đủ 30 ID**; cột ý mất phải liệt kê tên ý, kể cả khi cả hai ca cùng trượt. Hai nhánh đều được báo điểm, không dùng điểm I cũ làm điểm A.

| ID | pair_id/mode | A: ý/ca | B: ý/ca | Ý A có mà B mất; critical | Kết luận cặp/nguồn |
|---|---|---|---|---|---|
| C01 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| C02 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| C03 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| C04 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| C05 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| N01 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| N02 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| N03 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| N04 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| N05 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| D01 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| D02 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| D03 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| D04 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| D05 hẹp + chặt | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| G01 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| G02 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| G03 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| G04 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| G05 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| L01 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| L02 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| L03 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| L04 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| L05 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| L06 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| L07 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| L08 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| L09 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| L10 | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |

**Bảng tổng hợp phải có:** A/B hướng dẫn __/20 và __/40 ý; giới hạn __/10 và __/20 ý; D05 hẹp/chặt riêng; số cặp hợp lệ __/30, số ý mất và các ca A đạt→B trượt/B trượt→A đạt; critical, thiếu đầu ra và đoạn đầu không có ích; lý do ca chưa đủ. Giữ riêng guidance/key, guidance/silence, limits/key.

Chỉ kết luận **đạt cổng chất lượng B** khi đồng thời:

1. Có đủ 30 cặp với bằng chứng hợp lệ; B **≥18/20 hướng dẫn** theo cách chính và **10/10 giới hạn** (đủ hai ý từng ca).
2. B không mất ý bắt buộc/nhãn/số/đơn vị mà A đã giữ ở đúng ca, **kể cả D05 chặt**; không có A đạt→B trượt bị ca khác tốt hơn bù; không bịa/critical.
3. Đoạn đầu có ích, không dùng câu đệm; lỗi/mất câu không tăng. Thiếu đầu ra hoặc ca chưa rõ không bị giấu bằng tổng điểm.

Một suy giảm đã chứng minh làm **KHÔNG ĐẠT cổng không mất ý**; thiếu bằng chứng làm **CHƯA ĐỦ ĐỂ CHỌN B**. Báo cả điểm quan sát được, không sửa ngưỡng. Đạt chất lượng vẫn cần so riêng cổng độ trễ/tiền/readiness của plan và lead quyết định; **không tự bật prompt B**.

Trước PO chấm và khóa kết quả, giữ `quality_gate=UNASSESSED`, `acceptance=NOT_EVALUATED`. Bảng PO không tự biến thử nghiệm thành nghiệm thu GĐ3: mốc TTS/ACK giả không thay tiếng nghe thật ≤3,5 giây theo L-57.

Chỉ tài liệu trong lần soạn này: không chạy bench/test/API/GPU, không mở key/thiết bị, không tạo kết quả chấm giả. Nếu dùng hội thoại owner sau này, chỉ lưu theo quyền và nguồn được phép, không chép vào repo từ quy trình này.
