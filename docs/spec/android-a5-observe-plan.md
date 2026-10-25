# A5 — tự quan sát trên Android

**Phiên bản 2 — cập nhật review PO `641737c5`; thiết kế offline, chưa cài mã, chưa bật và chưa lập GO.** Nền đối chiếu: `63b4908b65a55f9af6d8feb44f13787617413daa`, ngày 25/10/2026. L-38/L-41 đã chốt chính sách PC; việc tự gửi ảnh từ điện thoại, phạm vi ứng dụng và cách xin phép dưới đây cần owner duyệt qua lead. Không suy quyền từ GO A3/A4 trước đây.

## 1. Căn cứ và phần cần port

| Nguồn trong repo | Hành vi đang có / khoảng trống Android |
|---|---|
| [L-38, L-41, L-55, L-60](../decisions.md), [đặc tả PC](observe-mode.md) | PC master hiện true, nhưng tự quan sát mặc định tắt từng phiên. L-38: 400đ/giờ, 12 xem/6 nói, không hedge; OBS-A 40 ca. Tiêu đề/câu “chưa bật” trong đặc tả cũ không thay quyết định mới. Android vẫn cần cờ riêng tắt. |
| [observe_policy.py](../../server/brain/observe_policy.py), [observe.py](../../server/brain/observe.py) | Điều kiện rảnh, ảnh ổn định, candidate, chống lặp, recheck trước phát. Port logic thuần bằng vector, không bê callback WebSocket PC vào Android. |
| [observe_prompt.py](../../server/brain/observe_prompt.py) | Prompt quan sát riêng theo hồ sơ, JSON ba khóa, tối đa 128 token; không dùng prompt hội thoại dài/B2 và không đưa lịch sử vào request. |
| [observe_budget.py](../../server/brain/observe_budget.py) | Admission nhóm + hold/quota/frame trong transaction; khoản im/lỗi/hủy vẫn tính. Android chưa có bảng nhóm/quota quan sát tương ứng. |
| [ChupManHinhService.kt](../../android/app/src/main/java/vn/live/assistant/chup/ChupManHinhService.kt) | Foreground service MediaProjection, ảnh JPEG90 cạnh dài ≤1280 trong RAM, nhịp lấy khung 1 giây; callback dừng/đổi kích thước/ẩn nội dung. Chưa có candidate/reference và cổng riêng tư đủ cho tự gửi ảnh. Không coi `khongDoi` đơn thuần là chứng minh ảnh hiện hành hợp lệ. |
| [BudgetLedger.kt](../../android/app/src/main/java/vn/live/assistant/brain/BudgetLedger.kt), [Pricing.kt](../../android/app/src/main/java/vn/live/assistant/brain/Pricing.kt), [ShopMessagesClient.kt](../../android/app/src/main/java/vn/live/assistant/brain/ShopMessagesClient.kt) | Có trần cục bộ 5.000đ/ngày, 7.000đ/giờ luôn bật, RunBudget, reserve/settle/drain. Cần nối subgroup observe và các cổng quyền; không làm sổ tiền thứ hai. |

Không sửa STT, prompt hỏi đáp, model mặc định, nút Hỏi hay M1/M2 từ bản kế hoạch này. Android history đã có đường chỉ nhận đoạn TTS báo Xong; quan sát phải dùng cùng đường, không tự đưa toàn bộ JSON/chữ LLM vào history hoặc kho nhớ.

## 2. Bật/tắt và điều kiện trước mỗi request

Đề xuất hai lớp: cờ tổng Android mặc định **false**, nút tự quan sát mỗi phiên mặc định **Tắt**. Bật lại không được khôi phục ngầm sau restart/service chết/đổi nguồn. Hồ sơ chốt ở đầu phiên; đổi hồ sơ bắt đầu lại mốc ảnh và xin bật lại. Không cần mở quyền mới chỉ để hiển thị nút tắt.

Chỉ xét candidate khi **đồng thời**:

