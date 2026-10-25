# APK 15d710d1: clean build tái lập, khác biệt owner từ Kotlin/Compose incremental

**Hai clean build liên tiếp cùng git archive cho APK giống toàn bộ byte**, cùng bản QA trước reboot. Khác biệt với APK owner xuất hiện ở `.class` do Kotlin/Compose stability inference (`$stable`) trước khi D8 nhận đầu vào; không phải chỉ timestamp/ZIP hay thứ tự lớp Dex. Lead chốt dừng sau build2; không chạy counterfactual thêm.

| Build offline cùng archive/path | SHA256 APK | Byte | Thời gian | Load1 đầu → cuối |
|---|---|---:|---:|---|
| 1 | `aa6d11e2397650f158f280c1aa26cb4b3efbca205d655ad7d12d66fed56b4241` | 23950267 | 36,94s | 3,38→5,51 |
| 2 | cùng SHA, so toàn byte bằng nhau | 23950267 | 36,62s | 3,36→4,94 |

Pin source `15d710d1377319beddafb5ee263585be626c54d4`; archive android+profiles **353 SHA giữ nguyên**, chỉ local.properties SDK riêng. Gradle8.11.1/AGP8.7.3/Kotlin+Compose2.1.0/JDK21.0.13/SDK35, `--offline --no-daemon --max-workers=2 clean assembleDebug`. Không minify/R8 trong debug; không đổi Gradle properties hoặc ép compiler khác để đạt kết quả. Cả hai build chỉ bắt đầu khi load1<4, không CPUhog. Load tăng cuối lượt không được dùng để tự mở lượt mới; build2 chờ load hạ rồi mới chạy.

## Bằng chứng nguyên nhân

- APK owner `4455c5f89a189241deb4e82ee3cd7dcf76337f2236b6e378e0c9d7ec04b1a804` khác payload classes8.dex: owner197860byte/623field; clean197588byte/621field. Cả hai **115 lớp, cùng danh sách và thứ tự**. Sau chuẩn hóa địa chỉ/index của dexdump, chỉ ba lớp khác: `DocDanhSachGhiChu`, `GhiChuActivityKt`, `TaoGhiChu$XacNhan`.
- `javap` trên output Kotlin `.class` đã khác trước D8: owner `DocDanhSachGhiChu.<clinit>` dùng `getstatic NoteListing.$stable`; clean dùng `bipush 8`. Tương tự `TaoGhiChu$XacNhan` đọc `NoteContent.$stable` ở owner nhưng clean là hằng8. UI Compose truyền các bit stability khác, kéo theo bytecode/offset Dex khác. Đây không phải chỉ ký hiệu debug hoặc metadata timestamp.
- **353 source file thực ở worktree owner khớp Git archive**. Log owner giữ nhiều task UP-TO-DATE, gồm `compileDebugKotlin` ở lần cuối; đây là output xây trên trạng thái incremental trước đó. Clean cùng toolchain/path khác sau reboot vẫn tái tạo đúng hash QA cũ; hai clean liên tiếp không đổi APK/Dex. Theo kết luận lead: khác biệt xuất phát từ Kotlin/Compose incremental stability inference/cache, không quy D8 sắp xếp ngẫu nhiên.
- Chưa chạy phép tái hiện riêng chuỗi “build nền→overlay→incremental”; archive nền chỉ chuẩn bị, **0 build counterfactual**. Không khẳng định đã cô lập một bug upstream cụ thể hoặc bảo đảm mọi version/toolchain luôn reproducible.

## Quy tắc APK để cài và so sánh

**Chỉ dùng APK từ clean build của git archive ghim commit**, không lấy APK incremental sẵn trong worktree. Tạo thư mục archive mới trong vùng QA bền qua reboot, ghim source SHA/toolchain/SDK/flags; chạy clean offline, ghi APK SHA+size cùng commit. Khi cần so tái lập, giữ hai APK và so cả ZIP payload/Dex; không gọi khác Dex là chỉ timestamp. Build incremental dùng cho vòng dev, không lấy hash đó làm mốc đối chiếu/bản cài nghiệm thu. Không cần sửa production/đổi Compose annotation hoặc R8 để xử lý việc này.

Artifact bền: `.scratch/apk-repro-15d710d1/artifacts/build1.apk` và `build2.apk` (0600, thư mục0700), owner APK được giữ riêng. **Không cài/ADB/API/GPU hoặc chạy JVM suite** trong điều tra. Không đổi main/peer. Hai Gradle đã exit0, DỪNG build/test để chuẩn bị máy yên Q11 lượt4.

[Summary/load/SHA](results/apk-repro-15d710d1/summary.json), [manifest](results/apk-repro-15d710d1/SHA256.json), [runner gate load](../tests/fixtures/apk-repro/run_build.py). Trước reboot không có build hoàn tất/bị cắt giữa: gate6,19 chặn trước Gradle. Sau reboot gate4,94 cũng chặn một lần, đã giữ record. APK QA cũ trong/tmp mất, nhưng diff625hunk giữ ở worktree; phục dựng text dump từ owner hiện có và diff, kiểm từng dòng cũ khớp. Hai APK clean mới tái tạo đúng SHA đó, không gọi text phục dựng là binary gốc còn giữ.
