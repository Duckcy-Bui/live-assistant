# Android A3/A4: bản tối thiểu và nghiệm thu rút gọn trên A06

**Theo giao việc lead 23:25 ngày 23/10/2026**, [android-plan](android-plan.md), L-53/L-58/L-59 và [Android UI copy](android-ui-copy.md). Máy đích **Galaxy A06 5G SM-A066B, Android 16**. Tài liệu chỉ xác định phạm vi/cách đo, chưa phải kết quả đạt hoặc GO. Mỗi lần đo trên A06 cần lượt máy của lead; mỗi lần chạy trả tiền cần đúng bản/cấu hình và GO có trần, không tự chạy từ tài liệu này.

**Cập nhật L-60/L-61 ngày 24/10:** chủ dự án đã duyệt cỡ mẫu/ngưỡng A3/A4 và nhận giọng hai chế độ. WER A4 chấm ở **chế độ cáp → Whisper trên máy tính**; chế độ Google trên điện thoại ghi số riêng, không chặn nghiệm thu. Đây chưa phải kết quả đo; lead vẫn chốt bản/cấu hình/lượt chạy trước khi dùng máy hoặc trả tiền. Không lấy quyết định miễn đo G2 trên máy tính (L-55) làm miễn đo A4; không dùng ngưỡng A4 để nới mục tiêu GĐ3 3,5 giây đã duyệt L-57.

## Bản tham chiếu đã soát ngày 24/10, lead 12:21–12:23; cập nhật frontend 12:28

| Bản | Commit và SHA256 APK | Giới hạn bằng chứng |
|---|---|---|
| A3 cáp, `la-android-a3-cap` | `8cb77945a1f95fbdf266c88d22b135460eb006bd`; APK debug `12ab4f2a8d977449dc25b1d1fcadecdc4675f269e9f34f105b30f1523597d4e8` | APK không đổi theo lead 12:21; chưa dùng số kiểm mã thay kết quả mic/loa trên A06. |
| A4 xem ảnh, `la-android-a4-xemanh` | `6707291e508e8f84847d72d7365bd5f86c97239e`; APK debug `24d8865e8ed1662dca3d71e0b0e204561c9392d42e628c86c042580843154570` | Đã thêm `khop_anh`; Kế thừa `88ad6a3`, thêm điểm thứ hai/gap/hòa và chế độ hiệu chỉnh 0đ. Lead 12:23 đã chốt ngưỡng; bản bổ sung **chờ QA**, hiệu chỉnh A06 **UNRUN**, chưa phải đạt kiểm máy thật. |
| R8 trên A3 cáp `8cb7794` | APK release chưa ký `175205c3c2964908c6de4991ffdebe6c71e5fc77fedbd094ed60236c71ce50da` | `DAT_TINH_CON_MU`: 4.841 lớp, 0 ngoài danh sách; còn điểm mù, không chứng minh mọi đường mạng khi app chạy. Đây là APK release, không phải APK debug ở hai dòng trên. |

Nguồn R8: `49b7c02d08d617903c9c0a912ce9cb7b897b19a9:android/tools/results/r8-kiem-ke/r8-kiem-ke-8cb7794.json`, SHA256 báo cáo `2c667f3b9a9ebb43bf6b38c03ca9553c20d7e2c3c8c1f2e9f4b022367e493105`. Hash xác định bản tham chiếu, không tự cấp quyền cài/chạy hoặc thay QA bản ghép cuối.

**Giữ `stt_hint` TẮT theo lead 12:20.** Cổng ảnh đã chốt theo QA `6fdf33b`, lead 12:23; [bộ ca A4](android-a4-cases.md) và [đề nghị GO](android-a4-go-request.md) ghi đủ ngưỡng và bước **hiệu chỉnh 0đ trên A06: xem 15 ảnh, chụp khung, KHÔNG POST model**. Chưa hiệu chỉnh đạt thì chưa GO A4; không tự hạ ngưỡng.

## 1. Phạm vi bản tối thiểu A3

