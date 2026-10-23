# Review phần máy chủ của la-ui tại b134227

La-brain, 23/10/2026. Review chỉ đọc theo la-lead 17:51; lưu báo cáo riêng theo
la-lead 17:54. Không chạy test, API, GPU, server hoặc browser trong review này.
Không sửa code owner. Số dòng bên dưới theo bản ứng viên đã ghim, không theo
main sau đó.

## Phạm vi và kết luận

- Ứng viên: `b1342273c3507695d70c0744a59306ae0449e151`.
- Main lúc bắt đầu: `2372a15f44706f662840c4543f67f6b7a749ede8`.
- Merge-base: `2f5ec0826a7c83d90b33c6cf5386cbf50e53ced5`.
- Phạm vi: `git diff 2372a15...b134227 -- server/ web/protocol.js docs/contracts`.
  Có 10 file, thêm 564 dòng, bỏ 4 dòng. `web/protocol.js` không có diff.

**Một lỗi vừa ở production, một điểm thấp ở fake. Đề nghị sửa M1 trước khi gộp
toàn bộ phần máy chủ.** Đây là kết luận từ source, chưa có test tái hiện M1 mới.
M1 trong báo cáo này là lỗi stop/detach, khác lỗi speech_start trước byte đầu đã
được sửa ở dc3a237 và kiểm tại báo cáo T5.93 trước đó.

## M1 — Dừng phiên/mất kết nối bỏ sót preview đang chờ hoặc đang phát

- `server/app/session.py:513`–517: `stop_session()` tắt nghe rồi gửi
  `session_stop` cho brain, không hủy stream preview của voice.
- `server/app/session.py:601`–609: `detach()` bỏ kết nối, tắt nghe rồi gọi
  `brain.on_disconnect()`, cũng không hủy preview.
- `server/brain/session.py:563`–565: `_cancel()` trả về nếu `draft is None`.
  Preview được tạo riêng ở `server/voice/session.py:146`–170, không có draft
  của brain để đường hủy này tìm thấy.
- `server/voice/session.py:122`–130: `set_listening(False)` chỉ bỏ phần nhận
  giọng/VAD; không hủy stream.
- `server/app/session.py:331`–338: `_send_audio()` chỉ kiểm có kết nối, không
  kiểm `active`. Vì vậy sau Dừng phiên, preview vẫn có đường gửi PCM. Khi mất
  kết nối, PCM bị bỏ; nếu nối lại sớm, phần còn lại có thể tới kết nối mới.

Đề nghị app/voice có đường hủy preview rõ ràng trong stop/detach, với lý do
`session_stop`/`disconnect`. Không sửa hoặc đóng drain LLM. Khi owner sửa, cần
test Event cho cả lúc chờ byte đầu và lúc đang phát: sau stop không còn PCM;
detach rồi resume không phát tiếp mẫu cũ. Đường interrupt trực tiếp đã có hủy
voice, nhưng không chứng minh hai đường vòng đời này đúng.

## L1 — State của FakeVoice chưa mang cờ preview

`server/app/fakes.py:305` và `:315` gọi `set_state()`; hàm tại `:209`–211 phát
tin state không có `preview:true`. Voice thật đã gắn cờ tại
`server/voice/session.py:259`–261, đúng contract voice mục 17. Do đó mẫu giả có
thể bị trang coi như một lượt trả lời, và smoke không đại diện đúng state thật.

Đề nghị gắn cờ cho state preview fake, ghim test state của lượt thường không
mang cờ. `_huy_mau()` ở `server/app/fakes.py:354`–361 đã bổ sung hủy task khi
interrupt/close, khắc phục điểm thấp được báo ở review 7a337b8 trước đó; vấn đề
còn lại ở đây là state, không phải thiếu task cancel.

## Các đường không thấy hồi quy khác

| Đường | Vị trí tại ứng viên | Kết luận source |
|---|---|---|
| Welcome | `server/app/__main__.py:79`, `:95`; `server/app/ws.py:365` | Chỉ thêm end_of_turn_ms từ cùng khóa cấu hình voice; giữ cách gộp features và barge_in theo phiên. |
| Controls | `server/app/ws.py:367`; `server/app/session.py` | Payload và đường cập nhật controls không bị đổi. Lỗi stop/detach được tách riêng ở M1. |
| Cost và ledger | `server/voice/session.py:152`–162; không có diff server/brain | Preview bỏ emit tiền/speech_done, không đưa sổ ngân sách phiên vào SpeechStream preview. Không thấy thay đổi tính tiền. |
| Turn log | `server/app/session.py:321`–329; `server/app/turn_log.py:23` | Giữ lọc assistant_done/cost; preview không tạo các tin đó. Không có diff turn_log. |
| History | `server/app/session.py:678`–703 | Preview không tạo draft/nội dung trong brain; chỉ trả tts_preview_result và điều khiển/audio. |
| Phong bì preview | `server/app/ws.py:505`; `server/app/session.py:682`–702 | Cùng blob với 6686b5e đã review: request_id fullmatch, câu mẫu cố định, mã lỗi trả theo request_id. Rate ở bridge, không dựa vào khóa nút phía trang. |
| Binary | `web/protocol.js` | Không thay đổi trong diff được giao. |

Đã đọc cả thay đổi contract và test trong 10 file. Không lấy kết quả test CPU
cũ của 6686b5e/dc3a237 làm PASS cho toàn bộ b134227. Báo cáo đã gửi trực tiếp
la-lead và la-frontend lúc 17:53:54. Chờ M3 cùng bản sửa M1 để review tiếp;
không tự sửa app/voice hoặc gộp ứng viên.