1. Phiên còn sống; nghe và nhìn đều bật; người dùng đã bật riêng tự quan sát; nguồn chia sẻ hợp lệ, đang hiển thị, đúng phạm vi được phép (mục 5).
2. Người dùng không nói ≥5 giây; trợ lý không nói ≥10 giây; không có lượt hỏi, bản soạn, TTS, tóm tắt nhớ hoặc transport chưa xử lý an toàn chiếm quyền chạy. Hỏi chủ động/nói chen luôn ưu tiên hơn quan sát.
3. Ảnh đổi so với mốc nội dung, không chỉ so JPEG của khung gửi gần nhất: toàn ảnh ≥800 bp (8%), **hoặc** tổng ≥100 bp (1%) và một ô lưới 4×4 ≥2500 bp (25%). Ổn định ≥2 giây, sai khác ổn định ≤100 bp và ít nhất hai mẫu; candidate cách nhau ≥2 giây.
4. Candidate còn hạn 120 giây; chưa xử lý cùng ảnh theo hồ sơ/nguồn; quỹ và quota còn đủ. Ảnh đã dùng cho câu hỏi chủ động được đánh dấu đã xử lý để tránh quan sát lại.
5. Ảnh được xác nhận hiện hành trong 2 giây, lấy khung có deadline 2 giây. Không ảnh/nguồn ẩn/metadata thiếu hoặc sai → bỏ, không POST không ảnh để đoán.

Thời gian dùng monotonic trong cùng tiến trình. Khởi động lại/lùi đồng hồ không xóa quota/unknown; port hành vi đồng hồ ledger có kiểm riêng. Đếm lặp ảnh/nhãn theo cửa sổ giờ, không chỉ RAM dễ reset bằng Dừng/Bắt đầu.

Luồng: **đổi ảnh → chờ ổn định/rảnh → admission nhóm → khung hợp lệ → 1 request → JSON hoàn chỉnh → kiểm lại quyền/ảnh → tối đa 1 câu TTS**. Không stream chữ JSON ra loa/trang. Kết quả chỉ `im` hoặc `noi`; nhãn ≤64 ký tự, câu ≤12 từ và ≤160 ký tự, một câu, không Markdown/lệnh. JSON lỗi/thiếu/trùng khóa hoặc quá dài → im, không sửa JSON bằng request khác.

Được hỏi “cần giúp không” sau ≥90 giây chỉ khi có thay đổi chưa xử lý và dấu hiệu vướng mắc rõ, người dùng/ảnh đều không tương tác đủ thời gian. Không suy “kẹt” chỉ từ im lặng; không gọi định kỳ trên ảnh đã xử lý. Chưa đo được visual-idle đáng tin trên Android thì **bỏ nhánh gợi ý kẹt**, không tự thay bằng timer.

## 3. Nhịp, hủy và ảnh cũ

| Giới hạn kế thừa PC, đề xuất cho Android | Quy tắc |
|---|---|
| Nghỉ giữa lần xem | ≥60 giây; không gọi mỗi nhịp lấy ảnh |
| Nghỉ sau lần nói | ≥180 giây, theo mốc kết thúc nhóm nói như PC |
| Cửa sổ trượt 60 phút | ≤12 nhóm xem, ≤6 lần bắt đầu nói, ≤24 lần xin khung |
| Một nhóm | ≤2 lần xin khung, ≤1 request LLM, không hedge/retry/fallback model |
| Song song | Chỉ một nhóm quan sát; không chạy đua với hỏi đáp/tóm tắt |

Nhóm đã được admission tiêu thụ lượt xem kể cả xin ảnh thất bại; mỗi yêu cầu khung tính ngay, cả timeout/hủy. Lần nói tính khi bắt đầu admission TTS, kể cả TTS 0đ và bị ngắt; không hoàn quota để tự thử lại. Trước admission bị từ chối không tạo lượt mới. Chi tiết phải khớp vector PC, không chỉ đếm số câu nghe được.

Neo giữ `{seq, source_epoch, baseline_id, revision}` của **ảnh thực sự đưa vào LLM**. So khung mới với neo: chỉ đổi nhỏ dưới cổng nội dung thì giữ candidate nếu metadata đúng; thiếu/lệch neo, đổi kích thước/nguồn/epoch → bỏ. Không suy JPEG khác là nội dung đã đổi, cũng không coi JPEG giống là đủ khi epoch đổi. Cần fixture Android riêng cho bàn phím/con trỏ/animation; không dùng bộ so ảnh A4 với 14 ảnh chuẩn làm bộ phát hiện thay đổi sản phẩm.

