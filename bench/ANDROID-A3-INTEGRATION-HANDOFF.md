# Bàn giao ghép A3 Android — làm thay cho la-frontend

Ngày 24/10/2026, theo PO điều phối dự phòng 00:32. **Chỉ đọc mã ghim và viết
tài liệu; chưa nối model vào APK, chưa nghiệm thu Android, không phải GO.**
Lead/voice/frontend đang hết quota tới 02:10; PO không có quyền merge, duyệt
thiết kế hoặc cấp GO thay lead. Giữ HOLD API/GET/GPU/adb/thiết bị/cổng qua đêm.

## 1. Bốn bản ghim và APK sáng

| Thành phần | Hash đầy đủ | Bằng chứng và giới hạn |
|---|---|---|
| APK/UI sáng, `la-android-a3-ui` | `abba1e4dcfa2881ae953460dc34a9df2c79d0d5a` | Frontend ghi 00:03: 57 test, lint 0 lỗi, chưa cài; APK không INTERNET, câu trả lời mẫu. Không chạy lại trong bàn giao này. |
| Client brain cuối, `la-brain-android-a3` | `bb43909a05c26e6a5fd81b8dcc54868971412003` | QA `e5187553f3dab699f8f905a86d3f99d971b176af`: 125 JVM pass, ba P2 đóng. Không chứng minh HTTP/TLS/SQLite Android hoặc app ghép. |
| Bridge chữ→giọng, `la-android-voice-a3` | `6adae6b729976e1a35d86a1e1550b1ec67143223` | QA `37fa87d8b8be8ca322acb56ce41b06d6f99f0924`: full 45 JVM pass và một probe riêng pass. **Ngoài APK abba1e4**, theo lead 00:05. |
| Câu chữ Android | `dfe24e4a304b66699cc7d89e55c946280fda4ddd` | `docs/spec/android-ui-copy.md`, nhất là mục 4/5/6.1/6.2. Bảng mã khớp f6054e6; trạng thái P2 trong tài liệu là mốc trước bb43909. |

APK được frontend ghi SHA tiền tố **`08bb84c2…`** trong status và handoff; các
nguồn điều phối đã đọc chưa có đủ 64 ký tự. **Chưa xác minh SHA đầy đủ của tệp
APK trong lần bàn giao này.** Trước cài, người giữ slot phải đối chiếu commit,
SHA-256 đầy đủ, quyền và đúng tệp APK; không đoán phần còn thiếu hoặc dùng hash
Git thay hash APK. QA không đọc/build/cài lại artifact để bổ sung bằng chứng.

Runbook đã ghim trong abba1e4: `android/tools/a3-sang.md`, `pin-30p.sh`.
Lượt máy sáng là kiểm nghe/đọc/capture/khung nổi với **câu trả lời mẫu**, chưa
phải lượt model trả tiền. Theo bàn giao voice/lead 23:32, kết quả
`truc-tiep-20261023-233019.jsonl` **đã được kéo về 23:31, trước khi rút máy**
(status/lead-checks.md:593; status/la-voice.md:338, báo cáo 9115775 đã chấm s1).
Sáng voice xác nhận bản lưu và giữ dữ liệu app; không gỡ app hoặc cài đè trước
khi xác nhận. Đây là mốc bàn giao tài liệu, **chưa khẳng định backup đầy đủ**;
QA không đọc lại dữ liệu riêng hoặc dùng adb để kiểm chứng.

## 2. Checklist đã nối trong abba1e4 — chỉ xác nhận bằng source

Trong bảng, đường dẫn Kotlin rút gọn tiền tố
`android/app/src/main/java/vn/live/assistant/` tại hash abba1e4;
manifest là `android/app/src/main/AndroidManifest.xml`. “ĐÃ NỐI” nói về dây gọi
mã, không có nghĩa đã kiểm lại trên A06.