## Kiểm lại M1 stop/detach — bản sửa 23556fb, theo la-lead 17:57

**ĐẠT 4/4 ca Event.** Bản kiểm là checkout riêng tại b134227, áp
`23556fb36ba29715a81cd7bd68530cb1a403097c` bằng cherry-pick --no-commit để ghép
voice đã sửa với app đang review. Không sửa cây la-ui hay main. Bản sửa gắn
`cancel_preview()` vào `set_listening(False)`, chặn PCM đồng bộ trước khi task
cancel chạy; vì vậy stop/detach hiện tại của app tới được stream preview.

Script `reviews/t593_lifecycle_recheck.py` dùng AppSession, RuntimeFactory,
BrainSession, VoiceBridge và SpeechStream thật; SQLite trong thư mục tạm của
dự án, VAD không nạp model, provider và synth giả. Chặn socket.socket. Event
giữ byte đầu/phần còn lại; không dùng sleep để chọn lúc stop/detach. Khi kiểm
resume sớm, thả byte và attach kết nối mới ngay sau detach, trước khi đợi
stream.done().

| Thao tác | PCM trước → sau | PCM tới kết nối mới | Kết quả |
|---|---:|---:|---|
| Stop trước byte đầu | 0 → 0 | 0 | user_stop, synth đóng |
| Stop đang phát | 1 → 1 | 0 | user_stop, synth đóng |
| Detach/resume trước byte đầu | 0 → 0 | 0 | user_stop, synth đóng |
| Detach/resume đang phát | 1 → 1 | 0 | user_stop, synth đóng |

Mỗi ca có một tts_stop mang preview:true; không có cost/assistant_done/user_text
và bảng requests của ledger vẫn rỗng. Có một cảnh báo LLM_DRAIN_SUMMARY unavailable
trong harness; không có LLM được gửi, và test này không kiểm chức năng tổng kết
drain. Không chạy bộ test lớn, model, worker, API, GPU, TCP/server hoặc browser.
Kết quả này chỉ đóng M1 ở bản ghép trên; L1 FakeVoice state và M3 chưa được
nghiệm thu bằng nó. Tác động đã biết: Tạm dừng nghe cũng hủy preview vì dùng
cùng set_listening(False); câu trả lời thường không bị đổi trong diff này.

Tái lập trên checkout b134227 +23556fb (chưa mở socket):

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=<checkout-ghép> \
/home/duckcy/work/live-assistant/.venv/bin/python \
  server/brain/reviews/t593_lifecycle_recheck.py
```

## M3 — 27345d1, kiểm lại ngày 23/10 lúc 18:07

**ĐẠT phần production; còn một điểm THẤP ở fake.** Checkout kiểm độc lập ghim
`27345d1c05707348c1570956c664caac9e0526d9`, không sửa cây la-ui hoặc main.
Phạm vi là M1 (voice 23556fb và lớp chặn `_send_audio`), state preview fake,
và hai điểm thấp T5.93 app. Không nghiệm thu giao diện bằng browser.

Bằng chứng CPU trên đúng hash M3:

- `server/app/tests/test_tts_preview.py`: **5 passed, 4,13 s**.
- `reviews/t593_lifecycle_recheck.py`: **4/4 ca Event đạt**. Stop trước byte
  0→0 PCM; stop đang phát 1→1; detach/resume trước byte 0→0; detach/resume
  đang phát 1→1. Kết nối mới nhận 0 PCM mẫu cũ; reason=user_stop, synth đóng,
  ledger requests=0. Harness như mục trước, dùng thành phần thật với synth/VAD
  giả và chặn socket; cảnh báo tổng kết drain của harness không thuộc phép kiểm.
- Kiểm riêng `_send_audio` (`server/app/session.py:335`): mẫu đúng kết nối đang
  active được gửi; mẫu sau stop và mẫu sang kết nối mới đều bị bỏ (bộ đếm=2);
  audio lượt thường có turn khác vẫn được gửi. Dùng fake connection và chặn socket.

M1 đã đóng cả ở voice lẫn lớp phòng thủ app. Hai điểm thấp T5.93 ban đầu cũng
được xử lý: task mẫu giả bị hủy, trang xóa nhãn nghe thử khi stop/idle và không
xóa sớm chỉ vì nhận tts_end. Phần nhãn trang là kết luận đọc source, không phải
kết quả nghe hoặc smoke. Welcome, controls, cost và turn log không thấy hồi quy
trong phần diff máy chủ M3 so b134227.

**THẤP còn lại — state fake khi interrupt.**
`server/app/fakes.py:351`–352 hủy mẫu rồi gọi `set_state("idle")` thiếu turn và
preview. Ca normal-complete đã có cờ, nhưng ca interrupt vẫn phát chuỗi sau
(đã tái hiện bằng FakeVoice, Event đợi audio đầu và socket bị chặn):

```text
state speaking, turn=1, preview=true
tts_stop, turn=1, reason=user_stop, preview=true
state idle, turn=null                  # thiếu preview
```

Trang xóa luotMau khi nhận tts_stop (`web/app.js:1396`–1397); tin idle tiếp theo
không còn khớp nhánh preview (`:1234`) nên chạm trạng thái xử lý lượt thường.
Đề nghị owner dùng `set_state("idle", self._preview_turn, preview=True)` và
thêm test interrupt. Đây là độ đúng của fake/smoke, không chặn production M3.
Đã báo la-lead/la-frontend trước khi chốt báo cáo.

Không gọi API, không đọc key, không GPU/model/worker, không mở cổng hoặc Firefox.
Không dùng số test/smoke do frontend báo làm bằng chứng tự chạy của review này.