Trước TTS, ảnh cũ quá 2 giây được xin thêm một khung để kiểm; ảnh đã đổi nội dung thì bỏ câu, không gọi LLM lần hai. Tắt nhìn/nghe, mất projection, khóa máy, đổi nguồn/hồ sơ, nói chen hoặc bắt đầu câu hỏi: chặn giao chữ/âm ngay, xóa candidate/ảnh cache hợp lệ. Request đã gửi vẫn **drain tới usage/EOF trong giới hạn đã chốt**, settle đúng một lần; hết hạn/không usage giữ unknown đủ reserve. Không hủy HTTP chỉ để làm số tiền về 0. Request chưa gửi body có bằng chứng chắc chắn thì final0 theo client hiện có. Không mở request quan sát tiếp khi lifecycle/pending chưa cho phép.

## 4. Token, tiền và cổng giờ

Đề xuất dùng Haiku 5.5 theo cấu hình Android hiện hành, thinking disabled; một ảnh + metadata hồ sơ/được gợi ý/tối đa bốn nhãn vừa nhắc. **Không history hội thoại, không note M1, không âm thanh**. System quan sát ≤1600 byte UTF-8, output128 token; phải kiểm byte thực của từng hồ sơ. Đề xuất metadata ≤1024 byte, nhãn cắt theo quy tắc an toàn/không xuyên hồ sơ. Đây là giới hạn dự kiến, không coi byte là token thực.

Giá Haiku 5.5 nhóm Max minh họa đọc từ [CauHinhTraLoi.kt](../../android/app/src/main/java/vn/live/assistant/phien/CauHinhTraLoi.kt) và Pricing: input1, output5, cacheRead0,25/cacheWrite1,25 mỗi triệu token, exchange3250. **Không GET giá; không xác nhận giá còn đúng cho GO tương lai.** Trước lần đo cần snapshot/price binding được lead duyệt. Reserve lấy giá input/cache lớn nhất, không giả định cache hit.

Cận input của mã hiện hành:

`I_bound = 256 + UTF8(system) + UTF8(metadata) + max(1600, ceil(w*h/512)+128)` (history rỗng).

`reserve = (I_bound × 1,25 + 128 × 5) × 3250 / 1.000.000` theo bảng minh họa này.

| Giả định payload | Input bound | Reserve tối đa minh họa |
|---|---:|---:|
| Ảnh576×1280, system1600 byte, metadata256 byte | 3712 | 17,16đ |
| Cùng ảnh/system, metadata1024 byte | 4480 | 20,28đ |
| Ảnh1280×1280, system1600, metadata1024 | 6208 | 27,30đ |

PC đang có hold LLM **20đ** + TTS **25đ** mỗi nhóm. Đề xuất lát Android đầu giữ **LLM hold 20đ**, giọng chỉ offline nên TTS money hold0đ nhưng vẫn áp quota6 lần nói. Ước tính vượt 20đ → **bỏ trước POST**, không tự nới hoặc thu nhỏ ảnh âm thầm; bảng cho thấy không được hứa mọi payload đều lọt. Nếu owner muốn ảnh lớn/metadata tối đa luôn chạy, phải duyệt hold mới sau khi đo đủ payload (câu hỏi AO3).

Tiền thực minh họa khi không cache: input1000/output40 ≈3,90đ; 2000/80 ≈7,80đ; 3000/128 ≈11,83đ. Đây là phép tính, **chưa đo Android observe**; cache-write, ảnh, output thực có thể khác. Im vẫn trả tiền LLM. Với hold20 và tối đa12 request, tổng reserve mới một giờ ≤240đ ở giả định này; không dùng con số đó để bỏ cổng400đ hoặc khấu trừ unknown.

Admission phải atomic trong SQLite: quỹ **observe400đ/60phút ⊂ tổng7000đ/60phút**, đồng thời ≤5000đ/ngày Android và RunBudget GO còn hạn. Không cộng400 vào7000. Hold nhóm chuyển thành reserve request, không đếm hai lần; release hold chưa dùng không xóa tiền request đang drain/unknown. TTS offline0đ vẫn có ID/metadata và quota. Thiếu giá/key/GO/phạm vi được phép → không đọc key/không POST. Không thêm giọng gửi mạng trong lát này.

Thêm schema nhóm/quota/source vào cùng store cần migration và instrumentation; nguyên tử cả hold/quota/trần chung với hỏi đáp/nhớ, không dùng hai transaction kiểm rồi ghi tách rời. Giữ reservation/unknown xuyên restart, request id không trùng, settle không lặp. Đối soát run quan sát gồm cả lượt im/lỗi/hủy; Android riêng5000đ, team20000đ/ngày vẫn do lead điều phối cùng key PC, chưa đồng bộ ledger hai máy. GO phát triển vẫn bắt buộc; việc bật nút không tự tạo GO.

