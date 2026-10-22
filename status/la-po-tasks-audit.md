# T4.53 — đề xuất cập nhật trạng thái TASKS.md

Hoàn tất đối chiếu **2026-10-23 02:48:20 +0700**. Chỉ đề xuất; **không sửa TASKS.md**.

- Mốc main: `751e1505230accea155dfbbb6bdb9ad43531f472`. SHA256 TASKS cây chính: `a0ed5f3ad5bdca2cda943f9b7b214a380fb6fe2e39bbe056efd14cfaaeedc8cf`. File điều phối có thể có thay đổi chưa commit của lead; không đồng nhất với blob TASKS tại commit main.
- Rà **36 dòng chưa đóng trọn vẹn**, gồm done-nháp/code/offline/có điều kiện. Dòng done trọn vẹn không mở lại. T4.50 đã được lead đóng trong lúc rà, ghi chuyển tiếp cuối bảng.
- Kiểm lịch sử main, merge và nguồn cherry-pick -x; có object ở nhánh không chứng minh đã gộp. Không lấy test thành phần thay nghiệm thu; không chạy test/runtime/API/GPU.
- Đã nhường ưu tiên T4.54 lúc B có hash, sau đó cập nhật cả lần gộp B 02:44. Nhận định chỉ đúng tại mốc trên; lead kiểm thay đổi mới trước khi áp dụng.

## Bảng đề xuất

