# Kiểm test forced drain trên bản A3 2b40693

Kết luận: sửa fixture test, không sửa production. Chưa thấy race làm sai tiền trong nguồn được rà và hai tình huống JVM kiểm soát. Không suy ra xác minh Android/TLS hoặc cấp GO.

200 lần gọi nguyên test trên 2b40693 đều đạt (200/200, XML 0,761 s; Gradle 24 s); chưa tái hiện lần fail ngẫu nhiên frontend báo. Wrapper được lưu dưới `.kt.txt` để không tự thêm 200 ca vào suite thường.

Assert cũ suy từ “server chưa gửi EOF” rằng “transport client chưa thoát”. Suy luận này không đúng: disconnect có thể làm read ném lỗi, hoặc pump đã thấy forceUnknown trước read tiếp. Khi transport thực sự thoát, shutdown được phép hoàn tất. Trong ShopMessagesClient, abort giữ settlementClaimed; settleForced chốt unknown đủ reserve; pump finally hoàn tất transport; shutdown chờ cả settlement và transport. Không sửa các đường này.

Test mới dùng HeldReadConnection: chờ readBlocked thật, disconnect không nhả read. Tiền phải chốt unknown đủ reserve trước EOF; shutdown phải chờ; EOF muộn không đổi tiền, attempt_end và transport_end mỗi cái một lần. Ca đối chứng riêng cho disconnect nhả read nhưng nguồn chưa gửi EOF: shutdown hoàn tất hợp lệ, tiền vẫn unknown đủ reserve. Ca này cho thấy assert cũ có thể sai mà không có lỗi đối soát.

Sau sửa: 200 lần test mới + 8 lifecycle = 208 PASS (Gradle 14 s). XML/log và SHA256 ở evidence.json. File ShopMessagesClient.kt không đổi. Không API, key thật, adb hoặc GPU; baseline dùng HTTP loopback giả, bản sửa dùng URLConnection giả không socket.

Lệnh: đặt ANDROID_HOME/JAVA_HOME/GRADLE_USER_HOME như môi trường dự án, CUDA_VISIBLE_DEVICES rỗng; chạy `./android/gradlew -p android --offline --no-daemon --max-workers=2 testDebugUnitTest --tests vn.live.assistant.brain.StreamLifecycleRegressionTest`. Để phát lại 200 lần, chép wrapper .kt.txt vào thư mục test brain của worktree tạm rồi thêm `--tests vn.live.assistant.brain.RepeatForcedDrainTest`; baseline dùng nguồn 2b40693 chưa sửa. Không cần chạy lại khi chưa có thay đổi mới.