## 5. MediaProjection và riêng tư trước khi gửi ảnh

**Đề xuất an toàn cho lát đầu: chỉ nguồn một ứng dụng do người dùng chủ động chọn, mặc định không cho tự quan sát toàn màn hình.** Chia sẻ màn hình không đồng nghĩa đồng ý gửi tự động; nút bật phải nói rõ ảnh có thể gửi ShopAIKey khi thay đổi, vẫn tốn tiền khi im. Copy do PO chốt. Không tự xin Accessibility/UsageStats hay đọc ứng dụng khác để né giới hạn nhận diện nguồn.

Code hiện có callback visibility/resize/stop nhưng chưa có chứng cứ end-to-end xác định mọi nguồn nhạy cảm. Không khẳng định từ MediaProjection luôn lấy được package đang hiển thị, hoặc một-app luôn loại mọi overlay/thông báo. Lát nguồn phải xác minh khả năng trên SDK/A06 bằng fixture + instrumentation trước GO. Nếu không chứng minh đúng phạm vi, **giữ observe tắt**, không coi “không thấy cờ nhạy cảm” là an toàn. Không gọi mạng để phân loại màn hình nhạy cảm vì như vậy ảnh đã rời máy.

| Tình huống | Hành vi đề xuất, cần cổng trước POST và trước TTS |
|---|---|
| Đổi sang ứng dụng ngoài nguồn được chọn, nguồn ẩn/minimized, không xác định được phạm vi | Chặn, hủy candidate; bật lại chỉ sau nguồn hợp lệ và mốc ổn định mới |
| Màn key/đăng nhập/OTP/ngân hàng, nháp/note nhớ, nội dung riêng tư người dùng đánh dấu | Không tự gửi. Màn do Live Assistant sở hữu dùng trạng thái nội bộ + bảo vệ màn hình/recents; màn app khác chưa có cơ chế chứng minh thì không cho vào phạm vi thử đầu |
| App dùng FLAG_SECURE/khung đen hoặc không capture được | Không tìm cách vượt chặn. Không suy “ảnh đen = an toàn”; bỏ khung lỗi/không rõ |
| Toàn màn hình, bàn phím, overlay/thông báo chứa bí mật | Mặc định chặn observe; chỉ mở phạm vi khác sau quyết định owner và kiểm thiết bị riêng |
| Khóa máy, mất/thu hồi MediaProjection, service chết | Tắt observe, xóa quyền nguồn trong phiên/cache RAM; không dùng lại ảnh cũ hay permission token cũ |

M2 chỉ lọc **chữ** trước tóm tắt, không che được mật khẩu/OTP trong JPEG. Prompt “không đọc bí mật” chỉ giảm lời nói, không ngăn ảnh đã gửi. OCR cục bộ/che vùng có thể là nghiên cứu sau, không làm bằng chứng sạch ảnh ở lát đầu. Có thể đề xuất vùng cắt do người dùng chọn, nhưng đó là phạm vi mới cần owner chọn, không tự triển khai.

### 5a. Bằng chứng cần có trước khi mở gửi tự động

Chọn một app chỉ là **điều kiện cần**. Trước POST phải có snapshot quyền/nguồn cùng `source_epoch`, visibility và ID khung; nguồn/permission thay đổi giữa kiểm và ghi body phải hủy admission chưa gửi. Trước phát kiểm lại cùng phiên/nguồn; kết quả cũ không được nói muộn. Không suy package từ ảnh, không suy an toàn từ thiếu cờ báo lỗi.

- Frontend phải ghi rõ API/trạng thái nào chứng minh nguồn một app trên SDK/A06 và điều gì API **không** chứng minh. Có fixture callback thiếu/sai/stale và instrumentation chuyển app/rotate/ẩn/thu hồi; mất bằng chứng → không gửi.
- Bật observe có xác nhận riêng: tên/phạm vi nguồn, ảnh tự gửi ShopAIKey khi đổi, im vẫn tốn tiền; quyền chụp của Android không thay xác nhận này. Đổi nguồn/restart phải bật lại.
- Lát đầu chỉ trình xem **fixture không riêng tư**, ID/ảnh đã ghim. Không mở nội dung thật chỉ vì app nằm trong allowlist. Trước nội dung thật phải có cơ chế đáng tin để chặn màn đăng nhập/key/OTP/ngân hàng/note **trước** POST, kể cả chuyển màn ngay sau kiểm; chưa có thì tiếp tục fixture-only/off.
- Negative tests đòi 0 write-body/POST ở mọi ca nhạy cảm/không rõ phạm vi, không chỉ “TTS im”. Gồm bàn phím, overlay, notification, khóa máy và callback tới muộn. M2 không che JPEG; classifier qua mạng không được dùng để quyết định có gửi ảnh hay không.
- Lead/PO/QA đọc evidence trước khi xin owner mở phạm vi thật. Không tuyên bố loại được mọi lớp nổi/màn nhạy cảm từ API chưa kiểm; mọi giới hạn phải hiện trong đề nghị GO.

