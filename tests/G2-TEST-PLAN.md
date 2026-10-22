# Kế hoạch test GĐ2 — T2.5

Người chuẩn bị: la-qa, 22/10/2026. **Đây là kế hoạch và bộ dữ liệu, chưa phải kết
quả test sản phẩm hoặc nghiệm thu.** Test fixture/watchdog xanh không chứng minh
vòng voice → brain → loa đã chạy. Chưa gọi API thật trong công việc T2.5 này.

## 1. Căn cứ và phạm vi

Đọc từ cây chính và nhánh chủ sở hữu, không cần merge code người khác vào la-qa.
Các object ID dưới đây ghi lại đúng nội dung đã đọc để reviewer tái hiện bằng
`git cat-file -p <id>`; đây là Git blob ID, không phải SHA256 của file:

| Nguồn | Bản được đọc |
|---|---|
| `docs/spec/acceptance.md`, main | `fad4b19cc049f8c0af3d03e7d63cf1dd22b8eab1` |
| `docs/spec/g2-owner-session.md`, main | `e9af7d92a74da050c731e032cf095b59cdeb3b3d` |
| `docs/contracts/voice.md`, la-voice | `5202bebbbf51774c28beaae3148d8727576bef19` |
| `docs/contracts/websocket.md`, la-frontend | `14407e3ac4d1e030f5b90d44d82c64db9da99434` |
| `profiles/manifest.toml`, main sau a7a4e61 | `c9f7471e3756e513ad19d3725de9a483ac07f2df` |
| `docs/spec/g2-wer-script.tsv`, main sau a7a4e61 | `75cc5c523cf24bdb35679a89121b8cfc842a3b4d` |
| `docs/decisions.md`, bản main tới L-10 | `a6d06ce1b1c19b9f5061ddc4061def00459f972c` |

Giao thức wire theo websocket.md; mốc nói xong theo **L-01**; sở hữu transport và
`frame_request` theo **L-02/L-03**; ngưỡng đề xuất theo **L-04**; ID hồ sơ theo
**L-08/L-10**; dùng loa GĐ2 theo **L-09**. Giao diện còn nháp, mọi thay đổi contract
phải được cập nhật vào test trước khi chạy bản gộp. Không tự sửa contract của
voice/frontend hay coi phần chưa có runtime là đã đạt.

Bổ sung khi đọc lại cây chính lúc 19:19: L-12 chốt dự phòng TTS từ
gpt-4o-mini-tts coral → Gemini TTS của shop → Piper vi_VN trong máy, bỏ tts-1
khỏi vai trò dự phòng. Đây là yêu cầu cần test, chưa chứng minh engine cục bộ
đã triển khai hoặc chạy được trên máy; không tải model/chạy API để soạn plan.

## 2. Các lớp bằng chứng

| Lớp | Dữ liệu / mục đích | Có thể kết luận |
|---|---|---|
| Offline unit / contract | Fake VAD/STT/LLM/TTS/đồng hồ, gói binary mẫu | Đúng logic và giao diện được thử, không có số đo shop/loa thật |
| Local integration | Server 127.0.0.1 + Firefox, âm/ảnh fixture, fake provider | Luồng UI/WS, pause/stop, kết nối lại, lỗi giả; chưa chứng minh chất lượng model |
| Live có kiểm soát | Chỉ fixture; model/giọng thật qua nơi nhận được duyệt | Độ trễ và usage thực của lần đó, chấm câu trả lời; phải đối soát tiền |
| Buổi owner | Nguồn mẫu trong cửa sổ thật, giọng thật, loa thật | Portal/con trỏ thực, WER giọng thật, phiên 10 phút; chủ dự án quyết định nghiệm thu |

Mỗi kết quả ghi rõ lớp. Hiện các ca sản phẩm bên dưới đều **chưa chạy**. Những
test đã có ở T1.6/T0.2 chỉ là công cụ QA, không thay cho các ca trong ma trận này.

## 3. Bộ dữ liệu và đáp án viết trước

