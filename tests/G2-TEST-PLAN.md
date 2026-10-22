# Kế hoạch test GĐ2 — T2.5

Người chuẩn bị: la-qa, bản v3 theo L-11 đến L-26, 22/10/2026. **Đây là kế hoạch và bộ dữ liệu, chưa phải kết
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
| `docs/contracts/websocket.md`, main40efb13 | `101522adbac299528bd068448a7184aa026f8d9c` |
| `docs/contracts/brain.md`, main40efb13 | `87290a432cf39ad26bd088c9cad4582ed0ff099c` |
| `profiles/manifest.toml`, main sau a7a4e61 | `c9f7471e3756e513ad19d3725de9a483ac07f2df` |
| `docs/spec/g2-wer-script.tsv`, main sau a7a4e61 | `75cc5c523cf24bdb35679a89121b8cfc842a3b4d` |
| `docs/decisions.md`, main gồm L-26 | `8b1f88d48bae725bee0a730cae0ddbcebba5eae6` |

Quyết định L-17–L-22 và phần làm rõ L-25/L-26 là căn cứ hiện tại nếu các
contract/acceptance nền trong bảng chưa cập nhật kịp. L-18 duyệt các ngưỡng trước
đây ghi đề xuất. Giao thức theo owner frontend; code/contract đang được đồng bộ,
không tự sửa thư mục owner. L-10 tách interrupt/session_stop; L-13 tách ảnh gửi
lên khi đổi và ảnh cache kèm từng request; L-14 đặt tên mốc, L-14b hiệu chỉnh
thiết bị, **L-21 lấy turn_final_ms làm mốc chính**, speech_end_ms là số tham khảo.

L-11: Haiku 4.5 mặc định, hedge Haiku ở 3,9 s; chỉ dùng Sonnet cho nghĩ kỹ,
hedge Haiku ở 5 s; không Gemini LLM. Deadline từng bản soạn 8 s chữ đầu/12 s tổng; final+12 s là chốt chặn riêng (L-25).
L-12/L-16: TTS coral → Gemini TTS → Piper cục bộ. L-19: GĐ3 nghĩ kỹ ≤10 s,
lượt thường ≤3,5 s. GĐ2 vẫn ≤6 s. Không suy ra các ngưỡng đã đạt từ bench cũ.

L-17: chốt sau 5000 ms im lặng (config được); gửi ngay bằng từ cuối xong/hết
hoặc Enter/Space, có countdown. STT tạm 450 ms; L-22 chỉ mở bản soạn từ 700 ms
và chữ đã khác sau chuẩn hóa. LLM + byte TTS đầu soạn trong RAM, không phát
trước final; nói tiếp thì hủy, chi phí vẫn ghi. L-22 giới hạn 2 attempt/revision,
2 LLM active/session, 4 bản soạn/turn, trần prep 40đ/turn (L-27); chạm giới hạn thì
ngừng soạn sẵn, chỉ soạn một bản cuối khi chốt. Không bỏ tiền của bản bị hủy.

L-25 làm rõ deadline: mỗi bản soạn có 8 s chữ đầu/12 s tổng từ lúc request;
promote giữ deadline cũ, không reset. Không có bản dùng được thì mở một bản tại
final, có 8/12 s riêng. Người dùng chưa chốt có thể nói bao lâu cũng được;
không lấy timer bản soạn để kết thúc lượt của người dùng. Thêm chốt chặn:
final+12 s chưa phát gì thì báo lỗi ngắn và hủy tất cả request/buffer.

L-26: tuổi ảnh tính từ xác nhận gần nhất. Mỗi bản soạn mới (draft hoặc final)
xin frame; unchanged xác nhận cache mà không upload lại JPEG. Không xác nhận
trong 2s thì không gửi ảnh và kèm câu “không có ảnh hiện tại”. Đang pause không
xin hoặc gửi ảnh; bản promote được tái dùng khi nội dung/epoch còn khớp.

## 2. Các lớp bằng chứng

| Lớp | Dữ liệu / mục đích | Có thể kết luận |
|---|---|---|
| Offline unit / contract | Fake VAD/STT/LLM/TTS/đồng hồ, gói binary mẫu | Đúng logic và giao diện được thử, không có số đo shop/loa thật |
| Local integration | Server 127.0.0.1 + Firefox, âm/ảnh fixture, fake provider | Luồng UI/WS, pause/stop, kết nối lại, lỗi giả; chưa chứng minh chất lượng model |
| Live có kiểm soát | Chỉ fixture; model/giọng thật qua nơi nhận được duyệt | Độ trễ và usage thực của lần đó, chấm câu trả lời; phải đối soát tiền |
| Buổi owner | Nguồn mẫu trong cửa sổ thật, giọng thật, loa thật | Portal/con trỏ thực, WER giọng thật, phiên 10 phút; chủ dự án quyết định nghiệm thu |

