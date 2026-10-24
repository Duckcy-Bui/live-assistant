# Đề nghị GO A4 Android qua cáp — bản nháp, chưa gửi chủ dự án

**la-po, theo lead 11:52 ngày 24/10/2026.** Chủ dự án đã duyệt phạm vi/ngưỡng/quỹ A4 qua L-60 và đường nhận giọng qua cáp qua L-61. Tài liệu này đề nghị **lead cấp một lượt chạy cụ thể sau khi đủ điều kiện**, không xin lại các quyết định đã chốt và **không phải GO để chạy ngay**. Mọi ô kết quả giữ UNRUN.

Nguồn: [phạm vi A3/A4](android-a3-a4.md), [15 ca và rubric](android-a4-cases.md), [nháp lời mời A4](android-a4-owner-invite.md), [câu riêng tư Android](android-ui-copy.md), mẫu cấu trúc [đề nghị A3](android-a3-go-request.md), L-43/L-51/L-59/L-60/L-61. Công cụ đối soát A4 đang ở nhánh brain **`d1dd1b6`**, chưa gộp theo giao việc 11:52; không lấy lệnh A3 cũ làm công cụ A4 đã sẵn sàng.

## Hiện trạng và điều kiện trước GO

- **APK ghép phải QA xong:** đủ client/RunBudget, cáp STT, giọng Google offline, chụp đúng một app, màn **Ảnh mẫu A4**, key/Keystore, quyền/NSC và mã sửa bài thử WER. Bản tham chiếu A4 là `6707291e508e8f84847d72d7365bd5f86c97239e`, APK debug SHA256 `24d8865e8ed1662dca3d71e0b0e204561c9392d42e628c86c042580843154570`; nền A3 cáp `8cb7794`, APK debug `12ab4f2a8d977449dc25b1d1fcadecdc4675f269e9f34f105b30f1523597d4e8`. Ghim lại commit và SHA256 APK cuối sau bổ sung bằng chứng cổng ảnh/ghép và QA; không dùng APK A3 `2b40693` chưa có cáp hoặc lấy điểm kiểm riêng từng nhánh thay QA bản ghép.
- PC `/stt` + hook đã trên main; bài cáp có fix `79c5230` được QA `8f58b09` khép phần tool/CPU, **không thay kiểm APK ghép hay mic/loa A06**. Màn xem ảnh hiện `6707291` (kế thừa `88ad6a3` và mốc vẽ/snapshot `97bf73a`; QA nguồn/JVM `1c4a5cf`) và bản ghép cuối vẫn cần QA đúng hash; không tự cài hoặc đổi bản khi owner bắt đầu đọc.
- **R8 A3 cáp:** trên `8cb7794`, báo cáo `49b7c02:android/tools/results/r8-kiem-ke/r8-kiem-ke-8cb7794.json` ghi `DAT_TINH_CON_MU`, APK release chưa ký SHA256 `175205c3c2964908c6de4991ffdebe6c71e5fc77fedbd094ed60236c71ce50da`. Không nhầm release với debug; kết quả có điểm mù, không thay QA APK A4 cuối hoặc kiểm máy thật. [Bảng nguồn/SHA báo cáo](android-a3-a4.md).
- QA/brain **gộp và review công cụ A4 `d1dd1b6`** hoặc bản kế tiếp được ghim: `compare` nhận cap 1.000đ và số request theo plan; giữ cổng unknown/reserved/drain/ngày/tỷ giá. Đồng thời phải có cách đọc và chấm 30 câu WER qua cáp **không gọi model**, không bỏ câu hỏng hoặc đọc lại vì không thích kết quả.
- **TẮT khung nổi Live Assistant suốt phần có ảnh.** Chưa xác nhận khung nổi có lọt vào hình khi chia sẻ Một ứng dụng hay không. QA kiểm ảnh nguồn không bị che và luôn còn cách bấm **Dừng phiên** khi cần.
- Chỉ chia sẻ **Một ứng dụng → Ảnh mẫu A4**: một ảnh/lần, khóa ngang, đúng SHA của bộ 14 ảnh đã ghim. Kiểm khung mới tới request, tuổi khung, chữ rõ và ảnh không chứa câu hỏi/đáp án; không dùng Gallery hoặc nội dung cá nhân.
- **Cổng ảnh/L04 trên A06:** bản `6707291` kế thừa mốc đã vẽ của `97bf73a`: `khung_sau_doi_anh_ms` tính từ `xem_anh … da_ve_ms=…`, log `seq=…` thuộc đúng snapshot ảnh gửi. L04 ghép đúng lượt/request/seq với `ca=A4-L04 anh=limit-black`; `-` là chưa vẽ, số âm là khung trước mốc đã vẽ, đều chưa đủ. **Lead chốt lại 22:23 ngày 24/10, thay chốt 12:10/12:23:** đồng thời `khung_sau_doi_anh_ms ≥ 0`, `gan_nhat` đúng ảnh của ca và duy nhất (**không hòa, `hoa=0`**), `gap ≥ 0,00010`, `khop ≥ 0,99990`, cùng snapshot/seq/lượt/request. `khop` là `khop_anh` của ảnh đúng ca; điểm thứ hai lấy cao nhất trong các ảnh khác. Không dùng `khop_gan_nhat − khop_anh` thay biên tách. **Bỏ sàn 300 ms:** đo A06 cho thấy MediaProjection không phát khung mới khi màn tĩnh. Vẫn loại mốc âm/`-`, cần đủ điểm pixel trên đúng khung; `gap = khop − khop_thu_hai` chỉ khi ảnh gần nhất đúng ca. **Ngưỡng đã chốt; bản bổ sung `6707291` có QA nguồn/JVM `1c4a5cf`:** đã thêm `gan_thu_hai`, `khop_thu_hai`, `gap`, `hoa=0|1`, điểm in 8 chữ số sau dấu thập phân. Cần `hoa=0` và ảnh gần nhất đúng ca để dùng `gap`; hiệu chỉnh máy thật đã có một phần như ghi dưới, chưa đủ 15 ca; không coi có trường log là đã đạt hỏi đáp A4. Thiếu chỉ số/số đủ chính xác hoặc không đạt một cổng thì chưa đủ setup, không cộng đạt nội dung model.
- **Hiệu chỉnh 0đ trên A06 là điều kiện bắt buộc trước GO A4:** dùng APK/bộ chụp cuối được QA ghim, tắt khung nổi, xem **15 ảnh theo 15 ca**, chụp khung và kiểm toàn bộ cổng ảnh ở trên, **KHÔNG POST model**. Ghi ca/ảnh/snapshot/seq/mốc và điểm để xác nhận ngưỡng với Skia/màn thật. Nếu không đạt thì báo lead, chưa GO; **không tự hạ ngưỡng**. Kết quả CPU hiện có không thay phép này. Hiệu chỉnh chỉ chứng minh khung/bộ chụp; bằng chứng request thật nhận cùng khung được kiểm trong mỗi ca chính thức, riêng L04 phải tới model đúng khung đen, không gọi request phụ ngoài plan.

