# Live Assistant: thiết kế GĐ1 (bản trình chủ dự án duyệt)

Bản gộp của la-lead, 22/10/2026. Bản tóm tắt 1 trang cho người không làm kỹ thuật: `docs/spec/gd1-owner-brief.md`. Chi tiết từng phần nằm trong các contract:

- `docs/contracts/voice.md`: tai và miệng.
- `docs/contracts/brain.md`: não.
- `docs/contracts/websocket.md`: đường nối giữa trang và máy chủ.

Lý do từng lựa chọn: `docs/decisions.md` (L-01 đến L-14). Tiêu chí nghiệm thu: `docs/spec/acceptance.md`. Kế hoạch test: `tests/G2-TEST-PLAN.md`.

## 1. Sơ đồ
```
Firefox: trang 127.0.0.1 (web/, la-frontend)
  ├─ chia sẻ cửa sổ (getDisplayMedia, có con trỏ) → khung JPEG ≤1280 px, CHỈ gửi khi màn hình đổi (L-13)
  ├─ micro (echoCancellation) → PCM 16 kHz, gói 20 ms
  └─ loa: phát PCM 24 kHz; Esc = hủy câu trả lời; nút "Dừng phiên" (L-10)
        ⇅ WebSocket nhị phân + JSON (websocket.md), chỉ 127.0.0.1
Máy chủ Python (server/)
  ├─ app/ (la-frontend): /ws, phiên, ping đồng bộ đồng hồ, chuyển sự kiện
  ├─ voice/ (la-voice): VAD Silero → Whisper large-v3-turbo trên GPU (chạy trong máy)
  │                     → TTS: gpt-4o-mini-tts coral → Gemini TTS → Piper cục bộ (L-05, L-12)
  └─ brain/ (la-brain): hồ sơ (profiles/manifest.toml, L-08) + 4 lượt gần nhất + khung mới nhất (L-13)
                        → Haiku 4.5, hedge Haiku sau 3,9 s; Sonnet 5.5 chỉ khi "nghĩ kỹ" (L-11)
                        → đồng hồ chi phí theo bảng /pricing của shop, chặn khi vượt trần
```

## 2. Một lượt nói, theo thứ tự
1. Bạn nói. VAD báo `speech_start`, trang được yêu cầu khung mới. Nếu màn hình không đổi, trang trả "unchanged" (L-03, L-13).
2. Bạn ngừng 450 ms. Whisper chạy sớm. Nếu `speculative_stt` bật, câu tạm được gửi LLM sớm (**mặc định tắt, cần duyệt**, xem mục 5).
3. Ngừng 700 ms thì chốt lượt. Mốc `speech_end_ms` = khung có giọng cuối cùng (L-01, L-14).
4. Brain ghép prompt hồ sơ + lịch sử ngắn + khung mới nhất rồi gọi Haiku 4.5, có streaming.
5. Câu đầu (≤12 từ) xong là đưa ngay sang TTS. Byte âm thanh đầu tiên được đẩy xuống trang và trang phát ra.
6. GĐ2 dùng loa: trong lúc trợ lý nói thì tạm không nghe (`half_duplex`, L-09). GĐ3 mới làm nói chen.

## 3. Ngân sách độ trễ (số đo thật 22/10, chưa phải đo đầu cuối)
| Khâu | Thời gian |
|---|---|
| VAD chốt lượt | 0,7 s |
| Whisper | ~0,5 s (đo 0,5–0,67 s/câu) |
| Chữ đầu của Haiku 4.5 qua shop | p50 2,8 s, p90 3,36 s (8/8 thành công) |
| Hoàn thành câu đầu | ~0,3 s |
| TTS ra byte đầu | 1,25–1,5 s |
| **Tổng ước tính** | **~5,5–6,3 s**: sát ngưỡng G2 ≤6 s |

