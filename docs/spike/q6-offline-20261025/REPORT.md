# Q6: phân tích offline 30 câu cáp ngày 25/10

Đã giải mã 120/120 lượt, xoá đủ 30 WAV + 30 metadata sau khi mỗi câu hoàn tất bốn cấu hình. Không cấu hình nào đạt WER tổng ≤10% trên bộ này. Giữ prompt và cờ sản phẩm hiện tại; hotwords mở rộng toàn bộ thuật ngữ NestWidget **chưa đo**.

## Phạm vi và bằng chứng

- Owner đồng ý ghi âm theo L-63; lead09:34 cấp GO GPU0đ tới10:00. Chạy09:37:30–09:38:33, thoát0; trả slot09:38:38. Một model/một tiến trình, giải mã tuần tự, không decode warmup phụ, không API/key/TTS/listener. Python chặn connect/bind/DNS và đọc key/token; HF offline, model local_files_only. Không phát lại âm ra loa hoặc gửi âm/chữ đi.
- Source helper `3710188fd602ec641918b2bd88cd9af3e464e500`, SHA256 `aa022d0982c0474cad33fc490d67f7c0d2aac782bdc3fd5cf0a2ddee00e27640`; nhánh `la-voice-q6-offline`, nền main `98e1f304c3689f3a3891fd890b0ab8371729a9eb`. Hai file source/test, không thay runtime sản phẩm. CPU38PASS/0,35s: bốn arm trước xoá, checkpoint trước xoá, lỗi giữ câu chưa xong, prompt/config khớp, không lưu transcript, rejected tính toàn bộ từ chuẩn.
- Đầu vào là đúng lượt `cap-30-20261025-085711.jsonl`: 30/30 có chữ, uniqueW01..W30, requested/armed30/30true. Owner đọc xong theo lead09:03; không xác nhận thủ công từng chữ bằng nghe âm.
- APK thực trên A06 SHA256 `846da84a67e06730062aa12d27eb1c27ddb4059c00683e2b16bbea2fd5278794`, source ICU `b6008371`; máy chủ PC lúc khởi động main `b0741b6312ceb734031a4aa7635bf09a27519ec0`. Config cục bộ SHA256 `948e38de48630fb6ddb498d55e2766853ea00e533f372907492d69ee49f80ad6`; hint0/shared_lock=false, brain/tts fake. Reference SHA256 `a8b22d07fbc45d5674fa55ab704df9ca3da25d67fbcfa4cc1ac830669b557dd0`.
- Raw SHA256 `f8aa256d04f93a464cad52de6b241ea4c17db616c5bd57143aab55b5375ac6ac`; score gốc SHA256 `45b06602ccd1b627776e2a729c68b48433b9117dd23558e48936339ea895125d`. Hai file có chữ giữ riêng600 tại máy, không đưa vào commit. Manifest WAV trước xoá SHA256 `c07a4761a66151d4d3cb2eae26b4f7fada512b99dd8056ca80b733e63c3788b2`; đã kiểm toàn bộ hash WAV/metadata và hash PCM trước decode.
- [q6-4arm.json](q6-4arm.json) chỉ mã/số/hash/từ trong bộ chuẩn, SHA256 `df1d736b774ddeed3938157af2910abc08383bf933f5cc9e00fbe0b7c2334c4b`. Đối chiếu120 ô câu×arm và16 ô hồ sơ×arm khớp, mỗi arm đủ30câu/379từ. [diagnostic-derived.json](diagnostic-derived.json) chỉ phép đối chiếu raw CPU; không có lời nhận dạng. [post-clean.json](post-clean.json): kho âm0, cổng8770/8771 trống, compute[], GPU60MiB/0% sau process thoát.

## Thiết kế bốn cấu hình

Mỗi câu chạy đủ bốn arm trên cùng WAV toàn VAD; xoay thứ tự theo mã câu để giảm thiên lệch nóng model. Giữ beam5/temperature0/languagevi/ngưỡng judge và các settings gốc, chỉ đổi prompt/hotwords. Prompt/settings của bản ghi phải khớp trước nạp model. Checkpoint fsync sau từng decode; chỉ sau đủ bốn arm mới xoá WAV+metadata câu đó. Không tạo bản sao âm.

| Arm | initial_prompt | hotwords |
|---|---|---|
| current | prompt hồ sơ hiện tại | tắt |
| hotwords | prompt hồ sơ hiện tại | bật, cùng nội dung prompt hồ sơ |
| short | code7 mục; nestwidget2 mục; tài liệu5 mục; chung3 mục, cụ thể trong JSON/source | tắt |
| no_prompt | không prompt | tắt |

Giới hạn quan trọng: hotwords của NestWidget chỉ gồm bốn mục hiện tại **NestWidget, Brand Context, Outfy, Shot**. Arm này chưa bổ sung glossary16 cụm của bộ chuẩn. Không dùng kết quả này để kết luận glossary đầy đủ không có ích. Âm đã xoá đúng Q6, không thể chạy thêm arm trên dữ liệu này. Không tối ưu prompt dựa trên từng câu rồi gọi đó là kết quả độc lập.

## WER, kể cả rejected