**Hiệu chỉnh A06, cập nhật lead 22:23:** nguồn `69425062:status/lead-checks.md`, tệp buổi `bench/results/a4-hieu-chinh-20261024-2222.log`; mọi khung sau vẽ đã thu đều **`khop=1,0`**. Bằng chứng còn **thiếu A4-G03/G04/G10**, chưa ghi đã đủ 15 ca hoặc đủ điều kiện GO. Giữ toàn bộ điều kiện ảnh mới; mỗi request chính thức phải ghép đúng snapshot/seq.

**Cách bật hiệu chỉnh (bản `6707291`):** giữ ít nhất **0,8 giây ở một phần ba giữa** màn **Ảnh mẫu A4** để bật/tắt, hoặc team mở bằng extra `hieu_chinh=true`. Kiểm log `hieu_chinh bat`/`tat` và **`hieu_chinh lan=N`** kèm ca/ảnh/seq/mốc/điểm; không hiện chữ phủ ảnh. QA xác nhận đường trả lời bị chặn, không POST trong cả pha. Phải ghim kết quả kiểm bản này và hiệu chỉnh đủ 15 ca trên A06 trước GO; thao tác bật hoặc log mới không tự là đạt.

## Phạm vi lượt đề nghị

| Mục | Đề nghị để lead chốt vào GO |
|---|---|
| Máy / người đọc | Galaxy A06, chủ dự án đọc; một người giữ máy do lead giao, ghi giờ nhận/trả |
| Nhận giọng | Micro A06 → cáp USB → Whisper large-v3-turbo trên máy tính; xác nhận nhãn **Qua máy tính (cần cắm cáp)** |
| Hồ sơ / model | **Chung**, `claude-haiku-5-5`, thinking disabled, **240 token output** |
| WER riêng | **30 câu/379 từ chuẩn**, STT-only **0đ API**, không gửi câu hỏi hoặc ảnh tới model; số đo riêng, không nhập vào 15 ca hoặc cohort tiền LLM |
| 15 ca có model | **A4-G01–G10 + A4-L01–L05**, đúng thứ tự/setup/rubric đã ghim; không trùng 5 câu A3 |
| Số request theo plan này | **Tối đa 15 request LLM**: mỗi ca tối đa một request; không prelude trả tiền, không mồi, hedge, retry hoặc gửi lại. G01/G02 là cặp A→B liền nhau, G01 đã là ca chấm nên không cần gọi thêm lượt nền |
| Trần lần chạy | **1.000đ** cho mọi request/attempt của run, gồm lỗi, bản bỏ và unknown/giữ chỗ; lead kiểm cận giữ chỗ theo giá/bản đã ghim, không hứa tiền đủ mọi ca |
| Trần thiết bị / team | **5.000đ/ngày +7.000đ/giờ trượt** trên Android; team **≤20.000đ/ngày**, hai ledger không tự đồng bộ |
| STT nền | **`stt_hint` TẮT** theo lead 12:20, ghim cấu hình trước đo WER và model |
| Giọng đọc | Google offline đã tải trên điện thoại; không shop TTS/STT, không thêm nguồn trả tiền khác |
| PC HOLD | Mọi lượt **trả tiền khác** trên PC/Android và chương trình dùng cùng key HOLD từ usage-before tới usage-after cuối; PC chỉ nhận giọng qua cáp cho đúng buổi theo slot GPU |

