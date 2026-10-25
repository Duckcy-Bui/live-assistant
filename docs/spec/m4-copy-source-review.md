# M4 — rà nguyên văn câu chữ và điều kiện hiển thị

**ĐÚNG trong phạm vi được giao**, không có chỗ lệch nguyên văn mục 6.8 hoặc câu hứa tóm tắt/gửi dữ liệu mới. Chỉ source-only, không build/test/UI/A06/API; đây không phải nghiệm thu tính năng, cổng tiền hoặc phê duyệt bật cờ.

Phạm vi khóa: **`1a3ee9763ddae759f34082647b589be7e4fc9782..1a5cfc3123058375b90047ce135fdda89a3803e6`**, gồm source `c11167bf34f30dc3b5176248d0d2dd9fa8551aa9` + `97ccbfee65ad9dc8bcaf2b1e2be36be5c45fc981` + `020c007e1009656a323d8338659b7331d4f0ea42`; HEAD cuối thêm bằng chứng, không đổi sản phẩm. Đối chiếu PO **`a112039e28406e8db82f56f10fafe6b6971c421d`**, `android-ui-copy.md` mục 6.8. Không mở lại verdict M3 hoặc rà toàn bộ kho M1 ngoài delta này.

Các đường dẫn ngắn dưới thuộc `android/app/src/main/java/vn/live/assistant/nho/`, số dòng ở HEAD cuối.

| Phần rà | Bằng chứng nguồn và kết quả |
|---|---|
| Nguyên văn | `CauTaoGhiChu.kt:5`–`21`: **13 hằng + 4 mẫu chèn tên hồ sơ** khớp toàn bộ câu tại 6.8. Có dấu tiếng Việt, dấu ba chấm, nhãn Tự ghi, dấu chấm/phẩy đúng. Hủy dùng lại `CauCaiDat.HUY`; nhãn sáu trường/lỗi nội dung kế thừa 6.7, không tạo bản dịch khác. |
| Nháp và hành động | `GhiChuActivity.kt:168`–`193`: Tạo ghi chú mở bản mới/form trống, hiện “Nháp tự viết, chưa lưu.”, phạm vi không gọi model và nguồn Tự ghi. Lưu ghi chú chỉ mở xác nhận, không tự báo thành công hoặc ghi tại bước mở. |
| Xác nhận lưu | `GhiChuActivity.kt:236`–`255`: một hộp Lưu ghi chú này?/nội dung đúng hồ sơ, nút Xác nhận/Hủy. Chỉ nút Xác nhận gọi `m.tao.luu`; Hủy/bấm ngoài bỏ xác nhận, còn bản nháp. Sau lỗi không tự lặp tạo bản khác. |
| Thành công/lỗi | `GhiChuActivity.kt:245`–`251`: gọi controller trên I/O rồi mới đặt câu đã lưu; lỗi đi qua thông báo chưa xác nhận/nhóm nội dung. Không gắn thành công lúc tạo ID hoặc đóng hộp. Việc readback bên trong M1 là contract đã có, không được chạy lại/đánh giá độ bền trong review này. |
| Đủ 20 bản | `TaoGhiChu.kt:14`–`19`, `28`–`31`, `48`–`51`: đọc snapshot của đúng hồ sơ, chỉ phát `profile_full` khi đủ giới hạn; kiểm lại trước gọi save. `CauTaoGhiChu.kt:20`, `23`: đúng câu đầy và không tự xóa bản cũ. M4 giữ epoch bản mở, không lấy epoch mới để retry; nhận xét nguồn này không thay QA kiểm race/atomic của M1. |
| Chưa kiểm được số lượng | `CauTaoGhiChu.kt:29` và `GhiChuActivity.kt:89`–`110`: lỗi khi kiểm/mở tạo dùng “Chưa kiểm được số ghi chú…”; lỗi trong lúc ghi dùng “Chưa xác nhận được đã tạo…”. Không đổi lỗi đọc bất kỳ thành lời đã đủ 20. |
| Cờ tắt | `GhiChuActivity.kt:184`–`187`, `174`; `TaoGhiChu.kt:13`–`18`, `33`–`34`, `48`: nút mở/lưu bị ràng buộc cờ, controller kiểm lại khi mở xác nhận và ghi. Hai câu khóa master/profile đúng nguyên văn, không có lời tự bật nhớ. |
| Nhãn nguồn | `GhiChuActivity.kt:218`, `283`–`305`: chỉ `scope.kind=manual` + mục `user_reported` được hiển thị Tự ghi. `assistant_said` và `user_confirmed` vẫn đi qua nhãn cũ. `TaoGhiChu.kt:36`–`38`, `49`–`51` giữ wire user_reported/scope manual, không thêm source/schema mới. |
| Ranh giới lỗi | `TaoGhiChu.kt:52`–`59`: chỉ các lỗi nội dung được biết là trước ghi được cho sửa nháp/xác nhận mới; đầy/không rõ kết quả khóa đường lưu và giữ chữ để người dùng kiểm. `CauTaoGhiChu.loi` không echo mã lạ hoặc nội dung note. Không hứa lỗi nghĩa là chắc chắn chưa có tệp. |
| Không hứa gửi/tóm tắt | Hai câu phạm vi/nội dung xác nhận ở `CauTaoGhiChu.kt:9`, `19` đều nói **không gọi model**. Delta tạo mới chỉ nối controller tới kho, không thêm nút/tác vụ tóm tắt, model, POST hoặc TTS. Không dùng câu “Đã lưu” để hứa ghi nhớ đã được đính vào hội thoại. |

Không thấy sửa `CauNho.kt` hoặc tệp dưới `brain/memory/` trong range; không lấy lại các commit M3 ở nền tạm khi bàn giao. Trường hợp chưa triển khai hộp bỏ nháp thì không yêu cầu thêm: mục 6.8 chỉ quy định câu “Bỏ ghi chú tự viết chưa lưu?” **nếu có** hộp đó. Hủy form hiện bỏ nháp, không ghi note.

## Pin và giới hạn kiểm

- `CauTaoGhiChu.kt`: SHA256 `4911a1d37c2df10567e4938fe241178b55b0d231eac55e995bb5065090a11691`.
- `TaoGhiChu.kt`: SHA256 `f5689f28d7f85557d5a4a79353325efeaebf47a30af7bb8ca7cddee84714f785`.
- `GhiChuActivity.kt`: SHA256 `16fa9c354f0d31e4db2cab38e3fa8d3e9b809ddc7aa504e40ec310c9a8c19c6a`.

Đã đối chiếu tĩnh từng hằng/mẫu với tài liệu, đọc delta Activity/controller và test copy `CauTaoGhiChuTest.kt`. **PO không chạy các test.** Báo cáo frontend `android/evidence/memory-m4-020c007e/README.md` ghi archive cuối 426 JVM, lint 0 lỗi/9 cảnh báo và APK SHA `67dbad7ccf64cb85220c2647a03d1999c4521e8480c480754e746b2407e41042`; đó là bằng chứng người làm, không phải số PO chạy độc lập. Không đọc dữ liệu note thật, key, APK trên máy hoặc hội thoại.

Không có blocker **về câu chữ trong range này**. Cờ vẫn tắt; nguồn không thay bằng chứng render/IME/recents/chụp màn hình, Android FS/kill-reopen, kiểm race/ghi bền, hay quyết định owner AM1–AM4/GO của lead. Không sửa code frontend hoặc tài liệu copy đã chốt.
