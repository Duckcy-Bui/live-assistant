# Chủ dự án chọn hướng cho câu đầu GĐ3

**T5.69 — 23/10/2026. **Đã chốt L-57 (23/10 22:18): G3=a.**** La-lead hỏi sau G2; chưa đổi mục tiêu hoặc mở lần thử trả tiền. Có thể trả lời **G3=a/b/c/d**, hoặc nêu cách khác.

**Vướng ở đâu?** Mục tiêu đang duyệt là nghe câu đầu có ích trong **3,5 giây sau khi chốt lượt**. Dữ liệu H/I cho lượt bấm Enter: một nửa gửi được âm đầu trong **4,02 giây**, 90% trong **5,19 giây**; chỉ **9/40** trong 3,5 giây. Riêng đợi phản hồi đầu từ shop có trung vị **2,94 giây**; số này gồm đường truyền/xử lý phía dịch vụ, chưa tách được nguyên nhân. Khi đã có đoạn đầu, giọng trong máy chỉ cần khoảng **0,12 giây** để gửi âm.

**Đây chưa phải số nghe ở loa:** dữ liệu đo tới phía máy chủ, trang phát giả, chưa hiệu chỉnh loa/micro. H/I dùng đầu ra 160 token, bản hiện tại là 240. Không dùng các số này để tự ghi GĐ3 đạt.

| Chọn | Ảnh hưởng thật | Đề xuất cách làm nếu chọn |
|---|---|---|
| **a — Giữ 3,5 giây và tối ưu tiếp** | Khó đạt hơn, có thể kéo dài trước khi nghiệm thu; chưa có bằng chứng ba cách tối ưu sẽ giải hết phần chờ shop. Không chủ động mở thêm yêu cầu dự phòng chỉ để chạy nhanh. | Thử lưu phần hướng dẫn ổn định để dùng lại (T5.40 cache), dùng kết quả nghe tạm nếu sau đó chỉ im lặng (T5.68), câu đầu ngắn có ích. Đo đối chứng trên cùng bản/thiết bị; chưa hứa thời gian hoàn tất hoặc mức giảm. |
| **b — Giữ 3,5 giây, thử mở yêu cầu dự phòng sớm hơn** | Có thể giảm một số lượt đợi lâu, **chưa đo mức lợi**, hai yêu cầu cùng shop vẫn có thể chậm. Tốn tiền cả yêu cầu không được phát. Mốc hiện tại 3,9 giây sau gửi đã muộn hơn mục tiêu 3,5 giây sau chốt. | Team trình mốc mở sớm và trần thử cho lead trước khi đo. Theo kịch bản dưới, nếu mở thêm ở nửa số lượt thì dự trù tăng khoảng **710–1.177đ/giờ**; không tự áp chính sách hoặc gọi thử từ lựa chọn này. |
| **c — Lấy lượt chờ im lặng làm cách dùng/nghiệm thu chính** | Máy có khoảng chờ 5 giây để soạn trước; H/I có **20/20** lượt loại này gửi âm trong 3,5 giây sau chốt. Người dùng vẫn phải chờ khoảng im lặng, không phải trả lời ngay sau nói xong. Đây là **đổi phạm vi nghiệm thu**, không phải Enter đã nhanh lên; nói tiếp có thể làm tốn tiền bản bỏ. | Nếu chọn, chốt lại cách tính mẫu trước đợt mới: báo riêng Enter và số tính từ lúc nói xong, giữ mọi lượt chậm. Chưa bỏ điều kiện Enter khi chưa có duyệt chính thức; chưa coi 20 lượt máy chủ là bộ nghiệm thu nghe thật. |
| **d — Giữ 3,5 giây cho lượt im lặng, nới riêng Enter** | Dễ đạt hơn, nhưng chấp nhận Enter chậm hơn để không phải chờ hết 5 giây. Đây là **đổi ngưỡng**, không cải thiện tốc độ. Đuôi chậm vẫn còn; không bảo đảm mọi lượt đạt ngay. | Đề xuất xin chốt **Enter ≤6 giây**, cùng ngưỡng thường G2; nghĩ kỹ vẫn ≤10 giây. Nếu đồng ý mới sửa tiêu chí, đo đủ mẫu theo L-21 và giữ lượt lỗi. Mốc 6 giây chưa được duyệt cho GĐ3. |

**Đề xuất chung: a trước.** Các hướng cache/STT tạm/câu đầu ngắn còn có thể giảm phần chờ do app mà không đổi mục tiêu hoặc chủ động tăng số yêu cầu. Đo lại rồi mới cân nhắc b hoặc d nếu Enter vẫn chậm; không chọn c chỉ để báo đạt từ nhóm thuận lợi. Đây là đề xuất của la-po, **chưa phải lựa chọn của chủ dự án**.

## Ước tính tiền cho lựa chọn b — không phải số đã đo

[T5.41](../bench/T5.41-PLAN.md) ngoại suy ở **240 lượt/giờ**: khoảng **1.420–2.354đ/giờ**, biên trên giữ cả unknown của I. Tiền trung bình tương ứng khoảng **5,9–9,8đ mỗi lượt**, đã gồm các thành phần có trong lần đo cũ. [T5.66](../server/brain/T5.66-REPORT.md) có hai lượt Enter thắng bằng yêu cầu dự phòng; dữ liệu đó **không đo chính sách mở sớm**.

Để dự trù đơn giản, giả định **mỗi yêu cầu mở thêm tốn bằng một lượt trung bình cũ**, tất cả 240 lượt/giờ là nhóm có thể mở sớm, các phần khác giữ nguyên:

| Số yêu cầu tăng thêm so với hiện tại | Dự trù tiền tăng mỗi giờ |
|---|---|
| Thêm ở nửa số lượt (120 yêu cầu/giờ) | Khoảng **710–1.177đ** |
| Thêm ở mọi lượt (240 yêu cầu/giờ) | Khoảng **1.421–2.354đ** |

Đây là **kịch bản nhạy cảm**, không phải giá chính xác một yêu cầu: trung bình cũ gồm cả TTS/hedge/bản bỏ, số token của yêu cầu mới có thể khác, và bản hiện tại dùng trần đầu ra 240. Không có trần bảo đảm từ phép nhân này; tiền thật có thể cao hơn. Nếu ít lượt Enter hơn thì số yêu cầu thêm tùy chính sách thực tế. Giữ trần **7.000đ/giờ**, quỹ quan sát/nhớ nằm trong trần đó, và trần phát triển chung **20.000đ/ngày**; mọi lần đo cần GO/trần riêng của la-lead.

Nguồn: [T5.66](../server/brain/T5.66-REPORT.md), [CSV 60 lượt](../server/brain/t5.66-turns.csv), [T5.41 số tiền](../bench/T5.41-H-I-projection.json), [T5.58 giọng trong máy](../docs/spike/t5.58-first-audio.md). Không gọi API, chạy thiết bị hay thay cấu hình để soạn bản hỏi này. Mọi lựa chọn vẫn phải giữ độ đúng, riêng tư và ngân sách; câu đệm không được tính là câu đầu có ích.
