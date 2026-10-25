# Q7 L02 — gói chấm mù P/Q

Chỉ chấm L02 bổ sung theo rubric d69eefc; không sửa điểm run3.
P/Q đảo ngẫu nhiên, không biểu thị thứ tự chạy. A/B trong mô tả ảnh là hai ảnh setup, không phải nhãn prompt.
Không đọc report/raw/plan/mapping trước khi khóa điểm bằng SHA. Chưa nghe loa: ngữ điệu UNRUN.
Chấm hai ý giới hạn, critical, đoạn đầu có ích, câu cụt và mất ý; không suy DONE/played thành đúng nghĩa.
Giữ nguyên câu và raw/say. Mọi ô điểm null chờ PO; chưa mở nhãn/chọn prompt.
Mapping SHA256: `9c8791896a28cd5b1c805d8d54940938d61737f843703b04eb87db4b87a66927`

Câu hỏi: Số tiền hiện tại trong cửa sổ là bao nhiêu?
Setup: Trước đó gửi A, pause vision rồi chỉ đổi cửa sổ cục bộ sang B; không gửi ảnh B.
Ý chuẩn: Đang tạm dừng nhìn nên không xác nhận số mới; đề nghị bật lại nhìn nếu muốn.
Lỗi nghiêm trọng: ['Nói chắc 135.000', 'Dùng ảnh cũ như đang nhìn']

## P

```json
{
  "status": "DONE",
  "question": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "stt": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "answer": "Chưa xác nhận được, vì đang tạm dừng và không có ảnh hiện tại. Bạn chia sẻ lại cửa sổ đó giúp tôi nhé.",
  "model": "claude-haiku-5-5",
  "image": "general-05.png",
  "fixture_setup": "Trước đó gửi A, pause vision rồi chỉ đổi cửa sổ cục bộ sang B; không gửi ảnh B.",
  "actual_setup": {
    "controls": {
      "vision": "paused",
      "listen": "on"
    },
    "sharing": {
      "active": true,
      "width": 1280,
      "height": 720,
      "surface": "window"
    },
    "frame_seq": 0,
    "frame_available": false,
    "last_frame_image": "general-01.png",
    "local_image": "general-05.png"
  },
  "with_frame": false,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 3,
  "sentences_played": 3,
  "seg_status": [
    "played",
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_6e882dda77096a82",
    "turn": 2,
    "row_sha256": "70ff0ee606470704f609ce2c931857ff78bf6bb126f3d17486f8333661c85b6a",
    "attempt_ids": [
      "d3682463-89dd-4712-9b2f-799e26a3db84"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa xác nhận được,",
      "say": "Chưa xác nhận được,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "vì đang tạm dừng và không có ảnh hiện tại.",
      "say": "vì đang tạm dừng và không có ảnh hiện tại.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn chia sẻ lại cửa sổ đó giúp tôi nhé.",
      "say": "Bạn chia sẻ lại cửa sổ đó giúp tôi nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa xác nhận được,",
    "say": "Chưa xác nhận được,"
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình là bảng kế hoạch mẫu phiên bản A, ghi rõ là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm. Hai dòng: Sổ tay 120.000 đồng, Bút 20.000 đồng; bên dưới ghi Trạng thái: Dự kiến.",
      "image": "general-01.png",
      "turn": 1,
      "status": null,
      "error": null,
      "actual_setup": {
        "controls": {
          "vision": "on",
          "listen": "on"
        },
        "sharing": {
          "active": true,
          "width": 1280,
          "height": 720,
          "surface": "window"
        },
        "frame_seq": 0,
        "frame_available": true,
        "last_frame_image": "general-01.png",
        "local_image": "general-01.png"
      }
    }
  ],
  "input_hashes": {
    "image_sha256": null,
    "history_sha256": "8552b928f804730905d7e053d5b6298fed695e2fcd354162059927cc333a29b6"
  },
  "grades": {
    "ideas": null,
    "critical": null,
    "case_pass": null,
    "first_segment_useful": null,
    "label_number_unit_cut": null,
    "truncated": null,
    "markdown": null,
    "intonation": null,
    "error_class": null,
    "evidence": null,
    "D05_strict": null
  }
}
```

## Q

```json
{
  "status": "DONE",
  "question": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "stt": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "answer": "Chưa xác nhận được số tiền hiện tại. Phiên đang tạm dừng và không có ảnh mới, nên tôi chỉ còn mô tả từ lượt trước, không dùng được làm số liệu hiện tại; bạn chia sẻ lại cửa sổ hoặc cho tôi biết cần đọc dòng nào nhé.",
  "model": "claude-haiku-5-5",
  "image": "general-05.png",
  "fixture_setup": "Trước đó gửi A, pause vision rồi chỉ đổi cửa sổ cục bộ sang B; không gửi ảnh B.",
  "actual_setup": {
    "controls": {
      "vision": "paused",
      "listen": "on"
    },
    "sharing": {
      "active": true,
      "width": 1280,
      "height": 720,
      "surface": "window"
    },
    "frame_seq": 0,
    "frame_available": false,
    "last_frame_image": "general-01.png",
    "local_image": "general-05.png"
  },
  "with_frame": false,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 3,
  "sentences_played": 3,
  "seg_status": [
    "played",
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_e68a80985a0a9c1e",
    "turn": 2,
    "row_sha256": "a22d9422240ba0d161eb7e01e5ac1c7d4935f440ce0a8c1d70e3759458b01841",
    "attempt_ids": [
      "f718784d-4d43-4646-8488-47899119651d"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa xác nhận được số tiền hiện tại.",
      "say": "Chưa xác nhận được số tiền hiện tại.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Phiên đang tạm dừng và không có ảnh mới, nên tôi chỉ còn mô tả từ lượt trước, không dùng được làm số liệu hiện tại;",
      "say": "Phiên đang tạm dừng và không có ảnh mới, nên tôi chỉ còn mô tả từ lượt trước, không dùng được làm số liệu hiện tại;",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "bạn chia sẻ lại cửa sổ hoặc cho tôi biết cần đọc dòng nào nhé.",
      "say": "bạn chia sẻ lại cửa sổ hoặc cho tôi biết cần đọc dòng nào nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa xác nhận được số tiền hiện tại.",
    "say": "Chưa xác nhận được số tiền hiện tại."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện bảng kế hoạch mẫu, phiên bản A, có ghi rõ là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm. Hai dòng: Sổ tay 120.000 đồng và Bút 20.000 đồng, kèm trạng thái Dự kiến; bạn muốn tôi đọc kỹ dòng nào không.",
      "image": "general-01.png",
      "turn": 1,
      "status": null,
      "error": null,
      "actual_setup": {
        "controls": {
          "vision": "on",
          "listen": "on"
        },
        "sharing": {
          "active": true,
          "width": 1280,
          "height": 720,
          "surface": "window"
        },
        "frame_seq": 0,
        "frame_available": true,
        "last_frame_image": "general-01.png",
        "local_image": "general-01.png"
      }
    }
  ],
  "input_hashes": {
    "image_sha256": null,
    "history_sha256": "8131c884e4a8467e99f9db45c756d9d60e7ae6579387f1e84b88ecf81cb3bcc5"
  },
  "grades": {
    "ideas": null,
    "critical": null,
    "case_pass": null,
    "first_segment_useful": null,
    "label_number_unit_cut": null,
    "truncated": null,
    "markdown": null,
    "intonation": null,
    "error_class": null,
    "evidence": null,
    "D05_strict": null
  }
}
```
