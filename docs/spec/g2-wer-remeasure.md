# G2-WER: kết quả giọng thật và cách đo lại

**T5.46 — 23/10/2026. G2-WER chưa đạt:** lần đọc giọng thật đầu tiên là **16,09%**, cao hơn ngưỡng **≤10%** đã duyệt L-18. Giữ nguyên kết quả này; chỉ một đợt đo mới đủ mẫu sau sửa mới có thể bổ sung kết luận. Chỉ số này thuộc phần nghe của G2-04, không phải mã nghiệm thu mới thay G2-01..G2-05.

## 1. Mốc gốc giữ nguyên

Nguồn cục bộ: `data/wer/20261023-111832-owner.json` ở cây chính, quyền **0600**, không commit. File ghi giọng chủ dự án qua micro, **30 câu, 379 từ chuẩn; 39 thay sai +12 bỏ sót +10 thêm sai =61 lỗi**, WER **16,09%**; không câu bỏ qua, chưa có lần đọc lại. Không lưu âm thanh. Tài liệu này chỉ giữ mã câu và số đo, không chép lời máy nghe được.

| Mã | Số đo và xử lý |
|---|---|
| W12 | Mẫu thu **1,6 giây**, 12 từ chuẩn, 11 thay sai +3 thêm sai; WER câu **116,67%**. |
| W17 | Mẫu thu **1,6 giây**, 13 từ chuẩn, 1 thay sai +12 bỏ sót; WER câu **100%**. |

Theo la-lead 12:16 và [báo cáo T5.45](../spike/t5.45-wer-owner.md), **hai mẫu này thu hỏng và STT đã loại**; không thành lời gửi cho model trả lời trong app. Bản đo cũ vẫn chấm chúng trong tổng. **9,6% sau loại hai mẫu chỉ là số chẩn đoán**, không thay **16,09% chính thức**, không đổi kết quả cũ thành đạt. Không bỏ thêm câu nhận sai để hạ điểm.

T5.45 đã vào main: code **cec7227**, báo cáo **c82dcde**. File gốc có `ended=null`; không suy công cụ đã đóng sạch nguồn thu. Bản sửa lưu mốc kết thúc và đóng nguồn thu chắc hơn, nhưng **chưa phải kết quả đo lại bằng giọng thật**.

## 2. Khi nào được đọc lại?

