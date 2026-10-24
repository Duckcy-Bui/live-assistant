# Continuity la-frontend — 2026-10-24 22:47 (chuyển Claude → Codex, lead 22:46)

**Đang làm:** sửa bắt tay WebSocket KetNoiWs (review la-brain d476d38). Xong, chờ la-voice review (hẹn ~23:20 sau W19).
- Nhánh `la-android-a4-ws` HEAD **997188ae529df90a45f6d383bb765831b74acdcb** (trên ứng viên A4 96a45e2). Unit 301/0, lint 0/9, APK 7d288a6d…3986. la-brain kiểm lại ĐẠT 32048bc.
- Ứng viên A4 `la-android-a4-ungvien` **96a45e2** (main 53bb1e27 + dba1bcc mốc lượt + 7a4e352 sửa chu_nhan_cuoi_ms + e724a924 GUID WS). APK 3fb03400…67bf. QA review cùng đợt chưa báo.
- Chờ lead gộp: 4110ed7 (đã vào main 9f269d7), 4eade52 (đã vào main), các nhánh trên.
- Mọi worktree sạch, không việc dở chưa commit.

**Bước tiếp:** nhận review la-voice cho 997188a → sửa nếu có → báo lead hash + SHA APK. Rồi chờ lead giao.

**Build/test Android (offline):**
`cd .worktrees/<nhánh>/android && export ANDROID_HOME=$HOME/Android/Sdk JAVA_HOME=$HOME/Android/jdk-21; ./gradlew --no-daemon --offline -q clean assembleDebug assembleDebugAndroidTest testDebugUnitTest lintDebug`
Đếm test từ `app/build/test-results/testDebugUnitTest/*.xml`; lint `app/build/reports/lint-results-debug.xml`; `sha256sum app/build/outputs/apk/debug/app-debug.apk`.
Python tool: `/home/duckcy/work/live-assistant/.venv/bin/python -m pytest -q android/tools/...` (CUDA_VISIBLE_DEVICES=).

**Quy tắc riêng:**
- KHÔNG adb/cài APK/đụng A06 nếu lead chưa giao slot (L-59, một agent một lúc; không screencap, logcat chỉ LA-A2/LA-A3).
- KHÔNG gọi API/ShopAIKey, không dùng key, không GPU khi chưa có GO lead. Key chỉ ~/.config/shopaikey/live-assistant.key, không in/log.
- Cherry-pick luôn `-x`; xung đột ghi rõ trong commit. Hash đã báo thì không amend/rebase (sửa bằng commit mới).
- Số test lấy từ output, không ghi tay. Chứng minh test FAIL trên code cũ bằng bản sao (worktree detached trong scratchpad), không tráo file thật.
- Không `git add -f` (gitignore `*key*` → gói key tên `bimat`). Không `git stash` trần. Heredoc `<<'EOF'`.
- Cổng smoke 8774/8775/8777; 8771 = /stt; không dùng 8770.
- Nhắn lead: `herdr agent prompt w1:pH "…"`; agent khác theo tên (la-qa, la-voice, la-brain, la-po). Giờ lấy bằng `date`.
- File điều phối (status/, handoff/) sửa ở cây chính, không commit.
