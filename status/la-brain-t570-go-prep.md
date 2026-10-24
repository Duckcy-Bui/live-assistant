# T5.70 — lệnh chuẩn bị chờ HEAD cuối, CHƯA CHẠY

Chỉ thực hiện sau khi lead xác nhận readiness CLEAN và gửi HEAD đóng băng
sau gộp helper/review. Main c8fe9ec5 lúc01:34 chưa phải HEAD cuối cho plan.
Không GET trong lúc chờ. Không có GO POST/GPU trong file này.

## 1. Chốt điều kiện trước snapshot

- Lấy ngày bằng date, phải 2026-10-25; ghim full SHA lead vừa gửi.
- Main không đổi HEAD/source trong toàn bước snapshot/plan/check.
- Readiness: run exit0 + socket_gone/close.stopped + verify-clean sau process
  (không dùng READY_SMOKE_ONLY riêng). Lead xác nhận không job API/GPU khác.
- Shared slot data/api-run-slot.json phải vắng; chỉ kiểm, KHÔNG tạo/giành slot
  ở bước chuẩn bị, không xoá slot/fence cũ.
- Thư mục mới data/t570/20261025-<giờ-thực>-preflight,700. File600/O_EXCL.

```bash
# CHƯA CHẠY — chỉ điền sau tin freeze cuối của lead.
cd /home/duckcy/work/live-assistant
T570_FINAL_HEAD='<FULL_SHA_LEAD_FREEZE>'
test "$(date +%F)" = 2026-10-25
test "$(git rev-parse HEAD)" = "$T570_FINAL_HEAD"
# Không dùng lại tên của T540 hoặc artifact của ngày24.
T570_PREP_DIR="$PWD/data/t570/$(date +%Y%m%d-%H%M%S)-preflight"
```

Snapshot: đúng1 GET công khai tới cost.pricing_url bằng httpx.Client
(trust_env=False,follow_redirects=False,timeout=15); không header Authorization,
không key, không retry/redirect. Lưu response.content nguyên byte pricing.raw.json,
request/response timestamp,status,size,raw SHA, selected_rates_v1/binding SHA.
Lỗi thì dừng/lưu chứng cứ, không tự GET lại. Không dùng snapshot cũ thay mà chưa
có chỉ dẫn lead. Một thư mục mới chỉ có một mốc snapshot-requested bền.

## 2. Lệnh plan — offline sau đúng1 GET

```bash
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 \
  .venv/bin/python -m server.brain.t570_cli --prepare \
  --root "$PWD" --pricing "$T570_PREP_DIR/pricing.raw.json" \
  --plan "$T570_PREP_DIR/plan-final.json" \
  --output "$T570_PREP_DIR/result-20261025.json" \
  --fence "$T570_PREP_DIR/started-20261025.json" \
  --max-run-vnd 2000 --max-arm-vnd 1000 --port 18770
```

CLI prepare tự nhúng bảng preflight69 payload và SHA trong plan. Kiểm lại:
A35/B34=60scored+8prelude+1warmup, hedge_enabled=false cả A/B, history_policy
product_unchanged; cachefalse,first_clause_min_chars25/any_commafalse; chỉVieNeu;
observe/memory/voice_commandsfalse RAM; modelH5.5/thinkingdisabled/max240.
Không cắt history để ép đủ quỹ. Cận trên có thể vượt1000/arm: chấp nhận
stopped/UNRUN khi guard chặn; không retry,69 lượt không phải69 POST cố định.
Canonical plan SHA và source_code_pins/runner_pins/fixture pins phải verify.
Output/fence/parent/startup chưa tồn tại; mỗi đường khớp plan.

## 3. Headroom và GO NHÁP — không gọi usage

Mở cost.ledger_path bằng sqlite3 URI mode=ro (không BudgetLedger constructor).
Trong cùng transaction chỉ SELECT tiền/status: pending reserved MỌI ngày=0;
amount/unknown/reserved ngày25 vẫn tính đủ. Lưu ledger-before-preflight.json600.
Trần ngày20000, số còn của PC≥2000; cần lead xác nhận tổng team/điện thoại và
không GO khác đang mở, không suy shop cộng dồn là tiền ngày. Không GET usage.

Tạo go-draft.json600/O_EXCL (chưa công bố, CHƯA GO):

```json
{
  "task": "T5.70",
  "decision": "GO",
  "approved_by": "la-lead",
  "day": "2026-10-25",
  "plan_sha256": "<SHA_CANONICAL_PLAN_FINAL>",
  "max_run_vnd": 2000,
  "max_arm_vnd": 1000,
  "go_ref": "la-lead T5.70 AB 2026-10-25 <HEAD_FINAL>"
}
```

Gửi lead+QA: fullHEAD, raw snapshotSHA, selected bindingSHA, canonical planSHA,
GO nguyên byteSHA, preflight perarm lower/upper, số tiền ngày/headroom, pending,
đường mới/absence, readiness CLEAN evidence. Đây chỉ là nháp cho lead duyệt.
Không thêm dòng GO-SHA256 vào status/lead-checks.md thay lead.

## 4. Lệnh sau GO riêng — CHƯA ĐƯỢC CHẠY

```bash
# Chỉ sau GO T5.70 <GO_SHA> + publication + GPU/API slot do lead cấp.
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m server.brain.t570_cli --run \
  --root "$PWD" --pricing "$T570_PREP_DIR/pricing.raw.json" \
  --plan "$T570_PREP_DIR/plan-final.json" \
  --go-file "$T570_PREP_DIR/go-draft.json" --go-sha256 '<GO_SHA_LEAD>' \
  --output "$T570_PREP_DIR/result-20261025.json" \
  --fence "$T570_PREP_DIR/started-20261025.json" \
  --max-run-vnd 2000 --max-arm-vnd 1000 --clean-before
```

Parent lấy shared slotT5.70, GETgiá kiểm binding trước key/spawn; child khôngGET
lặp. Lượt đã gửi phải drain; parent chờ child thoát/cleanup rồi settle0/30/120.
Không tự nhả slotT570 hoặc retry job. Giảm usage là cảnh báo; max_seen dùngquỹ,
final mẫu cuối dùng đối soát; unknown không trừ. Không gọi lệnh thật khi soạn.