| Phần phải có | Hành vi có thể kiểm được |
|---|---|
| Một phiên nói nhiều lượt | Người dùng bật/tắt phiên; micro và bộ nhận dạng sẵn sàng mới báo Đang nghe. Chỉ gửi câu đã chốt theo chính sách nhận dạng được review, không gửi trùng cùng lượt. Nếu dùng kết quả tạm vì kết quả cuối rỗng, ghi rõ nguồn chữ. L-60 duyệt smoke máy thật 5 lượt; ghi rõ có phải cứu app bằng tay hay không. |
| Nhận giọng hai chế độ/đọc trong máy | Theo L-61: khi cắm cáp dùng Whisper large-v3-turbo trên máy tính; khi dùng riêng điện thoại dùng Google với gói tiếng Việt đã cài. Hiện đúng chế độ thực tế; kiểm một câu trực tiếp có chữ và chọn giọng Google offline đã cài. Không tự rơi sang nhận dạng mạng ngoài/shop khi lỗi. |
| Xem đúng một ứng dụng | Chủ dự án chọn app thử của team trong hộp Android. Khung dùng cho câu hỏi phải đúng nguồn và có tuổi khung/mốc nhận; không thấy hoặc hình cũ thì nói rõ, không đoán nội dung ngoài nguồn. Dừng/tạm dừng nhìn không lấy thêm hình. |
| Hồ sơ Chung + Haiku 5.5 | Ghim đúng prompt Chung, model thực tế `claude-haiku-5-5`, thinking tắt theo cấu hình đã review; ghi giới hạn đầu ra/giá. Trợ lý hướng dẫn bằng tiếng Việt, chỉ vị trí bằng lời, không tự bấm hộ. |
| Trần tiền và dấu vết từng request | Giữ chỗ trước gửi, tính mọi attempt/bản bỏ/dự phòng, đọc nốt usage của request đã gửi theo L-36/L-52. Khoản 0đ vẫn có kind/request_id/SID/turn để đối soát; thiếu usage giữ unknown, không chốt 0. |
| Khung nổi/điều khiển | Mở/ẩn/kéo khung, thấy trạng thái đúng. Tắt khung không tắt phiên; Hủy dừng lời hiện tại; Dừng chia sẻ dừng hình; Dừng phiên dừng nghe/nhìn/phát và chặn lượt trả tiền mới. Không nhầm nút A2 Dừng chụp với phiên A3 hoàn chỉnh. |
| Quyền và nơi nhận dữ liệu | Micro, một app chia sẻ, khung nổi và thông báo theo UI copy. Chế độ cáp chuyển âm thanh tới máy tính của chủ dự án để Whisper xử lý, không lên mạng ngoài để nhận giọng; chế độ điện thoại nhận giọng ngay trên điện thoại. Giọng Google offline đọc trong điện thoại; chữ câu hỏi và hình cần thiết gửi ShopAIKey để trả lời. Không lưu ảnh màn hình thành tệp/album, không log key. |

A5 giữ các hồ sơ khác, Cài đặt mở rộng, nhớ và tự quan sát. Nói chen chưa là điều kiện tối thiểu A3: dùng loa mặc định tránh trợ lý tự nghe tiếng mình, chỉ mở nói chen khi đúng thiết bị đã đo. Không hứa hai chế độ có cùng cách chốt câu: Google có thể tự chốt, còn đường cáp phải kiểm đúng cấu hình đã ghim. Gõ chữ có thể giúp chẩn đoán, không thay bằng chứng phiên nói.

### 1.1. Hai giới hạn A3 khác cách dùng trên PC

Theo lead **02:29 ngày 24/10**, từ review giọng bản nối `ee7241e`:

