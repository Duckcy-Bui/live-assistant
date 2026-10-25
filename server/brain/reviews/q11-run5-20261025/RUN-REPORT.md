# Q11 lượt 5 — hoàn tất, chờ lead đối soát/REVOKE/nhả slot

- HEAD: 127bddffa26b24c0fb54b1de94dc1e4238d9567f; GO SHA256: d7329976c6c048742892a65c319b20f6e125d534ecce5f4449fa9beb9edb781a.
- Plan SHA256: 03cbe60119878ac1b09ed205fa5a9b95a513548fc8cec2cd0fcd6d547ae5ce36; result SHA256: 8599ab5847ef1f73a18aa0796bd59e210ddeea699cb094ea90b43df202fe9547.
- START 2026-10-25 18:17:28 +07; setsid nohup, parent 192238 / child 192287. Log và artifact 0600.
- 42/42 ca đích DONE (21/arm), 6 prelude, 2 mồi; 50 attempt, provider_error=0, FAILED/UNRUN=0. Không retry ngoài policy.
- BCH 240 / B2 320; history giữ, hedge OFF, cache+hint250, VieNeu-only. Trần 1250đ/arm và 2500đ/run.
- Ledger BCH 168.23218750đ + B2 177.79937500đ = 346.03156250đ; unknown mới 0.
- Usage +0/+30/+120 cùng 145,8438 cents; shop delta cuối/max_seen 346.0665000000006500đ.
- Chênh ledger−shop -0.01009560301290357037695946187%; phép tính trong ±10%. Runner vẫn reconciled=false: cần lead đối soát độc lập, không sửa raw.
- Settles đủ 0/30/120; mốc cuối 18:33:42 +07. Drain pending=[], reserved=0; child exit=0.
- Kiểm mới 18:34:29: PID parent/child không còn; GPU compute=[]; 8770/18770 đóng; socket runtime mất; ledger toàn hệ thống reserved=0. Unknown lịch sử giữ nguyên.
- Telemetry pha: 50/50 attempt có connect_tcp, TLS, request_headers, request_body, response_headers started/complete (500 event); không pha failed. DNS gồm connect, không tách DNS riêng; response_headers.complete không phải mốc byte đầu trên wire.
- 50/50 attempt stop_reason=end_turn; không có max_tokens stop. Chất lượng/latency so sánh chưa chấm trong báo cáo vận hành này, không suy B2 thắng.
- Slot vẫn giữ, không mở lượt mới. Lead ghi REVOKE rồi đọc/chạy script dưới đây; script mặc định chỉ kiểm, --apply mới gọi RunSlot.release kiểm GPU/socket/listener lại, không rm tay/không sửa ledger.

Release script SHA256: 6737094c0fe63e5ccc79d459f9a9fe40f2c2d8bcf6246e3418c7401e20d8a7b7

```bash
/home/duckcy/work/live-assistant/.venv/bin/python /home/duckcy/work/live-assistant/data/t570/20261025-181156-l65-q11-run5-preflight/release-after-lead-revoke.py
/home/duckcy/work/live-assistant/.venv/bin/python /home/duckcy/work/live-assistant/data/t570/20261025-181156-l65-q11-run5-preflight/release-after-lead-revoke.py --apply
```

Nguồn: result-q11-run5-20261025.json, run-summary.json, cleanup-final-check.json và plan-final.json trong cùng thư mục. Các lượt 2/3/4 không ghép vào tập so sánh này.
