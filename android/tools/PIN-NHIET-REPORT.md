# Báo cáo pin/nhiệt trên PC — T6.2c

`pin_nhiet_report.py` chỉ đọc các bản sao JSONL đã được lead lấy về PC theo [PIN-NHIET.md](PIN-NHIET.md). Không tự adb/run-as, mở máy chủ, lấy thêm dữ liệu máy hoặc sửa/xóa log. Mỗi file là một chuỗi riêng; không ghép thời gian giữa file/run/boot khác nhau.

```sh
python3 android/tools/pin_nhiet_report.py /duong-dan/pc/pin-nhiet/*.jsonl \
  --output /duong-dan/thu-muc-rieng/bao-cao-moi.json
```

Thư mục chứa bản kéo/báo cáo nên là 0700. `--output` tạo file mới 0600, không ghi đè; bỏ tùy chọn này để in JSON ra stdout. Input không bị chmod/ghi lại. Chỉ nhận file thường tối đa 1 MiB, không đi qua symlink/FIFO/thư mục; path có `..` bị từ chối. Không đọc filename/mtime để tính thời gian. Thứ tự `input_index` theo argv sau khi shell mở rộng glob; SHA256 ghim đúng bytes mỗi file đã đọc, không ghi path hoặc nội dung lỗi vào report.

## Định dạng nguồn

Legacy chỉ có bốn khóa `level`, `temperature`, `plugged`, `thermal_status`. Schema mới theo frontend **11820f87** có đúng bảy khóa:

```json
{"schema_version":2,"elapsed_ms":60000,"wall_ms":1800000060000,"level":79,"temperature":312,"plugged":0,"thermal_status":1}
```

`level` là % pin nguyên 0–100, `temperature` nguyên đơn vị 0,1°C, plugged=0 là không cắm nguồn, thermal_status=0–6. Sensor thiếu giữ null. Clock v2 là int64 không âm, không null; sai kiểu/giới hạn giữ null kèm mã lỗi. Bool không được nhận thành số. Schema/khóa trùng/lạ, JSON/UTF-8 hỏng không được lặng lẽ bỏ dòng rồi nối hai mẫu bên cạnh.

Report có `schema_version:1` riêng cho định dạng **báo cáo**, không phải schema của nguồn.

## Cách tính và phần chưa biết

- `observed_duration_s`: chênh `elapsed_ms` mẫu cuối và đầu trong cùng file; không cộng thêm một nhịp ở cuối, không coi đây là toàn thời gian phiên/owner active. Cần ít nhất hai mẫu có clock hợp lệ, không dòng hỏng/mốc thiếu/lùi/trùng/gap. Legacy trả **null** cho duration, hao pin/giờ và gaps/gap_count; không nhân số dòng với 60 giây.
- Nhịp app là 60s. Mặc định chênh elapsed **>90000ms** được đánh dấu `elapsed_jump`; `--max-gap-ms N` (N≥60000) đổi riêng ngưỡng phân tích và luôn được ghi trong report. Đây là cutoff bảo thủ 90s, không phải khẳng định clock hỏng hay biết số mẫu mất. `gaps` giữ vị trí dòng và delta đo được; không tính số mẫu mất hoặc nối/bù qua chỗ đứt. Có lùi/trùng/nhảy thì duration và tốc độ hao pin của file **null**. Không sắp lại dòng.
- `wall_ms_first/last` chỉ hiển thị mốc nguồn; `wall_clock_backwards` ghi các lần wall lùi. Không dùng wall để sửa elapsed hoặc tính thời lượng/hao pin. Wall lùi nhưng elapsed ổn không làm đổi kết quả tính theo elapsed.
- `battery.drop_pp_per_hour` = `(level_đầu − level_cuối) × 3600000 / elapsed_delta_ms`, làm tròn 6 chữ số thập phân. Đây là **điểm phần trăm pin/giờ**, không phải % tương đối so với mức đầu: 80→77 trong 30 phút =6 điểm/giờ. Chỉ tính khi toàn chuỗi thời gian dùng được, mọi level có số, mọi plugged **đều0**, không có level tăng giữa chừng. Cắm nguồn/không rõ nguồn, thiếu level hoặc thời gian: null cùng lý do. Level không đổi được báo0 mức giảm quan sát được, không suy công suất/điện năng bằng0.
- `temperature_c.min/max/p90` chỉ dùng giá trị nhiệt đã ghi/10, không điền null. P90 theo **nearest rank** `ceil(0,9×N)`, không nội suy và không tính trọng số thời gian. Báo số mẫu có nhiệt/null; không có mẫu thì min/max/p90=null. Nhiệt vẫn có thể thống kê dù thời gian/file không đầy đủ, không gọi đó là nhiệt của đủ30 phút.
- `thermal_status` gồm đầu/cuối/max và số mẫu từng mã0–6, số null. Không nội suy thời gian ở từng trạng thái hay thay trạng thái thiếu bằng0.

Dòng lỗi vẫn chiếm vị trí trong chuỗi, được đánh dấu bằng mã/dòng; không in chữ lỗi hoặc key lạ. Mẫu hợp lệ còn lại vẫn đóng góp thống kê nhiệt/thermal. Sensor sai kiểu được giữ null và có `invalid_field`; mẫu hỏng hoàn toàn được đếm riêng `invalid_rows`. File rỗng hoặc chỉ một mẫu không được biến thành thời lượng0.

Exit **0**: đọc được, không lỗi định dạng/elapsed (legacy thiếu timestamp đúng thiết kế vẫn0). Exit **2**: input không đọc được/không an toàn, dòng/field sai, elapsed có vấn đề hoặc không tạo được output. Luôn xem các giá trị null/lý do; exit0 không có nghĩa đủ30 phút hoặc đạt pin/nhiệt.

## Kiểm offline

```sh
CUDA_VISIBLE_DEVICES= python3 -m pytest -q -p no:cacheprovider \
  android/tools/tests/test_pin_nhiet_report.py
```

Fixture tự tạo, gồm legacy, v2, null, sạc/nguồn không rõ, pin tăng, thiếu mẫu, elapsed lùi/trùng/nhảy, wall lùi, int64 lớn, file hỏng/UTF-8/JSON trùng/NaN, FIFO/link và output không ghi đè. Không dữ liệu owner, thiết bị hoặc lời hội thoại. Kết quả CPU không thay buổi đo pin/nhiệt trên A06.
