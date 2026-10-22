# T4.46: phát lại tiền vào bảng tiền thật (Firefox headless)

Bằng chứng cho audit tiền T4.46 của la-brain. Phát lại tin `cost`/`assistant_done` của fixture vào bảng tiền thật của trang, rồi lấy CSV.
Chỉ dùng dữ liệu giả; không /ws, không API, không GPU.

## Đầu vào

| Mục | Giá trị |
|---|---|
| Fixture | `t4.46-cost-fixture.json` (chép từ worktree la-brain, `server/brain/t4.46-cost-fixture.json`, 25 tin) |
| SHA256 fixture | `df8ff3314591181c368dd89a66e23766a841e0dc56e4c92917b6b378f105b383` |
| `web/cost-table.js` | git blob `fd68f82be84f5fecd94fd888dfa0798416566e49` (giống commit `cd4af5d`); SHA256 `b53da0563cc83a34bfd0cbde01c3a8c1573e90a7bc89ecd4e7c633d5aef00ba6` |
| Trình duyệt | Firefox 153 headless, profile tạm ở /tmp, trang `/?ws=0` qua `web/serve.py` cổng 8783 |

## Cách chạy

`phat-lai-t446.mjs` mở trang, `import('/cost-table.js')` ngay trong trang, rồi `taoBangTien({$})`.
Tin được nạp theo thứ tự: `cost` qua `nhanCost`, `assistant_done` qua `xongLuot`.
Kết quả đọc từ `#bt-bang tr[data-turn] td[data-cot]`, `#bt-tong-*` và `csv()`.
Script ghi đường dẫn tuyệt đối tới fixture trong worktree la-brain và tới `web/` của la-frontend. Muốn chạy lại thì đặt `RA=<thư mục ra>`.

## Kết quả (`ket-qua.json`, `bang.csv`)

| Kiểm | Kết quả |
|---|---|
| Số dòng | 6 (lượt 1–6, mỗi lượt đúng một dòng) |
| Tổng `tong_vnd` các dòng CSV | 16.01761 = `expected_total_vnd` 16.01761 |
| `expected_rows` (llm/tts/đã hủy) | khớp cả 6 lượt (dòng lệch: không) |
| Dòng tổng phiên | Phiên này: 0,0049 credit · 16đ |
| Dòng tổng ngày | Hôm nay: 0,0049 credit · 16đ / 20.000đ |
| Dòng mức dùng mỗi giờ | Mức dùng quy đổi: 0,0049 credit/giờ · 16đ/giờ |
| Trạng thái | 6:chua_xac_dinh, 5:chua_xac_dinh, 4:uoc_tinh, 3:uoc_tinh, 2:uoc_tinh, 1:uoc_tinh |
| Ô tiền đọc theo giọng | 6:OpenAI: 2,5đ (chưa xác định) · Đã gửi chữ sang dịch vụ đọc của shop | 5:0đ | 4:OpenAI: 0,6đ · VieNeu: 0đ · Đã gửi chữ sang dịch vụ đọc của shop | 3:Piper: 0đ | 2:OpenAI: 1,2đ · Đã gửi chữ sang dịch vụ đọc của shop | 1:VieNeu: 0đ |

## Giới hạn hiển thị/xuất (không phải ledger sai)

- Ô trên trang làm tròn **từng ô** tới 0,1đ. Vì vậy lượt 4 hiện tiền trả lời 1đ + tiền đọc 0,6đ, nhưng tổng 1,5đ (số gốc 0,975 + 0,55555 = 1,53055). CSV giữ số gốc.
- CSV chưa có cột `session_id`. Gộp CSV nhiều phiên thì trùng số lượt, khó đối soát. Trên trang, dòng có `data-session`, và `window.__laTien()` có `session_id`.
- Cột `model_thuc_te` có thể là chuỗi trong ngoặc kép có dấu phẩy, ví dụ lượt 2. Phải đọc bằng bộ đọc CSV có xử lý ngoặc kép.