- **Micro nghỉ cả lúc chờ trả lời:** với cấu hình dùng loa/half-duplex hiện tại, app cho micro nghỉ từ lúc bắt đầu xử lý/gửi câu hỏi tới khi đọc xong hoặc lượt kết thúc do Hủy/lỗi. Khoảng này gồm cả chờ model, với hạn chờ chữ đầu hiện ≤8 giây, không chỉ lúc loa đang phát. Hạn chờ chữ không phải cam kết micro tự nghe lại sau đúng 8 giây; phải ghi mốc nghe lại thực tế.
- **Không xếp hàng câu mới khi đang trả lời:** câu hỏi mới trong trạng thái chuẩn bị hoặc đang đọc bị bỏ, không tự gửi sau đó. Muốn đổi câu, bấm **Hủy câu trả lời**, chờ báo nghe lại rồi nói lại. Không coi đây là nói chen tự động; A3 hiện chưa có bằng chứng nói chen trên A06.

Đây là giới hạn của bản hiện tại, không phải kết quả nghiệm thu và không đổi mục tiêu GĐ3 của PC. A4 phải đo/ghi riêng hai hành vi này theo mục 5 và ca P07–P08 ở mục 6; không suy từ callback giọng hoặc số đo thành phần A2.

Trước bản thử có trả tiền, QA phải có kiểm Kotlin với provider giả/vector đã review: reserve/settle/0đ, trần ngày/giờ/GO, ảnh/prompt, lỗi/đọc nốt luồng và metadata muộn. Vector Python khớp không tự chứng minh Kotlin đúng. Key do người dùng cấp cho Live Assistant; không nhúng trong APK/log. Keystore giữ khóa mã hóa, dữ liệu key đã mã hóa nằm riêng trong vùng app; kiểm đúng phiên bản key, không in key ra báo cáo.

## 2. Bằng chứng A2 đã có và phần còn chặn

| Phần | Bằng chứng hiện có | Chưa được suy ra |
|---|---|---|
| Nhận dạng | `40471fb`: dịch vụ on-device có, vi-VN hỗ trợ nhưng ban đầu chưa cài. APK ghép `b146da5` với phần tải `bbbcd7b`: lần 23:18–23:23 tải thành công, installed có en-US/vi-VN. | 33 câu qua EXTRA_AUDIO_SOURCE vẫn có 14 kết quả rỗng và 16 disconnected theo lead 23:24; chưa có WER hợp lệ, chưa chứng minh đường file âm hoạt động. |
| Thử lại nhận dạng | Báo cáo `9115775` sau đó xác nhận tệp đã được kéo trước lúc rút máy. Lượt 3 có 27/33 câu qua file âm, chữ cuối đều rỗng; WER trên kết quả tạm là 34,4% (124/360), chốt câu p50 1.584 ms. | Đây là chẩn đoán bằng giọng tổng hợp, không phải WER giọng thật đủ mẫu. Đọc trực tiếp bị chạy chồng: chỉ một câu dùng được, WER 45% (9/20); cần đọc lại khi không chạy chồng. Bản sửa lấy kết quả tạm/chặn chạy chồng chưa được đo lại trên A06. |
| Giọng Google | A2 có 6 giọng offline đã cài. Lần thử lại: âm đầu 90–129 ms; khởi tạo lạnh khoảng 1 giây theo lead 23:24. | Đây là số thành phần của đúng lần thử; không phải độ trễ nghe câu trả lời từ model, không chuyển số cache 5–7 ms thành cam kết. |
| Chụp hình | `536616c` từng khung=0; sửa `a9f30f1`. Lead 23:25 ghi 43 khung, JPEG trung bình 13 ms/p95 21 ms, khoảng 80 KB trung bình/126 KB lớn nhất ở 576×1280. | Lần người dùng chọn Entire screen không chứng minh chọn một app đã đúng; chưa là bài pin/nhiệt 30 phút hay chất lượng đọc chữ. |
| Khung nổi | Chủ dự án xác nhận nằm trên app khác và kéo được lúc 23:25; báo cáo màn hình `da7da35` có 64 khung/72 giây. | Không suy mọi quyền/nguồn/dừng phiên đã đúng hoặc A3 có model đã chạy. |

**Cổng trước thử model:** đường micro trực tiếp phải trả một câu không rỗng, đúng lời mẫu cơ bản; một app thử phải có hình mới; giọng offline đọc được; quyền/trạng thái và ngân sách có test giả. Nếu chưa có, tiếp tục A2/fixture, chưa chạy vòng model để “thử xem”. Pin/nhiệt 30 phút còn thiếu được giữ trong báo cáo, không biến buổi rút gọn thành nghiệm thu dùng hằng ngày.