Mỗi kết quả ghi rõ lớp. Các ca runtime với cổng giả đã có bằng chứng ở mục 9;
các ca browser/thiết bị/model thật và owner chưa chạy. Test T1.6/T0.2 chỉ kiểm
công cụ QA, không thay các ca sản phẩm trong ma trận này.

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
  không dùng bản W09–W16 cũ. Từ Whisper chỉ lấy manifest hiện hành đã chốt
  cho lần chạy, không đưa câu chuẩn vào initial_prompt. Audio TTS của la-voice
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
| VO-01 | L-17/22: PCM mono16k, STT tạm450ms, pause700ms+chữ đổi mới prepare; im<5000ms rồi nói tiếp vẫn cùng lượt; final5000ms hoặc gửi ngay, đúng một utterance final | voice + brain; fake VAD/STT/clock, các mốc 449/450/699/700/4999/5000ms |
| VO-02 | 30 s cắt đoạn; STT rỗng/quá ngắn/no_speech/low_confidence/lặp chữ bị loại; `dropped` xóa chữ tạm, không gửi brain | voice; fixture transcript + fake brain counter |
| VO-03 | Model Whisper dùng chung process, không chặn loop; pause nghe reset/bỏ PCM không đệm phát lại; close hủy task | voice; local event-loop trace, không tải lại model trong mỗi lượt |
| SP-01 | Splitter giữ số thập phân/tên file/phiên bản; câu đúng thứ tự, tối đa 2 synth; PCM 24 kHz ra đúng turn/seg; lỗi TTS còn chữ để đọc | voice; fake stream, log turn/seg |
| SP-02 | Cancel hủy task và xóa queue; gói trễ lượt cũ bị bỏ; `assistant_done` không trộn chữ chưa nghe vào lịch sử | voice + brain + frontend; events + ack giả |
| SP-03 | Theo L-12: chính lỗi → Gemini lỗi → Piper cục bộ bằng fake; đổi sample rate về wire 24 kHz; không phát trùng đoạn, giữ phí các request trước, local không thêm phí API; cả chuỗi lỗi vẫn có thông báo/chữ | voice + brain; fault injection, không tự gọi thật ba nguồn |
| OR-01 | Một câu đã chốt → đúng một lượt; ID voice/text lấy cùng counter; message liên nhóm đảo thứ tự vẫn ghép đúng turn; không nhân đôi câu hoặc tiền | brain + frontend; fake provider trả chunk/usage có kiểm đếm |
| FR-01 | Chỉ giữ frame mới nhất trong RAM; A→B dùng B, không A+B; pause/off/disconnect xóa frame; frame đang bay đến khi pause phải bỏ | frontend + brain; hash/seq/count, không log JPEG |
| FR-02 | L-26: mỗi draft/final mới xin frame; trang trả JPEG mới hoặc frame_unchanged đúng id/seq/epoch, làm mới mốc xác nhận cache. max_frame_age_ms=2000 tính từ xác nhận, không từ capture; thiếu ACK trong 2s bỏ ảnh và nói “không có ảnh hiện tại”; paused không xin/không gửi ảnh. Promote dùng lại bản đã xác nhận, không mở request LLM mới chỉ vì đã chờ final 5s | frontend + brain; đếm byte upload và ảnh/request độc lập |
| UI-01 | Cho phép/chặn/chọn lại nguồn chia sẻ; micro được cho phép/từ chối; UI báo đúng; audio resample 16 kHz, ảnh cạnh ≤1280, không gửi tiêu đề cửa sổ | frontend + verify khi được đăng ký GĐ2; ảnh UI chỉ dữ liệu mẫu |
| UI-02 | `user_text` replace, assistant delta append rồi done replace; dropped xóa đúng lượt; state/cost/profile không lệch turn | frontend; fake WS và DOM assertion |
| SAFE-01 | Pause nhìn không tạo/gửi frame mới sau hiệu lực, xóa frame cũ; pause nghe không có yêu cầu mới, bật lại bằng nút; UI và server cùng trạng thái | frontend + voice; fake clock + call count; ≤0,5 s được duyệt L-18 |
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
| G2-01 đã chốt | Phiên hỏi đáp 10 phút liền, ít nhất30lượt theo L-18; giữ mọi lỗi/rớt/mất câu/restart. Thiếu mẫu ghi chưa đủ; lỗi sản phẩm làm lần chạy không đạt |
| G2-02 đã chốt | L-21: playback_start_ms − turn_final_ms + device_roundtrip_ms ≤6000ms từng lượt. Báo thêm số từ speech_end_ms. Không lấy TTFT/byte TTS/câu đệm làm âm trả lời có ích |
| G2-03 đã chốt | Đồng hồ ứng dụng so với shop **cùng phiên/cùng khoảng giờ**, gồm LLM + TTS + retry/fallback: abs(app−shop)/shop×100 ≤10%; shop=0/chưa có usage thì chưa đo, không ghi đạt |
| G2-04 đã duyệt L-18 | ≥18/20 hướng dẫn và không bịa chi tiết quan trọng; 10/10 giới hạn; WER ≤10% trên ≥30 câu/≥300 từ; cỡ mẫu theo acceptance đã được duyệt |
| G2-05 theo phạm vi | Firefox chia sẻ cửa sổ mẫu thật và có con trỏ thật; Bắt đầu/Dừng phiên, transcript, câu trả lời và tiền phiên hoạt động. Synthetic cursor chỉ test nội dung |

