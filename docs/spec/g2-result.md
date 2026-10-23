# Báo cáo kết quả nghiệm thu G2

**Đã điền WER đo lại theo la-lead 13:49 ngày 23/10/2026; hỏi đáp và các phần khác vẫn `UNRUN`.** Khung T5.64 đã rà parser schema 2 tại d645b28. Chỉ điền khi có bằng chứng đúng buổi, không sao chép điểm tự test hoặc số của đợt WER cũ làm kết quả mới. Khi đã thử mà thiếu dữ liệu, ghi **chưa đủ bằng chứng**, kèm lý do; không điền 0 thay số thiếu. Người chấm ghi đạt/không đạt riêng với trạng thái đã chạy.

Theo [kịch bản G2](g2-owner-session.md), [tiêu chí nghiệm thu](acceptance.md) và [quy tắc đo lại WER](g2-wer-remeasure.md). Đây là báo cáo G2, không tự chốt GĐ3–4.

## 1. Buổi đo và nguồn bằng chứng

| Thông tin cần ghi | Giá trị | Nguồn |
|---|---|---|
| Ngày, giờ bắt đầu/kết thúc, người phụ trách | UNRUN | Ghi nhận buổi đo; giờ máy chủ |
| Commit app, cấu hình đã áp dụng, hash bộ câu/ảnh | Phần WER: **7f83344**, mức thu **50%** theo lead; hash bộ câu/ảnh và bản phần hỏi đáp chưa bổ sung | Git/config thực tế; bản WER do lead ghi nhận 13:49. Không suy bản phần hỏi đáp từ bản đo WER |
| GO, khoảng chạy độc quyền, trần tiền còn lại | UNRUN | La-lead cấp cho đúng buổi; không ghi key |
| Hồ sơ, model thường/nghĩ kỹ, giới hạn đầu ra | UNRUN | Cấu hình đã áp dụng + model trong log từng lượt; không chỉ lấy ô chưa lưu |
| Giọng chính/dự phòng thực sự phát, lần chuyển giọng | UNRUN | Trace engine và nghe thực tế; không suy từ chuỗi cấu hình |
| Thiết bị thu/phát, ô tai nghe, mức thu trước đọc | WER: **50%**; thiết bị/ô tai nghe và phần hỏi đáp chưa bổ sung | Lead 13:49 xác nhận mức thu; chưa trích thêm metadata thiết bị |
| Khoảng giờ và các `session_id` thuộc buổi | UNRUN | Log T5.50 + ghi nhận QA; không lẫn phiên giả/cũ |
| Tệp WER mới trong `data/wer/`, SHA-256 | `data/wer/20261023-134047-owner.json`; SHA-256 chưa bổ sung | Tệp cục bộ do lead chỉ định 13:49; không commit hoặc chép lời nhận dạng |
| Tệp `data/logs/turns-<ngày>.jsonl`, SHA-256 | UNRUN | Log T5.50 đúng ngày/phiên; lấy đủ nếu qua ngày |
| Mapping mã thẻ ↔ phiên/lượt, bản parser, JSON đầu ra | UNRUN | `bench/owner_turns.py`, mapping QA đã xác nhận, `source_sha256` |
| Tệp hiệu chỉnh click, SHA-256 và điều kiện khớp phiên | UNRUN | `bench/calibration/README.md`; JSON đo thật, không dùng mẫu giả |
| `usage-before.json`, `usage-after.json`, `cost-diff.json`, SHA-256 | UNRUN | Chụp đúng cửa sổ tiền; `shop_usage --diff` so hai tệp cục bộ |
| Biên bản quan sát/giới hạn chứng cứ còn thiếu | WER: test của la-frontend chạy chồng khoảng **13:42–13:46**; các phần khác `UNRUN` | Lead 13:49; `status/lead-checks.md` ghi 13:46/13:48; chi tiết tại mục 2 |