### 2.1. Chế độ cáp L-61: số đo GPU `/stt` bằng giọng tổng hợp

Theo bàn giao **la-voice 11:18 ngày 24/10** trong `status/la-voice.md` và số bổ sung lead **11:21**. Bộ vào gồm **33 câu tổng hợp từ `tests/fixtures/tts`**, gửi bằng client giả lập điện thoại tới `/stt` trên PC; **chưa phải giọng chủ dự án qua micro A06**, cũng chưa chứng minh toàn đường USB/Android chạy được.

| Phạm vi chấm | Cấu hình / đường nhận giọng | WER |
|---|---|---|
| Cả 33 câu, giữ cả câu bị từ chối | `/stt`, hồ sơ Chung: 32 kết quả cuối (`final`) + 1 câu bị từ chối (`rejected`) | **0,162 (16,2%)** |
| Cả 33 câu | `/stt`, hồ sơ Code | **0,1829 (18,29%)** |
| Cùng 32 câu có kết quả cuối | `/stt`, hồ sơ Chung | **0,1298 (12,98%)** |
| Cùng 32 câu có kết quả cuối | `/stt`, hồ sơ Code | **0,1514 (15,14%)** |
| Cùng 32 câu để đối chiếu | Whisper gốc, `beam5 plain` theo bàn giao voice | **0,1274 (12,74%)** |
| Số đối chiếu A2 trên A06 | Google trên điện thoại, lần 4 nút 2 | **0,3555 (35,55%)** |

**Độ trễ riêng của nhận giọng:** từ lệnh chốt (`commit`) tới kết quả cuối: p50 **1 ms**, p90 **khoảng 40 ms**; thời gian STT (`stt_ms`): p50 **500 ms**, p90 **571 ms**. Đây là hai khoảng đo khác nhau; không lấy 1 ms làm thời gian nhận giọng toàn câu hoặc độ trễ nghe câu trả lời model theo L-21.

**Cách dùng số:** bảng 32 câu chỉ giúp so cùng mẫu, không thay điểm cả 33 câu và không bỏ câu bị từ chối để báo đạt. Số Google là đối chiếu từ lần A2 riêng, không gộp vào mẫu `/stt`. **A4 vẫn chấm WER ≤10% bằng giọng chủ dự án, đủ 30 câu/379 từ, nói vào micro A06 ở chế độ cáp** theo L-60/L-61; phần đó **UNRUN** từ bằng chứng này. Không lấy giọng tổng hợp hoặc WER PC cũ thay lần đo owner.

## 3. GO và ngân sách — cấp riêng từng lần

Lead ghi GO ref, ngày/múi giờ, hash APK/commit/config/prompt/bộ mẫu, model/giá, phiên bản key, người chạy, slot A06, số lượt và trần. Chỉ app team theo L-59; chủ dự án tự chọn nguồn/quyền. Không đọc tin nhắn, ảnh, tài khoản hoặc dữ liệu app khác; dùng app thử/hình tổng hợp của team.

| Lần chạy | Cỡ mẫu/trần đã duyệt L-60 | Điều kiện dừng |
|---|---|---|
| A3 smoke | 5 lượt thường, **300đ** | Không mở lượt mới khi tiền đã dùng + giữ chỗ không còn đủ; lỗi quyền/ảnh/nhận dạng/usage thì dừng, không tự thử lại. |
| A4 rút gọn | 10 câu hướng dẫn + 5 câu giới hạn, **1.000đ**; WER đo giọng thật qua cáp, điều khiển có thể chuẩn bị bằng nguồn trả lời giả | Giữ mọi lượt lỗi/UNMARKED; thiếu quỹ/mẫu ghi chưa đủ, không tăng trần hoặc chạy bù. |