Duy trì foreground notification và nút Dừng chia sẻ/Dừng phiên theo cơ chế sẵn có. Kiểm lại trình tự xin phép/lifecycle của service trên API/thiết bị mục tiêu ở lát A5-O3; tài liệu này dựa code repo, không truy cập tài liệu mạng hay chạy máy. Một lần đồng ý cũ không được dùng như quyền vĩnh viễn. Người dùng tạm dừng nhìn phải thấy trạng thái quan sát đã tạm dừng, không chỉ tắt hiển thị preview.

Dữ liệu: JPEG/thumbnail/nhãn raw chỉ RAM trong cửa sổ xử lý, không lưu lịch sử ảnh/file/telemetry ảnh/OCR/base64. Chỉ giữ khung hiện hành và neo cần so, giải phóng khi đổi nguồn/tắt; transport có thể còn giữ buffer đã gửi tới lúc drain, không hứa thu hồi ảnh đã tới shop. Dấu chống lặp dùng HMAC trong kho riêng, hạn 60 phút. Sổ tiền và dữ liệu quota có vòng đời riêng theo mục 5b; hết hạn HMAC không xóa request, tiền giữ chỗ hay pending. HMAC chỉ giảm khả năng đoán nhãn, không bảo đảm vô danh. Đây là schema cần review, chưa cài. File/DB trong files riêng0700/0600, không backup/export raw ảnh. Log chỉ mã bỏ ca/nhóm/hồ sơ/seq/ngưỡng/thời gian/token/tiền; không nội dung nhãn/câu/ảnh nhạy cảm. Xem/xóa lịch sử tiền không đồng nghĩa xóa ảnh ở nhà cung cấp.

### 5b. Dữ liệu, thời hạn và dọn

| Nhóm | Trường được phép / nơi giữ | Thời hạn và hành vi dọn |
|---|---|---|
| Ảnh/thumbnail/nhãn/câu raw | RAM đang xử lý, không file/log/backup | Bỏ cache/candidate khi tắt/đổi nguồn/quyền; buffer request đã gửi chỉ giải phóng sau transport kết thúc, không thu hồi ảnh ở shop |
| Dấu chống lặp | HMAC ảnh/nhãn, profile/source-scope, mốc wall/mono; kho riêng app | Chỉ dùng chống lặp 60 phút. Hết hạn không được làm sống lại khi lùi giờ; dọn khi app mở lại và khi app đang chạy. Không hứa xóa đúng phút nếu app tắt. HMAC vẫn là dữ liệu có thể liên kết, không vô danh tuyệt đối |
| Nhóm/quota quan sát | ID nhóm, mốc xem/nói/kết thúc/xin khung, trạng thái, liên kết request; không nhãn raw | Tính theo cửa sổ 60 phút nhưng **không xóa đồng loạt sau 60 phút**. Chỉ có thể dọn row quota đã hết vai trò kiểm trần, không hold/pending/liên kết cần đối soát, theo chính sách lưu đã review |
| Ledger tiền và reserve/unknown/pending | ID request/run/nhóm, ngày/giờ, reserved/actual/status, nguồn/giá ghim | Kế thừa chính sách sổ tiền hiện hành. Bản này không đặt TTL/xóa sổ tiền mới. Pending/unknown không tự mất vì dấu chống lặp hết hạn, sang ngày hoặc restart; giữ đủ tiền đến khi có quyết toán/bằng chứng được duyệt |
| Báo cáo kiểm thử | Chỉ metadata/fixture, SHA/provenance | Lưu theo quy trình evidence của team, không chép nguồn cá nhân. Không chung chức năng “xóa dữ liệu chống lặp” |