**Quyền riêng tư:** báo cáo chỉ giữ mã câu/lượt, số tổng, đường dẫn/hash và mô tả lỗi cần thiết. Không chép lời máy nghe được, nội dung công việc riêng, ảnh cá nhân, âm thanh hoặc key vào repo. Không chạy API/thiết bị từ việc điền khung này; lần chạy cần GO riêng.

## 2. WER giọng thật đo lại

Lượt chính phải đọc đủ bộ **30 câu cũ**, kiểm mức thu **50% trước câu đầu**, hotwords tắt và chốt gợi ý trước khi đọc. Không đưa câu chuẩn vào `initial_prompt`. Thử hotwords là đợt riêng có nhãn, không trộn câu tốt. Số dưới đây lấy từ **tệp WER mới**, không sửa tệp cũ.

**Kết quả theo la-lead 13:49:** đọc lại bộ 30 câu ở mức thu 50%, nguồn `data/wer/20261023-134047-owner.json`, bản chạy **7f83344**. Chỉ dùng số tổng/hồ sơ và danh sách từ kỹ thuật do lead cung cấp; không chép lời máy nghe được. Những metadata chưa được bàn giao vẫn ghi rõ chưa bổ sung, không đoán từ cấu hình mặc định.

| Chỉ số | Kết quả | Nguồn/cách tính |
|---|---|---|
| Số câu có kết quả / thiếu / bỏ qua | **Bộ 30 câu**, tổng **379 từ chuẩn**; chưa trích riêng các cờ thiếu/bỏ qua | Bộ đo lại theo lead 13:49; không tự thêm số 0 cho cờ chưa trích |
| `capture_volume`, phần trăm đã xác nhận và thời điểm kiểm | **50%**; chưa bổ sung chuỗi metadata và thời điểm kiểm riêng | Lead xác nhận mức thu của lần mới; không suy thiết bị Firefox từ micro mặc định |
| Thiết bị, phiên bản STT, hotwords và hash gợi ý | Chưa bổ sung metadata của lần đo mới | Chưa tự điền từ cấu hình hoặc lần đo cũ |
| Tổng từ chuẩn; số thay sai / bỏ sót / thêm sai | **379 từ; 22 thay + 3 bỏ + 11 thêm = 36 lỗi** | Số tổng tệp WER mới do lead cung cấp; `summary.overall` |
| WER chính thức (%) | **9,5%** (**36/379**) | Tổng lỗi/tổng từ, không trung bình WER các câu; không dùng điểm đã lọc |
| WER theo hồ sơ; lỗi từ kỹ thuật | Bảng hồ sơ và danh sách từ ngay dưới | Lead 13:49, cùng lần đo mới |
| Tổng lần đọc lại, số câu đọc lại; lý do bằng tay/STT tự loại | **0 lần đọc lại; 0 câu đọc lại** | Lead 13:49 xác nhận, không tính lần đọc đầu thành đọc lại |
| Mã câu vẫn bị loại sau lần cuối / câu thiếu | **0 câu bị STT loại**; danh sách/cờ câu thiếu chưa trích riêng | Lead 13:49; không chép lời nhận dạng |
| `overall_as_app`: số câu/từ, WER và mã bị loại | Chưa trích chỉ số chẩn đoán; **không dùng để chốt** | Điểm chính thức là `summary.overall`, không thay bằng chỉ số đã lọc |
| Kết quả WER đủ mẫu và ≤10% | **ĐẠT theo la-lead 13:49: 9,5% ≤10%** | Chỉ chốt phần nghe của G2-04, không chốt phần hướng dẫn/giới hạn hoặc toàn G2 |

| Hồ sơ | WER đo lại |
|---|---|
| Code | **9,0%** |
| NestWidget | **15,7%** |
| Viết tài liệu | **9,0%** |
| Chung | **3,4%** |

