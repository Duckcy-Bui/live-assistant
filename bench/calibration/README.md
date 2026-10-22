# Đo device_roundtrip_ms theo L-14b / L-21

Chạy từ gốc worktree, chỉ localhost:

```bash
python3 -m http.server 8774 --bind 127.0.0.1 --directory bench/calibration
```

Mở `http://127.0.0.1:8774/`. Trang chỉ xin micro và phát **một click ngắn sau
khi người dùng tự bấm nút đo thật**. Nút tín hiệu giả không mở AudioContext,
micro hoặc loa; kết quả mock 100 ms không phải số đo thiết bị.

Không đổi deviceId/setSinkId/gain hệ thống. Người dùng chọn đúng thiết bị đang
dùng từ trước, đặt loa mức dễ chịu và giữ vị trí micro. Mỗi lần đổi cặp thiết bị
hoặc processing phải đo lại, không tái dùng calibration cũ. Dữ liệu micro chỉ
nằm trong RAM cho cửa sổ đo ngắn; không lưu WAV, không gửi upstream, không thu
transcript. Track được stop và AudioContext được close sau mỗi lần đo/lỗi.

Được la-voice đối chiếu về cách đo: `AudioBufferSourceNode.start(when)` và
`AudioWorklet.currentFrame` cùng một AudioContext. Matched filter tìm tín hiệu
click ở frame thu, tính `(captured_frame - when*sampleRate)/sampleRate`. Không
dùng hai tiến trình pw-play/pw-record có đồng hồ khởi động khác nhau.

Yêu cầu echoCancellation/noiseSuppression/autoGainControl=false để AEC không
triệt click. Báo cả cấu hình yêu cầu và cấu hình browser thực sự trả về. Không
coi phép đo AEC-off là cùng điều kiện với phiên AEC-on: có thể thêm trễ xử lý ở
đường thu. `conditions_match_session` mặc định null; QA/voice đối chiếu trước
khi cho phép dùng kết quả làm kiểm tra độ trễ đo thực. Các tiếng vọng/reflection
hoặc tín hiệu không giống template có thể làm lệch peak; xem correlation và
đối chiếu capture khi cần, không tự ghi đạt. Không nghe thấy/khớp yếu giữ null.

JSON giữ riêng `device_roundtrip_ms` (alias `roundtrip_ms`),
`output_latency_ms=null`, `input_latency_ms=null`. Browser outputLatency và
baseLatency là các trường estimated riêng; **baseLatency không phải inputLatency**.
Firefox chưa có số input tin cậy thì không tự điền số 0. Nếu không đo được
roundtrip và thiếu input/output pair, bench giữ unavailable theo L-14b.

Không tải file xuống ngoài dự án. JSON không chứa waveform; người kiểm thử tự
chép số đo vào file calibration của run QA trong dự án. Đo click không bao gồm
quyền gọi API. Ngưỡng nghiệm thu vẫn do test tích hợp/owner quyết định, không
đánh dấu đạt tự động ở trang này.

```bash
node --test bench/calibration/dsp.test.mjs
```

Test DSP kiểm mẫu giả ở 16/44,1/48 kHz, im lặng, timeline sai và đảo pha. Đây
chưa chứng minh AudioWorklet/micro/loa thật. Lần chuẩn bị T4.4: Browser tích hợp
không có backend `iab`, nên chưa kiểm chứng trang trong browser hoặc đo thiết bị.
