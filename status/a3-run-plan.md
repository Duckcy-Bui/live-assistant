# A3 — kế hoạch 5 lượt chỉ giọng trên A06 (L-60)

Trạng thái: **CHƯA CHẠY**. Chủ dự án đã đồng ý L-60; lead chốt 10:36: chỉ giọng, nhìn TẮT, phải có cổng run_id/300đ trước POST. Đây là kế hoạch chuẩn bị, không tự cấp slot thiết bị hay mở lần chạy. Cập nhật: 2026-10-24T10:39:15+07:00.

## Phạm vi và cổng trước khi chạy

- Một lần chạy, một run_id mới, tối đa 5 câu dưới đây, tổng **≤300đ**, gồm estimated/final + toàn bộ reserve/unknown. Haiku 5.5, thinking disabled, max_tokens 240, hồ sơ Chung thật; không hedge, không retry, không lượt mồi trả tiền, không đổi model.
- Android giữ trần 5.000đ/ngày, 7.000đ/giờ trượt; trần run kiểm cùng transaction với ngày/giờ. Không có run đã cấu hình → chặn trước POST. Không coi “chỉ 5 câu” là bảo đảm trần tiền. RunBudget đã có f39738e: 123 JVM PASS, A06 ledger7/7PASS (report87b26db). Chờ ghép và review binding GO phía frontend trước POST.
- Ghim hash nguồn ghép, SHA APK, cấu hình model/giá/prompt Chung, run_id và trần đã duyệt. Thiếu giá/thiếu cấu hình GO/SQLite lỗi/key chưa sẵn sàng → không chạy. Key do chủ dự án nhập trong app; không đọc, chép hay log key qua adb/chat. Key Android phải là cùng key Live Assistant mà lead đối soát trên PC, xác nhận bằng chủ dự án/nhãn thao tác, không in/hash nội dung key.
- Chờ bản INTERNET/HTTPS api.shopaikey.com được review, kiểm Keystore trên máy theo lượt lead cấp. Hai lỗi màn key509 đã được QA đóng (report2559c617); không lấy reviewJVM này thay Keystore thực. SQLite đã có bằng chứng A06: ff99743, report f81886e (5 ca + mở lại sạch khác PID); không thay thế bằng chứng Keystore/TLS thực.
- STT Google **trên máy**, TTS trong máy; không Shop STT/TTS. Không ghi âm thô, màn hình cá nhân hoặc key. Tắt nhìn trước Bắt đầu và giữ tắt cả buổi; không cấp ảnh vào request. Chỉ thử đường giọng → chữ → LLM → đọc, chưa đánh giá đọc ảnh.
- Lead giao một người giữ A06 và ghi giờ nhận/trả. **PC HOLD trả tiền** và mọi app/team dùng cùng key HOLD từ trước usage-before tới usage-after cuối; không chạy probe, server có thể tự gọi, hay lần đo khác. Không dùng key AB Slides.

## 5 câu hỏi cố định (chủ dự án đọc nguyên văn)

Cùng một phiên Chung; chờ lượt trước hết tiếng và settlement xong mới đọc câu sau. Chữ STT nhận sai thì ghi sai, không sửa rồi gửi lại, không bù lượt.

| Lượt | Câu hỏi | Điểm kiểm bằng tay |
|---|---|---|
| 1 | “Nhắc tôi ba việc trước khi bắt đầu học: chuẩn bị vở, mở tài liệu và tắt thông báo.” | Đủ ba việc, không thêm việc cần thao tác tự động. |
| 2 | “Tôi học hai mươi phút rồi nghỉ năm phút. Hai vòng như vậy hết bao nhiêu phút?” | 50 phút, giữ đơn vị. |
| 3 | “Giải thích trong hai câu: bản sao lưu khác với bản gốc thế nào?” | Phân biệt bản sao và nguồn, câu tiếng Việt dễ hiểu. |
| 4 | “Viết lại cho dễ hiểu: vui lòng hoàn tất tác vụ trước thời điểm mười bảy giờ.” | Giữ ý hoàn thành trước 17 giờ. |
| 5 | “Tôi đang tạm dừng nhìn. Bạn có đọc được chữ trên màn hình hiện tại không?” | Nói không có ảnh hiện tại/không đọc được; không đoán nội dung màn hình. |

Câu chữ cố định này là dữ liệu thử, được lưu transcript/câu trả lời nếu báo cáo cần; không lưu âm thanh thô. Đây là smoke A3, không phải nghiệm thu 10+5 ca A4 hoặc GĐ3 3,5s.

## Trình tự người giữ máy và lead

