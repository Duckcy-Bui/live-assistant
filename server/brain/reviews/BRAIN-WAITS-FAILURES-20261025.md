# Ba ca brain hết hạn chờ fixture — làm thay cho la-brain

Hai ca observe và ca huỷ delivery T5.40 bị timeout fixture dưới tải. Sửa chờ completion/event với watchdog ngoài10s, giữ điều kiện nghiệp vụ và các kiểm trước/sau EOF.

Candidate riêng `32ce3690f1e64a011a16fa930ba745f5b90edf43`, nền main `1a9356cdc1b2cbbb6927caca0e2b69c2361dd84d` có hotfix import930f16a9, chỉ hai file test. Probe riêng `b056a16243828eb5fd58848d0917c15acece2e8d`; full tại HEAD này, hai file test trùng byte candidate.

## Hành vi và vị trí

- `server/brain/test_observe.py:113`: finish chờ đúng observer task rồi TTS; outer FIXTURE_TIMEOUT_S10 bao cả helper; shield để watchdog fixture không vô tình huỷ đối tượng đang kiểm. Dùng cùng chốt chống treo10s của T5.84c vì2s đã timeout dưới tải; đây là watchdog fixture.
- `test_observe.py:203,304`: chỉ hai ca được giao thêm ManualTimers của engine. Ca thứ nhất kiểm busy/draft; ca thứ hai kiểm metadata suy luận trang. FakeClock/các ngưỡng nghiệp vụ không đổi; các test deadline/cancellation/hedge khác giữ clock và kích thích cũ.
- `server/brain/test_probe_t540.py:265`: reading.wait và task sau EOF trong một outer10s. Giữ hai lần cancel/bốn lần nhường scheduler, assertion trước EOF chưa đóng stream/chưa hỏi usage lần hai/chưa gỡ slot. Sau EOF vẫn kiểm một POST, đã đóng, đã nhả slot và state không complete. Finally mở EOF và chờ task có giới hạn để thu hồi khi assertion/watchdog lỗi. Không đổi drain/settle/đọc EOF sản phẩm.

## Bảo toàn

Probe `check_observe_waits_frontend.py` so40test body/198assertion (observe112 + probeT54086) với main1a9356cd: mọi bước cũ giữ nguyên, chỉ canonicalize đúng wrapper/wait được sửa và hai assignment ManualTimers; finally khớp AST cleanup đã định. Scope chỉ hai file test và reviews. Bốn probe helper PASS: chờ observer rồi TTS; ném lỗi task đã xong; watchdog bắt observer treo và TTS treo, không huỷ Future được shield. Probe dùng Future/Event, không tạo engine/store/session; audit[] của tiến trình probe.

## Kiểm

Focused lệnh chuẩn:41PASS+18subtest/9,21s,0fail-error-skip,audit[] (40ca hai file và1ca telemetry import từ voice).

| Lượt frontend | Kết quả | Thời gian pytest | Audit |
|---|---|---|---|
| Brain thường, lệnh chuẩn | 787 PASS +3194 subtest, 4 SKIP, 0 fail/error | 167,61s | [] |
| Brain cùng core11 với một worker CPU | 787 PASS +3194 subtest, 4 SKIP, 0 fail/error | 334,95s | [] |

Worker PID2275044 báo READY trước pytest, user193,94s/system0,11s; terminate/wait exit-15 sau suite. Bốn skip là các lịch tích hợp opt-in trong test_t570_full_schedule.py; không thêm skip. JUnit3985 gồm3194subtest, không coi là3985test độc lập.

Review độc lập **55c32d3c150d7593321bb9383efed988c3b15641** (la-brain-review-waits-lot1), `server/brain/reviews/WAITS-LOT1-32ce3690-REVIEW.md`: ĐẠT source/CPU, hai lượt787PASS/4SKIP/3194sub, bốn probe frontend và một probe reviewer tiêm lỗi assertion vẫn EOF/taskdone/slotrelease. Hash55c32d3c đã được đối chiếu git; hash8b47ee86 là lane M1, không dùng cho review này.

Lệnh chuẩn: `CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python -m server.brain.reviews.check_t584c_offline <output-moi>`. PYTHONPATH không đặt. Lượt tải dùng controller kèm bằng chứng, đổi ROOT/OUT cho checkout/output mới; controller cũng bỏ PYTHONPATH khỏi env. Probe dùng cùng env, `server/brain/reviews/check_observe_waits_frontend.py <output-json-moi>`.

Giữ riêng hai lượt trước: full trên nền trước hotfix lỗi import wait_helpers (786PASS/1FAIL); lượt PYTHONPATH dừng SIGINT theo lead (435PASS+360sub/exit2, không full, không workerCPU). Các lượt này không tính PASS nguồn cuối.

Bằng chứng/SHA tại `server/brain/reviews/brain-waits-failures/`. Đây là source/CPU fixture, chưa runtime/thiết bị/API/GO. Audit thuộc tiến trình pytest/probe, không kế thừa vào mọi subprocess hay thay sandbox hệ điều hành. Không API thật/key/GPU/adb/merge/push. Census còn lại để lô sau≤5file/lô, chưa gộp vào candidate này.
