# E01–E04: kiểm lại sửa xóa/TTL b96289a7

**ĐẠT source/CPU cho cả chuỗi `684f0b2f..b96289a74a2085ce0b809dadb98aee882b8163f1`; P2 xóa/hết hạn đã khép trong fixture.** Không thấy blocker mới trong phạm vi. Không phải nghiệm thu Android/runtime hoặc bằng chứng đã sửa note thật; không API/key/GPU/ADB/hog, không chỉnh mã peer/ledger/main.

## Thay đổi đáp ứng AM2/L-67

`server/brain/memory_store.py:126–145` thêm `_record(..., for_removal=True)`: vẫn đọc JSON có giới hạn/O_NOFOLLOW/quyền0600/owner/nlink1, kiểm schema ngoài, version/confirmed, ID khớp tên file/hồ sơ, session/revision, timestamp hữu hạn/thứ tự, scope; chỉ bỏ content khỏi kết quả metadata. Không rewrite note hoặc nới filter dùng cho đọc/gửi.

Chỉ `_prune:217`, `cleanup:233` và `delete:245` yêu cầu metadata-only. List/get/previous/save vẫn gọi kiểm content như trước; note unsafe vẫn bị list ẩn/get unsafe/không gửi model. Delete vẫn giữ xác nhận, epoch đúng, flock, tăng epoch trước unlink, invalidation, fsync và kiểm hậu xóa. Cleanup vẫn dùng expires_at cũ, xét note unsafe trong quota/hết hạn, kể cả đang tắt tính năng. Tệp sai cấu trúc/metadata hoặc kiểm filesystem vẫn bị giữ lại để tránh xóa nhầm; metadata-only không có nghĩa bỏ kiểm an toàn đường dẫn.

## Tái hiện âm và kiểm bản sửa

[Probe regression QA](../tests/fixtures/memory-retention-fix/qa_retention.py) giữ nguyên sáu đầu vào legacy và cách xác minh bằng **actual validator Git nền d383dd72** từ [probe/bộ fixture cũ](../tests/fixtures/memory-evasions/qa_legacy_notes.py). Tách hai thao tác delete/cleanup trong kho tạm riêng; đổi assertion từ “bug đang tồn tại” của probe chẩn đoán sang hành vi phải đạt. Không sửa probe/evidence lịch sử để gọi bản cũ xanh.

- **Cùng 12 ca QA trên parent684f0b2f: 12 FAIL, audit[]** — sáu delete trả unsafe_content, sáu cleanup không xóa note unsafe. Đỏ gốc được giữ.
- **Bản b96289a7: 96 PASS +168 subtest /6,77s**, audit[]. Bao gồm 72 ca PC store/budget/runtime/filter/retention của candidate, 12 ca QA đọc note cũ/safe output và 12 ca QA xóa/TTL; không cộng lại số test trùng.
- Các ca QA xác minh note cũ hợp lệ trước policy, list/get/previous vẫn lọc; bytes giữ nguyên trước removal; confirmation=false/stale_epoch vẫn chặn; disabled vẫn xóa được; cleanup trước expires_at không xóa, đúng biên thì xóa, lặp cleanup không tăng epoch nữa; sibling còn hạn giữ nguyên byte; epoch tăng đúng một lần. Cả E01 zero-width thật/literal, E02 “của em”, E03 CCCD fullwidth, E04 LF thật/literal đều đạt.
- Test candidate kiểm quota đếm note unsafe, không gọi content parser khi maintenance, không lộ content, listener/epoch và tám ca filesystem/metadata: symlink, hardlink, quyền, oversize, sai hồ sơ/version/scope/expiry. Các test runtime vẫn chặn source nhạy cảm trước FakeProvider. Không chạy full brain vì phần đổi hữu hạn trong MemoryStore.

## Kết luận phần PC + Kotlin toàn chuỗi

Git diff xác nhận **toàn cây android/**, `memory_schema.py` và `memory_secret_labels.py` không đổi byte từ684f0b2f đếnb96289a7. Kotlin/PC evasion filter, vector v1/v2/codepoints/v3, M1 Android và prompt không đổi trong fix. Chỉ memory_store.py thay production; ba file còn lại là test/report/evidence.

Giữ bằng chứng [review684f0b2f](MEMORY-EVASIONS-E01-E04-REVIEW.md) tại QA7826553b: archive sạch **431 JVM PASS**, thêm **2 QA Kotlin PASS/120 parity case**, oracle v3 **139 source/23 joined message**, lịch sử vector byte giữ. Các số này là chạy tại parent, **không phải JVM mới trên b962**; không chạy lại Gradle cho code Android không đổi. Bản sửa PC được kiểm mới như trên. Kết luận mới đóng P2 từng chặn gộp; không xóa lịch sử verdict đỏ.

[Evidence/SHA](results/memory-retention-b96289a7/SHA256.json), [summary](results/memory-retention-b96289a7/summary.json), [12 kết quả QA không nội dung note](results/memory-retention-b96289a7/qa-legacy-results.json). Dữ liệu chỉ là fixture, không mở/xóa note chủ dự án. Chờ lead quyết định gộp; QA không gộp/push main.