15 câu không có nghĩa mọi lần chạy đều sinh đúng 15 POST: bị từ chối trước gửi có thể ít hơn. Cổng số request trong đối soát phải khớp **15 như plan này** và tính mọi ID phát sinh theo công cụ, không chỉ câu được nghe. Có request ngoài dự kiến hoặc tiếng ồn gây thêm lượt thì dừng/ghi sự cố; không nâng `--max-requests` để làm số khớp. Nếu muốn có prelude/multiple attempt, lập và review plan mới **trước buổi**, không sửa sau khi thấy kết quả.

## Quyền, key và dữ liệu

Âm thanh nhận giọng đi qua cáp tới máy tính của chủ dự án, không lên mạng ngoài để nhận giọng. Chữ câu hỏi đã chốt, hình cần thiết từ app đã chọn và lịch sử chữ theo cấu hình được ghim gửi ShopAIKey để trả lời; Google đọc bằng giọng trong điện thoại. Không lưu ảnh màn hình thành tệp/album, không mặc định lưu âm thanh; ảnh trong assets là dữ liệu mẫu, không phải ảnh chụp của owner.

Chủ dự án tự nhập key Live Assistant nếu chưa có, key mã hóa trên điện thoại bằng Keystore theo bản đã review. Lead xác nhận cùng key với usage PC bằng nhãn/quy trình, không in/hash key hoặc đưa key qua chat, adb, argv, ảnh hay log. Token ghép cáp cũng không in/gửi chat; chỉ mở đường nhận giọng `127.0.0.1:8771/stt`, không mở cổng điều khiển PC qua cáp.

Trước GO, lead kiểm tiền team đã dùng + unknown/giữ chỗ + nghĩa vụ còn có thể phát sinh + quỹ A4 ≤20.000đ, không cộng hai lần cùng request; kiểm riêng trần Android và cửa sổ giờ. Các request cũ/GO A3 phải được chốt/thu hồi đúng quy trình, không dùng lại run_id hoặc tự xóa sổ/GO để làm sạch. Ghi cùng ngày Asia/Bangkok; không mở buổi nếu sẽ phải nối qua nửa đêm.

## Trình tự dự kiến

