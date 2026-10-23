# Báo cáo kết quả nghiệm thu G2

**Cập nhật theo L-55, ngày 23/10/2026 lúc 22:14:** chủ dự án kết thúc thử nghiệm G2, không làm tiếp bài 30 thẻ. Buổi bù có **11 lượt Haiku 5.5, đều trả lời, không lỗi theo lead; cả 11 UNMARKED**. QA đã đối soát tay: **shop +129,2915đ / ledger +129,2785đ**, lệch **−0,01%**, `within_10pct=true`, **unknown mới 0đ**; G2-03 buổi bù trong biên ±10%. **G2-01/G2-02/G2-05: chủ dự án miễn đo, không ghi ĐẠT.** Các việc sau G2 được mở theo L-55/L-41; mỗi lần chạy trả tiền vẫn cần GO riêng. Kết luận hiện hành ở mục 8.6; mục 1–7 giữ lịch sử buổi 13:47, không thay số cũ bằng buổi bù.

**SƠ BỘ — provisional, cập nhật theo QA và la-lead 14:16 ngày 23/10/2026.** WER đo lại đã được lead chốt đạt; số kỹ thuật hỏi đáp/tiền và mapping còn tạm. **Độ đúng nội dung vẫn `UNRUN`**, chờ chủ dự án cung cấp hội thoại hoặc tự chấm. Khung T5.64 đã rà parser schema 2 tại d645b28. Không lấy số tự test thay buổi thật; thiếu dữ liệu ghi **chưa đủ bằng chứng**, không thay bằng 0. Báo cáo này chưa phải nghiệm thu G2 cuối cùng.

Theo [kịch bản G2](g2-owner-session.md), [tiêu chí nghiệm thu](acceptance.md) và [quy tắc đo lại WER](g2-wer-remeasure.md). Đây là báo cáo G2, không tự chốt GĐ3–4.

## 1. Buổi đo và nguồn bằng chứng

| Thông tin cần ghi | Giá trị | Nguồn |
|---|---|---|
| Ngày, giờ bắt đầu/kết thúc, người phụ trách | **23/10/2026; dừng phiên khoảng 14:01:33**; giờ bắt đầu/khoảng liên tục chưa chốt | Lead 14:06; không lấy cửa sổ tiền làm thời lượng trò chuyện |
| Commit app, cấu hình đã áp dụng, hash bộ câu/ảnh | Phần WER: **7f83344**, mức thu **50%** theo lead; hash bộ câu/ảnh và bản phần hỏi đáp chưa bổ sung | Git/config thực tế; bản WER do lead ghi nhận 13:49. Không suy bản phần hỏi đáp từ bản đo WER |
| GO, khoảng chạy độc quyền, trần tiền còn lại | UNRUN | La-lead cấp cho đúng buổi; không ghi key |
| Hồ sơ, model thường/nghĩ kỹ, giới hạn đầu ra | UNRUN | Cấu hình đã áp dụng + model trong log từng lượt; không chỉ lấy ô chưa lưu |
| Giọng chính/dự phòng thực sự phát, lần chuyển giọng | UNRUN | Trace engine và nghe thực tế; không suy từ chuỗi cấu hình |
| Thiết bị thu/phát, ô tai nghe, mức thu trước đọc | WER: **50%**; thiết bị/ô tai nghe và phần hỏi đáp chưa bổ sung | Lead 13:49 xác nhận mức thu; chưa trích thêm metadata thiết bị |
| Khoảng giờ và các `session_id` thuộc buổi | **SID `s_04cc809483e7a236`**, số liệu sơ bộ theo QA/lead 14:16 | Log T5.50 + `status/lead-checks.md`; không lẫn phiên giả/cũ |
| Tệp WER mới trong `data/wer/`, SHA-256 | `data/wer/20261023-134047-owner.json`; SHA-256 chưa bổ sung | Tệp cục bộ do lead chỉ định 13:49; không commit hoặc chép lời nhận dạng |
| Tệp `data/logs/turns-<ngày>.jsonl`, SHA-256 | `data/logs/turns-2026-10-23.jsonl`, lọc đúng SID trên; SHA-256 chưa bổ sung | Nguồn QA theo lead 14:16; chưa đọc/chấm lời hội thoại từ log |
| Mapping mã thẻ ↔ phiên/lượt, bản parser, JSON đầu ra | **PROVISIONAL**: `qa-mapping-by-order-provisional.json`, `qa-turns-by-order-provisional.json`; chưa xác nhận đúng từng thẻ | Trong thư mục `data/acceptance/g2-20261023-134558`; giữ thêm `qa-turns-unmapped-1412.json` và `qa-source-pins.json` để đối chiếu |
| Tệp hiệu chỉnh click, SHA-256 và điều kiện khớp phiên | **Chưa có click đo thật hoặc inputLatency; L-21 `null`** | QA/lead 14:16; không suy roundtrip từ outputLatency hoặc gán 0 |
| `usage-before.json`, `usage-after.json`, `cost-diff.json`, SHA-256 | Trong `data/acceptance/g2-20261023-134558`; dùng thêm `usage-after-2.json` và **`cost-diff-2.json`**; SHA-256 chưa bổ sung | Shop sau buổi ổn định ở hai snapshot 14:02 và 14:06; số tiền chi tiết tại mục 5 |
| Biên bản quan sát/giới hạn chứng cứ còn thiếu | CPU chạy chồng lúc WER; **chia sẻ cả màn hình, không thấy con trỏ thật, câu riêng tư TTS sai** | `status/lead-checks.md`, mục 2/6; T5.74/T5.76 đang xử lý, không sửa ngược kết quả buổi |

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

### Tổng kết phiên hỏi đáp — sơ bộ

**SƠ BỘ — provisional:** QA/lead 14:16 xác nhận **18 lượt có `assistant_done`, 17 lượt có phát theo log** trong SID trên. Mapping 30 thẻ hiện chỉ theo thứ tự dự kiến, chưa được chủ dự án xác nhận; cờ xác nhận kỹ thuật trong tệp parser không tự trở thành xác nhận đúng thẻ. Vì vậy giữ bảng R1-A..R3-J và chấm nội dung **UNRUN**, chưa tự chuyển 18 lượt thành các đáp án đúng/sai. Các số phía dưới không tự tách được thường/nghĩ kỹ khi mapping chưa chốt.