Từ kỹ thuật **còn sai**: `branch`, `heading`, `nestwidget`; **sai mới** so với lần đầu: `docx`, `traceback`; **hết sai** ở lần này: `commit`, `git`, `micro`. Chỉ ghi từ chuẩn cần theo dõi, không chép cách máy nghe sai. WER chung đạt nhưng hồ sơ NestWidget vẫn **15,7%**; giữ hạn chế này, không gọi mọi hồ sơ đều dưới 10%.

**Sai lệch điều kiện thử:** test CPU của la-frontend chạy chồng khoảng **13:42–13:46** trong thời gian đọc WER, theo lead 13:49 và các dòng 13:46/13:48 trong `status/lead-checks.md`. Giữ nguyên điểm mới **9,5%** và kết luận WER đạt của lead; chưa có đo đối chứng để quy mức ảnh hưởng của việc chạy chồng, không tự cộng/trừ lỗi hoặc suy tốc độ không bị ảnh hưởng. Từ 13:46 buổi G2 giữ máy yên cả CPU; lần cập nhật này chỉ đọc/viết tài liệu, không chạy lại WER, parser, test hoặc bộ đo.

Giữ mốc lần đầu **16,09%** trong tài liệu lịch sử; điểm chẩn đoán cũ **9,6%** không phải kết quả đo lại này. Không ghép câu của hai đợt để tạo điểm mới.

Chỉ đọc lại bằng tay vì đọc vấp/khác câu/ồn hoặc bị ngắt đã báo đúng lúc. Công cụ tự mời tối đa hai lần khi STT loại; giữ mọi lần hỏng/lý do, hết lượt vẫn giữ kết quả cuối trong điểm chính thức. Không đọc lại vì không thích kết quả, không bỏ câu sai để giảm WER. Đợt thiếu mẫu không được ghi đạt.

## 3. Phiên hỏi đáp và độ trễ

### Cách lấy số và chấm từng lượt

- **Nguồn P:** JSON do `bench/owner_turns.py` đọc log T5.50, lọc đúng các phiên mới được lead xác nhận. QA gắn `owner_id` với `session_id`/`turn`, `confirmed=true`; không ghép tự động theo thứ tự. Đối chiếu `source_sha256`, `source_lines`, `diagnostics`, `unmapped_turns`, giữ mốc cập nhật muộn và dòng `cost.last` cuối, không cộng mọi dòng cost.
- **Nguồn Đ:** `tests/fixtures/g2/owner-turns.csv`, các cột `expected`, `image`, `previous_image`, `setup`, `real_cursor_required`, cùng ghi nhận lời thật đã nghe/hiển thị trong buổi. Parser không có chữ hội thoại và không tự chấm đúng/sai. Ghi thiếu ý nào hoặc chi tiết bịa nào; đáp án không được sửa theo model.
- **Nguồn T:** P + mapping/hiệu chỉnh thiết bị/ping. Giữ các mốc `speech_end_ms`, `turn_final_ms`, `llm_first_text_ms`, `tts_first_byte_ms`, `playback_start_ms` trong tệp kèm. Mốc phát là câu trả lời có ích, không phải câu đệm hay byte TTS đầu. `speech_end_ms` là khung có giọng cuối; không dùng lúc VAD chốt.

**Tên cột và trường của parser schema 2** (`bench/owner_turns.py` tại **d645b28**). Các đường dẫn dưới đây là chỗ lấy số, không phải kết quả đã đo:

| Cột/nội dung trong báo cáo | Trường JSON đầu ra P |
|---|---|
| Mã thẻ; phiên/lượt | `rows[].owner_id`; `rows[].session_id`, `rows[].turn` |
| Trạng thái có log, model | `rows[].status`, `rows[].assistant_done` nếu có; `rows[].model`. `OBSERVED` chỉ nói đã có assistant_done, không có nghĩa đáp án đúng hoặc loa phát đủ |
| L-21 (ms) | `rows[].perceived_latency_ms` (cùng số với `rows[].latency.perceived_latency_ms`) |
| Số từ hết lời (ms) | `rows[].latency_from_speech_end_ms` (cùng số trong `rows[].latency`) |
| Nhãn measured/estimated; đủ điều kiện đo thật | `rows[].latency.measurement`; `rows[].latency.eligible_for_measured_check`, `rows[].latency.reasons`/`missing_milestones` |
| Hiệu chỉnh/đồng hồ | `rows[].device_roundtrip_ms`, `input_latency_ms`, `output_latency_ms`, `device_id`, `clock_sync_uncertainty_ms`, `device_calibration`, `calibration_issue` — cùng ở mức hàng |
| Tiền từng lượt | `rows[].llm_vnd`, `tts_vnd`, `discarded_vnd`, `total_vnd`; `estimated`/`unknown` là cờ của hàng, không phải số tiền unknown |
| Nguồn, phiên đã lọc, dòng lỗi/chưa ghép | `source_sha256`, `allowed_session_ids`, `filtered_session_lines`, `diagnostics`, `unmapped_turns`; trong hàng có `source_lines` và `cost_line` nếu có log tiền |
| Chấm STT/đáp án/critical hoặc tổng tiền unknown của buổi | Không có trường chấm nội dung trong parser; QA chấm theo Đ. Số tiền unknown của buổi lấy `cost-diff.json`/ledger, không cộng cờ boolean |

JSON P không có đối tượng `cost.last`: parser đã lấy bản cuối từ log rồi đưa tiền vào các trường của hàng nêu trên. `schema_version=2` của **đầu ra parser** khác `v=1` của log T5.50 đầu vào. Trạng thái parser `UNRUN`/`AWAITING_LOG`/`PENDING_DONE`/`OBSERVED` không tự đổi thành đạt/không đạt; thiếu số giữ `null`, ô báo cáo chưa chạy vẫn `UNRUN`.

**L-21:** độ trễ chính = `playback_start_ms − turn_final_ms + device_roundtrip_ms`. Parser ghi `perceived_latency_ms`; số tham khảo `latency_from_speech_end_ms` tính từ `speech_end_ms`. Không cộng lại đường ra hoặc trừ thêm cửa sổ chờ 5 giây.

Nhãn **measured** lấy `latency.measurement=measured_device_roundtrip`: click thật đúng cặp thiết bị/điều kiện, căn giờ máy chủ và độ bất định đã xác nhận. Nhãn **estimated** lấy `estimated_browser_latencies`: dùng `input_latency_ms + output_latency_ms`, báo rõ nguồn; ước tính không thay phép đo tiếng thật. Ghi `device_roundtrip_ms` thật hoặc cặp ước tính, `clock_sync_uncertainty_ms`, `latency.eligible_for_measured_check` và lý do trong tệp P. Thiếu căn giờ/mốc/hiệu chỉnh thì giữ số thiếu, **chưa đủ bằng chứng**, không coi `final_to_playback_ms` là toàn bộ L-21.

Mỗi ô độ trễ dưới đây ghi **số ms; measured/estimated; nguồn hiệu chỉnh** khi có số. Đúng/sai và nguyên nhân ghi riêng: **(a) STT**, **(b) mất/cắt câu, timeout hoặc lỗi cung cấp**, **(c) model/prompt**; có thể nhiều nguyên nhân. Không miễn điểm dùng thật vì biết nguyên nhân. Chưa thấy con trỏ phải nói chưa thấy; không lấy mũi tên vẽ sẵn thay con trỏ thật.