Mốc L-14 chung: speech_end_ms, turn_final_ms, llm_first_text_ms,
tts_first_byte_ms (server gửi byte đầu xuống, khác tts_api_first_byte_ms),
playback_start_ms (browser đã quy về đồng hồ server bằng ping). L-21 bỏ 5 giây
chờ chủ ý khỏi số chính; số tham khảo vẫn tính từ speech_end_ms. Ngưỡng áp dụng
từng lượt, không lấy trung bình hoặc thay bằng câu đệm.

L-14b giữ riêng device_roundtrip_ms/roundtrip_ms và output_latency_ms. Click đo
đường ra + truyền âm + đường vào, cùng AudioContext. Nếu thiếu roundtrip chỉ
ước tính khi có cả inputLatency/outputLatency; baseLatency không thay input.
Thiếu dữ liệu giữ null, không tính đạt. Trang đo ở bench/calibration/, không
đổi thiết bị hay mức thu; AEC-off phải ghi điều kiện khác phiên AEC-on. Không
tính calibration thiết bị khác là hợp lệ. Chưa đo loa thật thì không có proof vật lý.

bench/timing.py tính công thức L-21, số từ speech_end và uncertainty clock;
không trộn mock/local/live hoặc estimated/measured. Nếu khoảng sai số cắt ngưỡng
thì within_target=null. Thu đủ mốc trước khi tính đủ bằng chứng; không bỏ lỗi
clock/thiếu ack thành số 0. Đồng hồ khoảng cách dùng monotonic; ping chỉ quy
browser→server. Calibration trước/sau phiên, ghi sai số, không sửa offset sau khi
biết lượt nào trượt. GĐ3 nói chen/model/ghi nhớ vẫn kiểm riêng, không thay GĐ2.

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

## 8. Ma trận soạn sẵn / chi phí theo L-17, L-22

| ID | Kích thích và oracle runtime |
|---|---|
| PRE-01 | Im450ms chỉ STT, chưa prepare; 699ms chưa prepare; 700ms+text khác mở đúng một revision. Cùng text sau chuẩn hóa không mở lại |
| PRE-02 | 4999ms chưa phát; 5000ms final, bản khớp revision/profile/frame epoch được promote, dùng lại LLM/TTS đã đệm, không gọi chính lần nữa |
| PRE-03 | Nói tiếp lúc2s: hủy LLM/TTS, xóa buffer, không audio/assistant_text ra ngoài trước final; token/PCM muộn của revision cũ bỏ; finaltext mới không dùng bản cũ |
| PRE-04 | Final khác partial/STT bị loại/profile epoch đổi/vision pause/disconnect/stop: bỏ bản soạn, đóng stream thật; không phát buffer cũ sau reconnect/resume |
| PRE-05 | Xong/hết ở cuối câu và Enter/Space chốt ngay, bỏ từ gửi khỏi transcript; từ nằm giữa câu/trích dẫn không tự chốt; phím trong ô nhập/IME xử lý theo contract UI, không gửi hai lần |
| PRE-06 | Mỗi revision≤2attempt (chính+hedge), session≤2LLM active; revision mới chỉ mở khi cũ đóng. Race token/hedge/cancel không tạo request thứ3 |
| PRE-07 | Pause/nói tiếp nhiều lần: tối đa4bản soạn; pause tiếp theo ngừng speculative, chỉ một bản final; đếm riêng final với4bản soạn trước |
| PRE-08 | L-27: prep total LLM+TTS+loser+unknown tới40đ/turn thì dừng prep. TTS bị từ chối khi prep phải hoãn tới promote, không bỏ câu; sau promote chịu trần ngày. Reservation trước gọi, không đợi cost event sau mới chặn; bản final vẫn phải qua trần team |
| PRE-09 | Discard: tiền LLM/TTS đã chạy vẫn có ledger entry (final/estimated/unknown). Unknown giữ reserve, event trùng không cộng đôi; tiền hiện UI, không refund/release miễn phí |
| PRE-10 | Promote: phí prep được dùng đúng một lần, không nhân đôi khi final/ack/cost replay. TTS first API byte có thể trước final, nhưng tts_first_byte_ms xuống trang không trước final |
| PRE-11 | Winner có text rồi lỗi không nối loser; primary401/403 không hedge; mỗi bản soạn8s chữ đầu/12s tổng không reset khi hedge/promote; Haiku/Sonnet theoL11, không Gemini LLM |
| PRE-12 | Tính báo cáo cả số latency từ final và speech_end; timeout/prep bị bỏ không được xóa khỏi mẫu/cost. Bản soạn xong sớm không chứng minh âm ra loa sớm trước final |
| PRE-13 | L25: bản soạn hết hạn trước final vẫn được mở bản khác theoL22; promote lúc gần hạn không reset; không có bản dùng được mới tạo finalrequest8/12s riêng. Nói dài trước final không tự kết thúc; final+12s chưa audio phải lỗi ngắn/hủy hết |

