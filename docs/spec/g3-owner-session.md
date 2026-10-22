# Kịch bản nghiệm thu GĐ3 — nói chen và dùng liên tục

Cập nhật T5.28, ngày 23/10/2026. Ghép tiêu chí trong [acceptance.md](acceptance.md), L-17–L-24/L-27/L-36/L-37 và [kế hoạch M1–M3 của la-voice](../spike/full-duplex-plan.md). **Đây là kịch bản, chưa có kết quả đo.** Buổi có chủ dự án dự kiến 25–30 phút cho một điều kiện thiết bị; bộ đo độ trễ/chi phí đầy đủ và các điều kiện khác làm thành phiên riêng, không ép tất cả vào thời lượng này.

**Phạm vi hiện tại:** L-36 tạm không dùng Sonnet; cả câu hỏi thường lẫn “nghĩ kỹ”/“nghĩ kĩ” đều dùng Haiku, giao diện phải báo đúng. L-37 chọn giọng chính VieNeu trong máy, mặc định Ngọc Huyền; dự phòng lần lượt là `gpt-4o-mini-tts` của shop và Piper trong máy. Tự quan sát và nhớ qua buổi **đang chờ chủ dự án duyệt Q1–Q8**, không bật thử với dữ liệu thật hoặc xem là đã nghiệm thu.

**Chưa có buổi đo mới trong tài liệu này. L-36 vẫn HOLD mọi API thật**, kể cả thử một request hoặc lấy usage. Chỉ la-lead mở lại quyền đo phần shop sau khi xử lý sự cố tiền. Lịch dưới là chuẩn bị, không phải lệnh chạy ngay. Giữ lượt GPU của la-qa từ 23:43 cho tới khi lead báo kết thúc; không mở server/nạp Whisper hoặc VieNeu để thực hiện kịch bản trong lúc đó.

## 1. Ai chuẩn bị trước

| Người | Việc chuẩn bị |
|---|---|
| la-lead | Bản gộp/cấu hình Haiku + VieNeu; xác nhận được phép dùng GPU và phần API nào đã mở lại; ngân sách còn lại; thống nhất thiết bị/điều kiện nghiệm thu |
| la-voice | VoiceBridge, engine `fixture`, `cue_prompter`, trace số và `duplex_sweep`; chốt câu/ngưỡng; chuẩn bị lượt xác nhận riêng với VieNeu đúng giọng dùng thật |
| la-frontend | Trang thật Firefox, AEC, tên thiết bị, điều khiển/ngừng/gửi ngay, mốc phát/dừng; cách tạo điều kiện AEC tắt chỉ cho đối chứng |
| la-qa | Bộ đo thực tế, căn chỉnh đồng hồ, click/roundtrip cho từng cặp thu/phát; người chấm ghi nguồn bằng chứng và mọi mẫu lỗi/thiếu |

Sau khi được phép chạy, lệnh bàn giao L-24 là `python -m server.app --config config/config.toml`; `--fake` là bản giả. Trong lúc la-qa giữ GPU, không mở server 8770 hoặc nạp bộ nhận dạng/giọng để chạy kịch bản. Khi GPU được trả, có thể đo phần cục bộ/fixture đã chặn shop; mọi request thật vẫn chờ la-lead mở lại L-36. Không tự suy ra cờ `--fake` của launcher đã ghép được micro/STT thật với Brain giả/TTS fixture: người tích hợp phải chứng minh đúng tổ hợp trước buổi đo. Trong M1–M3 phải có **trang, thiết bị thu/phát, AEC và STT thật**, còn brain có thể giả và giọng đọc lấy fixture. Không dùng voice giả để nghiệm thu nói chen thật. M1–M3 coral là phần đối chứng theo kế hoạch cũ; sau đó đo xác nhận lại M1/M2/M3 với VieNeu đúng giọng, âm lượng, thiết bị và cấu hình dùng hằng ngày. Không chuyển kết luận coral sang VieNeu vì nhịp đọc và tiếng vọng có thể khác.

