# Kịch bản nghiệm thu GĐ3 — nói chen và dùng liên tục

**Cập nhật theo L-55/L-57, 23/10/2026.** G2 đã kết thúc theo quyết định chủ dự án; G2-01/02/05 được miễn đo, không phải bằng chứng GĐ3 đạt. Đây vẫn là **kịch bản chưa có kết quả nghiệm thu GĐ3**. Buổi chủ dự án dự kiến 25–30 phút cho một điều kiện thiết bị; các phép đo đủ mẫu/chi phí làm riêng, không ép vào thời lượng này.

**L-57 chọn a:** giữ **câu đầu có ích ≤3,5 giây sau chốt lượt**, nghĩ kỹ **≤10 giây**, theo L-21: `playback_start_ms − turn_final_ms + device_roundtrip_ms`. Ghi thêm thời gian từ speech_end_ms. Giữ cả cách gửi **Enter và chờ im lặng**, báo riêng từng cách; không chỉ chọn lượt im lặng, không nới riêng Enter, không dùng câu đệm làm câu đầu.

Tối ưu theo ba hướng đã chọn: **cache prompt T5.40**, dùng **STT tạm T5.68** khi sau đó chỉ im lặng, và **câu đầu ngắn có ích T5.70**. Không tự mở hedge sớm hơn. Mọi lần thử trả tiền cần **GO + trần riêng của lead**, bản chạy/cấu hình được ghim và slot độc quyền theo L-43; [kế hoạch sau G2](after-g2-plan.md) không tự cấp quyền chạy.

**Cấu hình cần ghi theo bản đo:** mặc định L-50 thường Haiku 5.5, nghĩ kỹ Haiku 4.5; VieNeu trong máy là giọng chính, giọng mặc định dự án Ngọc Huyền. Lựa chọn trong Cài đặt có thể khác, phải giữ model/giọng thực và trần đầu ra; không gán số cũ 160 token cho bản 240. Tự quan sát và nhớ **đã duyệt L-38/L-39**, được mở việc triển khai theo L-41/L-55, nhưng bật cờ/chạy OBS-A hoặc tóm tắt thật vẫn theo bản được gộp và GO, không tự bật từ tài liệu.

## 1. Ai chuẩn bị trước

| Người | Việc chuẩn bị |
|---|---|
| la-lead | Ghim bản gộp/cấu hình/model/giọng, GO và trần từng phép thử; lịch GPU/API độc quyền, ngân sách ngày còn lại, thiết bị và cách lấy mẫu Enter/im lặng |
| la-voice | VoiceBridge, engine `fixture`, `cue_prompter`, trace số và `duplex_sweep`; chốt câu/ngưỡng; chuẩn bị lượt xác nhận riêng với VieNeu đúng giọng dùng thật |
| la-frontend | Trang thật Firefox, AEC, tên thiết bị, điều khiển/ngừng/gửi ngay, mốc phát/dừng; cách tạo điều kiện AEC tắt chỉ cho đối chứng |
| la-qa | Bộ đo thực tế, căn chỉnh đồng hồ, click/roundtrip cho từng cặp thu/phát; người chấm ghi nguồn bằng chứng và mọi mẫu lỗi/thiếu |

Chỉ khi có GO và đúng slot, dùng `python -m server.app --config config/config.toml`; `--fake` là bản giả. Không nạp thêm Whisper/VieNeu hoặc mở máy chủ thứ hai trong lúc người khác đo. Phần fixture cục bộ phải chặn shop và được người tích hợp xác nhận đúng tổ hợp: `--fake` không tự chứng minh STT/micro là thật. M1–M3 nghiệm thu cần **trang, thiết bị thu/phát, AEC và STT thật**; brain có thể giả, âm đọc có thể dùng fixture. Kết quả coral là đối chứng lịch sử, cần xác nhận lại với VieNeu đúng giọng/thiết bị/âm lượng dùng hằng ngày; không tự suy tiếng vọng giống nhau.

