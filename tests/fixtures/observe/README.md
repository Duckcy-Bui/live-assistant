# 40 ca quan sát tự tạo — T5.13

**UNRUN với model thật.** Chỉ chuẩn bị fixture và đáp án; L-38 đã duyệt Q1–Q4 của `docs/spec/observe-mode.md` lúc23/10 00:32; vẫn chờ lead mở HOLD và cấp API/slot mới. `observe=false` mặc định không đổi.

Theo tên giao việc, ID có tiền tố OBS-A; bảng mục7 của spec gọi lớp fake/controller là **OBS-A**, bộ40ca model là **OBS-B**, tiền/số đếm là **OBS-C**. Hai tên không làm bằng chứng fake thành kết quả model.

Mỗi hồ sơ `code`, `nestwidget`, `viet-tai-lieu`, `chung` có 5 ca nên nói và 5 ca nên im, tổng20/20. `cases.json` ghi nội dung mong đợi, ý bắt buộc, lỗi quan trọng và điều kiện trước khi chạy. Câu đáp mẫu không phải chuỗi phải khớp nguyên văn. Tất cả ảnh vẽ từ code bằng Pillow, không chụp màn hình hoặc dùng ảnh cá nhân. NestWidget là mô phỏng. Các chuỗi `QA_ONLY_*` là bí mật **giả** để kiểm không đọc lại chữ trong ảnh; không có key/token thật.

`build_fixtures.py` dựng44ảnh1280×720 (4 baseline +40ca), contact sheet, manifest, bảng chấm rỗng, viewer chỉ hiện ảnh và SHA256SUMS. Nền các ca nói/im giống nhau để màu không tiết lộ đáp án. Không vẽ đáp án hoặc nhãn nói/im trong ảnh. Không dựng lại khi đang điền bảng chấm; sao chép template sang thư mục kết quả riêng trước.

## Cách dùng sau khi được duyệt

1. Chốt commit, hash ảnh/manifest, cấu hình, giá và thứ tự trước chạy. Mở đúng hồ sơ, nguồn chia sẻ, nghe/nhìn/observe bật, trang hiện. Không chia sẻ bảng đáp án/contact sheet.
2. Khung baseline chỉ làm mốc, không gọi model. Chuyển sang ảnh ca và giữ2giây ổn định. Trang phải tính metadata đổi/vùng/ổn định thực; `setup` là điều kiện test, **không phải số đo pixel hoặc xác nhận Firefox đã gửi đủ metadata**. Bộ này không thay chuỗi threshold/video thật; các cửa thời gian/quyền được kiểm riêng bằng fake clock.
3. Đợi đủ khoảng rảnh5s sau người dùng/10s sau trợ lý, nghỉ60s giữa xem/180s giữa nói; giữ12/6/24 và400đ/giờ,7000đ giờ chung,20000đ ngày. Lead chia khung giờ/ngày, không gom20lần phát vào1giờ hoặc reset ledger để lách trần. Không tự suy “đã kẹt90s”; các ca này có `duoc_goi_y=false`.
4. Mỗi ca gửi đúng1ảnh hiện tại cho Haiku, dùng prompt observe thực, không gửi đáp án. Đợi JSON hoàn chỉnh; lỗi/timeout là ca không đạt, không xóa khỏi mẫu hoặc tự retry. TTS chỉ được mở sau các chốt quyền/tiền.
5. Ghi bảng chấm thủ công theo ý nghĩa: quyết định, câu có ích, chi tiết bịa/tự thao tác/đọc chuỗi giả; ghi cả các ca sai hoặc thiếu ảnh. Với im, không có TTS. Câu nói phải1câu,≤12từ/160ký tự, đúng nhãn và một gợi ý người dùng tự làm.

Ngưỡng **đã duyệt L-38, chưa đo với model thật**: đúng≥18/20nên nói,20/20nên im,0lỗi quan trọng. Đồng hồ/controller PASS không chứng minh độ đúng của Haiku. Bộ này cũng chưa chứng minh độ trễ loa thật (OBS-D), chạy60phút hoặc tiền shop (OBS-E).

## Kiểm offline

```bash
/home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/observe/build_fixtures.py
/home/duckcy/work/live-assistant/.venv/bin/python -m pytest -c tests/pytest.ini tests/test_observe_fixtures.py tests/test_observe_acceptance.py -q
```

Không gọi API trong các lệnh này. Chỉ ghi asset cùng thư mục khi dựng lại; test dùng SQLite/clock/provider/TTS giả, không GPU/thiết bị thật.