| Cấu hình | S/D/I | Lỗi/379 | WER tổng | Code/100 | NestWidget/102 | Tài liệu/89 | Chung/88 | Rejected |
|---|---|---|---|---|---|---|---|---|
| Cáp gốc | 25/10/5 | 40 | 10,55% | 10,00% | 19,61% | 7,87% | 3,41% | 0 |
| current toàn WAV | 24/10/4 | 38 | 10,03% | 10,00% | 18,63% | 6,74% | 3,41% | 0 |
| hotwords | 23/10/5 | 38 | 10,03% | 10,00% | 19,61% | 6,74% | 2,27% | 0 |
| short | 32/12/5 | 49 | 12,93% | 12,00% | 22,55% | 8,99% | 6,82% | 0 |
| no_prompt | 31/38/8 | 77 | 20,32% | 11,00% | 34,31% | 14,61% | 20,45% | 2 |

`38/379=10,026%` vẫn **trên10%**, không làm tròn thành đạt. No_prompt rejected W15/W28: `hallucination/run`, mỗi câu13 từ vẫn cộng đủ26 từ bỏ vào WER. Các arm còn lại không rejected. Không timeout/thiếu câu trong lần offline này.

## Khoanh vùng lỗi code/NestWidget

1. **W19 của bộ hiện tại là hồ sơ tài liệu**,13từ,0lỗi ở cáp gốc lẫn cả bốn arm; không rejected. Không tái hiện hay giải thích ngược W19 rejected lịch sử từ lần này.
2. **Code:** 10 lỗi cáp gốc = W01:1, W02:1, W03:2, W05:1, W08:5. W08 bỏ năm từ đầu theo alignment; current/hotwords/short toàn WAV vẫn D5. No_prompt giảm còn S1+D1 ở riêng W08 nhưng làm toàn bộ code11 lỗi và tổng77 lỗi, nên không đủ lý do bỏ prompt. Chưa thể gán nguyên nhân W08 cho owner đọc sớm, cắt đầu micro hay cắt cuối: chưa có kiểm nghe thủ công, và chính thay prompt đã đổi lỗi trên cùng WAV.
3. Các từ kỹ thuật sai bền ở bản current/hotwords: `traceback` W02 (1/1), `commit` và `branch` W03 (mỗi1/1), `heading` W20 (1/1), `Outfy` W15 (1/1). `PDF`, `WebSocket`, `Word` mỗi0/1 sai trong nhóm sáu từ từng theo dõi. Những mẫu này rất ít, không phải tỷ lệ khái quát.
4. **NestWidget:** cáp gốc20 lỗi ở7/8câu; W11=6, W09=4, W13=4, W16=3 chiếm17/20. Đối chiếu glossary16 cụm lấy hoàn toàn từ reference cho thấy11/20 lỗi là thay/bỏ tại vị trí từ kỹ thuật, thêm4 lỗi chèn và5 lỗi khác. Các cụm chưa có trong prompt bốn mục hiện tại gồm `AI Generation`, `Brief`, `Clip versions`, `Merge`, `Enhance`, `UGC`, `Widget shoppable`… Các mã thiếu cụm có trong JSON dẫn xuất. Đây là bằng chứng khoảng trống glossary và lỗi nhận dạng tại các vị trí ấy; **chưa chứng minh** thêm glossary sẽ sửa được.
5. Hotwords hiện tại chỉ sửa một lỗi ở W29 và thêm một lỗi chèn W14 so với current; code không đổi, NestWidget tăng19→20 lỗi. Không đề xuất bật cờ từ kết quả này.
6. Cả30 bản ghi là STT nguồn `early`. WAV lưu toàn đoạn VAD, dài hơn audio STT gốc; current toàn WAV cải thiện đúng W09 và W20 mỗi1 lỗi, các câu khác bằng cáp gốc. Vì audio giải mã khác chiều dài/đuôi im lặng, **không thay WER cáp40/379 bằng WER offline38/379**, không gọi hai cải thiện là tác dụng hotwords.
7. Không thấy bão hoà PCM số: clip_fraction=0 ở30/30, peak tối đa≈0,550. Chưa đo SNR, chưa kiểm nghe phát âm; không suy âm hoàn toàn sạch hoặc lỗi chắc chắn do model/prompt. Không có lỗi rejected/runtime để quy cho luật judge ở ba arm có prompt.

## Kết thúc và hướng tiếp theo

Máy chủ cáp PID1278933 đã tắt theo lead09:34/L-64; A06 đã rút, không chạy adb gỡ reverse khi không còn máy. GPU offline process cũng đã thoát; không listener/worker/compute còn giữ. Raw/score A2 và report số liệu vẫn ở máy, âm/metadata Q6 đã xoá hết.

Giữ cấu hình sản phẩm. Nếu lead muốn đo glossary mở rộng, chuẩn bị từ bộ tài liệu công khai rồi cần bộ âm/đồng ý/slot mới; đánh giá trên dữ liệu giữ riêng, tránh chọn prompt theo lỗi của chính30câu này. Việc đó **UNRUN**. Không suy kết quả offline thành nghiệm thu A4 đủ15ca; L-64 giữ3/15 chạy,12UNRUN.