- Sonnet 5.5 qua shop: các lượt thành công mất 6,3–8,4 s tới chữ đầu, và 4/8 lượt timeout. Vì vậy **ngưỡng GĐ3 "lượt nặng ≤5 s" không thể đạt được với Sonnet qua shop** (xem câu hỏi Q3).
- Cách giảm độ trễ đã đưa vào thiết kế: STT sớm, câu đầu ngắn, hedge cùng họ Claude, đọc từng câu.

## 4. Chọn model và chi phí (L-11)
- Lượt thường: Haiku 4.5, khoảng 4đ mỗi lượt có ảnh. Hedge sau 3,9 s. Deadline chữ đầu 8 s, deadline cả lượt 12 s.
- "Nghĩ kỹ": Sonnet 5.5, UI báo "đang nghĩ kỹ", hedge sang Haiku sau 5 s.
- Gemini không làm LLM vì lỗi 4/8. Gemini TTS chỉ làm dự phòng thứ hai.
- Đồng hồ chi phí lấy giá trực tiếp từ `GET /pricing` của shop, vì bảng giá đổi ngay trong ngày 22/10. Tiền của request bị huỷ do hedge vẫn được tính và hiện trên UI.
- Trần: dev 20.000đ/ngày (báo ở 16.000đ). Khi dùng thật, mục tiêu GĐ3 là ≤7.000đ/giờ.

## 5. Dữ liệu ra ngoài máy (R2: cần duyệt)
| Dữ liệu | Đi đâu | Khi nào |
|---|---|---|
| Giọng nói | **Không đi đâu**. Whisper chạy trong máy, không lưu âm thanh | |
| Chữ bạn nói, câu đã chốt | ShopAIKey → Anthropic (Claude) | Mỗi lượt |
| Chữ bạn nói, câu tạm (STT sớm) | ShopAIKey | Chỉ khi bật `speculative_stt` (mặc định tắt) |
| Khung màn hình mới nhất (JPEG ≤1280 px) | ShopAIKey → Anthropic | Mỗi lượt hỏi, và khi màn hình đổi lúc tự quan sát. Không lưu xuống đĩa (S3) |
| Câu trả lời của trợ lý | ShopAIKey → OpenAI TTS, hoặc → Google (Gemini TTS) khi dự phòng | Mỗi câu |
| Prompt hồ sơ, 4 lượt lịch sử | ShopAIKey | Mỗi lượt |

Không bao giờ gửi đi: key, file cấu hình, ảnh lưu sẵn trên máy, âm thanh.

## 6. An toàn (S1–S5) và vận hành
- Mọi máy chủ chỉ nghe ở 127.0.0.1. Key đọc từ `~/.config/shopaikey/key`, không bao giờ ghi vào log hay trace.
- Tạm dừng nhìn: xoá khung đang giữ trong RAM, huỷ request đang mang ảnh. Tạm dừng nghe: ngừng gửi PCM.
- Team chạy liên tục. Watchdog systemd chạy mỗi 10 phút (đã bật). Phần khôi phục sau khi bật máy (`la-team.service`) chờ T0.3b xong mới bật.

## 7. Câu hỏi cho chủ dự án (trả lời qua la-lead)
1. **Q1:** Duyệt sơ đồ và luồng dữ liệu ở mục 1, 2 và 5 không? Có cho bật `speculative_stt` không? Bật thì nhanh hơn khoảng 0,25 s, nhưng câu tạm được gửi đi sớm.
2. **Q2:** Duyệt các ngưỡng **đề xuất** của la-po (L-04, xem gd1-owner-brief) không?
3. **Q3:** Ngưỡng GĐ3 cho lượt nặng (Sonnet) ≤5 s là không đạt được qua shop. Chọn một:
   - (a) nới lên khoảng **≤10 s cho riêng lệnh "nghĩ kỹ"**, các lượt thường vẫn ≤3,5 s;
   - (b) bỏ Sonnet, mọi lượt đều dùng Haiku;
   - (c) mua thêm nguồn Claude chính hãng chỉ để dùng cho "nghĩ kỹ".
4. **Q4:** Mức thu micro: giữ 100%, hạ hẳn xuống ~50%, hay chỉ hạ trong lúc test?