| Trạng thái | Đường đã nối | Điểm nguồn |
|---|---|---|
| ĐÃ NỐI | MainActivity, khung nổi, thông báo dùng chung PhienChung/TrangThaiPhien; Bắt đầu, Dừng, tạm dừng/tiếp tục nghe, Hủy câu trả lời | `MainActivity.kt:168`, `chup/KhungNoi.kt:51`, `phien/PhienChung.kt:33` |
| ĐÃ NỐI | Nhận dạng trên máy → PhienNghe → câu hỏi đã chốt → DieuPhien | `phien/PhienChung.kt:52`, `phien/DieuPhien.kt:112` |
| ĐÃ NỐI | Kiểm gói vi-VN, câu thử đầu xác nhận sẵn sàng, lỗi/Thử lại; khóa nhận dạng chung A2/A3 | `phien/PhienChung.kt:99`, `phien/DieuPhien.kt:128/138`; gói giong khớp nguyên source a4ae040 |
| ĐÃ NỐI | Chọn giọng offline, CongDoc/làm nóng → DocTheoDoan → máy đọc | `phien/PhienChung.kt:45`, `phien/DieuPhien.kt:171` |
| ĐÃ NỐI | **TraLoiMau**, không phải ShopMessagesClient | `phien/PhienChung.kt:63`; `phien/DieuPhien.kt:19–47/184–186` |
| ĐÃ NỐI | MediaProjection lấy khung/JPEG chất lượng 90 trong RAM; trạng thái capture báo lại phiên; Dừng chia sẻ độc lập micro | `chup/ChupManHinhService.kt:158–206`, `phien/PhienChung.kt:66–70` |
| ĐÃ NỐI | Foreground service microphone khi phiên chạy và có quyền; nút Dừng phiên trong thông báo | `phien/PhienChung.kt:77–79`, `phien/PhienService.kt:49–62`, manifest:39–42 |
| ĐÃ NỐI | Nhãn Bản thử nói rõ chưa nối model, ảnh chưa gửi đi | `phien/CauPhien.kt:94–96`, `MainActivity.kt:217–225` |

Phạm vi nguồn ảnh hiện là **CHUA_XAC_NHAN**: không suy một app/toàn màn hình từ
kích thước, tên track hay khung nổi. Câu cảnh báo theo ui-copy mục 5; chưa có
nguồn metadata để khẳng định. Half-duplex và thời gian chốt là bản thích nghi
PhienNghe; không lấy làm bằng chứng nói chen hoặc thời gian PC tương đương.

## 3. Checklist chưa nối — frontend tiếp tục sau review/duyệt phù hợp