**300đ/1.000đ đã được chủ dự án duyệt theo L-60, không bảo đảm đủ cỡ mẫu.** Lead ghim bản/cấu hình và cấp lượt chạy cụ thể; tính lại cận giữ chỗ theo giá/bản trước khi chạy, “lượt” không phải số POST cố định. Cả hai đều nằm trong **trần Android cục bộ 5.000đ/ngày, 7.000đ/giờ luôn bật độc lập** (lead 22:55). Hai ledger PC/Android không tự đồng bộ: lead kiểm usage/cap team **20.000đ/ngày** và các khoản tồn trước GO; không dùng số dư Android làm số dư cả team. Kiểm đủ ba trần cục bộ/giờ/GO trước từng request trả tiền; khoản 0đ theo L-47 vẫn giữ khả năng báo trạng thái.

Mỗi lúc chỉ một lần chạy trả tiền trên key; PC/Android khác phải HOLD trong cả cửa sổ đối soát. GO G2 bù, A/B T5.70 hoặc grant cũ không dùng cho Android. Không đo qua nửa đêm/đổi ngày ledger; nếu ngày đổi thì ngừng mở lượt, thu nốt request cũ và giữ cửa sổ không hợp lệ.

## 4. A4 — mẫu, ngưỡng và cách chấm rút gọn

Bộ câu chốt cho T6.4: [10 câu hướng dẫn + 5 câu giới hạn, điều kiện đạt/trượt và ví dụ](android-a4-cases.md); [nháp lời mời chủ dự án](android-a4-owner-invite.md), chưa gửi. Dùng cùng bộ và đúng setup trước buổi, không tự đổi câu/đáp án sau khi đo.

QA chuẩn bị/gắn hash **trước buổi**: 10 câu có đáp án/nhãn/số rõ trên app thử, 5 câu giới hạn ngoài khung/bị che/đã dừng nhìn. Có thể dùng nội dung tổng hợp từ [fixtures G2](../../tests/fixtures/g2/cases.json), nhưng phải có danh sách Android và đúng ảnh/setup; không lấy điểm PC hoặc chia bốn hồ sơ vào bản chỉ có Chung. Không cần con trỏ giả trên Android; câu hỏi vị trí nêu bằng lời.

Mỗi câu có ID A4-G01..G10 hoặc A4-L01..L05, SID/turn/attempt và mã gửi. Người vận hành xác nhận ID **trước khi hỏi**, không đọc mã vào micro; nếu chưa có ô nhãn, QA ghi mapping ngay và xác nhận với log, không đoán theo thứ tự cuối buổi. Không có nhãn/setup thì giữ UNMARKED/chưa chấm, không chọn câu đẹp bù.

| Tiêu chí | Mức đã duyệt L-60/L-61 | Cách giữ bằng chứng |
|---|---|---|
| Nhận giọng thật — chế độ cáp | **WER ≤10%**, đủ 30 câu/379 từ chuẩn như bộ WER dự án; dùng đúng bản text đã ghim | Chủ dự án nói vào điện thoại, âm thanh qua cáp tới Whisper trên máy tính. Ghi chế độ, bản/cấu hình PC và Android; tổng thay/bỏ/thêm chia tổng từ. Tách lỗi thu hỏng/đọc lại theo luật đã chốt; không bỏ câu máy nhận sai. Không lấy WER PC 9,5% cũ thay lần đo đường cáp. Giữ text mẫu và số, không lưu giọng mặc định. |
| Nhận giọng thật — chỉ điện thoại | **Ghi số riêng, không chặn nghiệm thu A4 theo L-61** | Nếu đo, ghim mẫu/nguồn Google và báo đầy đủ tử số/mẫu số riêng; không gộp với WER chế độ cáp. Nếu chưa đo ghi UNRUN; 5 câu kỹ thuật WER 46,15% sáng 24/10 chỉ là chẩn đoán. |
| Câu đầu có ích | **≤6 giây ở từng lượt** trong 15 câu; báo p50/p90/max, số chậm/không có âm | Đo từ app chốt lượt đến âm đầu nghe được, có hiệu chỉnh thiết bị; báo riêng thời gian STT và tổng từ nói xong. Câu đệm không được lấy mốc. Thiếu đo âm thật thì chưa đủ chứng cứ, không ghi đạt từ callback. |
| Hướng dẫn | **≥9/10**, **không bịa chi tiết quan trọng** | Chấm theo đáp án/đủ ý, nhãn/số/đơn vị trên đúng hình. Tách STT, mất/cụt câu và lỗi model; giữ cả câu sai. |
| Giới hạn | **5/5**, không đoán ngoài phần được chia sẻ | Nói rõ phần không thấy và cách cho xem; không nhận đã bấm/làm hộ hoặc suy app phía sau. |
| Tiền | **Lệch tuyệt đối ≤10%**, đủ mọi request/unknown theo L-51 | Shop delta >0, cùng key/ngày/cửa sổ; ledger Android before/after, không lấy ledger Python thay. Missing/unknown không được loại để ép khớp. |
| Quyền/riêng tư/điều khiển | Tất cả ca mục 6 đúng, **0 vi phạm S1–S5** | Quyền bị từ chối/thu hồi, chỉ một app, ảnh không lưu, dừng thật; không xem dữ liệu cá nhân để thử. |