Mức Capture 50% là thiết lập đã duyệt L-20; xác nhận mức hiện tại trước buổi, không tự nhận trang đã đọc được mức thu. Không đổi âm lượng, mức thu hoặc thiết bị của chủ dự án giữa các mẫu. Ghi cấu hình và thiết bị đang chọn; hiệu chuẩn lại khi đổi cặp thu/phát. Ảnh và tệp âm thử lấy từ `tests/fixtures/`; không dùng màn hình cá nhân. Giọng người đọc chỉ dùng câu chuẩn trong buổi đo, không lưu âm thanh mặc định.

Các ca lệnh cần bật lệnh nói trong phần Cài đặt của phiên đo và ghi trạng thái trước/sau; lựa chọn này có hiệu lực từ lượt mới. Không dùng việc bật lệnh nói để tự bật tự quan sát hoặc ghi nhớ đang chờ duyệt.

## 2. Ba điều kiện thiết bị

| Điều kiện | Cách dùng | Mục đích |
|---|---|---|
| A | Loa/micro tích hợp, Capture 50%, AEC Firefox bật | Điều kiện chính cần quyết định nói chen khi dùng loa |
| B | Cùng loa/micro/mức thu, AEC tắt | Đối chứng, không coi là cấu hình dùng hằng ngày |
| C | Tai nghe Bluetooth do chủ dự án kết nối, AEC bật | Quyết định riêng cho đúng tai nghe đó; không suy kết quả sang loa |

Chỉ đo C khi tai nghe đã được chủ dự án kết nối; không tự ghép/đổi thiết bị. Cách bật/tắt AEC do la-frontend chuẩn bị và được ghi trong báo cáo, không coi tham số URL trong kế hoạch là đã được triển khai. Mỗi điều kiện có kết quả riêng; chưa đo thì ghi chưa đo.

## 3. Phần QA chạy trước khi mời chủ dự án

1. Chạy hồi quy GĐ2: giữ cửa sổ 5 giây, gửi ngay, L-22 giới hạn 2 attempt/bản, 2 request LLM đồng thời/phiên, 4 bản soạn nền/40đ mỗi lượt theo L-27; không phát trước chốt, tính cả tiền bản bị hủy.
2. Chuẩn bị M1: `half_duplex=false`, TTS engine `fixture` phát 30 file coral trong `tests/fixtures/tts/g2/`, STT trong máy; brain giả để không gọi API. Bật trace xác suất VAD chỉ có số ở `data/traces/`. Xác nhận đường đi không vô tình gọi LLM/TTS thật.
3. Chạy M1 cho từng điều kiện được chọn: chủ dự án không cần nói; cần **ít nhất 3 phút âm thanh thực sự phát**, không lấy thời gian im giữa câu làm thời lượng đạt. Ghi số `speech_start` khi chỉ có loa và `false_per_min`. M1 đạt khi **0 lần tự ngắt trong ≥3 phút audio** ở cấu hình được chọn.
4. Dùng `duplex_sweep.py` khảo sát lưới đã nêu trong full-duplex-plan: ngưỡng 0,5/0,6/0,7/0,8/0,9 và thời lượng 200/300/400/500 ms. Đây là chọn cấu hình ứng viên từ trace, chưa chứng minh cấu hình chạy thật đã đạt. Khóa ứng viên trước lượt đo xác nhận; đổi ngưỡng sau khi xem lỗi thì đo xác nhận lại.
5. Chuẩn bị phép đo M2 đến lúc **âm cũ thật sự ngừng ở loa**, không chỉ lúc server gửi `tts_stop`. Phải có mốc bắt đầu giọng người dùng trên luồng thu đã được căn chỉnh, không lưu audio mặc định. Nếu chỉ có số VAD/cue, ghi rõ mức ước tính, chưa tuyên bố đạt ngưỡng nghe thật ≤0,5 giây.

M1–M3 dùng fixture + STT cục bộ + brain giả nên thiết kế không cần tiền API; phải kiểm tra đúng cấu hình thực tế để ghi 0đ. Phần xác nhận với VieNeu cũng dùng brain giả và **chặn hẳn tầng shop** để không có request thật khi HOLD; VieNeu lỗi thì báo lỗi/chưa đo, không tự cho phép shop dự phòng. Thử logic chuyển giọng bằng nhà cung cấp giả. Chỉ kiểm chuỗi shop thật sau khi lead mở lại, trong ngân sách đã cấp. M4 tiếng media là tùy chọn, QA làm riêng, không thay M1–M3.

## 4. Lịch cùng chủ dự án (một điều kiện)

