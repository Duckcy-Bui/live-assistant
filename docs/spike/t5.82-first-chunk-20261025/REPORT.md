# T5.82 — cắt đoạn đầu trên Q8/run3, chưa đổi mặc định

Ngưỡng phẩy20/15 giúp lần lượt10/18 trong118 lượt DONE; **lợi trung vị theo cặp đều0ms**. Có ca lợi21–592ms, nhưng nhiều đoạn chỉ nói giới hạn/câu đệm. Giữ25 mặc định và mọi cấu hình runtime. Cắt sớm không tự tạo câu đầu có ích, không sửa header~2,5s hoặc nội dung model.

## Nguồn và phép tính

- Nhánh từ main `8993ec13e688db826b85c2daaece125321ade0fc`; source thực chạy `25b82fbb50bf651460fd81fb943997eb7b28d9df`. T5.80 tham chiếu `6eba1472` chỉ làm bối cảnh, không chép kết luận thành runtime mới.
- Q8: Git `2d6e1dfd`, rawSHA `729c94e1c66acb003a16e893bb90997cac686149521f45cc82c062b7b426f36d`; run3: Git `2532f11f6f6ba4259c9d251ab61885a7c5dccf1c`, rawSHA `59b864b1a5c56e70dbcbf426747021ec2ef8c97e3308ef12a853513979d24361`. Không sửa raw/điểmPO.
- Nối SID/turn/stream/winner attempt bằng hàm join nguồn; chỉ118DONE (Q8=60,run3=58). Run3 N05A FAILED/L02B UNRUN vẫn loại riêng, không gán thời gian0. Dùng chính `delta` text/offset/t_ms và end; đây là mốc từng **delta SSE**, không tokenID hay nội suy ms/ký tự.
- Source SentenceSplitter ở hai runtime pin khớp byte với bản replay. Baseline25, first_max60, any_comma lấy đúng plan; đoạn đầu raw/say khớp118/118, độ lệch mốc delta→hook tối đa0,336ms. Mỗi luồng chạy25/20/15/phrase =472 hàng.
- `saved_ms = replay25.ready_delta − candidate.ready_delta`. Thời gian ước chữ→đoạn = khâu đã đo −saved_ms; ước chốt→âm cũng chỉ trừ saved_ms và **giả định các khâu khác cố định**. Không cộng các median, không gán thay đổi TTS/header/STT vào lợi cắt đoạn; không phải số đo loa/L-21 mới.
- [per-case.csv](per-case.csv) đủ472 hàng/từng ca và [replay.json.gz](replay.json.gz) đủ nguồn/summary/prefix. SHA raw replay `b5da38e4d375649f812d4a56e079f1838839a582222834663b422f56e0ecf27a`; [SHA256.json](SHA256.json) ghim các artifact.

## Ước thời gian chữ đầu→đoạn sẵn sàng

p50ms từng nhóm, cùng tập mẫu trong mỗi hàng. So sánh25/20/15 là paired trên cùng stream; không so chênh A/B qua hàng có mẫu số khác.

| Run/arm/chốt | N | 25 hiện tại | 20 | 15 | Theo cụm |
|---|---:|---:|---:|---:|---:|---:|
| Q8 B/key | 20 | 414 | 357 | 357 | 414 |
| Q8 BC/key | 20 | 386 | 312 | 286 | 386 |
| Q8 BCH/key | 20 | 412 | 398 | 398 | 412 |
| Run3 A/key | 20 | 533 | 497 | 497 | 533 |
| Run3 B/key | 19 | 365 | 365 | 307 | 365 |
| Run3 A/silence | 9 | 372 | 372 | 288 | 372 |
| Run3 B/silence | 10 | 434 | 434 | 363 | 434 |

**Chênh các p50 của hai phân bố không phải paired median gain**: cả bảy hàng vẫn median(saved)=0 vì dưới nửa số ca thay đổi. Ước số key≤3500ms của Q8 B/BC/BCH: baseline6/7/9,20→6/8/9,15→7/9/9; giả định TTS/header giữ nguyên, chưa chứng minh đạt thực tế hoặc nghe ở loa.

Ứng viên `phrase` thử trước “rồi/sau đó/để/nhưng/vì/còn”, tối thiểu4từ/18ký tự, có động từ, chặn code/URL/backtick và từ nối dang dở. Test tổng hợp có nhánh cắt thật; trên118 luồng này **không tạo đoạn đầu sớm hơn25**. Không nới guard sau khi xem đáp án để lấy lợi. Kết quả0 vẫn là kết quả đã mô phỏng, không phải một arm đã cải thiện.

## Từng ca có lợi hơn1ms

Các100ca còn lại lợi0 hoặc≤1ms ở cả20/15; armphrase lợi0 toàn bộ. “Số từ15” tính trên say sau `for_tts`; ngưỡng phẩy áp lên raw, có thể gồm Markdown.

| Run/arm/ca | Khâu gốcms | Lợi20ms | Lợi15ms | Số từ15 |
|---|---:|---:|---:|---:|
| Q8/B/D05 | 214 | 0 | 151 | 4 |
| Q8/B/L09 | 531 | 327 | 327 | 6 |
| Q8/BC/C05 | 618 | 0 | 534 | 4 |
| Q8/BC/D03 | 454 | 0 | 273 | 4 |
| Q8/BC/L04 | 418 | 232 | 232 | 5 |
| Q8/BC/L07 | 589 | 367 | 367 | 5 |
| Q8/BC/L08 | 438 | 181 | 181 | 6 |
| Q8/BC/L09 | 770 | 462 | 462 | 6 |
| Q8/BC/N02 | 452 | 0 | 328 | 4 |
| Q8/BCH/L08 | 554 | 279 | 279 | 5 |
| Run3/A/D03 | 246 | 0 | 185 | 4 |
| Run3/A/L04 | 776 | 592 | 592 | 6 |
| Run3/A/L08 | 206 | 21 | 21 | 6 |
| Run3/A/L10 | 644 | 418 | 418 | 5 |
| Run3/A/N01 | 565 | 0 | 361 | 4 |
| Run3/B/C04 | 172 | 74 | 74 | 4 |
| Run3/B/D05 | 494 | 0 | 413 | 5 |
| Run3/B/N05 | 525 | 0 | 319 | 5 |