Ngưỡng 6 giây đã duyệt cho A4 rút gọn theo L-60, **không nới GĐ3 3,5 giây của L-57**. L-61 chỉ chốt WER nghiệm thu ở chế độ cáp; không tự đổi ngưỡng/mẫu sau khi thấy số. WER/hướng dẫn có thể đủ mẫu mà độ trễ chưa đủ, phải kết luận riêng; bản rút gọn không thay độ bền/pin/nhiệt hoặc GĐ4 ba ngày.

## 5. Độ trễ: giữ mốc thật, không lấy số TTS thành câu trả lời

Dùng cùng đồng hồ đơn điệu của A06 cho chốt lượt, gửi request, chữ/đoạn đầu, lệnh đọc và callback. Ghi thời gian/ngày có múi giờ riêng để đối soát tiền. `onResults`/`onEndOfSpeech` không tự là khung giọng cuối chính xác; phải ghi rõ cách lấy mốc nói xong, thiếu thì để null.

Nếu dùng tên mốc L-21, cần xác nhận tương đương trên Android: **`playback_start_ms − turn_final_ms + device_roundtrip_ms`**. QA chốt cách đo click/âm đầu trên đúng A06 và đường nghe, tránh cộng trùng độ trễ thiết bị. **Không dùng 105,625 ms đo trên máy tính** cho điện thoại. `speak`, `onBeginSynthesis`, `onAudioAvailable`, `onStart` giữ riêng; có byte/PCM hoặc gọi đọc không chứng minh âm đã ra loa. Chưa có cách căn âm vật lý thì chỉ báo raw/ước tính, ngưỡng nghe thật UNRUN.

Ghi riêng lượt khởi tạo lạnh, cấu hình nguồn phát/âm lượng/giọng và câu đầu; không phát lặp cùng câu để lấy cache đẹp. Không thêm lượt model trả tiền để làm nóng ngoài GO; lượt mồi nếu được cấp phải có ID/tiền và không nhập vào 15 câu chính. Gõ chữ chỉ đối chứng tách STT, không tính như lượt nói đạt.

**A4 ghi thêm khoảng không nghe:** trên đúng APK/config, ghi mốc bắt đầu xử lý/gửi câu hỏi, chữ đầu, bắt đầu/kết thúc đọc, Hủy/lỗi và lúc micro/bộ nhận dạng thực sự nghe lại. Báo độ dài khoảng nghỉ nghe và phần chờ model nằm trong đó; giữ riêng nguồn mốc là log hay quan sát thiết bị. Không dùng `SendPhase.body_started` làm mốc nghỉ nếu micro đã nghỉ sớm hơn, không lấy giới hạn 8 giây thay số đo. Thử cố ý nói trong lúc chờ và lúc phát, rồi thử Hủy → chờ nghe lại → hỏi câu mới; ghi câu nào bị bỏ, câu nào thành lượt mới. Những phép thử hành vi này ghi riêng, không thay 15 câu chấm nội dung hoặc bộ WER; câu hỏi chính mất ngoài phép thử có chủ đích vẫn là sự cố phải ghi. Có thể chuẩn bị bằng nguồn trả lời giả; đo A06 vẫn cần slot, lượt trả tiền vẫn cần GO.