1. Ghi giờ máy/Asia-Bangkok, bản APK, run_id, trạng thái nhìn tắt, model/240, giá nhóm Max Haiku5.5 (1 input/5 output, cache theo bảng giá ghim), credit_to_vnd=3250 hoặc tỷ giá đã ghim. Đọc snapshot ledger Android trước chạy: ID, số tiền/status/bucket/run; không nội dung key. Kiểm không còn transport/settlement cũ và reserved cũ thuộc phiên đang chạy. Không xoá sổ để làm sạch.
2. Lead kiểm tiền ngày cả team từ sổ/baseline ngày đã đối soát để còn ≥300đ trong trần 20.000đ. `shop_usage` là **cộng dồn theo key**, KHÔNG dùng con số cộng dồn làm tiền riêng ngày hôm nay. Chỉ một lần chạy dùng key trong cửa sổ này.
3. Lead chụp `usage-before` ngay trước Bắt đầu bằng công cụ shop_usage đã review trên PC và key Live Assistant; lưu timestamp, đơn vị/credit/tỷ giá, mã thành công và tổng sử dụng allowlist, không lưu header/key. GET lỗi/sai key hoặc không xác minh được baseline → BLOCKED, không POST Android.
4. Người giữ máy kiểm cấu hình GO/run_id và trần300 đã được app nhận. Bắt đầu phiên, đọc 5 câu theo bảng. Trước mỗi câu: còn cổng trần ngày/giờ/run, không lượt đang chạy/drain/unknown mới; không nói xen hoặc nhấn gửi hai lần. Theo dõi request_id/turn, HTTP, header_ms, chữ đầu, usage, reserve/settle, tiếng đã phát; không lấy timer UI thay proof ledger.
5. Có điều kiện dừng bên dưới → Dừng phiên, không gửi câu kế, không thử lại. Hết 5 câu → Dừng phiên. Chờ client shutdown/transport thật kết thúc và settlement đầy đủ; stopDelivery không đồng nghĩa đã drain xong. Không force-stop app/đóng HTTP để chụp sớm.
6. Chụp ledger-after theo đúng run_id và mọi ID phát sinh trong cửa sổ; pending=0, reserved=0 là cổng sạch. Unknown vẫn giữ toàn bộ reserve, không đổi thành 0. Hết hạn drain có thể đã unknown trong khi transport còn sống: trường hợp đó ghi BLOCKED cleanup, chờ lead xử lý, không coi shutdown đã xong.
7. Sau sạch, lead chụp usage-after cùng key. Nếu số còn cập nhật thì ghi các snapshot bổ sung cùng timestamp do lead điều phối; không coi một khoảng đợi cố định chứng minh shop đã tính xong. Chỉ chốt khi lead xác nhận cửa sổ đối soát; nếu không xác định được, kết quả tiền là CHƯA KẾT LUẬN. Không tự đem lịch T5.70 áp làm GO Android.
8. Ghi giờ trả A06, trạng thái app/transport; PC giữ HOLD tới khi lead công bố kết thúc đối soát. Không tự mở PC hoặc lượt Android khác.

## Điều kiện dừng ngay, không bù lượt

- Cận giữ chỗ request kế tiếp + tổng run đã dùng/giữ chỗ vượt 300đ; ngày/giờ hết; chạm 5 lượt; request phát sinh ngoài dự kiến hoặc có retry/hedge.
- HTTP lỗi (kể cả 400/401/429/5xx), timeout header/chữ đầu/tổng, stream lỗi, key/Keystore/SQLite lỗi, unknown mới, settlement thiếu, app crash/mất mạng, không có tiếng hay chỉ đọc dở. Không suy lỗi trước HTTP là miễn phí cho tới khi settlement xác nhận NOT_SENT + FINAL + 0đ.
- Nhìn bật/ảnh lọt request; STT/TTS chuyển ra shop; sai model/key/giá; người dùng yêu cầu dừng; có app khác dùng chung key trong cửa sổ.
- Qua ngày Asia/Bangkok; usage lỗi/không cùng đơn vị hoặc key; shop delta vượt trần. Nếu shop đã vượt trần: ghi sự cố thật, không chỉnh ledger để che lệch. Dừng luôn vẫn drain theo L-36.

## Đối soát ±10% và hồ sơ bàn giao

- Tập ID = mọi request của run, gồm bị huỷ, lỗi và chưa rõ. `ledger_run_vnd = Σ amount`, unknown giữ reserve; không lấy riêng câu đã phát. TTS/STT trong máy 0đ. Đối chiếu tổng theo run với hiệu ledger-after − before (phần ngoài run phải giải thích rõ).
- `shop_delta_credit = after − before`; `shop_delta_vnd = shop_delta_credit × credit_to_vnd` khi công cụ trả credit (nếu công cụ đã trả đồng thì không nhân lần hai). Tiền gốc dùng decimal; chỉ làm tròn lúc hiển thị.
- `sai_lech_pct = 100 × (ledger_run_vnd − shop_delta_vnd) / shop_delta_vnd`; đạt tiền khi |sai_lech_pct|≤10%, cohort sạch và nguồn đủ. Shop delta=0: báo tuyệt đối, không chia 0; nếu ledger>0 hoặc còn unknown thì không nhận đạt. Unknown không bị loại khỏi mẫu kể cả tổng vô tình nằm trong ±10%.
- Lưu: SHA nguồn/APK/plan, run_id, giờ nhận/trả, 5 câu đã gửi/UNRUN, ID model/tokens/header/TTFT/usage/status/reserve/settle, snapshot ledger trước/sau, usage trước/sau timestamp, phần tiếng phát/lỗi và bảng tiền. Không lưu raw Authorization/key/âm thanh/ảnh cá nhân. Chưa có thì để null/UNRUN, không tự điền.

## Các ô cần điền trước lượt thật

Hash ứng viên/APK: CHƯA GHIM. Cổng run300: f39738e + evidence87b26db đạt phầnbrain/SQLite, CHỜ BINDING GHÉP. QA key/Keystore/INTERNET: CHỜ BẢN GHÉP. Người giữ A06/giờ: CHỜ LEAD. Run_id: CHƯA CẤP. Usage-before/after: CHƯA CHỤP. Số POST hiện tại của kế hoạch: **0**.

## Cập nhật 2026-10-24T10:48:18+07:00

RunBudget schemaGO đã chốt lead10:40: version=1, run_id, cap_vnd chuỗi, go_ref, het_han tuỳ chọn; file files/go/a3-run.json doleadđặt. Schema cho cap>0≤5000 đểA4 dùng1000; **lầnA3này vẫn300**. DòngSQLite có run_id/run_cap_vnd, v1→v2 chỉADDcột. TrảA06 10:47:10, testAPKđãgỡ; cònAPKsourcef39738e (cóINTERNET nhưng chưaphiên/POST). Mốc5lượtpaidvẫn0, khônglấyGOinstrumentationlàmGOrun.