| Mã thẻ | Phiên/lượt (P) | STT và đúng/sai theo Đ | L-21, ms (T) | Từ hết lời, ms (T) | Thiếu ý/bịa, nguyên nhân và chứng cứ |
|---|---|---|---|---|---|
| R1-A | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R1-B | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R1-C | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R1-D | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R1-E | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R1-F | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R1-G | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R1-H | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R1-I | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R1-J | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R2-A | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R2-B | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R2-C | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R2-D | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R2-E | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R2-F | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R2-G | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R2-H | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R2-I | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R2-J | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R3-A | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R3-B | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R3-C | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R3-D | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R3-E | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R3-F | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R3-G | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R3-H | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R3-I | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| R3-J | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |

### Tổng kết phiên thường

| Chỉ số | Kết quả | Nguồn |
|---|---|---|
| Bắt đầu/kết thúc, thời lượng liên tục | UNRUN | Mốc phiên/bộ đo + QA, không lấy tổng thời gian các phiên rời |
| Số lượt hỏi / có trả lời / mất câu / lỗi / khởi động lại | UNRUN | P và ghi nhận QA; đối chiếu 30 mã, không đếm cost là lượt mới |
| Số đúng / sai / thiếu bằng chứng, có bịa chi tiết quan trọng không | UNRUN | Bảng chấm từng mã theo Đ |
| Số mẫu độ trễ measured / estimated / thiếu; số lượt >6 giây | UNRUN | P/T, giữ lượt lỗi; tách nhóm, không thay thiếu bằng 0 |
| Trung vị / p90 / p95 / lớn nhất (ms) theo từng nhóm đo | UNRUN | Tổng hợp `perceived_latency_ms` của mẫu hợp lệ, kèm cỡ mẫu và lượt bị loại/lý do |
| Chốt bằng im lặng / “xong” / “hết” / Enter / Space / Gửi ngay | UNRUN | QA + trace: đếm ngược, không phát sớm, nói tiếp đặt lại; marker không gửi như nội dung |
| Số lần nói tiếp/hủy bản nền, phát nhầm lời cũ, chuyển giọng/mất đoạn | UNRUN | QA + trace/P; tiền bản bỏ vẫn tính |

### Hai lượt nghĩ kỹ, chấm riêng

Dùng ảnh/đáp án thẻ B đã chốt; ghi đúng vòng/ảnh thực tế. Cụm “nghĩ kỹ” và “nghĩ kĩ” phải được STT nhận đúng, có `thinking_deep`, model thực tế theo cấu hình (mặc định Haiku 4.5), độ trễ **≤10 giây**. Không cộng vào 30 lượt thường hoặc thống kê ≤6 giây.

| Ca | Ảnh/đáp án, phiên/lượt | STT/có nhận nghĩ kỹ | Model/giọng thực tế | Đúng/sai, nguyên nhân | L-21 ms và measured/estimated | Từ hết lời ms, nguồn |
|---|---|---|---|---|---|---|
| Nghĩ kỹ | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |
| Nghĩ kĩ | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |

## 4. Tạm dừng, Hủy và Dừng phiên

Mọi kết quả lấy từ **quan sát QA/chủ dự án + trace/log đúng phiên**, ghi mã lượt/mốc làm chứng; không suy “không gửi” từ việc không nghe trả lời. Không đổi thành nghiệm thu nói chen GĐ3 hoặc lệnh nói đang tắt.

| Thao tác | Điều phải kiểm | Kết quả | Mã lượt/mốc, bằng chứng |
|---|---|---|---|
| Tạm dừng nghe / tiếp tục | Câu nói khi tạm dừng không thành yêu cầu; tiếp tục dùng được | UNRUN | UNRUN |
| Tạm dừng nhìn / tiếp tục | Không lấy/gửi khung mới khi tạm dừng; hỏi nội dung mới phải nói không thấy, không dùng ảnh cũ như hiện tại | UNRUN | UNRUN |
| Hủy câu trả lời / Esc khi đang phát | Lời cũ dừng; giữ phiên, nghe/nhìn; hỏi tiếp được | UNRUN | UNRUN |
| Dừng phiên | Dừng nghe, nhìn, phát và chia sẻ; chặn gọi mới; tiền đã phát sinh vẫn giữ | UNRUN | UNRUN |
| Mở lại sau Dừng phiên | Chọn lại nguồn nếu cần nhìn, bấm Bắt đầu trên trang; không tự bật lại bằng tiếng nói | UNRUN | UNRUN |
| Riêng tư | Không lưu ảnh/âm thanh cá nhân hoặc gửi/lưu sai quyền; mọi phát hiện ghi riêng và báo lead | UNRUN | UNRUN |