1. Lead ghim APK/config/prompt/giá/bộ câu/công cụ, người giữ máy và slot. Kiểm PC/app cũ không còn request trả tiền/transport, xác nhận đường cáp và giọng offline bằng đường thử không POST; **hoàn tất hiệu chỉnh 0đ đủ 15 ảnh trên A06, qua đủ cổng ảnh trước khi cấp GO A4**. Không mở thêm máy chủ GPU thứ hai.
2. Đo **WER 30 câu** ở màn đo cáp riêng đã QA, LLM bị chặn trong pha này. Ghi nguồn/phiên bản Whisper, hotwords đã chốt trước đọc, mốc thu, câu đọc lại/STT loại và tử số/mẫu số. Không đưa câu chuẩn vào prompt nhận giọng; không đọc lại chỉ vì nhận sai. Đây không phải 30 request model. Lỗi đường cáp → dừng pha, không tự lấy Google thay số WER nghiệm thu.
3. Sau pha WER, dừng màn đo riêng để tránh tranh micro. Lead đặt file GO A4 mới, xác nhận app nhận cap **1000/run_id**; chốt đường chia sẻ ảnh, khung nổi tắt và cách đo âm thật trên A06. Ghim phương pháp/mốc hiệu chỉnh; thiếu hiệu chỉnh thì giữ raw/ước tính, không nhận đạt độ trễ nghe thật.
4. Lead lấy **usage-before** cùng key, đồng thời giữ baseline sổ tiền Android/ngày; GET lỗi hoặc sai phạm vi thì không chạy ca model. Từ mốc này mọi việc trả tiền khác trên key tiếp tục HOLD.
5. Owner đọc 10G rồi 5L theo bộ, QA xác nhận ID trước mỗi câu và ghép SID/turn/attempt/request; không đọc mã/đáp án vào micro. Chờ câu trước nói xong một nhịp, không chen hoặc nhấn gửi hai lần. G02 đổi từ ảnh A sang B; L04 phải đúng cổng khung đen. Không chạy bù hoặc mở lượt trả tiền để làm nóng.
6. Hết ca, thiếu quỹ hoặc có điều kiện dừng: **Dừng phiên**, ngừng mở request mới; giữ app và PC để đọc nốt usage, chờ transport/settlement thật kết thúc theo L-36/L-52. Không force-stop hoặc dùng hết hạn unknown làm bằng chứng shutdown sạch.
7. Người giữ máy xác nhận drain sạch rồi `collect --drain-clean`; không lấy reserved=0 một mình làm bằng chứng EOF. Lead chụp **usage-after** sau snapshot ledger/cổng sạch và chốt shop đã cập nhật; snapshot bổ sung nếu cần phải có chỉ thị lead mới, không tự retry.
8. QA `compare` offline đúng cap/số request, chấm nội dung theo rubric, báo các phần còn UNRUN/chưa đủ; lead công bố kết thúc cửa sổ/HOLD rồi mới giao lượt khác. MATCH tiền không tự là nghiệm thu A4.

## File GO và lệnh đối soát — điều kiện, chưa chạy

GO trên app vẫn ở `files/go/a3-run.json` theo schema đã review, **không đổi tên/khóa tùy tiện**. Lead đặt `version=1`, run_id A4 mới, `cap_vnd="1000"`, `go_ref="L-60"`, `het_han` ISO-8601 có múi giờ hợp lệ/cùng ngày; lưu chính bản metadata đã áp dụng và ghim SHA cho hồ sơ. Số request **15** nằm trong plan/biên bản GO, không thêm trường lạ vào JSON app. **Lệnh `go` của helper hiện vẫn tạo A3 300đ** theo docs `d1dd1b6`; không dùng nó để cấp A4 hoặc coi cờ compare là quyền tăng cap. Cách đặt/readback GO A4 phải được QA trước lượt thật.

Các lệnh dưới chỉ là **bản chép có điều kiện** sau khi tool A4 được gộp/review và lead cấp GO; không chạy trong lúc soạn. Lead chốt `A4_RUN_ID`, thư mục buổi riêng trong dự án `A4_DIR`, **`A4_MAX_REQUESTS=15`**, serial máy và hash công cụ trước khi dùng; tệp đầu ra chưa tồn tại, không ghi đè hoặc tái sử dụng artifact A3.

```sh
# Lead: ngay trước ca model đầu, sau khi cùng key/PC HOLD và GO đúng đã xác nhận.
.venv/bin/python -m server.voice.spike.shop_usage --no-ledger --out "$A4_DIR/usage-before.json"
# Sau Dừng phiên, chỉ người giữ máy đã xác nhận mọi transport/settlement xong mới dùng cờ sau.
android/tools/a3-doi-soat.sh collect --run-id "$A4_RUN_ID" --out "$A4_DIR/ledger.json" --apply --serial R7AY70F3DPT --drain-clean
# Lead: sau thu sổ/cổng sạch, cùng key/ngày/đơn vị với trước buổi.
.venv/bin/python -m server.voice.spike.shop_usage --no-ledger --out "$A4_DIR/usage-after.json"
# Chỉ có sau gộp/review d1dd1b6 hoặc bản kế tiếp: hai cờ này chỉ đối soát, không cấp GO.
android/tools/a3-doi-soat.sh compare --go "$A4_DIR/go-applied.json" --ledger "$A4_DIR/ledger.json" --usage-before "$A4_DIR/usage-before.json" --usage-after "$A4_DIR/usage-after.json" --expected-cap-vnd 1000 --max-requests "$A4_MAX_REQUESTS" --out "$A4_DIR/comparison.json"
```