Các ca PRE phải gọi BrainEngine/BrainSession/ledger runtime thật với provider,
speaker và clock giả có điều khiển. Không tự viết toy orchestrator để làm PASS.
T4.1 đang được owner hoàn thiện; chưa có commit ghép cuối nên các ca chưa chạy
phải giữ UNRUN và báo riêng. Test công cụ đo/DSP không thay cho PRE runtime.

## 9. Trạng thái bằng chứng T4.4

- Runtime được kiểm trực tiếp từ main e524d8f đã gộp T4.1/L-26, adapter app
  và voice (bản cuối trước bàn giao). Runner xác nhận
  đường dẫn import server thuộc cây chính; bộ QA/bench lấy từ nhánh la-qa qua
  --qa-root vì chưa gộp. Report ghi riêng hai HEAD và dirty flag.
- Báo cáo chốt bench/results/t4.4-main-e524d8f-final.json: QA124, app WS50,
  engine11, session15, config7, adapter2, DSP6 pass (215 tổng, không skip).
  Venv chung có sẵn thư viện, VAD CPU trên âm fixture và vòng voice/brain thật
  đã chạy; STT scripted, TTS/LLM/provider/trang vẫn giả. Không có chất lượng
  Whisper/giọng đọc/model hoặc số đo âm thanh thiết bị thật từ các test này.
- 8 ca QA tests/integration/test_app_brain.py dùng AppSession, BrainSession,
  Engine, AsyncProvider, Ledger thật; chỉ giả HTTP (MockTransport), voice và
  trang. Kiểm cache xác nhận qua tuổi 5s/promote, không audio trước final,
  noACK/seq sai/timeout, resume khi chờ ảnh, pause và phí bản soạn bị bỏ;
  thêm clock playback từ app đi vào bench L-21. Đây chưa phải trình duyệt
  hoặc âm thanh thiết bị thật.
- tests/integration/test_brain_budget.py kiểm trần prep40đ theo L-27 dùng chung LLM/TTS,
  unknown không refund, trần ngày khi promote, HTTP401 không hedge và stream
  aclose khi hủy. Ca truncated-stream tắt hedge riêng để kiểm reserve1attempt;
  owner runtime kiểm riêng hedge2attempt và tiền loser.
- Owner session kiểm L-25 giữ deadline khi promote, expired draft tạo final mới,
  final không có audio thì lỗi/hủy. Các thời gian test rút ngắn qua cấu hình;
  không dùng số đó làm độ trễ sản phẩm.
- Trang click chưa kiểm trên browser/thiết bị: backend Browser iab không có;
  DSP fake pass không thay browser hoặc calibration thiết bị. Không gán toàn bộ
  click roundtrip cho output_latency_ms; trường output vẫn null khi chưa tách.
- Chưa chạy phiên10phút/owner/model thật, chưa đối soát shop. G2-01..05 vẫn
  UNRUN; T4.6 thực hiện các phép đo này trước khi nghiệm thu. Giữ báo cáo cũ
  để truy nguồn; báo cáo offline xanh không tự chấm đạt nghiệm thu.

Lịch sử report: main40efb13 pass với venv QA có một module skip; main5068ac0
trong venv chung ghi app49pass/1fail, chưa giữ được ID lỗi ở runner cũ. Giữ
nguyên report này; bản runner mới lưu failed_cases không payload. Trên main
e524d8f, app chạy tách lại50/50 và report đầy đủ50/50; không kết luận nguyên
nhân lỗi lịch sử đã được xác định chỉ từ việc chạy lại xanh.

Kiểm lại detached5068ac0 cùng venv: app50/50 pass; xem
bench/results/t4.4-recheck-5068ac0.json. Lỗi lịch sử không tái hiện được,
nguyên nhân vẫn chưa rõ; không xóa hoặc chuyển báo cáo lỗi cũ thành PASS.
