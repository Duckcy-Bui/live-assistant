# Review nhanh rebase Android 75750d19 → 917c9e4f

**ĐẠT source-only, không thấy blocker mới trong phạm vi bốn hunk.** Target `917c9e4f9540cd5b6ee14cc059d6bef75724282c`, source `69fe85c5834f8d8b2e8a230a77234dd71af1c06d`, nền main `75750d199c28ec71122948b442a79319946c6bca`. Không build/test/Gradle/ADB/API/GPU hoặc sửa peer/main trong review này.

QA tái dựng `git merge-file` ba phía: main a11y75750d19, common GhiChuActivity từ brain15d710d1, UI2e310d2a. Kết quả **đúng4conflict**. Dùng logic UI ở mỗi hunk và ghép modifier48dp của main: kết quả **bằng nguyên byte GhiChuActivity tại target**. Toàn phần auto-merge ngoài4hunk giữ nguyên, không chỉ dò marker hay đếm modifier.

| Hunk | Giữ logic đã duyệt | Giữ a11y |
|---|---|---|
| 1: đầy20/nút tạo | `rows.tongSoGhiChu` ở thông báo đầy và điều kiện tạo; không quay về chỉ notes.size | Nút fullWidth + sizeIn48×48 |
| 2: hàng unavailable/xóa tất cả | Vẽ nhãn chung/duy nhấtXóa; tập count hai loại; `moXoa(rows)` dùng snapshot | Nút xóa tất cả fullWidth + sizeIn48×48; row mới có48dp riêng |
| 3: hộp xác nhận | `dialogXoa` giữ token/count cùng snapshot; không dùng count listing mới/fallback0; guard busy và identity; xóa confirmed.token | Hộp cuộn và nút xác nhận fullWidth + sizeIn48×48 |
| 4: Hủy | Hủy pending ở controller, xoa=null; không xóa dữ liệu | Nút Hủy fullWidth + sizeIn48×48 |

Các phần a11y auto-merge giữ đúng main: safeDrawing+IME padding, traversal group/heading, toggleable cả hàng Role.Switch với nhãn và clear child semantics/onCheckedChange=null, liveRegion Polite, trường56dp/cuộn. Số modifier48dp main16→merged17 đúng một nút unavailable mới. Không suy kích thước thật hoặc TalkBack/render từ source.

## Byte-match ngoài conflict

Đối chiếu từng commit gốc→rebased, **mọi file thay đổi đều bằng byte** trừ duy nhất GhiChuActivity trong pickUI cần giải4hunk:

| Gốc | Rebased |
|---|---|
| a6041ff2 | 5d61ac87 |
| 113a2dd4 | 76766ea8 |
| eed937a9 | 8faa8586 |
| 15d710d1 | 9e777527 |
| 2e310d2a | 90e29f1c |
| 3f764fa8 | 69fe85c5 |

MemoryNoteStore/MemorySchema/QuanLyGhiChu giữ bản brain15d; CauNho/DanhSachGhiChu/DocDanhSachGhiChu/TaoGhiChu giữ UI2e. M4 count vẫn cộng cả unavailable ở mở/xác nhận/lưu; nội dung unavailable không được đưa vào hàng UI. Năm file a11y khác (MainActivity, CaiDatActivity, NutXoaKeyHaiBuoc, KhungNoi, MauTroNang) bằng main75750d19. Không mất giữ nhánh a11y khi mang UI cũ sang nền mới. Commit917c9e4f chỉ thêm report/evidence, không sửa product so69fe85c5.

## Bằng chứng frontend đã đọc, QA không chạy lại

- JSON chứa full JUnit của frontend: cộng độc lập **487 test/67suite,0fail/error/skip**. Lượt full trước GO; load đầu0,87<4, cuối5,26; report Gradle67s, wrapper68,192s, return0. Build/lint do frontend báo: lint0error/9warning/1information, không dùng số476 cũ thay rebase.
- XML post-REVOKE: **3probe c64fd6bb PASS**, source nguyên byte SHA8cd944ba…; ghi chạy17:36:35–47 sau REVOKE, load đầu1,63<4/cuối2,22, return0. Gồm count20 trướcwrite, staleepoch/token, mixeddelete/metadata IDtrùng. Lượt17:30 trước đó được giữ riêng, không lấy làm bằng chứng post-REVOKE.
- Đây là đọc bằng chứng peer đã ghim, **không phải QA chạy487+3 lần mới**. APK frontend báo SHA31b919bf…/23983094byte, chưa cài; review này không build hoặc xác minh binaryAPK mới. A06/Compose/render/IME/TalkBack/AndroidFS vẫnUNRUN.

[Checker source-only](../tests/fixtures/android-rebase-review/source_check.py), [bốn resolution + byte/SHA + sốJUnit](results/android-rebase-917c9e4f/source-check.json), [manifest](results/android-rebase-917c9e4f/SHA256.json). Checker exit0; chỉ Git/text/XML. Chờ lead quyết định gộp; QA không gộp/push main.