| Trạng thái | Phần còn thiếu trong APK sáng | Điều kiện phải giữ khi ghép |
|---|---|---|
| CHƯA NỐI | ShopMessagesClient thay TraLoiMau trong NguonTraLoi | Một client/phiên, request ID/lượt rõ, dữ liệu copy trước gửi; hồ sơ Chung/Haiku 5.5/thinking tắt/**240 token**, không tự đổi cấu hình PC. |
| CHƯA NỐI | Bridge 6adae6b và callback hoàn tất/lỗi/huỷ | onText/completion/error cùng hàng đợi main, bỏ callback lượt cũ; không chỉ thêm onText mà thiếu onEnd/onError hoặc lý do hủy. |
| CHƯA NỐI | Phân biệt lỗi brain với lỗi máy đọc | Hiện `DieuPhien.kt:180` gom mọi `loi:` vào TraLoiLoi; `CauPhien.kt:80–82` báo lỗi giọng. Cần ánh xạ `loi:tra_loi_*` theo ui-copy 6.2, không biến lỗi model thành lỗi gói giọng. |
| CHƯA NỐI | Khung JPEG vào yêu cầu model | Có khungCuoi RAM trong service nhưng đường NguonTraLoi chỉ nhận câu chữ. Cần ảnh hiện tại/tuổi/xác nhận, xử lý thiếu khung, dừng/tạm dừng nhìn và xóa cache đúng contract. Không lấy dangChup/khung nổi làm bằng chứng model đã nhận ảnh. |
| CHƯA NỐI | Hủy/Dừng phiên đối với client thật | Ngừng giao chữ bằng stopDelivery; chặn request mới; vẫn drain/settle. Hủy lời không phải hủy khoản tiền. Các lý do điều khiển không biến thành lỗi shop hoặc tự retry. |
| CHƯA NỐI | Dịch vụ giữ app sống tới khi client dọn xong | PhienService hiện dừng khi phiên không còn chạy/không có mic; chưa chờ shutdown của client. “Đã dừng” phải theo trạng thái dừng thật, không dùng timer để giả sạch. |
| CHƯA NỐI | Giá, ledger SQLite, lịch sử và đối soát của phiên thật | Luôn bật 5.000đ/ngày, 7.000đ/giờ; reserved/unknown, khoản 0đ và mọi request bị bỏ đều còn dấu vết. SQLite mới compile/JVM RAM store, chưa instrumentation mở lại sau kill/reboot. |
| CHƯA NỐI | Cổng ngân sách từng GO/lần chạy | Client có trần ngày/giờ, enum GO chưa chứng minh gate GO runtime. Không coi --max-run-vnd trong proposal là tính năng đã có trên app. budgetReason hiện UNKNOWN, dùng câu quỹ chung. |
| CHƯA NỐI | Nhập/lưu/xóa key, nhãn phiên bản key, keyProvider từ Keystore | Chưa màn key/Keystore; không đọc hoặc đưa key thật qua adb/file/chat/log, không dùng hash hay mẩu key làm nhãn. |
| CHƯA NỐI | INTERNET, network_security_config, dataExtractionRules và câu riêng tư bản có model | Đây là thay đổi xin duyệt trong GO-request, chưa thực hiện ở abba1e4. Không tự thêm quyền hoặc bỏ lời cảnh báo “bản mẫu” trước khi đường thật đã nối. |
| CHƯA NỐI | Mốc và sổ xuất phục vụ A3/A4 | amDauMs hiện là callback engine, không phải âm loa; chưa có phép đo/đối soát Android thật. Cần nguồn ID/lượt/model/ảnh/usage/status/unknown và mốc đúng, không log hội thoại/ảnh/key. |

Quy tắc hiển thị đã chốt ở dfe24e4: chỉ nói “chưa gửi nên không phát sinh tiền”
khi **settlement NOT_SENT + FINAL + vnd=0** đồng thời đúng. Null không phải 0;
delivery lỗi/ngừng/rỗng không suy ra miễn phí. HTTP lỗi dùng http_error kèm
httpStatus, khác invalid_key của app; không hiện chuỗi exception/body/raw code.

## 4. Chuỗi hash để lead review/gộp khi trở lại

Đây là danh sách nguồn, **không phải yêu cầu PO merge hoặc chứng nhận bản ghép**.
Không lấy chỉ commit HEAD nếu thiếu cha, không gộp cả nhánh QA có lịch sử WIP.

1. **UI/APK mẫu giữ abba1e4** như bảng trên; không đổi APK sáng để âm thầm thêm
   model/bridge. Source giong tại abba1e4 khớp a4ae040 (đã đọc diff rỗng).
2. **Brain cùng nhánh A3, đủ chuỗi**:

   - `a56a659a251b4bd62c036fd4452805c029c8d225`: lõi BigDecimal/ledger/prompt.
   - `8104bc4e7c2176bc556615d0d2229ad2614db14a`: 36 vector v1 +38 vector v2.
   - `0f0a94854391a88379337e99b214c9c72d413799`: stream ban đầu.
   - `f6054e65a870e9e2a40833679b38446485ca955a`: V1/V2, mã đóng và SendPhase.
   - **`bb43909a05c26e6a5fd81b8dcc54868971412003`**: đóng ba P2; dùng bản cuối
     này, không dừng ở 0f0a948 hoặc f6054e6.

3. **Voice bridge riêng** `6adae6b729976e1a35d86a1e1550b1ec67143223`, cha
   `a4ae040437bcdf5829761bdd84c20b51f9761d73`; UI có bản sửa tương ứng nhưng
   chưa có bridge. Chờ lead chốt gộp và frontend nối callback/lỗi/lifecycle.
4. **Câu chữ** `dfe24e4a304b66699cc7d89e55c946280fda4ddd`; PO cập nhật phần
   ghi P2 còn chờ để phản ánh bb43909/QA, không đổi contract qua checklist này.
5. **GO-request 240** `7ada414dd7bf6c8267a366d1e6446b1bfbc2ef0a`, nhánh
   la-frontend-a3-go (`76c4671` → `648df21` đề xuất160 đã bị thay → `7ada414`
   giữ240 theo đính chính lead00:12). Đây là đề nghị chưa được chủ dự án duyệt,
   chưa cấp GO trả tiền hay slot A06.
6. **Bằng chứng QA đã có, không chạy lặp**:

   - Lõi: `dd34273d1b1991c4899bd3379b667e4de2353562`, 46 brain +4 capture JVM.
   - Module giọng: `06fb3a104e7b8e49445da4dcf6077fde575a4bcc`, 38 JVM.
   - Bridge: `37fa87d8b8be8ca322acb56ce41b06d6f99f0924`, full45 +1 probe riêng.
   - Stream: baseline `98f2eb94d58712f621f868762935b73e3e368753` **cùng**
     `e5187553f3dab699f8f905a86d3f99d971b176af`, full125 trên bb43909.

Lead tự đối chiếu phần nào đã gộp/cherry-pick vào main; checklist không tuyên
bố toàn bộ nhánh nguồn đã vào main hoặc APK mẫu đã trở thành APK có model.

## 5. Cổng trước GO — hiện còn CHƯA ĐỦ

- [ ] Chủ dự án duyệt bốn nội dung của GO-request 7ada414: INTERNET/đường ra,
  tự nhập key + Keystore, trần và quy trình usage, lượt thử. PO không duyệt thay.
- [ ] Lead review/gộp đúng chuỗi và chỉ định hash bản APK ghép mới. Giữ riêng
  APK mẫu abba1e4; có đủ SHA-256, nguồn build, quyền và kiểm riêng tư trước cài.
- [ ] Frontend nối hết các hàng CHƯA NỐI; kiểm giả trên bản ghép, rồi kiểm đúng
  thiết bị theo slot lead. Bàn giao source/JVM không thay cho bước thiết bị.
- [ ] Có instrumentation SQLite/mở lại sổ và phép đối soát Android; reserved và
  unknown không mất, không backfill/chỉnh lại dữ liệu G2 cũ.
- [ ] Có gate quỹ GO thực, lead chốt cap/run/headroom/giá/nhãn key, giữ trần team
  20.000đ và HOLD PC cùng key trong cửa sổ Android. **5 lượt/300đ hiện chỉ là đề
  xuất**, không phải quyền chạy hoặc chứng minh mức giữ chỗ đã đủ.
- [ ] Lead cấp GO ref và slot A06 riêng sau khi chủ dự án cắm lại; voice xác nhận
  bản lưu kết quả đã kéo trước khi rút máy và giữ dữ liệu app, không gỡ app/cài
  đè trước khi xác nhận. Chỉ app vn.live.assistant* có hash, không dữ liệu/app cá nhân.
- [ ] Bằng chứng cổng máy: nhận giọng trực tiếp không rỗng, hình mới từ app thử,
  giọng offline đọc được, từ chối/thu hồi quyền và trạng thái dừng đúng. Không lấy
  lượt mẫu 0đ hoặc số A2 cũ làm bài A3/A4 trả tiền đạt.
- [ ] Lead chốt usage-before/after cùng phạm vi ngày/key/rate/request. Chụp after
  khi **cả settlement và transport sạch**, không tự GET theo checklist này.

**Hai chỗ tài liệu cần owner cập nhật trước GO:** 7ada414 vẫn dẫn client0f0a948
và ui-copy “NHÁP”; dfe24e4 vẫn ghi hai P2 đang sửa. Bản cuối bb43909 đã có QA
đóng ba P2 mức JVM. Ngoài ra, GO-request mục3 ghi shutdown “tối đa90s”: 90s là
hạn drain tới khi ép unknown, **không bảo đảm transport mắc đã thoát**. bb43909
giữ pending và shutdown chờ transport thật; không biến đồng hồ90s thành cổng
sạch hoặc giữ sống foreground-service chỉ theo timer. Checklist chỉ nêu khác
biệt; frontend/brain/PO và lead chốt cập nhật, QA không sửa thiết kế hoặc proposal.

## 6. Bàn giao tiến trình và giới hạn lần làm thay

Các exec Gradle/JVM do QA theo dõi ở lượt trước đã trả kết quả kết thúc; không
còn session tool chạy dở cần tiếp tục. Không dừng hoặc gửi tín hiệu tới tiến
trình khác. Lần làm thay này chỉ `git show/diff` và ghi Markdown/điều phối:
**không test/build mới, không sửa code/design/manifest, không checkout hay
mutate worktree frontend, không API/GET/GPU/adb/cổng/thiết bị**. Không merge main.

Các báo cáo QA tham chiếu: [lõi](ANDROID-A3-BRAIN-REVIEW.md),
[giọng/bridge](ANDROID-A3-VOICE-REVIEW.md),
[client stream](ANDROID-A3-STREAM-REVIEW.md). Handoff frontend cập nhật ở cây
chính `/home/duckcy/work/live-assistant/handoff/la-frontend.md` với mốc thời gian
thật; các phần lịch sử của frontend được giữ nguyên.