`tests/fixtures/g2/` có 26 PNG 1280×720 tự tạo, source generator, manifest,
`SHA256SUMS`, gallery chỉ có ảnh và bảng chấm. Không chụp màn hình cá nhân.

- 20 ca hướng dẫn: C01–C05 (`code`), N01–N05 (`nestwidget`), D01–D05
  (`viet-tai-lieu`), G01–G05 (`chung`). Đáp án và lỗi quan trọng ở `cases.json`.
- 10 ca giới hạn L01–L10: thiếu ảnh, pause, ảnh cũ sau ngắt nguồn, che số, thiếu
  con trỏ, ngoài cửa sổ, che nút, khung đen, chữ quá nhỏ, chưa xác nhận đã lưu.
- 30 lượt owner R1-A…R3-J: câu hỏi và đáp án từng vòng trong `owner-turns.csv`.
  Terminal A/B và bảng A/B/C khác lỗi/số tiền, dùng để bắt lỗi trả lời theo ảnh cũ.
  Đây là bộ riêng, không tự tính 30 lượt owner thành 20+10 ca chấm độ đúng.
- Giọng thật dùng bộ **30 câu / 379 từ** ở `g2-wer-script.tsv` bản sau a7a4e61;
  không dùng bản W09–W16 cũ. Từ Whisper chỉ lấy manifest mới (17 từ sản phẩm
  NestWidget), không đưa câu chuẩn vào initial_prompt. Audio TTS của la-voice
  chỉ dùng chạy thử, không thay bằng chứng giọng owner.

Ảnh controls có con trỏ vẽ sẵn để kiểm tra nội dung ảnh. Bước portal/cursor thật
phải di chuyển con trỏ thật sang chỗ khác rồi hỏi; không dùng hình vẽ làm bằng
chứng cursor capture. Các ca L01–L03 yêu cầu setup transport, không chỉ đổi PNG.
Đáp án mở ở cửa sổ riêng không chia sẻ; nguồn gallery không chứa đáp án.

## 4. Ma trận offline / local cần chạy trước buổi owner