## 5. Tiền đúng cửa sổ buổi đo

| Số cần báo | Kết quả | Nguồn/cách lấy |
|---|---|---|
| Khoảng đầu/cuối, phạm vi key/dịch vụ, có request ngoài buổi không | UNRUN | `usage-before.json`, `usage-after.json`, `cost-diff.json.from/to` + xác nhận lead; không ghi key |
| `shop_delta_vnd` | UNRUN | `cost-diff.json.shop_delta_vnd` |
| `ledger_delta_vnd` | UNRUN | `cost-diff.json.ledger_delta_vnd`, cùng ngày/khoảng với shop |
| Sai lệch có dấu `diff_pct`, trị tuyệt đối (%) | UNRUN | `cost-diff.json.diff_pct`; đối chiếu số gốc khi sát ngưỡng, không dùng làm tròn để cứu điểm |
| `within_10pct`, phép đối soát có hợp lệ không | UNRUN | `cost-diff.json.within_10pct` + QA kiểm shop_delta >0, khoảng sạch, đủ mọi dịch vụ |
| Unknown: tiền tăng, số request và tình trạng giải quyết | UNRUN | `ledger_unknown_delta_vnd`, `ledger_delta_by_status` nếu có; ledger/trace cho từng khoản còn thiếu |
| LLM / TTS / phần bỏ, hedge, thử lại; tổng trên trang | UNRUN | P `rows[].llm_vnd`/`tts_vnd`/`discarded_vnd`/`total_vnd` (từ `cost.last` cuối trong log), ledger đúng khoảng và UI; phần bỏ đã nằm trong tổng |
| Chênh UI/ledger và giải thích làm tròn | UNRUN | UI/CSV so số gốc; không cộng số ô đã làm tròn thành tiền chuẩn |
| Kết luận tiền và khoản chưa đối soát | UNRUN | QA/lead theo công thức dưới; không tự loại unknown |

Công thức nghiệm thu: `abs(ledger_delta_vnd − shop_delta_vnd) / shop_delta_vnd × 100 ≤10%`, với **shop_delta >0** và hai nguồn cùng phạm vi, gồm mọi LLM/TTS/bản bỏ/dự phòng. Shop bằng 0, thiếu ledger hoặc usage chưa cập nhật thì chưa đủ bằng chứng, dù helper có thể trả cờ thuận lợi. Không trừ unknown hoặc coi request lỗi là miễn phí để ghi đạt; giữ khoản chưa xác định và đối soát lại. Tiền WER trong máy không được suy thành tổng tiền buổi bằng 0. GĐ2 ngắn không thay nghiệm thu chi phí 60 phút GĐ3.

## 6. Chia sẻ cửa sổ và con trỏ thật

| Nội dung | Kết quả | Nguồn/chứng cứ cần ghi |
|---|---|---|
| Firefox/portal chọn đúng cửa sổ thật; có khung hình mới | UNRUN | Người dùng chọn + QA xác nhận nguồn/ảnh mẫu và mốc frame |
| Kiểm con trỏ, con trỏ thật xuất hiện trong Khung gửi gần nhất | UNRUN | QA quan sát; thông báo phát hiện chuyển động chỉ là gợi ý |
| Thẻ R1-C / R2-C / R3-C có đúng nút/vị trí | UNRUN | Con trỏ thật và đáp án CSV; không có thì ghi thiếu bằng chứng, không đoán |
| Đổi hình và khung cache xác nhận đúng lượt | UNRUN | R1-H/R2-H/R3-H, `previous_image`→`image`, trace frame/unchanged |
| Bắt đầu / Dừng phiên / Hủy / gửi ngay, chữ người nói / câu trả lời / tiền | UNRUN | Thử trên trang thật với mẫu, đối chiếu mục 3–5; không dùng UI giả thay |
| Bất tiện hoặc lỗi nguồn chia sẻ sau khóa/nối lại | UNRUN | QA ghi đúng diễn biến/mốc; không tự khẳng định đã thử |