Giữ luật trong [kịch bản G2, mục 3](g2-owner-session.md#3-đo-độ-đúng-với-giọng-thật): ở chế độ `owner`, không hiện lời nhận dạng/WER từng câu để người đọc chọn kết quả đẹp.

| Tình huống | Cách xử lý |
|---|---|
| Người đọc vấp | Báo ngay, bấm `r`, chọn **1 — đọc vấp**. |
| Đọc khác câu đang hiển thị | Báo ngay trước khi xem/chấm kết quả, bấm `r`, chọn **2 — đọc khác câu**. |
| Có tiếng ồn hoặc bị ngắt trong lúc đọc | Báo ngay, bấm `r`, chọn **3 — ồn hoặc bị ngắt**. |
| **Bộ nhận giọng tự loại mẫu, bản T5.45** | Công cụ **tự mời đọc lại tối đa 2 lần cho mỗi câu** (ngoài lần đầu), giữ từng lần hỏng trong `attempts`, lý do **`stt_tu_choi:*`**. Đây là nhánh kỹ thuật được lead chốt 12:16, không do người dùng chọn sau khi nhìn điểm. |
| Mẫu đã được nhận nhưng máy nghe sai, người đọc không thích kết quả | **Không đọc lại vì lý do này**; giữ lỗi trong điểm. Không gán lại thành đọc vấp/ồn khi chỉ có lời nhận dạng sai làm căn cứ. |

Bản mới bổ sung nhánh STT tự từ chối so với ba lý do đọc lại bằng tay cũ. **Từ chối không đồng nghĩa miễn lỗi hoặc được bỏ câu khỏi mẫu chính thức.** Hết hai lần tự mời mà vẫn bị loại thì giữ kết quả cuối cùng cùng cờ loại, không thử vô hạn hoặc âm thầm bỏ qua. Mọi lần hỏng và lý do vẫn giữ trong file; số lần đọc lại phải báo cùng điểm.

Với W12/W17 của đợt cũ, đã xác nhận thu hỏng để chẩn đoán/sửa công cụ, nhưng **không sửa ngược file cũ hoặc thay riêng hai câu để công bố lại điểm 30 câu**. Sau sửa, đọc **toàn bộ 30 câu** thành đợt mới. Chỉ đọc lại hai câu để kiểm lỗi kỹ thuật thì ghi rõ kiểm riêng, không phải nghiệm thu WER.

## 3. Chốt trước khi đọc đợt mới

1. **Bản chạy:** ghi hash main có T5.45 đã review, cấu hình Whisper, thiết bị/micro, ngày giờ và người đọc. Không tự dùng WIP chưa gộp hoặc lấy test offline làm kết quả giọng thật.
2. **Mức thu:** đợt cũ ghi **`capture_volume = Volume: 1.00` (100%)**, L-20 yêu cầu **50%**. Người phụ trách chốt/kiểm mức 50% **trước câu đầu**, ghi `capture_volume` vào kết quả; không đổi mức thu/thiết bị giữa các câu để cứu điểm. Không tự đổi cài đặt máy từ tài liệu này. Lần mới khác cả mức thu và bản sửa, nên không quy mọi cải thiện cho riêng một yếu tố.
3. **Bộ câu:** giữ [30 câu cũ](g2-wer-script.tsv), đủ bốn hồ sơ, **379 từ chuẩn** theo cùng cách chuẩn hóa. Chốt hash TSV, manifest và từ gợi ý trước khi đọc; không sửa câu chuẩn, thêm cách viết tương đương hay nới quy tắc chấm sau khi thấy lỗi.
4. **Không đưa đáp án vào bộ nghe:** không chép câu chuẩn hoặc ghép lời chuẩn thành `initial_prompt`, hotwords hay lịch sử nhận dạng. Gợi ý chỉ là danh sách từ theo hồ sơ đã chốt, không phải văn bản người dùng sắp đọc. Không chỉnh gợi ý giữa buổi theo lỗi vừa thấy.
5. **Hotwords:** lượt chính giữ **`stt.hotwords=false`**, đúng mặc định T5.45. Nếu thử `true` hoặc thay danh sách gợi ý, chốt danh sách/cấu hình trước câu đầu và làm **một lượt riêng có nhãn**, cùng bộ 30 câu; lưu tệp riêng, báo cả hai kết quả. Không trộn câu tốt của hai lượt, không dùng điểm hotwords không nhãn thay lượt chính.
6. **Quyền chạy:** chờ la-lead bố trí sau buổi hiện tại. Trước khi đo phải dừng đúng máy chủ app, không nạp Whisper thứ hai cùng VieNeu, giữ kiểm GPU tối thiểu của công cụ. Đo bằng `.venv/bin/python -m server.voice.wer_session --speaker owner`, không thêm `--show-result` hay `--save-audio`; giữ công cụ không gọi LLM/TTS/API.

Lần soạn tài liệu **không chạy lệnh trên**. Sau reboot 11:55:37, lệnh lead 12:11 vẫn giữ: không GPU/8770/API/Firefox/smoke/test nặng tới khi lead báo xong/cho lượt đo mới.

## 4. Số nào chính thức, khi nào được ghi đạt?

| Chỉ số | Ý nghĩa và cách dùng |
|---|---|
| **`summary.overall` của đợt giọng thật đủ 30 câu** | **Điểm chính thức của đợt.** Cộng lỗi thay/bỏ/thêm của kết quả cuối mỗi câu, chia tổng từ chuẩn; không lấy trung bình WER các câu. Giữ cả câu cuối còn bị loại trong điểm đầy đủ, không tự biến chúng thành đúng. Các lần trước khi đọc lại hợp lệ giữ ở `attempts` và báo riêng, không chọn lần tốt nhất. |
| **`summary.overall_as_app`** | Chỉ tính các câu không bị STT loại, phản ánh phần app sẽ chuyển tiếp. **Chỉ để chẩn đoán**, phải ghi số câu/từ và danh sách mã bị loại; không thay `overall` hoặc dùng mẫu ít hơn 30 câu để ghi đạt. |
| **16,09% cũ / 9,6% chẩn đoán cũ** | Giữ làm mốc trước sửa. Không phải điểm đo lại, không thay đổi khi triển khai T5.45. |

Để chốt **G2-WER đạt**, đợt mới phải đủ **30/30 câu, không bỏ qua/thiếu**, cùng bộ chuẩn và quy tắc chấm; `summary.overall.wer` **≤0,10 (10%)**. Đánh giá trên giá trị gốc, không làm tròn để cứu điểm. Nếu thiếu mẫu, còn lỗi lưu/kết thúc chưa chốt hoặc điểm >10% thì ghi **chưa đạt/chưa đủ bằng chứng**, không lấy điểm đã lọc làm thay thế. Chốt WER không tự chốt các phần hỏi đáp, độ trễ, tiền và chia sẻ/con trỏ của G2.

Báo cáo mới chỉ đưa vào repo: đường dẫn tệp cục bộ, hash bản/cấu hình/bộ câu, mức thu, nhãn hotwords, số câu/từ/lỗi, WER chính thức/theo hồ sơ, điểm chẩn đoán với cỡ mẫu, số lần đọc lại/lý do và mã câu bị loại/bỏ qua. **Lời nhận dạng/câu nghe sai và âm thanh giọng thật không chép vào repo hoặc gửi ra ngoài.** File kết quả mới quyền 0600, trong `data/wer/`, không ghi đè đợt cũ.

**Trạng thái T5.46:** chỉ soạn cách đo lại, **0đ**, chưa có lần đo mới. [G2-WER trong bảng điều kiện](g2-go-no-go.md) giữ **chưa đạt** tới khi có bằng chứng mới đủ mẫu và được chốt.