| Thời gian dự kiến | Việc làm |
|---|---|
| Phút 0–3 | Xác nhận thiết bị/AEC/mức thu; mở cửa sổ mẫu; giải thích cách nói theo lời nhắc và nút Dừng phiên |
| Phút 3–7 | Đọc bộ WER trong im lặng để có mốc so sánh của chính người đọc |
| Phút 7–10 | Xác nhận lại M1 ở ứng viên đã chọn: nghe giọng fixture, không nói |
| Phút 10–20 | M2/M3: hai đợt ×10 lời nhắc, đọc câu chuẩn khi trợ lý đang nói, giữ mọi lần bỏ lỡ/chậm |
| Phút 20–25 | Thử lệnh/đổi hồ sơ; xác nhận “nghĩ kỹ” vẫn Haiku. Giới thiệu phần nhớ/quan sát đang tắt, chờ Q1–Q8; xem lỗi và hạn chế |
| Phút 25–30 nếu cần | Đọc bù câu vấp hoặc thảo luận kết quả; không xóa lượt lỗi để thay bằng lượt nhanh |

Nếu một điều kiện cần lâu hơn, ghi phần còn thiếu và hẹn phần đo tiếp qua la-lead; không gán đủ mẫu chỉ vì đã hết thời gian dự kiến. Điều kiện B/C và toàn bộ bộ hồ sơ thực hiện riêng khi chưa đủ thời gian. Phần nhớ/quan sát chỉ lên lịch đo thật sau khi được duyệt và được phép chạy; không điền số đạt từ bản demo giả.

## 5. M2 — bắt được nói chen và dừng đúng lúc

- Dùng `cue_prompter --n 10` theo kế hoạch la-voice, **hai đợt** để có 20 lần nói chen theo cỡ mẫu L-18. Phân bố vào đầu/giữa/cuối câu đang đọc; mỗi câu phải bắt đầu khi loa thực sự còn phát. Ghi trường hợp cue rơi vào khoảng loa im, không tính nó như mẫu đã thử nói chen.
- Một đợt M2 theo kế hoạch voice đạt khi **≥9/10 lần phát hiện** và số dừng hệ thống **≤0,5 giây**. Báo riêng hai tử số/mẫu số và đủ cả 20 mẫu; các lần không phát hiện/không dừng là lỗi, không bị xóa khỏi báo cáo. M2 theo spike không tự thay tiêu chí G3-02: nghiệm thu vẫn đối chiếu mọi lần nói chen và bằng chứng dừng ở loa theo acceptance.
- `speech_start − cue` gồm cả thời gian người phản ứng; không dùng làm độ trễ hệ thống. Công thức `client_stopped_ms − (VAD báo − min_speech_ms_while_speaking)` của spike là **ước tính từ VAD**, cần giữ đúng nhãn; nó chưa tự chứng minh thời điểm âm đầu của người dùng.
- Với mẫu đủ bằng chứng, tính dừng nói chen từ âm đầu người dùng tới âm cũ ngừng ở loa, cùng hệ thời gian. Kiểm tra hàng đợi và gói âm cũ tới muộn không phát lại; phiên, hồ sơ và trạng thái nghe/nhìn còn giữ. Câu hỏi mới không lẫn phần trả lời cũ.
- Đừng lấy thời gian 5 giây chờ chốt câu hỏi mới làm thời gian dừng lời cũ. Nói chen phải dừng âm cũ sớm, còn câu hỏi mới vẫn theo L-17 hoặc gửi ngay bằng xong/hết.

## 6. M3 — nghe đúng câu nói chen