| Việc | Đang ghi | Đề xuất | Bằng chứng và phần còn chờ |
|---|---|---|---|
| T0.1 | doing | **Review môi trường** | f080b8e, cf68c54: repo/cấu hình team đã có; Git không chứng minh đủ agent/pane đang chạy. Lead xác nhận phần môi trường, không kiểm pane ở lượt này. Tiêu chí 5 agent đã cũ so team 7. |
| T0.2b | review (dd82422; 76 test pass) | **Done** | dd82422 → ba78143: parser/test đã review/gộp, 76 test theo trạng thái nguồn. |
| T0.2c | review (81b4800; 106 test QA; observe19:47:53) | **Done** | 81b4800 → ec3367e: đã gộp qua cherry-pick -x; 106 test/observe theo trạng thái nguồn. |
| T0.3 | review (la-brain; 12 test giả; chờ lead review/reboot) | **Review: code đã gộp, chờ reboot** | 156d3d0 → 40cf0e3. Chờ CHỦ DỰ ÁN chọn giờ reboot; lead thử cả team tự trở lại ≤10 phút. 12 test giả không thay bài thật. |
| T0.3b | review (ce8fc4e; 19 test, systemd verify PASS) | **Review: code đã gộp, chờ reboot** | ce8fc4e → 0557532. 19 test/systemd verify có trong báo cáo; cần lead xác nhận bật service và giờ reboot được CHỦ DỰ ÁN đồng ý, không suy từ commit rằng service đã chạy. |
| T1.1 | review (thiếu đo tiếng vọng + mẫu giọng thật, cần chủ dự án) | **Giữ review thiết bị thật** | be29da8, 6ec699c, caf2db7: đã có Whisper/VAD/đo đường loa thô và kế hoạch nói chen. Sửa “thiếu đo tiếng vọng” thành còn đo với Firefox/thiết bị đang dùng, tai nghe và WER giọng CHỦ DỰ ÁN trong G2/G3. |
| T1.2 | review (chờ chủ dự án nghe, chọn giọng) | **Done phần spike; nghe thật ở G2** | be29da8: voice.md ghi khoảng 460đ ≤2.000đ, mẫu/độ trễ có. d676be8/L-37 đã chọn mặc định Ngọc Huyền, không còn chờ chọn giọng để đóng spike. CHỦ DỰ ÁN vẫn nghe/đánh giá thật ở G2. Không cộng phí thí nghiệm về sau vào spike cũ. |
| T1.4 | done phần agent (`032c8f6`); thử màn hình thật gộp vào nghiệm thu GĐ2 (L-06) | **Giữ done phần agent** | 032c8f6 → fd99b6d; còn chia sẻ cửa sổ/con trỏ thật với CHỦ DỰ ÁN theo L-06. Smoke giả không thay nghiệm thu. |
| T2.1 | done-nháp (fe321df, e759ce7) | **Done hợp đồng, bỏ nháp** | fe321df, e759ce7, 5c61660, 2789ad2, 8f2880b: đã cập nhật L-14/L-17/L-22, dùng trong app thật; chưa phải nghiệm thu thiết bị. |
| T2.3 | done-nháp (df90354, la-voice đã đối chiếu e759ce7) | **Done hợp đồng, bỏ nháp** | df90354, a52be6f: WebSocket đã có các mục dùng trong app/bảng tiền hiện tại, không còn vướng nháp đầu. |
| T2.7 | doing: khung + voice/brain giả xong (`8701535`, 35 test); chờ contract brain để nối module thật | **Done phần nối module** | 8701535, 7a473ba, 5d51b1a, 283648f: đã nối module thật và chạy A, bỏ chờ contract brain. Bài 10 phút/không lỗi theo T4.6/T4.56 vẫn mở. |
| T2.4c | review (34f250d; giữ ba hồ sơ khác và bộ lời chuẩn) | **Done sửa gợi ý** | 34f250d → 332f13b. Bốn tên đã gộp, WER giọng thật vẫn thuộc G2 với CHỦ DỰ ÁN; không giữ review commit đã đạt. |
| T2.5b | doing | **Done kế hoạch/công cụ/test offline** | a6fd709, dc1f8dd, c8f3037 → 64e996d: kế hoạch v3 L-11–L-26, 215 kiểm thử T4.4 bao phủ bước đồng bộ cũ. Không phải nghiệm thu live; cập nhật L-43–45 là T4.57. |
| T5.6 | done code (ac1d133 + frontend be24519 gộp main; observe=false; OBS-B/D/E chưa chạy; ngưỡng chờ duyệt Q1–Q4) | **Giữ done code; bỏ chờ duyệt** | ac1d133 → 697af49; be24519 → ab2ffb0; 34a13b3, 30a9ddd: Q1–Q4 đã duyệt L-38. observe=false tới sau G2 theo L-41/T5.30; OBS-B/D/E chưa đo, API cần GO riêng. |
| T5.12 | review: v2 theo brain.md mục 9 (`df21556`) + câu chữ ui-copy mục 9 (`24b1635`), đã trong main; chờ brain thật T5.11 để thử nối (hiện FakeBrain) | **Done code/offline** | df21556, 24b1635 → 3ea1b9c; d54b912 → bcc8070; 03b871a: bỏ chờ brain thật T5.11, đã có nối theo contract thật. Chính sách L-39 đã duyệt; mở cờ sau G2, chưa ghi nghiệm thu model/owner. |
| T5.13 | done offline (f0de83a gộp f1c54f8; 40 ca OBS-A chờ duyệt Q1–Q4 mới chạy model) | **Giữ done offline; đổi lý do chờ** | f0de83a → f1c54f8; 34a13b3, 30a9ddd: 40 ca sẵn, chưa chạy model. Không còn chờ Q1–Q4; chờ G2/mở cờ T5.30 và GO la-lead L-43. |
| T4.2 | doing | **Done phần session/trace/nối** | 23d4dad → a314421; 319757f → 0c9d464; c8f3037 → 64e996d: có session/bridge/mốc trace và test T4.4, đã dùng A/B. Không đồng nhất với đo loa/thiết bị thật. |
| T4.6 | doing (bản thật chạy từ main 20:18; tự test 9 lượt 20:21–20:26, xem docs/spike/t4.6-lead-selftest-20261022.md; chờ T4.10–T4.12 rồi chạy lại 10 phút) | **Giữ doing; đổi phụ thuộc** | fe36c3a, 7a473ba, 5d51b1a, 4f3a75d: T4.10–12 đã qua; B có N01 mất câu/N02 chậm. Chờ L-44 và T4.56 một phiên ≥10 phút/≥30 lượt trên bản cuối; sau đủ điều kiện mới hỏi CHỦ DỰ ÁN giờ G2. |
| T4.17 | doing (số đo phí huỷ xong, voice.md mục 10; cần công cụ chụp usage T4.21) | **Done công cụ/báo cáo** | 21a8dca, d7ec0aa → 5b4fff4; 34d9d42: shop_usage/recost_run/bảng 32 lượt đã có, bỏ chờ T4.21. Phí huỷ Gemini được đo, nghi Sonnet không còn căn cứ sau L-42; đối soát G2 vẫn đánh giá riêng. |
| T4.29 | done có sự cố: 22 ca 0 lỗi, shop +6.840,52đ vs ledger +456,37đ (L-36); chờ chủ dự án xem log usage shop | **Done lần chạy cũ; bỏ chờ log** | f28a94e → 45257d0; 6f13198 → a0538f8; 79ed1b2, 2b12ddc: giữ raw 6.840,52đ/456,37đ, G2-03 cũ UNASSESSED key chung. CHỦ DỰ ÁN đã xác nhận AB Slides L-42/key riêng L-43; không gọi đây là phí huỷ Sonnet xác nhận. |
| T4.12 | done bản cuối: 32/32, 676 s, 0 lỗi/0 mất câu; Enter p50/p90 5538/7069 ms (7/15 >6 s); chờ 5 s 1143/1961 ms; nghĩ kỹ 0/2 vào Sonnet (STT Piper); tiền shop 604,38đ vs ledger 695,61đ (+15,09%, code trước T4.22) | **Giữ done báo cáo cũ** | e606f3e, ccaaa37 → 06f4004: 32/32 là đã chạy, không phải 32 nội dung đúng/G2 đạt. Giữ số thô; key chung không quy hết chênh phí cho Live Assistant, không thay bằng số A/B. |
| T4.32 | review (2e83227; đã cập nhật T4.29/L-36; bảng 1 trang) | **Done bản tài liệu đã giao** | 2e83227 → a104d2c: đã gộp cập nhật T4.29. Cập nhật A/B/L-43–45 là T4.57 mới. |
| T4.42 | review chờ log shop (82cdf76 trên 09369bb, sonnet_enabled=false; trần 100đ/lượt nghĩ kỹ là đề xuất, chưa duyệt; CHƯA gộp) | **Giữ review, đổi lý do chờ** | 82cdf76, 09369bb ngoài main. 79ed1b2, 2b12ddc: log/key đã rõ L-42/L-43, bỏ chờ log. Sonnet vẫn tắt; trần 100đ/lượt nghĩ kỹ là ĐỀ XUẤT cần CHỦ DỰ ÁN duyệt và lead quyết mở/GO. Đo B Haiku không thay đo Sonnet. |
| T5.30 | chờ G2 | **Giữ chờ G2** | 8dd394d ngoài main; 30a9ddd, b70954d: chính sách đã duyệt, còn CHỦ DỰ ÁN nghiệm thu G2, lead gộp cờ và cấp GO bộ 40 ca. Không mở sớm. |
| T4.51 | review chéo (f60bca6; la-lead đã đọc engine/config, la-voice đang review) | **Review bản sửa** | f60bca6: có test offline, chờ kiểm gộp tại mốc bên dưới. B chưa dùng L-44, N01 cần đo lại; không tự tính fix đã chữa xong lần B. Quyết định 5811957. |
| T4.52 | review chéo (f60bca6, cùng T4.51) | **Review bản sửa** | f60bca6: ghi 1.012 test +137 subtest, 50 vòng/ca dưới tải trong ghi chú; chờ lead gộp nếu còn ngoài main, không đóng chỉ vì object tồn tại. |
| T4.53 | todo | **Review: bản rà đã xong** | 0274dda giao việc; đầu ra status/la-po-tasks-audit.md này do lead tự commit. Không sửa TASKS, không tự commit cây chính. |
| T4.55 | chờ T4.50 | **Bỏ chờ B; làm offline trước** | 812d0ef, 4f3a75d: B xong, chuẩn bị runner 10 ca giới hạn đúng setup. Chạy thật cần GO mới, chưa có báo cáo gộp tại mốc rà. |
| T4.56 | chờ T4.50 + T4.51 | **Chờ bản cuối/GO, bỏ chờ B** | 812d0ef, e36b5af, 5811957: B đã gộp; còn L-44/lead chọn bản cuối và GO cho ≥10 phút/≥30 lượt liên tục. Fresh-session-per-case 8–9 phút không thay bài này, chưa đo. |
| T4.57 | todo (T4.54 xong) | **Doing sau bản rà** | 812d0ef, ddac5c1, e36b5af: T4.54 đã xong; lead giao 02:44 cập nhật ba docs L-36–45, B 16/20 và hướng thử Haiku 5.5/L-44. Không còn chờ B chấm. |
| T4.58 | done phần offline (gộp 82f8160: 9/9 mục đạt với nguồn giả; còn portal thật, con trỏ thật trong buổi); chạy lại smoke trên main sau khi gộp ứng viên | **Done offline trên bản B đã gộp** | 82f8160 → ef43a17; adb6c9c → 751e150: đã chạy lại main e36b5af, 9/9 nguồn giả, unit 46/46, pytest 94 + 2 bỏ qua, smoke-ws 99/99, Firefox 16/16, a11y 19/19. Portal/con trỏ/loa-micro thật vẫn cần CHỦ DỰ ÁN trong G2; không còn chờ chạy lại nguồn giả trên bản B. |
| T4.60 | todo (sau T4.51) | **Giữ todo/doing theo agent** | ab23cd0, 1240671: tách offline nhóm giá/preflight và 1 probe sau GO, trần 20đ. Haiku 5.5 chưa được đo khả dụng/chất lượng, không ghi là mặc định đã thay. |
| T4.61 | todo (làm cùng T4.60 phần 1) | **Giữ todo, chưa thấy bản gộp** | ec7d537: mới giao header_ms, offline cùng T4.60 phần 1. Không suy từ assignment hoặc TTFT rằng trace header đã xong. |
| T5.19 | review (3796b5c + 5f17259 bổ sung STT; ui-copy + user-guide, chỉ docs); bổ sung suspend adcc1a4, cherry-pick riêng để giữ v4 chưa gộp | **Done tài liệu** | 3796b5c → 084cea7; 5f17259 → da39f8f; adcc1a4 → 87aaec9: bản chính/STT/suspend đã gộp; 87aaec9 có nguồn -x, không cần gộp toàn nhánh v4. |
| T5.20 | FAILED lần 3: đủ 3604,6 s, 4 lỗi cố ý qua, GPU về 0 sau 0,998 s; NHƯNG phiên mới sau restart 0/122 câu được phát (Player.daDungDen không reset) → la-frontend sửa, rồi chạy lại | **Giữ FAILED/chờ chạy lại** | 19b06b4 → a3a2edb; 3675131 → 2d29a39; 7a80505 → 7719f94: lỗi Player đã sửa/gộp, bỏ chờ frontend viết fix. Chưa thấy soak ≥60 phút đạt sau fix; unit/smoke/A/B ngắn không thay soak. Chờ lead xếp slot. |
| T5.14 | review bổ sung (d6b4647; đồng bộ rate_limit/retry_at_ms đã chốt; bản đầu e90122d đã gộp) | **Done tài liệu** | d6b4647 → da39f8f; e90122d → 1c68446; 4bb92b0: bản đầu/bổ sung rate_limit/retry_at đã gộp, frontend đã áp; chính sách L-38/L-39 đã duyệt. |

