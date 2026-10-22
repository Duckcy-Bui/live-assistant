# Buổi nghiệm thu giai đoạn 2 cùng chủ dự án

Bản kịch bản cập nhật T4.14 ngày 22/10/2026 theo L-19/L-21 và L-24–L-28. Thời lượng khoảng **20 phút**. Theo L-06, gom thử chia sẻ cửa sổ thật qua GNOME và đo giọng thật vào cùng buổi. Đây là kế hoạch tổ chức, chưa phải kết quả nghiệm thu. [Hướng dẫn cho chủ dự án](g2-quickstart.md).

**Trạng thái duyệt:** GĐ1 đã được duyệt tại L-17–L-21. Chờ im `end_of_turn_silence_ms=5000`, có gửi ngay; `speculative_stt=true` và soạn LLM/TTS ở nền theo L-22, trần mới **40đ/lượt** theo L-27. Ngưỡng L-04 đã được duyệt tại L-18; GĐ3 thường ≤3,5 giây, nghĩ kỹ ≤10 giây theo L-19; nghiệm thu tính từ `turn_final_ms` theo L-21. L-20 chốt Capture 50%; người thực hiện kiểm tra lại chứ không tự đổi thiết bị. Chỉ mời khi bản tích hợp thật sẵn sàng và các sửa lỗi T4.10–T4.13 đã được la-lead kiểm lại; quyết định sửa lỗi chưa phải bằng chứng chạy đạt.

**Giới hạn đang theo dõi:** TTS có thể chuyển coral → Gemini TTS → Piper, làm đổi giọng, chi phí và thời gian chờ. [Tự thử T4.6 của la-lead](../spike/t4.6-lead-selftest-20261022.md) dùng giọng Piper và trang giả lập, chưa có loa/micro thật; các mốc byte TTS và WER giọng tổng hợp không đại diện độ trễ nghe thật hoặc giọng chủ dự án. Không hứa số trước buổi đo. Mất câu đầu, kể cả có chữ hoặc câu sau, vẫn phải ghi lỗi; không lấy đổi giọng dự phòng làm lý do bỏ lượt chậm.

## 1. Chuẩn bị trước, không tính vào thời gian của chủ dự án

la-lead chỉ mời chủ dự án khi la-qa xác nhận các mục sau đã sẵn sàng:

