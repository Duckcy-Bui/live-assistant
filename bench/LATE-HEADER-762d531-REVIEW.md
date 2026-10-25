# Review late-header fixture và frame-hint dưới tải

**ĐẠT sửa fixture `762d531d41530192f2b9f619a91d2c20a925de17`**, cha `f603d768ab1660cc5f319a9312c3ff6ac87a0cf4`. Không đổi production/ledger/deadline nghiệp vụ. **Đã tái hiện lỗi fixture frame_hint trên main `19c127b18e5990b4c9817e80dae8b2bdd17bbf02`**, chưa sửa mã peer. Main vẫn ở pin này lúc kiểm kết thúc.

## Late-header

- `test_late_headers.py:37–46`: Queue báo ngay trước `ManualTimers.sleep(8)`; không có await nhường luồng giữa báo và đăng ký waiter. HTTP mock chỉ công bố `calls` sau tín hiệu, nên test không advance8,01 khi timer chữ đầu còn chưa được arm. Nếu arm sau advance, hạn16,01 trong chẩn đoán cũ là đúng phép cộng; bản mới chặn thứ tự này bằng barrier.
- Ca idle chờ waiter39 thực sự đăng ký trước advance39,01. Không lấy số vòng `sleep(0)` làm bằng chứng task đã sẵn sàng.
- Cả 11 test cũ và teardown có guard wall10s; teardown mở gate/EOF giả trước cancel/gather/drain, xử lý cả mock vào muộn lúc cleanup. Không nhảy clock1000 để ép kết thúc. Wall10s chỉ là chốt FAIL chống test treo, không nới8/30/90s của sản phẩm.
- Hai regression Event kiểm trì hoãn timer và dọn sau timeout. AST đối chiếu giữ nguyên toàn bộ assert nghiệp vụ của 11 test cũ; thay đổi chỉ test/review. Hash7 artifact owner và2 source pin khớp.
- QA chạy đúng source ghim: **22 PASS +6 subtest /4,51s**, audit `blocked_attempts=[]`. Không lặp full suite. Bằng chứng owner về full dưới tải có2FAIL được giữ là FAIL, không chuyển thành full xanh.

## Frame-hint hiện có trên main

`test_frame_hint.py:22` mượn `SessionTests.final`; `test_session.py:123` chờ `asyncio.wait_for(asyncio.shield(draft.task),3)`. Engine của frame-hint đã dùng ManualTimers, nhưng helper này vẫn phụ thuộc wall3s. Provider giả còn dùng delay1ms thật. Hai file này trên main19c127b **giống nguyên byte** bản762d531.

QA chạy nguyên body hai case owner đã báo, mỗi case20lần qua unittest fixture thật trong probe owned. Không chèn sleep/block hay sửa source case. Tải là một pytest property tiền chạy đồng thời, hai process cùng affinity CPU10; mỗi process dùng DB tạm riêng, không chạy hai full suite cùng worktree.

| Lần kiểm | Kết quả QA |
|---|---|
| Hai case gốc ×20 | **39 PASS /1 FAIL**,60,86s |
| Companion property lần1 |1 PASS +2560sub,58,93s |
| Đề xuất fixture:8 case ×5 |**40 PASS**,46,82s |
| Companion property lần2 |1 PASS +2560sub,49,83s |

Mọi audit rỗng. Case gốc FAIL là `test_no_ack_or_paused_vision_drops_hint_and_previous_baseline`, lần lặp index13, `ask(2)` → `test_session.py:123` → **TimeoutError**. Cả case gồm teardown mất7,609s, không coi đó là thời gian riêng của wait3s. Log của lượt lỗi có pump0,833/1,415s và FakeSpeech0,909/0,562s. Case `other_profile...` không lỗi trong20lần này; không gọi là đã tái hiện cả hai lỗi owner.

Đây là witness có thể tái hiện trên main dưới tải CPU kiểm soát; không phải đo độ trễ sản phẩm hay chứng minh frame-hint gửi sai ảnh. Không xác nhận cùng gốc với lần treo180s/500s hoặc SQLite lock.

## Đề xuất sửa cho owner

Giới hạn vào **fixture FrameHintTests**, không đổi helper chung `SessionTests.final` cho toàn suite:

1. Cho provider giả sẵn sàng bằng `release.set()` ở setup: test frame metadata không cần delay1ms để mô phỏng tốc độ provider.
2. Giữ ManualTimers không tự advance trong khi thread SQLite/loop đang chờ CPU; đợi completion của draft.task và TTS task thật thay vì coi wall3s là deadline nghiệp vụ.
3. Giữ outer timeout10s chỉ để báo fixture treo, tách rõ khỏi timeout nghiệp vụ/tiêu chí latency. Không nâng deadline engine hoặc vô hiệu các assert ảnh/history/money.

Probe owned `CompletionFixture` chỉ override setup/final như trên; **chạy lại nguyên tám body/assert của FrameHintTests ×5 dưới tải:40PASS**. Đây là kiểm phương án cục bộ, chưa là patch đã gộp và không đảm bảo mọi fixture wall-clock khác hết flaky. Owner có thể dùng probe làm regression trước khi sửa đúng file test thuộc quyền mình.

## Evidence và lệnh

- [Tổng hợp](results/late-header-review/summary.json), [40 lượt gốc](results/late-header-review/frame-original-main.json), [đối chiếu source](results/late-header-review/source.json).
- [Probe gốc và đề xuất](../tests/fixtures/late-header-review/qa_frame_load.py), [checker source](../tests/fixtures/late-header-review/verify_source.py). Probe không collect mặc định; phải chỉ định file và peer root qua guard.

```sh
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/l63-runner-review/cpu_guard.py /tmp/laqa-late-fixture-762d531 -q -p no:cacheprovider server/brain/test_late_header_fixture.py server/brain/test_late_headers.py server/brain/test_drain_summary.py
# Hai lệnh dưới chạy đồng thời, chỉ nguồn giả/DB tạm, không GPU/API:
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 taskset -c 10 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/l63-runner-review/cpu_guard.py /tmp/laqa-frame-main-19c127b -q -p no:cacheprovider server/brain/test_usage_corrections.py::UsageCorrectionsTests::test_random_event_orders_never_reduce_exposure_or_admit_over_cap
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 taskset -c 10 /home/duckcy/work/live-assistant/.venv/bin/python tests/fixtures/l63-runner-review/cpu_guard.py /tmp/laqa-frame-main-19c127b -q -p no:cacheprovider /home/duckcy/work/live-assistant/.worktrees/la-qa/tests/fixtures/late-header-review/qa_frame_load.py -k original_frame_hint
# Đợt proposal dùng companion mới tương tự, đổi -k thành completion_proposal.
```

Không key/API/GPU/ADB/listener; mọi tiến trình QA hai đợt đã exit. Không sửa production/peer, không dùng số owner làm số QA, không kết luận nghiệm thu hoặc GO. SQLite lock và treo dài vẫn OPEN.
