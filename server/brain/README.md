# Brain runtime T4.1

Cấu hình vận hành: `config/config.toml` (L-24); schema ở `config/SCHEMA.md`, API ở `CONTRACT.md`.
Cài trong venv dự án bằng `pip install -r server/brain/requirements.txt` rồi test:
`python -m unittest discover -s server/brain -p 'test_*.py' -v`.

`RuntimeFactory.load(path)` lấy giá mới công khai, trả factory cho AppSession. Provider, ledger, trace và policy đều inject được; `test_session.py` chạy BrainSession thật với cổng voice/WS/provider giả. `metrics.summarize(events)` báo lỗi/timeout và TTFT có điều kiện theo model/giờ.

Smoke streaming async 22/10 19:54: đúng1 lượt Haiku4.5 với ảnh fixture, chữ đầu3,453s, tổng4,003s, usage667/54, ước tính3,04525đ; không gọi TTS. Bằng chứng `runtime-smoke-20261022.json`. Đây chỉ chứng minh đường LLM thật, chưa chứng minh mic→loa hoặc đạtG2. Không tự chạy lại smoke.

## Spike T1.3 (lịch sử)

Chạy test offline: `python3 -m unittest discover -s server/brain -p 'test_*.py' -v`.
Bench mặc định không gọi API: `python3 -m server.brain.bench`.
Chỉ chạy `--live --output server/brain/<file-moi>.json` khi có ngân sách do lead cấp. Không retry tự động. Key chỉ đọc đúng đường dẫn đã chốt; không log request, ảnh, câu trả lời hay body lỗi upstream.

Adapter đồng bộ trả `StreamEvent(text|usage|done)`; `usage` là snapshot tích lũy, phải lấy bản cuối, không cộng các event. Caller đóng generator khi huỷ. Chưa phải interface async của MVP; không gọi trực tiếp trong event loop. Timeout là socket timeout, chưa là deadline toàn lượt. Stream thiếu dấu kết thúc báo lỗi; thiếu usage không quy thành 0đ. Không bật cache_control.

## Số đo 22/10/2026, 18:57–18:58 (+07)

Ảnh duy nhất: `tests/fixtures/terminal-error.jpg`. Mỗi model một lượt, max_tokens=160. JSON chi tiết: `bench-20261022.json`.

| Model | Chữ đầu (s) | Tổng (s) | Ước tính VND |
|---|---:|---:|---:|
| Sonnet 5.5 | 15,272 | 17,470 | 10,718825 |
| Haiku 4.5 | 2,824 | 3,707 | 3,714750 |
| Gemini 3.1 flash-lite | 1,889 | 2,345 | 3,235050 |

Tổng 17,668625đ ước tính, trong 1.000đ được cấp. Sonnet lần này chậm hơn số đo trước 3,7–4 s; n=1 không phải p50/p95 hay SLA. Sonnet báo 23 cache-read/239 cache-write dù không chủ động bật cache; chưa đủ chứng minh cache hữu ích hoặc phủ nhận quan sát cũ. Không dùng cache để dự báo tiết kiệm.

## Giá và đối soát

GET `https://api.shopaikey.com/pricing` trước lượt đo. Chọn đúng `groups[].name` và giá `models[]` của nhóm; KHÔNG nhân thêm ratio nhóm. Snapshot có pricing_version, rate và hash config. `config/brain.json` cho đổi nhóm, adjustment, credit_to_vnd. 1 credit USD=3.250đ theo la-lead.

Nguồn la-lead: usage trước đó xác nhận claude_code với Sonnet 2/10 credit USD mỗi triệu token. Hệ số 0,5 so với bảng cũ 4/20 chỉ là metadata. Gemini dùng nhóm gemini (0,6/3,6) theo suy luận từ lỗi distributor cũ; chưa xác nhận tiền thực thu.

Anthropic input không gồm cache; OpenAI prompt_tokens gồm cached_tokens nên trừ phần cache trước khi tính. Giá cache thiếu mà có token cache => cost=null. Tiền trong JSON là `estimated`; chỉ chủ dự án xem được trang usage. Chờ chủ đối soát ba lượt mới, chưa tuyên bố đạt khớp ±10%. Nếu giá/nhóm thay đổi, giữ snapshot cũ và tạo config mới, không sửa số đo cũ.

Bench dự phòng 20.000 input tokens/lượt với fixture nhỏ, tổng khoảng 243,67đ; đây là ước tính dự phòng, không phải giới hạn billing phía shop. Chưa có bộ giữ ngân sách dùng chung nhiều tiến trình; spike chỉ chạy một đợt đã được phân bổ bởi lead.
