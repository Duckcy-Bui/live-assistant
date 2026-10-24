# T5.40 ngày25 — nháp, chưa GO / chưa POST

HEAD đóng băng: `e45601112f88699bae874306ff0b35f716031f83` (lead00:07). Lập 2026-10-25T00:07:25.719026+07:00.
Đúng một GET công khai không auth: 2026-10-25T00:07:25.013271+07:00 → 2026-10-25T00:07:25.562085+07:00,
HTTP200, 175663 byte, không retry. Sau GET, audit chặn
mọi socket và luôn chặn key thật; blocked_IO_attempts=[]. Không usage/POST.

- Raw pricing SHA: `8f2d5aafdd94defc1ad02c5fc1c6e91fb8c816257a2dae828dff1cb975f1857c`.
- Semantic binding SHA: `5f20050b2ca02240517a94c714513456b2593266276fa99f85c6ee2225b2a671`.
- Plan canonical SHA: `bd904b3d8ea54afa255b3c0c2b4bf33a6ae08f9ae10cb7efdd1121c43554f22f`.
- GO NHÁP nguyên byte SHA: `a8411809faf4ac34c6a01b1f966f046891a379c1eda66c9ba97bec4dbede8e8d`.
- Plan file SHA (khác canonical): `8d73b37e8a8f0eaae89e1ee35f2155f5e2d17a8a1f54041a2a32070a80468d95`.

Giá ghim: version `a42d372ccf0b5dd13ecf71203521f9d2`, Haiku5.5 / claude_code_max,
ratio2 chỉ ghim không nhân thêm; in1/out5/cacheRead0,25/cacheWrite1,25,
credit_to_vnd3250, adjustment1. D02/D02/D03 nối tiếp, max_tokens60,
history rỗng, profile viet-tai-lieu, cache ephemeral5m, thinking disabled,
không hedge/retry. Prefix2341byte≈781token là ước tính, chưa chứng minh hit.

Giữ chỗ: 19.64218750, 19.64218750, 19.500đ, tổng 58.78437500đ
≤60đ, slack 1.21562500đ. Đã tính lại độc lập bằng Decimal.
Source pins: 380. Ledger chỉ mode=ro: ngày25 rows0/amount0,
reserved mọi ngày0. Lead00:07 xác nhận team dùng0đ, không GO nào khác mở;
ngày25 còn20000đ, phân bổ probe60đ còn19940đ. Không lấy A3 ngày24 cộng ngày25.

Đường mới GHIM trong plan:
- output: `/home/duckcy/work/live-assistant/data/t540/20261025-000724-preflight/report-20261025.json`
- fence: `/home/duckcy/work/live-assistant/data/t540/20261025-000724-preflight/started-20261025.json`

Cả hai và slot chưa tồn tại. Hai artifact24/10 chỉ đọc, SHA trước/sau khớp
(preflight-final.json ghi từng SHA). Không reset, đổi tên hoặc ghi đè.
Tất cả file mới0600/thư mục0700; không commit main khi đang đóng băng.

GO-draft decision=GO chỉ để lead duyệt schema, chưa phải quyền chạy. Lead/QA
kiểm chéo; lead công bố đúng SHA nguyên byte bằng dòng standalone trong
status/lead-checks.md rồi gửi `GO T5.40 <sha>` mới được chạy. Brain không công bố.

Lệnh CHƯA CHẠY:

```bash
cd /home/duckcy/work/live-assistant
CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m server.brain.probe_t540 \
  --pricing-file data/t540/20261025-000724-preflight/pricing.raw.json \
  --output data/t540/20261025-000724-preflight/report-20261025.json \
  --fence data/t540/20261025-000724-preflight/started-20261025.json \
  --run --go-ref 'la-lead T5.40 cache 2026-10-25 e4560111' \
  --expected-plan bd904b3d8ea54afa255b3c0c2b4bf33a6ae08f9ae10cb7efdd1121c43554f22f --max-run-vnd 60 \
  --go-file data/t540/20261025-000724-preflight/go-draft.json \
  --go-sha256 a8411809faf4ac34c6a01b1f966f046891a379c1eda66c9ba97bec4dbede8e8d --clean-before
```

Runner GETpricing so semanticSHA trướckey/usage/POST; rawSHA chỉ provenance.
Đổi giá/version/ratio/thiếu-trùng field →0POST và giữfence, khôngretry.
Drain/settle0,30,120; unknown không trừ0; lỗi/unknown chặn request tiếp.
Ngay trước chạy phải kiểm HEAD/GO/slot/ngày/headroom lại. Chưa có cachehit,
TTFT hoặc đối soát thật ngày25; tiền dự kiến là cận giữ chỗ, không hoá đơn.
