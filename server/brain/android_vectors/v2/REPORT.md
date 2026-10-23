# Vector Android v2 — sửa hai P2 QA

Giờ kiểm từ date: 2026-10-23T23:21:36+07:00. Chỉ CPU/offline; chưa Kotlin/thiết bị thật.

Nguồn review: QA `e8f91ab4bd8a8ad8085297cc091e21754a9a26e6`,
`bench/ANDROID-VECTORS-REVIEW.md`, pin v1 `bce3713`.

## Thay đổi và bằng chứng

- Oracle/source fix: `18580d28ebd61b8e35310c4ff831bb36a2359594`.
- P2 tỷ giá: before_android_go từ chối tỷ giá thiếu, không hữu hạn, không dương,
  hoặc khác giữa day_start và before_go. So Decimal nên 3250 và 3250.00 bằng nhau.
  Ca âm: 1, 0, -1, NaN, Infinity, bool, null và thiếu trường. Luôn không cấp GO.
- P2 manifest: kiểm schema/policy/caps/money_encoding/network/runtime_proof/oracle/
  Python version và shape source/hash/count trước source replay. Ca sửa cap 5000
  thành 500000 bị từ chối `manifest_metadata_invalid`; 14 biến thể metadata sai
  khác và JSON trùng key cũng bị chặn. Test đặt sources() ném lỗi nếu được gọi,
  chứng minh metadata sai bị từ chối trước khi đọc nguồn/chạy oracle.
- Export 38 ca: ledger9, price6, prompt8, reconcile9, before_go6; 102 source SHA.
  `--check` trả `OFFLINE_MATCH` 38/38. Hai vector mới go_rate_changed và
  go_rate_missing cùng trả `{"error":"scope_changed"}`.
- So toàn bộ 36 vector cũ (input + expected) với 36 vector đầu v2: bằng nhau.
  `git diff bce3713 -- server/brain/android_vectors/v1
  server/brain/android_vectors/inputs-v1.json` rỗng. Không viết lại release v1.
- Toàn bộ test nguồn server/brain: **407 passed, 383 subtests passed, 26,17 s**,
  gồm test_android_vectors và test_fallback_off_equivalence.

Lệnh đầy đủ (venv chung, CUDA_VISIBLE_DEVICES=, PYTHONDONTWRITEBYTECODE=1,
TMPDIR trong worktree):

```sh
python -m pytest -q -p no:cacheprovider server/brain --ignore=server/brain/runtime-data
python -m server.brain.export_android_vectors --export server/brain/android_vectors/v2
python -m server.brain.export_android_vectors --check server/brain/android_vectors/v2
```

Chỉ bỏ thư mục fixture runtime-data: lần collect đầu gặp vòng symlink cũ ở
runtime-data/test-t489/pytest-f-full, không bỏ file test nguồn. Lần full đầu sau
bỏ fixture có một test deadline giờ thật 80 ms chập chờn. Commit riêng
`fb04f81` chuyển test đó sang ManualTimers và giữ call contract reserve_hedge
khi bucket=None; lần full cuối có kết quả trên. Mã deadline sản phẩm không đổi.
Log cuối tại `.review-t570-live/android-ledger-all-brain-final.txt` trong worktree.

## Pin artifact

- vectors.json SHA256: `72b7eca99dc167c13b67adffc166e257feb48b0595b25e6c2dd8429d9b4e2454`.
- manifest.json SHA256: `39a5fe82d239df38a349eabab23af57aa1d756d23b879f38fd19f5e10b86f7d9`.

V2 dùng schema_version=1, không đổi encoding. Artifact commit sau oracle chỉ thêm
v2/REPORT/manifest/vectors. Kiểm v1 nguyên trạng cần checkout source cũ theo README.

Không API/GET usage/key/GPU/worker/listener/Firefox/ADB; không sửa dữ liệu G2,
không gộp main. Đây là oracle CPU, không phải GO hoặc runtime PASS. Giới hạn
SSE/drain/session/frame/Keystore/Android concurrency chưa có vector giữ nguyên.