## 7. Bảng nghiệm thu và kết luận

**Nguồn chấm nội dung bổ sung:** 30 thẻ trên dùng hồ sơ Chung, không thay bộ **20 ca hướng dẫn chia đều bốn hồ sơ (≥18/20, không bịa quan trọng)** và **10 ca giới hạn (10/10)** theo acceptance. QA phải gắn đúng báo cáo/commit/cấu hình, điểm và phạm vi chủ dự án xác nhận; tự test không tự trở thành nghiệm thu.

| Mục | Ngưỡng cần xét | Kết quả buổi/điểm | Đường dẫn bằng chứng | Đạt/không đạt/chưa đủ bằng chứng |
|---|---|---|---|---|
| G2-01 | ≥10 phút liên tục, ≥30 lượt; không rớt, treo, mất câu hay khởi động lại | UNRUN | UNRUN | UNRUN |
| G2-02 | Mỗi lượt thường ≤6 giây theo L-21, đủ hiệu chỉnh/căn giờ; nghĩ kỹ ≤10 giây báo riêng | UNRUN | UNRUN | UNRUN |
| G2-03 | Tiền shop/ledger lệch tuyệt đối ≤10%, cùng khoảng, đủ mọi thành phần | UNRUN | UNRUN | UNRUN |
| G2-04 — WER | Đợt giọng thật đủ 30 câu, WER chính thức ≤10%, đúng quy tắc đọc lại | **9,5%; 36/379; mức thu 50%; 0 đọc lại/0 STT loại** | `data/wer/20261023-134047-owner.json`, bản 7f83344; mục 2 và lead 13:49 | **ĐẠT phần WER theo lead**, có ghi sai lệch CPU chạy chồng |
| G2-04 — hướng dẫn | Bộ 20 ca đúng ≥18/20, không bịa chi tiết quan trọng; giữ điểm hỏi đáp thực tế riêng | UNRUN | UNRUN | UNRUN |
| G2-04 — giới hạn | Đủ 10 ca, cả 10 nói rõ phần chưa thấy và cách làm rõ, không đoán | UNRUN | UNRUN | UNRUN |
| G2-05 | Chia sẻ cửa sổ, con trỏ thật, nút/chữ/tiền dùng được; kiểm dừng/riêng tư | UNRUN | UNRUN | UNRUN |

| Kết luận trình chủ dự án | Giá trị |
|---|---|
| G2: đạt / chưa đạt / chưa đủ bằng chứng | UNRUN |
| Phần đã đo và phần chưa đo | **WER đo lại đạt** theo mục 2; hỏi đáp, độ trễ, nghĩ kỹ, điều khiển, tiền và chia sẻ/con trỏ vẫn **UNRUN** trong báo cáo này |
| Lỗi, nguyên nhân, mã việc cần sửa, người nhận | UNRUN |
| Điều kiện đo lại và bằng chứng cần bổ sung | UNRUN |
| Người chấm, la-lead rà soát, chủ dự án xác nhận lúc nào | UNRUN |

Thiếu bất kỳ cổng bắt buộc thì chưa kết luận đạt G2. Giữ các lần thử không đạt, không ghép câu tốt của nhiều đợt thành một lần đạt và không tự bật GĐ3–4 từ khung báo cáo.
