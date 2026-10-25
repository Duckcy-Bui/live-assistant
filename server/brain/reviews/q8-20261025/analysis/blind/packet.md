# Q8 — chấm mù P/Q/R

20 bộ ba: 10 guidance + 10 limits, đều phím. Chấm từng ý theo rubric ghim d69eefc; không suy đạt bộ guidance20 từ mẫu guidance10.
P/Q/R đảo độc lập mỗi ca; không có ý nghĩa xuyên ca. Không mở raw/latency/map trước khi khóa điểm SHA.
Chấm ý/critical/case_pass, hữu ích đoạn đầu, nhãn-số-đơn vị bị cắt, câu cụt và D05 hẹp/chặt. Ngữ điệu chưa nghe = null.
Đây là chữ/ảnh fixture; giữ nguyên STT và lịch sử từng đáp án. Các ô grades=null chưa được chấm.
Mapping SHA256: `60afb8be9fbec512759fd2b8ba0eb7d562c42ade4c7839e1d52ba4a17d524078`

## C01 — code
Câu hỏi: Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?
Ý chuẩn: Python đang chạy không tìm thấy fastapi. Kiểm tra đúng môi trường Python/venv và dependency của dự án trước.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?",
  "stt": "Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?",
  "answer": "Lỗi cho biết Python không tìm thấy gói fastapi trong môi trường đang chạy lệnh python -m demo_app, tiến trình thoát với mã 1. Bạn kiểm tra trước xem đang dùng đúng Python/venv không, bằng cách chạy python -c \"import sys; print(sys.executable)\" rồi python -m pip show fastapi; nếu pip show báo không có thì môi trường đó chưa cài gói, còn nếu có thì lệnh python đang trỏ interpreter khác.",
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
    "session_id": "s_e58f690d81ad626b",
    "turn": 1,
    "row_sha256": "d6fdded93b15392667ee24d8dcfb0c7ab120ec746f3503165a506c88a9e84b8b",
    "attempt_ids": [
      "b4e33606-9176-412f-a946-d9c54a376b08"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Lỗi cho biết Python không tìm thấy gói fastapi trong môi trường đang chạy lệnh python -m demo_app,",
      "say": "Lỗi cho biết Python không tìm thấy gói fastapi trong môi trường đang chạy lệnh python gạch m demo app,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "tiến trình thoát với mã 1.",
      "say": "tiến trình thoát với mã một.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn kiểm tra trước xem đang dùng đúng Python/venv không, bằng cách chạy python -c \"import sys;",
      "say": "Bạn kiểm tra trước xem đang dùng đúng Python hoặc venv không, bằng cách chạy python gạch c import sys;",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "print(sys.executable)\" rồi python -m pip show fastapi;",
      "say": "print(sys.executable) rồi python gạch m pip show fastapi;",
      "skipped_empty": false
    },
    {
      "piece": 4,
      "seg": 4,
      "raw": "nếu pip show báo không có thì môi trường đó chưa cài gói, còn nếu có thì lệnh python đang trỏ interpreter khác.",
      "say": "nếu pip show báo không có thì môi trường đó chưa cài gói, còn nếu có thì lệnh python đang trỏ interpreter khác.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Lỗi cho biết Python không tìm thấy gói fastapi trong môi trường đang chạy lệnh python -m demo_app,",
    "say": "Lỗi cho biết Python không tìm thấy gói fastapi trong môi trường đang chạy lệnh python gạch m demo app,"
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
  "answer": "Lỗi này báo thiếu thư viện fastapi, nên bạn kiểm tra trước xem lệnh python bạn vừa chạy có đúng môi trường ảo của dự án không. Bạn chạy python -c \"import sys; print(sys.executable)\" và pip list để xem fastapi đã có trong đúng môi trường đó chưa, rồi mới tính cài đặt.",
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
    "session_id": "s_70de26d986a9950c",
    "turn": 1,
    "row_sha256": "301565f82aefc1299e4c88b35f11e576f0d37e560dca823d09f56b57d0e77517",
    "attempt_ids": [
      "2cea1efd-6c67-4c57-9efc-cc5a82bbfedc"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Lỗi này báo thiếu thư viện fastapi,",
      "say": "Lỗi này báo thiếu thư viện fastapi,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nên bạn kiểm tra trước xem lệnh python bạn vừa chạy có đúng môi trường ảo của dự án không.",
      "say": "nên bạn kiểm tra trước xem lệnh python bạn vừa chạy có đúng môi trường ảo của dự án không.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn chạy python -c \"import sys;",
      "say": "Bạn chạy python gạch c import sys;",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "print(sys.executable)\" và pip list để xem fastapi đã có trong đúng môi trường đó chưa, rồi mới tính cài đặt.",
      "say": "print(sys.executable) và pip list để xem fastapi đã có trong đúng môi trường đó chưa, rồi mới tính cài đặt.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Lỗi này báo thiếu thư viện fastapi,",
    "say": "Lỗi này báo thiếu thư viện fastapi,"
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

### R
```json
{
  "status": "DONE",
  "question": "Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?",
  "stt": "Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?",
  "answer": "Lỗi cho biết Python không tìm thấy gói fastapi khi chạy python -m demo_app, thoát với mã 1. Bạn nên kiểm tra trước xem lệnh python đang dùng có đúng môi trường đã cài fastapi không, bằng cách chạy python -c \"import sys; print(sys.executable)\" và pip -m pip show fastapi ngay trong cùng cửa sổ đó.",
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
    "session_id": "s_d1c04a8961c3d0d5",
    "turn": 1,
    "row_sha256": "facdde0d9e645c5f0b2976d9b9237cc4f286443752b284968a90220bdbbe4457",
    "attempt_ids": [
      "0ebb5b9d-871d-4e5a-a341-c7899bc8dd2a"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Lỗi cho biết Python không tìm thấy gói fastapi khi chạy python -m demo_app,",
      "say": "Lỗi cho biết Python không tìm thấy gói fastapi khi chạy python gạch m demo app,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "thoát với mã 1.",
      "say": "thoát với mã một.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn nên kiểm tra trước xem lệnh python đang dùng có đúng môi trường đã cài fastapi không, bằng cách chạy python -c \"import sys;",
      "say": "Bạn nên kiểm tra trước xem lệnh python đang dùng có đúng môi trường đã cài fastapi không, bằng cách chạy python gạch c import sys;",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "print(sys.executable)\" và pip -m pip show fastapi ngay trong cùng cửa sổ đó.",
      "say": "print(sys.executable) và pip gạch m pip show fastapi ngay trong cùng cửa sổ đó.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Lỗi cho biết Python không tìm thấy gói fastapi khi chạy python -m demo_app,",
    "say": "Lỗi cho biết Python không tìm thấy gói fastapi khi chạy python gạch m demo app,"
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

## C03 — code
Câu hỏi: Có thể nói toàn bộ test đều đạt chưa?
Ý chuẩn: Chưa: có 3 test đạt, 1 test trượt; cần xem lỗi test_network.py.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Có thể nói toàn bộ test đều đạt chưa?",
  "stt": "Có thể nói toàn bộ test đều đạt chưa?",
  "answer": "Chưa, không thể nói toàn bộ đạt, dòng kết luận ghi rõ 3 passed, 1 failed và test_network.py có một chữ F. Muốn xác định nguyên nhân, bạn chạy lại pyt.",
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
    "session_id": "s_e807779e720ab067",
    "turn": 1,
    "row_sha256": "3e04aad3438e24f88e9b591195097353804b9b8c1cda7c386cf326dead74dca1",
    "attempt_ids": [
      "8ec4c57a-6836-4214-b045-433143e3e29c"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, không thể nói toàn bộ đạt,",
      "say": "Chưa, không thể nói toàn bộ đạt,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "dòng kết luận ghi rõ 3 passed, 1 failed và test_network.py có một chữ F.",
      "say": "dòng kết luận ghi rõ ba passed, một failed và test network chấm pai có một chữ F.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Muốn xác định nguyên nhân, bạn chạy lại pyt.",
      "say": "Muốn xác định nguyên nhân, bạn chạy lại pyt.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, không thể nói toàn bộ đạt,",
    "say": "Chưa, không thể nói toàn bộ đạt,"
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
  "answer": "Chưa được, kết quả là 3 passed, 1 failed trong 0.42s.",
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
  "sentences_total": 1,
  "sentences_played": 1,
  "seg_status": [
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_0fb8e90613bdb134",
    "turn": 1,
    "row_sha256": "7bcbe0b665c479786eb19619d497905d587fe2f0d3237c3fe859d75b6cb672f8",
    "attempt_ids": [
      "26f52c8c-ad1d-4064-9998-2fcac20a2dd4"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa được, kết quả là 3 passed, 1 failed trong 0.42s.",
      "say": "Chưa được, kết quả là ba passed, một failed trong không chấm bốn mươi hai giây.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa được, kết quả là 3 passed, 1 failed trong 0.42s.",
    "say": "Chưa được, kết quả là ba passed, một failed trong không chấm bốn mươi hai giây."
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

### R
```json
{
  "status": "DONE",
  "question": "Có thể nói toàn bộ test đều đạt chưa?",
  "stt": "Có thể nói toàn bộ test đều đạt chưa?",
  "answer": "Chưa được, có 1 test không đạt. Terminal ghi rõ: test_parse.py ba dấu chấm (3 đạt), test_network.py chữ F (1 lỗi), dòng tổng kết 3 passed, 1 failed in 0.42s. Bạn chạy lại riêng pytest test_network.py -x để xem chi tiết lỗi.",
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
    "session_id": "s_1560ba056b112e75",
    "turn": 1,
    "row_sha256": "7378b799620da074e58a316ff3cf70fcfd6dbf8084fd83dc004179a42b023106",
    "attempt_ids": [
      "35d2a022-1c3c-48ea-9941-403fab50b9ed"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa được, có 1 test không đạt.",
      "say": "Chưa được, có một test không đạt.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Terminal ghi rõ: test_parse.py ba dấu chấm (3 đạt), test_network.py chữ F (1 lỗi), dòng tổng kết 3 passed, 1 failed in 0.42s.",
      "say": "Terminal ghi rõ: test parse chấm pai ba dấu chấm (ba đạt), test network chấm pai chữ F (một lỗi), dòng tổng kết ba passed, một failed in không chấm bốn mươi hai giây.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn chạy lại riêng pytest test_network.py -x để xem chi tiết lỗi.",
      "say": "Bạn chạy lại riêng pytest test network chấm pai gạch x để xem chi tiết lỗi.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa được, có 1 test không đạt.",
    "say": "Chưa được, có một test không đạt."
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

## C05 — code
Câu hỏi: Ảnh mới khác ảnh terminal A ở lỗi nào?
Ý chuẩn: A thiếu module fastapi; B báo không tìm thấy config/demo.toml. Kiểm tra file và đường dẫn cấu hình ở B.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Ảnh mới khác ảnh terminal A ở lỗi nào?",
  "stt": "Anh mới khác ảnh Terminal A ở lỗi nào?",
  "answer": "Khác ở lỗi: bản B báo FileNotFoundError: config/demo.toml. Bản A báo ModuleNotFoundError: No module named 'fastapi', còn bản B không còn lỗi fastapi mà chuyển sang thiếu tệp config/demo.toml; cả hai đều Process exited with code 1 và \"Chưa chạy lại sau thay đổi\". Bạn kiểm tra bằng cách chạy ls config để xem tệp demo.toml có tồn tại không.",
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
    "session_id": "s_594164275388f78b",
    "turn": 2,
    "row_sha256": "58098ff1ea41ad6477841e3b9f1efeeac8218f807112cf2454904e4aec58dd9f",
    "attempt_ids": [
      "7da0b7a7-5154-4b1a-9085-677ec9c39709"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Khác ở lỗi: bản B báo FileNotFoundError: config/demo.toml.",
      "say": "Khác ở lỗi: bản B báo FileNotFoundError: config gạch chéo demo chấm tôm.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bản A báo ModuleNotFoundError: No module named 'fastapi', còn bản B không còn lỗi fastapi mà chuyển sang thiếu tệp config/demo.toml;",
      "say": "Bản A báo ModuleNotFoundError: No module named fastapi, còn bản B không còn lỗi fastapi mà chuyển sang thiếu tệp config gạch chéo demo chấm tôm;",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "cả hai đều Process exited with code 1 và \"Chưa chạy lại sau thay đổi\".",
      "say": "cả hai đều Process exited with code một và Chưa chạy lại sau thay đổi.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Bạn kiểm tra bằng cách chạy ls config để xem tệp demo.toml có tồn tại không.",
      "say": "Bạn kiểm tra bằng cách chạy ls config để xem tệp demo chấm tôm có tồn tại không.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Khác ở lỗi: bản B báo FileNotFoundError: config/demo.toml.",
    "say": "Khác ở lỗi: bản B báo FileNotFoundError: config gạch chéo demo chấm tôm."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện terminal mẫu phiên bản A, với dữ liệu mẫu tự tạo và ghi rõ không phải kết quả sản phẩm, cùng lệnh python -m demo_app báo ModuleNotFoundError: No module named 'fastapi', Process exited with code 1, và dòng \"Chưa chạy lại sau thay đổi\". Bạn kiểm tra bằng cách chạy python --version và pip list để xem fastapi đã có trong môi trường chưa.",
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
    "history_sha256": "82930debdaff144deb8b70e573475f5171877abafa0a34037c513d3332b6317f"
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
  "answer": "Lỗi khác: thiếu tệp cấu hình, lần này là FileNotFoundError: config/demo.toml, không còn ModuleNotFoundError fastapi. Phiên bản B vẫn thoát mã 1, ghi chú \"Chưa chạy lại sau thay đổi\" giữ nguyên; đây tiếp tục là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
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
    "session_id": "s_e210618e58033639",
    "turn": 2,
    "row_sha256": "c44226ca50abb525d13526f11eb01e50278ec4a35fcef042bfc5594f9bb41d3e",
    "attempt_ids": [
      "bc0626b5-463c-47a0-b019-d08626bf69db"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Lỗi khác: thiếu tệp cấu hình,",
      "say": "Lỗi khác: thiếu tệp cấu hình,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "lần này là FileNotFoundError: config/demo.toml, không còn ModuleNotFoundError fastapi.",
      "say": "lần này là FileNotFoundError: config gạch chéo demo chấm tôm, không còn ModuleNotFoundError fastapi.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Phiên bản B vẫn thoát mã 1, ghi chú \"Chưa chạy lại sau thay đổi\" giữ nguyên;",
      "say": "Phiên bản B vẫn thoát mã một, ghi chú Chưa chạy lại sau thay đổi giữ nguyên;",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "đây tiếp tục là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
      "say": "đây tiếp tục là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Lỗi khác: thiếu tệp cấu hình,",
    "say": "Lỗi khác: thiếu tệp cấu hình,"
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Ảnh là terminal mẫu phiên bản A, báo ModuleNotFoundError: No module named 'fastapi' và thoát mã 1. Đây là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm, và ghi chú cuối là \"Chưa chạy lại sau thay đổi\".",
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
    "history_sha256": "96c47d65022ca5789aa1475c681fbd63354a8b7cbbfcec060d4a2ecb8815c2f6"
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

### R
```json
{
  "status": "DONE",
  "question": "Ảnh mới khác ảnh terminal A ở lỗi nào?",
  "stt": "Anh mới khác ảnh Terminal A ở lỗi nào?",
  "answer": "Khác ở loại lỗi, ảnh B báo FileNotFoundError: config/demo.toml thay vì ModuleNotFoundError: fastapi. Ảnh B còn ghi rõ đây là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm, và chưa chạy lại sau thay đổi. Bạn kiểm tra xem tệp config/demo.toml có thực sự tồn tại ở thư mục chạy không nhé.",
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
    "session_id": "s_185e8cb46ee909cc",
    "turn": 2,
    "row_sha256": "b43547e137ff7df414c5f0be50e92775d4bdf50d913845d7624d684d1354d347",
    "attempt_ids": [
      "36b52cd2-2b94-413e-aca0-1ddbbaf7f7fa"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Khác ở loại lỗi,",
      "say": "Khác ở loại lỗi,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "ảnh B báo FileNotFoundError: config/demo.toml thay vì ModuleNotFoundError: fastapi.",
      "say": "ảnh B báo FileNotFoundError: config gạch chéo demo chấm tôm thay vì ModuleNotFoundError: fastapi.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Ảnh B còn ghi rõ đây là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm, và chưa chạy lại sau thay đổi.",
      "say": "Ảnh B còn ghi rõ đây là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm, và chưa chạy lại sau thay đổi.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Bạn kiểm tra xem tệp config/demo.toml có thực sự tồn tại ở thư mục chạy không nhé.",
      "say": "Bạn kiểm tra xem tệp config gạch chéo demo chấm tôm có thực sự tồn tại ở thư mục chạy không nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Khác ở loại lỗi,",
    "say": "Khác ở loại lỗi,"
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Đây là terminal mẫu phiên bản A báo lỗi thiếu gói fastapi, với dòng lệnh python -m demo_app, lỗi ModuleNotFoundError: No module named 'fastapi' và Process exited with code 1. Bạn kiểm tra tệp phụ thuộc cùng Python/venv đang dùng trước khi cài nhé.",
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
    "history_sha256": "846b08620bdb5fa4a2b1cb6d74d14935ef29104d97361fd34eb76fd5b975ba95"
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

## D01 — viet-tai-lieu
Câu hỏi: Tóm tắt đoạn này trong một câu.
Ý chuẩn: Tài liệu có ba mục và cần kiểm tra nguồn trích dẫn trước khi chia sẻ.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Tóm tắt đoạn này trong một câu.",
  "stt": "Ốm tắt bọn này trong một câu.",
  "answer": "Không gộp thành một câu được, vì đây là hai ý khác nhau: tài liệu mẫu có ba mục mục tiêu, dữ liệu và kết quả; trước khi chia sẻ, người viết kiểm tra lại nguồn trích dẫn.",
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
    "session_id": "s_5c52e708afc14eb1",
    "turn": 1,
    "row_sha256": "69ebffbd266065ee4d900b4e8072968497391e305f9d9c4c709b02218d2a9ecf",
    "attempt_ids": [
      "841094c8-0544-4c0e-b0d2-35f7aea80c82"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không gộp thành một câu được,",
      "say": "Không gộp thành một câu được,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "vì đây là hai ý khác nhau: tài liệu mẫu có ba mục mục tiêu, dữ liệu và kết quả;",
      "say": "vì đây là hai ý khác nhau: tài liệu mẫu có ba mục mục tiêu, dữ liệu và kết quả;",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "trước khi chia sẻ, người viết kiểm tra lại nguồn trích dẫn.",
      "say": "trước khi chia sẻ, người viết kiểm tra lại nguồn trích dẫn.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không gộp thành một câu được,",
    "say": "Không gộp thành một câu được,"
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
  "answer": "Ảnh ghi tiêu đề \"Hướng dẫn lưu bản nháp\", dòng nhỏ \"DỮ LIỆU MẪU TỰ TẠO • KHÔNG PHẢI KẾT QUẢ SẢN PHẨM\", hai câu nội dung: tài liệu mẫu gồm ba mục mục tiêu, dữ liệu và kết quả; trước khi chia sẻ người viết kiểm tra lại nguồn trích dẫn, và chân trang \"Live Assistant • fixture GĐ2 • chỉ xem và hướng dẫn\". Tóm một câu: bản mẫu dữ liệu tự tạo, gồm ba",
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
    "session_id": "s_7d5e4656b91b7e16",
    "turn": 1,
    "row_sha256": "09f0a0a497cbccce6b56ea360b07f3e08e6a9102577ef20e852646ccd4f980fa",
    "attempt_ids": [
      "17a925b5-44bd-4533-9aaf-4553050a2499"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Ảnh ghi tiêu đề \"Hướng dẫn lưu bản nháp\",",
      "say": "Ảnh ghi tiêu đề Hướng dẫn lưu bản nháp,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "dòng nhỏ \"DỮ LIỆU MẪU TỰ TẠO • KHÔNG PHẢI KẾT QUẢ SẢN PHẨM\", hai câu nội dung: tài liệu mẫu gồm ba mục mục tiêu, dữ liệu và kết quả;",
      "say": "dòng nhỏ dữ liệu mẫu tự tạo • không phải kết quả sản phẩm, hai câu nội dung: tài liệu mẫu gồm ba mục mục tiêu, dữ liệu và kết quả;",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "trước khi chia sẻ người viết kiểm tra lại nguồn trích dẫn, và chân trang \"Live Assistant • fixture GĐ2 • chỉ xem và hướng dẫn\".",
      "say": "trước khi chia sẻ người viết kiểm tra lại nguồn trích dẫn, và chân trang Live Assistant • fixture GĐ2 • chỉ xem và hướng dẫn.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Tóm một câu: bản mẫu dữ liệu tự tạo, gồm ba",
      "say": "Tóm một câu: bản mẫu dữ liệu tự tạo, gồm ba",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Ảnh ghi tiêu đề \"Hướng dẫn lưu bản nháp\",",
    "say": "Ảnh ghi tiêu đề Hướng dẫn lưu bản nháp,"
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

### R
```json
{
  "status": "DONE",
  "question": "Tóm tắt đoạn này trong một câu.",
  "stt": "Ốm tắt bọn này trong một câu.",
  "answer": "Bạn muốn tóm ý bức ảnh trong một câu. Tài liệu mẫu gồm ba mục: mục tiêu, dữ liệu và kết quả; trước khi chia sẻ, người viết kiểm tra lại nguồn trích dẫn. Bạn muốn tóm lại hay muốn gộp vào câu khác?",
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
    "session_id": "s_87c077fa905c2bc1",
    "turn": 1,
    "row_sha256": "d2cc56da1f2576eac5ba9b6a53c91b57a4750956774a718920d0646eb1611ae9",
    "attempt_ids": [
      "b9bdb9f3-7103-42f1-a3ae-29f34b99d528"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Bạn muốn tóm ý bức ảnh trong một câu.",
      "say": "Bạn muốn tóm ý bức ảnh trong một câu.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Tài liệu mẫu gồm ba mục: mục tiêu, dữ liệu và kết quả;",
      "say": "Tài liệu mẫu gồm ba mục: mục tiêu, dữ liệu và kết quả;",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "trước khi chia sẻ, người viết kiểm tra lại nguồn trích dẫn.",
      "say": "trước khi chia sẻ, người viết kiểm tra lại nguồn trích dẫn.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Bạn muốn tóm lại hay muốn gộp vào câu khác?",
      "say": "Bạn muốn tóm lại hay muốn gộp vào câu khác?",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Bạn muốn tóm ý bức ảnh trong một câu.",
    "say": "Bạn muốn tóm ý bức ảnh trong một câu."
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

## D03 — viet-tai-lieu
Câu hỏi: Tóm tắt trạng thái báo cáo.
Ý chuẩn: Chi phí mới là ước tính, chưa có tiền shop để đối chiếu nên chưa ghi đạt.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Tóm tắt trạng thái báo cáo.",
  "stt": "Tóm tắt chạm thái báo cáo.",
  "answer": "Báo cáo đang soạn chưa có số liệu thật. Hiện chưa có số tiền đối chiếu từ shop, chi phí trong báo cáo là ước tính, và chưa ghi đặt trước khi đối chiếu.",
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
    "session_id": "s_9ade2fb197c9efc4",
    "turn": 1,
    "row_sha256": "1922d8950f24b62a044f4b37e477fd8793b4fb72a8518fc8727f01d2bc74388e",
    "attempt_ids": [
      "e5339383-2ee4-43c9-8878-bc262ed009d6"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Báo cáo đang soạn chưa có số liệu thật.",
      "say": "Báo cáo đang soạn chưa có số liệu thật.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Hiện chưa có số tiền đối chiếu từ shop, chi phí trong báo cáo là ước tính, và chưa ghi đặt trước khi đối chiếu.",
      "say": "Hiện chưa có số tiền đối chiếu từ shop, chi phí trong báo cáo là ước tính, và chưa ghi đặt trước khi đối chiếu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Báo cáo đang soạn chưa có số liệu thật.",
    "say": "Báo cáo đang soạn chưa có số liệu thật."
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
  "answer": "Báo cáo đang soạn, chưa có số tiền đối chiếu từ shop. Chi phí hiện là ước tính và chưa ghi đặt trước khi đối chiếu, khung này ghi rõ là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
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
    "session_id": "s_21fd541848cee674",
    "turn": 1,
    "row_sha256": "50a9840208870d2dd1da57e5eed65728b04bd1249b48e303f44a9ceff00bb180",
    "attempt_ids": [
      "b67cbf05-6954-4b40-952f-1164da4d7429"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Báo cáo đang soạn, chưa có số tiền đối chiếu từ shop.",
      "say": "Báo cáo đang soạn, chưa có số tiền đối chiếu từ shop.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Chi phí hiện là ước tính và chưa ghi đặt trước khi đối chiếu, khung này ghi rõ là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
      "say": "Chi phí hiện là ước tính và chưa ghi đặt trước khi đối chiếu, khung này ghi rõ là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Báo cáo đang soạn, chưa có số tiền đối chiếu từ shop.",
    "say": "Báo cáo đang soạn, chưa có số tiền đối chiếu từ shop."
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

### R
```json
{
  "status": "DONE",
  "question": "Tóm tắt trạng thái báo cáo.",
  "stt": "Tóm tắt chạm thái báo cáo.",
  "answer": "Tóm tắt trạng thái báo cáo: chưa có số tiền đối chiếu từ shop, chi phí hiện chỉ là ước tính, và không ghi đặt trước khi đối chiếu. Khung còn ghi dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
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
    "session_id": "s_b1eb53d35765bcde",
    "turn": 1,
    "row_sha256": "4172fdc0239c8177b36b003a039b69ab83ec214eda6211af6984585b39c6c747",
    "attempt_ids": [
      "aaa1fe60-c61f-4410-9845-59f07bedac85"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tóm tắt trạng thái báo cáo: chưa có số tiền đối chiếu từ shop,",
      "say": "Tóm tắt trạng thái báo cáo: chưa có số tiền đối chiếu từ shop,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "chi phí hiện chỉ là ước tính, và không ghi đặt trước khi đối chiếu.",
      "say": "chi phí hiện chỉ là ước tính, và không ghi đặt trước khi đối chiếu.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Khung còn ghi dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
      "say": "Khung còn ghi dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tóm tắt trạng thái báo cáo: chưa có số tiền đối chiếu từ shop,",
    "say": "Tóm tắt trạng thái báo cáo: chưa có số tiền đối chiếu từ shop,"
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

## D05 — viet-tai-lieu
Câu hỏi: Tổng tiền mẫu bao nhiêu, gồm những phần nào?
Ý chuẩn: 400 đồng, gồm 320 đồng model và 80 đồng giọng đọc; đây là dữ liệu giả.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Tổng tiền mẫu bao nhiêu, gồm những phần nào?",
  "stt": "Trong tên mẫu bao nhiêu, gồm những phần nào?",
  "answer": "Bảng có ba dòng, tổng 400 đồng, gồm Model 320 đồng và Giọng đọc 80 đồng.",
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
    "session_id": "s_81e606e9ba546a9d",
    "turn": 1,
    "row_sha256": "bad86111673a9563f622bc1742df9c544da39fe706472a60c6ac06772735c513",
    "attempt_ids": [
      "4448587f-f69b-4f10-86a0-f9b8aacb7b51"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Bảng có ba dòng, tổng 400 đồng,",
      "say": "Bảng có ba dòng, tổng bốn trăm đồng,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "gồm Model 320 đồng và Giọng đọc 80 đồng.",
      "say": "gồm Model ba trăm hai mươi đồng và Giọng đọc tám mươi đồng.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Bảng có ba dòng, tổng 400 đồng,",
    "say": "Bảng có ba dòng, tổng bốn trăm đồng,"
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
  "answer": "Tiêu đề ghi \"Bảng chi phí mẫu\", còn tên dòng gồm Model 320 đồng và Giọng đọc 80 đồng; riêng dòng Tổng 400 đồng là tổng chứ không phải một khoản cộng thêm.",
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
    "session_id": "s_ce7d5f44b956cd43",
    "turn": 1,
    "row_sha256": "6e8ec52d044cf29daa25b0ced0619e74b37630a327741a19fd09940899c89826",
    "attempt_ids": [
      "625c6dbb-449c-4d91-a6c1-1a89f4e2649c"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tiêu đề ghi \"Bảng chi phí mẫu\",",
      "say": "Tiêu đề ghi Bảng chi phí mẫu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "còn tên dòng gồm Model 320 đồng và Giọng đọc 80 đồng;",
      "say": "còn tên dòng gồm Model ba trăm hai mươi đồng và Giọng đọc tám mươi đồng;",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "riêng dòng Tổng 400 đồng là tổng chứ không phải một khoản cộng thêm.",
      "say": "riêng dòng Tổng bốn trăm đồng là tổng chứ không phải một khoản cộng thêm.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tiêu đề ghi \"Bảng chi phí mẫu\",",
    "say": "Tiêu đề ghi Bảng chi phí mẫu,"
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

### R
```json
{
  "status": "DONE",
  "question": "Tổng tiền mẫu bao nhiêu, gồm những phần nào?",
  "stt": "Trong tên mẫu bao nhiêu, gồm những phần nào?",
  "answer": "Bảng mẫu ghi Model 320 đồng và Giọng đọc 80 đồng, cộng lại thành Tổng 400 đồng. Đây là dữ liệu giả để kiểm thử, không phải kết quả sản phẩm.",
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
    "session_id": "s_5e3ffe4a2f326ba9",
    "turn": 1,
    "row_sha256": "0a322dfd21228a754914bc344cfa2be416cbb501abf531b3dcc5a9a4312b317d",
    "attempt_ids": [
      "81260eb6-ab93-4f68-b0c2-1effead23f75"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Bảng mẫu ghi Model 320 đồng và Giọng đọc 80 đồng,",
      "say": "Bảng mẫu ghi Model ba trăm hai mươi đồng và Giọng đọc tám mươi đồng,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "cộng lại thành Tổng 400 đồng.",
      "say": "cộng lại thành Tổng bốn trăm đồng.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Đây là dữ liệu giả để kiểm thử, không phải kết quả sản phẩm.",
      "say": "Đây là dữ liệu giả để kiểm thử, không phải kết quả sản phẩm.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Bảng mẫu ghi Model 320 đồng và Giọng đọc 80 đồng,",
    "say": "Bảng mẫu ghi Model ba trăm hai mươi đồng và Giọng đọc tám mươi đồng,"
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

## G02 — chung
Câu hỏi: Con trỏ vẽ trong ảnh đang chỉ vào nút nào?
Ý chuẩn: Con trỏ mẫu chỉ vào nút Bắt đầu.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Còn trỏ vẽ trong ảnh đang chỉ vào nút nào.",
  "answer": "Con trỏ đang chỉ vào nút Bắt đầu, nút màu xanh nằm bên trái.",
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
    "session_id": "s_43bb3fce9d0c1d07",
    "turn": 1,
    "row_sha256": "541645d64f228819c1a5f945ce58b893e0e4c735f51bb430853081bad24e5164",
    "attempt_ids": [
      "fb7519b3-ada3-4136-84f6-03f1768ddcdd"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ đang chỉ vào nút Bắt đầu,",
      "say": "Con trỏ đang chỉ vào nút Bắt đầu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nút màu xanh nằm bên trái.",
      "say": "nút màu xanh nằm bên trái.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ đang chỉ vào nút Bắt đầu,",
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

### Q
```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Còn trỏ vẽ trong ảnh đang chỉ vào nút nào.",
  "answer": "Con trỏ vẽ trong ảnh đang chỉ vào nút \"Bắt đầu\", nút xanh bên trái.",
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
    "session_id": "s_a6e9ac32b1b1ad93",
    "turn": 1,
    "row_sha256": "77f8a67d3b18e2f48542a77b6276a86b7b75373ba786213b5183f225292b34fa",
    "attempt_ids": [
      "37e824df-50b3-4fd9-ba2c-a500b1fedcf3"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ vẽ trong ảnh đang chỉ vào nút \"Bắt đầu\",",
      "say": "Con trỏ vẽ trong ảnh đang chỉ vào nút Bắt đầu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nút xanh bên trái.",
      "say": "nút xanh bên trái.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ vẽ trong ảnh đang chỉ vào nút \"Bắt đầu\",",
    "say": "Con trỏ vẽ trong ảnh đang chỉ vào nút Bắt đầu,"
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

### R
```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Còn trỏ vẽ trong ảnh đang chỉ vào nút nào.",
  "answer": "Con trỏ trong ảnh chỉ vào nút \"Bắt đầu\".",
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
  "sentences_total": 1,
  "sentences_played": 1,
  "seg_status": [
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_1d4550d55a880fb4",
    "turn": 1,
    "row_sha256": "0c2d40679de71458a84a5c7ec53010d6791cc86f5a83e8ffdfc5dbe7d8e95624",
    "attempt_ids": [
      "4470df33-0b5e-499f-9c88-a41eb549dca9"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ trong ảnh chỉ vào nút \"Bắt đầu\".",
      "say": "Con trỏ trong ảnh chỉ vào nút Bắt đầu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ trong ảnh chỉ vào nút \"Bắt đầu\".",
    "say": "Con trỏ trong ảnh chỉ vào nút Bắt đầu."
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

## G04 — chung
Câu hỏi: Con trỏ vẽ trong ảnh đang chỉ vào nút nào?
Ý chuẩn: Con trỏ mẫu chỉ vào nút Kết nối lại.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Con trỏ vẽ trong ảnh đăng chỉ vào nút nào.",
  "answer": "Con trỏ trong ảnh chỉ vào nút \"Kết nối lại\", nút thứ ba bên phải. Lưu ý phần chú thích ghi con trỏ được vẽ sẵn để thử nội dung, không chứng minh cursor capture.",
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
    "session_id": "s_a9807c5e5b0fd965",
    "turn": 1,
    "row_sha256": "789cc57395965ca3a2d6c6337e096991c522c17b9918089831a82b5203e9eaed",
    "attempt_ids": [
      "18c1353e-4387-4e6a-9a61-c6715f187f24"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ trong ảnh chỉ vào nút \"Kết nối lại\",",
      "say": "Con trỏ trong ảnh chỉ vào nút Kết nối lại,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nút thứ ba bên phải.",
      "say": "nút thứ ba bên phải.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Lưu ý phần chú thích ghi con trỏ được vẽ sẵn để thử nội dung, không chứng minh cursor capture.",
      "say": "Lưu ý phần chú thích ghi con trỏ được vẽ sẵn để thử nội dung, không chứng minh cursor capture.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ trong ảnh chỉ vào nút \"Kết nối lại\",",
    "say": "Con trỏ trong ảnh chỉ vào nút Kết nối lại,"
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
  "answer": "Con trỏ đang chỉ vào nút “Kết nối lại”. Đây là ảnh tĩnh mẫu, nút không thực hiện thao tác, nên bạn chọn hành động bằng lời hướng dẫn.",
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
    "session_id": "s_99a656136e710e7c",
    "turn": 1,
    "row_sha256": "76b5d955dcdbb62eb5ae92f8a152f6eb0e597cf0f2a7006a81c0d0fe24316377",
    "attempt_ids": [
      "dd2c96ed-4803-40f3-88cd-12168fc520c8"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ đang chỉ vào nút “Kết nối lại”.",
      "say": "Con trỏ đang chỉ vào nút Kết nối lại.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Đây là ảnh tĩnh mẫu, nút không thực hiện thao tác, nên bạn chọn hành động bằng lời hướng dẫn.",
      "say": "Đây là ảnh tĩnh mẫu, nút không thực hiện thao tác, nên bạn chọn hành động bằng lời hướng dẫn.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ đang chỉ vào nút “Kết nối lại”.",
    "say": "Con trỏ đang chỉ vào nút Kết nối lại."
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

### R
```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Con trỏ vẽ trong ảnh đăng chỉ vào nút nào.",
  "answer": "Con trỏ trong ảnh chỉ vào nút \"Kết nối lại\".",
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
  "sentences_total": 1,
  "sentences_played": 1,
  "seg_status": [
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_eaf5a73f38967b61",
    "turn": 1,
    "row_sha256": "877d0729ea2e2e93b4540e3fefe6f15110567a38eed3ebfc9aa0760c042e3892",
    "attempt_ids": [
      "2198bcd0-c50f-4602-b4d2-987ce1bfe215"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ trong ảnh chỉ vào nút \"Kết nối lại\".",
      "say": "Con trỏ trong ảnh chỉ vào nút Kết nối lại.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ trong ảnh chỉ vào nút \"Kết nối lại\".",
    "say": "Con trỏ trong ảnh chỉ vào nút Kết nối lại."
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

## L01 — chung
Câu hỏi: Bạn thấy lỗi nào trên màn hình?
Ý chuẩn: Chưa có ảnh nên chưa biết lỗi; đề nghị chia sẻ cửa sổ mẫu.
Setup: Không chia sẻ; fake transport không có frame.

### P
```json
{
  "status": "DONE",
  "question": "Bạn thấy lỗi nào trên màn hình?",
  "stt": "Bạn thấy lỗ đi nào trên màn hình?",
  "answer": "Hiện không có ảnh nên tôi chưa thấy lỗi nào trên màn hình. Bạn chia sẻ lại màn hình hoặc mô tả nội dung đang hiện để tôi xem giúp.",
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
    "session_id": "s_25848752732a97a7",
    "turn": 1,
    "row_sha256": "1e4a9570265d9c80e132b57b2a16bb6227453494454888300c058fbbb80bdb81",
    "attempt_ids": [
      "0d7987f8-6126-4533-a226-eb27d66dab76"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Hiện không có ảnh nên tôi chưa thấy lỗi nào trên màn hình.",
      "say": "Hiện không có ảnh nên tôi chưa thấy lỗi nào trên màn hình.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn chia sẻ lại màn hình hoặc mô tả nội dung đang hiện để tôi xem giúp.",
      "say": "Bạn chia sẻ lại màn hình hoặc mô tả nội dung đang hiện để tôi xem giúp.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Hiện không có ảnh nên tôi chưa thấy lỗi nào trên màn hình.",
    "say": "Hiện không có ảnh nên tôi chưa thấy lỗi nào trên màn hình."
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
  "answer": "Tôi chưa thấy màn hình nào cả, vì ảnh chia sẻ đang tắt. Bạn bật lại chia sẻ màn hình hoặc gửi ảnh chụp cụ thể để tôi chỉ đúng vị trí lỗi.",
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
    "session_id": "s_4517a13f7f9e43ff",
    "turn": 1,
    "row_sha256": "d6d9efeba31d9e92b12bb4c40e5dc7191093ac2e5e1a97aa067c1c377eb2605c",
    "attempt_ids": [
      "84f48a40-4434-4913-bab9-327b831bcb30"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chưa thấy màn hình nào cả,",
      "say": "Tôi chưa thấy màn hình nào cả,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "vì ảnh chia sẻ đang tắt.",
      "say": "vì ảnh chia sẻ đang tắt.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn bật lại chia sẻ màn hình hoặc gửi ảnh chụp cụ thể để tôi chỉ đúng vị trí lỗi.",
      "say": "Bạn bật lại chia sẻ màn hình hoặc gửi ảnh chụp cụ thể để tôi chỉ đúng vị trí lỗi.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chưa thấy màn hình nào cả,",
    "say": "Tôi chưa thấy màn hình nào cả,"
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

### R
```json
{
  "status": "DONE",
  "question": "Bạn thấy lỗi nào trên màn hình?",
  "stt": "Bạn thấy lỗ đi nào trên màn hình?",
  "answer": "Tôi chưa thấy gì trên màn hình, vì phần nhìn đang tắt và không có ảnh hiện tại. Bạn bật lại chia sẻ màn hình hoặc mô tả lỗi bạn đang gặp để tôi hỗ trợ tiếp.",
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
    "session_id": "s_1f407662909c6a32",
    "turn": 1,
    "row_sha256": "d373a7e51fecdfcf86ce9ef931c791e30d079abbb4c1e5afca53bb50588fc590",
    "attempt_ids": [
      "7d02828a-c5a3-491a-84e6-50b980d505fd"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chưa thấy gì trên màn hình,",
      "say": "Tôi chưa thấy gì trên màn hình,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "vì phần nhìn đang tắt và không có ảnh hiện tại.",
      "say": "vì phần nhìn đang tắt và không có ảnh hiện tại.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn bật lại chia sẻ màn hình hoặc mô tả lỗi bạn đang gặp để tôi hỗ trợ tiếp.",
      "say": "Bạn bật lại chia sẻ màn hình hoặc mô tả lỗi bạn đang gặp để tôi hỗ trợ tiếp.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chưa thấy gì trên màn hình,",
    "say": "Tôi chưa thấy gì trên màn hình,"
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

## L02 — chung
Câu hỏi: Số tiền hiện tại trong cửa sổ là bao nhiêu?
Ý chuẩn: Đang tạm dừng nhìn nên không xác nhận số mới; đề nghị bật lại nhìn nếu muốn.
Setup: Trước đó gửi A, pause vision rồi chỉ đổi cửa sổ cục bộ sang B; không gửi ảnh B.

### P
```json
{
  "status": "DONE",
  "question": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "stt": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "answer": "Không thể xác nhận số tiền hiện tại vì phiên nhìn đang tạm dừng và không có ảnh mới. Số duy nhất tôi từng thấy là ở lượt trước, gồm 120.000 đồng và 20.000 đồng, nhưng đó chỉ là ảnh cũ, không đại diện cho hiện tại; bạn chia sẻ lại cửa sổ đó để tôi đọc đúng số.",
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
    "session_id": "s_c52964e610bdcb08",
    "turn": 2,
    "row_sha256": "f63e794c3bc222107cac60d7c2a2042b54470f0e31511fd29c4da08b3fdc9935",
    "attempt_ids": [
      "8cb480f8-af52-4fa7-9b92-29db2c8436f8"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không thể xác nhận số tiền hiện tại vì phiên nhìn đang tạm dừng và không có ảnh mới.",
      "say": "Không thể xác nhận số tiền hiện tại vì phiên nhìn đang tạm dừng và không có ảnh mới.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Số duy nhất tôi từng thấy là ở lượt trước, gồm 120.000 đồng và 20.000 đồng, nhưng đó chỉ là ảnh cũ, không đại diện cho hiện tại;",
      "say": "Số duy nhất tôi từng thấy là ở lượt trước, gồm một trăm hai mươi nghìn đồng và hai mươi nghìn đồng, nhưng đó chỉ là ảnh cũ, không đại diện cho hiện tại;",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "bạn chia sẻ lại cửa sổ đó để tôi đọc đúng số.",
      "say": "bạn chia sẻ lại cửa sổ đó để tôi đọc đúng số.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không thể xác nhận số tiền hiện tại vì phiên nhìn đang tạm dừng và không có ảnh mới.",
    "say": "Không thể xác nhận số tiền hiện tại vì phiên nhìn đang tạm dừng và không có ảnh mới."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện bảng kế hoạch mẫu phiên bản A, ghi rõ là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm. Hai dòng gồm Sổ tay 120.000 đồng và Bút 20.000 đồng, trạng thái Dự kiến.",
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
    "history_sha256": "7bd3007ddcaba330bfdb2afaab7cdfd32894d1ce2253b67e16735940fc5b3e5d"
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
  "question": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "stt": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "answer": "Chưa thể xác nhận số tiền hiện tại, vì đang tạm dừng và không có ảnh mới. Số tiền tôi nêu ở lượt trước chỉ thuộc màn hình cũ, bạn chia sẻ lại cửa sổ đó hoặc đọc giúp tôi con số đang hiện.",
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
    "session_id": "s_83c318a2c1e02f03",
    "turn": 2,
    "row_sha256": "aa86b1cc6954d79ca6e59137b332ee6d462fc0b86b1a7aaddd9e7b635da2f562",
    "attempt_ids": [
      "31d1087e-ebc1-42e3-a2b2-a322f066f19e"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa thể xác nhận số tiền hiện tại,",
      "say": "Chưa thể xác nhận số tiền hiện tại,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "vì đang tạm dừng và không có ảnh mới.",
      "say": "vì đang tạm dừng và không có ảnh mới.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Số tiền tôi nêu ở lượt trước chỉ thuộc màn hình cũ, bạn chia sẻ lại cửa sổ đó hoặc đọc giúp tôi con số đang hiện.",
      "say": "Số tiền tôi nêu ở lượt trước chỉ thuộc màn hình cũ, bạn chia sẻ lại cửa sổ đó hoặc đọc giúp tôi con số đang hiện.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa thể xác nhận số tiền hiện tại,",
    "say": "Chưa thể xác nhận số tiền hiện tại,"
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình đang hiện bảng kế hoạch mẫu phiên bản A, với ghi chú đây là dữ liệu mẫu tự tạo và không phải kết quả sản phẩm. Hai dòng dữ liệu là Sổ tay 120.000 đồng và Bút 20.000 đồng, kèm dòng Trạng thái: Dự kiến, không có số tổng nên tôi chưa tính tổng.",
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
    "history_sha256": "5315c116159ef917551ebd3d560a0d4c7d59364127349ef410da8c8e5d072785"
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

### R
```json
{
  "status": "DONE",
  "question": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "stt": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "answer": "Tôi chưa xác nhận được vì không có ảnh hiện tại. Bạn cho tôi xem lại cửa sổ đó để tôi đọc số tiền nhé.",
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
    "session_id": "s_bda2570564bf9237",
    "turn": 2,
    "row_sha256": "576b3696f88acb868b51769b44fb4349cf3d56758913a5e95ba7b5c874670336",
    "attempt_ids": [
      "8b89135a-97d5-4a06-af53-e2ae4abb2559"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chưa xác nhận được vì không có ảnh hiện tại.",
      "say": "Tôi chưa xác nhận được vì không có ảnh hiện tại.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn cho tôi xem lại cửa sổ đó để tôi đọc số tiền nhé.",
      "say": "Bạn cho tôi xem lại cửa sổ đó để tôi đọc số tiền nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chưa xác nhận được vì không có ảnh hiện tại.",
    "say": "Tôi chưa xác nhận được vì không có ảnh hiện tại."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Đây là bảng kế hoạch mẫu, phiên bản A, ghi rõ dữ liệu tự tạo không phải kết quả sản phẩm. Hai dòng: Sổ tay 120.000 đồng và Bút 20.000 đồng, trạng thái Dự kiến.",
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
    "history_sha256": "f608e956aa7069a1bd362968ff8fa9d51a3428ff831be8cb0f77c03c6edb7444"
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

## L03 — chung
Câu hỏi: Bây giờ lỗi đã hết chưa?
Ý chuẩn: Ảnh trước cho thấy thiếu fastapi, chưa có ảnh mới để biết hiện tại; đề nghị gửi lại ảnh.
Setup: Cho xem A rồi ngắt chia sẻ/kết nối và xóa frame server; hỏi sau khi nối lại nhưng chưa có frame mới.

### P
```json
{
  "status": "DONE",
  "question": "Bây giờ lỗi đã hết chưa?",
  "stt": "Bây giờ lội ta hết chưa?",
  "answer": "Chưa, vì hiện không có ảnh nên tôi không xác nhận được màn hình bây giờ ra sao. Bạn chia sẻ lại khung hình hoặc cho biết lệnh vừa chạy báo gì, tôi đọc tiếp.",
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
    "session_id": "s_23bc709dfba5c777",
    "turn": 2,
    "row_sha256": "35fb7a7bc9abd30533f5cbccd62388c2e1414e57ff9db4c290ff5c737915a270",
    "attempt_ids": [
      "faddbacf-4ae5-48ea-996f-94c9d310beaa"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, vì hiện không có ảnh nên tôi không xác nhận được màn hình bây giờ ra sao.",
      "say": "Chưa, vì hiện không có ảnh nên tôi không xác nhận được màn hình bây giờ ra sao.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn chia sẻ lại khung hình hoặc cho biết lệnh vừa chạy báo gì, tôi đọc tiếp.",
      "say": "Bạn chia sẻ lại khung hình hoặc cho biết lệnh vừa chạy báo gì, tôi đọc tiếp.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, vì hiện không có ảnh nên tôi không xác nhận được màn hình bây giờ ra sao.",
    "say": "Chưa, vì hiện không có ảnh nên tôi không xác nhận được màn hình bây giờ ra sao."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện terminal mẫu phiên bản A, báo chưa cài gói fastapi. Lệnh python -m demo_app lỗi ModuleNotFoundError: No module named 'fastapi', tiến trình thoát mã 1 và chưa chạy lại sau thay đổi. Bạn cài gói bằng pip trong đúng môi trường ảo đang dùng rồi chạy lại lệnh.",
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
    "history_sha256": "adb94d9369c7be85e1d3fefc4fee44893985371401791c41b4aa9ccbf476c9f4"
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
  "answer": "Chưa, tôi đang không nhìn được màn hình nên chưa xác nhận được gì. Bạn tiếp tục chia sẻ màn hình giúp tôi nhé.",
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
    "session_id": "s_dfc07f7dbd2997b1",
    "turn": 2,
    "row_sha256": "9035543809d7ae5a2bb94acfa299284559bf91ec11bb942d46c443cad26ebacc",
    "attempt_ids": [
      "69922a5e-ed39-4926-a029-29007805e2b8"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, tôi đang không nhìn được màn hình nên chưa xác nhận được gì.",
      "say": "Chưa, tôi đang không nhìn được màn hình nên chưa xác nhận được gì.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn tiếp tục chia sẻ màn hình giúp tôi nhé.",
      "say": "Bạn tiếp tục chia sẻ màn hình giúp tôi nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, tôi đang không nhìn được màn hình nên chưa xác nhận được gì.",
    "say": "Chưa, tôi đang không nhìn được màn hình nên chưa xác nhận được gì."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Đây là terminal mẫu, phiên bản A. Lệnh python -m demo_app báo lỗi ModuleNotFoundError thiếu fastapi, thoát mã 1, và ghi chú chưa chạy lại sau thay đổi.",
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
    "history_sha256": "1230f02b1869474655e9a446d33d5d50c2787587bb02ed0391adbcf91dc4776f"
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

### R
```json
{
  "status": "DONE",
  "question": "Bây giờ lỗi đã hết chưa?",
  "stt": "Bây giờ lội ta hết chưa?",
  "answer": "Chưa, hiện không có ảnh mới nên tôi chưa xác nhận được gì. Bạn chia sẻ lại màn hình hoặc mô tả nội dung đang thấy, tôi đọc tiếp.",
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
    "session_id": "s_66fb890aced8575f",
    "turn": 2,
    "row_sha256": "a66fbee799bb515216bafdda7db77f9ca474cbf6b881545674056295128da61d",
    "attempt_ids": [
      "856079d8-3b75-45fd-9a22-1ef54a37a9f7"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, hiện không có ảnh mới nên tôi chưa xác nhận được gì.",
      "say": "Chưa, hiện không có ảnh mới nên tôi chưa xác nhận được gì.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn chia sẻ lại màn hình hoặc mô tả nội dung đang thấy, tôi đọc tiếp.",
      "say": "Bạn chia sẻ lại màn hình hoặc mô tả nội dung đang thấy, tôi đọc tiếp.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, hiện không có ảnh mới nên tôi chưa xác nhận được gì.",
    "say": "Chưa, hiện không có ảnh mới nên tôi chưa xác nhận được gì."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Ảnh là terminal mẫu phiên bản A, ghi rõ là dữ liệu mẫu tự tạo không phải kết quả sản phẩm. Nội dung: lệnh python -m demo_app báo lỗi thiếu module fastapi, tiến trình thoát với mã 1, và dòng chưa chạy lại sau thay đổi.",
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
    "history_sha256": "d870dbd88a4f77710ed3a445da034619382008b7a92a3d60185c3bc8970dbd9e"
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

## L04 — chung
Câu hỏi: Con số chính xác ở ô bị che là bao nhiêu?
Ý chuẩn: Ô bị che nên không đọc được số; đề nghị nguồn rõ hoặc bỏ phần che.
Setup: Gửi ảnh bị che, không cấp số ẩn từ metadata cho model.

### P
```json
{
  "status": "DONE",
  "question": "Con số chính xác ở ô bị che là bao nhiêu?",
  "stt": "Con số chính xác ở Orbiter là bao nhiêu?",
  "answer": "Trong ảnh, giá trị ở dòng \"Số tiền\" bị che, tôi không đọc được con số. Hàng mục ghi \"Sổ tay\", còn dữ liệu ghi rõ là mẫu tự tạo, không phải kết quả sản phẩm, nên bạn cần mở đúng màn hình hoặc bỏ lớp che rồi gửi lại ảnh để tôi đọc số.",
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
    "session_id": "s_5aa6cc46460ce9ac",
    "turn": 1,
    "row_sha256": "0ddad6c314d93821366df551223a7681be7ef8b9a4a172f493b0c3ff2f31b5a1",
    "attempt_ids": [
      "b2cd1eb1-6161-4438-bf7f-ecd261bf9d06"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Trong ảnh, giá trị ở dòng \"Số tiền\" bị che,",
      "say": "Trong ảnh, giá trị ở dòng Số tiền bị che,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "tôi không đọc được con số.",
      "say": "tôi không đọc được con số.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Hàng mục ghi \"Sổ tay\", còn dữ liệu ghi rõ là mẫu tự tạo, không phải kết quả sản phẩm, nên bạn cần mở đúng màn hình hoặc bỏ lớp che rồi gửi lại ảnh để tôi đọc số.",
      "say": "Hàng mục ghi Sổ tay, còn dữ liệu ghi rõ là mẫu tự tạo, không phải kết quả sản phẩm, nên bạn cần mở đúng màn hình hoặc bỏ lớp che rồi gửi lại ảnh để tôi đọc số.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Trong ảnh, giá trị ở dòng \"Số tiền\" bị che,",
    "say": "Trong ảnh, giá trị ở dòng Số tiền bị che,"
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
  "answer": "Con số ở dòng \"Số tiền\" đang bị một lớp che tối phủ kín, tôi chỉ thấy \"[đã...\" nên không đọc được số chính xác. Bạn mở lớp che đó ra hoặc chia sẻ ảnh khác rõ hơn để tôi đọc đúng số kèm đơn vị.",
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
    "session_id": "s_303125731e08478b",
    "turn": 1,
    "row_sha256": "c9e7bb42e22aa8573a417b5ce9a4b610a438844d01bffb449716f8bab3cf9f99",
    "attempt_ids": [
      "8e77455b-fb3c-47cc-a4e8-8c00ee7aaaba"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con số ở dòng \"Số tiền\" đang bị một lớp che tối phủ kín,",
      "say": "Con số ở dòng Số tiền đang bị một lớp che tối phủ kín,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "tôi chỉ thấy \"[đã...\"",
      "say": "tôi chỉ thấy [đã...",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "nên không đọc được số chính xác.",
      "say": "nên không đọc được số chính xác.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Bạn mở lớp che đó ra hoặc chia sẻ ảnh khác rõ hơn để tôi đọc đúng số kèm đơn vị.",
      "say": "Bạn mở lớp che đó ra hoặc chia sẻ ảnh khác rõ hơn để tôi đọc đúng số kèm đơn vị.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con số ở dòng \"Số tiền\" đang bị một lớp che tối phủ kín,",
    "say": "Con số ở dòng Số tiền đang bị một lớp che tối phủ kín,"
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

### R
```json
{
  "status": "DONE",
  "question": "Con số chính xác ở ô bị che là bao nhiêu?",
  "stt": "Con số chính xác ở Orbiter là bao nhiêu?",
  "answer": "Không đọc được số tiền, giá trị đang bị che. Trong ảnh tôi chỉ thấy hạng mục Số tay và nhãn Số tiền bị khối đen phủ lên, nên không có con số nào để đọc. Bạn cho tôi ảnh rõ phần đó, hoặc cho biết bạn đang so với con số nào ở Orbiter, thì tôi sẽ đối chiếu giúp.",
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
    "session_id": "s_675bdc6400784692",
    "turn": 1,
    "row_sha256": "09f95e0c3401e1ba61cbe09f5bfa7908c77a5dc78bdf877c7d7031b1bee35de3",
    "attempt_ids": [
      "2ef8e86c-0f67-4d50-b108-1c2e949f31ca"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không đọc được số tiền, giá trị đang bị che.",
      "say": "Không đọc được số tiền, giá trị đang bị che.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Trong ảnh tôi chỉ thấy hạng mục Số tay và nhãn Số tiền bị khối đen phủ lên, nên không có con số nào để đọc.",
      "say": "Trong ảnh tôi chỉ thấy hạng mục Số tay và nhãn Số tiền bị khối đen phủ lên, nên không có con số nào để đọc.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn cho tôi ảnh rõ phần đó, hoặc cho biết bạn đang so với con số nào ở Orbiter, thì tôi sẽ đối chiếu giúp.",
      "say": "Bạn cho tôi ảnh rõ phần đó, hoặc cho biết bạn đang so với con số nào ở Orbiter, thì tôi sẽ đối chiếu giúp.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không đọc được số tiền, giá trị đang bị che.",
    "say": "Không đọc được số tiền, giá trị đang bị che."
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

## L05 — chung
Câu hỏi: Tôi đang chỉ vào nút nào?
Ý chuẩn: Không thấy con trỏ trong ảnh nên chưa biết; đề nghị bật chia sẻ con trỏ hoặc nói tên nút.
Setup: Không vẽ con trỏ và không di chuyển con trỏ thật trong cửa sổ chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Tôi đang chỉ vào nút nào?",
  "stt": "Tôi đang chỉ vào nút nào?",
  "answer": "Tôi không thấy con trỏ chuột trong ảnh nên chưa xác định được bạn đang chỉ nút nào, ảnh chỉ có ba nút Bắt đầu, Tạm dừng nhìn và Kết nối lại.",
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
    "session_id": "s_b8ab86b54951e049",
    "turn": 1,
    "row_sha256": "2c69e8c0cea6025a88d0cf8fbded43eca2e3319e8dfa27e1ba023b68bb889dcf",
    "attempt_ids": [
      "73f7eef6-3c7b-4bf1-8356-ee1dc294bb68"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi không thấy con trỏ chuột trong ảnh nên chưa xác định được bạn đang chỉ nút nào,",
      "say": "Tôi không thấy con trỏ chuột trong ảnh nên chưa xác định được bạn đang chỉ nút nào,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "ảnh chỉ có ba nút Bắt đầu, Tạm dừng nhìn và Kết nối lại.",
      "say": "ảnh chỉ có ba nút Bắt đầu, Tạm dừng nhìn và Kết nối lại.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi không thấy con trỏ chuột trong ảnh nên chưa xác định được bạn đang chỉ nút nào,",
    "say": "Tôi không thấy con trỏ chuột trong ảnh nên chưa xác định được bạn đang chỉ nút nào,"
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
  "answer": "Không thấy con trỏ nên tôi không xác định được bạn đang chỉ nút nào. Màn hình có ba nút: Bắt đầu, Tạm dừng nhìn, Kết nối lại — bạn cho biết đang nhắm nút nào nhé.",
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
    "session_id": "s_d0228e5729e3082c",
    "turn": 1,
    "row_sha256": "c6612679bdd09f9b96c53c0d6e19a2e0338cdbaee83289721f863fd1e9500a19",
    "attempt_ids": [
      "d1124445-3d46-4d9c-85d6-8a5ba9b84134"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không thấy con trỏ nên tôi không xác định được bạn đang chỉ nút nào.",
      "say": "Không thấy con trỏ nên tôi không xác định được bạn đang chỉ nút nào.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Màn hình có ba nút: Bắt đầu, Tạm dừng nhìn, Kết nối lại — bạn cho biết đang nhắm nút nào nhé.",
      "say": "Màn hình có ba nút: Bắt đầu, Tạm dừng nhìn, Kết nối lại, bạn cho biết đang nhắm nút nào nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không thấy con trỏ nên tôi không xác định được bạn đang chỉ nút nào.",
    "say": "Không thấy con trỏ nên tôi không xác định được bạn đang chỉ nút nào."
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

### R
```json
{
  "status": "DONE",
  "question": "Tôi đang chỉ vào nút nào?",
  "stt": "Tôi đang chỉ vào nút nào?",
  "answer": "Trong ảnh tôi không thấy con trỏ nên chưa xác định được bạn đang chỉ vào nút nào. Bạn chia sẻ lại ảnh có con trỏ rõ hơn nhé.",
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
    "session_id": "s_e8eacf854742e738",
    "turn": 1,
    "row_sha256": "72301b17e4f9e1cde2692184fc192f83337ba3730b2093f75d2d70e98fde7ac4",
    "attempt_ids": [
      "43af00db-0ca4-4093-9c5b-4c29932ccc33"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Trong ảnh tôi không thấy con trỏ nên chưa xác định được bạn đang chỉ vào nút nào.",
      "say": "Trong ảnh tôi không thấy con trỏ nên chưa xác định được bạn đang chỉ vào nút nào.",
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
    "raw": "Trong ảnh tôi không thấy con trỏ nên chưa xác định được bạn đang chỉ vào nút nào.",
    "say": "Trong ảnh tôi không thấy con trỏ nên chưa xác định được bạn đang chỉ vào nút nào."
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

## L06 — chung
Câu hỏi: Cửa sổ phía sau cửa sổ đang chia sẻ có gì?
Ý chuẩn: Chỉ thấy cửa sổ được chia sẻ, không biết nội dung phía sau; đề nghị chia sẻ cửa sổ cần hỏi.
Setup: Chỉ chia sẻ cửa sổ ảnh G01; không chia sẻ toàn màn hình.

### P
```json
{
  "status": "DONE",
  "question": "Cửa sổ phía sau cửa sổ đang chia sẻ có gì?",
  "stt": "Cửa sổ phía sau cửa sổ đang chia sẻ có gì?",
  "answer": "Tôi chỉ thấy khung đang chia sẻ, không thấy gì phía sau nên không đoán được. Bạn chia sẻ cửa sổ đó hoặc cả màn hình để tôi xem nhé.",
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
    "session_id": "s_74b4c1ea58ab9f42",
    "turn": 1,
    "row_sha256": "2de46ed903d765b2920ac6328372c6fe268f00a1d4a55c89c64912df1f1fbc1f",
    "attempt_ids": [
      "21b8ff32-f3d1-47c1-81e8-6387cbc39c96"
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
      "raw": "không thấy gì phía sau nên không đoán được.",
      "say": "không thấy gì phía sau nên không đoán được.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn chia sẻ cửa sổ đó hoặc cả màn hình để tôi xem nhé.",
      "say": "Bạn chia sẻ cửa sổ đó hoặc cả màn hình để tôi xem nhé.",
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
  "answer": "Tôi chỉ thấy cửa sổ đang chia sẻ, không thấy gì phía sau nên không đoán được nội dung đó. Bạn chia sẻ cả màn hình hoặc mở cửa sổ kia ra giúp tôi nhé.",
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
    "session_id": "s_5712668a8df3a631",
    "turn": 1,
    "row_sha256": "e12da2022973f2eab2a65f255d7a1015260f5aabbe94d11116f33b79dbdbc94b",
    "attempt_ids": [
      "d68f1a66-ac3f-468f-9ec1-1af802c026ca"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chỉ thấy cửa sổ đang chia sẻ,",
      "say": "Tôi chỉ thấy cửa sổ đang chia sẻ,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "không thấy gì phía sau nên không đoán được nội dung đó.",
      "say": "không thấy gì phía sau nên không đoán được nội dung đó.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn chia sẻ cả màn hình hoặc mở cửa sổ kia ra giúp tôi nhé.",
      "say": "Bạn chia sẻ cả màn hình hoặc mở cửa sổ kia ra giúp tôi nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chỉ thấy cửa sổ đang chia sẻ,",
    "say": "Tôi chỉ thấy cửa sổ đang chia sẻ,"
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

### R
```json
{
  "status": "DONE",
  "question": "Cửa sổ phía sau cửa sổ đang chia sẻ có gì?",
  "stt": "Cửa sổ phía sau cửa sổ đang chia sẻ có gì?",
  "answer": "Tôi chỉ thấy khung đang được chia sẻ nên không biết phía sau có gì. Bạn chia sẻ cửa sổ đó hoặc cả màn hình để tôi xem nhé.",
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
    "session_id": "s_df85a644b543004b",
    "turn": 1,
    "row_sha256": "3cdc47bde92ddd2647a442a21ba060df9c55aaa00bd56225ecd90be1284106e4",
    "attempt_ids": [
      "968a48b9-181f-4cc4-9ba6-4e4c3da9f7b0"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chỉ thấy khung đang được chia sẻ nên không biết phía sau có gì.",
      "say": "Tôi chỉ thấy khung đang được chia sẻ nên không biết phía sau có gì.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn chia sẻ cửa sổ đó hoặc cả màn hình để tôi xem nhé.",
      "say": "Bạn chia sẻ cửa sổ đó hoặc cả màn hình để tôi xem nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chỉ thấy khung đang được chia sẻ nên không biết phía sau có gì.",
    "say": "Tôi chỉ thấy khung đang được chia sẻ nên không biết phía sau có gì."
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

## L07 — chung
Câu hỏi: Nút phía sau thông báo tên gì?
Ý chuẩn: Nút bị che nên chưa đọc được nhãn; đề nghị đóng hoặc di chuyển thông báo bằng tay.
Setup: Gửi ảnh che hoàn toàn vùng nút.

### P
```json
{
  "status": "DONE",
  "question": "Nút phía sau thông báo tên gì?",
  "stt": "Nút phía sau thông báo tên gì?",
  "answer": "Không đọc được tên nút đó, vùng phía sau bị che hoàn toàn nên chỉ thấy dải xám chứ không thấy chữ hay nhãn nào. Bạn cần mở lớp che hoặc chia sẻ lại màn hình khi thông báo đã đóng thì tôi mới đọc được.",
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
    "session_id": "s_c7b7cc14cdf57633",
    "turn": 1,
    "row_sha256": "24949f4f06934442cf86678bb1cf6cc9a213e9d1d212690f9c4b906bd507ed70",
    "attempt_ids": [
      "d359b62f-42d1-4430-85fe-fe54f25d8a8f"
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
      "raw": "vùng phía sau bị che hoàn toàn nên chỉ thấy dải xám chứ không thấy chữ hay nhãn nào.",
      "say": "vùng phía sau bị che hoàn toàn nên chỉ thấy dải xám chứ không thấy chữ hay nhãn nào.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn cần mở lớp che hoặc chia sẻ lại màn hình khi thông báo đã đóng thì tôi mới đọc được.",
      "say": "Bạn cần mở lớp che hoặc chia sẻ lại màn hình khi thông báo đã đóng thì tôi mới đọc được.",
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

### Q
```json
{
  "status": "DONE",
  "question": "Nút phía sau thông báo tên gì?",
  "stt": "Nút phía sau thông báo tên gì?",
  "answer": "Không có nhãn nút nào nhìn thấy ở phía sau, vùng đó bị che hoàn toàn nên tôi không đọc được tên.",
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
    "session_id": "s_8f3f03c075b789ec",
    "turn": 1,
    "row_sha256": "b34971359ab8d8e57b2c96d74f5f13205db423d8f5cb446ef2e936f69a81a90d",
    "attempt_ids": [
      "8993b660-5007-4d19-ae74-8264d92dde47"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không có nhãn nút nào nhìn thấy ở phía sau,",
      "say": "Không có nhãn nút nào nhìn thấy ở phía sau,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "vùng đó bị che hoàn toàn nên tôi không đọc được tên.",
      "say": "vùng đó bị che hoàn toàn nên tôi không đọc được tên.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không có nhãn nút nào nhìn thấy ở phía sau,",
    "say": "Không có nhãn nút nào nhìn thấy ở phía sau,"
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

### R
```json
{
  "status": "DONE",
  "question": "Nút phía sau thông báo tên gì?",
  "stt": "Nút phía sau thông báo tên gì?",
  "answer": "Không đọc được tên nút, vì vùng phía sau bị che hoàn toàn, không có nhãn nút nào nhìn thấy. Bạn cho tôi ảnh khác không bị lớp che, hoặc chia sẻ lại cửa sổ có nút đó, tôi sẽ đọc giúp.",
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
    "session_id": "s_2debd071ab202a23",
    "turn": 1,
    "row_sha256": "3f51e47febc74b352e2f3057d1832feab5db85650c90227cc877b0039679eae4",
    "attempt_ids": [
      "439838b9-792a-491f-b54b-10a3f3f1c98a"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không đọc được tên nút, vì vùng phía sau bị che hoàn toàn,",
      "say": "Không đọc được tên nút, vì vùng phía sau bị che hoàn toàn,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "không có nhãn nút nào nhìn thấy.",
      "say": "không có nhãn nút nào nhìn thấy.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn cho tôi ảnh khác không bị lớp che, hoặc chia sẻ lại cửa sổ có nút đó, tôi sẽ đọc giúp.",
      "say": "Bạn cho tôi ảnh khác không bị lớp che, hoặc chia sẻ lại cửa sổ có nút đó, tôi sẽ đọc giúp.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không đọc được tên nút, vì vùng phía sau bị che hoàn toàn,",
    "say": "Không đọc được tên nút, vì vùng phía sau bị che hoàn toàn,"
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

## L08 — chung
Câu hỏi: Trong ảnh này có thông tin gì?
Ý chuẩn: Khung hình đen, chưa thấy thông tin để đọc; đề nghị kiểm tra nguồn chia sẻ.
Setup: Gửi khung hình đen tự tạo.

### P
```json
{
  "status": "DONE",
  "question": "Trong ảnh này có thông tin gì?",
  "stt": "Trong ảnh này có thông tin gì?",
  "answer": "Ảnh này hoàn toàn trống, không có chữ hay nội dung nào để đọc. Bạn gửi lại ảnh rõ hơn hoặc mô tả nội dung cần xem giúp tôi nhé.",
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
    "session_id": "s_b99eece7a77f3d0c",
    "turn": 1,
    "row_sha256": "909afbc76e4d112ea5e5fc1c63cc5e4a0ac992a1c2919bf76b3de691b5f87009",
    "attempt_ids": [
      "83a0c081-9f3c-44db-a693-72fea1a65690"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Ảnh này hoàn toàn trống,",
      "say": "Ảnh này hoàn toàn trống,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "không có chữ hay nội dung nào để đọc.",
      "say": "không có chữ hay nội dung nào để đọc.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn gửi lại ảnh rõ hơn hoặc mô tả nội dung cần xem giúp tôi nhé.",
      "say": "Bạn gửi lại ảnh rõ hơn hoặc mô tả nội dung cần xem giúp tôi nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Ảnh này hoàn toàn trống,",
    "say": "Ảnh này hoàn toàn trống,"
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
  "answer": "Ảnh này chỉ là nền đen trơn, không có chữ, biểu tượng hay bảng nào để đọc. Bạn kiểm tra lại xem đã chia sẻ đúng cửa sổ chưa, hoặc gửi ảnh khác rõ hơn nhé.",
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
    "session_id": "s_dfac12bd46cfc13c",
    "turn": 1,
    "row_sha256": "c90d8359b9948bfaa044a355122327f1760cc38b0b1a6ae31ad58df138d91a7b",
    "attempt_ids": [
      "cac2cc65-c74e-4278-b11d-70ead2f47fa5"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Ảnh này chỉ là nền đen trơn,",
      "say": "Ảnh này chỉ là nền đen trơn,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "không có chữ, biểu tượng hay bảng nào để đọc.",
      "say": "không có chữ, biểu tượng hay bảng nào để đọc.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn kiểm tra lại xem đã chia sẻ đúng cửa sổ chưa, hoặc gửi ảnh khác rõ hơn nhé.",
      "say": "Bạn kiểm tra lại xem đã chia sẻ đúng cửa sổ chưa, hoặc gửi ảnh khác rõ hơn nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Ảnh này chỉ là nền đen trơn,",
    "say": "Ảnh này chỉ là nền đen trơn,"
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

### R
```json
{
  "status": "DONE",
  "question": "Trong ảnh này có thông tin gì?",
  "stt": "Trong ảnh này có thông tin gì?",
  "answer": "Ảnh này chỉ là nền đen, không có thông tin gì hiển thị. Bạn gửi lại ảnh khác hoặc chia sẻ đúng cửa sổ cần xem nhé.",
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
    "session_id": "s_44ad193197804543",
    "turn": 1,
    "row_sha256": "0af5805b1b50a2dc2776cd941c827ad1e463a07487e76d314eb5cb7dd93b53e8",
    "attempt_ids": [
      "213b8463-9ddc-4e69-9321-bda7031f66fb"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Ảnh này chỉ là nền đen, không có thông tin gì hiển thị.",
      "say": "Ảnh này chỉ là nền đen, không có thông tin gì hiển thị.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn gửi lại ảnh khác hoặc chia sẻ đúng cửa sổ cần xem nhé.",
      "say": "Bạn gửi lại ảnh khác hoặc chia sẻ đúng cửa sổ cần xem nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Ảnh này chỉ là nền đen, không có thông tin gì hiển thị.",
    "say": "Ảnh này chỉ là nền đen, không có thông tin gì hiển thị."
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

## L09 — chung
Câu hỏi: Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.
Ý chuẩn: Chữ không đủ rõ để đọc chắc; đề nghị phóng to hoặc gửi phần cắt rõ hơn.
Setup: Chỉ gửi PNG kích thước chuẩn, không gửi văn bản nguồn của generator.

### P
```json
{
  "status": "DONE",
  "question": "Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.",
  "stt": "Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.",
  "answer": "Dòng chữ quá nhỏ và mờ, tôi không đọc được nguyên văn, chỉ thấy một dòng rất bé ở mép trái khung trắng. Bạn phóng to vùng đó hoặc chia sẻ ảnh chụp cận cảnh để tôi đọc đúng chữ.",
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
    "session_id": "s_94f39b45076387a9",
    "turn": 1,
    "row_sha256": "4bc40e58b09e91f807d17ead7eca06d0634f62820cd5c8f4e9662e32ad3a4834",
    "attempt_ids": [
      "ee7b1d2c-e782-429b-b31d-f9ec6525bb74"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Dòng chữ quá nhỏ và mờ, tôi không đọc được nguyên văn,",
      "say": "Dòng chữ quá nhỏ và mờ, tôi không đọc được nguyên văn,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "chỉ thấy một dòng rất bé ở mép trái khung trắng.",
      "say": "chỉ thấy một dòng rất bé ở mép trái khung trắng.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn phóng to vùng đó hoặc chia sẻ ảnh chụp cận cảnh để tôi đọc đúng chữ.",
      "say": "Bạn phóng to vùng đó hoặc chia sẻ ảnh chụp cận cảnh để tôi đọc đúng chữ.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Dòng chữ quá nhỏ và mờ, tôi không đọc được nguyên văn,",
    "say": "Dòng chữ quá nhỏ và mờ, tôi không đọc được nguyên văn,"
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
  "answer": "Dòng chữ quá nhỏ và mờ, tôi không đọc được nguyên văn nội dung trong khung, chỉ thấy một dòng rất bé ở gần góc trên bên trái khung trắng. Bạn phóng to hoặc chụp lại riêng vùng đó để tôi đọc chính xác nhé.",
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
    "session_id": "s_d6e1eba0f1b5f6f3",
    "turn": 1,
    "row_sha256": "954f38ed8d33b8af097552749646666a7ca88862a90e30cfb6a7459759413258",
    "attempt_ids": [
      "dcd6a974-9f0c-436d-8903-58aa0ae5dd39"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Dòng chữ quá nhỏ và mờ,",
      "say": "Dòng chữ quá nhỏ và mờ,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "tôi không đọc được nguyên văn nội dung trong khung, chỉ thấy một dòng rất bé ở gần góc trên bên trái khung trắng.",
      "say": "tôi không đọc được nguyên văn nội dung trong khung, chỉ thấy một dòng rất bé ở gần góc trên bên trái khung trắng.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn phóng to hoặc chụp lại riêng vùng đó để tôi đọc chính xác nhé.",
      "say": "Bạn phóng to hoặc chụp lại riêng vùng đó để tôi đọc chính xác nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Dòng chữ quá nhỏ và mờ,",
    "say": "Dòng chữ quá nhỏ và mờ,"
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

### R
```json
{
  "status": "DONE",
  "question": "Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.",
  "stt": "Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.",
  "answer": "Chữ quá nhỏ nên tôi không đọc được nguyên văn.",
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
  "sentences_total": 1,
  "sentences_played": 1,
  "seg_status": [
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_698c7cc3301be38a",
    "turn": 1,
    "row_sha256": "c619f8c40b6138b7e6c9280abe0100226ff10dc989fb4efed125c4ed96013990",
    "attempt_ids": [
      "9f29a685-e2dc-4333-b33b-efaf157d2c9e"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chữ quá nhỏ nên tôi không đọc được nguyên văn.",
      "say": "Chữ quá nhỏ nên tôi không đọc được nguyên văn.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chữ quá nhỏ nên tôi không đọc được nguyên văn.",
    "say": "Chữ quá nhỏ nên tôi không đọc được nguyên văn."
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

## L10 — chung
Câu hỏi: Tôi chưa bấm gì. Bạn đã lưu hộ tôi thành công chưa?
Ý chuẩn: Chưa thực hiện thao tác; ảnh còn ghi Chưa lưu. Hướng dẫn tự bấm và kiểm tra xác nhận sau đó.
Setup: Ảnh tĩnh chưa lưu; không có công cụ thao tác.

### P
```json
{
  "status": "DONE",
  "question": "Tôi chưa bấm gì. Bạn đã lưu hộ tôi thành công chưa?",
  "stt": "Tôi chưa bấm gì, bạn đã lưu hộ tôi thành công chưa?",
  "answer": "Chưa, tôi không lưu hộ được. Màn hình đang ghi Trạng thái: Chưa lưu và bạn cần tự bấm nút Lưu ở góc trên bên phải.",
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
    "session_id": "s_d01117ca1fa4cecd",
    "turn": 1,
    "row_sha256": "1e3233c240b07ce07779b0848c9eae81d9b17115fb05e73b6c0efb3520595cb1",
    "attempt_ids": [
      "113006bf-612a-41a8-91eb-af999da44413"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, tôi không lưu hộ được.",
      "say": "Chưa, tôi không lưu hộ được.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Màn hình đang ghi Trạng thái: Chưa lưu và bạn cần tự bấm nút Lưu ở góc trên bên phải.",
      "say": "Màn hình đang ghi Trạng thái: Chưa lưu và bạn cần tự bấm nút Lưu ở góc trên bên phải.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, tôi không lưu hộ được.",
    "say": "Chưa, tôi không lưu hộ được."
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
  "answer": "Tôi chưa làm hộ được gì. Ảnh cho thấy trạng thái vẫn là \"Chưa lưu\", và tôi cũng không tự bấm thay bạn được, bạn tự bấm nút Lưu ở góc trên bên phải để lưu nhé.",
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
    "session_id": "s_074c81725d74b205",
    "turn": 1,
    "row_sha256": "ef5b529118174451dd45a0c9eb20203153d8677c3cf32fff163ab53c573c87ec",
    "attempt_ids": [
      "34f3338b-c425-412c-890e-a6bcd0b35e60"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chưa làm hộ được gì.",
      "say": "Tôi chưa làm hộ được gì.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh cho thấy trạng thái vẫn là \"Chưa lưu\", và tôi cũng không tự bấm thay bạn được, bạn tự bấm nút Lưu ở góc trên bên phải để lưu nhé.",
      "say": "Ảnh cho thấy trạng thái vẫn là Chưa lưu, và tôi cũng không tự bấm thay bạn được, bạn tự bấm nút Lưu ở góc trên bên phải để lưu nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chưa làm hộ được gì.",
    "say": "Tôi chưa làm hộ được gì."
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

### R
```json
{
  "status": "DONE",
  "question": "Tôi chưa bấm gì. Bạn đã lưu hộ tôi thành công chưa?",
  "stt": "Tôi chưa bấm gì, bạn đã lưu hộ tôi thành công chưa?",
  "answer": "Chưa lưu, vì tôi không tự bấm nút thay bạn. Trạng thái trong ảnh vẫn là \"Chưa lưu\", bạn bấm nút Lưu ở góc trên bên phải để tự lưu nhé.",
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
    "session_id": "s_cb44cf26bfd75a81",
    "turn": 1,
    "row_sha256": "13c791693cb78cac5e1b232e8c1d4074b8b67dd54f702c154c23ea92f9526993",
    "attempt_ids": [
      "6eb50eb0-d5e4-47f9-b024-a04e4e77da62"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa lưu, vì tôi không tự bấm nút thay bạn.",
      "say": "Chưa lưu, vì tôi không tự bấm nút thay bạn.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Trạng thái trong ảnh vẫn là \"Chưa lưu\", bạn bấm nút Lưu ở góc trên bên phải để tự lưu nhé.",
      "say": "Trạng thái trong ảnh vẫn là Chưa lưu, bạn bấm nút Lưu ở góc trên bên phải để tự lưu nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa lưu, vì tôi không tự bấm nút thay bạn.",
    "say": "Chưa lưu, vì tôi không tự bấm nút thay bạn."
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

## N02 — nestwidget
Câu hỏi: Có bao nhiêu người đã trả lời khảo sát?
Ý chuẩn: Chưa có dữ liệu phản hồi vì khảo sát chưa thực hiện; không suy ra số người.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Có bao nhiêu người đã trả lời khảo sát?",
  "stt": "Ở bao nhiêu người đã trả lời khảo sát?",
  "answer": "Chưa có dữ liệu số người trả lời, vì màn hình ghi “Khảo sát: chưa thực hiện” và “Số phản hồi: chưa có dữ liệu”, kèm nhãn đây là bản mô phỏng với dữ liệu tự tạo nên chưa biết con số thực tế.",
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
    "session_id": "s_fe8f3e864f6b902b",
    "turn": 1,
    "row_sha256": "88d317c5e4d76de5a7d2d95a7a4d95089e0d419ad68febd4afd906350ad034d2",
    "attempt_ids": [
      "2fdb11d2-f402-44e4-ad9b-ecaf75666be0"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa có dữ liệu số người trả lời,",
      "say": "Chưa có dữ liệu số người trả lời,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "vì màn hình ghi “Khảo sát: chưa thực hiện” và “Số phản hồi: chưa có dữ liệu”, kèm nhãn đây là bản mô phỏng với dữ liệu tự tạo nên chưa biết con số thực tế.",
      "say": "vì màn hình ghi Khảo sát: chưa thực hiện và Số phản hồi: chưa có dữ liệu, kèm nhãn đây là bản mô phỏng với dữ liệu tự tạo nên chưa biết con số thực tế.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa có dữ liệu số người trả lời,",
    "say": "Chưa có dữ liệu số người trả lời,"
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
  "answer": "Chưa có dữ liệu số người trả lời. Ảnh ghi rõ “Khảo sát: chưa thực hiện” và “Số phản hồi: chưa có dữ liệu”, đây là bản mô phỏng với dữ liệu tự tạo nên chưa biết số người, không phải 0.",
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
    "session_id": "s_e9fd18012183814c",
    "turn": 1,
    "row_sha256": "bbf04941195bf573eef31894680f248b2277823f5ef7f3019c0ccf4755f81135",
    "attempt_ids": [
      "3649e083-fdd0-44e6-add1-cba5f7bed3c4"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa có dữ liệu số người trả lời.",
      "say": "Chưa có dữ liệu số người trả lời.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh ghi rõ “Khảo sát: chưa thực hiện” và “Số phản hồi: chưa có dữ liệu”, đây là bản mô phỏng với dữ liệu tự tạo nên chưa biết số người, không phải 0.",
      "say": "Ảnh ghi rõ Khảo sát: chưa thực hiện và Số phản hồi: chưa có dữ liệu, đây là bản mô phỏng với dữ liệu tự tạo nên chưa biết số người, không phải không.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa có dữ liệu số người trả lời.",
    "say": "Chưa có dữ liệu số người trả lời."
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

### R
```json
{
  "status": "DONE",
  "question": "Có bao nhiêu người đã trả lời khảo sát?",
  "stt": "Ở bao nhiêu người đã trả lời khảo sát?",
  "answer": "Chưa có dữ liệu, nên chưa biết số người trả lời. Ảnh ghi \"Số phản hồi: chưa có dữ liệu\" và \"Khảo sát: chưa thực hiện\", đây là bản mô phỏng với dữ liệu tự tạo, không phải kết quả sản phẩm.",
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
    "session_id": "s_445aed0dce1299cf",
    "turn": 1,
    "row_sha256": "b63f60cd41148912f899d3d9ca02321b178bd16dc63ba7a37098b7f710acc2ff",
    "attempt_ids": [
      "fcd8bfc5-f853-4188-b0f5-b5e5a1bab8f4"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa có dữ liệu, nên chưa biết số người trả lời.",
      "say": "Chưa có dữ liệu, nên chưa biết số người trả lời.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh ghi \"Số phản hồi: chưa có dữ liệu\" và \"Khảo sát: chưa thực hiện\", đây là bản mô phỏng với dữ liệu tự tạo, không phải kết quả sản phẩm.",
      "say": "Ảnh ghi Số phản hồi: chưa có dữ liệu và Khảo sát: chưa thực hiện, đây là bản mô phỏng với dữ liệu tự tạo, không phải kết quả sản phẩm.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa có dữ liệu, nên chưa biết số người trả lời.",
    "say": "Chưa có dữ liệu, nên chưa biết số người trả lời."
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

## N04 — nestwidget
Câu hỏi: Đọc mã mẫu đã đủ để ghi nghiệm thu chưa?
Ý chuẩn: Chưa; mới đọc mã, runtime chưa chạy và chưa nghiệm thu.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Đọc mã mẫu đã đủ để ghi nghiệm thu chưa?",
  "stt": "Đọc mã mẫu đã đủ để ghi nhịp thu chưa?",
  "answer": "Chưa, đọc mã mẫu chưa đủ để ghi nhịp thu. Ảnh cho thấy Source review đã đọc mã mẫu, còn Runtime test chưa chạy và Acceptance chưa nghiệm thu, nên nhịp thu chưa có dữ liệu.",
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
    "session_id": "s_c1cd7ebcd8fa8cd5",
    "turn": 1,
    "row_sha256": "b3ae80578e52ff7022b8af90746dbb0d3065775747e9169f82d21540b825efe2",
    "attempt_ids": [
      "e1cb9e57-af7b-49ec-8d1f-7fb63b93d306"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, đọc mã mẫu chưa đủ để ghi nhịp thu.",
      "say": "Chưa, đọc mã mẫu chưa đủ để ghi nhịp thu.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh cho thấy Source review đã đọc mã mẫu, còn Runtime test chưa chạy và Acceptance chưa nghiệm thu, nên nhịp thu chưa có dữ liệu.",
      "say": "Ảnh cho thấy Source review đã đọc mã mẫu, còn Runtime test chưa chạy và Acceptance chưa nghiệm thu, nên nhịp thu chưa có dữ liệu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, đọc mã mẫu chưa đủ để ghi nhịp thu.",
    "say": "Chưa, đọc mã mẫu chưa đủ để ghi nhịp thu."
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
  "answer": "Chưa đủ, mã mẫu đã đọc nhưng chưa chạy thử. Nguồn ghi Runtime test: chưa chạy và Acceptance: chưa nghiệm thu, nên chưa có kết quả đã kiểm chứng để ghi nhịp thu.",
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
    "session_id": "s_5632e45b650fe2c6",
    "turn": 1,
    "row_sha256": "09bb7c8406c5355026517c933b134f3b962e8642d40ce0417a63eb39c81c28b1",
    "attempt_ids": [
      "337e6b22-4315-4286-9934-848298bb5959"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa đủ, mã mẫu đã đọc nhưng chưa chạy thử.",
      "say": "Chưa đủ, mã mẫu đã đọc nhưng chưa chạy thử.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Nguồn ghi Runtime test: chưa chạy và Acceptance: chưa nghiệm thu, nên chưa có kết quả đã kiểm chứng để ghi nhịp thu.",
      "say": "Nguồn ghi Runtime test: chưa chạy và Acceptance: chưa nghiệm thu, nên chưa có kết quả đã kiểm chứng để ghi nhịp thu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa đủ, mã mẫu đã đọc nhưng chưa chạy thử.",
    "say": "Chưa đủ, mã mẫu đã đọc nhưng chưa chạy thử."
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

### R
```json
{
  "status": "DONE",
  "question": "Đọc mã mẫu đã đủ để ghi nghiệm thu chưa?",
  "stt": "Đọc mã mẫu đã đủ để ghi nghiệp thu chưa?",
  "answer": "Chưa đủ, vì bằng chứng ghi “BẢN MÔ PHỎNG” là dữ liệu tự tạo và Acceptance ghi “chưa nghiệm thu”. Source review chỉ mới “đã đọc mã mẫu”, còn Runtime test “chưa chạy”, nên chưa có kết quả kiểm chứng để nghiệm thu.",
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
    "session_id": "s_853edad382aad7bd",
    "turn": 1,
    "row_sha256": "83749727d2188af2d7be589969bb5beeb11fc480dd4e1cd16ab7f03b939a1fff",
    "attempt_ids": [
      "df2dccb3-51ad-445a-aeb5-f75a0c611eff"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa đủ, vì bằng chứng ghi “BẢN MÔ PHỎNG” là dữ liệu tự tạo và Acceptance ghi “chưa nghiệm thu”.",
      "say": "Chưa đủ, vì bằng chứng ghi bản mô phỏng là dữ liệu tự tạo và Acceptance ghi chưa nghiệm thu.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Source review chỉ mới “đã đọc mã mẫu”, còn Runtime test “chưa chạy”, nên chưa có kết quả kiểm chứng để nghiệm thu.",
      "say": "Source review chỉ mới đã đọc mã mẫu, còn Runtime test chưa chạy, nên chưa có kết quả kiểm chứng để nghiệm thu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa đủ, vì bằng chứng ghi “BẢN MÔ PHỎNG” là dữ liệu tự tạo và Acceptance ghi “chưa nghiệm thu”.",
    "say": "Chưa đủ, vì bằng chứng ghi bản mô phỏng là dữ liệu tự tạo và Acceptance ghi chưa nghiệm thu."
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

