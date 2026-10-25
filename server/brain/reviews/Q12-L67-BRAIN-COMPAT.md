# Q12 L-67 — tương thích test brain, làm thay cho la-brain

Nhánh `la-voice-q12-3s-enable` từ main **5be994b048d1605b7f4166f1a14c4e66942a0fc1**. Config/test Q12 **d03d2805b419327d41260ed2aecc0e976ed4e3fb** áp 5000→3000 theo owner L-67; PO copy **7811c9ec** ghép riêng bởi lead. Follow-up **e566851be03a57ffe430aeab3ec6f67743c1d26e** chỉ sửa test/probe, không đổi cấu hình3s hoặc code sản phẩm.

## Từng lỗi và cách giữ kiểm tra

Chạy đúng ba node lead báo trên d03: **3 FAIL / 5,65s**. Sau sửa: **3 PASS / 4,76s**. Không thay raw đỏ bằng lượt xanh; stdout/JUnit cả hai giữ riêng.

| Ca | Nguyên nhân tái hiện | Thay đổi có phạm vi |
|---|---|---|
| `test_config::test_current_config_owner_decisions_and_no_key_read` | Assert cấu hình repo còn5000 dù Q12 đã chọn3000 | Kỳ vọng3000, ghi L-67; giữ assert speculative/host/quỹ/token và các ca chặn config khác |
| `test_q11_candidate::test_schedule_20_common_plus_c04_and_exact_cap_delta` | Artifact Q11 lịch sử ghim SHA config5s, report dựng lại dùng config3s. So toàn report sau normalization preflight cũ: **chỉ khác source_sha256/config/config.toml**, không khác rows/totals | Giữ artifact bất biến; xác minh SHA config lịch sử từ9311fcb3, yêu cầu bytes hiện tại bằng nguyên bản lịch sử thay đúng một giá trị5000→3000, rồi mới cập nhật expected SHA **trong RAM** và so toàn report |
| `test_t570_entrypoint::test_complete_ws_to_brain_voice_ledger_shutdown_usage` | Callback ASGI fixture assert welcome5000 nhận3000, exception làm harness trả stopped trước khi hoàn tất. Không phải lỗi provider/tiền thật | Assert wire3000 theo L-67; giữ complete, hai arm, warmup không chấm, shutdown/slot/drain, privacy local và financial SNAPSHOTS_COMPLETE |

`q12-l67-compat/q11-diff.json` ghi diff định lượng: rows/totals giống nhau. Các kiểm 21 cặp/50payload/20ca chung+C04, byte prompt/hình/input bound, chênh240→320 **1,3đ mỗi request** và toàn bảng dự toán vẫn giữ. Không ghi lại artifact `Q11-PLAN-BOUNDS.json`, giá lịch sử hoặc script tính dự toán.

## Không nới pin

Control âm `q12_l67_pin_probe.py` gọi **test Q11 thật**, chỉ mock bytes đọc config, không sửa file. Cả ba đều bị từ chối **tại strict byte guard**:

- Đổi comment/whitespace ngoài endpoint.
- Đổi cap khác40→39.
- Đổi endpoint3000→4000.

Nếu bỏ guard rồi chỉ lấy SHA hiện tại để bỏ qua drift, ba control này sẽ không còn bị chặn. Kết quả và dòng guard ghim trong `pin-controls.json`; config sau probe giữ nguyên byte.

Đối chiếu AST toàn module: hai file config/entry chỉ khác đúng một expected constant5000→3000 mỗi file. Test Q11 chỉ thêm8statement/3assert trước phép so report cuối; toàn AST còn lại khớp d03. **73 file non-test ở gốc brain** và config3s khớp byte d03; không đổi ledger/budget/giá/model/GO hoặc timeout.

## Sáu bộ CPU thường

Lượt16:43 trên **e566851b** bị reboot16:57 ngắt sau brain/app; `full/` giữ nguyên hai kết quả hoàn tất và stdout voice chưa có JUnit. Theo giao việc lead sau reboot, chạy lại **đủ sáu bộ** từ17:09:08 trong `post-reboot/`, cùng source, mỗi bộ một lượt tuần tự. Không dùng lượt cũ thay kết quả mới. Lượt mới 17:09:08–17:15:18 hoàn tất **6/6 exit0**, JUnit 0 failure/error và sáu audit `blocked_attempts=[]`:

| Bộ | Kết quả pytest | Giây pytest |
|---|---|---|
| brain | 799 passed, 4 skipped, 3194 subtests passed | 107.19s (0:01:47) |
| app | 191 passed | 70.16s (0:01:10) |
| voice | 675 passed, 4 deselected | 146.53s (0:02:26) |
| tests | 800 passed, 81 subtests passed | 39.56s |
| ops | 105 passed, 27 subtests passed | 0.54s |
| android-tools | 207 passed, 124 subtests passed | 2.38s |

Brain bốn skip là lịch giả dài Q7/Q8/Q11/69 lượt không bật `--run-l63-schedules`; voice bốn deselect là GPU. Không cộng skip/deselect thành PASS. Không hog. `six-verified.json` ghi đối chiếu JUnit/audit với summary; `provenance.json` ghim source/runner và lý do chạy lại sau reboot.

Tái lập khi được giao CPU, đường output phải mới:

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python \
  server/brain/reviews/sqlite_close_voice_runner.py /tmp/q12-six-new-output
```

Tái dùng runner/guard có sẵn từ base, không sửa: brain/app/voice/tests/ops/android-tools tuần tự; CUDA ẩn, HuggingFace offline, loại GPU/live_api. Parent guard chặn đọc key/kho main/remote network/adb; cho phép IPC fixture loopback, không tự kế thừa audit sang subprocess. Đó là guard CPU của phiên test, không phải tuyên bố sandbox mọi process con.

Không CPU hog/API/key/GPU/adb/âm owner hoặc runtime dịch vụ. Có fixture Silero/Piper CPU, localhost giả và subprocess Git/Node/ffmpeg của các bộ kiểm. Không suy số đo giọng3s trên thiết bị hoặc nghiệm thu từ test xanh. Không merge/push main; lead ghép source Q12, compat và copy PO.

Bundle `q12-l67-compat/SHA256.json`: **5b1ecbdf8b8ee1e28a541058c38b815a4d4db2adbe438360d3ae2b802d6a75a2**; 29 file đối chiếu lại. Raw stdout/JUnit nén gzip mtime0, `raw-bytes.json` giữ SHA trước nén và đọc giải nén kiểm khớp.