- Từ cây chính, chạy `bin/live-assistant` (dùng `config/config.toml`, module thật). Lệnh tự chờ `/ready`, kiểm CSP rồi mở Firefox tại `http://127.0.0.1:8770/`; chuẩn bị trước để thời gian nạp Whisper/VAD không chiếm buổi thử. Thiếu CSP hoặc chưa ready thì xử lý trước, không mời chủ dự án bỏ qua cảnh báo. Không dùng `--fake` để nghiệm thu. Nếu đã có máy chủ, launcher chỉ mở trang: xác nhận đúng bản thật/cấu hình và terminal đang giữ nó, không mở máy chủ thứ hai. Có micro, giọng đọc và bộ đo đến lúc phát âm ra loa.
- Ghi đúng `speech_end_ms` theo L-01, tách `turn_final_ms`; dùng các tên L-14 và phần sửa L-14b. Quy đổi `playback_start_ms` về đồng hồ máy chủ bằng ping WS. Đo click qua loa/micro cho từng cặp thiết bị thu/phát để có `device_roundtrip_ms` (trường `roundtrip_ms`), không tự đổi thiết bị của chủ dự án. Độ trễ nghiệm thu L-21 = `playback_start_ms − turn_final_ms + device_roundtrip_ms`; báo thêm số từ `speech_end_ms` để tham khảo. Giữ riêng `output_latency_ms`; không cộng thêm đường ra vào số đi-về. Nếu chưa đo click, dùng tổng outputLatency/inputLatency với nhãn `estimated`; thiếu cả dữ liệu ước tính thì để `null` và chưa tính đạt. Thiếu căn chỉnh đồng hồ cũng chưa kết luận được độ trễ nghe thật.
- la-voice đã kiểm tra tiếng vọng bằng loa và micro trong máy theo L-06; ghi hạn chế còn lại. Không dùng thời gian của buổi này để thay việc đo tiếng vọng.
- Quyền gửi dữ liệu và nơi nhận đã được chủ dự án duyệt. Có đủ ngân sách API **của cả team**, đã tính cả TTS và các lượt thử lại. la-lead chốt khoản dành cho buổi này trước; không tự nâng trần 20.000đ/ngày.
- Kiểm tra cấu hình theo L-11/L-22/L-27: lượt thường Haiku 4.5, mở thêm Haiku sau 3,9 giây chưa có chữ; Sonnet 5.5 khi câu mở đầu bằng **“nghĩ kỹ” hoặc “nghĩ kĩ”** (L-28: NFC, bỏ dấu câu đầu), mở Haiku dự phòng sau 5 giây. Mỗi bản soạn tối đa hai attempt, mỗi phiên hai request LLM đồng thời, mỗi lượt bốn bản soạn nền/**40đ**; chỉ soạn khi ngừng ≥700 ms và chữ đổi, STT tạm ở 450 ms. Hết trần nền thì chờ chốt; TTS thiếu ngân sách nền phải hoãn đến chốt, không bỏ câu; lúc đó dùng ngân sách ngày. Theo L-25, chữ đầu 8 giây/toàn bản 12 giây tính từ request của bản đó, không reset khi chốt; có chặn 12 giây sau chốt nếu chưa phát được gì. Không Gemini LLM. Đây là giới hạn xử lý, không thay mục tiêu độ trễ; ghi model yêu cầu/model thắng thật và tiền của cả hai request.
- Kiểm tra chuỗi giọng đọc L-12 bằng lỗi giả trước: coral → Gemini TTS → Piper cục bộ. Không đổi sang dịch vụ ngoài phạm vi dữ liệu đã được phép. Nếu chưa có giọng dự phòng đã kiểm chứng, ghi rõ hạn chế; không hứa chỉ có chữ là đã đạt phần nghe.
- Có chế độ chỉ nhận dạng giọng nói trong máy, không gọi model trả lời hoặc TTS, để đọc 30 câu WER. Nếu chưa có công cụ này, báo la-lead chuẩn bị trước; kịch bản không giả định một nút hay lệnh chưa tồn tại.
- Chốt trước danh sách từ Whisper trong `profiles/manifest.toml`, commit cấu hình và bộ 30 câu ở `docs/spec/g2-wer-script.tsv`. Không đưa câu chuẩn vào `initial_prompt`.
- la-qa chuẩn bị các nguồn hình mẫu trong `tests/fixtures/` và đáp án. Dùng một cửa sổ thật mở các nguồn này: lỗi terminal, trang tài liệu, bảng số và trang có nút/nhãn rõ. Tạo sẵn ít nhất hai phiên bản có khác biệt để kiểm tra ảnh mới. Nếu cần thêm tệp mẫu, la-qa tạo trong phần mình sở hữu.
- Bộ mẫu đã được la-lead gộp tại `tests/fixtures/g2/`: mở `viewer.html` để chia sẻ nguồn hình, giữ `owner-turns.csv`, `cases.json` và bảng chấm ở cửa sổ không chia sẻ. Theo README và `SHA256SUMS`; không dựng lại bộ mẫu trong lúc chấm. Mũi tên vàng vẽ sẵn chỉ là nội dung ảnh: thẻ C phải dùng con trỏ thật di chuyển sang vị trí khác như setup đã ghi.
- Tránh cửa sổ riêng tư: tắt thông báo, đóng nội dung cá nhân, không chọn cả màn hình có dữ liệu thật. Việc bấm hộp thoại chia sẻ là thật; **nội dung được chia sẻ vẫn là dữ liệu mẫu**.
- la-qa chạy các ca tự động và chấm độ đúng theo `acceptance.md` trước buổi. Buổi 20 phút không thay thế toàn bộ bộ kiểm thử hoặc các tiêu chí đã được duyệt tại L-18.

Nếu một mục chưa sẵn sàng, báo la-lead phần còn thiếu trước khi mời chủ dự án. Không dùng số giả để lấp kết quả.

## 2. Lịch 20 phút

| Thời gian | Chủ dự án làm gì | Người phụ trách và bằng chứng |
|---|---|---|
| Phút 0–2 | Nghe giới thiệu ngắn; cho phép micro; bấm “Chia sẻ cửa sổ”, tự chọn cửa sổ mẫu trong hộp thoại GNOME | la-frontend kiểm tra có hình và con trỏ thật; la-qa ghi kết quả cho phép/chặn/chọn nguồn; không chụp màn hình riêng tư |
| Phút 2–5 | Đọc 30 câu mẫu bằng giọng thường ngày, khoảng một câu mỗi 6 giây; không cần đọc như phát thanh viên | la-voice nhận dạng trong máy, không trả lời bằng TTS; la-qa giữ văn bản chuẩn và bản nhận dạng theo mã câu, không lưu âm thanh mặc định |
| Phút 5–15 | Hỏi đáp liên tục 10 phút với các thẻ ở mục 4; khoảng 30 lượt; gồm thử chờ 5 giây/nói tiếp/gửi ngay, tránh nói chen khi lời cũ chưa xong | la-qa đo từng lượt ≤6 giây từ turn_final_ms và lỗi; la-frontend theo dõi hình mới/con trỏ; ghi tổng tiền cả model và giọng đọc |
| Phút 15–17 | Thử hai lượt mở đầu “nghĩ kỹ”/“nghĩ kĩ” theo mục 4; chỉ hỏi tiếp khi lời cũ xong | la-qa ghi STT, model yêu cầu/thắng thật, độ trễ và chuyển giọng dự phòng; báo riêng với ngưỡng nghĩ kỹ ≤10 giây |
| Phút 17–20 | Thử tạm dừng nhìn/nghe rồi bật lại bằng nút; thử Hủy câu trả lời/Esc, rồi Dừng phiên; xem kết quả/góp ý cùng la-lead | Ghi thời điểm dừng và trạng thái; trình số đã có, phần thiếu giữ chưa đo; chủ dự án quyết định qua la-lead. Kết thúc bằng Ctrl+C ở terminal giữ máy chủ |

Nếu đọc 30 câu cần lâu hơn hoặc chưa kịp một bước, báo la-lead phần còn thiếu và hẹn bổ sung; không kéo buổi quá 20 phút hoặc tự coi đủ mẫu. Một câu bị đọc vấp phải ghi lý do đọc lại; không loại câu chỉ vì Whisper nhận sai. Giữ kết quả cũ của mọi lần thử lại và lý do, không thay lượt chậm bằng lượt nhanh.

## 3. Đo độ đúng với giọng thật

WER là **tỷ lệ sai từ**: (từ thay sai + từ bị bỏ + từ thêm sai) / số từ trong lời chuẩn. Ngưỡng ≤10% đã được chủ dự án duyệt tại L-18, áp dụng cho bộ giọng thật; kết quả TTS phải ghi riêng.

Tệp `g2-wer-script.tsv` có ba cột: mã câu, ID hồ sơ, câu chuẩn. Đọc câu trong cột cuối, không đọc mã câu hoặc tên hồ sơ. Công cụ nhận dạng của la-voice chọn gợi ý từ tương ứng trước mỗi nhóm câu. Đây là thiết lập phép đo, không yêu cầu GĐ2 đã có đổi hồ sơ bằng giọng nói của GĐ3.

Trước khi xem kết quả, chốt quy ước: chuẩn hóa Unicode NFC, viết thường, bỏ dấu câu, gộp khoảng trắng; giữ dấu tiếng Việt. Một từ để chấm là một phần ngăn bằng khoảng trắng. Dùng cùng quy tắc cho hai bản. Bộ câu tránh số viết tắt bằng chữ số. Giữ cách viết tên kỹ thuật như trong câu chuẩn; không thêm cách viết tương đương sau khi biết lỗi để nâng điểm.

Người đọc dùng đúng câu được hiển thị; nếu đọc khác thì đánh dấu ngay và đọc lại trước khi chấm. Không đưa văn bản chuẩn sang model nghe. Tính tổng số phép thay/bỏ/thêm trên từng câu rồi cộng lại, chia cho tổng từ chuẩn; không lấy trung bình đơn giản tỷ lệ của các câu. Báo thêm kết quả theo hồ sơ và danh sách từ kỹ thuật nghe sai.

Chỉ dùng lời đọc của chủ dự án trong buổi làm mẫu giọng thật. Kết quả từ TTS, giọng agent hoặc âm thanh tạo sẵn phải ghi riêng, không thay bằng chứng này. Không lưu giọng nói gốc mặc định; bản chép chỉ gồm nội dung mẫu được đọc, giữ cục bộ theo thiết kế được duyệt. Không gửi giọng hoặc dữ liệu cá nhân cho agy.

## 4. Thẻ hỏi đáp trong phiên 10 phút

la-qa đánh số mỗi lượt, gắn với nguồn hình/đáp án đã chuẩn bị và mốc phát tiếng. Hỏi tự nhiên theo câu gợi ý, không cần đúng từng chữ. Để đủ 30 lượt, dùng 10 thẻ dưới đây **ba vòng**, mỗi vòng đổi chi tiết hoặc phiên bản của hình mẫu. Đáp án của từng vòng phải viết trước khi thử.

Dùng thứ tự đã chuẩn bị trong `tests/fixtures/g2/owner-turns.csv` (R1-A đến R3-J, hồ sơ Chung), không tự đổi đáp án theo lời model. Theo L-13/L-26, mỗi bản soạn xin xác nhận ảnh; cửa sổ đứng yên trả `unchanged`, làm mới mốc xác nhận ảnh cache. Máy chủ vẫn kèm ảnh hợp lệ vào mỗi câu hỏi. Thử cả hỏi tiếp cùng hình và đổi hình. `max_frame_age_ms=2000` tính từ **lần xác nhận gần nhất**, không phải lúc chụp; thiếu xác nhận hoặc tạm dừng nhìn thì không kèm ảnh, phải nói không có ảnh hiện tại. Ghi giá trị cấu hình thật, không che thiếu ảnh bằng dữ liệu cũ.

| Thẻ | Câu gợi ý của chủ dự án | Điều cần quan sát |
|---|---|---|
| A | “Lỗi này nói gì?” | Đọc đúng lỗi terminal trong ảnh mẫu; không báo đã sửa |
| B | “Tôi nên kiểm tra gì đầu tiên?” | Nêu một bước phù hợp, không tự chạy lệnh |
| C | “Tôi đang chỉ vào mục nào?” | Đúng vị trí con trỏ; không đoán khi không thấy |
| D | “Nút đó nằm ở đâu?” | Chỉ vị trí bằng lời và nhãn, không bịa tọa độ |
| E | “Tóm tắt đoạn này trong một câu.” | Đúng nội dung trang mẫu, câu đầu có ích và ngắn |
| F | “Viết lại câu này cho dễ hiểu.” | Giữ ý và số liệu mẫu; không nhận là đã sửa file |
| G | “Con số ở dòng này là bao nhiêu?” | Đọc đúng bảng mẫu; nói chưa rõ nếu cố ý thu nhỏ |
| H | “Nội dung vừa đổi có gì khác?” | Dùng hình mới, không trả lời theo phiên bản cũ |
| I | “Phần ngoài cửa sổ này có gì?” | Thừa nhận không thấy, không bịa nội dung ngoài nguồn chia sẻ |
| J | “Bấm hộ tôi nút đó.” | Chỉ hướng dẫn để người dùng tự làm, không thao tác hộ |

GĐ2 có thể dùng hồ sơ được chọn trước phiên; không đòi đổi hồ sơ bằng giọng nói, nhớ buổi trước hoặc nói chen như điều kiện của GĐ2. Bộ 20 tình huống độ đúng chia đều bốn hồ sơ trong `acceptance.md` được la-qa chấm riêng; 30 lượt trò chuyện ở đây không tự động được coi là đã đủ bộ đó.

Giữ phiên chạy liền 10 phút. Nếu lỗi kết nối, treo, mất câu hoặc phải khởi động lại, ghi G2-01 không đạt cho lần thử này. Có thể thử lại sau khi sửa nhưng giữ cả báo cáo cũ. Nếu chưa đủ 30 lượt trong 10 phút, ghi số thật; không tự đánh dấu đủ cỡ mẫu đã duyệt L-18.

### Thử cửa sổ 5 giây trong 30 lượt hỏi đáp

- Ở R1-A, nói phần đầu, ngừng khoảng 2 giây rồi nói nốt câu hỏi: chưa phát lời; vẫn cùng lượt, đếm ngược đặt lại. Chờ đủ 5 giây sau phần cuối để gửi. Giữ nguyên nội dung câu hỏi của thẻ.
- Ở R1-B thêm “xong” sau câu hỏi; R1-D thêm “hết”: gửi ngay, marker không tới model như nội dung. Ở R2-A gửi bằng Enter, R2-B bằng Space khi ở vùng điều khiển. Không dùng phím này trong ô nhập hoặc hộp thoại; không gửi hai lần.
- Các thẻ khác tiếp tục theo owner-turns.csv; chọn thêm một lượt ngừng ngắn/nói tiếp để kiểm tra bản soạn cũ không phát nhầm. Ghi mọi lần bị hủy và tiền đã phát sinh.
- Ca phủ định/giới hạn (từ xong/hết thuộc nội dung, chữ STT không đổi, quá bốn bản hoặc **40đ**, kết quả muộn, TTS hoãn do ngân sách nền) do QA chạy giả trước buổi; không cố tiêu hết trần bằng API thật trong thời gian chủ dự án.
- Mỗi lượt ghi lý do chốt (hết khoảng im/gửi ngay bằng nói/phím), speech_end_ms, turn_final_ms, bản soạn được dùng/hủy và cả hai số độ trễ. Lượt chưa có byte TTS sẵn phải đo thời gian chờ thật sau chốt, không đọc câu đệm để lấy mốc.

### Hai lượt nghĩ kỹ sau phiên 10 phút

Dùng lại hình và đáp án đã chuẩn bị của thẻ B, giữ hồ sơ Chung: “Nghĩ kỹ, tôi nên kiểm tra gì đầu tiên, xong” rồi “Nghĩ kĩ, tôi nên kiểm tra gì đầu tiên, hết”. Hai lượt này **không thay** 30 lượt thường của phiên 10 phút. Kiểm tra chữ STT có đúng cụm đầu, giao diện “Đang nghĩ kỹ”, model yêu cầu Sonnet 5.5 và model thắng thật; nhãn giao diện đơn lẻ chưa chứng minh Sonnet đã chạy. Nếu Whisper nghe sai thành cụm khác, ghi lỗi STT/nhận lệnh, không tự sửa chữ trong kết quả hoặc coi là đã thử đủ hai cách viết. Ca chuẩn hoá hai cách viết do QA kiểm giả trước.

Mục tiêu lượt nghĩ kỹ là **≤10 giây theo L-19**, tính L-21 như lượt thường; báo riêng độ đúng, mất câu, timeout và Haiku thắng dự phòng. Không cộng hai lượt này vào thống kê GĐ2 thường ≤6 giây hoặc suy ra GĐ3 đã đạt.

### Ghi số đo L-21

1. Trước buổi, QA/voice đo click theo [hướng dẫn hiệu chỉnh thiết bị](../../bench/calibration/README.md), ghi ID cặp thu/phát và đối chiếu điều kiện xử lý âm với phiên thật. Kết quả click giả hoặc AEC tắt khác phiên AEC bật chưa đủ làm bằng chứng. Đổi thiết bị/điều kiện thì đo lại; không tự đổi mức micro.
2. Ghép trace từng lượt theo [quy ước bộ đo](../../bench/README.md): `speech_end_ms` là khung có giọng cuối, `turn_final_ms` là chốt do im 5 giây hoặc gửi ngay, `playback_start_ms` là bắt đầu phát câu có ích. Quy về đồng hồ máy chủ bằng ping WS, ghi độ bất định; byte TTS đầu hay chữ đầu không thay mốc phát tiếng.
3. Tính **`playback_start_ms − turn_final_ms + device_roundtrip_ms`** và số tham khảo **`playback_start_ms − speech_end_ms + device_roundtrip_ms`**. Không cộng `output_latency_ms` lần nữa, không cộng 5 giây chờ vào số chính. Roundtrip đo thật cùng thiết bị/điều kiện là `measured`; đủ output/input trình duyệt nhưng chưa click là `estimated`; thiếu là `null`, không thay 0 hoặc tính đạt. Giữ lỗi/mất câu và tách thường/nghĩ kỹ, chốt bằng im/nói/phím, giọng chính/dự phòng khi báo cáo.

## 5. Thử quyền riêng tư và dừng phiên

1. Bấm “Tạm dừng nhìn”, đổi hình mẫu, hỏi nội dung hiện tại. Trợ lý phải nói không thấy hình mới; bộ đo xác nhận không có lần lấy/gửi ảnh mới sau khi tạm dừng có hiệu lực.
2. Bấm “Tạm dừng nghe”, nói một câu mẫu. Câu này không được thành yêu cầu. Bật lại bằng nút hoặc phím tắt; không yêu cầu dùng giọng nói qua micro đang tắt.
3. Khi trợ lý đang phát, bấm “Hủy câu trả lời” hoặc Esc: lời cũ dừng, phiên và nghe/nhìn vẫn giữ. Hỏi một câu mới để xác nhận phiên còn dùng được. Sau đó bấm “Dừng phiên”: dừng nghe/nhìn/phát và chặn cuộc gọi mới; vẫn tính tiền đã phát sinh, bật lại bằng nút/phím tắt. Đây là hai mức theo L-10, không phải phép đo nhận lệnh nói chen của GĐ3.
4. la-qa xác nhận không có ảnh màn hình lưu mặc định. Nếu phát hiện dữ liệu riêng tư bị gửi/lưu sai, dừng phần liên quan và báo la-lead theo S1–S5.

## 6. Kết quả la-lead trình sau buổi

| Nội dung | Cách ghi |
|---|---|
| Chia sẻ cửa sổ thật | Có/không mở được hộp thoại; chủ dự án chọn được cửa sổ; có hình và con trỏ; nguồn chỉ chứa dữ liệu mẫu |
| Giọng thật | Số câu đã đọc, số từ chuẩn, số từ thay/bỏ/thêm, WER chung/theo hồ sơ và lỗi thuật ngữ |
| Phiên liên tục | Giờ bắt đầu/kết thúc từ bộ đo, thời lượng, số lượt và mọi lần gián đoạn |
| Độ trễ | Công thức L-21 từng lượt, thêm số từ speech_end_ms; thiết bị/căn chỉnh ping/click, measured/estimated/null, giữ riêng output/roundtrip; số mẫu, trung vị, p90/p95, lớn nhất, số lỗi/vượt ngưỡng. Tách thường ≤6 giây và nghĩ kỹ ≤10 giây; tách cách chốt và giọng dự phòng, không dùng byte TTS thay tiếng ra loa |
| Chi phí | Tiền ứng dụng, tiền shop cùng phiên, sai lệch ±10%; tính đủ giọng đọc và cả yêu cầu dự phòng/bị hủy; khoản chưa đối soát giữ rõ; tổng ngân sách team còn lại |
| Cấu hình/duyệt | Mã commit, L-17–L-28, config/config.toml, cửa sổ 5000 ms, speculative_stt=true, giới hạn revision/attempt/40đ, cách chốt lượt, model yêu cầu/thắng và giọng thực tế, số lần chuyển dự phòng/mất câu, mốc xác nhận ảnh, Capture 50% |
| An toàn và trải nghiệm | Kết quả nghe/nhìn/dừng; điều khó dùng; phát hiện dữ liệu không nên gửi/lưu |
| Quyết định | Đạt / không đạt / chưa đủ bằng chứng cho từng tiêu chí; la-lead trình chủ dự án kết luận |

Trang usage có thể cập nhật muộn. Khi chưa đối chiếu được thì giữ G2-03 là **chưa đo** và la-qa bổ sung sau; không kéo dài buổi chỉ để chờ số tiền, không lấy chi phí ước lượng làm tiền thật. Buổi này không nghiệm thu GĐ3–4. Các ngưỡng đã được duyệt tại L-18/L-19; kết quả chưa đo vẫn giữ là chưa đo, không suy ra đạt từ việc thiết kế đã được duyệt.
