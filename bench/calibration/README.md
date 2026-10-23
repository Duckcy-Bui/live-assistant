# Đo device_roundtrip_ms theo L-14b / L-21

Chạy từ gốc worktree, chỉ localhost:

```bash
python3 -m http.server 8776 --bind 127.0.0.1 --directory bench/calibration
```

Mở `http://127.0.0.1:8776/` (tránh cổng8774 của smoke-ws). Trang chỉ xin micro và phát **5 click dài40ms
sau khi người dùng tự bấm nút đo thật**. Năm cửa sổ thu nối tiếp, khoảng11giây cộng thời gian phân tích;
không dùng lại cửa sổ có click tiếp theo để tránh khớp nhầm click. Nút tín hiệu giả không mở AudioContext,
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

T5.82 bản sửa theo review la-voice/lead14:36: click40ms giữ nguyên biên độ tín hiệu0,18, không tự tăng
loa/micro. Tiêu chí nhận là **PSR≥8 và correlation≥0,15**: chọn đỉnh trị tuyệt đối của tương quan thô lớn nhất
trong các vị trí có tương quan chuẩn hoá≥0,15, chia RMS tương quan thô ngoài vùng ±độ dài click quanh đỉnh.
Không dùng ngưỡng0,65 cũ; sàn0,15 giúp từ chối tiếng gõ sai dạng dù PSRcao. PSR và
background_rms/background_count được ghi từng mẫu. Cửa sổ năng lượng<1e-8 không tham gia RMS nền;
không coi chúng là ô nền0. Thiếu vùng nền hoặc RMS≤đỉnh×1e-6 trả unavailable/no_noise_floor, PSRnull;
không dùng EPSILON để tạo PSR khổng lồ từ im lặng số.
Click dài hơn không tự cải thiện tỷ số tương quan chuẩn hoá vì nhiễu trong cửa sổ cũng tăng theo.
Mỗi lần bấm đo5click trên cùng AudioContext; lề phát+.5s, cửa sổ thu bắt đầu trước click.2s nên còn.3s
để worklet nhận lệnh arm. Cần ít nhất3click hợp lệ mới báo `device_roundtrip_ms` là trung vị. JSON giữ từng click và số
`n_requested/n_detected`, `spread_ms=max−min`, `stddev_ms` (độ lệch chuẩn tổng thể),
`median_absolute_deviation_ms` (trung vị độ lệch tuyệt đối). Hàm tổng hợp hỗ trợ3–5click, trang hiện dùng5.
Không đủ3lần rõ thì số tổng hợpnull; không gán lần lỗi0ms hoặc che độ lệch bằng một mẫu đẹp.
Khi weak_match, trang nhắc **“tăng loa một nấc rồi đo lại”**; chỉ người dùng tự chỉnh nếu thấy phù hợp.
Sau khi chỉnh mức loa/thiết bị/processing phải đo lại và ghi điều kiện mới, không trộn các lần bấm thành
một calibration. Công cụ không tự ghi đạt độ ổn định từ stddev/spread; người kiểm đối chiếu điều kiện thật.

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

Test DSP dùng `scene/psr` từ `server/voice/spike/click_sim.mjs` (la-voice,main91a9a9d): click nhỏ0,02,
nhiễu−50/−45dBFS, vangRT60.4s đều120ms±0,1;5seed chỉ nhiễu không báo click. Có đối chiếu công thứcPSR
độc lập và5click/2weak/3good; thêm16/44,1/48kHz, im lặng, timeline sai, đảo pha, mẫu40ms, thiếu/NaN.
Các ca bất lợi `adverseCases` (mainc4e5f33): click nhỏ+gõ.05/.1/.3/.6 vẫn120ms; gõfull-scale1 có thểnull
nếu PSR<8 (lead14:52), không hạ ngưỡng hoặc đổi nền để ép ra số; chỉgõ/nềnimlặngsốphảinull.
Đây
chưa chứng minh AudioWorklet/micro/loa thật. Lần chuẩn bị T4.4: Browser tích hợp
không có backend `iab`, nên chưa kiểm chứng trang trong browser hoặc đo thiết bị.
