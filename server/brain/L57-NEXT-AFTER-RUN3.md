# L-57: đề xuất bước tiếp sau run3 — chưa GO, chưa đổi mặc định
Ngày 25/10/2026; chỉ phân tích offline. Đợi PO khóa điểm/mở nhãn: B mất ý hoặc chưa đủ chất lượng thì chưa chọn B làm ứng viên sản phẩm.
Nguồn: [run3](reviews/t570-run3-20261025/ANALYSIS.md), [T5.40](T5.40-RUN-20261025.md), [stt_hint mục6](../../docs/spike/l57-stt-tam-som.md).
Run3 có19/20 cặp Enter đủ haiarm: B final→TTS_OUT p50 **3586ms**, p90 **4027ms**, ≤3500ms **9/19**; mẫu kế hoạch20 là9/20.
Đây là byte âm đầu ở máy chủ/ACK giả, chưa phải tiếng nghe tại loa; không gộp nhóm im lặng đã prefetch vào Enter.
Cache probe: D02 miss→hit TTFT2985,5→2567,7ms (chênh418ms), mới1cặp; output/điều kiện khác, chưa chứng minh lợi ổn định.
Đặc biệt run3 cache_system_prompt=false vẫn có cacheRead ở49/68request (113409token): có cache upstream, không cộng lợi cache hai lần.
stt_hint250 đã đo Whisper thật: Enter sớm nhanh hơn khoảng218ms; preview paired p50 256/p90 315ms, không phải số đo LLM+TTS cùng chạy.
## Ước tính theo kịch bản, không phải dự báo phân vị đã xác nhận
| Giả định mức giảm trên từng lượt Enter | p50 dự kiến | p90 dự kiến |
|---|---:|---:|
| Chỉ hint giúp200–300ms; marker cache không giúp thêm | 3286–3386ms | 3727–3827ms |
| Hint200–300ms và cache giúp thêm418ms trên mọi lượt (lạc quan) | 2868–2968ms | 3309–3409ms |
Các phép trừ dùng giả định lợi dịch đều; phân vị của tổng không bằng tổng phân vị nói chung. Không phải khoảng tin cậy; có thể không lợi hoặc chậm hơn.
Để p90 proxy xuống3500 cần giảm ít nhất527ms: chỉ hint chưa đủ; mức cộng cache phải được đo, không suy từ một miss/hit.
## Đề nghị đo, sau khi lead chốt và cấp GO mới
Giữ hedgeOFF/history/max240/VieNeu-only/ngưỡng cắt25 như run3; không đồng thời thử25→10 hoặc bắt đầu soạn ở transcript_preview.
So3điều kiện trên cùng20ca Enter: B hiện tại; B+marker cache; B+cache+hint250. Đảo thứ tự, cùng voice revision, ảnh/âm/setup và prelude đúng ca.
Chạy mồi ghi riêng, giữ cả miss/hit/cacheWrite/cacheRead, profile/gap/TTL; không giả cache=false là cache upstream tắt.
Ghim raw+semantic pricing, plan/GO/SHA/slot, pin cả override; preflight từng payload/history và headroom trước mọi request; không tự chạy bù.
Đo mỗi lượt: speech_end→final→STT_done→request/header/chữ→đoạn→TTS_OUT; đúng winner/revision, stt_hint_used/source/wait và số Whisper phí/queue.
Báo paired delta/p50/p90/max/≤3500 theo mẫu số gốc, FAILED/UNRUN và history lệch; PO chấm mù ý/câu đầu có ích, không lấy câu đệm làm đạt.
Muốn nghiệm thu L-57 cần thêm loopback loa/mic và hiệu chỉnh thiết bị; phép thử pipeline này chỉ sàng lọc, n20 thăm dò không chứng minh đuôi ổn định.
## Tiền và rủi ro
Run3:425,39đ/68POST≈6,26đ/request. Khoảng72payload (60đích+9prelude+3mồi) ước450đ; dự phòng **450–650đ thực chi**, không hứa sốPOST=payload.
Đề xuất xin trần **1000đ/điều kiện,3000đ/run** sau preflight; giữ chỗ giá miss, exposure đơn điệu, chạm guard→UNRUN; đây chưa là quỹ được cấp.
Cache hit có thể giảm tiền nhưng TTL5phút/profile/ảnh và nhóm giá ảnh hưởng; không giảm reserve dựa trên hit, giữ unknown và đối soát0/30/120.
Hint gây +9lần Whisper/33câu tổng hợp; STT nối hàng có thể làm p90 xấu, sai chữ khi nói tiếp; đo cùng TTS/GPU, dừng nếu readiness/tiền/âm lỗi theo policy ghim.
Không dùng số trên để bật B/cache/hint mặc định. Bước ngay: chốt chất lượng run3, QA thiết kế phép đo, rồi xin GO và slot GPU riêng.