| Chỉ số | Kết quả | Nguồn |
|---|---|---|
| Bắt đầu/kết thúc, thời lượng liên tục | Dừng khoảng **14:01:33**; giờ bắt đầu/thời lượng liền mạch chưa chốt | Lead 14:06; snapshot tiền không thay mốc phiên |
| Số lượt hỏi / có trả lời / mất câu / lỗi / khởi động lại | **18 `assistant_done`, 17 có phát theo log**; tổng câu đã hỏi/nguyên nhân lượt không phát/lần khởi động lại chưa chốt | QA/lead 14:16; không coi mọi assistant_done là nghe đủ hoặc suy một lượt không phát là lỗi model |
| Số đúng / sai / thiếu bằng chứng, có bịa chi tiết quan trọng không | **UNRUN** — chờ hội thoại hoặc chủ dự án tự chấm | Theo đáp án Đ, mapping phải được xác nhận trước |
| Số mẫu độ trễ measured / estimated / thiếu; số lượt >6 giây | **L-21 `null`**, chưa có click/inputLatency; chưa chấm vượt ngưỡng L-21 | Không thay thiếu số bằng 0 hoặc dùng đường ra làm cả đi-về |
| `final_to_playback_ms` — sơ bộ, **không phải L-21** | **p50 3.323 ms; p90 4.793 ms; max 6.556 ms tại turn 26**; turn 26 vượt 6 giây ở số thô này. p95 chưa bổ sung | QA/lead 14:16, `playback_start_ms − turn_final_ms`; chưa cộng hiệu chỉnh thiết bị. Turn 26 không tự có nghĩa thẻ thứ 26 |
| L-21 theo nhóm thường/nghĩ kỹ, đủ mẫu và hiệu chỉnh | **Chưa đủ bằng chứng**; chưa chốt phân nhóm của các số sơ bộ | Giữ riêng với hai lượt nghĩ kỹ bên dưới; mapping/thiết bị còn thiếu |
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
| Khoảng đầu/cuối, phạm vi key/dịch vụ, có request ngoài buổi không | **13:45:59 → 14:06:11 +07:00** của key riêng; chưa suy đây là thời lượng hỏi đáp | `cost-diff-2.json.from/to` và lead-checks; không ghi key |
| `shop_delta_vnd` | **252,044đ**, ổn định ở snapshot 14:02 và 14:06 | `cost-diff-2.json.shop_delta_vnd`, lead 14:06/14:16 |
| `ledger_delta_vnd` | **380,47đ = known 229,85đ + unknown 150,62đ**; số gốc **380,4718đ** | `cost-diff-2.json`; known gốc 229,8506đ, unknown gốc 150,6212đ |
| Sai lệch có dấu `diff_pct`, trị tuyệt đối (%) | **+50,95%; trị tuyệt đối 50,95% >10%** | `cost-diff-2.json.diff_pct`; tổng giữ unknown, không lấy riêng known để chấm |
| `within_10pct`, phép đối soát có hợp lệ không | **false — chưa đạt, sơ bộ**; L-51 giữ nguyên luật, đang sửa T5.85 | `cost-diff-2.json.within_10pct`, lead 14:16/14:38; không bỏ tiền chưa xác định |
| Unknown: tiền tăng, số request và tình trạng giải quyết | **150,62đ / 5 request**, đều `header_timeout` khoảng 8 giây, chưa có header/usage; vẫn giữ unknown | QA/lead 14:16, `qa-unknown-requests.json`, `ledger_delta_by_status.unknown`; gồm hedge_lost ×3, cancelled và first_text_timeout theo QA. Không đồng nhất thiếu header với không bị tính tiền |
| LLM / TTS / phần bỏ, hedge, thử lại; tổng trên trang | UNRUN | P `rows[].llm_vnd`/`tts_vnd`/`discarded_vnd`/`total_vnd` (từ `cost.last` cuối trong log), ledger đúng khoảng và UI; phần bỏ đã nằm trong tổng |
| Chênh UI/ledger và giải thích làm tròn | UNRUN | UI/CSV so số gốc; không cộng số ô đã làm tròn thành tiền chuẩn |
| Kết luận tiền và khoản chưa đối soát | **G2-03 chưa đạt ở báo cáo sơ bộ: lệch 50,95%**. L-51 chọn giữ luật; **T5.85 đang sửa**, chưa có số tiền xác nhận cho 5 unknown | Giữ đủ tổng ledger; không tự đổi phân loại hoặc chốt 0đ cho request thiếu usage |

**SƠ BỘ — provisional:** số tiền trên lấy từ tệp cục bộ `data/acceptance/g2-20261023-134558/cost-diff-2.json` và QA/lead 14:16, không có lần gọi usage mới khi soạn báo cáo. Chỉ phân tích phần known thì lệch shop **22,1934đ**, khoảng **8,8%**; đây là chẩn đoán, **không phải phép chấm G2-03** và không thay tổng còn unknown.

**L-51 — chủ dự án chọn (a), 14:38:** giữ nguyên luật **≤10%, tính cả unknown**, không đổi cách chấm hoặc kết quả buổi cũ. [T5.79](../../server/brain/T5.79-PLAN.md) cho thấy request chưa có header vẫn có thể bị tính tiền; chưa có hóa đơn theo request để chốt khoản thực. Kịch bản chỉ tính input từ cận giữ chỗ cũng không khớp, chưa được dùng thay unknown. **T5.85 đang sửa hệ thống để giảm request hết giờ chưa có header hoặc lấy được usage**, chưa có bằng chứng đã sửa xong/đo đạt. **Trần ngày vẫn tính toàn bộ khoản giữ chỗ.** Chỉ đối soát lại khi có bằng chứng; không tự giảm khoản chưa xác định.

Công thức nghiệm thu: `abs(ledger_delta_vnd − shop_delta_vnd) / shop_delta_vnd × 100 ≤10%`, với **shop_delta >0** và hai nguồn cùng phạm vi, gồm mọi LLM/TTS/bản bỏ/dự phòng. Shop bằng 0, thiếu ledger hoặc usage chưa cập nhật thì chưa đủ bằng chứng, dù helper có thể trả cờ thuận lợi. Không trừ unknown hoặc coi request lỗi là miễn phí để ghi đạt; giữ khoản chưa xác định và đối soát lại. Tiền WER trong máy không được suy thành tổng tiền buổi bằng 0. GĐ2 ngắn không thay nghiệm thu chi phí 60 phút GĐ3.