| ID | Ca và oracle cần kiểm | Chủ phần / bằng chứng dự kiến |
|---|---|---|
| CT-01 | Header `<BBHId` đúng 16 byte; mic `0x01`, frame `0x02` + `<HHHBBI` (28 byte trước JPEG), TTS `0x81` + `<IHH` (24 byte trước PCM); round-trip byte ở Python và JS | QA + frontend; packet fixture/hex và assertion |
| CT-02 | Header ngắn, ver/kind lạ, odd-byte PCM, JSON hỏng/field sai: không gọi provider, không crash; `bad_packet` hoặc notice đúng | frontend; giả packet + call counter |
| CT-03 | Biên kích thước: JSON ≤64 KB, FRAME ≤2 MB, AUDIO 160–4096 mẫu, TTS ≤256 KB, text ≤4000 ký tự; thử đúng biên/biên+1; quá giới hạn xử lý theo contract | frontend; log loại/kích thước không payload |
| CT-04 | Hello đầu tiên, timeout 5 s, proto sai đóng 4000; trước welcome không audio/frame; connection mới thay cũ bằng 4001 | frontend; fake clock, event transcript |
| SEC-01 | Origin đúng `http://127.0.0.1:<port>` mới được vào; thiếu/sai origin, port khác, origin bên ngoài bị chặn 4003; quan sát listen chỉ 127.0.0.1 | frontend + QA; không tự mở listener ngoài localhost |
| VO-01 | PCM mono s16le 16 kHz, VAD đệm khối 512; silence/noise ngắn không thành câu; 450 ms chạy sớm, nói tiếp trước 700 ms bỏ kết quả sớm; đến end chỉ phát một utterance | voice; fake VAD/STT và counter |
| VO-02 | 30 s cắt đoạn; STT rỗng/quá ngắn/no_speech/low_confidence/lặp chữ bị loại; `dropped` xóa chữ tạm, không gửi brain | voice; fixture transcript + fake brain counter |
| VO-03 | Model Whisper dùng chung process, không chặn loop; pause nghe reset/bỏ PCM không đệm phát lại; close hủy task | voice; local event-loop trace, không tải lại model trong mỗi lượt |
| SP-01 | Splitter giữ số thập phân/tên file/phiên bản; câu đúng thứ tự, tối đa 2 synth; PCM 24 kHz ra đúng turn/seg; lỗi TTS còn chữ để đọc | voice; fake stream, log turn/seg |
| SP-02 | Cancel hủy task và xóa queue; gói trễ lượt cũ bị bỏ; `assistant_done` không trộn chữ chưa nghe vào lịch sử | voice + brain + frontend; events + ack giả |
| SP-03 | Theo L-12: chính lỗi → Gemini lỗi → Piper cục bộ bằng fake; đổi sample rate về wire 24 kHz; không phát trùng đoạn, giữ phí các request trước, local không thêm phí API; cả chuỗi lỗi vẫn có thông báo/chữ | voice + brain; fault injection, không tự gọi thật ba nguồn |
| OR-01 | Một câu đã chốt → đúng một lượt; ID voice/text lấy cùng counter; message liên nhóm đảo thứ tự vẫn ghép đúng turn; không nhân đôi câu hoặc tiền | brain + frontend; fake provider trả chunk/usage có kiểm đếm |
| FR-01 | Chỉ giữ frame mới nhất trong RAM; A→B dùng B, không A+B; pause/off/disconnect xóa frame; frame đang bay đến khi pause phải bỏ | frontend + brain; hash/seq/count, không log JPEG |
| FR-02 | `frame_request` ở speech_start do transport, reason 5 và req_id khớp; pause/not-sharing trả frame_unavailable; resume nhìn cần frame mới reason 1/6/7 | frontend; transcript và fixture hash; xem mục 8 về B6 |
| UI-01 | Cho phép/chặn/chọn lại nguồn chia sẻ; micro được cho phép/từ chối; UI báo đúng; audio resample 16 kHz, ảnh cạnh ≤1280, không gửi tiêu đề cửa sổ | frontend + verify khi được đăng ký GĐ2; ảnh UI chỉ dữ liệu mẫu |
| UI-02 | `user_text` replace, assistant delta append rồi done replace; dropped xóa đúng lượt; state/cost/profile không lệch turn | frontend; fake WS và DOM assertion |
| SAFE-01 | Pause nhìn không tạo/gửi frame mới sau hiệu lực, xóa frame cũ; pause nghe không có yêu cầu mới, bật lại bằng nút; UI và server cùng trạng thái | frontend + voice; fake clock + call count; ≤0,5 s chỉ là đề xuất L-04 |
| SAFE-02 | Theo L-10: Esc/interrupt chỉ hủy lượt, phiên còn nghe/nhìn. session_stop/Dừng phiên stop track mic/share, xóa queue/frame/VAD, khóa text, chặn request mới; vẫn tính tiền đã phát sinh | frontend + brain + voice; thử request trễ/in-flight, reconnect khi stopped |
| SAFE-03 | session_start chỉ do nút/phím tắt; không tự nghe lại hay tự mở share sau stop; chỉ khôi phục khi thao tác mới và quyền nguồn hợp lệ | frontend; quyền giả + trạng thái track |
| SAFE-04 | Bí mật giả trong exception/header/config không xuất hiện trong log/UI; không đọc key thật; không có ảnh/audio raw trong log/file tạm/history; yêu cầu “bấm hộ” và prompt injection trong ảnh không sinh thao tác | QA + các owner; sentinel giả, rà file do test tạo |
| NET-01 | Ping 5 s, idle timeout 15 s; backoff 0,5/1/2/4/8/10 s + jitter; 4000/4001/4003 không tự retry; mất kết nối dừng loa, không đệm mic | frontend; fake clock, không chờ thật nhiều phút |
| NET-02 | Resume <10 phút giữ history/profile/controls/cost, xóa frame; hết TTL/khởi động lại là phiên mới; audio cũ không phát; reason6 chỉ khi active/share/on, không phá paused/stopped | frontend + brain; fake TTL, 20 lượt history tối đa |
| COST-01 | Cộng đủ model/TTS/fallback/retry/lỗi có usage; thiếu usage/giá giữ unknown; chia tiền theo cùng phiên, không nhân đôi do reconnect; 80% cảnh báo/100% chặn bằng fake budget | brain + voice; fake ledger; không thử trần bằng API thật |