Trước O2/O3 phải chốt schema và danh sách trường theo từng nhóm. Tác vụ cleanup chỉ tác động nhóm được giao; test giả lập hết 60 phút/restart/lùi giờ/xóa HMAC phải chứng minh ledger/pending và quota còn hiệu lực không bị giảm. Xóa toàn bộ dữ liệu app ở hệ điều hành là thao tác ngoài khả năng giữ ledger của app; không coi đó là cách hợp lệ reset quỹ/GO.

## 6. Các lát nhỏ và kiểm chứng

| Lát | Phạm vi và đầu ra | Kiểm bắt buộc trước lát sau |
|---|---|---|
| A5-O0: contract | Chốt AO1–AO5, bảng trạng thái/nguồn/quyền/quota, PO copy; cờ off | Review lead/PO/frontend/voice, chưa model |
| A5-O1: policy thuần | Candidate, stable/threshold/TTL/cooldown, reset, parser JSON; mặc địnhoff | Vector Python PC→Kotlin: biên799/800,99/100,2499/2500,1999/2000ms; candidate-ref sai/thiếu/bool, đổi epoch/size; cùng ảnh và cursor; fake clock, không sleep nghiệp vụ |
| A5-O2: ngân sách | Nhóm quan sát/hold/quota gắn ledger/run, schema migration | JVM transaction đồng thời hỏi/nhớ/observe;12/6/24,400/7000/5000/GO,0đ vẫnquota,duplicate/cancel/unknown/reboot/lùi giờ; instrumentation SQLite A06 với slot riêng, chưaAPI |
| A5-O3: nguồn Android | MediaProjection lifecycle, nguồn được phép, quyền riêng tư trước POST, metadata neo | Fake callback + instrumentation: thu hồi/ẩn/resize/rotate/khóa/service chết, nhạy cảm/overlay/đổiapp/tắt nhìn →0 POST; không ảnh cũ; RAM cleanup. ChưaGOthiết bị từ bản kế hoạch |
| A5-O4: nối giả | 1request JSON, không hedge/retry; fullgate trước reserve/key/write/TTS; nhường hỏi đáp | HTTP/TTS giả, EOF/usage muộn, hủy lặp, lỗiảnh/JSON, quota khi im/lỗi, history chỉ Xong; không key/net thật; cờ off tương đương hỏi đáp cũ |
| A5-O5: đo có GO | OBS-A Android với nguồn fixture trong phạm vi đã duyệt; 40 ca trải nhiều cửa sổ giờ | Plan/giá/cap riêng và slot A06/key;20 ca nên nói + 20 ca nên im qua lịch mục 6a; mục tiêu ≥18/20 và 20/20, âm đầu thật ≤6 s từ đủ điều kiện; phiên liên tục ≥60 phút kiểm quỹ/nhịp theo L-38. Đo pin/nhiệt/lấy ảnh/TTS/nhường lời; đối soát ±10%, pending/unknown minh bạch; không suy nghe loa từ callback |

Các lát O1/O2 có thể làm offline sau lead giao mà không mở nguồn thật; O3/O5 phụ thuộc câu trả lời owner và slot. Không lập GO hoặc tự tăng cap để đủ 40 ca. Nếu gate tiền/phạm vi chặn thì ghi UNRUN và nguyên nhân; không retry/ngầm thay ảnh để lấy số đẹp.

## 6a. Lịch nghiệm thu không vượt quota

40 ca cần 40 nhóm/request khi mọi ca đủ điều kiện; **không thể hoàn tất trong một giờ** với trần 12/giờ, và 20 ca cần nói còn chịu 6 lần/giờ. Không tăng quota hoặc đổi phiên/xóa DB để ép đủ mẫu.

Đề xuất lịch minh họa: **4 cửa sổ**, mỗi cửa sổ 10 ca (5 nên nói + 5 nên im, xen kẽ). Dành một slot ít nhất 6 phút/ca; cửa sổ sau bắt đầu không sớm hơn phút 66/132/198 kể từ slot đầu, và chỉ khi guard thời gian/quota/tiền thực tế cho phép. Slot cuối dự kiến phút 252; còn thời gian drain/settle. Đây là lịch tối thiểu dự kiến, không hứa kết thúc đúng giờ nếu request/nói/guard bị trễ. Mốc nghỉ 60/180 s tính từ sự kiện thực, không lấy lịch để bỏ qua guard.

