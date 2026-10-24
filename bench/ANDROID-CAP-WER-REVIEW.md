# Review bài đọc WER qua cáp bbfc8dd / dd55e06

Lead giao 24/10 11:42. **ĐẠT review nguồn và tool CPU trên chuỗi bbfc8dd +
79c5230bd2046099dfc500541667d1c30123e298**; các điểm gốc bên dưới đã khép ở phụ lục.
APK dd55e06 chưa chứa thay đổi filesDir của79c5230, cần bản ghép đúng hash trước cài.
App/source không thêm đích mạng/quyền; test Android thuần/JVM đạt, chưa kiểm thiết bị.

- Pin feature: `bbfc8dda7d3f58a9ce91938ef7267a7dad98a09c`.
- Pin app ghép: `dd55e0645dd533dc1bccf5acf629f4fc8ee82f32`.
- So baseline `228bb39` vừa được QA kiểm mạng/NSC.

## Kết quả đúng đã xác nhận

`cap_wer.py:15,24–25,37,40` gọi đúng `server.voice.wer` (`load_tsv/load_profiles`,
`score_row`, `summarize`), không chấm bằng bộ chia từ mới. Câu thiếu/không final
chấm bằng chuỗi rỗng, không bỏ khỏi mẫu số. Probe thiếu một câu giữ **30 câu/379 từ**
và tăng lỗi bỏ. Profile chỉ dùng danh sách từ kỹ thuật; không làm đổi công thức WER.

BaiDocCap chỉ gọi KenhCap hiện có; A2Activity chỉ gọi KenhCapWs.mo đã khóa loopback.
Câu chuẩn hiển thị trên trang; tin profile không kèm câu chuẩn vào STT prompt.
Diff manifest/NSC/ShopMessagesClient/KetNoiWs so228bb39 không đổi; mã mới không mở
đích mạng khác. `cap-thu` giới hạn đường app vn.live.assistant, không đọc app khác,
nhưng chưa đáp ứng yêu cầu run-as (R3).

QA xuất `git archive dd55e06 android` vào thư mục mới; chỉ thêm local.properties.
Clean assembleDebug/testDebugUnitTest/lintDebug offline: **259 PASS/0fail-error-skip,
lint0lỗi/8cảnh báo, 53s**. aapt2 permissions giống nguyên byte baseline **7 quyền**.
APK **22.998.599 byte**, SHA256
`d8a4aaa3d5369effbba8a9edded2022518a002ad1a1df69df5943287d0c3a3a1`.
Không lấy số frontend thành số QA; không cài APK.

## Phát hiện

| Mã | Mức | Vị trí | Bằng chứng / ảnh hưởng |
|---|---|---|---|
| R1 | P2 | `android/tools/cap_wer.py:26–30` | Dict ghi đè ID trùng; ID lạ bị bỏ, mode không kiểm. File31dòng có W01 rỗng rồi W01 đúng bị tính như30câu/WER0 mà không báo lặp; input modegoogle cũng được nhận như cáp. Cần kiểm ID duy nhất/known và modecap trước tính điểm, không tự chọn bản đẹp cuối. |
| R2 | P2 | `android/tools/cap_wer.py:63–65` | O_TRUNC/0600 không sửa quyền file đã có0644; vẫn ghi chữ vào file quyền lỏng. Output hardlink bị truncate, làm thay nội dung file khác. Cần tạo mới exclusive hoặc kiểm regular/nlink trước chmod/truncate; không sửa đích link. |
| R3 | P2 theo scope lead | `android/tools/cap-thu.sh:16–24` | adb shell ls + push/pull trực tiếp external app path, chưa dùng run-as như yêu cầu11:42. Đây là đọc đúng thư mục team, chưa thấy đọc app khác; vẫn cần đổi thao tác qua danh tính vn.live.assistant/đường cố định, xác nhận basename an toàn. |
| R4 | P2 | `android/tools/cap_wer.py:38,48,71` | Trường by không allowlist và in nguyên vào stdout. Probe by=OWNER_TEXT_FIXTURE_DO_NOT_PRINT xuất hiện ở dòng chốt. Cần kiểm enum/type trước chấm/in, không đưa metadata thô bất kỳ ra terminal. |
| R5 | P3 docs | `docs/spike/android-stt-usb-thu.md` bước6 | PC brainfake không làm client Androidfake. Hướng dẫn0đ giả định chưa key; trước smoke A3 phải xác nhận không có GO khả dụng hoặc điều kiện chặn POST do lead kiểm, không tự xóa key/GO và không tự thử câu thật để kiểm. |