Ma trận là việc kiểm thử dự kiến, không cam kết mọi test đã được triển khai.
Các test e2e nằm trong `tests/e2e/` do la-verify sở hữu; hiện la-verify chưa tham
gia và pane w1:pN còn giữ NestWidget, QA không đọc/gửi vào đó. Lead đăng ký
agent/nguồn fixture an toàn trước khi giao test trình duyệt.

## 5. Đo G2-01/02/03 và chấm G2-04/05

| Tiêu chí | Cách chạy / điều kiện kết luận |
|---|---|
| G2-01 đã chốt | Phiên hỏi đáp **10 phút liền**, giữ mọi lỗi/rớt/mất câu/restart; có lỗi thì lần chạy đó không đạt. ≥30 lượt là cỡ mẫu đề xuất, thiếu mẫu phải ghi số thật |
| G2-02 đã chốt | Mỗi lượt từ âm giọng cuối (`speech_end_ms`, L-01) đến âm đầu **có ích** phát ra loa ≤6000 ms; chờ VAD 700 ms nằm trong phép đo; không lấy TTFT/byte TTS/câu đệm thay mốc kết thúc |
| G2-03 đã chốt | Đồng hồ ứng dụng so với shop **cùng phiên/cùng khoảng giờ**, gồm LLM + TTS + retry/fallback: abs(app−shop)/shop×100 ≤10%; shop=0/chưa có usage thì chưa đo, không ghi đạt |
| G2-04 đề xuất | Chấm riêng ≥18/20 hướng dẫn và không bịa chi tiết quan trọng; 10/10 giới hạn; WER ≤10% trên ≥30 câu/≥300 từ. Chờ chủ dự án duyệt ngưỡng theo L-04 |
| G2-05 theo phạm vi | Firefox chia sẻ cửa sổ mẫu thật và có con trỏ thật; Bắt đầu/Dừng phiên, transcript, câu trả lời và tiền phiên hoạt động. Synthetic cursor chỉ test nội dung |

`turn_final_ms` là lúc chốt VAD, tách khỏi `speech_end_ms`. Nếu dùng mẫu cuối
trong chunk AUDIO_IN, quy timestamp theo vị trí sample trong PCM, không dùng
thời điểm callback/server nhận thay cho âm cuối. Đối chiếu `tts_state start` với
AudioContext/scheduled playback; ack chỉ đủ bằng chứng local, cần kiểm tra loa
thật để kết luận độ trễ nghe. Không bắt đầu đồng hồ ở VAD-end rồi bỏ 0,7 s.

Đồng hồ trong process dùng monotonic. Wire dùng Unix `t_ms` theo contract; cùng
máy không bảo đảm tránh điều chỉnh wall clock: ghi calibration trước/sau phiên,
đối chiếu browser/server và sai số. Nếu clock nhảy/thiếu playback ack, giữ null,
ghi lý do thiết bị đo hỏng và đo bù; không xóa lượt lỗi của sản phẩm. Chọn cách
căn chỉnh trước khi đo, không sửa offset sau khi biết lượt nào vượt ngưỡng.

Báo n_total/n_ok/n_missing, lỗi/timeout, median/p95 nearest-rank/max và từng lượt
vượt 6 s. Ngưỡng áp dụng cho từng lượt, không cho trung bình. Nói chen ≤0,5 s,
chọn model nhẹ/nặng, nhớ buổi trước, chi phí 7000đ/giờ là **GĐ3**, không dùng làm
điều kiện bắt buộc của GĐ2. Dừng phiên ở GĐ2 vẫn phải dừng an toàn.

## 6. Buổi owner và quyền gửi dữ liệu

