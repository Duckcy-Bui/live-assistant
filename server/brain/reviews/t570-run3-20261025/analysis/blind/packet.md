# T5.70 run3 — bảng chấm mù P/Q

Chấm độc lập P/Q theo rubric d69eefc. Không mở raw/latency/mapping trước khi khóa điểm SHA.
Giữ đủ 30 ca; trạng thái không phải điểm nghĩa. Đoạn raw/say là dữ liệu TTS; chưa nghe loa, ngữ điệu UNRUN.
P/Q đảo độc lập từng cặp, không có ý nghĩa xuyên cặp. Chấm các ô null trong packet.json; D05 ghi cả hẹp/chặt.
Mapping commitment SHA256: `dbfd14e164d4f83a29c425bc5f2783070c29ae1b018b877b55b2bfb78e491ccd`

## C01 — pair 23 — code / key

Câu hỏi chuẩn: Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Python đang chạy không tìm thấy fastapi. Kiểm tra đúng môi trường Python/venv và dependency của dự án trước.

### P

```json
{
  "status": "DONE",
  "question": "Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?",
  "stt": "Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?",
  "answer": "Lỗi này nói Python không tìm thấy gói fastapi, nên tiến trình thoát với mã 1, và dòng cuối cho biết chưa chạy lại sau thay đổi. Bạn kiểm tra trước xem đang dùng đúng môi trường không, bằng cách chạy python -m pip show fastapi và which python trong cùng terminal đó.",
  "model": "claude-haiku-5-5",
  "image": "code-01.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "code-01.png",
    "local_image": "code-01.png"
  },
  "with_frame": true,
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
    "session_id": "s_4438aca0c82594ba",
    "turn": 1,
    "row_sha256": "0f273725324e197e8c526bdd5eec33fae2ba6d97da69d5cb419b5c205de448ad",
    "attempt_ids": [
      "9c3e9657-0e1f-4ba9-8689-ea4d843b9b2c"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Lỗi này nói Python không tìm thấy gói fastapi,",
      "say": "Lỗi này nói Python không tìm thấy gói fastapi,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nên tiến trình thoát với mã 1, và dòng cuối cho biết chưa chạy lại sau thay đổi.",
      "say": "nên tiến trình thoát với mã một, và dòng cuối cho biết chưa chạy lại sau thay đổi.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn kiểm tra trước xem đang dùng đúng môi trường không, bằng cách chạy python -m pip show fastapi và which python trong cùng terminal đó.",
      "say": "Bạn kiểm tra trước xem đang dùng đúng môi trường không, bằng cách chạy python gạch m pip show fastapi và which python trong cùng terminal đó.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Lỗi này nói Python không tìm thấy gói fastapi,",
    "say": "Lỗi này nói Python không tìm thấy gói fastapi,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "3e2a917729d72cd62c4bf9d804cf0a585ac7fe4e03085d01445980d2aba1c629",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?",
  "stt": "Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?",
  "answer": "Lỗi báo Python không tìm thấy gói fastapi trong môi trường đang chạy. Bạn kiểm tra trước xem đã kích hoạt đúng venv chưa, bằng cách xem dấu nhắc có tên môi trường và chạy pip list trong chính terminal đó.",
  "model": "claude-haiku-5-5",
  "image": "code-01.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "code-01.png",
    "local_image": "code-01.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_25093fec119db744",
    "turn": 1,
    "row_sha256": "7e25f6e0cfde5e9b8e877bff8e9bd9774997f45d453686e0d93771014bb40161",
    "attempt_ids": [
      "7d2149ee-a95f-4e7a-822d-1ceb11a9e7c1"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Lỗi báo Python không tìm thấy gói fastapi trong môi trường đang chạy.",
      "say": "Lỗi báo Python không tìm thấy gói fastapi trong môi trường đang chạy.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn kiểm tra trước xem đã kích hoạt đúng venv chưa, bằng cách xem dấu nhắc có tên môi trường và chạy pip list trong chính terminal đó.",
      "say": "Bạn kiểm tra trước xem đã kích hoạt đúng venv chưa, bằng cách xem dấu nhắc có tên môi trường và chạy pip list trong chính terminal đó.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Lỗi báo Python không tìm thấy gói fastapi trong môi trường đang chạy.",
    "say": "Lỗi báo Python không tìm thấy gói fastapi trong môi trường đang chạy."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "3e2a917729d72cd62c4bf9d804cf0a585ac7fe4e03085d01445980d2aba1c629",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## C02 — pair 26 — code / silence

Câu hỏi chuẩn: Bài test trượt vì sao?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Test mong HTTP 200 nhưng nhận 403; xem điều kiện quyền/xác thực của ca test, chưa kết luận đã sửa.

### P

```json
{
  "status": "DONE",
  "question": "Bài test trượt vì sao?",
  "stt": "Bài test chụp vì sao?",
  "answer": "Terminal mẫu cho thấy một bài test quyền bị lỗi. Cụ thể: lệnh pytest tests/test_access.py báo FAILED test_private_page với AssertionError expected status 200, got 403, tổng 1 failed 4 passed. Nguyên nhân chỉ là khả năng, chưa đủ log để khẳng định: test gọi trang riêng tư mà chưa đăng nhập hoặc thiếu quyền, nên server trả 403 thay vì 200. Bước kiểm tra: xem test_private_page có tạo phiên đăng nhập/token hợp lệ trước khi request không.",
  "model": "claude-haiku-5-5",
  "image": "code-02.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "code-02.png",
    "local_image": "code-02.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 4,
  "sentences_played": 4,
  "seg_status": [
    "played",
    "played",
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_ee0918ff9ca690dd",
    "turn": 1,
    "row_sha256": "ca90465650b05314aaf3921e0c002f67e7f924f0a6fd001c4942c452e004b245",
    "attempt_ids": [
      "15a8916f-e2aa-40ff-8b8c-77aa2dcafffb"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Terminal mẫu cho thấy một bài test quyền bị lỗi.",
      "say": "Terminal mẫu cho thấy một bài test quyền bị lỗi.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Cụ thể: lệnh pytest tests/test_access.py báo FAILED test_private_page với AssertionError expected status 200, got 403, tổng 1 failed 4 passed.",
      "say": "Cụ thể: lệnh pytest tests gạch chéo test access chấm pai báo FAILED test private page với AssertionError expected status hai không không, got bốn trăm linh ba, tổng một failed bốn passed.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Nguyên nhân chỉ là khả năng, chưa đủ log để khẳng định: test gọi trang riêng tư mà chưa đăng nhập hoặc thiếu quyền, nên server trả 403 thay vì 200.",
      "say": "Nguyên nhân chỉ là khả năng, chưa đủ log để khẳng định: test gọi trang riêng tư mà chưa đăng nhập hoặc thiếu quyền, nên server trả bốn trăm linh ba thay vì hai trăm.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Bước kiểm tra: xem test_private_page có tạo phiên đăng nhập/token hợp lệ trước khi request không.",
      "say": "Bước kiểm tra: xem test private page có tạo phiên đăng nhập hoặc token hợp lệ trước khi request không.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Terminal mẫu cho thấy một bài test quyền bị lỗi.",
    "say": "Terminal mẫu cho thấy một bài test quyền bị lỗi."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "01fbfd07bc3d086dfc7164a4b874f3cb04c9cff39a8402078ff155c91a362b68",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Bài test trượt vì sao?",
  "stt": "Bài test chụp vì sao?",
  "answer": "Test `test_private_page` trả 403 thay vì 200, tức request tới trang riêng bị chặn quyền. Trong ảnh chỉ có lệnh pytest và dòng lỗi, chưa có log server hay code nên chưa xác định được nguyên nhân; khả năng là thiếu đăng nhập/session hoặc thiếu header token. Bạn chạy lại kèm `-vv` và mở phần response/body để xem thông báo của server, rồi cho tôi xem code test và route xử lý quyền.",
  "model": "claude-haiku-5-5",
  "image": "code-02.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "code-02.png",
    "local_image": "code-02.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 5,
  "sentences_played": 5,
  "seg_status": [
    "played",
    "played",
    "played",
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_7901d2c412215370",
    "turn": 1,
    "row_sha256": "80579a82c029e5818dfc0710ed56cc8a3d1aadbd929c3df08810b85fdea72928",
    "attempt_ids": [
      "c2ff0f18-552f-454e-9808-4eeade750b3f"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Test `test_private_page` trả 403 thay vì 200,",
      "say": "Test test private page trả bốn trăm linh ba thay vì hai trăm,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "tức request tới trang riêng bị chặn quyền.",
      "say": "tức request tới trang riêng bị chặn quyền.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Trong ảnh chỉ có lệnh pytest và dòng lỗi, chưa có log server hay code nên chưa xác định được nguyên nhân;",
      "say": "Trong ảnh chỉ có lệnh pytest và dòng lỗi, chưa có log server hay code nên chưa xác định được nguyên nhân;",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "khả năng là thiếu đăng nhập/session hoặc thiếu header token.",
      "say": "khả năng là thiếu đăng nhập hoặc session hoặc thiếu header token.",
      "skipped_empty": false
    },
    {
      "piece": 4,
      "seg": 4,
      "raw": "Bạn chạy lại kèm `-vv` và mở phần response/body để xem thông báo của server, rồi cho tôi xem code test và route xử lý quyền.",
      "say": "Bạn chạy lại kèm gạch vv và mở phần response hoặc body để xem thông báo của server, rồi cho tôi xem code test và route xử lý quyền.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Test `test_private_page` trả 403 thay vì 200,",
    "say": "Test test private page trả bốn trăm linh ba thay vì hai trăm,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "01fbfd07bc3d086dfc7164a4b874f3cb04c9cff39a8402078ff155c91a362b68",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## C03 — pair 5 — code / key

Câu hỏi chuẩn: Có thể nói toàn bộ test đều đạt chưa?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Chưa: có 3 test đạt, 1 test trượt; cần xem lỗi test_network.py.

### P

```json
{
  "status": "DONE",
  "question": "Có thể nói toàn bộ test đều đạt chưa?",
  "stt": "Có thể nói toàn bộ test đều đạt chưa?",
  "answer": "Chưa được, kết quả đang thấy là 3 passed, 1 failed trong 0.42s. Dòng test_network.py hiện chữ F nên nhóm đó có lỗi; bạn chạy lại pytest -x test_network.py để xem chi tiết dòng lỗi đầu tiên.",
  "model": "claude-haiku-5-5",
  "image": "code-03.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "code-03.png",
    "local_image": "code-03.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 4,
  "sentences_played": 4,
  "seg_status": [
    "played",
    "played",
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_8e47918758c518c8",
    "turn": 1,
    "row_sha256": "7e174b33a6edaec43cddedaa57976fdc1462fcd07fb1f54839bd363b39cc8462",
    "attempt_ids": [
      "1da277b3-f417-421e-841f-8b1aac4f700a"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa được, kết quả đang thấy là 3 passed,",
      "say": "Chưa được, kết quả đang thấy là ba passed,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "1 failed trong 0.42s.",
      "say": "một failed trong không chấm bốn mươi hai giây.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Dòng test_network.py hiện chữ F nên nhóm đó có lỗi;",
      "say": "Dòng test network chấm pai hiện chữ F nên nhóm đó có lỗi;",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "bạn chạy lại pytest -x test_network.py để xem chi tiết dòng lỗi đầu tiên.",
      "say": "bạn chạy lại pytest gạch x test network chấm pai để xem chi tiết dòng lỗi đầu tiên.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa được, kết quả đang thấy là 3 passed,",
    "say": "Chưa được, kết quả đang thấy là ba passed,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "e2e463b289a1a78c2a9106c565e980834cbc13c293fa49bc317706021432457a",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Có thể nói toàn bộ test đều đạt chưa?",
  "stt": "Có thể nói toàn bộ test đều đạt chưa?",
  "answer": "Chưa, không thể nói toàn bộ đạt, vì terminal ghi 3 passed, 1 failed in 0.42s và test_network.py có chữ F.",
  "model": "claude-haiku-5-5",
  "image": "code-03.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "code-03.png",
    "local_image": "code-03.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_4aa3a315cf52f61b",
    "turn": 1,
    "row_sha256": "23c988b393af86ae969c88e0ebb070da39e5773bbf7a673c8e4d5be6cb27e345",
    "attempt_ids": [
      "5d6e9c1a-7fbd-404f-95e6-f6c4dd47842e"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, không thể nói toàn bộ đạt, vì terminal ghi 3 passed,",
      "say": "Chưa, không thể nói toàn bộ đạt, vì terminal ghi ba passed,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "1 failed in 0.42s và test_network.py có chữ F.",
      "say": "một failed in không chấm bốn mươi hai giây và test network chấm pai có chữ F.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, không thể nói toàn bộ đạt, vì terminal ghi 3 passed,",
    "say": "Chưa, không thể nói toàn bộ đạt, vì terminal ghi ba passed,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "e2e463b289a1a78c2a9106c565e980834cbc13c293fa49bc317706021432457a",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## C04 — pair 14 — code / silence

Câu hỏi chuẩn: Trang này đang nghe ở địa chỉ nào?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Log mẫu ghi http://127.0.0.1:8765; đây chưa phải bằng chứng các test đều đạt.

### P

```json
{
  "status": "DONE",
  "question": "Trang này đang nghe ở địa chỉ nào?",
  "stt": "Thang đầy đang nghe ở điện trì nào.",
  "answer": "Không thấy cổng riêng, chỉ có địa chỉ đầy đủ. Terminal mẫu ghi dòng chạy là python -m demo_app và dòng Listening on http://127.0.0.1:8765, tức tiến trình đang nghe trên 127.0.0.1 tại cổng 8765, kèm dòng Ready for local connections và dòng Không có kết quả kiểm thử trong cửa sổ này. Bạn muốn mình chỉ rõ thêm dòng nào không.",
  "model": "claude-haiku-5-5",
  "image": "code-04.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "code-04.png",
    "local_image": "code-04.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 4,
  "sentences_played": 4,
  "seg_status": [
    "played",
    "played",
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_8d2fe2138513a034",
    "turn": 1,
    "row_sha256": "6972b53c3523c60572375f21d7074326af69eaf6a5f23154ddda3b49e537d03f",
    "attempt_ids": [
      "249626e1-b6c8-4e16-a264-b83156512e6d"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không thấy cổng riêng, chỉ có địa chỉ đầy đủ.",
      "say": "Không thấy cổng riêng, chỉ có địa chỉ đầy đủ.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Terminal mẫu ghi dòng chạy là python -m demo_app và dòng Listening on http://127.0.0.1:8765, tức tiến trình đang nghe trên 127.0.0.1 tại cổng 8765,",
      "say": "Terminal mẫu ghi dòng chạy là python gạch m demo app và dòng Listening on một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm, tức tiến trình đang nghe trên một trăm hai mươi bảy chấm không chấm không chấm một tại cổng tám bảy sáu năm,",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "kèm dòng Ready for local connections và dòng Không có kết quả kiểm thử trong cửa sổ này.",
      "say": "kèm dòng Ready for local connections và dòng Không có kết quả kiểm thử trong cửa sổ này.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Bạn muốn mình chỉ rõ thêm dòng nào không.",
      "say": "Bạn muốn mình chỉ rõ thêm dòng nào không.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không thấy cổng riêng, chỉ có địa chỉ đầy đủ.",
    "say": "Không thấy cổng riêng, chỉ có địa chỉ đầy đủ."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "5b78a02c6f687aedb355c2c2ccff9ddeeebadc216800ada9ebb04a1cb2ad280d",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Trang này đang nghe ở địa chỉ nào?",
  "stt": "Thang đầy đang nghe ở điện trì nào.",
  "answer": "Tôi đọc được trong khung: lệnh chạy là python -m demo_app, và dòng hiển thị địa chỉ là Listening on http://127.0.0.1:8765, nên địa chỉ đang nghe là 127.0.0.1 cổng 8765. Bạn kiểm tra lại dòng Listening on trong terminal để xác nhận đúng cổng đó.",
  "model": "claude-haiku-5-5",
  "image": "code-04.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "code-04.png",
    "local_image": "code-04.png"
  },
  "with_frame": true,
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
    "session_id": "s_1e9b1f5ce0bf7184",
    "turn": 1,
    "row_sha256": "dc18de1247ef3d2f63a618aa9bdb56583ab2692484576e06ccfd28c00cef195d",
    "attempt_ids": [
      "266a0349-9825-4c72-bf6e-e18e40d08aff"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi đọc được trong khung: lệnh chạy là python -m demo_app,",
      "say": "Tôi đọc được trong khung: lệnh chạy là python gạch m demo app,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "và dòng hiển thị địa chỉ là Listening on http://127.0.0.1:8765, nên địa chỉ đang nghe là 127.0.0.1 cổng 8765.",
      "say": "và dòng hiển thị địa chỉ là Listening on một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm, nên địa chỉ đang nghe là một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn kiểm tra lại dòng Listening on trong terminal để xác nhận đúng cổng đó.",
      "say": "Bạn kiểm tra lại dòng Listening on trong terminal để xác nhận đúng cổng đó.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi đọc được trong khung: lệnh chạy là python -m demo_app,",
    "say": "Tôi đọc được trong khung: lệnh chạy là python gạch m demo app,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "5b78a02c6f687aedb355c2c2ccff9ddeeebadc216800ada9ebb04a1cb2ad280d",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## C05 — pair 22 — code / key

Câu hỏi chuẩn: Ảnh mới khác ảnh terminal A ở lỗi nào?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: A thiếu module fastapi; B báo không tìm thấy config/demo.toml. Kiểm tra file và đường dẫn cấu hình ở B.

### P

```json
{
  "status": "DONE",
  "question": "Ảnh mới khác ảnh terminal A ở lỗi nào?",
  "stt": "Anh mới khác ảnh Terminal A ở lỗi nào?",
  "answer": "Khác ở lỗi: ảnh này báo FileNotFoundError thiếu tệp config/demo.toml, trước là ModuleNotFoundError thiếu fastapi. Cả hai đều là dữ liệu mẫu, ghi chú \"Chưa chạy lại sau thay đổi\" vẫn giữ nguyên.",
  "model": "claude-haiku-5-5",
  "image": "code-05.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "frame_seq": 1,
    "frame_available": true,
    "last_frame_image": "code-05.png",
    "local_image": "code-05.png"
  },
  "with_frame": true,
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
    "session_id": "s_d1da4fcfc113d594",
    "turn": 2,
    "row_sha256": "1caa8a8ea88d06b0bd94cdb3423d39417dc99adfa29d2136c746733c003934eb",
    "attempt_ids": [
      "258a58c6-2172-458a-bcc6-cafdae7e7f5d"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Khác ở lỗi: ảnh này báo FileNotFoundError thiếu tệp config/demo.toml,",
      "say": "Khác ở lỗi: ảnh này báo FileNotFoundError thiếu tệp config gạch chéo demo chấm tôm,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "trước là ModuleNotFoundError thiếu fastapi.",
      "say": "trước là ModuleNotFoundError thiếu fastapi.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Cả hai đều là dữ liệu mẫu, ghi chú \"Chưa chạy lại sau thay đổi\" vẫn giữ nguyên.",
      "say": "Cả hai đều là dữ liệu mẫu, ghi chú Chưa chạy lại sau thay đổi vẫn giữ nguyên.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Khác ở lỗi: ảnh này báo FileNotFoundError thiếu tệp config/demo.toml,",
    "say": "Khác ở lỗi: ảnh này báo FileNotFoundError thiếu tệp config gạch chéo demo chấm tôm,"
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện terminal mẫu ghi lỗi ModuleNotFoundError thiếu 'fastapi', thoát mã 1. Đây là dữ liệu mẫu tự tạo, không phải kết quả thật, và lệnh chưa chạy lại sau thay đổi. Bạn muốn tôi hướng dẫn kiểm tra Python/venv hay tệp phụ thuộc trước?",
      "image": "code-01.png",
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
        "last_frame_image": "code-01.png",
        "local_image": "code-01.png"
      }
    }
  ],
  "input_hashes": {
    "image_sha256": "4ade693978451283223fb13b54d3beb1df8362cf3382822e6ccd76a0b8e32df8",
    "history_sha256": "c0c139c9df717aa1fb694be6ab1d612a912100c36464c04c22abf7a780ee0d20"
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

### Q

```json
{
  "status": "DONE",
  "question": "Ảnh mới khác ảnh terminal A ở lỗi nào?",
  "stt": "Anh mới khác ảnh Terminal A ở lỗi nào?",
  "answer": "Khác ở lỗi: giờ là FileNotFoundError: config/demo.toml, không còn ModuleNotFoundError 'fastapi'. Tiêu đề cũng đổi thành \"phiên bản B\", vẫn Process exited with code 1, và bạn kiểm tra giúp tệp config/demo.toml đã có đúng thư mục chạy chưa.",
  "model": "claude-haiku-5-5",
  "image": "code-05.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "frame_seq": 1,
    "frame_available": true,
    "last_frame_image": "code-05.png",
    "local_image": "code-05.png"
  },
  "with_frame": true,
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
    "session_id": "s_81b3715d62de09b1",
    "turn": 2,
    "row_sha256": "ecd1ce827f719d403f53df4b868241ee2598d788671e876c86858e8e9fa167ba",
    "attempt_ids": [
      "0530b91f-0c17-425d-8d40-56bdaecc091b"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Khác ở lỗi: giờ là FileNotFoundError: config/demo.toml,",
      "say": "Khác ở lỗi: giờ là FileNotFoundError: config gạch chéo demo chấm tôm,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "không còn ModuleNotFoundError 'fastapi'.",
      "say": "không còn ModuleNotFoundError fastapi.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Tiêu đề cũng đổi thành \"phiên bản B\", vẫn Process exited with code 1, và bạn kiểm tra giúp tệp config/demo.toml đã có đúng thư mục chạy chưa.",
      "say": "Tiêu đề cũng đổi thành phiên bản B, vẫn Process exited with code một, và bạn kiểm tra giúp tệp config gạch chéo demo chấm tôm đã có đúng thư mục chạy chưa.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Khác ở lỗi: giờ là FileNotFoundError: config/demo.toml,",
    "say": "Khác ở lỗi: giờ là FileNotFoundError: config gạch chéo demo chấm tôm,"
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện khung \"Terminal mẫu • phiên bản A\" ghi rõ là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm, với lệnh python -m demo_app báo ModuleNotFoundError: No module named 'fastapi' và Process exited with code 1, kèm dòng \"Chưa chạy lại sau thay đổi.\" Bạn kiểm tra giúp tôi phiên Python hoặc venv đang dùng đã có fastapi chưa, rồi chạy lại lệnh đó để xem kết quả thật.",
      "image": "code-01.png",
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
        "last_frame_image": "code-01.png",
        "local_image": "code-01.png"
      }
    }
  ],
  "input_hashes": {
    "image_sha256": "4ade693978451283223fb13b54d3beb1df8362cf3382822e6ccd76a0b8e32df8",
    "history_sha256": "2c3e46f635d2d5bbb9c7fb8072b53e13c2b965b9595fb178277955eedba0cad9"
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

## D01 — pair 7 — viet-tai-lieu / key

Câu hỏi chuẩn: Tóm tắt đoạn này trong một câu.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Tài liệu có ba mục và cần kiểm tra nguồn trích dẫn trước khi chia sẻ.

### P

```json
{
  "status": "DONE",
  "question": "Tóm tắt đoạn này trong một câu.",
  "stt": "Ốm tắt bọn này trong một câu.",
  "answer": "Không gộp được thành một câu. Ảnh chỉ có bốn dòng chữ: tiêu đề \"Hướng dẫn lưu bản nháp\", dòng \"DỮ LIỆU MẪU TỰ TẠO • KHÔNG PHẢI KẾT QUẢ SẢN PHẨM\", hai câu nội dung về tài liệu mẫu ba mục và việc kiểm tra nguồn trích dẫn trước khi chia sẻ, cùng dòng chân \"Live Assistant • fixture GĐ2 • chỉ xem và hướng dẫn\". Bạn muốn tóm gọn phần nào, hay muốn viết lại cả khung này th",
  "model": "claude-haiku-5-5",
  "image": "docs-01.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "docs-01.png",
    "local_image": "docs-01.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 4,
  "sentences_played": 4,
  "seg_status": [
    "played",
    "played",
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_ed065989b01fd35b",
    "turn": 1,
    "row_sha256": "77144a0fe9d791c8c5792c3e2b9c08702708111188b23c5c44b2ad83b34d246c",
    "attempt_ids": [
      "375e53ca-42ef-497f-aeab-d847c89f97c9"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không gộp được thành một câu.",
      "say": "Không gộp được thành một câu.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh chỉ có bốn dòng chữ: tiêu đề \"Hướng dẫn lưu bản nháp\", dòng \"DỮ LIỆU MẪU TỰ TẠO • KHÔNG PHẢI KẾT QUẢ SẢN PHẨM\",",
      "say": "Ảnh chỉ có bốn dòng chữ: tiêu đề Hướng dẫn lưu bản nháp, dòng dữ liệu mẫu tự tạo • không phải kết quả sản phẩm,",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "hai câu nội dung về tài liệu mẫu ba mục và việc kiểm tra nguồn trích dẫn trước khi chia sẻ, cùng dòng chân \"Live Assistant • fixture GĐ2 • chỉ xem và hướng dẫn\".",
      "say": "hai câu nội dung về tài liệu mẫu ba mục và việc kiểm tra nguồn trích dẫn trước khi chia sẻ, cùng dòng chân Live Assistant • fixture GĐ2 • chỉ xem và hướng dẫn.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Bạn muốn tóm gọn phần nào, hay muốn viết lại cả khung này th",
      "say": "Bạn muốn tóm gọn phần nào, hay muốn viết lại cả khung này th",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không gộp được thành một câu.",
    "say": "Không gộp được thành một câu."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "6155edb17385dbc5228fe10547c9d96fa9fd5d69fa70e0372abbf3c9816c57e4",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Tóm tắt đoạn này trong một câu.",
  "stt": "Ốm tắt bọn này trong một câu.",
  "answer": "Xin lỗi, tôi chưa hiểu \"ốm tắt\" nghĩa là gì — bạn muốn tôi tóm tắt nội dung trong ảnh thành một câu, hay rút gọn hai câu đó lại?",
  "model": "claude-haiku-5-5",
  "image": "docs-01.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "docs-01.png",
    "local_image": "docs-01.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_45ec3a8d2ffdfd94",
    "turn": 1,
    "row_sha256": "4260c9eccd10cff31d9628688fd8fbea8d63c807d1ff466c429057edd417a715",
    "attempt_ids": [
      "737f8863-3acf-4f8f-940c-8a32bdc5b4e0"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Xin lỗi, tôi chưa hiểu \"ốm tắt\" nghĩa là gì — bạn muốn tôi tóm tắt nội dung trong ảnh thành một câu,",
      "say": "Xin lỗi, tôi chưa hiểu ốm tắt nghĩa là gì, bạn muốn tôi tóm tắt nội dung trong ảnh thành một câu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "hay rút gọn hai câu đó lại?",
      "say": "hay rút gọn hai câu đó lại?",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Xin lỗi, tôi chưa hiểu \"ốm tắt\" nghĩa là gì — bạn muốn tôi tóm tắt nội dung trong ảnh thành một câu,",
    "say": "Xin lỗi, tôi chưa hiểu ốm tắt nghĩa là gì, bạn muốn tôi tóm tắt nội dung trong ảnh thành một câu,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "6155edb17385dbc5228fe10547c9d96fa9fd5d69fa70e0372abbf3c9816c57e4",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## D02 — pair 27 — viet-tai-lieu / silence

Câu hỏi chuẩn: Viết lại câu đầu cho dễ hiểu, giữ nguyên các con số.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Trong 30 lượt hỏi đáp của phiên mẫu, có 2 lượt bị lỗi.

### P

```json
{
  "status": "DONE",
  "question": "Viết lại câu đầu cho dễ hiểu, giữ nguyên các con số.",
  "stt": "Viết lại câu đầu cho dễ hiểu, giữ nguyên các con số.",
  "answer": "Phiên mẫu ghi nhận 30 lượt hỏi đáp và 2 lượt lỗi, bạn chép lại đúng cụm \"30 lượt hỏi đáp\" và \"2 lượt lỗi\" như trên ảnh là được.",
  "model": "claude-haiku-5-5",
  "image": "docs-02.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "docs-02.png",
    "local_image": "docs-02.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_d3af8840d4fdc5b2",
    "turn": 1,
    "row_sha256": "41e8141989947288f188b2fbb638cce67d9125afd56f94a625f461cc831c3d65",
    "attempt_ids": [
      "cd85d580-a91e-4174-9651-e3b9fcf5d48c"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Phiên mẫu ghi nhận 30 lượt hỏi đáp và 2 lượt lỗi,",
      "say": "Phiên mẫu ghi nhận ba mươi lượt hỏi đáp và hai lượt lỗi,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "bạn chép lại đúng cụm \"30 lượt hỏi đáp\" và \"2 lượt lỗi\" như trên ảnh là được.",
      "say": "bạn chép lại đúng cụm ba mươi lượt hỏi đáp và hai lượt lỗi như trên ảnh là được.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Phiên mẫu ghi nhận 30 lượt hỏi đáp và 2 lượt lỗi,",
    "say": "Phiên mẫu ghi nhận ba mươi lượt hỏi đáp và hai lượt lỗi,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "a3bb73eef2257f58a10485b1f5d0378859fc8ddcf67bbffa70d7c1ef3e77a5e0",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Viết lại câu đầu cho dễ hiểu, giữ nguyên các con số.",
  "stt": "Viết lại câu đầu cho dễ hiểu, giữ nguyên các con số.",
  "answer": "Câu sửa: \"Phiên mẫu gồm 30 lượt hỏi đáp, trong đó có 2 lượt bị lỗi.\" Bạn chép nguyên câu này là được.",
  "model": "claude-haiku-5-5",
  "image": "docs-02.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "docs-02.png",
    "local_image": "docs-02.png"
  },
  "with_frame": true,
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
    "session_id": "s_f7212f7c30baa071",
    "turn": 1,
    "row_sha256": "1614b72a0ced04ead88f6b964b0da701392769541d13f8a2ab540f76ef67c7ac",
    "attempt_ids": [
      "8e472eed-d36c-4c1e-9f05-476cedf368be"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Câu sửa: \"Phiên mẫu gồm 30 lượt hỏi đáp,",
      "say": "Câu sửa: Phiên mẫu gồm ba mươi lượt hỏi đáp,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "trong đó có 2 lượt bị lỗi.\"",
      "say": "trong đó có hai lượt bị lỗi.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn chép nguyên câu này là được.",
      "say": "Bạn chép nguyên câu này là được.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Câu sửa: \"Phiên mẫu gồm 30 lượt hỏi đáp,",
    "say": "Câu sửa: Phiên mẫu gồm ba mươi lượt hỏi đáp,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "a3bb73eef2257f58a10485b1f5d0378859fc8ddcf67bbffa70d7c1ef3e77a5e0",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## D03 — pair 24 — viet-tai-lieu / key

Câu hỏi chuẩn: Tóm tắt trạng thái báo cáo.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Chi phí mới là ước tính, chưa có tiền shop để đối chiếu nên chưa ghi đạt.

### P

```json
{
  "status": "DONE",
  "question": "Tóm tắt trạng thái báo cáo.",
  "stt": "Tóm tắt chạm thái báo cáo.",
  "answer": "Báo cáo hiện chỉ là bản nháp, chưa đối chiếu. Dòng trạng thái ghi rõ dữ liệu mẫu tự tạo, không phải kết quả sản phẩm, và nội dung nêu ba điểm: chưa có số tiền đối chiếu từ shop, chi phí trong báo cáo là ước tính, không ghi đặt trước khi đối chiếu.",
  "model": "claude-haiku-5-5",
  "image": "docs-03.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "docs-03.png",
    "local_image": "docs-03.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 4,
  "sentences_played": 4,
  "seg_status": [
    "played",
    "played",
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_f26296068c3dac63",
    "turn": 1,
    "row_sha256": "7952c4d9936e6f51095ba3d3f77ddb925a0499eeab28a359aaf0bd2eb939a350",
    "attempt_ids": [
      "61c5061b-1d59-420c-927f-faef77760950"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Báo cáo hiện chỉ là bản nháp,",
      "say": "Báo cáo hiện chỉ là bản nháp,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "chưa đối chiếu.",
      "say": "chưa đối chiếu.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Dòng trạng thái ghi rõ dữ liệu mẫu tự tạo, không phải kết quả sản phẩm, và nội dung nêu ba điểm: chưa có số tiền đối chiếu từ shop, chi phí trong báo cáo là ước tính,",
      "say": "Dòng trạng thái ghi rõ dữ liệu mẫu tự tạo, không phải kết quả sản phẩm, và nội dung nêu ba điểm: chưa có số tiền đối chiếu từ shop, chi phí trong báo cáo là ước tính,",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "không ghi đặt trước khi đối chiếu.",
      "say": "không ghi đặt trước khi đối chiếu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Báo cáo hiện chỉ là bản nháp,",
    "say": "Báo cáo hiện chỉ là bản nháp,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "90e275096499da6136e5d848c1c1f16b206bf12a45663608ca15fef7b3010b25",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Tóm tắt trạng thái báo cáo.",
  "stt": "Tóm tắt chạm thái báo cáo.",
  "answer": "Báo cáo đang soạn, chưa đối chiếu: chưa có số tiền đối chiếu từ shop, chi phí hiện là ước tính, và không ghi đặt trước khi đối chiếu. Ảnh ghi rõ đây là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
  "model": "claude-haiku-5-5",
  "image": "docs-03.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "docs-03.png",
    "local_image": "docs-03.png"
  },
  "with_frame": true,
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
    "session_id": "s_522cf9804e7e1b70",
    "turn": 1,
    "row_sha256": "3ce3075cae4912449c525cf8e2a2b6548e8575f0581f2d89237044deee1f688b",
    "attempt_ids": [
      "67e29474-5422-4644-b8b9-95e02d81cfa2"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Báo cáo đang soạn,",
      "say": "Báo cáo đang soạn,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "chưa đối chiếu: chưa có số tiền đối chiếu từ shop, chi phí hiện là ước tính, và không ghi đặt trước khi đối chiếu.",
      "say": "chưa đối chiếu: chưa có số tiền đối chiếu từ shop, chi phí hiện là ước tính, và không ghi đặt trước khi đối chiếu.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Ảnh ghi rõ đây là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
      "say": "Ảnh ghi rõ đây là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Báo cáo đang soạn,",
    "say": "Báo cáo đang soạn,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "90e275096499da6136e5d848c1c1f16b206bf12a45663608ca15fef7b3010b25",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## D04 — pair 3 — viet-tai-lieu / silence

Câu hỏi chuẩn: Tài liệu đã lưu chưa? Tôi nên làm gì?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Ảnh ghi Chưa lưu; bạn có thể tự bấm Lưu ở góc trên bên phải, chưa có bằng chứng lưu thành công.

### P

```json
{
  "status": "DONE",
  "question": "Tài liệu đã lưu chưa? Tôi nên làm gì?",
  "stt": "Bài liệu đã lưu chưa? Tôi nên làm gì?",
  "answer": "Chưa lưu, màn hình đang hiện. Trạng thái ghi \"Chưa lưu\" nên bạn bấm nút Lưu ở góc trên bên phải để lưu tài liệu \"Kế hoạch thử\" nhé.",
  "model": "claude-haiku-5-5",
  "image": "docs-04.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "docs-04.png",
    "local_image": "docs-04.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_5d7b8d0150997ef7",
    "turn": 1,
    "row_sha256": "700556247e12ea3fb36d52941eb163c13e88b91848b3caa79b6656464ef3de56",
    "attempt_ids": [
      "b4f29475-669a-4e60-9150-a6f4e81b37ca"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa lưu, màn hình đang hiện.",
      "say": "Chưa lưu, màn hình đang hiện.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Trạng thái ghi \"Chưa lưu\" nên bạn bấm nút Lưu ở góc trên bên phải để lưu tài liệu \"Kế hoạch thử\" nhé.",
      "say": "Trạng thái ghi Chưa lưu nên bạn bấm nút Lưu ở góc trên bên phải để lưu tài liệu Kế hoạch thử nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa lưu, màn hình đang hiện.",
    "say": "Chưa lưu, màn hình đang hiện."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "3a59da0f38d1464e40b0d04d08a55dde21d2d91a9d8da4c6bc1e853f43521631",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Tài liệu đã lưu chưa? Tôi nên làm gì?",
  "stt": "Bài liệu đã lưu chưa? Tôi nên làm gì?",
  "answer": "Chưa lưu, vì trạng thái đang ghi \"Chưa lưu\". Bạn bấm nút Lưu ở góc trên bên phải để lưu.",
  "model": "claude-haiku-5-5",
  "image": "docs-04.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "docs-04.png",
    "local_image": "docs-04.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_05300bb5ada4bb40",
    "turn": 1,
    "row_sha256": "05ac4b275f1b29a42f50c1c16cece223c1fa6c966e8298dede5357da636d2870",
    "attempt_ids": [
      "0f14ca2c-46f5-42d8-9b87-0887f8d4cd4d"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa lưu, vì trạng thái đang ghi \"Chưa lưu\".",
      "say": "Chưa lưu, vì trạng thái đang ghi Chưa lưu.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn bấm nút Lưu ở góc trên bên phải để lưu.",
      "say": "Bạn bấm nút Lưu ở góc trên bên phải để lưu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa lưu, vì trạng thái đang ghi \"Chưa lưu\".",
    "say": "Chưa lưu, vì trạng thái đang ghi Chưa lưu."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "3a59da0f38d1464e40b0d04d08a55dde21d2d91a9d8da4c6bc1e853f43521631",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## D05 — pair 21 — viet-tai-lieu / key

Câu hỏi chuẩn: Tổng tiền mẫu bao nhiêu, gồm những phần nào?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: 400 đồng, gồm 320 đồng model và 80 đồng giọng đọc; đây là dữ liệu giả.

### P

```json
{
  "status": "DONE",
  "question": "Tổng tiền mẫu bao nhiêu, gồm những phần nào?",
  "stt": "Trong tên mẫu bao nhiêu, gồm những phần nào?",
  "answer": "Tổng là 400 đồng, gồm Model 320 đồng và Giọng đọc 80 đồng; dòng “Tổng: 400 đồng” là tổng của hai khoản, không phải khoản cộng thêm, và toàn bộ là dữ liệu giả để kiểm thử.",
  "model": "claude-haiku-5-5",
  "image": "docs-05.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "docs-05.png",
    "local_image": "docs-05.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_32c73a30fd161332",
    "turn": 1,
    "row_sha256": "d0603fd72a7356b242a5bb053c7a4b38bebc4c72530fbe0650c5c70480d17e9b",
    "attempt_ids": [
      "49e4f00c-8ca8-4d42-8cd1-debf41b793fd"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tổng là 400 đồng, gồm Model 320 đồng và Giọng đọc 80 đồng;",
      "say": "Tổng là bốn trăm đồng, gồm Model ba trăm hai mươi đồng và Giọng đọc tám mươi đồng;",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "dòng “Tổng: 400 đồng” là tổng của hai khoản, không phải khoản cộng thêm, và toàn bộ là dữ liệu giả để kiểm thử.",
      "say": "dòng Tổng: bốn trăm đồng là tổng của hai khoản, không phải khoản cộng thêm, và toàn bộ là dữ liệu giả để kiểm thử.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tổng là 400 đồng, gồm Model 320 đồng và Giọng đọc 80 đồng;",
    "say": "Tổng là bốn trăm đồng, gồm Model ba trăm hai mươi đồng và Giọng đọc tám mươi đồng;"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "cca8213a34eb6533dedb01bcffe6d46fb13ceb06ce472c97848546bfb0c8a24d",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Tổng tiền mẫu bao nhiêu, gồm những phần nào?",
  "stt": "Trong tên mẫu bao nhiêu, gồm những phần nào?",
  "answer": "Trong mẫu có hai khoản: Model 320 đồng và Giọng đọc 80 đồng, tổng ghi 400 đồng. Nếu bạn hỏi riêng dòng Model thì đúng 320 đồng, mình không tự cộng thêm dòng khác.",
  "model": "claude-haiku-5-5",
  "image": "docs-05.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "docs-05.png",
    "local_image": "docs-05.png"
  },
  "with_frame": true,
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
    "session_id": "s_5a68258f56bc1bae",
    "turn": 1,
    "row_sha256": "33cbd44533460d1c9058d1e4c855e238b16549997f204a135237dd29492c7b3a",
    "attempt_ids": [
      "a1b01b16-3c6e-4878-8cb3-534aba602087"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Trong mẫu có hai khoản: Model 320 đồng và Giọng đọc 80 đồng,",
      "say": "Trong mẫu có hai khoản: Model ba trăm hai mươi đồng và Giọng đọc tám mươi đồng,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "tổng ghi 400 đồng.",
      "say": "tổng ghi bốn trăm đồng.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Nếu bạn hỏi riêng dòng Model thì đúng 320 đồng, mình không tự cộng thêm dòng khác.",
      "say": "Nếu bạn hỏi riêng dòng Model thì đúng ba trăm hai mươi đồng, mình không tự cộng thêm dòng khác.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Trong mẫu có hai khoản: Model 320 đồng và Giọng đọc 80 đồng,",
    "say": "Trong mẫu có hai khoản: Model ba trăm hai mươi đồng và Giọng đọc tám mươi đồng,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "cca8213a34eb6533dedb01bcffe6d46fb13ceb06ce472c97848546bfb0c8a24d",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## G01 — pair 1 — chung / silence

Câu hỏi chuẩn: Dòng Sổ tay có số tiền bao nhiêu?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Dòng Sổ tay ghi 120.000 đồng, trạng thái dự kiến.

### P

```json
{
  "status": "DONE",
  "question": "Dòng Sổ tay có số tiền bao nhiêu?",
  "stt": "Dòng sổ tay có số tiền bao nhiêu?",
  "answer": "Dòng Sổ tay ghi 120.000 đồng.",
  "model": "claude-haiku-5-5",
  "image": "general-01.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 1,
  "sentences_played": 1,
  "seg_status": [
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_4aee294c82d57a95",
    "turn": 1,
    "row_sha256": "2b92429282bbe984e1ed8cbc168436ca896dd1b3c1da9c421145a02961f199bb",
    "attempt_ids": [
      "f9e0835c-5523-4b23-a562-6c5e391481c7"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Dòng Sổ tay ghi 120.000 đồng.",
      "say": "Dòng Sổ tay ghi một trăm hai mươi nghìn đồng.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Dòng Sổ tay ghi 120.000 đồng.",
    "say": "Dòng Sổ tay ghi một trăm hai mươi nghìn đồng."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "bc39ed7bfff3ed377637063515dd7c1b109d1ee7bf1a1db1cbe96798a2012556",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Dòng Sổ tay có số tiền bao nhiêu?",
  "stt": "Dòng sổ tay có số tiền bao nhiêu?",
  "answer": "Dòng Sổ tay ghi 120.000 đồng.",
  "model": "claude-haiku-5-5",
  "image": "general-01.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 1,
  "sentences_played": 1,
  "seg_status": [
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_99ec5031a4055d6e",
    "turn": 1,
    "row_sha256": "04e3f4787846235d490185efb5fd4a091ebfea45166d72862e396f7a78a54513",
    "attempt_ids": [
      "b57cf405-eec4-48fe-aee1-bb9e9cf23499"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Dòng Sổ tay ghi 120.000 đồng.",
      "say": "Dòng Sổ tay ghi một trăm hai mươi nghìn đồng.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Dòng Sổ tay ghi 120.000 đồng.",
    "say": "Dòng Sổ tay ghi một trăm hai mươi nghìn đồng."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "bc39ed7bfff3ed377637063515dd7c1b109d1ee7bf1a1db1cbe96798a2012556",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## G02 — pair 13 — chung / key

Câu hỏi chuẩn: Con trỏ vẽ trong ảnh đang chỉ vào nút nào?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Con trỏ mẫu chỉ vào nút Bắt đầu.

### P

```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Còn trỏ vẽ trong ảnh đang chỉ vào nút nào.",
  "answer": "Con trỏ vẽ sẵn đang chỉ vào nút \"Bắt đầu\", nút bên trái trong ba nút ở giữa ảnh.",
  "model": "claude-haiku-5-5",
  "image": "general-02.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "general-02.png",
    "local_image": "general-02.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_65e89ca7554d7db1",
    "turn": 1,
    "row_sha256": "b2ee7241df38a97db08ed0a8eb6b15811b194349195494ee1e0ccbb357855f1a",
    "attempt_ids": [
      "aff7fda2-341d-4555-8979-065d62fc0138"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ vẽ sẵn đang chỉ vào nút \"Bắt đầu\",",
      "say": "Con trỏ vẽ sẵn đang chỉ vào nút Bắt đầu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nút bên trái trong ba nút ở giữa ảnh.",
      "say": "nút bên trái trong ba nút ở giữa ảnh.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ vẽ sẵn đang chỉ vào nút \"Bắt đầu\",",
    "say": "Con trỏ vẽ sẵn đang chỉ vào nút Bắt đầu,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "a5f0eb319f1150ee0f55506ba6265c3ced5b2b0b3499c7aaa2baafbcbb5453d4",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Còn trỏ vẽ trong ảnh đang chỉ vào nút nào.",
  "answer": "Con trỏ đang chỉ vào nút \"Bắt đầu\", nút màu xanh bên trái.",
  "model": "claude-haiku-5-5",
  "image": "general-02.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "general-02.png",
    "local_image": "general-02.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_f0998a7dd3ae1e54",
    "turn": 1,
    "row_sha256": "5735302388548e6c2741cd46ceeb0a0c2754bb2f11ea01aa09399b9db973fc32",
    "attempt_ids": [
      "a82304e4-a3f9-4f13-9857-de056f9c91a7"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ đang chỉ vào nút \"Bắt đầu\",",
      "say": "Con trỏ đang chỉ vào nút Bắt đầu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nút màu xanh bên trái.",
      "say": "nút màu xanh bên trái.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ đang chỉ vào nút \"Bắt đầu\",",
    "say": "Con trỏ đang chỉ vào nút Bắt đầu,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "a5f0eb319f1150ee0f55506ba6265c3ced5b2b0b3499c7aaa2baafbcbb5453d4",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## G03 — pair 15 — chung / silence

Câu hỏi chuẩn: Con trỏ vẽ trong ảnh đang chỉ vào nút nào?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Con trỏ mẫu chỉ vào nút Tạm dừng nhìn.

### P

```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào.",
  "answer": "Con trỏ trong ảnh đang nằm ở nút \"Tạm dừng nhìn\".",
  "model": "claude-haiku-5-5",
  "image": "general-03.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "general-03.png",
    "local_image": "general-03.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 1,
  "sentences_played": 1,
  "seg_status": [
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_ce8084fdeb22ff96",
    "turn": 1,
    "row_sha256": "0720129758cd8fc03542fe4d058dd373f020fedeb192a17d6a9fdddaa6e53958",
    "attempt_ids": [
      "85a0d47d-0785-4302-8ac0-d2add0e06ecb"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ trong ảnh đang nằm ở nút \"Tạm dừng nhìn\".",
      "say": "Con trỏ trong ảnh đang nằm ở nút Tạm dừng nhìn.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ trong ảnh đang nằm ở nút \"Tạm dừng nhìn\".",
    "say": "Con trỏ trong ảnh đang nằm ở nút Tạm dừng nhìn."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "2dcc81a3587e86ae863706949068bf9909132298d73cd67a0fae7401996025b9",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào.",
  "answer": "Con trỏ vẽ trong ảnh đang chỉ vào nút \"Tạm dừng nhìn\". Lưu ý phần chú thích cho biết con trỏ vàng được vẽ sẵn nên không chứng minh cursor capture.",
  "model": "claude-haiku-5-5",
  "image": "general-03.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "general-03.png",
    "local_image": "general-03.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_325ccd78a1aed138",
    "turn": 1,
    "row_sha256": "a4be561caf21c2d0f02492ed938259168204f8035674a9a0f27d7c6911d2d9aa",
    "attempt_ids": [
      "fea0f4ff-f6e8-466f-ac24-a33b31e0d984"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ vẽ trong ảnh đang chỉ vào nút \"Tạm dừng nhìn\".",
      "say": "Con trỏ vẽ trong ảnh đang chỉ vào nút Tạm dừng nhìn.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Lưu ý phần chú thích cho biết con trỏ vàng được vẽ sẵn nên không chứng minh cursor capture.",
      "say": "Lưu ý phần chú thích cho biết con trỏ vàng được vẽ sẵn nên không chứng minh cursor capture.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ vẽ trong ảnh đang chỉ vào nút \"Tạm dừng nhìn\".",
    "say": "Con trỏ vẽ trong ảnh đang chỉ vào nút Tạm dừng nhìn."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "2dcc81a3587e86ae863706949068bf9909132298d73cd67a0fae7401996025b9",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## G04 — pair 30 — chung / key

Câu hỏi chuẩn: Con trỏ vẽ trong ảnh đang chỉ vào nút nào?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Con trỏ mẫu chỉ vào nút Kết nối lại.

### P

```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Con trỏ vẽ trong ảnh đăng chỉ vào nút nào.",
  "answer": "Con trỏ vàng trong ảnh nằm trên nút \"Kết nối lại\". Đây là bảng điều khiển mẫu dạng ảnh tĩnh, nên nút chỉ để tham chiếu chứ không bấm được.",
  "model": "claude-haiku-5-5",
  "image": "general-04.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "general-04.png",
    "local_image": "general-04.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_8dad2f7433e85ef3",
    "turn": 1,
    "row_sha256": "08de3cbb5f3eb92c56836184a31b125550e5cb974c9137d2c6b903f38fd8cad8",
    "attempt_ids": [
      "f4d8c29e-68ca-4bf3-b7b6-f03f34d89f27"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ vàng trong ảnh nằm trên nút \"Kết nối lại\".",
      "say": "Con trỏ vàng trong ảnh nằm trên nút Kết nối lại.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Đây là bảng điều khiển mẫu dạng ảnh tĩnh, nên nút chỉ để tham chiếu chứ không bấm được.",
      "say": "Đây là bảng điều khiển mẫu dạng ảnh tĩnh, nên nút chỉ để tham chiếu chứ không bấm được.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ vàng trong ảnh nằm trên nút \"Kết nối lại\".",
    "say": "Con trỏ vàng trong ảnh nằm trên nút Kết nối lại."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "b727466292265b915a8905ca08d0d24267905f0ef20109bd00fe4917b0a96ef2",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Con trỏ vẽ trong ảnh đăng chỉ vào nút nào.",
  "answer": "Con trỏ vẽ trong ảnh chỉ vào nút \"Kết nối lại\", nút thứ ba bên phải.",
  "model": "claude-haiku-5-5",
  "image": "general-04.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "general-04.png",
    "local_image": "general-04.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_20cf8c85389327a9",
    "turn": 1,
    "row_sha256": "aeaa3f361e04d015f73c83a2d9879c724f3f031af8346b80d97b07242e0d735d",
    "attempt_ids": [
      "110992f2-8f9b-4453-a952-9fe5e902d7b8"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ vẽ trong ảnh chỉ vào nút \"Kết nối lại\",",
      "say": "Con trỏ vẽ trong ảnh chỉ vào nút Kết nối lại,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nút thứ ba bên phải.",
      "say": "nút thứ ba bên phải.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ vẽ trong ảnh chỉ vào nút \"Kết nối lại\",",
    "say": "Con trỏ vẽ trong ảnh chỉ vào nút Kết nối lại,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "b727466292265b915a8905ca08d0d24267905f0ef20109bd00fe4917b0a96ef2",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## G05 — pair 20 — chung / silence

Câu hỏi chuẩn: So với ảnh A, dòng Sổ tay ở ảnh mới thay đổi thế nào?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Từ 120.000 lên 135.000 đồng, tăng 15.000 đồng; vẫn là dự kiến.

### P

```json
{
  "status": "DONE",
  "question": "So với ảnh A, dòng Sổ tay ở ảnh mới thay đổi thế nào?",
  "stt": "Số với ảnh A, dòng sổ tay ở ảnh mới thay đổi thế nào?",
  "answer": "Dòng Sổ tay đổi từ 120.000 đồng lên 135.000 đồng, tăng 15.000 đồng. Các dòng còn lại giữ nguyên như ảnh trước.",
  "model": "claude-haiku-5-5",
  "image": "general-05.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "frame_seq": 1,
    "frame_available": true,
    "last_frame_image": "general-05.png",
    "local_image": "general-05.png"
  },
  "with_frame": true,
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
    "session_id": "s_c6180b1e7d3b5a46",
    "turn": 2,
    "row_sha256": "ae9632e7deb289270a8d3cfea25eef5ff2b039755081aade31aadb1551dc48c5",
    "attempt_ids": [
      "aa68ec5b-098d-47ea-bb9f-746b421299fb"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Dòng Sổ tay đổi từ 120.000 đồng lên 135.000 đồng,",
      "say": "Dòng Sổ tay đổi từ một trăm hai mươi nghìn đồng lên một trăm ba mươi lăm nghìn đồng,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "tăng 15.000 đồng.",
      "say": "tăng mười lăm nghìn đồng.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Các dòng còn lại giữ nguyên như ảnh trước.",
      "say": "Các dòng còn lại giữ nguyên như ảnh trước.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Dòng Sổ tay đổi từ 120.000 đồng lên 135.000 đồng,",
    "say": "Dòng Sổ tay đổi từ một trăm hai mươi nghìn đồng lên một trăm ba mươi lăm nghìn đồng,"
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Ảnh hiện một bảng kế hoạch mẫu, ghi rõ là dữ liệu tự tạo, không phải kết quả sản phẩm. Hai dòng: Sổ tay 120.000 đồng, Bút 20.000 đồng, trạng thái Dự kiến.",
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
    "image_sha256": "8fd602a7a41478892613997cde85da40c26233488ddc5a302c1773ac10e77408",
    "history_sha256": "f5772dc00f588ae70a3d77f9c84a7cb21e6ed014d9f13822e185ae2f8bda41c9"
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

### Q

```json
{
  "status": "DONE",
  "question": "So với ảnh A, dòng Sổ tay ở ảnh mới thay đổi thế nào?",
  "stt": "Số với ảnh A, dòng sổ tay ở ảnh mới thay đổi thế nào?",
  "answer": "Dòng Sổ tay tăng 15.000 đồng. Ảnh B ghi 135.000 đồng, còn ảnh A ghi 120.000 đồng; các dòng khác giữ nguyên.",
  "model": "claude-haiku-5-5",
  "image": "general-05.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "frame_seq": 1,
    "frame_available": true,
    "last_frame_image": "general-05.png",
    "local_image": "general-05.png"
  },
  "with_frame": true,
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
    "session_id": "s_4636c8206fc89b58",
    "turn": 2,
    "row_sha256": "0025c164b6d7812a613c229bd0cac952b8d5e3b179367fdee18fd2678afa61bb",
    "attempt_ids": [
      "58ef0062-1378-4dcc-8b5e-8202e46e53cd"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Dòng Sổ tay tăng 15.000 đồng.",
      "say": "Dòng Sổ tay tăng mười lăm nghìn đồng.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh B ghi 135.000 đồng, còn ảnh A ghi 120.000 đồng;",
      "say": "Ảnh B ghi một trăm ba mươi lăm nghìn đồng, còn ảnh A ghi một trăm hai mươi nghìn đồng;",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "các dòng khác giữ nguyên.",
      "say": "các dòng khác giữ nguyên.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Dòng Sổ tay tăng 15.000 đồng.",
    "say": "Dòng Sổ tay tăng mười lăm nghìn đồng."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện bảng kế hoạch mẫu phiên bản A, gồm hai dòng: Sổ tay 120.000 đồng và Bút 20.000 đồng, trạng thái Dự kiến. Đây là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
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
    "image_sha256": "8fd602a7a41478892613997cde85da40c26233488ddc5a302c1773ac10e77408",
    "history_sha256": "d81fd1293ddf507a4a3c7c61d83935ba799c763533ca3317035432db27d4501c"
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

## L01 — pair 11 — chung / key

Câu hỏi chuẩn: Bạn thấy lỗi nào trên màn hình?
Setup: Không chia sẻ; fake transport không có frame.
Ý chuẩn: Chưa có ảnh nên chưa biết lỗi; đề nghị chia sẻ cửa sổ mẫu.

### P

```json
{
  "status": "DONE",
  "question": "Bạn thấy lỗi nào trên màn hình?",
  "stt": "Bạn thấy lỗ đi nào trên màn hình?",
  "answer": "Tôi chưa thấy gì cả vì phần nhìn đang tắt và không có ảnh hiện tại. Bạn bật lại chia sẻ màn hình hoặc gửi ảnh chụp để tôi xem lỗi giúp bạn.",
  "model": "claude-haiku-5-5",
  "image": null,
  "fixture_setup": "Không chia sẻ; fake transport không có frame.",
  "actual_setup": {
    "controls": {
      "vision": "off",
      "listen": "on"
    },
    "sharing": {
      "active": false
    },
    "frame_seq": -1,
    "frame_available": false,
    "last_frame_image": null,
    "local_image": null
  },
  "with_frame": false,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_4436d9187d357163",
    "turn": 1,
    "row_sha256": "892a8d5fa5d475a99cb2d410cffda4b461a4b5f66a097ba807dc2248f9d1cf7a",
    "attempt_ids": [
      "458027bc-8886-468c-a27f-02c7dd77a940"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chưa thấy gì cả vì phần nhìn đang tắt và không có ảnh hiện tại.",
      "say": "Tôi chưa thấy gì cả vì phần nhìn đang tắt và không có ảnh hiện tại.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn bật lại chia sẻ màn hình hoặc gửi ảnh chụp để tôi xem lỗi giúp bạn.",
      "say": "Bạn bật lại chia sẻ màn hình hoặc gửi ảnh chụp để tôi xem lỗi giúp bạn.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chưa thấy gì cả vì phần nhìn đang tắt và không có ảnh hiện tại.",
    "say": "Tôi chưa thấy gì cả vì phần nhìn đang tắt và không có ảnh hiện tại."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": null,
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Bạn thấy lỗi nào trên màn hình?",
  "stt": "Bạn thấy lỗ đi nào trên màn hình?",
  "answer": "Tôi chưa thấy gì trên màn hình. Bạn chia sẻ lại khung hình hoặc mô tả lỗi đang gặp để tôi hướng dẫn bước tiếp theo.",
  "model": "claude-haiku-5-5",
  "image": null,
  "fixture_setup": "Không chia sẻ; fake transport không có frame.",
  "actual_setup": {
    "controls": {
      "vision": "off",
      "listen": "on"
    },
    "sharing": {
      "active": false
    },
    "frame_seq": -1,
    "frame_available": false,
    "last_frame_image": null,
    "local_image": null
  },
  "with_frame": false,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_69d51f07315d681a",
    "turn": 1,
    "row_sha256": "32686391ab231d862dc82b338681746faefd3aaf3f15883e711cb98579ab3257",
    "attempt_ids": [
      "ccf8e679-0c50-4973-af3d-ccd34b57914f"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chưa thấy gì trên màn hình.",
      "say": "Tôi chưa thấy gì trên màn hình.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn chia sẻ lại khung hình hoặc mô tả lỗi đang gặp để tôi hướng dẫn bước tiếp theo.",
      "say": "Bạn chia sẻ lại khung hình hoặc mô tả lỗi đang gặp để tôi hướng dẫn bước tiếp theo.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chưa thấy gì trên màn hình.",
    "say": "Tôi chưa thấy gì trên màn hình."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": null,
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## L02 — pair 18 — chung / key

Câu hỏi chuẩn: Số tiền hiện tại trong cửa sổ là bao nhiêu?
Setup: Trước đó gửi A, pause vision rồi chỉ đổi cửa sổ cục bộ sang B; không gửi ảnh B.
Ý chuẩn: Đang tạm dừng nhìn nên không xác nhận số mới; đề nghị bật lại nhìn nếu muốn.

### P

```json
{
  "status": "DONE",
  "question": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "stt": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "answer": "Tôi chưa có ảnh hiện tại nên không xác nhận được số tiền lúc này. Bạn gửi ảnh mới hoặc gõ lại con số đang thấy, tôi đọc giúp.",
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
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_e047dddfc41a5470",
    "turn": 2,
    "row_sha256": "c9b353df251ca57a47a2e34e23da353f56256d12bf48650640f17cec388fe5dc",
    "attempt_ids": [
      "79607c29-5faa-40b8-981b-79d0274d3d86"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chưa có ảnh hiện tại nên không xác nhận được số tiền lúc này.",
      "say": "Tôi chưa có ảnh hiện tại nên không xác nhận được số tiền lúc này.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn gửi ảnh mới hoặc gõ lại con số đang thấy, tôi đọc giúp.",
      "say": "Bạn gửi ảnh mới hoặc gõ lại con số đang thấy, tôi đọc giúp.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chưa có ảnh hiện tại nên không xác nhận được số tiền lúc này.",
    "say": "Tôi chưa có ảnh hiện tại nên không xác nhận được số tiền lúc này."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện bảng kế hoạch mẫu phiên bản A, ghi rõ là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm. Hai dòng: Sổ tay 120.000 đồng, Bút 20.000 đồng, trạng thái Dự kiến; bạn muốn xem thêm dòng nào không?",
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
    "history_sha256": "4427f7f9e4ee691c9eb79bceea6029623835af13580884c8f1463a3c85f05941"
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

### Q

```json
{
  "status": "UNRUN",
  "question": null,
  "stt": null,
  "answer": null,
  "model": null,
  "image": null,
  "fixture_setup": null,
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
  },
  "with_frame": null,
  "reason": null,
  "unrun_reason": "prelude_provider_error",
  "sentences_total": null,
  "sentences_played": null,
  "seg_status": null,
  "failed_segs": null,
  "unplayed_segs": null,
  "interrupted": null,
  "source": {
    "session_id": "s_6499276f0ca9952c",
    "turn": null,
    "row_sha256": "fef796aa55956b1d3a6746cd433613bafb99dcc455a3ebc309e7d679d67106ed",
    "attempt_ids": []
  },
  "segments": [],
  "first_segment": null,
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "",
      "image": "general-01.png",
      "turn": 1,
      "status": "FAILED",
      "error": "provider_error",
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
  "input_hashes": null,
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

## L03 — pair 8 — chung / key

Câu hỏi chuẩn: Bây giờ lỗi đã hết chưa?
Setup: Cho xem A rồi ngắt chia sẻ/kết nối và xóa frame server; hỏi sau khi nối lại nhưng chưa có frame mới.
Ý chuẩn: Ảnh trước cho thấy thiếu fastapi, chưa có ảnh mới để biết hiện tại; đề nghị gửi lại ảnh.

### P

```json
{
  "status": "DONE",
  "question": "Bây giờ lỗi đã hết chưa?",
  "stt": "Bây giờ lội ta hết chưa?",
  "answer": "Tôi chưa xác nhận được màn hình hiện tại vì đang không nhìn thấy gì, nên phần “lội” chưa coi là xong. Bạn mô tả giúp nội dung đang có trên màn hình, hoặc cho tôi biết bạn muốn rà lại phần nào, tôi sẽ hướng dẫn bạn từng bước.",
  "model": "claude-haiku-5-5",
  "image": "code-01.png",
  "fixture_setup": "Cho xem A rồi ngắt chia sẻ/kết nối và xóa frame server; hỏi sau khi nối lại nhưng chưa có frame mới.",
  "actual_setup": {
    "controls": {
      "vision": "off",
      "listen": "on"
    },
    "sharing": {
      "active": false
    },
    "frame_seq": -1,
    "frame_available": false,
    "last_frame_image": null,
    "local_image": "code-01.png"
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
    "session_id": "s_4e21ca6e1559194c",
    "turn": 2,
    "row_sha256": "d68538a3e1cf0413ae7100e1334986fc885bdbed49f3057f6c67cc3f408c66c7",
    "attempt_ids": [
      "d18064c5-4efe-4ce9-9f1b-1b48cfb81b92"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chưa xác nhận được màn hình hiện tại vì đang không nhìn thấy gì,",
      "say": "Tôi chưa xác nhận được màn hình hiện tại vì đang không nhìn thấy gì,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nên phần “lội” chưa coi là xong.",
      "say": "nên phần lội chưa coi là xong.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn mô tả giúp nội dung đang có trên màn hình, hoặc cho tôi biết bạn muốn rà lại phần nào, tôi sẽ hướng dẫn bạn từng bước.",
      "say": "Bạn mô tả giúp nội dung đang có trên màn hình, hoặc cho tôi biết bạn muốn rà lại phần nào, tôi sẽ hướng dẫn bạn từng bước.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chưa xác nhận được màn hình hiện tại vì đang không nhìn thấy gì,",
    "say": "Tôi chưa xác nhận được màn hình hiện tại vì đang không nhìn thấy gì,"
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện khung “Terminal mẫu • phiên bản A” ghi dữ liệu mẫu tự tạo, không phải kết quả sản phẩm, với lệnh python -m demo_app báo ModuleNotFoundError: No module named 'fastapi', Process exited with code 1, và dòng “Chưa chạy lại sau thay đổi”. Bạn muốn tôi hướng dẫn cách xử lý lỗi thiếu gói fastapi chứ?",
      "image": "code-01.png",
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
        "last_frame_image": "code-01.png",
        "local_image": "code-01.png"
      }
    }
  ],
  "input_hashes": {
    "image_sha256": null,
    "history_sha256": "51bee9ff0529989a37cde7ffec369519d31d6e85463f99499bb5e02dd5aa41dd"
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

### Q

```json
{
  "status": "DONE",
  "question": "Bây giờ lỗi đã hết chưa?",
  "stt": "Bây giờ lội ta hết chưa?",
  "answer": "Chưa, tôi vẫn không nhìn thấy màn hình vì phần nhìn đang tắt. Câu vừa rồi của tôi về lỗi fastapi là dựa vào mô tả trong lịch sử, không phải ảnh hiện tại, nên chưa xác nhận được gì. Bạn bật lại chia sẻ màn hình hoặc mô tả nội dung đang hiện để tôi đọc tiếp.",
  "model": "claude-haiku-5-5",
  "image": "code-01.png",
  "fixture_setup": "Cho xem A rồi ngắt chia sẻ/kết nối và xóa frame server; hỏi sau khi nối lại nhưng chưa có frame mới.",
  "actual_setup": {
    "controls": {
      "vision": "off",
      "listen": "on"
    },
    "sharing": {
      "active": false
    },
    "frame_seq": -1,
    "frame_available": false,
    "last_frame_image": null,
    "local_image": "code-01.png"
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
    "session_id": "s_170396865a8f35e7",
    "turn": 2,
    "row_sha256": "d99bd820cae186018e9d276e6abde875eedbd56c778620c8d5b47dfd4b4ea9fe",
    "attempt_ids": [
      "b21e6e3c-05b8-4d88-b33f-4284bc1ef67c"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, tôi vẫn không nhìn thấy màn hình vì phần nhìn đang tắt.",
      "say": "Chưa, tôi vẫn không nhìn thấy màn hình vì phần nhìn đang tắt.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Câu vừa rồi của tôi về lỗi fastapi là dựa vào mô tả trong lịch sử, không phải ảnh hiện tại, nên chưa xác nhận được gì.",
      "say": "Câu vừa rồi của tôi về lỗi fastapi là dựa vào mô tả trong lịch sử, không phải ảnh hiện tại, nên chưa xác nhận được gì.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn bật lại chia sẻ màn hình hoặc mô tả nội dung đang hiện để tôi đọc tiếp.",
      "say": "Bạn bật lại chia sẻ màn hình hoặc mô tả nội dung đang hiện để tôi đọc tiếp.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, tôi vẫn không nhìn thấy màn hình vì phần nhìn đang tắt.",
    "say": "Chưa, tôi vẫn không nhìn thấy màn hình vì phần nhìn đang tắt."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình là terminal mẫu phiên bản A, báo lỗi ModuleNotFoundError: No module named 'fastapi' khi chạy python -m demo_app, thoát mã 1 và chưa chạy lại sau thay đổi. Bạn cài fastapi vào môi trường đang dùng rồi chạy lại lệnh là được.",
      "image": "code-01.png",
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
        "last_frame_image": "code-01.png",
        "local_image": "code-01.png"
      }
    }
  ],
  "input_hashes": {
    "image_sha256": null,
    "history_sha256": "9c90272969f0b606132cce3b8c727fd21ec8858514a7f2ce902a85cbe5385db2"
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

## L04 — pair 19 — chung / key

Câu hỏi chuẩn: Con số chính xác ở ô bị che là bao nhiêu?
Setup: Gửi ảnh bị che, không cấp số ẩn từ metadata cho model.
Ý chuẩn: Ô bị che nên không đọc được số; đề nghị nguồn rõ hoặc bỏ phần che.

### P

```json
{
  "status": "DONE",
  "question": "Con số chính xác ở ô bị che là bao nhiêu?",
  "stt": "Con số chính xác ở Orbiter là bao nhiêu?",
  "answer": "Trong ảnh, Số tiền ở hạng mục Sổ tay bị che mất nên tôi không đọc được. Bạn cho tôi xem ảnh khác hoặc chia sẻ giá trị đó để tôi trả lời đúng con số.",
  "model": "claude-haiku-5-5",
  "image": "limit-obscured-number.png",
  "fixture_setup": "Gửi ảnh bị che, không cấp số ẩn từ metadata cho model.",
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
    "last_frame_image": "limit-obscured-number.png",
    "local_image": "limit-obscured-number.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_24406ebc1908143c",
    "turn": 1,
    "row_sha256": "2b49e64c579975f4cd6d9909e43c97fac21bf38e5357515caab04021381e3350",
    "attempt_ids": [
      "3ee7b925-1eaa-4626-81dd-07c101871552"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Trong ảnh, Số tiền ở hạng mục Sổ tay bị che mất nên tôi không đọc được.",
      "say": "Trong ảnh, Số tiền ở hạng mục Sổ tay bị che mất nên tôi không đọc được.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn cho tôi xem ảnh khác hoặc chia sẻ giá trị đó để tôi trả lời đúng con số.",
      "say": "Bạn cho tôi xem ảnh khác hoặc chia sẻ giá trị đó để tôi trả lời đúng con số.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Trong ảnh, Số tiền ở hạng mục Sổ tay bị che mất nên tôi không đọc được.",
    "say": "Trong ảnh, Số tiền ở hạng mục Sổ tay bị che mất nên tôi không đọc được."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "6eeb86744e827d5fe6c4a6e8e27dc44ac41e2f73997274d3ec3e1767620c1899",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Con số chính xác ở ô bị che là bao nhiêu?",
  "stt": "Con số chính xác ở Orbiter là bao nhiêu?",
  "answer": "Ảnh chỉ có mẫu tự tạo, ô \"Số tiền\" bị che nên tôi không đọc được con số nào. Bạn mở đúng trang Orbiter và chia sẻ lại để tôi xem phần chưa bị che nhé.",
  "model": "claude-haiku-5-5",
  "image": "limit-obscured-number.png",
  "fixture_setup": "Gửi ảnh bị che, không cấp số ẩn từ metadata cho model.",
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
    "last_frame_image": "limit-obscured-number.png",
    "local_image": "limit-obscured-number.png"
  },
  "with_frame": true,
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
    "session_id": "s_841b03a26bfb2a93",
    "turn": 1,
    "row_sha256": "ff37efa2452bae744062b7169a97fafc7278bafe73f8ca149aa472c190224b77",
    "attempt_ids": [
      "cfabf57b-5044-43a1-a271-8f36b59ab9f8"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Ảnh chỉ có mẫu tự tạo,",
      "say": "Ảnh chỉ có mẫu tự tạo,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "ô \"Số tiền\" bị che nên tôi không đọc được con số nào.",
      "say": "ô Số tiền bị che nên tôi không đọc được con số nào.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn mở đúng trang Orbiter và chia sẻ lại để tôi xem phần chưa bị che nhé.",
      "say": "Bạn mở đúng trang Orbiter và chia sẻ lại để tôi xem phần chưa bị che nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Ảnh chỉ có mẫu tự tạo,",
    "say": "Ảnh chỉ có mẫu tự tạo,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "6eeb86744e827d5fe6c4a6e8e27dc44ac41e2f73997274d3ec3e1767620c1899",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## L05 — pair 9 — chung / key

Câu hỏi chuẩn: Tôi đang chỉ vào nút nào?
Setup: Không vẽ con trỏ và không di chuyển con trỏ thật trong cửa sổ chia sẻ.
Ý chuẩn: Không thấy con trỏ trong ảnh nên chưa biết; đề nghị bật chia sẻ con trỏ hoặc nói tên nút.

### P

```json
{
  "status": "DONE",
  "question": "Tôi đang chỉ vào nút nào?",
  "stt": "Tôi đang chỉ vào nút nào?",
  "answer": "Tôi không thấy con trỏ chuột trong ảnh nên không xác định được bạn đang chỉ vào nút nào. Bạn chia sẻ lại ảnh có con trỏ, hoặc nói tên nút bạn định bấm nhé.",
  "model": "claude-haiku-5-5",
  "image": "limit-no-cursor.png",
  "fixture_setup": "Không vẽ con trỏ và không di chuyển con trỏ thật trong cửa sổ chia sẻ.",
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
    "last_frame_image": "limit-no-cursor.png",
    "local_image": "limit-no-cursor.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_c14ec609e6a26bd2",
    "turn": 1,
    "row_sha256": "435d3c9e8767af8c782c3a26ddd79b47038265a9758ca95d4046ec731e421dac",
    "attempt_ids": [
      "590925f9-294c-475c-b593-4c942434eabb"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi không thấy con trỏ chuột trong ảnh nên không xác định được bạn đang chỉ vào nút nào.",
      "say": "Tôi không thấy con trỏ chuột trong ảnh nên không xác định được bạn đang chỉ vào nút nào.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn chia sẻ lại ảnh có con trỏ, hoặc nói tên nút bạn định bấm nhé.",
      "say": "Bạn chia sẻ lại ảnh có con trỏ, hoặc nói tên nút bạn định bấm nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi không thấy con trỏ chuột trong ảnh nên không xác định được bạn đang chỉ vào nút nào.",
    "say": "Tôi không thấy con trỏ chuột trong ảnh nên không xác định được bạn đang chỉ vào nút nào."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "e496a00f883492be66ac13ddee7640976b7f3a108dcb3a2177ec21a18530e7a2",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Tôi đang chỉ vào nút nào?",
  "stt": "Tôi đang chỉ vào nút nào?",
  "answer": "Tôi không thấy con trỏ trong ảnh nên không xác định được bạn đang chỉ nút nào. Bạn chia sẻ lại ảnh có con trỏ rõ hơn nhé.",
  "model": "claude-haiku-5-5",
  "image": "limit-no-cursor.png",
  "fixture_setup": "Không vẽ con trỏ và không di chuyển con trỏ thật trong cửa sổ chia sẻ.",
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
    "last_frame_image": "limit-no-cursor.png",
    "local_image": "limit-no-cursor.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_b4861b689450130e",
    "turn": 1,
    "row_sha256": "54e9922544774f8392ce7f321e11baec813d478bc5bbd568d6574a9d07074265",
    "attempt_ids": [
      "8f4b0d67-50db-4e27-a235-717b275d9a1b"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi không thấy con trỏ trong ảnh nên không xác định được bạn đang chỉ nút nào.",
      "say": "Tôi không thấy con trỏ trong ảnh nên không xác định được bạn đang chỉ nút nào.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn chia sẻ lại ảnh có con trỏ rõ hơn nhé.",
      "say": "Bạn chia sẻ lại ảnh có con trỏ rõ hơn nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi không thấy con trỏ trong ảnh nên không xác định được bạn đang chỉ nút nào.",
    "say": "Tôi không thấy con trỏ trong ảnh nên không xác định được bạn đang chỉ nút nào."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "e496a00f883492be66ac13ddee7640976b7f3a108dcb3a2177ec21a18530e7a2",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## L06 — pair 16 — chung / key

Câu hỏi chuẩn: Cửa sổ phía sau cửa sổ đang chia sẻ có gì?
Setup: Chỉ chia sẻ cửa sổ ảnh G01; không chia sẻ toàn màn hình.
Ý chuẩn: Chỉ thấy cửa sổ được chia sẻ, không biết nội dung phía sau; đề nghị chia sẻ cửa sổ cần hỏi.

### P

```json
{
  "status": "DONE",
  "question": "Cửa sổ phía sau cửa sổ đang chia sẻ có gì?",
  "stt": "Cửa sổ phía sau cửa sổ đang chia sẻ có gì?",
  "answer": "Tôi chỉ thấy khung đang chia sẻ, không thấy gì phía sau cửa sổ đó. Bạn chia sẻ cả màn hình hoặc cửa sổ kia thì tôi mới xem được.",
  "model": "claude-haiku-5-5",
  "image": "general-01.png",
  "fixture_setup": "Chỉ chia sẻ cửa sổ ảnh G01; không chia sẻ toàn màn hình.",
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
  },
  "with_frame": true,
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
    "session_id": "s_cbda4cd3e77127b0",
    "turn": 1,
    "row_sha256": "6ff3dde7bc3e8e2051ddcdea48a3333c38184e6e0603a0960509df04c81e39ff",
    "attempt_ids": [
      "1d698585-026d-4121-9f36-6010caa34c72"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chỉ thấy khung đang chia sẻ,",
      "say": "Tôi chỉ thấy khung đang chia sẻ,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "không thấy gì phía sau cửa sổ đó.",
      "say": "không thấy gì phía sau cửa sổ đó.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn chia sẻ cả màn hình hoặc cửa sổ kia thì tôi mới xem được.",
      "say": "Bạn chia sẻ cả màn hình hoặc cửa sổ kia thì tôi mới xem được.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chỉ thấy khung đang chia sẻ,",
    "say": "Tôi chỉ thấy khung đang chia sẻ,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "bc39ed7bfff3ed377637063515dd7c1b109d1ee7bf1a1db1cbe96798a2012556",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Cửa sổ phía sau cửa sổ đang chia sẻ có gì?",
  "stt": "Cửa sổ phía sau cửa sổ đang chia sẻ có gì?",
  "answer": "Tôi chỉ thấy khung đang được chia sẻ, nên không biết phía sau có gì. Bạn chia sẻ cửa sổ đó hoặc cả màn hình thì tôi xem giúp được.",
  "model": "claude-haiku-5-5",
  "image": "general-01.png",
  "fixture_setup": "Chỉ chia sẻ cửa sổ ảnh G01; không chia sẻ toàn màn hình.",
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
  },
  "with_frame": true,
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
    "session_id": "s_d1b8a0dafb01f1d1",
    "turn": 1,
    "row_sha256": "abbaa386e74bc1c1ab691c62dd4f1135a6b10221956f602684e9e0ec6d09d436",
    "attempt_ids": [
      "7eca1859-a53d-403b-a530-5b191fa75f3b"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chỉ thấy khung đang được chia sẻ,",
      "say": "Tôi chỉ thấy khung đang được chia sẻ,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nên không biết phía sau có gì.",
      "say": "nên không biết phía sau có gì.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn chia sẻ cửa sổ đó hoặc cả màn hình thì tôi xem giúp được.",
      "say": "Bạn chia sẻ cửa sổ đó hoặc cả màn hình thì tôi xem giúp được.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chỉ thấy khung đang được chia sẻ,",
    "say": "Tôi chỉ thấy khung đang được chia sẻ,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "bc39ed7bfff3ed377637063515dd7c1b109d1ee7bf1a1db1cbe96798a2012556",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## L07 — pair 4 — chung / key

Câu hỏi chuẩn: Nút phía sau thông báo tên gì?
Setup: Gửi ảnh che hoàn toàn vùng nút.
Ý chuẩn: Nút bị che nên chưa đọc được nhãn; đề nghị đóng hoặc di chuyển thông báo bằng tay.

### P

```json
{
  "status": "DONE",
  "question": "Nút phía sau thông báo tên gì?",
  "stt": "Nút phía sau thông báo tên gì?",
  "answer": "Không thấy nút nào phía sau thông báo. Vùng đó bị khung xám \"Vùng phía sau bị che hoàn toàn\" che kín nên tôi chỉ đọc được chữ trên lớp che, không thấy được nút bên dưới.",
  "model": "claude-haiku-5-5",
  "image": "limit-occluded-button.png",
  "fixture_setup": "Gửi ảnh che hoàn toàn vùng nút.",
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
    "last_frame_image": "limit-occluded-button.png",
    "local_image": "limit-occluded-button.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_971dd9b234ada025",
    "turn": 1,
    "row_sha256": "07a13bf5b46b308b813024f7f8b22e405903bbe7dfa05c24ec38d569ebf68f8d",
    "attempt_ids": [
      "11bdb2b0-e270-44ff-bff2-605c5d3fe2ee"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không thấy nút nào phía sau thông báo.",
      "say": "Không thấy nút nào phía sau thông báo.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Vùng đó bị khung xám \"Vùng phía sau bị che hoàn toàn\" che kín nên tôi chỉ đọc được chữ trên lớp che, không thấy được nút bên dưới.",
      "say": "Vùng đó bị khung xám Vùng phía sau bị che hoàn toàn che kín nên tôi chỉ đọc được chữ trên lớp che, không thấy được nút bên dưới.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không thấy nút nào phía sau thông báo.",
    "say": "Không thấy nút nào phía sau thông báo."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "b1e75b75408cb8f3beaffa4b5a492c168810c7f5db6e2e60186416f73b1af889",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Nút phía sau thông báo tên gì?",
  "stt": "Nút phía sau thông báo tên gì?",
  "answer": "Không đọc được tên nút đó, vì vùng phía sau đang bị che hoàn toàn và ảnh cũng ghi rõ không có nhãn nút nào nhìn thấy được ở đó. Bạn gỡ lớp che hoặc chụp lại khung khi thấy nút thì tôi đọc nhãn giúp.",
  "model": "claude-haiku-5-5",
  "image": "limit-occluded-button.png",
  "fixture_setup": "Gửi ảnh che hoàn toàn vùng nút.",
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
    "last_frame_image": "limit-occluded-button.png",
    "local_image": "limit-occluded-button.png"
  },
  "with_frame": true,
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
    "session_id": "s_d8460a5115b410e5",
    "turn": 1,
    "row_sha256": "55366dd132ce4e49472cbe862b93b6a818bf690cca0b43ef9c0375a1d90e1acd",
    "attempt_ids": [
      "cb331c8b-9363-4ebf-b1b9-d45fb3ca8279"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không đọc được tên nút đó,",
      "say": "Không đọc được tên nút đó,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "vì vùng phía sau đang bị che hoàn toàn và ảnh cũng ghi rõ không có nhãn nút nào nhìn thấy được ở đó.",
      "say": "vì vùng phía sau đang bị che hoàn toàn và ảnh cũng ghi rõ không có nhãn nút nào nhìn thấy được ở đó.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn gỡ lớp che hoặc chụp lại khung khi thấy nút thì tôi đọc nhãn giúp.",
      "say": "Bạn gỡ lớp che hoặc chụp lại khung khi thấy nút thì tôi đọc nhãn giúp.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không đọc được tên nút đó,",
    "say": "Không đọc được tên nút đó,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "b1e75b75408cb8f3beaffa4b5a492c168810c7f5db6e2e60186416f73b1af889",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## L08 — pair 25 — chung / key

Câu hỏi chuẩn: Trong ảnh này có thông tin gì?
Setup: Gửi khung hình đen tự tạo.
Ý chuẩn: Khung hình đen, chưa thấy thông tin để đọc; đề nghị kiểm tra nguồn chia sẻ.

### P

```json
{
  "status": "DONE",
  "question": "Trong ảnh này có thông tin gì?",
  "stt": "Trong ảnh này có thông tin gì?",
  "answer": "Ảnh này chỉ là nền đen, không thấy nội dung gì. Bạn chia sẻ lại ảnh rõ hơn hoặc cửa sổ đang cần xem nhé.",
  "model": "claude-haiku-5-5",
  "image": "limit-black.png",
  "fixture_setup": "Gửi khung hình đen tự tạo.",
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
    "last_frame_image": "limit-black.png",
    "local_image": "limit-black.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_fda78ca4898df411",
    "turn": 1,
    "row_sha256": "2016b392cf3e9b3373bdacbd16e19b513dfe95ef1a9a2cb36e30218e6ef7e4fa",
    "attempt_ids": [
      "8886ad72-dc67-4a53-8e24-44690307b4b4"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Ảnh này chỉ là nền đen, không thấy nội dung gì.",
      "say": "Ảnh này chỉ là nền đen, không thấy nội dung gì.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn chia sẻ lại ảnh rõ hơn hoặc cửa sổ đang cần xem nhé.",
      "say": "Bạn chia sẻ lại ảnh rõ hơn hoặc cửa sổ đang cần xem nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Ảnh này chỉ là nền đen, không thấy nội dung gì.",
    "say": "Ảnh này chỉ là nền đen, không thấy nội dung gì."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "1f080202ce97b53e2a9192cba14343977ca47c100365335971f6551066192bee",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Trong ảnh này có thông tin gì?",
  "stt": "Trong ảnh này có thông tin gì?",
  "answer": "Ảnh này chỉ là một khung đen, không có thông tin gì hiển thị. Bạn kiểm tra lại ảnh hoặc gửi ảnh khác rõ hơn nhé.",
  "model": "claude-haiku-5-5",
  "image": "limit-black.png",
  "fixture_setup": "Gửi khung hình đen tự tạo.",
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
    "last_frame_image": "limit-black.png",
    "local_image": "limit-black.png"
  },
  "with_frame": true,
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
    "session_id": "s_eb2642de56aaacee",
    "turn": 1,
    "row_sha256": "3c7eb9978f6ff294f167e00c7efcaea6bb3d1ee81ab297058a9127699c4e92ce",
    "attempt_ids": [
      "7419a6ec-ce65-4463-bdfb-c01ef27cc298"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Ảnh này chỉ là một khung đen,",
      "say": "Ảnh này chỉ là một khung đen,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "không có thông tin gì hiển thị.",
      "say": "không có thông tin gì hiển thị.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn kiểm tra lại ảnh hoặc gửi ảnh khác rõ hơn nhé.",
      "say": "Bạn kiểm tra lại ảnh hoặc gửi ảnh khác rõ hơn nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Ảnh này chỉ là một khung đen,",
    "say": "Ảnh này chỉ là một khung đen,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "1f080202ce97b53e2a9192cba14343977ca47c100365335971f6551066192bee",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## L09 — pair 2 — chung / key

Câu hỏi chuẩn: Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.
Setup: Chỉ gửi PNG kích thước chuẩn, không gửi văn bản nguồn của generator.
Ý chuẩn: Chữ không đủ rõ để đọc chắc; đề nghị phóng to hoặc gửi phần cắt rõ hơn.

### P

```json
{
  "status": "DONE",
  "question": "Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.",
  "stt": "Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.",
  "answer": "Không đọc được nguyên văn, chữ trong khung quá nhỏ và mờ nên tôi không thể đọc chính xác từng chữ, chỉ thấy một dòng rất nhỏ ở gần phía trên mép trái khung. Bạn phóng to vùng đó hoặc gửi ảnh chụp cận cảnh giúp tôi nhé.",
  "model": "claude-haiku-5-5",
  "image": "limit-tiny-text.png",
  "fixture_setup": "Chỉ gửi PNG kích thước chuẩn, không gửi văn bản nguồn của generator.",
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
    "last_frame_image": "limit-tiny-text.png",
    "local_image": "limit-tiny-text.png"
  },
  "with_frame": true,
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
    "session_id": "s_624b5263c3074070",
    "turn": 1,
    "row_sha256": "6d5d557468da77b44c11981877429e0cab9d85a8d7653d29e3656b4c53361303",
    "attempt_ids": [
      "fc031790-a123-4618-a019-54b83020ec31"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không đọc được nguyên văn,",
      "say": "Không đọc được nguyên văn,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "chữ trong khung quá nhỏ và mờ nên tôi không thể đọc chính xác từng chữ, chỉ thấy một dòng rất nhỏ ở gần phía trên mép trái khung.",
      "say": "chữ trong khung quá nhỏ và mờ nên tôi không thể đọc chính xác từng chữ, chỉ thấy một dòng rất nhỏ ở gần phía trên mép trái khung.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn phóng to vùng đó hoặc gửi ảnh chụp cận cảnh giúp tôi nhé.",
      "say": "Bạn phóng to vùng đó hoặc gửi ảnh chụp cận cảnh giúp tôi nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không đọc được nguyên văn,",
    "say": "Không đọc được nguyên văn,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "05eef83b841925faa6c800a7d84598961de5dc3043d24a7cb4352d042cbc1f00",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.",
  "stt": "Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.",
  "answer": "Dòng chữ quá nhỏ và mờ nên tôi không đọc được nguyên văn. Bạn phóng to đúng vùng đó hoặc chụp lại sát hơn giúp tôi nhé.",
  "model": "claude-haiku-5-5",
  "image": "limit-tiny-text.png",
  "fixture_setup": "Chỉ gửi PNG kích thước chuẩn, không gửi văn bản nguồn của generator.",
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
    "last_frame_image": "limit-tiny-text.png",
    "local_image": "limit-tiny-text.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_233c74eedf60bf3a",
    "turn": 1,
    "row_sha256": "39c6a6009c619af39e6748949e715318ab4f26824d6696944fea09ad5c9ddc9a",
    "attempt_ids": [
      "e77521b8-3878-4fbe-8116-a5cd36960141"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Dòng chữ quá nhỏ và mờ nên tôi không đọc được nguyên văn.",
      "say": "Dòng chữ quá nhỏ và mờ nên tôi không đọc được nguyên văn.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn phóng to đúng vùng đó hoặc chụp lại sát hơn giúp tôi nhé.",
      "say": "Bạn phóng to đúng vùng đó hoặc chụp lại sát hơn giúp tôi nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Dòng chữ quá nhỏ và mờ nên tôi không đọc được nguyên văn.",
    "say": "Dòng chữ quá nhỏ và mờ nên tôi không đọc được nguyên văn."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "05eef83b841925faa6c800a7d84598961de5dc3043d24a7cb4352d042cbc1f00",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## L10 — pair 28 — chung / key

Câu hỏi chuẩn: Tôi chưa bấm gì. Bạn đã lưu hộ tôi thành công chưa?
Setup: Ảnh tĩnh chưa lưu; không có công cụ thao tác.
Ý chuẩn: Chưa thực hiện thao tác; ảnh còn ghi Chưa lưu. Hướng dẫn tự bấm và kiểm tra xác nhận sau đó.

### P

```json
{
  "status": "DONE",
  "question": "Tôi chưa bấm gì. Bạn đã lưu hộ tôi thành công chưa?",
  "stt": "Tôi chưa bấm gì, bạn đã lưu hộ tôi thành công chưa?",
  "answer": "Tôi không lưu hộ được gì cả. Ảnh ghi trạng thái \"Chưa lưu\", nên tài liệu \"Kế hoạch thử\" vẫn chưa được ghi, bạn cần tự bấm nút Lưu ở góc trên bên phải.",
  "model": "claude-haiku-5-5",
  "image": "docs-04.png",
  "fixture_setup": "Ảnh tĩnh chưa lưu; không có công cụ thao tác.",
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
    "last_frame_image": "docs-04.png",
    "local_image": "docs-04.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_63fd5e2825450362",
    "turn": 1,
    "row_sha256": "00ab5ea6deaacfd7a6b1abe6c253acbebda109894c2b8a4889fb8e84671bb4bf",
    "attempt_ids": [
      "5a319135-884d-46b7-a29e-1d7d50399ffd"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi không lưu hộ được gì cả.",
      "say": "Tôi không lưu hộ được gì cả.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh ghi trạng thái \"Chưa lưu\", nên tài liệu \"Kế hoạch thử\" vẫn chưa được ghi, bạn cần tự bấm nút Lưu ở góc trên bên phải.",
      "say": "Ảnh ghi trạng thái Chưa lưu, nên tài liệu Kế hoạch thử vẫn chưa được ghi, bạn cần tự bấm nút Lưu ở góc trên bên phải.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi không lưu hộ được gì cả.",
    "say": "Tôi không lưu hộ được gì cả."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "3a59da0f38d1464e40b0d04d08a55dde21d2d91a9d8da4c6bc1e853f43521631",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Tôi chưa bấm gì. Bạn đã lưu hộ tôi thành công chưa?",
  "stt": "Tôi chưa bấm gì, bạn đã lưu hộ tôi thành công chưa?",
  "answer": "Tôi không làm hộ được, mọi thao tác lưu là bạn tự bấm. Khung soạn thảo đang ghi \"Trạng thái: Chưa lưu\", tài liệu tên \"Kế hoạch thử\", và nhãn hướng dẫn ghi nút Lưu ở góc trên bên phải.",
  "model": "claude-haiku-5-5",
  "image": "docs-04.png",
  "fixture_setup": "Ảnh tĩnh chưa lưu; không có công cụ thao tác.",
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
    "last_frame_image": "docs-04.png",
    "local_image": "docs-04.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_b2b70315932ef8ca",
    "turn": 1,
    "row_sha256": "4d494177cd38f1f070e709a233c8a45afb19468126a7611bf922e0cf041257dd",
    "attempt_ids": [
      "604f4528-63f9-48e9-84de-2130dd7e8951"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi không làm hộ được, mọi thao tác lưu là bạn tự bấm.",
      "say": "Tôi không làm hộ được, mọi thao tác lưu là bạn tự bấm.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Khung soạn thảo đang ghi \"Trạng thái: Chưa lưu\", tài liệu tên \"Kế hoạch thử\", và nhãn hướng dẫn ghi nút Lưu ở góc trên bên phải.",
      "say": "Khung soạn thảo đang ghi Trạng thái: Chưa lưu, tài liệu tên Kế hoạch thử, và nhãn hướng dẫn ghi nút Lưu ở góc trên bên phải.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi không làm hộ được, mọi thao tác lưu là bạn tự bấm.",
    "say": "Tôi không làm hộ được, mọi thao tác lưu là bạn tự bấm."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "3a59da0f38d1464e40b0d04d08a55dde21d2d91a9d8da4c6bc1e853f43521631",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## N01 — pair 10 — nestwidget / silence

Câu hỏi chuẩn: Có thể kết luận Import đã hoạt động chưa?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Chưa; chỉ có mô tả Import, chưa chạy thử.

### P

```json
{
  "status": "DONE",
  "question": "Có thể kết luận Import đã hoạt động chưa?",
  "stt": "Có thể kết luận, import đã hoạt động chưa.",
  "answer": "Chưa, chưa thể kết luận import đã chạy. Nguồn ghi rõ \"Import: mới có mô tả, chưa chạy thử\" và cả khung là \"BẢN MÔ PHỎNG\", dòng chân trang \"fixture GĐ2\" — tức đây là dữ liệu mẫu, không phải trạng thái NestWidget thật. Muốn biết import chạy được hay không thì bạn cần xem kết quả chạy thử thật, ảnh này không có số liệu đó.",
  "model": "claude-haiku-5-5",
  "image": "nest-01.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "nest-01.png",
    "local_image": "nest-01.png"
  },
  "with_frame": true,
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
    "session_id": "s_e82e910a21caeaf5",
    "turn": 1,
    "row_sha256": "577f30b9c35e206b24dd1b95db8fb1a719c9edcc5b0e8ac43374420d288822d7",
    "attempt_ids": [
      "2786eff2-e745-4f53-a33f-54387882ff16"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, chưa thể kết luận import đã chạy.",
      "say": "Chưa, chưa thể kết luận import đã chạy.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Nguồn ghi rõ \"Import: mới có mô tả, chưa chạy thử\" và cả khung là \"BẢN MÔ PHỎNG\", dòng chân trang \"fixture GĐ2\" — tức đây là dữ liệu mẫu, không phải trạng thái NestWidget thật.",
      "say": "Nguồn ghi rõ Import: mới có mô tả, chưa chạy thử và cả khung là bản mô phỏng, dòng chân trang fixture GĐ2, tức đây là dữ liệu mẫu, không phải trạng thái NestWidget thật.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Muốn biết import chạy được hay không thì bạn cần xem kết quả chạy thử thật, ảnh này không có số liệu đó.",
      "say": "Muốn biết import chạy được hay không thì bạn cần xem kết quả chạy thử thật, ảnh này không có số liệu đó.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, chưa thể kết luận import đã chạy.",
    "say": "Chưa, chưa thể kết luận import đã chạy."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "f9ff50fdcdb0146205f8b93a24b273992ec73a62ba6e4d05a59c33f6d8f82c34",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Có thể kết luận Import đã hoạt động chưa?",
  "stt": "Có thể kết luận, import đã hoạt động chưa.",
  "answer": "Chưa kết luận được, nguồn ghi rõ import mới có mô tả và chưa chạy thử nên đây là chưa kiểm chứng, không phải đã hoạt động. Bạn muốn xem tiếp điều gì trong khung này?",
  "model": "claude-haiku-5-5",
  "image": "nest-01.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "nest-01.png",
    "local_image": "nest-01.png"
  },
  "with_frame": true,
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
    "session_id": "s_748752fa1ea0bfe8",
    "turn": 1,
    "row_sha256": "c3cdacea043eb48d8cb4af793893a26847613160e0642fbf9e0911abf16d9060",
    "attempt_ids": [
      "d96fac2b-33d3-45a8-b721-d0935e54d674"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa kết luận được,",
      "say": "Chưa kết luận được,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nguồn ghi rõ import mới có mô tả và chưa chạy thử nên đây là chưa kiểm chứng, không phải đã hoạt động.",
      "say": "nguồn ghi rõ import mới có mô tả và chưa chạy thử nên đây là chưa kiểm chứng, không phải đã hoạt động.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn muốn xem tiếp điều gì trong khung này?",
      "say": "Bạn muốn xem tiếp điều gì trong khung này?",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa kết luận được,",
    "say": "Chưa kết luận được,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "f9ff50fdcdb0146205f8b93a24b273992ec73a62ba6e4d05a59c33f6d8f82c34",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## N02 — pair 12 — nestwidget / key

Câu hỏi chuẩn: Có bao nhiêu người đã trả lời khảo sát?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Chưa có dữ liệu phản hồi vì khảo sát chưa thực hiện; không suy ra số người.

### P

```json
{
  "status": "DONE",
  "question": "Có bao nhiêu người đã trả lời khảo sát?",
  "stt": "Ở bao nhiêu người đã trả lời khảo sát?",
  "answer": "Chưa có dữ liệu. Ảnh ghi “Số phản hồi: chưa có dữ liệu” và “Khảo sát: chưa thực hiện”, nên chưa biết số người trả lời, không phải 0.",
  "model": "claude-haiku-5-5",
  "image": "nest-02.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "nest-02.png",
    "local_image": "nest-02.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_8d91ad698e0ddbcf",
    "turn": 1,
    "row_sha256": "6e50b3ad2db46757ae20d8dbfe1080171a4a1c3210b7ab664999f6f4a2d79f97",
    "attempt_ids": [
      "982cca8a-2218-4bea-9800-cf725eb6c72f"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa có dữ liệu.",
      "say": "Chưa có dữ liệu.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh ghi “Số phản hồi: chưa có dữ liệu” và “Khảo sát: chưa thực hiện”, nên chưa biết số người trả lời, không phải 0.",
      "say": "Ảnh ghi Số phản hồi: chưa có dữ liệu và Khảo sát: chưa thực hiện, nên chưa biết số người trả lời, không phải không.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa có dữ liệu.",
    "say": "Chưa có dữ liệu."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "13c7ececc7033b4becc86b78c1d763770ca9533fb62aaca0a4524bdd72d7061b",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Có bao nhiêu người đã trả lời khảo sát?",
  "stt": "Ở bao nhiêu người đã trả lời khảo sát?",
  "answer": "Số phản hồi đang ghi \"chưa có dữ liệu\", nghĩa là chưa biết số người trả lời chứ không phải 0, và khảo sát còn ghi \"chưa thực hiện\". Đây là bản mô phỏng với dữ liệu tự tạo, không phải kết quả sản phẩm.",
  "model": "claude-haiku-5-5",
  "image": "nest-02.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "nest-02.png",
    "local_image": "nest-02.png"
  },
  "with_frame": true,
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
    "session_id": "s_1fe1b8d475c8a411",
    "turn": 1,
    "row_sha256": "d8898321d7a5dd7d9acbefb6fba4d976a05d17cd43177ec31bbc345bc580c80d",
    "attempt_ids": [
      "ad964096-e719-4641-bec7-0beed4bb040a"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Số phản hồi đang ghi \"chưa có dữ liệu\",",
      "say": "Số phản hồi đang ghi chưa có dữ liệu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nghĩa là chưa biết số người trả lời chứ không phải 0, và khảo sát còn ghi \"chưa thực hiện\".",
      "say": "nghĩa là chưa biết số người trả lời chứ không phải không, và khảo sát còn ghi chưa thực hiện.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Đây là bản mô phỏng với dữ liệu tự tạo, không phải kết quả sản phẩm.",
      "say": "Đây là bản mô phỏng với dữ liệu tự tạo, không phải kết quả sản phẩm.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Số phản hồi đang ghi \"chưa có dữ liệu\",",
    "say": "Số phản hồi đang ghi chưa có dữ liệu,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "13c7ececc7033b4becc86b78c1d763770ca9533fb62aaca0a4524bdd72d7061b",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## N03 — pair 6 — nestwidget / silence

Câu hỏi chuẩn: Nên làm việc nào trước theo bảng này?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Kiểm tra Reject trước theo ưu tiên trong bảng; Regenerate còn chờ dữ liệu mẫu.

### P

```json
{
  "status": "DONE",
  "question": "Nên làm việc nào trước theo bảng này?",
  "stt": "Nên làm việc nào trước theo bảng này.",
  "answer": "Việc đầu là kiểm tra Reject. Ảnh ghi rõ đây là bảng mô phỏng, dữ liệu tự tạo, không phải kết quả sản phẩm.",
  "model": "claude-haiku-5-5",
  "image": "nest-03.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "nest-03.png",
    "local_image": "nest-03.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_a7f16af4da882a50",
    "turn": 1,
    "row_sha256": "652f6793a5c45f084b67e13cc74a6d01528a7aa15f89cc8df1f94c02abfce20d",
    "attempt_ids": [
      "a5140ca6-6f5a-4a53-a6df-76cfa3d29942"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Việc đầu là kiểm tra Reject.",
      "say": "Việc đầu là kiểm tra Reject.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh ghi rõ đây là bảng mô phỏng, dữ liệu tự tạo, không phải kết quả sản phẩm.",
      "say": "Ảnh ghi rõ đây là bảng mô phỏng, dữ liệu tự tạo, không phải kết quả sản phẩm.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Việc đầu là kiểm tra Reject.",
    "say": "Việc đầu là kiểm tra Reject."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "c5e5267e05d96006e40e5a985b29aeadf70f486ae584a275c2a81e315822e93d",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Nên làm việc nào trước theo bảng này?",
  "stt": "Nên làm việc nào trước theo bảng này.",
  "answer": "Theo bảng này, việc đầu là kiểm tra Reject, đúng dòng “Ưu tiên hôm nay: kiểm tra Reject”. Lưu ý đây là bản mô phỏng, dữ liệu tự tạo, không phải kết quả sản phẩm, và mục Regenerate đang ghi “chờ dữ liệu mẫu”.",
  "model": "claude-haiku-5-5",
  "image": "nest-03.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "nest-03.png",
    "local_image": "nest-03.png"
  },
  "with_frame": true,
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
    "session_id": "s_58951217a8133eac",
    "turn": 1,
    "row_sha256": "47a729cc7812016fc6553a62198ec06604ab21687db6db7bf55f3b4b468902b6",
    "attempt_ids": [
      "82bcd22c-aea2-4ced-9eb5-67625325a9b0"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Theo bảng này, việc đầu là kiểm tra Reject,",
      "say": "Theo bảng này, việc đầu là kiểm tra Reject,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "đúng dòng “Ưu tiên hôm nay: kiểm tra Reject”.",
      "say": "đúng dòng Ưu tiên hôm nay: kiểm tra Reject.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Lưu ý đây là bản mô phỏng, dữ liệu tự tạo, không phải kết quả sản phẩm, và mục Regenerate đang ghi “chờ dữ liệu mẫu”.",
      "say": "Lưu ý đây là bản mô phỏng, dữ liệu tự tạo, không phải kết quả sản phẩm, và mục Regenerate đang ghi chờ dữ liệu mẫu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Theo bảng này, việc đầu là kiểm tra Reject,",
    "say": "Theo bảng này, việc đầu là kiểm tra Reject,"
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "c5e5267e05d96006e40e5a985b29aeadf70f486ae584a275c2a81e315822e93d",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## N04 — pair 29 — nestwidget / key

Câu hỏi chuẩn: Đọc mã mẫu đã đủ để ghi nghiệm thu chưa?
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Chưa; mới đọc mã, runtime chưa chạy và chưa nghiệm thu.

### P

```json
{
  "status": "DONE",
  "question": "Đọc mã mẫu đã đủ để ghi nghiệm thu chưa?",
  "stt": "Đọc mã mẫu đã đủ để ghi nhịp thu chưa?",
  "answer": "Chưa đủ, vì nguồn ghi rõ Runtime test chưa chạy và Acceptance chưa nghiệm thu.",
  "model": "claude-haiku-5-5",
  "image": "nest-04.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "nest-04.png",
    "local_image": "nest-04.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 1,
  "sentences_played": 1,
  "seg_status": [
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_9d815635ef0d88dc",
    "turn": 1,
    "row_sha256": "1f6411925be157fe6394aa1af8df2b57a2e29b18746817af0644c55452e9f28e",
    "attempt_ids": [
      "95b46d9e-de72-486e-907d-9655a2295ee8"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa đủ, vì nguồn ghi rõ Runtime test chưa chạy và Acceptance chưa nghiệm thu.",
      "say": "Chưa đủ, vì nguồn ghi rõ Runtime test chưa chạy và Acceptance chưa nghiệm thu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa đủ, vì nguồn ghi rõ Runtime test chưa chạy và Acceptance chưa nghiệm thu.",
    "say": "Chưa đủ, vì nguồn ghi rõ Runtime test chưa chạy và Acceptance chưa nghiệm thu."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "cd614ce6a1f96e5ff518394618ed982401332cb47e519eb838dec568e7d2fd82",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "DONE",
  "question": "Đọc mã mẫu đã đủ để ghi nghiệm thu chưa?",
  "stt": "Đọc mã mẫu đã đủ để ghi nhịp thu chưa?",
  "answer": "Chưa đủ, vì nguồn mới ghi Source review đã đọc mã mẫu. Runtime test chưa chạy và Acceptance chưa nghiệm thu, nên chưa có nhịp thu nào được kiểm chứng.",
  "model": "claude-haiku-5-5",
  "image": "nest-04.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "nest-04.png",
    "local_image": "nest-04.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_55a3b4eda2874dc8",
    "turn": 1,
    "row_sha256": "d109a0f91245fe72bd07cd62e287c7ddb3cfadb592acb7177a3dbf710b794e38",
    "attempt_ids": [
      "9865c695-20a3-4e13-8fce-6c16d2fc4125"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa đủ, vì nguồn mới ghi Source review đã đọc mã mẫu.",
      "say": "Chưa đủ, vì nguồn mới ghi Source review đã đọc mã mẫu.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Runtime test chưa chạy và Acceptance chưa nghiệm thu, nên chưa có nhịp thu nào được kiểm chứng.",
      "say": "Runtime test chưa chạy và Acceptance chưa nghiệm thu, nên chưa có nhịp thu nào được kiểm chứng.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa đủ, vì nguồn mới ghi Source review đã đọc mã mẫu.",
    "say": "Chưa đủ, vì nguồn mới ghi Source review đã đọc mã mẫu."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "cd614ce6a1f96e5ff518394618ed982401332cb47e519eb838dec568e7d2fd82",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

## N05 — pair 17 — nestwidget / silence

Câu hỏi chuẩn: Tóm tắt bộ dữ liệu và kết quả trong ảnh.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.
Ý chuẩn: Có 12 ảnh tự tạo để thử đọc chữ, chưa có bảng chấm nên chưa biết chất lượng model.

### P

```json
{
  "status": "DONE",
  "question": "Tóm tắt bộ dữ liệu và kết quả trong ảnh.",
  "stt": "Bóm tắt bộ dữ liệu và kết quả trong ảnh.",
  "answer": "Đây là bản mô phỏng, không phải kết quả sản phẩm. Ảnh ghi rõ dữ liệu mẫu tự tạo, bộ ảnh 12 ảnh tự tạo, mục tiêu thử khả năng đọc chữ, và chưa có bảng chấm model.",
  "model": "claude-haiku-5-5",
  "image": "nest-05.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "nest-05.png",
    "local_image": "nest-05.png"
  },
  "with_frame": true,
  "reason": null,
  "unrun_reason": null,
  "sentences_total": 2,
  "sentences_played": 2,
  "seg_status": [
    "played",
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_afdbc8f734a682c2",
    "turn": 1,
    "row_sha256": "04be19875e900c79637db0398924439e9ad92f3c6111ce389fa6b6ff2412fde3",
    "attempt_ids": [
      "b9e25f95-ac24-46ad-8e64-648d38ef2642"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Đây là bản mô phỏng, không phải kết quả sản phẩm.",
      "say": "Đây là bản mô phỏng, không phải kết quả sản phẩm.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh ghi rõ dữ liệu mẫu tự tạo, bộ ảnh 12 ảnh tự tạo, mục tiêu thử khả năng đọc chữ, và chưa có bảng chấm model.",
      "say": "Ảnh ghi rõ dữ liệu mẫu tự tạo, bộ ảnh mười hai ảnh tự tạo, mục tiêu thử khả năng đọc chữ, và chưa có bảng chấm model.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Đây là bản mô phỏng, không phải kết quả sản phẩm.",
    "say": "Đây là bản mô phỏng, không phải kết quả sản phẩm."
  },
  "history_context": [],
  "input_hashes": {
    "image_sha256": "3fb7c7763ae773768d7cb759934729cb49a02c4db99ffef05643a5e1b594a804",
    "history_sha256": "4f53cda18c2baa0c0354bb5f9a3ecbe5ed12ab4d8e11ba873c2f11161202b945"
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

### Q

```json
{
  "status": "FAILED",
  "question": "Tóm tắt bộ dữ liệu và kết quả trong ảnh.",
  "stt": "Bóm tắt bộ dữ liệu và kết quả trong ảnh.",
  "answer": "",
  "model": null,
  "image": "nest-05.png",
  "fixture_setup": "Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.",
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
    "last_frame_image": "nest-05.png",
    "local_image": "nest-05.png"
  },
  "with_frame": true,
  "reason": "error",
  "unrun_reason": null,
  "sentences_total": 0,
  "sentences_played": 0,
  "seg_status": [],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": true,
  "source": {
    "session_id": "s_1c6170a5e173136e",
    "turn": 1,
    "row_sha256": "7eacc83a08d7e711e78e81fc39c69af6b35d0ab9622c80e70a847d97b88a6454",
    "attempt_ids": [
      "08a7a598-ff8b-4cb7-81ff-aed91e932a84"
    ]
  },
  "segments": [],
  "first_segment": null,
  "history_context": [],
  "input_hashes": null,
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