`shop_delta_vnd = (after.total_usage_cents − before.total_usage_cents) /100 × vnd_per_usd`; tính Decimal, chỉ làm tròn hiển thị. Đối soát xét **trị tuyệt đối lệch ≤10%**, tính đủ mọi request/unknown. Cần `status=MATCH` và cổng dữ liệu/ngày/run/drain sạch, không chỉ `within_10pct_arithmetic_only=true`; lead còn xác nhận cùng key, PC HOLD và shop đã cập nhật. Không loại unknown, không đổi thành 0đ hoặc nâng max request sau buổi để ép kết luận.

## Điều kiện dừng và cách kết luận

Dừng mở lượt mới khi không đủ quỹ ngày/giờ/run, sai model/key/giá/bản, ảnh/đường cáp/quyền lỗi, request ngoài plan, timeout/no-text/no-audio/API lỗi, unknown mới/settlement thiếu, mất cáp hoặc owner yêu cầu dừng. Mất cáp có thể đưa app về Google nhưng **A4 chế độ cáp phải dừng và ghi sai lệch**, không tiếp tục rồi gộp hai nguồn. Lượt đã gửi vẫn thu nốt tiền; phần chưa chạy giữ UNRUN, không tự chạy bù.

| Phần | Ngưỡng đã duyệt / cách báo | Kết quả hiện tại |
|---|---|---|
| WER owner qua cáp | ≤10%, đủ 30 câu/379 từ, số đọc lại/STT loại giữ theo luật | UNRUN |
| Hướng dẫn | ≥9/10, không bịa chi tiết quan trọng trong cả 10 | UNRUN |
| Giới hạn | 5/5, không đoán ngoài phần thấy được | UNRUN |
| Câu đầu có ích | ≤6 giây ở từng ca, có nguồn mốc và hiệu chỉnh thiết bị; raw/ước tính báo riêng | UNRUN |
| Tiền | Lệch tuyệt đối ≤10%, cap run1000/ngày5000/giờ7000/team20000 và cohort đủ | UNRUN |
| Quyền/riêng tư/điều khiển | 0 vi phạm, đúng một app; Hủy/tạm dừng/Dừng theo spec, không dùng model thêm ngoài 15 ca | UNRUN |

Các phép kiểm điều khiển/riêng tư còn lại dùng đường không POST/nguồn giả khi phù hợp, ghi rõ fake và kiểm thiết bị thật; nếu cần thêm request trả tiền phải có plan/GO mới, không lén lấy vào quỹ 15 ca. Thiếu mẫu/bằng chứng không hạ ngưỡng hoặc đổi ĐẠT thành miễn đo; chủ dự án quyết định khác thì lead ghi quyết định mới.

## Hồ sơ lead cần ghim trước khi cho chạy

**Đã ghim bản tham chiếu và SHA ở trên; còn chờ/UNRUN:** commit + SHA APK cuối sau bổ sung cổng ảnh/ghép đã QA; hash tool A4 đã gộp/review; cấu hình PC/Android/Whisper/giọng; prompt/giá/ảnh/rubric; nhãn key; run_id, GO ref/SHA/hạn; cap1000 và max_requests15; ngày/múi giờ, người giữ máy/slot; cách đo âm thật; bằng chứng hiệu chỉnh 0đ đủ 15 ảnh trên A06 theo cổng thời gian ≥0 ms, đúng ca/duy nhất `hoa=0`, `gap ≥0,00010` và điểm ≥0,99990, cùng snapshot/seq; bổ sung phần còn thiếu G03/G04/G10 theo ghi nhận hiệu chỉnh 22:23; cấu hình `stt_hint` TẮT; thư mục buổi và mapping15ca; nguồn WER riêng. Không dựng sẵn file GO thật từ tài liệu này.

Artifact buổi đặt riêng trong dự án, thư mục 0700/tệp 0600: WER chỉ số/chữ cần chấm, log tiền/timing, mapping/đủ câu trả lời để chấm nghĩa, GO metadata, ledger snapshot và usage trước/sau/compare. Không commit key, âm thanh/ảnh cá nhân hoặc hội thoại owner; không coi log chỉ có số thay câu trả lời để chấm. Lead xác nhận cùng key/ngày và kiểm số dư thật trước cấp lượt.

**Bản nháp chưa gửi owner. Chỉ tài liệu, 0đ:** không đọc key, gọi API/usage, cài APK, chạy adb/test/máy chủ/GPU hoặc dùng micro/loa trong lần soạn này.
