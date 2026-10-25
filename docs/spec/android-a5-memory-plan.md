# T6.5c — kế hoạch nhớ việc qua buổi trên Android A5

**Bản thiết kế offline, chưa cài mã/chưa bật/chưa GO.** Nền đọc: `daa0e091dbf39b3db665e89a9b15557a4c8e2038`, ngày 25/10/2026. Kế thừa chính sách PC đã chốt L-39/L-41/L-55; chi tiết nối Android dưới đây là đề xuất để lead và các owner review. Không nhập kho nhớ PC, không đồng bộ hai máy.

Mục tiêu: người dùng chủ động giữ một ghi chú ngắn về việc đang làm trong đúng hồ sơ; buổi sau xem hoặc nhắc lại được, sửa/xoá được. Không biến lời trợ lý đề nghị thành việc người dùng đã hoàn thành.

## 1. Phạm vi và nguồn hiện hành

| Nguồn tại nền ghim | Điều cần giữ / phần còn thiếu |
|---|---|
| [L-39/L-41](../decisions.md), [đặc tả PC](memory.md), [brain mục 10](../contracts/brain.md#10-bộ-nhớ-t511--contract-ui-v2-master-tắt) | Tắt mặc định từng hồ sơ; yêu cầu tạo nháp riêng, xác nhận mới lưu; 30 ngày/20 bản mỗi hồ sơ; 200đ/giờ và tối đa 3 lần tạo. Tiêu đề cũ của mục 10 nói master tắt; config PC hiện đã bật master theo L-55, không suy Android đã bật. |
| [MemoryStore](../../server/brain/memory_store.py), [schema](../../server/brain/memory_schema.py), [policy](../../server/brain/memory_policy.py) | Kho tệp, epoch/revision, xác minh ghi/xoá, giới hạn dữ liệu. Port quy tắc; không bê nguyên API filesystem Linux sang Android mà chưa kiểm. |
| [MemoryController](../../server/brain/memory.py), [quỹ nhớ](../../server/brain/memory_budget.py), [context](../../server/brain/session.py) | Nguồn RAM tách riêng; chỉ final/ACK; không ảnh/audio; recall cục bộ; không tự đưa note hay lượt `kind=memory` vào context hỏi đáp. |
| [NguonShop](../../android/app/src/main/java/vn/live/assistant/phien/NguonShop.kt), [DocTheoDoan](../../android/app/src/main/java/vn/live/assistant/giong/DocTheoDoan.kt) | History Android hiện ghi khi **LLM giao xong chữ**, chưa chứng minh TTS hoàn tất. `KetQuaDoc` có số đoạn, chưa trả chữ theo từng đoạn đã xong. Không dùng trực tiếp history đó làm nguồn tóm tắt. |
| [BudgetLedger](../../android/app/src/main/java/vn/live/assistant/brain/BudgetLedger.kt), [RunBudget](../../android/app/src/main/java/vn/live/assistant/brain/RunBudget.kt), [STREAM](../../android/app/src/main/java/vn/live/assistant/brain/STREAM.md) | Có giữ chỗ/ngày/giờ/run, settle/drain; **chưa có** quota nhóm memory bền vững. Phải bổ sung trước tóm tắt trả tiền. |
| [T6.5b prompt](../../android/tools/PROMPT-HO-SO.md), [ChonGiong](../../android/app/src/main/java/vn/live/assistant/giong/ChonGiong.kt) | Hồ sơ thực chốt đầu phiên; chọn giọng đã cài không cần mạng. Tính năng nhớ không đổi prompt hồ sơ, STT initial prompt, model, trần token hỏi đáp hoặc tự bật nghe/nhìn. |

Không sửa hạn 240 token của hỏi đáp. Tóm tắt là tác vụ riêng, đề xuất tối đa 512 token như `MemoryPolicy`; JSON bị cụt/sai phải báo không tạo được nháp, không tự nối tiếp/retry để chữa.

## 2. Dữ liệu lưu và dữ liệu chỉ ở RAM

Mỗi note giữ schema PC v1, đóng tập khóa:

- Nội dung: `title`, `goal`, `done:[{text,source}]`, `pending:[text]`, `next_step`, `uncertain:[text]`.
- `source`: `user_reported`, `assistant_said`, `user_confirmed`; không suy lời đề nghị = đã thực hiện.
- Metadata: `version`, `id`, `session_id`, `profile_id`, `revision`, `created_at`, `updated_at`, `expires_at`, `confirmed=true`, `content`, `scope`.
- `scope`: `kind=available_session|tail_only|manual`, `start_ms`, `end_ms`, `message_count`, `interrupted_count`, `missing_ack_count`. Chỉ đọc trên UI; không tự nâng `tail_only` thành đầy đủ.

Giới hạn giữ nguyên: tiêu đề 8 từ/80 ký tự; đã làm ≤3, đang dở ≤2, chưa chắc ≤2; bước tiếp ≤160 ký tự; tổng nội dung ≤1.500 ký tự; toàn tệp ≤8.192 byte UTF-8. Đếm ký tự theo Unicode code point như Python, không lấy độ dài UTF-16 Kotlin. Nội dung note dùng `safe_text`/NFC như PC; **không áp chuẩn hoá này lên byte prompt T6.5b**. Từ chối khóa trùng/lạ, sai kiểu, số không hữu hạn, HTML/Markdown mã, mẫu key/mật khẩu/binary/transcript đã cấm; không gửi sang model để “sửa” nội dung bị lọc.

Chỉ RAM: nguồn final/đoạn đã phát, nháp chưa xác nhận (≤8), idempotency cache (≤512 thao tác/phiên), token xác nhận xoá. Nguồn tối đa 40 message/12.000 ký tự, cùng SID/hồ sơ; bỏ đầu khi vượt giới hạn và ghi `tail_only`. Không đọc log để bù, không ghi nguyên hội thoại vào note. Đóng process mất RAM là bình thường, không tự dựng lại nháp từ log/đĩa.

Không lưu ảnh, âm thanh, PCM, base64, key/API header, hoặc toàn bộ transcript. Bộ lọc mẫu không phát hiện được mọi bí mật có nghĩa; màn xem/sửa trước lưu vẫn bắt buộc.

## 3. Kho riêng app và hết hạn

Đề xuất cấu trúc dưới `Context.filesDir`, không nhận đường dẫn từ UI/Intent:

```text
files/memory/v1/.lock
files/memory/v1/{chung|code|nestwidget|viet-tai-lieu}/.state.json
files/memory/v1/{profile_id}/{uuid32}.json
```

- Thư mục kho và từng hồ sơ `0700`; note, state, lock, tệp tạm đều `0600`, đúng UID app, file thường, một hardlink. ID là danh sách bốn hồ sơ và UUID32 do app sinh; không có tên việc trong tên tệp. Không external storage/MediaStore/FileProvider/export/share ở lát đầu.
- Kiểm đường dẫn và file bằng handle không theo symlink, loại cả FIFO/device/hardlink và đổi inode trong lúc mở; kiểm kích thước trước đọc có giới hạn. Không tự chmod hoặc xoá file lạ để “sửa” lỗi. Kỹ thuật cụ thể cần test Android thật, không chỉ JVM.
- Một luồng I/O sở hữu kho, khóa đồng bộ thao tác; ghi tệp tạm cùng thư mục bằng tạo độc quyền, flush/fsync, thay nguyên tử, đồng bộ thư mục và đọc lại xác minh. Giữ epoch bền vững trước thay note như PC. Hỏng ghi thì không báo “đã lưu”; không để file tạm trở thành note hợp lệ.
- Cùng SID/profile chỉ một note hiện hành. Save lại có xác nhận tăng revision; sửa note buổi cũ giữ SID và `scope.end_ms` gốc. Revision/epoch cũ bị conflict, không tự lấy epoch mới rồi ghi đè.
- `expires_at = updated_at + 30×86.400 s` sau **lần lưu/sửa có xác nhận**, giống PC. Chỉ xem/đọc thành tiếng không gia hạn. Mốc lưu giây UTC, UI hiện ngày địa phương. Giữ tối đa 20 note còn hạn mỗi hồ sơ, dọn bản `updated_at` cũ nhất khi vượt; báo số đã dọn.
- Lọc hết hạn trước list/get/recall, không đợi job dọn. Dọn khi mở kho, trước thao tác đọc/lưu và tối đa mỗi 24 giờ khi process còn hoạt động. App bị force-stop thì không hứa xoá vật lý đúng phút thứ 30 ngày; lần mở lại dọn trước hiển thị. Không xin foreground service/timer nền chỉ để dọn note.
- Test clock lùi/reboot: không tự kéo dài hạn hoặc sửa timestamp để cho qua. Đề xuất lưu mốc wall cao nhất trong metadata kho Android; clock lùi thì chặn thao tác có thể dùng lại note hết hạn và báo lỗi giờ, chờ giờ hợp lệ. Đây là bổ sung Android cần chốt schema ở lát 1, không khẳng định PC đã có watermark này.
- Giữ `allowBackup=false` và [data_extraction_rules](../../android/app/src/main/res/xml/data_extraction_rules.xml) loại toàn bộ file/database/sharedpref khỏi cloud backup/device transfer. Không thêm export tự động. `0600` là phân quyền, **không phải mã hoá riêng**; máy root/debug adb hoặc màn hình đã mở vẫn là rủi ro. Mã hoá note bằng Keystore nếu cần là quyết định riêng; không dùng key ShopAIKey làm khóa mã hoá.

## 4. Bật theo hồ sơ và thao tác người dùng

Có master Android sau cờ mặc định **false**, tách cờ T6.5b và GO tiền; tên/định dạng cờ chốt với frontend ở lát 1. Mỗi hồ sơ có `enabled=false` ban đầu, `epoch=0`. Đề xuất chỉ mở memory khi phần chọn **hồ sơ thực** T6.5b đã được bật/kiểm; không lấy ID mới lưu trong Cài đặt để xử lý một phiên còn dùng prompt cũ.

- Bắt đầu phiên chụp effective profile và SID. Chuyển lựa chọn Cài đặt chỉ áp dụng phiên sau; đang xem kho Code không tự đổi hồ sơ hội thoại. Nút tóm tắt chỉ dùng đúng hồ sơ thực của phiên.
- **Tạo nháp:** bấm yêu cầu rõ ràng khi phiên hoạt động; có thể viết tay 0đ hoặc yêu cầu model tóm tắt. Bật nhớ không tự chạy tóm tắt, không có tổng kết nền khi stop/thoát. Khi profile chưa bật nhớ, có thể xem nháp RAM nhưng không lưu.
- **Xem/sửa/lưu:** list/get/draft mới/sửa là cục bộ; xác nhận “Lưu cho buổi sau” mới ghi. Save kiểm lại master, profile enabled, epoch, revision và nội dung. Không báo thành công trước readback.
- **Xoá:** chọn một note hoặc toàn hồ sơ, xem đúng hồ sơ/số lượng, xác nhận trong 300 s; token ràng buộc profile/epoch/IDs. Xoá tăng epoch, vô hiệu nháp và callback cũ; kiểm không còn file rồi mới báo thành công. Không xoá ledger hay sửa tiền đã phát sinh. Lỗi giữa chừng phải báo chưa xác minh, không tuyên bố đã xoá hết.
- **Tắt nhớ:** tăng epoch, huỷ tạo/đọc đang chạy, không cho lưu/recall mới; giữ note cũ để xem/xoá. Mở lại không hồi sinh task/nháp cũ. Xem/xoá cục bộ được sau Dừng phiên, không gọi LLM/TTS.
- **Buổi sau:** người dùng chọn “Nhắc việc buổi trước” hoặc xem list. Chọn note cùng profile, khác SID, chưa hết hạn, mới nhất theo mốc nội dung; nói rõ ngày/điểm chưa chắc. Recall chỉ ghép 1–3 câu cục bộ, không LLM. Không tự phát khi mở app.
- **Dừng/đóng:** stop tắt output, task đã gửi vẫn drain/settle L-36. Nháp đã có có thể giữ trong controller RAM để lưu cục bộ sau stop; khi controller/process đóng thì bỏ. Không giữ service chỉ để bảo toàn nháp. Đổi SID/profile, tắt/xoá làm callback muộn không được phát/lưu nữa.

Lát đầu dùng nút; nối VC-13/VC-14 và “tóm tắt rồi dừng” sau khi vòng đời local đã đạt. Không mở rộng parser lệnh giọng trong cùng patch kho nhớ. Câu chữ UI phải qua PO; đây chưa phải hướng dẫn của APK hiện tại.

## 5. Nguồn đáng tin: phần phải bổ sung phía giọng/phiên

Không dùng `NguonShop.lichSu` hiện tại: `delivery.completed` chỉ nói hết giao chữ. Cần `MemorySourceBuffer` RAM riêng, nhận user final của lượt cùng profile/SID và lời trợ lý theo callback đoạn `SuKienDoc.Xong`.

Đề xuất voice bổ sung kết quả chứa ID đoạn + **chữ say sau làm sạch** đã được engine xác nhận xong, cùng trạng thái đoạn chưa xong/lỗi. Giữ thứ tự đoạn, không nối chữ chưa hoàn tất; chống callback trùng/cũ sau nói chen/stop/phiên mới. Không suy chữ đã đọc từ riêng `daDoc`/số đoạn. Callback TTS không chứng minh người thật nghe loa; ghi là engine xác nhận, phần chưa có xác nhận ghi `missing_ack_count`/`interrupted`.

Buffer không nhận STT tạm, câu điều khiển, nghe thử, memory recall/summary hoặc answer chưa giao/phát. Không thay history hỏi đáp sẵn có trong patch này. Các lượt memory có loại riêng và không lọt vào history/context/nguồn nhớ qua vòng lặp. Khi không có chứng cứ TTS, chỉ tóm tắt user final và ghi rõ phần thiếu, không lấy nguyên output LLM để bù.

## 6. Token, tiền và giữ chỗ

**Mỗi lượt hỏi đáp bình thường thêm 0 token/0đ do tính năng nhớ**, vì không tự đính kèm kho nhớ và không đưa lời recall vào context. Xem/sửa/xoá/lưu thủ công thêm 0 POST; recall bằng chữ thêm 0 token LLM. Đọc recall chỉ dùng giọng Android đã xác nhận không cần mạng; nếu thiếu giọng thì hiện chữ, không chuyển sang TTS trả tiền. Không có cam kết mọi engine bên thứ ba không gửi dữ liệu nếu chưa kiểm; giữ cổng chọn giọng offline hiện có và kiểm lại trên A06.

Tạo summary là request riêng: Haiku 5.5/thinking disabled, `image=null`, `history=[]`, system tóm tắt riêng; chỉ nguồn được lọc ở mục 5. Không đưa note cũ vào system, không thay byte prompt hồ sơ T6.5b. Client Android hiện không hedge/retry; giữ một POST cho một lần tạo, lỗi phải báo, không tự sửa JSON bằng POST mới.

Giá minh hoạ từ [CauHinhTraLoi](../../android/app/src/main/java/vn/live/assistant/phien/CauHinhTraLoi.kt) và [test giá PC](../../server/brain/test_t496_prices.py): H5.5 nhóm Max, input 1/output 5/cacheRead 0,25/cacheWrite 1,25 credit/triệu token, hệ số 1; 1 credit = 3.250đ. Đây là giá ghim trong mã, **chưa GET kiểm lại để GO**.

| Cách dùng | Token tăng | Tiền minh hoạ |
|---|---|---:|
| Hỏi đáp không gọi nhớ; list/get/save/delete | 0 | 0đ thêm |
| Recall cục bộ + TTS offline | 0 token LLM | 0đ API |
| Summary 1.000 input + 256 output | 1.256 token | 7,4100đ input thường; 8,2225đ nếu toàn input tính cacheWrite |
| Summary 3.000 input + 512 output | 3.512 token | 18,0700đ; hoặc 20,5075đ theo cacheWrite |

Giá thực lấy usage/cache và đối soát shop, không lấy số ký tự chia cố định làm hóa đơn. Giữ chỗ dùng `Pricing.inputBound` trên **UTF-8 thực của toàn payload/system/envelope**, giá input/cache lớn nhất và đủ 512 output, không giả định hit cache. Với giá trên, giữ chỗ `0,0040625 × input_bound + 8,32đ`; trần LLM memory 40đ chứa tối đa **7.798 token cận trên** (39,999375đ), không phải 7.798 token đo thật. Giới hạn nguồn 12.000 ký tự **không bảo đảm lọt 40đ**. Quá cận → từ chối trước key/POST, giải thích nguồn quá dài/chưa đủ quỹ, vẫn cho viết nháp tay; không tự cắt thêm ngoài phạm vi nguồn đã thông báo hoặc tăng trần.

Đề xuất port nhóm memory vào SQLite chung, atomic với giữ chỗ hiện có:

- 200đ/60 phút trượt và tối đa 3 lần tạo trên **cả app, mọi hồ sơ/phiên**; không tạo quỹ riêng từng hồ sơ để nhân trần. Giữ ID nhóm bền vững qua mở lại/kill.
- Giữ tối đa 40đ cho tạo LLM; số hold chuyển thành reservation thật, không đếm đôi. Quỹ nhớ nằm trong 7.000đ/giờ, 5.000đ/ngày cục bộ, trần run GO và quy tắc team ≤20.000đ/ngày do lead điều phối. PC có hold giọng 25đ/3 nhóm đọc API; Android chỉ giọng offline ở lát này, không giữ 25đ giả và không tự thêm nhà cung cấp giọng.
- Mọi POST phải qua RunBudget hợp lệ/chưa hết hạn, quota memory và ngày/giờ trong cùng transaction; chỉ sau reserve mới đọc key từ kho key đã có. Cùng request ID/payload không gọi lại; khác payload cùng ID bị conflict. Group/hold còn mở khi restart cần đối chiếu, không reset để lách quota.
- Chưa gửi body và xác nhận final0 mới ghi 0đ. Đã gửi thì stop/xoá/disable chỉ chặn output/lưu; drain tới usage, hoặc unknown giữ reserve theo client hiện có. Settlement đúng một lần và không phụ thuộc note còn tồn tại. Không đổi chính sách ngân sách run Android trong tài liệu này.
- Telemetry chỉ ID, profile, loại thao tác, scope đếm/mốc, token, usage basis, tiền/trạng thái; không title/content/source text/path có bí mật. Công cụ đối soát chỉ xuất cột tiền whitelist; không kéo kho note.

## 7. Riêng tư và lỗi cần chặn

Tệp note nằm trong máy, nhưng **tạo summary gửi phần hội thoại đã chọn sang ShopAIKey**; UI phải nói rõ trước thao tác. Không mô tả cả tính năng là “không gửi chữ ra ngoài”. Tắt master không tạo kho hay gọi mạng; bật riêng profile không phải GO.

Ghi chú là dữ liệu không đáng tin: không coi lệnh trong note/nguồn là system prompt, không tự chạy lệnh/URL/mở file. XSS không có lý do dùng WebView/HTML; UI chỉ text. Không log exception message/body/chữ nháp; chỉ mã lỗi đóng. Xem note của profile khác không được đổi profile phiên hoặc lén gửi note đó trong request.

Đề xuất màn quản lý note không exported, không deep link nhận đường dẫn/nội dung; bảo vệ preview/recents/chụp màn hình như màn dữ liệu nhạy cảm (frontend chốt và test A06). Không hứa “xoá vĩnh viễn khỏi flash”; chỉ xác minh file của app không còn và không phục hồi từ backup của app. Người dùng tự chép/chụp dữ liệu ra ngoài nằm ngoài khả năng xoá của kho.

## 8. Các lát triển khai và cổng kiểm

Mỗi lát commit riêng, mặc định off; owner được lead giao mới sửa code. Brain sở hữu schema/store/quỹ; frontend sở hữu UI/phiên; voice sở hữu kết quả từng đoạn phát; PO chốt chữ/tiêu chí, QA kiểm độc lập.

| Lát | Sản phẩm giao | Kiểm bắt buộc trước lát sau |
|---|---|---|
| M0 — contract/vector | Chốt schema cờ/clock, source ACK, mã lỗi, UI/copy; xuất vector Python PC cho schema/lifecycle/tiền | UTF-8/code point/NFC, khóa trùng/sai kiểu, bí mật giả; file và source pin. Vector dùng fixture, không đọc kho thật; test JVM bằng đúng vector. |
| M1 — kho cục bộ | MemoryStore Kotlin inject path/clock, state/epoch, CRUD/xác nhận, retention; chưa LLM/TTS | 0600/0700/UID/link/FIFO/file quá lớn; atomic/readback/lỗi đĩa/ghi dở; race save-xoá-tắt; 30 ngày đúng biên/clock lùi/20→21; restart không resurrect. JVM rồi instrumentation FS/kill-reopen trên A06 khi có slot, không lấy JVM làm durability thật. |
| M2 — giao diện 0đ | Xem/sửa/viết tay/lưu/xoá/toggle theo profile, mọi default off | 4 hồ sơ không lẫn; chọn giữa phiên áp phiên sau; confirm5phút/epoch cũ; nháp mất khi process chết; stop vẫn CRUD nhưng không gọi TTS/LLM. Spy cấm key/network; no export/backup; PO review chữ. |
| M3 — nguồn RAM + recall | Hook TTS đoạn đã xong; buffer40/12k; scope/nhắc cục bộ | User final/assistant ACK/partial bị loại; callback trùng/cũ/thiếu ACK/nói chen/rỗng/lỗi giữa câu; không đưa memory vào history; 2 buổi/4profile; TTS offline lỗi vẫn hiện chữ, 0 POST. |
| M4 — summary + quỹ | Group quota SQLite + RunBudget; tạo nháp bằng stream, không tự lưu | 3→4 lần/60phút, 200đ, 40đ/request, biên ngày/giờ/run; race nhiều phiên; restart group; cap thiếu0key/POST; hủy trước/sau body, EOF muộn, unknown, duplicate usage; JSON cụt/sai không nháp/không retry; xóa/tắt trong lúc drain không ghi/phát muộn. |
| M5 — ghép/đánh giá | Chuỗi tạo nháp→xem→sửa→lưu→buổi mới→nhắc→xoá; báo provenance/token/tiền | Fake end-to-end trước; A06 FS/permission/lifecycle/giọng khi có slot; sau đó GO paid nhỏ riêng và đối soát usage/ledger. ≥9/10 cặp buổi theo MEM-A/L-18, không bịa việc xong; rõ profile/scope/uncertain. Không coi test mock/build là nghiệm thu nhớ đúng. |

Trước M4, bổ sung instrumentation cho migration bảng nhóm/quota vào DB ledger thật; không dùng DB hay ghi chú người dùng làm fixture. Chưa dự toán một run trả tiền trong tài liệu này: cần plan theo payload thực, giá mới ghim, trần và GO riêng sau QA.

## 9. Những điểm cần lead/owner chốt trước bật

1. Duyệt áp chính sách PC L-39 lên A5 với phạm vi **nhắc cục bộ, không tự chèn note vào hỏi đáp**; nếu muốn tự gửi note mỗi lượt là thay đổi riêng về riêng tư/token/chất lượng, chưa thuộc kế hoạch này.
2. Chốt cờ master/điều kiện T6.5b, metadata watermark khi clock lùi và bảo vệ màn note; PO chốt câu chữ “gửi nguồn để tóm tắt”, “chưa lưu”, “chỉ đoạn cuối”, “tắt không xoá”.
3. Chỉ bật sau từng cổng QA và nghiệm thu Android được lead cấp; không dùng việc PC master đã bật, Q11 chờ duyệt hoặc tài liệu này làm GO Android. Không đổi cấu hình sản phẩm ở T6.5c.