## Phần cần chủ dự án

- **T0.3/T0.3b:** chọn giờ reboot để lead kiểm team tự trở lại ≤10 phút. Chưa có bài thật chứng minh trong phạm vi rà.
- **T1.1/T1.4, phần nghe T1.2/G2:** hẹn đo WER giọng thật, loa-micro/tai nghe, chia sẻ cửa sổ/con trỏ thật. G2 chưa nghiệm thu, B 16/20 chưa đạt 18/20.
- **T4.42:** trần 100đ/lượt nghĩ kỹ còn là đề xuất cần duyệt; Sonnet vẫn tắt. Nguồn chương trình dùng key chung/key riêng đã giải quyết, không giữ blocker log cũ.
- **Không còn chờ duyệt:** Q1–Q8 (L-38/L-39), chặn ngủ (b) (L-40), AB Slides (L-42), key riêng (L-43). Mở cờ quan sát/nhớ vẫn phải chờ nghiệm thu G2 theo L-41, không phải xin duyệt chính sách lần nữa.
- GO API/slot máy/GPU, review/gộp code/xếp soak do lead điều phối. API chỉ mở có điều kiện L-43; không ghi HOLD tuyệt đối còn nguyên hoặc tự hiểu được phép gọi.

## Chuyển tiếp và kiểm lịch sử

