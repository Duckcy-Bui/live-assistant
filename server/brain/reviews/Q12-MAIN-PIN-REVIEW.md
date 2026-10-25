# Q12 — pin Q11 có trên main, làm thay cho la-brain

**ĐẠT nguồn/CPU.**

Nguồn cuối **16322522aa84427bfd04065f3085dcdf05e88c77**, tiếp **fe128f8fcc8ffa0653345b783e7b7206cb5dfdc3**, nhánh `la-voice-q12-main-pin` từ main Q12 **75750d199c28ec71122948b442a79319946c6bca**. Hai commit nguồn liên tiếp chỉ đổi một file test. Không đổi sản phẩm/config/ledger hoặc artifact dự toán.

`test_q11_candidate.py` dùng **de5f81106deab8a70329a70a2a8075d41e2a0e26** cho cả config và preflight lịch sử. `git merge-base --is-ancestor` với nền main trả **0**. Hai SHA lịch sử trùng artifact bất biến:

| File | SHA256 |
|---|---|
| config/config.toml | `0b1f3a9e2ebecfc61cba0c4c14fc5eaee4fef65aa3a4d65a0152c404f4080eda` |
| server/brain/t570_preflight.py | `922c539fe01ad3749907838533c6f1219b2ec305f40c716bdf8d9924531fa250` |

Đối chiếu AST toàn module với main nền: chỉ **hai constant pin Git** đổi; mọi assert còn nguyên. Vẫn kiểm SHA bản lịch sử, đếm đúng một5000, so nguyên bytes chỉ thay5000→3000, cập nhật expected SHA trong RAM rồi so toàn report. Artifact `Q11-PLAN-BOUNDS.json` không sửa, SHA `918e617d9cba72639865863eaeaca65c0fed9d0097eebc4ee1366dfec3dc0849`.

Ba negative control dùng nguyên probe `q12_l67_pin_probe.py`: đổi comment/whitespace, đổi cap40→39 và endpoint3000→4000 đều bị từ chối **tại strict byte guard dòng99**. Config sau probe giữ nguyên.

## Kết quả CPU

Brain suite trên source cuối: **820 PASS +3362 subtest PASS /4SKIP,119,45s**, exit0; JUnit 0 failure/error, audit `blocked_attempts=[]`. Ba negative control **3/3 PASS**. Load1m đầu **1,9028**, cuối **2,1626**. `verified-summary.json` giữ đối chiếu stdout/JUnit/audit, `source-audit.json` giữ AST/ancestry/SHA. Lượt đầu pin91 giữ riêng, không thay số này. Chạy thường, không CPU hog; CUDA ẩn/HF offline, runner audit có sẵn. Bốn skip lịch fake dài không được cộng PASS. Parent audit không kế thừa sang subprocess và cho phép IPC fixture loopback; không coi là sandbox toàn tiến trình con.

## Đính chính pin trước rebase

Cả9311fcb3 và91e49e7b đọc được trong object database cục bộ nhưng **không là ancestor main nền**, exit1. Thông tin trước đó gọi91ancestor là sai; đã báo lead ngay khi kiểm exit riêng, lead xác nhận91 là candidate trước rebase và chỉ địnhde5. `historical-refs.json` giữ đủ exit/hash ba nguồn. Không dùng “git show chạy được” làm bằng chứng có trên main.

Lượt đầu theo giao ban đầu trên fe128/pin91 xanh **820 PASS +3362 subtest /4SKIP,131,62s**, audit[]; giữ riêng `earlier-91e49e7b/`. Kết quả này không giải quyết phụ thuộc lịch sử main và không thay lượt source cuối de5. Trong FREEZE Q11 lượt4 chưa chạy gì; hai lượt CPU đều sau lead REVOKE/main d78023af mở băng.

Không API/key/GPU/adb/model thật/CPU hog hoặc merge/commit main. Chỉ nguồn và CPU fixture, không nghiệm thu giọng/thiết bị hoặc đối soát trả tiền.

Bundle `q12-main-pin/SHA256.json`: **2c4df92f50162d8877f023d30484bd1d813672c757af9887801e60c6592164e5**; 12 file đọc lại khớp. Raw stdout/JUnit gzip mtime0, có SHA trước nén và kiểm giải nén byte. Để ghép nguồn từ base75750d19, lấy chuỗi **fe128f8f →16322522** rồi commit bằng chứng này; không dùng fe128 riêng làm pin cuối.