## 6. Chia sẻ cửa sổ và con trỏ thật

| Nội dung | Kết quả | Nguồn/chứng cứ cần ghi |
|---|---|---|
| Firefox/portal chọn đúng cửa sổ thật; có khung hình mới | **Đã chọn CẢ MÀN HÌNH**, khác cửa sổ mẫu trong kịch bản; không ghi thành đã thử riêng cửa sổ | Lead 14:06/14:16; chưa có trace theo lượt để xác nhận mọi khung đều mới |
| Kiểm con trỏ, con trỏ thật xuất hiện trong Khung gửi gần nhất | **Sơ bộ: trợ lý không thấy con trỏ thật**; điều tra chỉ ra frame-diff của trang bỏ qua thay đổi nhỏ, dùng lại khung cũ | **T5.76**, [g2-05 mục 5](../spike/g2-05.md#5-sau-buổi-g2-2310-1402-trợ-lý-không-thấy-con-trỏ-khi-chia-sẻ-cửa-sổ-viewerhtml), lead-checks 14:07. Chưa có phép đo Firefox thật sau sửa |
| Thẻ R1-C / R2-C / R3-C có đúng nút/vị trí | **UNRUN** — mapping tạm, chưa chấm nội dung; thiếu bằng chứng con trỏ thật | Không tự gán ba thẻ đã đạt/trượt từ thứ tự log |
| Đổi hình và khung cache xác nhận đúng lượt | UNRUN | R1-H/R2-H/R3-H, `previous_image`→`image`, trace frame/unchanged |
| Bắt đầu / Dừng phiên / Hủy / gửi ngay, chữ người nói / câu trả lời / tiền | UNRUN | Thử trên trang thật với mẫu, đối chiếu mục 3–5; không dùng UI giả thay |
| Bất tiện hoặc lỗi nguồn chia sẻ sau khóa/nối lại | UNRUN | QA ghi đúng diễn biến/mốc; không tự khẳng định đã thử |

**Sai lệch phải giữ trong báo cáo sơ bộ:** chia sẻ cả màn hình; trợ lý không thấy con trỏ thật; câu riêng tư TTS trên bản chạy báo sai **“không gửi ra ngoài (TTS giả)”** dù chuỗi có **VieNeu → openai coral → Piper**. Lỗi lời riêng tư là **T5.74**, con trỏ/khung mới là **T5.76**. Câu chữ đã được chốt lại không có nghĩa code của buổi đã đúng; bản sửa/đo lại sau này không được ghi đè sai lệch cũ. `with_frame=true` chỉ nói có kèm ảnh, không chứng minh ảnh mới hoặc con trỏ hiện tại.

## 7. Bảng nghiệm thu và kết luận

**Lịch sử buổi 13:47:** bảng và kết luận dưới đây giữ số sơ bộ lúc đó; quyết định hiện hành sau buổi bù là L-55 tại mục 8.6.

**Nguồn chấm nội dung bổ sung:** 30 thẻ trên dùng hồ sơ Chung, không thay bộ **20 ca hướng dẫn chia đều bốn hồ sơ (≥18/20, không bịa quan trọng)** và **10 ca giới hạn (10/10)** theo acceptance. QA phải gắn đúng báo cáo/commit/cấu hình, điểm và phạm vi chủ dự án xác nhận; tự test không tự trở thành nghiệm thu.

| Mục | Ngưỡng cần xét | Kết quả buổi/điểm | Đường dẫn bằng chứng | Đạt/không đạt/chưa đủ bằng chứng |
|---|---|---|---|---|
| G2-01 | ≥10 phút liên tục, ≥30 lượt; không rớt, treo, mất câu hay khởi động lại | **Provisional: 18 assistant_done/17 có phát**; thời lượng không lỗi và số câu đã hỏi chưa chốt | SID `s_04cc809483e7a236`, QA/lead 14:16, mục 3 | **Chưa đủ bằng chứng** cho ≥30 lượt liên tục không lỗi |
| G2-02 | Mỗi lượt thường ≤6 giây theo L-21, đủ hiệu chỉnh/căn giờ; nghĩ kỹ ≤10 giây báo riêng | **Provisional: final→playback p50 3.323/p90 4.793/max 6.556 ms (turn 26)**; **L-21 null** | QA/lead 14:16; thiếu click/inputLatency | **Chưa chốt theo L-21**, không dùng số thô thay kết quả hiệu chỉnh |
| G2-03 | Tiền shop/ledger lệch tuyệt đối ≤10%, cùng khoảng, đủ mọi thành phần, gồm unknown (L-51) | **Provisional: shop 252,044đ / ledger 380,47đ; lệch 50,95%; unknown 150,62đ / 5 request** | `data/acceptance/g2-20261023-134558/cost-diff-2.json`, T5.79, L-51 | **Chưa đạt**; giữ luật và unknown, đang sửa T5.85 |
| G2-04 — WER | Đợt giọng thật đủ 30 câu, WER chính thức ≤10%, đúng quy tắc đọc lại | **9,5%; 36/379; mức thu 50%; 0 đọc lại/0 STT loại** | `data/wer/20261023-134047-owner.json`, bản 7f83344; mục 2 và lead 13:49 | **ĐẠT phần WER theo lead**, có ghi sai lệch CPU chạy chồng |
| G2-04 — hướng dẫn | Bộ 20 ca đúng ≥18/20, không bịa chi tiết quan trọng; giữ điểm hỏi đáp thực tế riêng | UNRUN | UNRUN | UNRUN |
| G2-04 — giới hạn | Đủ 10 ca, cả 10 nói rõ phần chưa thấy và cách làm rõ, không đoán | UNRUN | UNRUN | UNRUN |
| G2-05 | Chia sẻ cửa sổ, con trỏ thật, nút/chữ/tiền dùng được; kiểm dừng/riêng tư | **Provisional: cả màn hình, không thấy con trỏ thật; câu riêng tư TTS sai**; các thao tác khác chưa tổng hợp | Mục 6; T5.74/T5.76, `docs/spike/g2-05.md` mục 5 | **Sơ bộ: chưa đạt phần con trỏ/thông tin; phần còn lại chưa đủ bằng chứng**, cần sửa và kiểm lại |

| Kết luận trình chủ dự án | Giá trị |
|---|---|
| G2: đạt / chưa đạt / chưa đủ bằng chứng | **SƠ BỘ — provisional: chưa thể chốt đạt G2.** WER đạt; tiền chưa đạt, L-21 thiếu dữ liệu, nội dung chưa chấm và còn lỗi chia sẻ/con trỏ/TTS |
| Phần đã đo và phần chưa đo | WER đạt; số kỹ thuật hỏi đáp/tiền/chia sẻ đã có sơ bộ như trên. **Độ đúng nội dung UNRUN**, mapping 30 thẻ **provisional**; nghĩ kỹ/điều khiển chưa chốt |
| Lỗi, nguyên nhân, mã việc cần sửa, người nhận | **T5.74**: frontend sửa thông tin riêng tư TTS; **T5.76**: frontend sửa frame-diff/con trỏ và mốc khung; **T5.79**: brain đã có chẩn đoán unknown; **T5.85 đang sửa** request thiếu header/usage theo L-51 |
| Điều kiện đo lại và bằng chứng cần bổ sung | Chủ dự án gửi hội thoại hoặc tự chấm; xác nhận mapping trước khi gán thẻ; bổ sung click/inputLatency/căn giờ cho L-21; làm rõ unknown và kiểm lại nguồn/khung/con trỏ/thông tin riêng tư trên bản sửa |
| Người chấm, la-lead rà soát, chủ dự án xác nhận lúc nào | UNRUN |

Thiếu bất kỳ cổng bắt buộc thì chưa kết luận đạt G2. Giữ các lần thử không đạt, không ghép câu tốt của nhiều đợt thành một lần đạt và không tự bật GĐ3–4 từ khung báo cáo.

<a id="8-buổi-g2-bù--khung-riêng-chưa-chạy"></a>

## 8. Buổi G2 bù — đã kết thúc theo L-55

**Buổi bù đã kết thúc theo L-55.** GO `G2-RETAKE-20261023-2145`, trần **3.000đ**; thư mục đúng buổi `data/acceptance/g2-retake-20261023-21450700/` (QA chuẩn bị thư mục 0700/tệp hội thoại 0600). SID **`s_86094b68938c7400`**, **11 lượt, cả 11 UNMARKED**, đều trả lời và không lỗi theo lead. **Đã đối soát QA:** shop +129,2915đ / ledger +129,2785đ, chênh −0,0130đ (−0,01%), trong ±10%; unknown mới 0đ. Số 129,28đ trong L-55 là số làm tròn lúc bàn giao. Thư mục dự kiến `…-151617/` của khung cũ không phải nguồn buổi này.

Chủ dự án không tiếp tục bài 30 thẻ. Không gắn ngược 11 câu tự do vào R1-A..R3-J, không chấm nghĩa khi thiếu hội thoại/nhãn và không dùng 11 câu để báo đủ mẫu. G2-01/G2-02/G2-05 ghi **miễn đo**, không phải kết quả đạt. WER 9,5% ở mục 2 vẫn giữ. G2-03 đối soát **tay một lần** theo lead/L-55 vì công cụ hậu kiểm bị chặn; giữ nguyên luật tính đủ unknown của L-51.

Nguồn số tổng: [L-55](../decisions.md), `status/lead-checks.md` lúc 22:03–22:15 và [báo cáo QA đã chốt](../../bench/G2-RETAKE-1-RESULT.md) trên main `9a96704`, lead nhận lúc 22:24. Lần cập nhật này không đọc hội thoại riêng, chạy reader hoặc gọi API. Các ô còn thiếu nguồn giữ **UNRUN/chờ QA**, không điền 0.

### 8.1. Nguồn và điều kiện đúng buổi

Các tên tệp dưới đây là chỗ dự kiến lưu trong thư mục buổi, không phải khẳng định đã có dữ liệu. Với tệp ở nơi khác trong dự án, ghi đúng đường dẫn/hash thực tế, không đổi raw để khớp tên mẫu.

| Thông tin | Giá trị/kết quả | Nguồn cần giữ |
|---|---|---|
| Ngày, giờ bắt đầu/kết thúc, người tham gia/chấm | 23/10/2026; GO lúc 21:45, lead ghi dừng phiên sau 11 lượt lúc 22:11; L-55 chốt kết thúc thử nghiệm lúc 22:14. Mốc hỏi đáp chính xác chờ QA. | L-55 và lead-checks 21:45/22:11; không lấy giờ bật máy chủ làm thời lượng hỏi đáp |
| GO, trần tiền riêng, khoảng độc quyền | `G2-RETAKE-20261023-2145`, trần 3.000đ; QA vận hành, team đóng băng trong buổi. | Lead-checks 21:45; phần đối soát cuối còn chờ QA |
| Commit app, hash cấu hình đã áp dụng và bộ mẫu | QA xác nhận máy chủ từ `a801501a27e55675e34b9ca73161cd7bf95521f5`; UI L-54 `fb58361`, trace `a9c59cf`; hash cấu hình/bộ mẫu chi tiết xem nguồn QA. | G2-RETAKE-1-RESULT.md; không suy full revision từ hash mã web |
| T5.83: hash đã gộp, kết quả kiểm nhãn/JSON | 11 lượt đều UNMARKED, không có lượt gắn thẻ hợp lệ; không chứng minh lỗi triển khai từ việc chưa xác nhận thẻ. | L-55; QA/lead-checks 22:09/22:11 |
| **T5.85: bật/tắt thực tế**, tên cờ, giá trị, trần/các tham số đang dùng, nguồn xác nhận | UNRUN | Cấu hình hiệu lực/bản chạy; điền lúc chạy, không tự chọn trạng thái |
| Hồ sơ, model thường/nghĩ kỹ, output limit, giọng thực tế | 11 lượt Haiku 5.5 theo L-55; hồ sơ/giọng/output limit và các lượt nghĩ kỹ có nhãn chưa được QA xác nhận. | L-55; không lấy thiết lập cũ làm model/giọng thực phát |
| Thiết bị, mức thu, tai nghe, điều kiện xử lý âm | UNRUN | Chủ dự án/QA kiểm trước buổi, ghi `capture_volume` và AEC/NS/AGC |
| Cửa sổ viewer, loại nguồn, khung mới/con trỏ thật | Lead chấp nhận nguồn cửa sổ: xem trước chỉ viewer, nhãn Primary Monitor · 1920×1042 gây hiểu nhầm. Con trỏ không thấy khi chia sẻ cửa sổ. | Lead-checks 22:03 và việc frontend nhận 22:15; nguyên nhân con trỏ đang điều tra |
| `run_id`, danh sách SID mới và mapping đã xác nhận | GO `G2-RETAKE-20261023-2145`; SID `s_86094b68938c7400`; cả 11 UNMARKED, không có mapping thẻ được xác nhận. | L-55 và QA theo dõi buổi; không ghép theo thứ tự |
| `calibration.json`: SHA, điều kiện đo khớp phiên | Lead ghi đã lưu click: 105,625 ms, 5/5 mẫu; SHA và điều kiện khớp phiên chờ QA. | Lead-checks 21:48; không tự suy số L-21 đã đủ điều kiện |
| `hoi-thoai.json`: SHA, số mục/phiên/lượt và tính đầy đủ | QA báo tệp hội thoại còn trống lúc 22:13; chưa có nguồn để chấm nghĩa. | QA/lead-checks 22:13; không đọc hoặc chép lời riêng vào repo |
| Log `turns-<ngày>.jsonl`, SHA và phạm vi SID | UNRUN | Log T5.50; có mốc/tiền/acceptance, không có chữ hội thoại |
| Log sức khỏe đúng ngày, SHA | UNRUN | Start/stop/session/kết nối/lỗi; không lấy thời gian máy chủ bật làm phút dùng thật |
| `owner_turns.py` schema 2: bản parser, JSON đầu ra, SHA/mapping/calibration | UNRUN | Mốc/tiền theo phần 3, ghim nguồn đã lọc đúng SID |
| `owner_content.py` schema 1: bản reader, JSON nháp/final, SHA | UNRUN | Báo cáo nội dung riêng; ghim hội thoại/log/rubric/câu trả lời |
| File chấm nghĩa thủ công, reviewer, SHA và bản quyết định | UNRUN | File 0600, xác nhận identity/setup/answer_complete/nghĩa/critical; không chép lời hoặc lý do riêng vào repo |
| T5.89: hash công cụ đã gộp/lệnh thực tế, báo cáo cổng sạch và SHA | Hậu kiểm BLOCKED: 34 dòng TTS 0đ thiếu kind; QA còn báo 27 NULL chưa gán. Chưa có cổng sạch được công cụ xác nhận. | QA 22:13; lead cho đối soát tay một lần theo L-55, không tự bỏ dòng 0đ |
| Cohort ID của mọi request/engine/SID trong buổi, kể cả phiên đã đóng | UNRUN | Trace + ledger chỉ đọc; không chỉ kiểm phiên cuối |
| Mốc ACK Dừng phiên, lần tách cuối, lần kiểm cổng sạch, shutdown sạch | UNRUN | Chứng cứ thực tế theo thứ tự mục 8.5; không lấy ACK phát xong thay cổng drain |
| `usage-before.json`, `usage-after.json`, `cost-diff.json`, SHA và thời điểm sau drain | QA chụp before 22:01:00, after 22:15:41; đúng 2 GET toàn buổi, không retry. Đã đối soát từ tệp trong máy. | G2-RETAKE-1-RESULT.md, thư mục buổi …-21450700/; PO không gọi GET |
| Sai lệch điều kiện/đoạn thiếu/đổi bản hoặc thiết bị trong buổi | 11 UNMARKED; chưa chấm nội dung; con trỏ cửa sổ không thấy, nhãn nguồn khó hiểu, trace session_start chưa gắn SID/đúng lúc Bắt đầu, 34 dòng TTS 0đ thiếu kind. | L-55 và lead giao việc 22:15; xem mục 8.7 |

**Hai nguồn báo cáo không thay nhau:** `bench/owner_turns.py` vẫn **schema 2** cho mốc/tiền; `bench/owner_content.py` là **schema 1 riêng** cho nội dung. Ghép bằng **SID + turn + hash nguồn**, không ghép theo thứ tự hoặc lấy cờ `confirmed` thay việc kiểm setup. Reader lập phiếu; **người duyệt chấm nghĩa tại máy**, keyword không tự PASS/FAIL. Báo cáo nội dung không chứa text hội thoại; mọi nguồn riêng tư/quyết định chấm chỉ ở máy, quyền 0600, không commit.

### 8.2. Hiệu chỉnh và độ trễ buổi bù

| Số/điều kiện cần ghi | Kết quả | Nguồn |
|---|---|---|
| `device_roundtrip_ms`, thời điểm đo, điều kiện khớp phiên | 105,625 ms theo lead; điều kiện khớp phiên/SHA chờ QA. | Lead-checks 21:48; G2-02 được miễn đo theo L-55 |
| Số click yêu cầu/nhận hợp lệ, trung vị, spread/stddev/MAD | 5/5 theo lead; các thống kê và metadata còn lại chờ QA. | Lead-checks 21:48; không tạo số mới từ mô tả |
| Ping/căn giờ và `clock_sync_uncertainty_ms` | UNRUN | Trang và parser mốc, đúng SID/thiết bị |
| Số lượt thường có tiếng/có đủ mốc/đo thật/ước tính/thiếu | UNRUN | Báo cáo schema 2 và nhãn thẻ đã xác nhận |
| Lượt thường: L-21 p50 / p90 / max; số lượt >6 giây | Miễn đo theo L-55; không có kết quả nghiệm thu L-21. | Không tính lại để thay quyết định miễn đo hoặc ghi ĐẠT |
| Lượt thường: số từ `speech_end_ms`, p50 / p90 / max | UNRUN | Mốc tham khảo riêng, không trừ cửa sổ chờ khỏi L-21 |
| Hai lượt nghĩ kỹ: L-21 từng lượt và số >10 giây | UNRUN | Nhóm phụ `think_ky`/`think_ki`, model thật; không trộn với lượt thường |
| Lượt mất/cắt câu, không phát, bị bỏ, UNMARKED/xung đột | 11 lượt đều trả lời, không lỗi theo lead; 11 UNMARKED. Đầy đủ âm phát/cắt câu/xung đột chưa được chấm riêng. | L-55; không suy mọi chi tiết bằng 0 |

### 8.3. Ba mươi thẻ chính — chưa chấm

**Không thực hiện đủ bài 30 thẻ:** 11 lượt tự do không có nhãn đều giữ UNMARKED; các hàng thẻ dưới đây UNRUN, không tự gán hoặc chấm sai nội dung. Chủ dự án đã dừng thử nghiệm theo L-55, không tự mời đo lại.

Mỗi hàng cần gắn **kind=card**, mã buổi/thẻ/attempt/marker, đúng SID/turn và nguồn chấm. Nội dung chấm theo **đúng thẻ** của `owner-turns.csv` (ảnh/ảnh trước/setup/con trỏ), tách lỗi **(a) STT, (b) cung cấp/mất câu, (c) model/prompt**. Thiếu nhãn/setup/câu trọn thì giữ chưa chấm, không tự FAIL nội dung hoặc cộng đủ mẫu. Hỏi lại giữ mọi attempt/tiền; người duyệt chọn bản theo nguồn đã xác nhận, không tự lấy câu đẹp nhất.

| Thẻ | SID/turn; attempt/marker | STT, setup, câu trọn | Chấm nghĩa/critical, nguồn | L-21, ms; measured/estimated | Nguyên nhân/thiếu bằng chứng |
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

| Tổng hợp 30 thẻ, đúng phạm vi buổi bù | Kết quả |
|---|---|
| Đã hỏi / nhãn hợp lệ / đủ nguồn để chấm / chưa chấm | 11 lượt tự do / 0 thẻ có nhãn hợp lệ / chưa đủ nguồn chấm nghĩa; bài 30 thẻ UNRUN |
| Đúng / sai / critical / INVALID_SETUP / AMBIGUOUS | UNRUN |
| UNMARKED / xung đột / marker hoặc attempt dùng lại | 11 UNMARKED; các lỗi nhãn khác chưa được QA chốt |
| Lượt bị bỏ / hỏi lại và các attempt đã giữ | UNRUN |

### 8.4. Năm lượt phụ — tách khỏi 30 thẻ

**kind=auxiliary, card_id=null**; giữ `auxiliary_id`, run/attempt/marker và SID/turn. Không dùng rubric 30 thẻ để chấm phụ hoặc cộng phụ vào số thẻ chính. Nhãn nghĩ kỹ không tự chọn model; lời nói/model thực vẫn phải kiểm. Câu đầu con trỏ tại X là thẻ chính R1-C; hai lượt phụ mới là Y và X trở lại.

| `auxiliary_id` | Mục đích/đích đúng kịch bản | SID/turn; attempt/marker | Kết quả thao tác/nội dung, nguồn | L-21 hoặc mốc dừng, ms | Trạng thái/thiếu bằng chứng |
|---|---|---|---|---|---|
| `cursor_y` | Con trỏ sang Y = Bắt đầu | UNRUN | UNRUN | UNRUN | UNRUN |
| `cursor_x_return` | Con trỏ trở lại X = Tạm dừng nhìn | UNRUN | UNRUN | UNRUN | UNRUN |
| `think_ky` | Nói “nghĩ kỹ”, kiểm model và độ trễ riêng | UNRUN | UNRUN | UNRUN | UNRUN |
| `think_ki` | Nói “nghĩ kĩ”, kiểm model và độ trễ riêng | UNRUN | UNRUN | UNRUN | UNRUN |
| `cancel` | Câu hỏi phụ để thử Hủy/Esc, giữ phiên | UNRUN | UNRUN | UNRUN | UNRUN |

| Điều khiển/riêng tư ngoài bảng thẻ | Kết quả | Nguồn/mốc |
|---|---|---|
| Tạm dừng/tiếp tục nghe và nhìn, không gửi sai quyền | UNRUN | UNRUN |
| Bỏ nhãn/ACK, nhãn dùng một lần, STT bỏ lượt rồi xác nhận mới | UNRUN | UNRUN |
| Nối lại/phiên mới không hồi sinh nhãn chờ | UNRUN | UNRUN |
| Hủy/Esc giữ phiên; Dừng phiên dừng nghe/nhìn/phát/chia sẻ, chặn gọi mới | UNRUN | UNRUN |
| Câu riêng tư TTS đúng chuỗi thật; JSON chỉ chép khi chủ dự án bấm | UNRUN | UNRUN |

### 8.5. Tiền buổi bù — giữ đủ unknown theo L-51

**Thực tế buổi này đã chốt QA:** shop **+129,2915đ**, ledger **+129,2785đ**, chênh **−0,0130đ**, `diff_pct=-0,01%`, `within_10pct=true`; **unknown mới 0đ**. Hậu kiểm bị chặn do **34 dòng TTS 0đ thiếu kind**; không được gọi đây là COMPLETE/CLEAN. Lead cấp phép **một usage-after tay và đối soát tay** theo L-55 sau khi tắt app; **QA đã hoàn tất**, xem [G2-RETAKE-1-RESULT.md](../../bench/G2-RETAKE-1-RESULT.md), main `9a96704`. Không chạy `bench.g2_retake_after --live`; đúng một GET after tay lúc 22:15:41 sau dọn máy chủ. PO không gọi lại GET. Giữ mọi dòng, kể cả 0đ và unknown; không tự sửa raw hoặc loại chúng để qua cổng. Quy trình chuẩn dưới đây là tài liệu đối chiếu, không phải các bước buổi này đã hoàn tất.

| Số tổng đã bàn giao | Giá trị | Nguồn |
|---|---|---|
| Số làm tròn lead ghi nhận | 129,28đ | L-55; số chốt QA ở các dòng dưới |
| Delta shop / delta ledger | +129,2915đ / +129,2785đ | QA G2-RETAKE-1-RESULT.md |
| Lệch / trong biên | −0,0130đ / −0,01%, within_10pct=true | Cùng khoảng before 22:01:00 → after 22:15:41 |
| Unknown mới / unknown cũ trong ngày | 0đ mới; 751,7851đ cũ giữ nguyên | Không trừ unknown cũ để ép đạt |

**Thứ tự chốt — theo [review T5.85](../../bench/T5.85-MEASUREMENT-REVIEW.md), main `523f4e6`, và [README T5.89](../../bench/T5.89-README.md) hash QA `90d086b`:** sau Dừng phiên, dừng sinh lượt mới nhưng **giữ máy chủ sống** để thu nốt phí. QA dùng lệnh đã bàn giao ở [bước 11](g2-retake.md), chỉ chạy từ main sau lead gộp/kiểm công cụ. Ghi đủ SID, trace/turn-log snapshot/SHA, `--since` từ `at` usage-before và cohort confirmed nếu cần; không gán theo thứ tự/giờ gần nhau. Chỉ **exit 0 + `gate.status=CLEAN_AT_SNAPSHOT`** mới là cổng sạch ở snapshot đã ghim: pending rỗng, reserved trong phạm vi bằng 0, không UNASSIGNED/thiếu chứng cứ/xung đột. Giữ report mới 0600 và logical SHA ledger/WAL, ID/trạng thái/mốc kiểm. Khi không sinh request mới, cổng sạch → shutdown/cleanup sạch → usage-after và ledger cùng snapshot/phạm vi theo GO. Công cụ không shutdown, GET usage hoặc tự chấm G2-03.

**Đọc phạm vi/exit:** exit 3/BLOCKED thì giữ report, chờ drain rồi chuẩn bị snapshot/hash/output mới; exit 2 là lỗi nguồn/schema/SHA/output, chưa có kết luận sạch. `request_clock.wall` là mốc ưu tiên; reserved có trước usage-before được liệt kê `before_baseline`, không chặn cổng buổi mới và không được xóa/hoàn tiền. Thiếu mốc thì giữ phạm vi bảo thủ `TIME_UNKNOWN_INCLUDED`; NULL chưa gán giữ UNASSIGNED, vẫn trong tổng và chặn kể cả đã settle. Các SID đã xác định ngoài buổi giữ `other_sessions`. Ghi những phạm vi này riêng, không làm rơi request để báo sạch.

**Cổng chưa sạch thì chưa chốt:** ACK Dừng/nói xong, máy chủ thoát, đợi đủ thời gian hoặc `within_10pct=true` một mình chưa chứng minh drain xong. Không biết lần tách cuối/còn pending hoặc reserved thì báo lead, giữ nguyên tiền và bằng chứng thiếu; không tự kill/retry để ép sạch. Mốc header/drain có thể chạy chồng, không cộng cứng thời hạn rồi coi là bằng chứng. Sau cổng sạch vẫn có thể còn **unknown cuối** và phí shop về trễ; snapshot ổn định trong cửa sổ hữu hạn không chứng minh request miễn phí. Chỉ chụp thêm khi lead cấp phép, giữ mọi snapshot, không chọn ảnh thuận lợi.

| Số cần báo | Kết quả | Nguồn/phạm vi |
|---|---|---|
| ACK Dừng / lần tách cuối / mốc kiểm T5.89 và cohort đầy đủ | UNRUN | Báo cáo cổng sạch + trace, mọi engine/SID của buổi |
| Exit/gate.status, pending ID/số lượng, reserved số khoản/số tiền trong phạm vi | BLOCKED theo QA lúc 22:13 dù pending/reserved báo 0; thiếu kind/cohort nên chưa có xác nhận CLEAN. | QA 22:13; không lấy pending/reserved 0 riêng lẻ thay gate đầy đủ |
| UNASSIGNED/incomplete/source_issues; before_baseline/other_sessions | UNRUN | Report giữ mọi phần chưa gán/thiếu/xung đột; tồn trước baseline liệt kê riêng |
| Logical SHA ledger, thời điểm read transaction/WAL và trace/turn-log/cohort SHA | UNRUN | Không dùng hash file `.sqlite3` đơn lẻ thay trạng thái logical có WAL |
| Trạng thái cổng sạch, shutdown sạch, thứ tự và SHA nguồn | UNRUN | Không lấy chênh tiền trong biên thay bằng chứng cổng |
| Khoảng đối soát, key riêng, request ngoài phạm vi và thời điểm sau drain | UNRUN | Snapshot trước/sau và log; không lấy giờ chụp usage làm thời lượng hỏi đáp |
| `shop_delta_vnd` | **129,2915đ** | QA G2-RETAKE-1-RESULT.md, before/after đúng buổi |
| `ledger_delta_vnd` và phần đã biết/chưa xác định | **129,2785đ**, toàn bộ estimated; **unknown mới 0đ** | QA; giữ mọi LLM/TTS/bản bỏ, không biến estimated thành hóa đơn từng request |
| Tiền/số request unknown tổng, từng ID/trace có nguồn | UNRUN | Ledger và trace đúng khoảng, không chỉ đếm cờ unknown của parser |
| `diff_pct` có dấu / trị tuyệt đối / `within_10pct` | **−0,01% / 0,01% / true** | QA đối soát tay theo L-55/L-51; không gọi đây là gate tự động CLEAN |
| Chênh trên trang/CSV với số gốc, làm tròn | UNRUN | UI/CSV/ledger; không cộng các ô đã làm tròn |
| Request có usage về muộn / còn unknown cuối sau drain | UNRUN | Giữ dấu vết đối soát và thời điểm; không tự chốt 0đ hoặc nhầm unknown với reserved đang chờ |
| Request đã bỏ giao đáp án nhưng cuối cùng settled/known: số lượng và tiền | UNRUN | Đối chiếu trạng thái cuối từng ID, không cộng vào unknown cuối |
| Unknown có trước baseline và phần thuộc cohort buổi bù | **751,7851đ** trước/sau không đổi; delta unknown buổi bù **0đ** | QA; giữ nguyên khoản cũ, không tự xóa/hoàn tiền |
| T5.85 bật/tắt và ảnh hưởng quan sát được đến unknown/trễ | UNRUN | Cấu hình đã ghi mục 8.1 và trace thực; không suy hiệu quả từ cờ bật |
| Kết luận G2-03 buổi bù | **Trong biên ±10% theo đối soát tay đã chốt.** | QA + lead22:24; công cụ tự động vẫn bị chặn, các cổng G2 khác giữ trạng thái riêng |

**Chi tiết từng request unknown cuối:** lấy `requests[]`, một ID một hàng; trạng thái tài chính/tiền theo ledger, không lấy usage/discard lẻ ghi đè. `totals.unknown_by_reason` chỉ cộng ledger status unknown; `requests_by_reason` còn giữ known/pending/missing. Pending/reserved trong phạm vi để riêng và chặn chốt; tồn trước baseline liệt kê riêng. Warning + end cùng ID không đếm hai lần, end xung đột không chọn dòng cuối. Bảng trống không có nghĩa unknown bằng 0; điền từ report thực, không tự khẳng định có loại lỗi nào đã xảy ra.

| Request ID/UUID; SID/turn; trong cohort hay trước baseline | Trạng thái ledger cuối, tiền giữ chỗ/tiền cuối | Nhóm unknown và bằng chứng outcome/header/warning | Lý do bỏ giao đáp án riêng | Deadline header thực tế/nguồn hoặc deadline_unknown | Mốc kết thúc/đối soát và trace/SHA |
|---|---|---|---|---|---|
| UNRUN | UNRUN | UNRUN | UNRUN | UNRUN | UNRUN |

Đủ **7 nhóm reason của T5.89**; không coi mọi nhóm đều là unknown tài chính:

| Nhóm báo cáo | Bằng chứng để phân loại, không phải kết quả đã đo |
|---|---|
| `header_timeout` | `attempt_end.outcome=header_timeout`, không cần drain_warning; không đoán hạn 30 giây từ cờ tổng |
| `pool_full` | End pool_full; warning cùng ID là chứng cứ, chỉ một request |
| `idle_30s` | `outcome=stream_idle_timeout`, warning.reason=`idle_30s`; chuẩn hóa cùng nhóm |
| `drain_90s` | Outcome/warning cùng ID, tiền giữ theo reservation |
| `other` | Complete thiếu usage, network_error/truncated/invalid_sse hoặc TTS đã settle không có trace LLM |
| `missing` | Thiếu ledger/end/start bắt buộc hoặc chứng cứ xung đột |
| `pending` | Reserved hoặc trace start/warning chưa có end; còn chặn nếu ledger vừa settle mà chưa có end |

Pin cấu hình/provider và reservation gốc từng ID; T5.89 đọc trực tiếp `collect_header/effective_header_timeout_s` trong trace mới, trace cũ thiếu metadata thì `deadline_unknown=true` cho header_timeout, không đoán từ elapsed/config tổng. Metadata sai/mâu thuẫn chặn cổng. Request đã bỏ giao đáp án có EOF/usage và ledger đã settle known, có discard hợp lệ, mới báo `recovered_known=true`; giữ tiền/nguồn riêng. Tổng nhóm phải khớp cohort/ledger, bao gồm UNASSIGNED trong tổng theo tool; tách tồn trước baseline. `hedge_lost/cancelled/first_text_timeout` không phải nhóm tiền hoặc bằng chứng miễn phí. Không bỏ unknown để đạt, không sửa raw cũ; tiền lượt phụ/hỏi lại/bị bỏ vẫn trong tổng/trần ngày.

### 8.6. Kết luận riêng buổi bù

| Cổng | Kết quả buổi bù | Nguồn/điều kiện cần đủ |
|---|---|---|
| G2-01 | **Chủ dự án miễn đo (L-55)** | 11 lượt UNMARKED không thay bộ mẫu ≥30; không ghi ĐẠT |
| G2-02 | **Chủ dự án miễn đo (L-55)** | Không có phép nghiệm thu L-21 theo luật; không ghi ĐẠT |
| G2-03 | **Trong ±10% theo đối soát tay** | Shop 129,2915đ / ledger 129,2785đ; lệch −0,01%, within_10pct=true, unknown mới 0đ; QA G2-RETAKE-1-RESULT.md |
| G2-04 — hỏi đáp buổi bù | **UNRUN/chưa chấm** | 11 UNMARKED, không đủ bài 30 thẻ và nguồn chấm nghĩa; WER 9,5% ở mục 2 giữ nguyên |
| G2-05 | **Chủ dự án miễn đo (L-55)** | Không ghi ĐẠT; lỗi con trỏ/nhãn nguồn và các việc mới giữ ở mục 8.7 |
| Kết luận toàn G2 sau đối chiếu buổi cũ và bù | Chủ dự án kết thúc thử nghiệm; mở các việc sau G2 theo L-55/L-41. **Không kết luận mọi tiêu chí G2 đã đạt.** | WER giữ mốc cũ; G2-01/02/05 miễn đo, G2-03 trong ±10% theo QA, nội dung buổi bù chưa chấm |
| Người chấm / la-lead rà / chủ dự án xác nhận, lúc nào | L-55 do lead ghi lúc 22:14 ngày 23/10/2026, theo quyết định chủ dự án dừng thử nghiệm. | Không thay quyết định đó bằng chấm nghĩa hay phép đo chưa thực hiện |
| Phần còn thiếu, lỗi cần sửa và lần đo tiếp | Đối soát QA đã xong; bốn việc mục 8.7 còn cần xử lý, không tự yêu cầu chủ dự án làm lại G2. | Mỗi lần đo sau G2 cần GO riêng; xem after-g2-plan.md |

### 8.7. Việc phát hiện sau buổi bù

| Việc | Quan sát / ảnh hưởng | Người nhận và bằng chứng cần bổ sung |
|---|---|---|
| Con trỏ khi chia sẻ cửa sổ | Trợ lý không thấy con trỏ; chưa xác định nguyên nhân, không tự quy về frame-diff cũ. | Frontend điều tra nguồn cửa sổ/ảnh thực; ghi rõ phần chưa thể thấy. G2-05 vẫn miễn đo. |
| Nhãn Primary Monitor | Nhãn nguồn gây hiểu như đang chia sẻ cả màn hình dù xem trước chỉ viewer. | Frontend sửa chữ theo metadata, không suy loại từ tên track; giữ chấp nhận của lead lúc 22:03. |
| Trace session_start | Buổi bù ghi khi tạo VoiceSession, có hai mốc và thiếu SID; khó gắn đúng lần Bắt đầu. | Đã sửa 032135f+0f96fdc và QA2a61349, gộp main7bdfca2 theo lead22:29. Không đoán SID hoặc sửa log cũ. |
| 34 dòng TTS 0đ thiếu kind | Công cụ hậu kiểm bị chặn; khoản 0đ vẫn cần nguồn/loại rõ. | Voice/QA xác minh kind/SID và sửa công cụ/nguồn; giữ report BLOCKED và kết quả đối soát tay đã hoàn tất của đúng buổi. |

Các việc sau G2 được mở bởi **quyết định L-55**, không phải do báo cáo đã ghi đạt. [Kế hoạch sau G2](after-g2-plan.md) tách việc gộp mã khỏi từng GO trả tiền. Lần cập nhật này chỉ sửa docs, **0đ**; không đọc hội thoại riêng, chạy parser/reader, đo thiết bị, mở app hay gọi API.