- Đã đóng trong lúc rà: **T4.50** nguồn `4f3a75d`, merge `f41306b`, đủ 22 ca đích (N01 mất câu/N02 chậm); **T4.54** `4aa9ec6` → `ddac5c1`; **T4.38/T4.41/T4.39** gộp B `e36b5af`; **T4.59** `f51bfe7` → `ad3dd48`. Các dòng này được rà khi còn mở ở đầu buổi, nay không nằm trong 36 dòng còn mở. Done lần chạy/code không có nghĩa G2 đạt.
- T4.38/T4.41: nguồn 23e4712/83193f5 không ancestor nhưng bản -x 473e89b/53c313c đã ở main qua e36b5af. T4.39 dùng rebase thay 0a4d2ac: efa4b2b ghi nguồn -x da6e5ac. Không kết luận chưa gộp chỉ vì hash gốc không ancestor.
- T5.19: adcc1a4→87aaec9; T0.2c: 81b4800→ec3367e, cần đọc -x.
- T4.51/T4.52: nếu main gộp sau mốc rà, chuyển done code/offline bằng hash gộp mới, vẫn giữ bài đo sau L-44 chưa chạy. T4.53 file điều phối do lead tự commit.

Kiểm Git tự động cho các hash dẫn (không phải kết quả runtime):