Giữ app/ledger liên tục; ít nhất một đoạn **≥60 phút liên tục** (có thể 66 phút đầu của lịch trên) đo quỹ/nhịp, không reset. Các biên 12/6/24 và hủy/timeout phải kiểm fake trước; khi đo thật, ca bị cổng chặn ghi UNRUN, không tự retry hoặc tính là “im đúng”. Nếu không đủ 20+20 hợp lệ thì chưa đạt, lead quyết plan bù riêng.

GO sau này phải ghim thứ tự 40 ca/nguồn fixture/hồ sơ, thời gian dự kiến, số request kể cả mồi nếu có, trần theo giá thật và slot key/A06. Không thêm mồi ở bản này. Với giả định mỗi request lọt hold 20đ, 40 request giữ tối đa 800đ mới cho LLM; đây **không phải cap đã duyệt** và không thay cổng 400đ/giờ, 5000đ/ngày, 7000đ/giờ, RunBudget/team. Giá/payload vượt 20đ vẫn UNRUN, không đổi ảnh âm thầm.

Mốc ≤6 s là đủ điều kiện → tiếng đầu thật ở loa/thiết bị đo đã thống nhất. Callback TTS/chữ đầu chỉ là mốc thành phần, không thay bằng chứng âm thật. Báo quota, lượt im/lỗi/hủy, pin/nhiệt, pending/unknown, usage sau drain và đối soát ±10%; không suy đạt khi chưa có dữ liệu.

## 7. Câu hỏi owner (lead gom; chưa có câu nào được coi đã duyệt)

- **AO1 — phạm vi ảnh:** đồng ý lát đầu chỉ một ứng dụng được chọn và kiểm được, không tự gửi toàn màn hình? Nếu nền tảng/thiết bị không xác minh phạm vi, giữ tính năng tắt hay chọn vùng cắt thủ công ở một lát riêng?
- **AO2 — dữ liệu nhạy cảm:** ứng dụng/nội dung nào được phép thử? Đề xuất chỉ fixture rồi danh sách nguồn owner cho phép, loại đăng nhập/OTP/ngân hàng/note/key; xác nhận rằng ảnh được gửi shop, không chỉ phân tích trong máy. Không hứa tự phát hiện mọi màn nhạy cảm.
- **AO3 — tần suất/quỹ/ảnh:** kế thừa12 xem/6 nói/24 khung,60/180 s,400đ trong 7000đ giờ, LLM hold 20đ và TTS offline 0đ? Với ảnh lớn reserve có thể 27,30đ như bảng: chấp nhận bỏ ca, hay xin thiết kế hold/giới hạn ảnh mới? Chưa tự nới.
- **AO4 — mức chủ động:** một câu ≤12 từ, không chen; tắt nghe cũng tắt quan sát; mỗi phiên phải bật lại. Giữ gợi ý kẹt chỉ khi đo được 90 s đúng PC, nếu chưa đo thì im?
- **AO5 — nghiệm thu và lưu:** đồng ý bộ 40 ca qua nhiều cửa sổ giờ, kèm một đoạn liên tục ≥60 phút theo mục 6a? Dấu chống lặp hết hạn sau 60 phút; sổ tiền/pending giữ theo chính sách riêng mục 5b, không lưu ảnh/nhãn raw. Điều kiện nào cho phép bật ngoài fixture sau nghiệm thu? GO trả tiền vẫn riêng.

Phụ thuộc riêng: frontend sở hữu capture/UI/nguồn; voice sở hữu nhường lời/TTS; brain sở hữu policy/parser/gate; QA oracle/fixture/đối soát; PO riêng tư/copy. Không đổi file các owner từ tài liệu này.

Đóng góp ý PO 641737c5 ở mức tài liệu: 5a (chứng minh nguồn/ảnh trước POST), 5b (tách hạn HMAC/quota/ledger), 6a (lịch 40 ca). Chưa chứng minh Android runtime, chưa owner trả lời AO1–AO5, chưa GO.

Kiểm tài liệu v2: 11 liên kết nội bộ tồn tại; lịch minh họa có 40 ca (20 nên nói/20 nên im), ca cuối phút 252. Đếm bảo thủ cả hai đầu cửa sổ 60 phút theo mốc dự kiến: tối đa 10 lần xem và 5 lần nên nói. Đây là kiểm số học lịch, không chứng minh thời điểm bắt đầu nói thực tế; cổng quota dùng sự kiện thật vẫn bắt buộc.