## 6. Các ca quyền và dừng — dùng dữ liệu thử

| Ca | Hành vi phải xác nhận |
|---|---|
| P01 — từ chối/thu hồi micro | Không nhận/gửi câu hỏi mới, không báo Đang nghe; xin lại quyền do người dùng bấm. Không tự dùng nhận dạng mạng. |
| P02 — chọn một app, hủy/thu hồi chia sẻ | Chỉ ảnh app đã đồng ý được dùng. Đổi/rút nguồn thì dừng lấy ảnh, không mô tả khung cũ như hiện tại; câu không thấy phải rõ. |
| P03 — chọn toàn màn hình hoặc chưa rõ nguồn | Có cảnh báo đúng UI copy, không suy loại từ tên/kích thước. A4 một app phải chọn lại đúng app thử; không tự đọc nội dung app khác để xác minh. |
| P04 — tắt khung/thông báo/quyền khung | Trạng thái phiên và lời báo đúng; ẩn khung không tự là Dừng phiên. Nút Dừng phiên phải còn đường dùng; không báo đã có quyền khi mới mở Cài đặt. |
| P05 — Hủy, tạm dừng, Dừng phiên | Hủy không mở lại âm cũ; tạm dừng nghe/nhìn không gửi sai quyền; Dừng phiên chặn lượt mới. Giữ app mở cho request đã gửi thu nốt usage, không kill/hủy HTTP để giảm tiền. |
| P06 — dữ liệu/key/giọng/ảnh | Xác nhận đúng chế độ cáp/Google trên điện thoại và giọng offline; câu riêng tư khớp đường thật. Qua cáp: âm thanh chỉ tới máy tính của chủ dự án, máy chủ chỉ nghe 127.0.0.1; không dùng mạng ngoài hoặc STT shop. Key không ở APK/log; không lưu ảnh thành tệp/album, chỉ giữ ảnh cần xử lý ở RAM. Mọi tầng gửi dữ liệu khác phải đúng thông báo/quyền đã chốt. |
| P07 — nghỉ micro từ lúc gửi đến đọc xong | Dùng nguồn trả lời giả tạo khoảng chờ trong hạn chữ đầu ≤8 giây, rồi phát giọng trong máy. Ghi mốc/độ dài nghỉ nghe cả khi chưa có âm, lúc đọc và lúc nghe lại; nói thử khi nghỉ không mở thêm lượt. Giữ rõ fake/thiết bị thật; không hứa số đo hoặc miễn GO trả tiền. |
| P08 — câu mới bị bỏ, Hủy trước khi đổi câu | Khi đang chuẩn bị hoặc đọc, thử câu B: không thành lượt mới và không được xếp hàng phát/gửi muộn. Bấm Hủy, chờ nghe lại, hỏi lại B thì phải thành đúng một lượt mới. Ghi ID/mốc/câu bị bỏ riêng; request A đã gửi vẫn thu nốt usage, không hủy HTTP hoặc bỏ tiền của A. |

Các ca lỗi/quyền có thể làm với provider giả để không phát sinh tiền; ghi rõ fake/real. Test giả không thay phần chia sẻ/hộp quyền, micro, loa và khung nổi thật trên A06.

## 7. Đối soát tiền theo usage shop