| Hash | Commit đầy đủ | Trong lịch sử main tại mốc | Bản -x trong main |
|---|---|---|---|
| `0274dda` | `0274ddaa3bb3e9bc9677ea5e5e4e87b5dcec855c` | Có | — |
| `032c8f6` | `032c8f6d2cc4a06216a49dccff65bff370ed42b1` | Có | — |
| `03b871a` | `03b871a62922f473919385f8f1599e07a6b68143` | Có | — |
| `0557532` | `05575327f412f3ca069ad021d00ee43bf95aa39a` | Có | — |
| `06f4004` | `06f40040c25eee7f6d6784d0b5ef2c8ee79a4580` | Có | — |
| `084cea7` | `084cea749ff05c8fe2c2fe5906677856373e0474` | Có | — |
| `09369bb` | `09369bbb0984acb83c61dd0463a90849fdcb0fd0` | **Chưa** | — |
| `0a4d2ac` | `0a4d2ac8a8a010cc7105e16e93006f0abb5798b1` | **Chưa** | — |
| `0c9d464` | `0c9d464e76d4209a9c6746cb2a2d31adb0223fb0` | Có | — |
| `1240671` | `12406712eafe5af6335afe5ffa0f3333d8cefa38` | Có | — |
| `156d3d0` | `156d3d095077a0f8c875b44916ce10e41b35bc26` | Có | — |
| `19b06b4` | `19b06b445ad9a610c8430587f9096022191fcd0f` | Có | — |
| `1c68446` | `1c684465e2fa478e2a482b1b30cd8618a227076d` | Có | — |
| `21a8dca` | `21a8dca3cea13bc1b438820a922fc8cd6de7f909` | Có | — |
| `23d4dad` | `23d4dad4c9d102833284d80bbfb73f48f6eb56c8` | Có | — |
| `23e4712` | `23e4712cc52115464a4dc2733a0807986f7cfb4b` | **Chưa** | `473e89b` |
| `24b1635` | `24b1635a72a0c4df9e4d9a32fcd7c4fedd08a0aa` | Có | — |
| `2789ad2` | `2789ad2dd94c0ac1ad2686b326b4e05e29a604be` | Có | — |
| `283648f` | `283648f0e7273c55d29e9b73939c7d0fbd5ba903` | Có | — |
| `2b12ddc` | `2b12ddcda84af852ee534a0dc2d0acaeab12e8dc` | Có | — |
| `2d29a39` | `2d29a39e19c62125918f6c7813088c0334028141` | Có | — |
| `2e83227` | `2e8322727e9878407b1834a12ac210bbe4083d9f` | Có | — |
| `30a9ddd` | `30a9dddb971f66eb8d7e2d30208268ab0b40c84d` | Có | — |
| `319757f` | `319757f407fa59d8e7553b5cc27cfde06d71fcea` | Có | — |
| `332f13b` | `332f13b4bfab1d39622c64b12cf0f6dc6e83b306` | Có | — |
| `34a13b3` | `34a13b34907e6861ae47f464def8ec7b019ba089` | Có | — |
| `34d9d42` | `34d9d42a3499ee5733222da35f52614ba7baf1de` | Có | — |
| `34f250d` | `34f250d838d378c96737ca9d4f57276fb75b4edf` | Có | — |
| `3675131` | `3675131b4caefde81f8c01e60c9f690401e8f220` | Có | — |
| `3796b5c` | `3796b5cc6a4286014a3242c0d86dfc5a76423ef6` | Có | — |
| `3ea1b9c` | `3ea1b9c9c401c1b08f384cd69638ed33695f4d0e` | Có | — |
| `40cf0e3` | `40cf0e3053b8206cba7a9e81d41b5f805236dffb` | Có | — |
| `45257d0` | `45257d0fad96478ed7b0200b1005caa1e7b7e241` | Có | — |
| `473e89b` | `473e89bd885f45901df021fdcfad96dba45f6705` | Có | — |
| `4aa9ec6` | `4aa9ec673ae034aa28da1e6d8a6a3057ac56a0dc` | **Chưa** | `ddac5c1` |
| `4bb92b0` | `4bb92b0a0d8e9685d2b268273fbf8117ffa9d39c` | Có | — |
| `4f3a75d` | `4f3a75d1e52753d75924473f34fad11e59fa9918` | Có | — |
| `53c313c` | `53c313cbcf2849322f43ff69e0b0041d5489e2cc` | Có | — |
| `5811957` | `581195731882391df2290f4c7e538326396e0db9` | Có | — |
| `5b4fff4` | `5b4fff4a915e8cd7fcf60c644eafce28e40a4f36` | Có | — |
| `5c61660` | `5c61660182a507976758c77371f740b92da0d4b8` | Có | — |
| `5d51b1a` | `5d51b1a648c7473db29453996189a39b566138df` | Có | — |
| `5f17259` | `5f172598ed58d197a0bef5ea5c97094a44794dd7` | Có | — |
| `64e996d` | `64e996dc17bf6f81969d8148290d242522c6efbf` | Có | — |
| `697af49` | `697af495d89c02a172594412377bfcfe2ea77289` | Có | — |
| `6ec699c` | `6ec699c97985178a567f94fbf196d8a14e1cef9c` | Có | — |
| `6f13198` | `6f13198ab0c87f3dc021bbfeba720d603b51a87f` | Có | — |
| `7429d55` | `7429d558fd6c875af97659d8d9b6114d1d9f27e1` | Có | — |
| `7719f94` | `7719f941ee0cda5eebbe6e168cae31d1e705f184` | Có | — |
| `79ed1b2` | `79ed1b26bba2328b0e5fc94f14be39ddd49e7901` | Có | — |
| `7a473ba` | `7a473baf2e53c7224570a76103bf8c2cb9ad9c47` | Có | — |
| `7a80505` | `7a80505b39908a3af525ac8425926599b2f12ce1` | Có | — |
| `812d0ef` | `812d0ef0ad77634114035f19302cdb12bca34d72` | Có | — |
| `81b4800` | `81b48002c0591829a40f6f03f2a0e5e4a1002fdc` | Có | `ec3367e` |
| `82cdf76` | `82cdf762c92f922faf5fd7ee828034b31f60def5` | **Chưa** | — |
| `82f8160` | `82f8160d77e0cbb67d21c1e17203dd8c4f71a198` | Có | — |
| `83193f5` | `83193f5febd0fb10a440eb9f70d2393d5611ead2` | **Chưa** | `53c313c` |
| `8701535` | `8701535fa4fed179ad596d4bfda470882684dea9` | Có | — |
| `87aaec9` | `87aaec940d530738be5028cbef4760fa3027861e` | Có | — |
| `8dd394d` | `8dd394dddebfec1e36c72caf5a56e1860f369843` | **Chưa** | — |
| `8f2880b` | `8f2880b6dcb1c3a11d08618fc587789caea571b3` | Có | — |
| `a0538f8` | `a0538f8fbdd015e57f4b7d086281420ba210c552` | Có | — |
| `a104d2c` | `a104d2c11d20dab5cff69ecb70c4e3cd23ed0db6` | Có | — |
| `a314421` | `a314421c0daebb3680fdb827e39498b9589f41cf` | Có | — |
| `a3a2edb` | `a3a2edbe8dde625b63b8d78e52fd366fb6412683` | Có | — |
| `a52be6f` | `a52be6f81fb9a84aaae4599262ad606de83b8195` | Có | — |
| `a6fd709` | `a6fd709279ff0bfd6ecfb5b6e1ab80a0afdf86ff` | Có | — |
| `ab23cd0` | `ab23cd0bd7b3302562e8eb9e88bebdc51d07485b` | Có | — |
| `ab2ffb0` | `ab2ffb0e9ccba567f32e0b27aa67cbeb66457d89` | Có | — |
| `ac1d133` | `ac1d133e092b44cfbec5435fbe69ba7becd27792` | Có | — |
| `ad3dd48` | `ad3dd483b0e13a9cf53a7ca04e6c0f158a2eb7b2` | Có | — |
| `adcc1a4` | `adcc1a465d3a91c4c948b7af0cbfe504e69e28c6` | **Chưa** | `87aaec9` |
| `b70954d` | `b70954d7e3c119e602fc1e42afbee63e8441df33` | Có | — |
| `ba78143` | `ba7814382fba01de522b86c50ad3869fd353cdb3` | Có | — |
| `bcc8070` | `bcc807032f419e8c56c08fa59174b7d228f7f3f4` | Có | — |
| `be24519` | `be24519890a49ff0c462742d14ffaa0e3f422616` | Có | — |
| `be29da8` | `be29da8d18d23d14b6de864f3e4ae02b11b0da19` | Có | — |
| `c8f3037` | `c8f30375957dc9996aaf3171f517419c5274e26d` | Có | — |
| `caf2db7` | `caf2db72add5ce33e58325874740f46d0a423287` | Có | — |
| `ccaaa37` | `ccaaa37bc61fb03e0c587d3a2f6366be23f7db2d` | Có | — |
| `ce8fc4e` | `ce8fc4e2082af5f39e043a801b4c625a68d629ab` | Có | — |
| `cf68c54` | `cf68c54207427b4c0633f0302f4e290bb6e43088` | Có | — |
| `d54b912` | `d54b912e8db3117fb6abf3dd61dbe87f74635783` | Có | — |
| `d676be8` | `d676be8f4982e200a1334c5cc798fc2206ccb3a5` | Có | — |
| `d6b4647` | `d6b464771108fb499c016026251b8d8b0fcc6988` | Có | — |
| `d7ec0aa` | `d7ec0aa4ec82fbb7ef7ab74bdf545d3045145f04` | Có | — |
| `da39f8f` | `da39f8f80aa2a60955820e8c98ddab8b15a7c3d2` | Có | — |
| `da6e5ac` | `da6e5acad7cc1c6edf5b8dab90a8d0fdcd7f4a5f` | **Chưa** | `efa4b2b` |
| `dc1f8dd` | `dc1f8dd0e3c9fdeabffb474d4d75319be63181d0` | Có | — |
| `dd82422` | `dd824220ed7735eabe06b016c48e94a2dd4a1fe5` | Có | — |
| `ddac5c1` | `ddac5c1276260c3c9afe0fb8f4261a3f29fca8b2` | Có | — |
| `df21556` | `df21556f766804536690809eff72becc88b8e462` | Có | — |
| `df90354` | `df903544f1cf0ba4c2670140f093820af13158de` | Có | — |
| `e36b5af` | `e36b5afb55fe8860a2f053d28c2798fcf44cfce5` | Có | — |
| `e606f3e` | `e606f3ed4797f6aede0b7cc6699493488732e786` | Có | — |
| `e759ce7` | `e759ce755c11e5bfbc8ad62585c068f1f356d29f` | Có | — |
| `e90122d` | `e90122df649f372e52ef92c2336bd80bee6e3a9c` | Có | — |
| `ec3367e` | `ec3367e7c98fcc804d1b22a3e86727d0b82d7719` | Có | — |
| `ec7d537` | `ec7d53755f1ddec954aa8f8c1a3ccf7e1bf3fbad` | Có | — |
| `ef43a17` | `ef43a17bd1862ee9d5b0abb56b517a9c94ae3a21` | Có | — |
| `efa4b2b` | `efa4b2b561e2c6b2747fb6390fbc4a31b7ca112b` | Có | — |
| `f080b8e` | `f080b8e124d1c409600ef3884eb18672d52bef50` | Có | — |
| `f0de83a` | `f0de83aa38087eb7a2b4f0ae942142eaadd9dc93` | Có | — |
| `f1c54f8` | `f1c54f8d2bcc7d4c23a56daf263f87a17a45b96f` | Có | — |
| `f28a94e` | `f28a94e0c8d30a4c22bab1ae9b989bf0aef624a5` | Có | — |
| `f51bfe7` | `f51bfe7528e67325b2b2d3fbf179108c6ed6d726` | Có | — |
| `f60bca6` | `f60bca698da56c394e9f2ca9f7d6b922c21c7189` | **Chưa** | — |
| `fd99b6d` | `fd99b6d61e2472d701170c0c2f3612f7a6b0bfc3` | Có | — |
| `fe321df` | `fe321df4db863e54c95c266c2d88ffa874d74efe` | Có | — |
| `fe36c3a` | `fe36c3a6d5ccdf4b52095e2487db9585c1a411a7` | Có | — |

Đã kiểm mỗi dòng chưa đóng có đúng một đề xuất, hash tồn tại/ancestor/-x tại đúng mốc, tiêu chí và lớp bằng chứng. Không sửa TASKS/code/config/profiles, không đọc key hoặc chạy API/GPU/8770/thiết bị. **Chi phí0đ**. File này ở cây chính; la-lead tự commit.

Bổ sung hash `adb6c9c` = `adb6c9c3f01eebfd7d34d2a5419fdb71d4b4bb68`, có trong lịch sử mốc main đã ghi.

Bổ sung hash `751e150` = `751e1505230accea155dfbbb6bdb9ad43531f472`, có trong lịch sử mốc main đã ghi.

## Bổ sung sau mốc rà

- **T4.62** vừa được giao ở `bf56f41` sau mốc main nêu trên: giữ **todo**. Chưa có commit triển khai trong lịch sử được rà. Phần viewer lấp vừa cửa sổ có quyền sửa/test offline; cạnh 1568 vẫn là đề xuất CHƯA bật, chờ lead xem ước tính token/tiền và kết quả nguồn giả. Chưa có quyết định chủ dự án mới được yêu cầu trong dòng giao việc.
