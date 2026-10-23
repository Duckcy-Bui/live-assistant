# Buổi nghiệm thu giai đoạn 2 cùng chủ dự án

Bản kịch bản nền **T5.52, 23/10/2026**, đối chiếu main **12607c7** và L-36–L-50, T4.103/T5.45/T5.50; bổ sung cách chọn nguồn theo lead **14:06**. **WER đo lại đạt 9,5% theo lead 13:49; buổi hỏi đáp đã kết thúc, còn chờ bảng chấm và đối soát.** Chủ dự án đã chọn **cả màn hình** trong buổi này; giữ đúng loại nguồn thực tế, không ghi thành đã thử riêng cửa sổ mẫu. Nội dung tự test I không thay nghiệm thu thật. Xem [kết quả G2](g2-result.md), [điều kiện G2](g2-go-no-go.md) và [cách đo lại WER](g2-wer-remeasure.md). Lịch dưới đây là kịch bản khoảng **20 phút** cho buổi được cấp phép, không phải lệnh mở lại buổi vừa xong. Theo L-06, thử chia sẻ cửa sổ thật qua GNOME và đo giọng thật; [hướng dẫn nhanh](g2-quickstart.md), [hướng dẫn dùng](user-guide.md).

**Trạng thái duyệt:** GĐ1 đã được duyệt tại L-17–L-21. Chờ im `end_of_turn_silence_ms=5000`, có gửi ngay; `speculative_stt=true` và soạn LLM/TTS ở nền theo L-22, trần mới **40đ/lượt** theo L-27. Ngưỡng L-04 đã được duyệt tại L-18; GĐ3 thường ≤3,5 giây, nghĩ kỹ ≤10 giây theo L-19; nghiệm thu tính từ `turn_final_ms` theo L-21. L-20 chốt mức thu 50%; người phụ trách kiểm và ghi nhận **trước khi chủ dự án đọc**, giữ đúng thiết bị. L-50 đã chọn Haiku 5.5 cho thường, Haiku 4.5 cho nghĩ kỹ; T4.103 nâng trần đầu ra chung lên **240 token**. L-44/L-45 đã có trên main; các bản sửa mới vẫn cần số đo thật của bản được nghiệm thu, không suy test offline là đã đo đạt.

**Bản đang dùng:** giọng chính **VieNeu trong máy, Ngọc Huyền** → `gpt-4o-mini-tts` **coral** của shop → **Piper trong máy** (L-37), không Gemini. Khi chuyển dự phòng giọng có thể khác; chữ câu trả lời đã ra ngoài ngay khi request shop mở, dù VieNeu thắng sau đó. **Model mặc định theo L-50:** thường **Haiku 5.5**, model dự phòng cũng Haiku 5.5; “nghĩ kỹ/kĩ” **Haiku 4.5**, model dự phòng cùng Haiku 4.5. **Haiku 5.5 tắt thinking; trần đầu ra chung 240 token** theo T4.103. Sonnet qua shop hiện không dùng được cho lượt thường và vẫn không dùng cho nghĩ kỹ. API chỉ được gọi bằng **key riêng**, mỗi lần có **GO và trần tiền của la-lead**, mỗi lúc một lần chạy (L-43); không dùng key cũ hoặc tái dùng GO A/B.

**Đã đo và chưa đo:** [H](t4.95-h-review.md) đạt 18/20 hướng dẫn, 8/10 giới hạn; [I sửa L02 + v7](t4.101-i-review.md) đạt **18/20 hướng dẫn hẹp, 10/10 giới hạn**, dùng coral, playback/ACK mô phỏng, chưa thay giọng/loa/micro thật. I còn 4/32 lượt quá 6 giây và tổng tiền ngoài biên do unknown. H/I dùng trần 160 token; chưa coi chúng là đã chạy lại trần 240 và mọi sửa mới của main. Giọng chủ dự án đợt đầu **30 câu/379 từ, WER chính thức 16,09%**; 9,6% bỏ hai mẫu thu hỏng chỉ chẩn đoán. Đo lại đủ bộ sau T5.45, không hứa số trước khi đo hoặc bỏ ca khó để chốt đạt.

**Giữ máy yên sau reboot theo lead 12:11:** chưa chạy GPU/8770/API/Firefox/smoke/test nặng tới khi lead cho lượt tiếp; các lệnh dưới đây chỉ là hướng dẫn cho buổi được phân công, không được chạy khi soạn tài liệu.

## 1. Chuẩn bị trước, không tính vào thời gian của chủ dự án

la-lead chỉ mời chủ dự án khi la-qa xác nhận các mục sau đã sẵn sàng:

- Từ cây chính, chạy `bin/live-assistant` (dùng `config/config.toml`, module thật). Lệnh tự chờ `/ready`, kiểm CSP rồi mở Firefox tại `http://127.0.0.1:8770/`; kiểm trước thời gian nạp và cấu hình, rồi **dừng máy chủ trước phần đo WER**. Sau WER, thoát công cụ để trả micro/GPU rồi mới mở lại app; thời gian nạp không tính vào phiên hỏi đáp 10 phút. Thiếu CSP hoặc chưa ready thì xử lý trước, không mời chủ dự án bỏ qua cảnh báo. Không dùng `--fake` để nghiệm thu. Nếu đã có máy chủ, launcher chỉ mở trang: xác nhận đúng bản thật/cấu hình và terminal đang giữ nó, không mở máy chủ thứ hai. Có micro, giọng đọc và bộ đo đến lúc phát âm ra loa. Theo L-34, phiên bật chạy tới khi **Dừng phiên**; tạm dừng nghe/nhìn không kết thúc phiên. Chạm trần tiền thì phiên vẫn bật nhưng chặn trả lời trả tiền mới. Theo L-40 mặc định chỉ chặn máy tự ngủ (`inhibit="suspend"`), màn hình vẫn có thể tự khóa; nếu khóa làm mất nguồn chia sẻ thì chọn lại cửa sổ. Dừng phiên bỏ chặn ngủ.
- Ghi trạng thái **“Tôi đang dùng tai nghe”** (T5.2): GĐ2 dùng loa thì để trống, mặc định half-duplex; tai nghe thật thì có thể tích và ghi thiết bị/chế độ được máy chủ xác nhận. Ô không tự chọn thiết bị, không lưu qua tải lại trang. Không đổi thiết bị hoặc lấy nói chen GĐ3 làm điều kiện thay cho buổi GĐ2. Giữ cùng cặp thu/phát và trạng thái ô cho cả phép đo; đổi phải hiệu chỉnh lại.
- Giữ `[brain.policy] voice_commands=false` theo T5.1 cho GĐ2. Đổi hồ sơ/nghe/nhìn/hủy/dừng bằng giao diện. Tiền tố nghĩ kỹ/kĩ trong chính câu hỏi và xong/hết cuối câu vẫn hoạt động; không thử nhóm điều khiển nói đang tắt như thể đã bật. Lệnh `bin/la-ctl` đã gộp, nhưng phím GNOME chưa tự gán: theo [README](../../server/app/README.md#phím-tắt-gnome-t54) và [hướng dẫn dùng](user-guide.md#phím-tắt-ngoài-trang). `rechoose` vẫn cần bấm trên trang; sau Dừng phiên phải bấm Bắt đầu, không dùng la-ctl để bật lại.
- Ghi đúng `speech_end_ms` theo L-01, tách `turn_final_ms`; dùng các tên L-14 và phần sửa L-14b. Quy đổi `playback_start_ms` về đồng hồ máy chủ bằng ping WS. Đo click qua loa/micro cho từng cặp thiết bị thu/phát để có `device_roundtrip_ms` (trường `roundtrip_ms`), không tự đổi thiết bị của chủ dự án. Độ trễ nghiệm thu L-21 = `playback_start_ms − turn_final_ms + device_roundtrip_ms`; báo thêm số từ `speech_end_ms` để tham khảo. Giữ riêng `output_latency_ms`; không cộng thêm đường ra vào số đi-về. Nếu chưa đo click, dùng tổng outputLatency/inputLatency với nhãn `estimated`; thiếu cả dữ liệu ước tính thì để `null` và chưa tính đạt. Thiếu căn chỉnh đồng hồ cũng chưa kết luận được độ trễ nghe thật.
- Ghi bằng chứng tiếng vọng đã đo và phần AEC/loa–micro Firefox còn thiếu; chưa chốt thì ghi chưa đo. Không lấy số khâu riêng hoặc chế độ half-duplex làm nghiệm thu nói chen GĐ3, không dùng thời gian chủ dự án để thay phần chuẩn bị này.
- Quyền gửi dữ liệu và nơi nhận đã được chủ dự án duyệt. Có đủ ngân sách API **của cả team**, đã tính TTS/thử lại và tiền shop ngoài ledger. La-lead cấp **GO riêng cho buổi này theo L-43**, ghi trần tiền và giữ các lần chạy trả tiền khác dừng trong khoảng đối soát; không tự nâng trần 20.000đ/ngày hoặc dùng lại GO A/B. Chỉ dùng đường dẫn key riêng `~/.config/shopaikey/live-assistant.key` trong cấu hình, không xem/in key. Chuẩn bị usage-before theo mục dưới trước cuộc gọi trả tiền đầu tiên.
- Kiểm tra model/cấu hình thực trong config và giá trị đã áp dụng ở Cài đặt: thường **Haiku 5.5** (`claude-haiku-5-5`), nghĩ kỹ **Haiku 4.5** (`claude-haiku-4-5-20251001`); hedge cùng model của từng nhóm, mốc thường 3,9 giây/nghĩ kỹ 5 giây nếu chưa có chữ. Ghi **max_output_tokens=240** theo T4.103, Haiku 5.5 `thinking.type=disabled`; Sonnet không dùng. Chủ dự án vẫn đổi model thường theo L-48: nếu khác mặc định, ghi lựa chọn đã áp và model thực sự trả lời; không gán số H/I cho cấu hình khác hoặc dùng ô chưa lưu làm bằng chứng.
- Giữ L-22/L-27: tối đa hai attempt/bản soạn, hai request LLM đồng thời/phiên, bốn bản nền/**40đ mỗi lượt**; chỉ soạn khi ngừng ≥700 ms và chữ đổi, STT tạm ở 450 ms. Hết quỹ nền thì chờ chốt; thiếu ngân sách TTS nền phải hoãn đến chốt, không bỏ câu. Chỉ bỏ kết quả không còn hợp lệ; request đã mở được đọc nốt để ghi đủ tiền theo L-36/L-42, không phát lời cũ.
- **L-44/T4.51 đã gộp:** tổng 12 giây chỉ chặn trước khi có chữ đầu; khi attempt đã được chọn và có chữ thì tiếp tục đến hết, trừ stream im quá cấu hình hoặc trần `total_after_text_timeout_s` ≤30 giây **từ request**. Giữ timeout chữ đầu 8 giây mỗi attempt, mốc hedge theo nhóm và chốt chặn L-25 “12 giây sau chốt chưa phát gì”. Không reset timer bản soạn khi promote; không biến trần 30 giây thành mục tiêu độ trễ hoặc cam kết mọi câu đã hết lỗi.
- Kiểm chuỗi **VieNeu → coral shop → Piper** bằng lỗi giả trước, không Gemini. Câu đầu mở shop sau 1,0 giây/Piper sau 2,8 giây nếu tầng trước chưa sẵn sàng, tính từ lúc worker thực sự bắt đầu; câu sau theo mốc phát dự kiến (config hiện tại). Đây là mốc mở dự phòng, không phải bảo đảm nghe được đúng thời gian. Ghi engine thắng nếu có bằng chứng, không chỉ suy từ cấu hình.
- **L-45/T4.59 đã gộp:** chuẩn hoá URL/IP, số tiền/tên tệp và chữ đem đọc; không cắt máy móc giữa cụm từ ở mốc 60 ký tự. Chữ trên trang giữ nguyên. Kiểm offline không thay bằng chứng nghe thật: vẫn ghi mọi lỗi đọc số/đơn vị và đoạn mất.
- **L-38/L-39 đã duyệt quan sát/nhớ**, nhưng cờ tổng `observe=false`, `memory=false` còn giữ qua buổi G2 theo L-41; chưa đo đạt hai tính năng. Giữ `voice_commands=false`, không thử như đã bật. Sau nghiệm thu G2 lead mới mở cờ; chủ dự án chủ động bật theo phiên/hồ sơ.
- Đo WER bằng công cụ đã có: từ cây chính chạy `.venv/bin/python -m server.voice.wer_session --speaker owner`. Nếu không dùng micro mặc định, thêm `--mic-target TEN_NODE` (thay TEN_NODE bằng node đúng; xem `wpctl status`). Công cụ chỉ chạy Whisper trong máy, không gọi model trả lời/TTS và không lưu âm thanh với lệnh này. **Dừng máy chủ trước khi chạy**, không mở cùng lúc với app; xem mục 3. Không chạy phép đo khi GPU đang được team dùng cho soak.
- Trước phần đọc, chốt đúng micro và **mức thu 50%**, ghi `capture_volume`; đợt cũ là 100%, không mặc nhiên coi đã đúng L-20. Nếu bản T5.49 đã gộp và có lời nhắc lúc Bắt đầu, thông tin đó chỉ thuộc micro mặc định của máy, có thể khác micro Firefox; không thay bước kiểm mức thu trước WER và không tự chỉnh. Làm theo [g2-wer-remeasure.md](g2-wer-remeasure.md): đủ **30 câu cũ/379 từ**, chốt hash bộ câu/cấu hình và từ gợi ý trước khi đọc; không đưa câu chuẩn vào `initial_prompt`. **Hotwords mặc định tắt** ở lượt chính; thử bật/đổi gợi ý phải là lượt riêng có nhãn, không trộn kết quả.
- la-qa chuẩn bị các nguồn hình mẫu trong `tests/fixtures/` và đáp án. Dùng một cửa sổ thật mở các nguồn này: lỗi terminal, trang tài liệu, bảng số và trang có nút/nhãn rõ. Tạo sẵn ít nhất hai phiên bản có khác biệt để kiểm tra ảnh mới. Nếu cần thêm tệp mẫu, la-qa tạo trong phần mình sở hữu.
- Bộ mẫu đã được la-lead gộp tại `tests/fixtures/g2/`: mở `viewer.html` để chia sẻ nguồn hình, giữ `owner-turns.csv`, `cases.json` và bảng chấm ở cửa sổ không chia sẻ. Theo README và `SHA256SUMS`; không dựng lại bộ mẫu trong lúc chấm. Kiểm chữ và số còn đọc rõ ở ảnh xem trước: viewer đã được sửa để ảnh lấp vừa cửa sổ (T4.62, main 29538af), nhưng chia sẻ cửa sổ lớn vẫn có thể làm chữ bị thu nhỏ. Đề xuất tăng cỡ khung chưa bật; không giả định tự test JPEG rõ là mọi cửa sổ thật đều rõ. Mũi tên vàng vẽ sẵn chỉ là nội dung ảnh: thẻ C phải dùng con trỏ thật di chuyển sang vị trí khác như setup đã ghi.
- Tránh cửa sổ riêng tư: tắt thông báo, đóng nội dung cá nhân, không chọn cả màn hình có dữ liệu thật. Việc bấm hộp thoại chia sẻ là thật; **nội dung được chia sẻ vẫn là dữ liệu mẫu**.
- la-qa chạy các ca tự động và chấm độ đúng theo `acceptance.md` trước buổi. Buổi 20 phút không thay thế toàn bộ bộ kiểm thử hoặc các tiêu chí đã được duyệt tại L-18.

Nếu một mục chưa sẵn sàng, báo la-lead phần còn thiếu trước khi mời chủ dự án. Không dùng số giả để lấp kết quả.

### Đối soát tiền trước và sau buổi

Người phụ trách chạy từ cây chính trong **một terminal riêng** với terminal giữ máy chủ. Các lệnh chụp sau gọi **một GET** mỗi lần tới shop, chỉ đọc tổng cộng dồn **cả key**, không phải tiền riêng phiên hoặc ngày. Không lọc bằng ngày để tách agent: endpoint hiện không thực hiện bộ lọc đó. Module đọc **đường dẫn key riêng** từ `config/config.toml` theo L-43, không dùng key chung AB Slides; không truyền/in key ra lệnh. Lần soạn tài liệu này không chạy các lệnh.

1. Chỉ sau GO của la-lead, bảo đảm không có request cũ còn đang chạy/tính tiền và không lần chạy trả tiền khác trong cả khoảng. Nạp máy chủ/bộ đo xong, ghi commit, giờ và cấu hình. Ưu tiên buổi không qua nửa đêm vì snapshot ledger mặc định lấy tổng ngày; nếu qua ngày phải để QA đối soát riêng, không lấy hiệu hai ngày khác nhau.
2. **Trước** lượt trả tiền đầu tiên, tạo cặp tệp mới cho buổi, không ghi đè kết quả cũ:

```bash
cd /home/duckcy/work/live-assistant
G2_RUN="data/acceptance/g2-$(date +%Y%m%d-%H%M%S)"
.venv/bin/python -m server.voice.spike.shop_usage --config config/config.toml --out "$G2_RUN/usage-before.json"
```

3. Chạy đúng buổi đã phân công, theo trần đã cấp. Ghi tiền phiên/ID lượt và bảng **credit/đồng sau mỗi lượt**, tách ước tính/chưa xác định; người phụ trách chụp `shop_usage` sau từng ca theo L-43. Không để thao tác đối soát làm vỡ bài 10 phút; QA chuẩn bị tự ghi trước buổi. Giữ tiền bản soạn/thua hedge/giọng shop đã mở, kể cả không phát. **Sau** lượt cuối và Dừng phiên, chờ các request đã đóng, ghi khoản còn `unknown` và shop cập nhật; không gọi thêm LLM/TTS để thử. Trong cùng terminal còn biến `G2_RUN`, chụp sau và so cặp tệp:

```bash
.venv/bin/python -m server.voice.spike.shop_usage --config config/config.toml --out "$G2_RUN/usage-after.json"
.venv/bin/python -m server.voice.spike.shop_usage --diff "$G2_RUN/usage-before.json" "$G2_RUN/usage-after.json" > "$G2_RUN/cost-diff.json"
```

`--out` chụp kèm ledger ngày ở chế độ chỉ đọc; **`--diff` chỉ so JSON cục bộ, không gọi mạng**. Giữ cả hai tệp và cost-diff cùng báo cáo QA, không chia sẻ tài khoản/key/headers. Nếu ledger không có hoặc hai tệp không cùng khoảng/ngày, chưa đủ phép so; QA bổ sung số ledger đầu-cuối đúng buổi thay vì đoán.

4. `shop_delta_vnd` = tiền shop sau−trước; `ledger_delta_vnd` = đồng hồ ledger sau−trước. Khi delta shop **>0** và cửa sổ sạch, tính `abs(ledger_delta_vnd − shop_delta_vnd) / shop_delta_vnd × 100`; đạt G2-03 khi **≤10%**. `diff_pct` của công cụ có dấu, so **trị tuyệt đối**; đối chiếu cả `within_10pct`, `ledger_unknown_delta_vnd` và tiền hiển thị trên UI. Không tự trừ unknown hoặc tiền request bị hủy để biến kết quả thành đạt.
5. Shop chưa cập nhật, delta≤0, thiếu ledger, request từ agent khác lọt vào hoặc request cũ tính muộn thì ghi **chưa đối chiếu/không hợp lệ**, dù cờ `within_10pct` có thể true khi cả hai delta bằng 0. Lấy thêm snapshot chỉ khi lead sắp xếp được khoảng đọc hợp lệ; giữ bản cũ và ghi lý do, không thay cặp số để chọn kết quả đẹp. Không kéo dài thời gian chủ dự án chỉ để đợi shop; còn thiếu thì bổ sung sau.

### Nguồn số liệu lượt cho QA — T5.50

T5.50 **b041a6c** đã gộp: `data/logs/turns-<YYYY-MM-DD>.jsonl` ở cây chính, ngày theo giờ máy; file **0600**, thư mục **0700**, chỉ ghi nối tiếp. Đây là nguồn QA lấy model, trạng thái, mốc thời gian và tiền của các lượt hỏi đáp trong buổi, theo [schema log](../../server/app/README.md#log-từng-lượt-cho-qa-t550). `[app].turn_log_dir` đổi được nơi lưu, `""` tắt; ghi đúng đường dẫn đang bật. Không tạo lượt trả tiền thử chỉ để sinh log.

- Mỗi tin `assistant_done` hoặc `cost` là **một dòng**, không phải mỗi dòng là một lượt. Ghép theo **(`session_id`, `turn`)** và mã thẻ; `turn=null` không tự tính là một lượt đã trả lời. Giữ cả lượt lỗi/gián đoạn/không có âm.
- Đọc `model`, `timing` và **`turn_timing`**; mốc có thể tới sau và nằm ở dòng `cost` mới hơn cùng lượt. Thiếu mốc giữ `null`, không lấy `at_ms` (lúc ghi log) làm lúc phát tiếng. Vẫn ghép kết quả hiệu chỉnh thiết bị/ping để tính L-21; log có byte TTS không tự chứng minh nghe qua loa.
- Một lượt có thể có nhiều bản cập nhật `cost`, kể cả tiền giọng về muộn. **Lấy bản cost cuối cùng của lượt, không cộng trùng các bản cập nhật**, không cộng các tổng phiên/ngày như tiền từng lượt. Snapshot nối lại không biến các hàng cũ thành lượt mới. Sau drain đối chiếu với usage-before/after như trên, giữ unknown.
- Log không ghi chữ hội thoại hoặc ảnh; độ đúng vẫn cần bảng chấm theo nguồn mẫu và người nghe, không suy từ metadata. Lỗi ghi log chỉ có cảnh báo ở log máy chủ; có thiếu file/mốc thì QA ghi thiếu bằng chứng, không giả định đã lưu đủ.
- Nếu buổi qua ngày mới, lấy đủ các tệp ngày liên quan và ghi khoảng/ID phiên; không chỉ đọc tệp ngày cuối. Chỉ dùng metadata/số đo cần thiết trong báo cáo, không chép lời nhận dạng giọng thật hoặc key vào repo.

### Chọn đúng một cửa sổ mẫu trong hộp thoại GNOME

1. Mở bộ mẫu `tests/fixtures/g2/viewer.html` trong **một cửa sổ riêng**; để bảng chấm/đáp án và nội dung khác ở cửa sổ không chia sẻ.
2. Trên trang Live Assistant, bấm **Chia sẻ cửa sổ**. Trong hộp thoại Firefox/GNOME, chọn mục hoặc thẻ **Cửa sổ / Window** nếu có, rồi chọn ảnh thu nhỏ/tiêu đề của **cửa sổ đang mở viewer mẫu**. Tên mục có thể khác theo ngôn ngữ; không chọn hình toàn bộ desktop hoặc lựa chọn **Màn hình / Screen / Entire Screen**.
3. Nhìn lại nguồn được chọn rồi bấm **Chia sẻ / Share** hoặc nút cho phép tương ứng. Nếu không tìm thấy đúng cửa sổ, bấm **Hủy / Cancel**, nhờ người phụ trách kiểm; không chọn cả màn hình chỉ để đi tiếp.
4. Trên trang, mở **Đo đạc → Màn hình**: kiểm loại nguồn **Cửa sổ**. Khi đã có khung mới, kiểm **Khung gửi gần nhất** chỉ chứa cửa sổ mẫu; chưa có ảnh không chứng minh chọn đúng. Nếu là **Toàn màn hình**, bấm **Tạm dừng nhìn**, rồi **Chọn lại cửa sổ**. Sau khi chọn lại, kiểm loại nguồn trước, bấm **Tiếp tục nhìn** rồi kiểm khung mới. Không dùng ảnh đã gửi trước lần đổi nguồn làm bằng chứng cho nguồn mới. Nếu trình duyệt chưa báo loại nguồn, ghi chưa rõ, nhờ QA kiểm; đừng tự đổi thành Cửa sổ.

Khác biệt cần nói trước buổi: chia sẻ **cả màn hình** có thể đưa thông báo và mọi cửa sổ đang hiện vào hình gửi đi. Lời nhắc [ui-copy mục 24](ui-copy.md#24-nhắc-khi-chọn-cả-màn-hình) là đề xuất mới, **trang không chặn nguồn monitor** và không tự chọn nguồn hộ; chưa có câu nhắc không chứng minh đã chọn cửa sổ. Sau Dừng phiên hoặc mất nguồn, chọn và kiểm lại theo các bước trên. Nếu thử cả màn hình để kiểm con trỏ, chỉ để dữ liệu mẫu trên màn hình được chọn và ghi riêng nguồn đó; không dùng kết quả ấy thay bằng chứng cửa sổ mẫu.

## 2. Lịch 20 phút

| Thời gian | Chủ dự án làm gì | Người phụ trách và bằng chứng |
|---|---|---|
| Phút 0–1 | Xác nhận đúng micro/thiết bị và **mức thu 50% trước khi đọc** | la-voice ghi capture_volume, kiểm máy chủ đã dừng/GPU đủ chỗ rồi mở WER; không mở app đồng thời |
| Phút 1–4 | Đọc **đủ 30 câu cũ** bằng giọng thường ngày; không cần đọc như phát thanh viên | la-voice dùng bản T5.45, hotwords tắt ở lượt chính; giữ mọi lần đọc lại/lý do, không LLM/TTS/âm thanh lưu; chấm theo g2-wer-remeasure |
| Phút 4–5 | Chờ lưu/thoát WER, mở app; [chọn một cửa sổ mẫu trong GNOME](#chọn-đúng-một-cửa-sổ-mẫu-trong-hộp-thoại-gnome), kiểm ô tai nghe, bấm Bắt đầu rồi cho phép micro khi Firefox hỏi | la-lead mở lại `bin/live-assistant` sau khi WER đã thoát; frontend/QA kiểm loại nguồn Cửa sổ và hình mẫu, ghi nguyên loại thực tế nếu khác; kiểm con trỏ/căn ping mới và usage-before trước lượt trả tiền. Thời gian nạp không rút phiên 10 phút nếu chậm |
| Phút 5–15 | Hỏi đáp liên tục 10 phút với các thẻ ở mục 4; khoảng 30 lượt; gồm thử chờ 5 giây/nói tiếp/gửi ngay, tránh nói chen khi lời cũ chưa xong | la-qa đo từng lượt ≤6 giây từ turn_final_ms và lỗi; la-frontend theo dõi hình mới/con trỏ; ghi tổng tiền cả model và giọng đọc |
| Phút 15–17 | Thử hai lượt mở đầu “nghĩ kỹ”/“nghĩ kĩ” theo mục 4; chỉ hỏi tiếp khi lời cũ xong | la-qa ghi STT, model yêu cầu/thắng thật, độ trễ và chuyển giọng dự phòng; báo riêng với ngưỡng nghĩ kỹ ≤10 giây |
| Phút 17–20 | Thử tạm dừng nhìn/nghe bằng nút hoặc phím đã gán; Hủy câu trả lời/Esc, rồi Dừng phiên; xem số/góp ý | Ghi trạng thái, tiền cuối; sau khi request đóng chụp usage-after/so tiền ngoài phần chủ dự án. Thiếu số giữ chưa đo. Kết thúc máy chủ bằng Ctrl+C đúng terminal |

Nếu đọc 30 câu cần lâu hơn hoặc chưa kịp một bước, báo la-lead phần còn thiếu và hẹn bổ sung; không kéo buổi quá 20 phút hoặc tự coi đủ mẫu. Một câu bị đọc vấp phải ghi lý do đọc lại; không loại câu chỉ vì Whisper nhận sai. Giữ kết quả cũ của mọi lần thử lại và lý do, không thay lượt chậm bằng lượt nhanh.

## 3. Đo độ đúng với giọng thật

**Trước WER, dừng máy chủ Live Assistant bằng Ctrl+C ở launcher giữ máy chủ và chờ GPU trống.** Nếu chạy bằng dịch vụ, nhờ la-lead dừng đúng dịch vụ; đóng tab hoặc Ctrl+C ở terminal chỉ mở trang không giải phóng model. GPU 6 GB không đủ cho Whisper thứ hai chạy cùng Whisper/VieNeu của app. Công cụ tự dừng nếu bộ nhớ GPU còn dưới **2.600 MiB**; không bỏ kiểm tra để cố chạy. Đây là công cụ nghe riêng, không phải vừa đo vừa dùng app. Sau khi lưu kết quả, thoát hẳn WER rồi mới mở lại máy chủ cho phiên trò chuyện.

**Đây là lần đo lại sau T5.45**, làm theo [g2-wer-remeasure.md](g2-wer-remeasure.md). Điểm gốc **16,09%** không sửa ngược; trước câu đầu chốt mức thu **50%**, ghi capture_volume, hash bản/cấu hình/bộ câu và từ gợi ý. Giữ bộ 30 câu cũ, không chèn lời chuẩn vào bộ nghe; hotwords tắt ở lượt chính, thử hotwords tách lượt riêng có nhãn.

WER là **tỷ lệ sai từ**: (từ thay sai + từ bị bỏ + từ thêm sai) / số từ trong lời chuẩn. Ngưỡng ≤10% đã được chủ dự án duyệt tại L-18, áp dụng cho bộ giọng thật; kết quả TTS phải ghi riêng.

Tệp `g2-wer-script.tsv` có ba cột: mã câu, ID hồ sơ, câu chuẩn. Đọc câu trong cột cuối, không đọc mã câu hoặc tên hồ sơ. Công cụ nhận dạng của la-voice chọn gợi ý từ tương ứng trước mỗi nhóm câu. Đây là thiết lập phép đo, không yêu cầu GĐ2 đã có đổi hồ sơ bằng giọng nói của GĐ3.

Trước khi xem kết quả, chốt quy ước: chuẩn hóa Unicode NFC, viết thường, bỏ dấu câu, gộp khoảng trắng; giữ dấu tiếng Việt. Một từ để chấm là một phần ngăn bằng khoảng trắng. Dùng cùng quy tắc cho hai bản. Bộ câu tránh số viết tắt bằng chữ số. Giữ cách viết tên kỹ thuật như trong câu chuẩn; không thêm cách viết tương đương sau khi biết lỗi để nâng điểm.

Người đọc dùng đúng câu được hiển thị; nếu đọc khác thì đánh dấu ngay và đọc lại trước khi chấm. Với `--speaker owner`, công cụ không hiện chữ Whisper nghe được/WER từng câu, chỉ báo “Đã ghi”; tổng kết hiện ở cuối. Muốn đọc lại, bấm `r` ngay sau câu rồi chọn lý do: **1 đọc vấp, 2 đọc khác câu, 3 ồn hoặc bị ngắt**. Lượt cũ/lý do vẫn được giữ trong `attempts`, số lần đọc lại trong `summary.redo_total`; WER dùng lượt cuối. Không đọc lại chỉ vì không thích kết quả nhận giọng. `s` bỏ qua câu (vẫn ghi là bỏ qua), `q` dừng; câu bỏ qua/thiếu không được tính như đã đủ 30 câu. Không đưa văn bản chuẩn sang model nghe. Tính tổng số phép thay/bỏ/thêm trên từng câu rồi cộng lại, chia cho tổng từ chuẩn; không lấy trung bình đơn giản tỷ lệ của các câu. Báo thêm kết quả theo hồ sơ và mã câu có lỗi; chi tiết lời nghe sai giữ trong file cục bộ, không chép vào repo.

**T5.45 tự mời đọc lại khi STT loại:** tối đa **2 lần cho mỗi câu**, giữ lần hỏng trong `attempts` với lý do `stt_tu_choi:*`; đây không phải chọn đọc lại do không thích kết quả. Hết số lần vẫn ghi kết quả cuối và cờ loại, không bỏ khỏi mẫu chính thức. **Điểm chính thức là `summary.overall` của đủ 30 câu**, dùng kết quả cuối theo các lần đọc lại hợp lệ; `overall_as_app` chỉ chẩn đoán phần không bị loại, phải kèm cỡ mẫu/mã bị loại, không dùng thay điểm chính thức. Số chẩn đoán 9,6% của đợt cũ không làm G2-WER đạt. Không chỉ đọc lại W12/W17 rồi ghép vào 28 câu cũ để công bố điểm mới.

Chỉ dùng lời đọc của chủ dự án trong buổi làm mẫu giọng thật. Kết quả từ TTS, giọng agent hoặc âm thanh tạo sẵn phải ghi riêng, không thay bằng chứng này. Không lưu giọng nói gốc với lệnh trên; bản chép chỉ gồm nội dung mẫu được đọc, giữ cục bộ theo thiết kế được duyệt. Kết quả ở **`data/wer/<giờ>-owner.json` của cây chính**, quyền **0600** (chỉ người dùng máy đọc/ghi), không commit; gồm câu chuẩn, chữ nghe được/lỗi từng câu, các lần đọc lại và mức thu micro công cụ ghi nhận. Ghi đường dẫn thật vào báo cáo; không lấy kết quả TTS/agent mang nhãn owner. Không gửi giọng hoặc dữ liệu cá nhân cho agy.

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
- Ở R1-B thêm “xong” sau câu hỏi; R1-D thêm “hết”: gửi ngay, marker không tới model như nội dung. Ở R2-A gửi bằng Enter, R2-B bằng Space: **bấm vào chỗ trống trên trang trước khi nhấn phím**. Nếu dùng Tab để chọn nút, Enter/Space thao tác nút đó; ô nhập/ô chọn/tiêu đề mục/hộp thoại giữ phím riêng. Trong một lượt chờ khác có thể kiểm nút **Gửi ngay** cạnh đếm ngược, ghi cách chốt; không gửi hai lần.
- Các thẻ khác tiếp tục theo owner-turns.csv; chọn thêm một lượt ngừng ngắn/nói tiếp để kiểm tra bản soạn cũ không phát nhầm. Ghi mọi lần bị hủy và tiền đã phát sinh.
- Ca phủ định/giới hạn (từ xong/hết thuộc nội dung, chữ STT không đổi, quá bốn bản hoặc **40đ**, kết quả muộn, TTS hoãn do ngân sách nền) do QA chạy giả trước buổi; không cố tiêu hết trần bằng API thật trong thời gian chủ dự án.
- Mỗi lượt ghi lý do chốt (hết khoảng im/gửi ngay bằng nói/phím), speech_end_ms, turn_final_ms, bản soạn được dùng/hủy và cả hai số độ trễ. Lượt chưa có byte TTS sẵn phải đo thời gian chờ thật sau chốt, không đọc câu đệm để lấy mốc.

### Hai lượt nghĩ kỹ sau phiên 10 phút

Dùng lại hình và đáp án đã chuẩn bị của thẻ B, giữ hồ sơ Chung: “Nghĩ kỹ, tôi nên kiểm tra gì đầu tiên, xong” rồi “Nghĩ kĩ, tôi nên kiểm tra gì đầu tiên, hết”. Hai lượt này **không thay** 30 lượt thường của phiên 10 phút. Kiểm chữ STT có đúng cụm đầu, nhận notice `thinking_deep` và model thực tế **Haiku 4.5** theo L-50; với hai model mặc định khác nhau, lời báo hiện là **“Đang nghĩ kỹ…”**. Nếu chủ dự án đổi cấu hình, thông báo phải theo model thực tế, không ép dùng câu nháp cũ. Không dùng dòng đếm Sonnet của helper cũ để kết luận trượt tiền tố; Sonnet vẫn không phải model được thử ở hai lượt này. Nếu Whisper nghe sai thành cụm khác, ghi lỗi STT/nhận lệnh, không tự sửa chữ trong kết quả hoặc coi là đã thử đủ hai cách viết. Ca chuẩn hoá hai cách viết do QA kiểm giả trước.

Mục tiêu lượt nghĩ kỹ là **≤10 giây theo L-19**, tính L-21 như lượt thường; báo riêng độ đúng, mất câu, timeout và model Haiku thực tế. Nếu đổi model trong Cài đặt, ghi bản/cấu hình đã áp và đo riêng, không tự chuyển điểm H/I sang nó. Không cộng hai lượt này vào thống kê GĐ2 thường ≤6 giây hoặc suy ra GĐ3 đã đạt.

### Ghi số đo L-21

1. Trước buổi, QA/voice đo click theo [hướng dẫn hiệu chỉnh thiết bị](../../bench/calibration/README.md), ghi ID cặp thu/phát và đối chiếu điều kiện xử lý âm với phiên thật. Kết quả click giả hoặc AEC tắt khác phiên AEC bật chưa đủ làm bằng chứng. Đổi thiết bị/điều kiện thì đo lại; không tự đổi mức micro.
2. Ghép log T5.50 và trace từng lượt theo [quy ước bộ đo](../../bench/README.md), đúng session_id/turn/mã thẻ; dùng dòng cập nhật mới hơn nếu mốc tới muộn: `speech_end_ms` là khung có giọng cuối, `turn_final_ms` là chốt do im 5 giây hoặc gửi ngay, `playback_start_ms` là bắt đầu phát câu có ích. Quy về đồng hồ máy chủ bằng ping WS, ghi độ bất định; byte TTS đầu hay chữ đầu không thay mốc phát tiếng.
3. Tính **`playback_start_ms − turn_final_ms + device_roundtrip_ms`** và số tham khảo **`playback_start_ms − speech_end_ms + device_roundtrip_ms`**. Không cộng `output_latency_ms` lần nữa, không cộng 5 giây chờ vào số chính. Roundtrip đo thật cùng thiết bị/điều kiện là `measured`; đủ output/input trình duyệt nhưng chưa click là `estimated`; thiếu là `null`, không thay 0 hoặc tính đạt. Giữ lỗi/mất câu và tách thường/nghĩ kỹ, chốt bằng im/nói/phím, giọng chính/dự phòng khi báo cáo.

## 5. Thử quyền riêng tư và dừng phiên

1. Trước khi hỏi theo con trỏ, dùng **Kiểm con trỏ**, mở **Đo đạc → Màn hình** và nhìn ảnh **Khung gửi gần nhất** để xác nhận con trỏ thật; thông báo “Phát hiện chuyển động giống con trỏ” chỉ là gợi ý. Không thấy thì nói rõ vị trí/thử chọn nguồn khác; không chấm đạt con trỏ từ mũi tên vẽ sẵn. Bấm “Tạm dừng nhìn”, đổi hình mẫu, hỏi nội dung hiện tại. Trợ lý phải nói không thấy hình mới; bộ đo xác nhận không có lần lấy/gửi ảnh mới sau khi tạm dừng có hiệu lực.
2. Bấm “Tạm dừng nghe”, nói một câu mẫu. Câu này không được thành yêu cầu. Bật lại bằng nút hoặc `bin/la-ctl listen resume` khi phiên còn hoạt động; phím GNOME chỉ dùng nếu đã gán. Không yêu cầu nói qua micro đang tắt. Có thể kiểm `vision toggle` tương tự; `rechoose` chỉ nhắc bấm trên trang, không tự mở hộp thoại.
3. Khi trợ lý đang phát, bấm “Hủy câu trả lời” hoặc Esc: lời cũ dừng, phiên và nghe/nhìn vẫn giữ. Hỏi câu mới xác nhận phiên còn dùng được. Sau đó bấm “Dừng phiên”: dừng nghe/nhìn/phát và chặn gọi mới, tiền đã phát sinh vẫn tính. Dừng phiên tắt cả nguồn chia sẻ: mở lại phải **Chia sẻ cửa sổ** và chọn nguồn lại nếu cần nhìn, rồi **Bắt đầu trên trang**; cho phép micro nếu Firefox hỏi. la-ctl không bật lại phiên đã dừng. Đây là hai mức L-10; cờ lệnh nói T5.1 đang tắt, không coi là đã kiểm lệnh dừng bằng lời hay nói chen GĐ3.
4. la-qa xác nhận không có ảnh màn hình lưu mặc định. Nếu phát hiện dữ liệu riêng tư bị gửi/lưu sai, dừng phần liên quan và báo la-lead theo S1–S5.

## 6. Kết quả la-lead trình sau buổi

| Nội dung | Cách ghi |
|---|---|
| Chia sẻ cửa sổ thật | Có/không mở được hộp thoại; chủ dự án chọn được cửa sổ; có hình và con trỏ; nguồn chỉ chứa dữ liệu mẫu |
| Giọng thật | Đủ/thiếu/bỏ qua trong 30 câu, 379 từ chuẩn và số thay/bỏ/thêm; **summary.overall là điểm chính thức**, overall_as_app chỉ chẩn đoán kèm cỡ mẫu/mã bị loại. Ghi số lần đọc lại/lý do, capture_volume và **mức thu 50% đã kiểm trước đọc**, nhãn hotwords, đường dẫn tệp 0600 data/wer/…-owner.json; không chép lời nhận dạng vào repo. Giữ điểm cũ 16,09%, ghi đợt mới riêng. Mốc WER im lặng không chứng minh M3 GĐ3 đạt |
| Nguồn log QA | Đường dẫn **data/logs/turns-<ngày>.jsonl**, phiên bản schema, khoảng giờ/session_id/turn/mã thẻ, file ngày liên quan; ghép assistant_done với bản cost cuối, mốc timing/turn_timing và hiệu chỉnh thiết bị. Thiếu log/mốc hoặc cảnh báo lỗi ghi phải nêu; không đếm dòng cost là lượt mới |
| Phiên liên tục | Giờ bắt đầu/kết thúc từ bộ đo, thời lượng, số lượt và mọi lần gián đoạn |
| Độ trễ | Công thức L-21 từng lượt, thêm số từ speech_end_ms; thiết bị/căn chỉnh ping/click, measured/estimated/null, giữ riêng output/roundtrip; số mẫu, trung vị, p90/p95, lớn nhất, số lỗi/vượt ngưỡng. Tách thường ≤6 giây và nghĩ kỹ ≤10 giây; tách cách chốt và giọng dự phòng, không dùng byte TTS thay tiếng ra loa |
| Chi phí | usage-before/usage-after/cost-diff, delta shop/ledger/UI; tiêu chí ±10% là trị tuyệt đối sai lệch ≤10%; khoảng không có API khác, ngày/mốc/unknown và mọi request hủy; chưa hợp lệ ghi chưa đối chiếu, giữ tổng ngân sách team |
| Cấu hình/duyệt | Mã commit, L-17–L-50/T4.103/T5.45/T5.50, GO/trần và key riêng (chỉ đường dẫn); config/config.toml, 5000 ms/speculative_stt=true/40đ, **240 token**, thường **Haiku 5.5**/nghĩ kỹ **Haiku 4.5**, thinking disabled cho 5.5; model thực sự dùng nếu khác mặc định. Ghi thiết bị/ô tai nghe, mức thu trước đọc/capture_volume, hotwords, phím đã gán, VieNeu/coral/Piper và chuyển giọng/mất câu; inhibit=suspend, voice_commands/observe/memory=false qua G2, mốc ảnh và timeout thật |
| An toàn và trải nghiệm | Kết quả nghe/nhìn/dừng; điều khó dùng; phát hiện dữ liệu không nên gửi/lưu |
| Quyết định | Đạt / không đạt / chưa đủ bằng chứng cho từng tiêu chí; la-lead trình chủ dự án kết luận |

Trang usage có thể cập nhật muộn. Khi chưa đối chiếu được thì giữ G2-03 là **chưa đo** và la-qa bổ sung sau; không kéo dài buổi chỉ để chờ số tiền, không lấy chi phí ước lượng làm tiền thật. Buổi này không nghiệm thu GĐ3–4. Các ngưỡng đã được duyệt tại L-18/L-19; kết quả chưa đo vẫn giữ là chưa đo, không suy ra đạt từ việc thiết kế đã được duyệt.