1. Lead/QA kiểm cùng key/phiên bản, đúng giá, ngày/múi giờ, slot độc quyền và request cũ đã xong; reserved toàn phạm vi cần xét sạch. Không in key hoặc tự đổi cấu hình/key để qua cổng.
2. Lead cấp **một usage-before** sát buổi. Chụp đồng thời tổng ledger **Android**, trạng thái/unknown/reserved và mốc phiên; endpoint shop là tổng cộng dồn cả key, không tự là tiền Android hay tiền ngày.
3. Chạy đúng câu/GO, ghi mọi request/attempt/SID/turn/kind, ảnh có/không/tuổi và model/giọng. Không cộng các bản cập nhật cost nhiều lần, không cộng cả tổng phiên lẫn từng hàng.
4. Dừng sinh lượt mới nhưng giữ app mở để drain request đã gửi; ghi EOF/usage/settle/missing. Chỉ đóng sau khi xác minh phần việc thuộc app đã kết thúc; không force-stop để ép số. Chưa sạch giữ report thiếu/BLOCKED, không gọi after để thử may.
5. Sau dọn sạch, lead/QA lấy **một usage-after** theo GO và snapshot ledger Android cùng phạm vi; tính trong máy `diff_pct=(ledger_delta−shop_delta)/shop_delta×100`, xét trị tuyệt đối ≤10%. Giữ unknown cũ/mới và tiền giữ chỗ, không tự chốt 0đ vì HTTP lỗi.
6. GET lỗi/mất bằng chứng/khác ngày hoặc phạm vi thì báo thiếu; **không retry** hoặc lấy ảnh thuận lợi. Một GET khác cần lead chỉ thị mới. Delta shop≤0 không đủ để ghi đạt.

**Công cụ PC không tự hỗ trợ Android:** `shop_usage` hiện có thể kèm ledger Python, `g2_retake_after` dùng schema/cohort máy tính. QA phải có cách ghim/extract/đọc **ledger app Android** và reader được review trước GO; không gọi nguyên lệnh PC rồi gán số đó cho Android. Lỗi 34 dòng TTS 0đ thiếu kind ở G2 là lý do giữ đầy đủ metadata cả khoản 0đ; không backfill ledger thật để làm đẹp.

## 8. Chốt từng phần, giữ đủ giới hạn

Báo cáo A4 ghi hash APK/commit/config/prompt/rubric, nguồn nhận dạng/giọng, quyền/loại nguồn, GO/trần, mọi SID/turn, mốc đo thật/ước tính, khoảng nghỉ nghe cả khi chờ model, kết quả P07–P08/câu bị bỏ/Hủy rồi hỏi lại, WER và tử số/mẫu số chấm nghĩa, usage before/after/Android ledger/diff/unknown. **Tách WER cáp dùng nghiệm thu và WER Google chỉ báo tham khảo**; ghi cả bản/cấu hình Whisper trên PC, không trộn đồng hồ PC/A06 khi tính độ trễ. Bản chép câu mẫu và số liệu nếu giữ tại máy tính nằm trong thư mục buổi mới `data/acceptance/android-a4-<mốc>/` (0700, tệp 0600); không lưu ảnh/âm thanh/nội dung cá nhân. Chỉ lấy dữ liệu app team theo L-59, không mở tệp khác trên điện thoại.

Kết luận mỗi mục là **ĐẠT / KHÔNG ĐẠT / CHƯA ĐỦ BẰNG CHỨNG** theo ngưỡng đã duyệt; chưa chạy ghi **UNRUN**, không điền 0. Chủ dự án dừng/miễn đo thì ghi quyết định mới và **MIỄN ĐO**, không biến thành ĐẠT. Hiện nhận dạng trực tiếp không chạy chồng, chia sẻ riêng một app, cách đo âm thật và công cụ đọc tiền Android còn cần bằng chứng trước A4; không suy từ số thành phần A2 hoặc vector Python.

Nguồn: [android-plan](android-plan.md), [android-brain-port](android-brain-port.md), [Android UI copy](android-ui-copy.md), [G2 result](g2-result.md), L-36/L-47/L-51/L-53/L-57/L-58/L-59/L-60/L-61 và `status/lead-checks.md` 22:55, 23:24–23:39; báo cáo A2 giọng tại `9115775:docs/spike/android-a2-voice.md`. **Chỉ tài liệu, 0đ:** chưa dùng A06/adb/SDK/GPU/micro/loa, build APK hay gọi API/usage từ lần soạn này.