Đã báo lead/la-voice ngay từ source và sau probe, không sửa production của owner.

## Probe CPU độc lập

`tests/fixtures/android-cap-wer-review/qa_cap_wer_probe.py`: **7 ca, 1 PASS/6 FAIL**
trên pin gốc (0,028s). Các FAIL là hồi quy yêu cầu sửa R1/R2/R4; R3/R5 là đọc nguồn.
Không thêm các probe RED này vào bộ pytest tự động: fixture dùng tên qa_*_probe.py,
chỉ chạy thủ công với QA_CAP_WER_SOURCE trỏ đúng nguồn ghim.

Có một lượt bootstrap đầu chưa tìm được package server do fixture thiếu sys.path;
đã sửa đường import trước khi thực chạy. Không tính lượt đó thành test PASS/FAIL.
Tất cả nội dung câu trong probe là fixture/corpus mẫu công khai, không đọc hội thoại
hoặc chữ chủ dự án. Raw log ở scratch QA; [JSON bằng chứng](results/ANDROID-CAP-WER-REVIEW.json)
ghim SHA APK/archive/build/probe và kết quả.

```sh
QA_CAP_WER_SOURCE=<checkout-ghim>/android/tools/cap_wer.py \
CUDA_VISIBLE_DEVICES= .venv/bin/python tests/fixtures/android-cap-wer-review/qa_cap_wer_probe.py -v
```

Không adb/API/GET/key/token/GPU/listener/thiết bị từ QA. Chờ hash owner sửa để
kiểm lại phần tool. Build/JVM không thay buổi 30 câu giọng thật hay kiểm cáp thực tế.

## Phụ lục 11:50 — kiểm sửa 79c5230

Đã đọc diff và chạy lại **7 probe QA PASS (0,014s)**; chạy **4 test tool owner
PASS (0,29s)** trong snapshot riêng, chỉ adb giả; bash-n exit0. Không listener/adb
/API thật. Nội dung log chỉ fixture. Probe output0644 được sửa để nhận main trả
rc2 là từ chối, kiểm sentinel không đổi; không ép đổi quyền file đã bị từ chối.
Đây là sửa hợp đồng probe, không bỏ kiểm an toàn hay sửa production.

- R1 khép: id unique/known; mode kháccap bị chặn, loai/by allowlist; sai loại số
  bị chặn. Missing row vẫn tính đủ30/379. Mode thiếu hiện mặc địnhcap để tương
  thích file cũ: khi dùng nghiệm thu phải giữ nguồn app/cấu hình/chế độ ghim,
  không lấy tên file thay bằng chứng chế độ. A4 wrapper sẽ yêu cầu metadata rõ.
- R2 khép: O_EXCL/O_NOFOLLOW0600; existing0644/hardlink/symlink bị từ chối, không
  truncate/chmod đích có sẵn.
- R3 khép nguồn + fixture: A2 nút5 dùng filesDir/a2; day dùng run-as cat stdin;
  keo exec-out run-as cat đúngpackage/path, basename chỉ mẫu thời gian, no-pull/
  no-sdcard, local noclobber/private. Chưa chạy thao tác này trên thiết bị.
- R4 khép: metadata by/loai chỉ enum; fixture chuỗi riêng không lọt stdout/stderr.
- R5 khép docs: bỏ smoke A3; bài thử chỉ A2 nút5/STT-only không cần key/GO/model.
  Đã đọc đoạn nguồn đường đi; source test owner có quét cấm brain/Shop, QA không
  nhận64JVM của owner thành số QA cho bản fix.

**ĐẠT ở mức source/tool CPU; chưa kết luận APK ghép/thiết bị.** Bản archive
dd55e06/259test ở trên chỉ là baseline trước79c5230. Frontend cần ghép sửa A2
filesDir cùng tool trước dùng; không áp script mới với APK cũ rồi coi lỗi tìm
file là mất dữ liệu. Dữ liệu cũ không tự xóa/di chuyển.