Mức Capture 50% là thiết lập đã duyệt L-20; xác nhận mức hiện tại trước buổi, không tự nhận trang đã đọc được mức thu. Không đổi âm lượng, mức thu hoặc thiết bị của chủ dự án giữa các mẫu. Ghi cấu hình và thiết bị đang chọn; hiệu chuẩn lại khi đổi cặp thu/phát. Ảnh và tệp âm thử lấy từ `tests/fixtures/`; không dùng màn hình cá nhân. Giọng người đọc chỉ dùng câu chuẩn trong buổi đo, không lưu âm thanh mặc định.

Các ca lệnh cần bật lệnh nói trong phần Cài đặt của phiên đo và ghi trạng thái trước/sau; lựa chọn này có hiệu lực từ lượt mới. Không dùng bật lệnh nói để tự bật tự quan sát/ghi nhớ; các chính sách đã duyệt không thay GO và cờ tính năng hiệu lực.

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
| Câu trả lời đầu | GO riêng; ≥30 lượt thường và ≥30 lượt nghĩ kỹ, model/giọng theo bản ghim. Câu đầu có ích ≤3,5 giây/≤10 giây theo L-21 (L-57); báo riêng Enter và im lặng, giữ lượt chậm/lỗi. Không đổi hedge sớm hoặc chọn riêng lượt im lặng để báo đạt; chưa đủ hiệu chuẩn/mẫu thì ghi chưa đo đủ. |
| Chi phí | Phiên nói liên tục đủ 60 phút, khoảng 240 lượt; API ≤7.000đ/giờ, gồm dự phòng, TTS và mọi bản soạn bị hủy. la-lead cấp GO/trần trước; đối soát shop cùng khoảng thời gian, không suy từ tiền 0đ của M1–M3 hoặc giọng VieNeu. Có request bị bỏ vẫn tính tiền/giữ khoản chưa xác định |
| Hồ sơ | 20 lần đổi bốn hồ sơ, đúng 20/20; prompt/gợi ý/ghi chú đúng hồ sơ, không mang dữ liệu riêng sang |
| Nhớ buổi trước | Đã duyệt L-39, triển khai/mở theo L-41/L-55. Sau khi bản sẵn sàng và có GO: 10 cặp buổi với ghi chú mẫu, ≥9/10 đúng việc dở/bước tiếp, không bịa việc xong. Người dùng yêu cầu nháp, xem/sửa/xác nhận mới lưu; kiểm xóa/hết hạn/đúng hồ sơ và quỹ theo memory.md. |
| Tự quan sát | OBS-A 40 ca (20 nên nói/20 nên im), ≥18/20 và 20/20, phản hồi ≤6 giây theo observe-mode.md/L-38. Cần gộp T5.86 + bản mở tính năng T5.30 và GO riêng; quỹ quan sát nằm trong 7.000đ/giờ, không chen/sai quyền. |
| Nghe/nhìn và lệnh | Thử nút và lệnh trong voice-commands.md: dừng khác dừng phiên, micro đã tắt không bật bằng lời, ảnh quá cũ không mô tả như hiện tại, xong/hết không cắt từ nội dung |
| Độ đúng đã giữ từ GĐ2 | Bộ 20 hướng dẫn/10 giới hạn quan sát và WER quiet theo acceptance; chưa chấm đủ thì ghi chưa đủ, không dùng vài câu demo thay cỡ mẫu |

Có thể dùng âm/hình fixture để QA chạy pipeline thật tự động, nhưng phải báo rõ nguồn giả, model/thiết bị thật và giới hạn phép đo. M1–M3 với brain giả không chứng minh độ trễ/chi phí/độ đúng trả lời của Haiku. Sonnet tạm ngừng, chưa có số nghiệm thu theo cấu hình mới; kết quả lượt nghĩ kỹ bằng Haiku không thay số Sonnet khi được mở lại. Các phần nghiệm thu riêng không được đánh dấu đạt vì buổi chủ dự án thuận lợi.

### Phần còn chờ và số đo còn thiếu