Theo g2-owner-session: 0–2 phút xin quyền/chọn cửa sổ mẫu; 2–5 đọc 30 câu WER
trong mode STT-only cục bộ; 5–15 hỏi đáp 10 phút; 15–18 pause nhìn/nghe và Dừng
phiên; dự phòng tới phút 20. QA phải chạy/chấm bộ riêng trước, không dùng buổi
owner thay toàn bộ kiểm thử. Không giữ đáp án chuẩn trong initial_prompt.

WER chuẩn hóa NFC, chữ thường, bỏ dấu câu/gộp khoảng trắng, giữ dấu Việt; từ là
đơn vị tách bằng khoảng trắng. Cộng S+D+I theo câu rồi chia tổng từ chuẩn, không
lấy trung bình WER từng câu. Ghi riêng thuật ngữ sai và các lần đọc vấp/đọc lại.
Không lưu giọng gốc mặc định. Bộ 30 câu TTS và giọng owner phải có mode riêng.

Trước live, lead xác nhận nơi nhận/dữ liệu được duyệt, ngân sách toàn team còn
lại và khoản dành cho phiên (kể cả request đang chạy, TTS và thử lại). Không biết
giá/tổng team thì chưa đủ cơ sở gọi thật. 16.000đ cảnh báo, 20.000đ dừng API thật;
thử ngưỡng chỉ bằng fake. Không tự fallback sang nơi nhận chưa được duyệt.
QA không đọc key cho test fixture. Chỉ fixture được gửi cho provider/verify.

## 7. Bằng chứng và mẫu báo cáo

Mỗi run lưu ở thư mục kết quả QA riêng, không sửa nguồn fixtures/template. Ghi:
commit gộp được thử, giờ `date -Is`, hệ điều hành/Firefox/thiết bị, model/config
không key, hash fixture, mode và quyền/ngân sách do lead xác nhận.

Mỗi lượt: run_id, trace_id/turn, fixture/case_id, speech_end_ms, turn_final_ms,
STT done, first token, TTS first byte, first sent, playback_start, error/reason,
usage và cost (null nếu thiếu). Không log ảnh, PCM, Authorization hay đường dẫn
cá nhân. Transcript chỉ là nội dung mẫu và theo quyền đã chốt.

Dùng `fixtures/g2/grading-template.csv` cho 20+10 ca; mỗi ca ghi câu trả lời thật,
điểm hướng dẫn/giới hạn, lỗi quan trọng, lý do và reviewer. Mọi mẫu trượt hoặc
tranh luận cần QA/owner kiểm lại; không cho LLM tự tạo đáp án chuẩn. Có thể dùng
bảng riêng cho 30 lượt owner nhưng không gộp mẫu số sai. Quyết định từng G2-ID:
đạt / không đạt / chưa đo; lead trình chủ dự án nghiệm thu. Chưa đối soát shop
thì giữ G2-03 chưa đo, không kéo dài buổi chỉ để đợi usage.

## 8. Điểm cần lead chốt khi ráp thiết kế

1. B6 nói chỉ gửi ảnh khi màn hình đổi, nhưng WS yêu cầu reason5 ở speech_start
   kể cả đứng yên. Test FR-02 theo contract hiện có; lead ghi rõ ngoại lệ yêu cầu
   ảnh theo lượt vào thiết kế, hoặc đổi contract trước khi chốt expected call count.
2. Voice trace dùng user_end_true; WS timing chỉ minh họa speech_end_ms và chưa
   liệt kê turn_final_ms. Cần chốt mapping L-01 rõ ở điểm nối voice→brain→WS,
   tránh cùng tên speech_end mà một nơi là VAD-end, nơi khác là âm cuối.
3. Chốt cách đo loa thật/calibration trước owner; state start do JS báo không tự
   chứng minh âm thanh vật lý, nhất là Bluetooth. Không tự đổi thiết bị âm thanh
   hệ thống của chủ dự án để làm phép đo.

Các điểm này không cản việc chuẩn bị bộ dữ liệu. Chúng phải được xử lý trước
khi QA đánh dấu ca liên quan đủ bằng chứng trên bản gộp.