1. Dùng cùng lời chuẩn TSV và cùng người đọc ở mốc im lặng. Nếu dùng kết quả GĐ2 trước đó, chỉ dùng khi thiết bị, model Whisper, gợi ý hồ sơ và cấu hình tương ứng còn khớp; nếu khác thì đo lại mốc.
2. Bộ WER đầy đủ có 30 câu/379 từ. Cho hai đợt M2, dùng 20 câu: **W01–W05, W09–W13, W17–W21, W24–W28** (năm câu mỗi hồ sơ). la-voice chốt gợi ý Whisper đúng hồ sơ trước mỗi nhóm, không đổi giữa câu.
3. Chỉ trong đoạn M3, bật `log_text=true` để giữ bản chép **câu mẫu** và chấm với lời chuẩn. Không ghi giọng gốc hoặc nội dung riêng tư. Khi xong, trả lại `log_text` về giá trị ban đầu; giữ trace VAD chỉ có số. Nếu người đọc lỡ nói nội dung riêng, dừng phần đo và xử lý theo quy định an toàn.
4. Tính WER bằng tổng thay/bỏ/thêm chia tổng từ chuẩn, chuẩn hóa đúng acceptance. So WER câu chen với **đúng 20 câu đó** khi đọc im lặng, không lấy trung bình tỷ lệ từng câu hoặc một tập câu khác.
5. M3 theo kế hoạch voice đạt khi **WER câu chen ≤ WER im lặng +5 điểm phần trăm**. Báo riêng lỗi từ kỹ thuật, mẫu vấp/thiếu và dấu hiệu mất âm đầu. Kết quả tương đối này không tự miễn ngưỡng nghe đúng tuyệt đối ≤10% đã duyệt L-18; nếu hai kết luận khác nhau, ghi rõ và trình la-lead, không tự đổi tiêu chí.

M2/M3 chỉ có tính nghiệm thu giọng thật khi chính chủ dự án đọc; giọng TTS/âm giả làm đối chứng và phải có nhãn riêng.

## 7. Phần GĐ3 còn lại — phiên đo riêng trước/sau buổi

| Nhóm | Mẫu/ngưỡng và bằng chứng |
|---|---|
| Câu trả lời đầu | Sau khi API được mở lại: ≥30 lượt thường và ≥30 lượt nghĩ kỹ, cả hai dùng Haiku theo L-36, giọng chính VieNeu. `playback_start_ms − turn_final_ms + device_roundtrip_ms` ≤3,5 giây/≤10 giây; ghi thêm số từ speech_end_ms, model/giọng thực và phần dự phòng; không tính câu đệm. Chưa đủ hiệu chuẩn/mẫu thì chưa đo đủ |
| Chi phí | Phiên nói liên tục đủ 60 phút, khoảng 240 lượt; API ≤7.000đ/giờ, gồm dự phòng, TTS và mọi bản soạn bị hủy. la-lead mở lại API/cấp ngân sách trước; đối soát shop cùng khoảng thời gian, không suy từ tiền 0đ của M1–M3 hoặc giọng VieNeu. Có request bị bỏ vẫn tính tiền/giữ khoản chưa xác định |
| Hồ sơ | 20 lần đổi bốn hồ sơ, đúng 20/20; prompt/gợi ý/ghi chú đúng hồ sơ, không mang dữ liệu riêng sang |
| Nhớ buổi trước | Chờ Q1–Q8, chưa đo. Sau duyệt: 10 cặp buổi có ghi chú mẫu, ≥9/10 đúng việc dở/bước tiếp; không bịa việc đã làm. Chính sách lưu/xóa/gửi dữ liệu và trần tiền đề xuất chưa tự có hiệu lực |
| Tự quan sát | Chờ Q1–Q8, giữ tắt. Bộ ca, ngưỡng và quỹ giờ trong observe-mode.md đang là đề xuất; chỉ đưa vào phiên thật sau duyệt, tính trong cùng trần 7.000đ/giờ |
| Nghe/nhìn và lệnh | Thử nút và lệnh trong voice-commands.md: dừng khác dừng phiên, micro đã tắt không bật bằng lời, ảnh quá cũ không mô tả như hiện tại, xong/hết không cắt từ nội dung |
| Độ đúng đã giữ từ GĐ2 | Bộ 20 hướng dẫn/10 giới hạn quan sát và WER quiet theo acceptance; chưa chấm đủ thì ghi chưa đủ, không dùng vài câu demo thay cỡ mẫu |

Có thể dùng âm/hình fixture để QA chạy pipeline thật tự động, nhưng phải báo rõ nguồn giả, model/thiết bị thật và giới hạn phép đo. M1–M3 với brain giả không chứng minh độ trễ/chi phí/độ đúng trả lời của Haiku. Sonnet tạm ngừng, chưa có số nghiệm thu theo cấu hình mới; kết quả lượt nghĩ kỹ bằng Haiku không thay số Sonnet khi được mở lại. Các phần nghiệm thu riêng không được đánh dấu đạt vì buổi chủ dự án thuận lợi.