Q1–Q8 của quan sát/nhớ đã được chủ dự án duyệt bằng L-38/L-39; không hỏi lại. Còn chờ bản triển khai sẵn sàng, GO từng lần đo và chứng cứ đủ mẫu. L-57 đã giữ mục tiêu 3,5 giây, không còn chờ chọn b/c/d. Các số thành phần lịch sử không tự thành nghiệm thu cấu hình cuối.

| Phần | Trạng thái để điền trước buổi |
|---|---|
| Haiku + VieNeu: 30 lượt thường/30 nghĩ kỹ và độ trễ L-21 | Chưa có bộ đo nghiệm thu GĐ3 đủ mẫu trong kịch bản này; cần giọng thật, âm đầu nghe được và hiệu chuẩn thiết bị |
| M1/M2/M3 với giọng VieNeu trên loa và từng tai nghe | Chưa có kết quả nghiệm thu thiết bị/giọng thật được xác nhận ở đây; số fixture/cue/VAD không thay bằng chứng âm thật |
| WER im lặng/chen | Chưa có bộ giọng thật đủ mẫu tương ứng; WER Whisper nghe TTS không đại diện cho chủ dự án |
| Tiền 60 phút và đối soát shop | Chưa đo đạt theo cấu hình cuối; cần GO/trần/slot riêng. Chi phí 0đ của giọng trong máy/brain giả không thay phép chấm G3-03. |
| Lệnh và 20 lần đổi hồ sơ | Cần bảng ca đúng phiên bản, model và thiết bị; test offline chỉ chứng minh phần đã kiểm, chưa tự đạt buổi nghiệm thu |
| Nhớ/quan sát | Chính sách đã duyệt L-38/L-39; G2 mở việc theo L-55. Chưa đủ phép đo, cần bản gộp/GO, không tự bỏ khỏi nghiệm thu GĐ3. |
| Sonnet | Tạm không dùng theo L-36; chưa đo cấu hình mở lại, không gán số Haiku cho Sonnet |

Số đo thành phần T4.40 và soak dùng brain giả là bằng chứng cho đúng phần được kiểm; không tự điền đạt vào các hàng trên. Soak với brain giả không thay các phép đo nghiệm thu GĐ3. Chưa có mẫu ghi `chưa đo`/`null`; có mẫu nhưng chưa đủ ghi tử số/mẫu số thật và `chưa đủ bằng chứng`.

## 8. Kết luận sau buổi

- la-voice tổng hợp từng điều kiện: cấu hình, thời lượng phát M1, số tự ngắt/phút, từng cue và phát hiện/dừng M2, measured hay estimated, WER im/chen cùng mẫu M3. Mục thiếu để null/chưa đo; không bịa mẫu.
- la-qa rà kết quả và la-lead chốt cấu hình bằng mã quyết định mới. Ưu tiên ứng viên M1=0, M2 cao hơn rồi độ trễ thấp hơn theo kế hoạch voice; vẫn phải xét M3 và tiêu chí nghiệm thu chung. Không chỉnh ngưỡng từ cùng dữ liệu rồi coi đó là lần xác nhận độc lập.
- Nếu loa chưa đạt, giữ **half_duplex=true khi dùng loa**. Chỉ bật nói chen cho đúng thiết bị đã được đo đạt, chẳng hạn tai nghe C nếu có đủ chứng cứ; không mở cho mọi thiết bị theo một kết quả. Bỏ chế độ AEC tắt đối chứng khi trở về dùng thường.
- Lưu nhật ký/bảng chấm cục bộ tối thiểu, không audio/ảnh riêng tư; tắt cờ log_text đo M3, giữ tiền đầy đủ, kiểm tra app không để trạng thái thử nghiệm lọt sang phiên thật.
- la-lead ghi riêng mục chưa gộp/chưa GO/thiếu số đo; không gộp thành đạt. Chính sách quan sát/nhớ đã duyệt nhưng mỗi lượt đo trả tiền vẫn cần GO riêng, không dùng lại GO G2 bù.
- la-lead trình chủ dự án kết luận GĐ3: đạt/không đạt/chưa đủ bằng chứng từng mục và giới hạn thiết bị. Không coi việc chuẩn bị công cụ hoặc sweep trace đã là PASS full-duplex.
