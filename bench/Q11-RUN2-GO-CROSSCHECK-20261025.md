# Kiểm chéo GO nháp Q11 lượt 2 — 25/10/2026

**ĐẠT nháp, chưa phải GO chạy.** Frozen HEAD `0c1082a96da92ad37866a5383986ba7e70e4d055`; run dir `data/t570/20261025-160557-l65-q11-run2-preflight`. Checker offline nhẹ exit0/0,735s, audit `blocked_attempts=[]`. Không suite/Gradle/GET/POST/key/GPU/ADB/slot hoặc commit main.

| Pin | Giá trị đã kiểm |
|---|---|
| GO raw SHA | `32f069dcea86c15c924a4931997cb14bd9f5979c4040963253341b25ffdbe889` |
| Plan canonical SHA | `11a8f62a420952e2f9a83bceb738dd5feb95ff0981b389e063668f44551f9f69` |
| Pricing raw SHA | `9ccfc3c5ee9d373c1d649b117aad5f660dddfde25e7eeab37e7f484bdd0804f7` |
| Selected-rates binding | `5f20050b2ca02240517a94c714513456b2593266276fa99f85c6ee2225b2a671` |

- Dựng lại `build_plan(q11)` → preflight → execution_plan bằng source frozen main: toàn bộ plan khớp. **477 pins**, schema/ngày25/10, GO/cap/runner/overlay pins khớp; tất cả file thường, owner đúng, nlink1, mode0600, thư mục0700. HEAD và bytes input không đổi trong kiểm.
- **50 payload =42 scored+6 prelude+2 mồi**, mỗi BCH/B2 có21scored+3prelude+1mồi. 20 ca chung Q8 và C04 tách riêng; key mode, mồi D02, prelude C05/L02/L03. Đây không phải bảo đảm 50 POST.
- Prefix BCH/B2 đúng catalog ghim, overlay B2 đúng PO fdd64211, không dùng B2-ngắn. RuntimeFactory/provider/voice constructor giả xác nhận prefix đến trước provider, **BCH240/B2 320**, cache=true/hint250 cả hai, hedge OFF parsed/raw. Không dựng provider/model/voice thật. History4lượt/12000 ký tự giữ; VieNeu-only, RAM observe/memory/voice_commands false; model H5.5. Key path cấu hình Live Assistant đúng, không mở key.
- Decimal tính độc lập từng dòng: BCH542,660625–**1129,9153125đ**, B2626,0840625–**1213,33875đ**; upper từng arm dưới1250đ, tổng **2343,2540625đ**, slack156,7459375đ dưới2500đ. GO/plan/study cap1250/2500 khớp. Không giả cache hit hoặc hạ estimator/cắt history; guard/revision/unknown vẫn có thể UNRUN. Provider policy không retry, lỗi thứ3 dừng; prelude lỗi làm đích UNRUN, guard tiền/key/transport/TTS/unknown không nới. Settle0/30/120 giữ.
- Ledger chỉ URI `mode=ro` + query_only: **2067row, PC ngày1053,3339375đ, reserved mọi ngày0**, khớp snapshot và receipt. Team **1082,96đ** theo lead, không cộng PC lần nữa: headroom18917,04đ; sau cap2500 còn16417,04đ. Số request mới0 là bằng chứng receipt/snapshot của recovery; QA xác nhận tổng row/tiền/reserved, không GET usage hay kiểm ledger Android.
- **Lượt1:** toàn bộ10 artifact đã ghim tại QA03242694 vẫn đúng SHA trước/sau checker, gồm GO/plan/preflight/pricing/snapshot/ledger/README/checks. GO27641579 có dòng REVOKE. Receipt `crash-release-after-revoke.json` SHA **38329cf3b34ec2cccf750ddcbc78f31efce375aa2c3178a27c0bb35043da5e78**, trạng thái `SLOT_RELEASED_CRASH_RECOVERY`, `normal_finalization=false`, reserved0/newrequest0; lịch sử môi trường không compute/listener. Không gọi receipt là normal finalizer/SNAPSHOTS_COMPLETE; QA không chạy lại release hoặc kiểm GPU/process thật.
- Run_paths lượt2 khác lượt1. Output/fence/startup/parent/run-dir dẫn xuất SHA và shared slot đều vắng tại lúc kiểm. `artifact_paths` xác minh trong checkout. Runner vẫn cần clean-before và slot mới; checker không thay kiểm GPU/cổng thực lúc chạy.
- GO lượt2 chưa published/chưa revoked, `ApprovalFile.verify` từ chối đúng `GO_not_published_or_revoked`. GO lượt1 đã thu hồi không cấp quyền lượt2. Chờ lead công bố SHA+GO riêng; kiểm lại HEAD/ngày/giá/headroom/môi trường trước thực thi.

[Checker](../tests/fixtures/q11-run2-go-review/qa_crosscheck.py), [evidence](results/q11-run2-go-review/check.json), [SHA](results/q11-run2-go-review/SHA256.json). Dùng cùng kiểm tra đầy đủ như [lượt1](Q11-GO-CROSSCHECK-20261025.md), thêm các assertion recovery/lịch sử/run_paths; không sửa checker/bằng chứng lượt1. Không suy chất lượng/latency/loa từ prepare xanh. E01–E04 vẫn CHẶN theo report7826553b, xử lý sau lane Q11.