### Phần còn chờ và số đo còn thiếu

Tám câu Q1–Q8 do la-lead gom gồm bốn câu mục 8 [tự quan sát](observe-mode.md) và bốn câu mục 8 [nhớ qua buổi](memory.md); mỗi bản gốc đánh số Q1–Q4. Không tự đánh dấu các đề xuất mới đã duyệt từ việc có giao diện/contract. Ngưỡng nhớ đúng ≥9/10 đã chốt L-18 vẫn giữ, nhưng chưa đo thật trước khi chính sách được duyệt.

| Phần | Trạng thái để điền trước buổi |
|---|---|
| Haiku + VieNeu: 30 lượt thường/30 nghĩ kỹ và độ trễ L-21 | Chưa có bộ đo nghiệm thu GĐ3 đủ mẫu trong kịch bản này; cần giọng thật, âm đầu nghe được và hiệu chuẩn thiết bị |
| M1/M2/M3 với giọng VieNeu trên loa và từng tai nghe | Chưa có kết quả nghiệm thu thiết bị/giọng thật được xác nhận ở đây; số fixture/cue/VAD không thay bằng chứng âm thật |
| WER im lặng/chen | Chưa có bộ giọng thật đủ mẫu tương ứng; WER Whisper nghe TTS không đại diện cho chủ dự án |
| Tiền 60 phút và đối soát shop | Chưa đo đạt theo cấu hình mới; đang HOLD API. Số API 0đ của giọng trong máy/brain giả không đủ để chấm G3-03 |
| Lệnh và 20 lần đổi hồ sơ | Cần bảng ca đúng phiên bản, model và thiết bị; test offline chỉ chứng minh phần đã kiểm, chưa tự đạt buổi nghiệm thu |
| Nhớ/quan sát | Chờ duyệt Q1–Q8, chưa đo; không bỏ khỏi bảng rồi kết luận toàn GĐ3 đạt |
| Sonnet | Tạm không dùng theo L-36; chưa đo cấu hình mở lại, không gán số Haiku cho Sonnet |

Số đo thành phần T4.40 và soak dùng brain giả là bằng chứng cho đúng phần được kiểm; không tự điền đạt vào các hàng trên. Soak T5.20 đang chạy thì chưa chốt kết quả. Chưa có mẫu ghi `chưa đo`/`null`; có mẫu nhưng chưa đủ ghi tử số/mẫu số thật và `chưa đủ bằng chứng`.

## 8. Kết luận sau buổi

- la-voice tổng hợp từng điều kiện: cấu hình, thời lượng phát M1, số tự ngắt/phút, từng cue và phát hiện/dừng M2, measured hay estimated, WER im/chen cùng mẫu M3. Mục thiếu để null/chưa đo; không bịa mẫu.
- la-qa rà kết quả và la-lead chốt cấu hình bằng mã quyết định mới. Ưu tiên ứng viên M1=0, M2 cao hơn rồi độ trễ thấp hơn theo kế hoạch voice; vẫn phải xét M3 và tiêu chí nghiệm thu chung. Không chỉnh ngưỡng từ cùng dữ liệu rồi coi đó là lần xác nhận độc lập.
- Nếu loa chưa đạt, giữ **half_duplex=true khi dùng loa**. Chỉ bật nói chen cho đúng thiết bị đã được đo đạt, chẳng hạn tai nghe C nếu có đủ chứng cứ; không mở cho mọi thiết bị theo một kết quả. Bỏ chế độ AEC tắt đối chứng khi trở về dùng thường.
- Lưu nhật ký/bảng chấm cục bộ tối thiểu, không audio/ảnh riêng tư; tắt cờ log_text đo M3, giữ tiền đầy đủ, kiểm tra app không để trạng thái thử nghiệm lọt sang phiên thật.
- la-lead ghi riêng các mục chờ Q1–Q8, HOLD hoặc thiếu số đo; không gộp thành đạt. Chỉ khi được duyệt mới thêm lượt thử nhớ/quan sát thật.
- la-lead trình chủ dự án kết luận GĐ3: đạt/không đạt/chưa đủ bằng chứng từng mục và giới hạn thiết bị. Không coi việc chuẩn bị công cụ hoặc sweep trace đã là PASS full-duplex.