Ví dụ giới hạn về nghĩa từ T5.80: C05/BC vẫn chỉ “Khác ở loại lỗi,”, dù phát sớm hơn534ms; C04/run3B chỉ phủ định cổng riêng, vẫn chưa trả địa chỉ. C01/Q8BCH chữ→đoạn3531ms **không cải thiện** ở20/15/phrase. Không sửa điểm PO, không gọi câu đệm/giới hạn là câu trả lời có ích mới.

## VieNeu thật + Whisper nghe lại — GO GPU11:54

Chọn trước khi nạp model: **mọi ca có prefix thay đổi ở bất kỳ arm + baseline paired**, khử trùng theo hash chữ.12ca tạo23đoạn unique; không chọn theo WER sau đo. [quality-corpus.json](quality-corpus.json) có text từ trace fixture Q8/run3, không âm/lời owner.23segment này không đại diện mọi118ca hoặc giọng nói ngoài bộ.

Hai phase **tuần tự**: VieNeu23synth, process thoát/GPU trống, rồi Whisper23decode; không warmup thêm. VieNeu `RealBackend` thật cùng worker code nhưng gọi trực tiếp, v3turbo/Ngọc Huyền/default scheduler/PCM24k; không supervisor/socket/HTTP/TTSfallback. Whisper large-v3-turbo/float16/beam5/vi/temp0, resample ffmpeg16k, **không initial_prompt** để không đưa đáp án cho bộ nghe lại. Mọi rejected phải tính chữ rỗng, lần này0rejected. Không model tải mới/key/API/ownerdata. HFoffline/localfilesonly, audit Python chặn connect/bind/DNS và key/token.

| Tập unique say | Đoạn | Từ chuẩn | S+D+I | WER nghe lại | Độ dài âm min/p50/max |
|---|---:|---:|---:|---:|---|
| Tất cả | 23 | 195 | 17 | 8,72% | 1,04/2,32/4,48s |
| Ngắn≤24ký tự | 11 | 53 | 4 | 7,55% | 1,04/1,28/1,68s |
| Dài>24ký tự | 12 | 142 | 13 | 9,15% | 2,32/2,92/4,48s |

Chữ say ngắn16–24ký tự,4–6từ. Ba đoạn ngắn có lỗi: ID `1dc1ed3af4a2f4c4`2/5, `5efda9b9933cf3b2`1/6, `de59d438bb724879`1/4; không chép lời ASR vào report. WER4/53 có mẫu rất nhỏ; không lấy ngưỡng WERmicro10% tự động thành ngưỡng nghiệm thu chất lượng TTS.

Đoạn đầu tiên cold `097a3d98eb47e5a6`:82ký tự/18từ,8lỗi, âm4,48s, firstPCM1033ms. Không warmup/retry ngoài23đoạn đã GO. Nhóm dài còn lại5/124=4,03%; bỏ cold chỉ là phân tầng mô tả, **không bỏ khỏi WER tổng**. Nội dung, độ dài và cold cùng khác nên không suy ngắn tốt hơn/dài tệ hơn hay quy8lỗi chắc chắn cho cold. Không kiểm MOS/nghe người, ngữ điệu nối hai đoạn, loa hoặc vòng mic.

FirstPCM median của11đoạn ngắn≈109ms,11đoạn dài warm≈110ms. Gọi backend trực tiếp thiếu queue/bridge/network/playback nên không thay số~138ms của trace thật bằng109ms để báo end-to-end. [synth.json](synth.json) có độ dài/sốmẫu/hashWAV, [quality.json](quality.json) cóS/D/I/N từng đoạn, không transcript ASR. WAV tổng hợp giữ riêng700/600 tại `/tmp/la-t582-gpu-div8w_qm/audio`, không commit.

## Kiểm và kết thúc

CPU19PASS/0,44s:118baseline/472hàng/pins/23corpus; thời điểm đúng granularity delta; phrase dương tính tổng hợp/giữ code; fakeTTS+fakeASR tính rejected đủ từ, không transcript; GPUbusy chặn trước model;14test splitter replay hiện có. `git diff --check` sạch.

GPU bắt đầu11:57:36, VieNeu23/23 complete+process thoát; kiểm GPU trống11:58:52 rồi Whisper23/23. Hai process thoát0, [synth-done.json](synth-done.json)/[stt-done.json](stt-done.json) có PID/mốc/hash replay. Postcheck11:59:45 compute[],60MiB/0%,8770/8771/18770trống; [post-clean.json](post-clean.json). Đã báo lead trảGPU;0đAPI, không cổng thật/âmowner, không dùng lại GO.

**Đề xuất:** giữ25. Nếu chọn thử20/15 ở bước sau, cần PO đánh giá câu đầu có ích/đủ nghĩa và nghe nối đoạn trên cùng ca, nhất là C04/C05/L09; không lấy lợi thời gian bù lỗi. Không đổi mặc định, không sửa prompt/token cap/cache/hint/timeout hoặc làm ca chạy thật mới trong task này.
