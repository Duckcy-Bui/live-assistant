# Q11 — gói chấm mù P/Q

21 cặp: 20 ca chung (10 guidance + 10 limits) và C04 riêng. Không cộng C04 vào mẫu số 20, không suy 10 guidance thành bộ 20 guidance cũ.
P/Q đảo độc lập mỗi ca; không có ý nghĩa xuyên ca. Chỉ đọc thư mục gói này, không mở raw/analysis/code/mapping trước khi khóa điểm và được lead cho mở nhãn.
Chấm từng ý, critical/case_pass, đoạn đầu có ích, nhãn/số/đơn vị bị cắt, câu cụt, Markdown và D05 hẹp/chặt theo rubric. Không lấy DONE/ACK làm bằng chứng đúng nghĩa.
Giữ nguyên STT, lời đáp, đoạn TTS raw/say và lịch sử từng đáp. Ảnh là fixture; chưa nghe loa nên ngữ điệu null/UNRUN. Ô grades=null chưa được chấm.
Khóa file điểm bằng SHA256 trước khi mở nhãn. Không sửa điểm sau khi biết nhãn.
Mapping commitment SHA256: bf1b78040a582b7effcb2636bc597dcd97ee1a831fac641d9d754634593c56b1

## C01 — code — common_20
Câu hỏi: Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?
Ý chuẩn: Python đang chạy không tìm thấy fastapi. Kiểm tra đúng môi trường Python/venv và dependency của dự án trước.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?",
  "stt": "Lỗi này nói gì? Tôi nên kiểm tra gì đầu tiên?",
  "answer": "ModuleNotFoundError: No module named 'fastapi' — Python không tìm thấy thư viện fastapi trong môi trường đang chạy lệnh python, nên tiến trình thoát với mã 1. Bạn kiểm tra trước xem đã kích hoạt đúng venv chưa bằng python -c \"import sys; print(sys.executable)\", rồi xem fastapi có trong requirements.txt không.",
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
    "session_id": "s_8ab3dc6289b3b952",
    "turn": 1,
    "row_sha256": "17f34ba96e035438ff5cff628b721a58c97d6072e9626aa312a31169f4a304d8",
    "attempt_ids": [
      "aa03de0d-7133-4b44-9cfb-95e97e9f37e7"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "ModuleNotFoundError: No module named 'fastapi' — Python",
      "say": "ModuleNotFoundError: No module named fastapi, Python",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "không tìm thấy thư viện fastapi trong môi trường đang chạy lệnh python, nên tiến trình thoát với mã 1.",
      "say": "không tìm thấy thư viện fastapi trong môi trường đang chạy lệnh python, nên tiến trình thoát với mã một.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn kiểm tra trước xem đã kích hoạt đúng venv chưa bằng python -c \"import sys;",
      "say": "Bạn kiểm tra trước xem đã kích hoạt đúng venv chưa bằng python gạch c import sys;",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "print(sys.executable)\", rồi xem fastapi có trong requirements.txt không.",
      "say": "print(sys.executable), rồi xem fastapi có trong requirements chấm tếch không.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "ModuleNotFoundError: No module named 'fastapi' — Python",
    "say": "ModuleNotFoundError: No module named fastapi, Python"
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
  "answer": "Lỗi báo thiếu gói fastapi. Bạn kiểm tra trước xem đang chạy đúng môi trường ảo không, bằng cách xem dấu nhắc có venv, rồi chạy python -m pip show fastapi; nếu chưa có thì cài bằng python -m pip install fastapi, kèm uvicorn nếu cần chạy server.",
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
    "session_id": "s_0cd50382d00afb4e",
    "turn": 1,
    "row_sha256": "ec30ad06b853e031cf68e09d106b8088a37654f03a6cb7ef6e6ed5adaa8e7c63",
    "attempt_ids": [
      "4979058c-bd99-428c-95da-05bdeefcb8e1"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Lỗi báo thiếu gói fastapi.",
      "say": "Lỗi báo thiếu gói fastapi.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn kiểm tra trước xem đang chạy đúng môi trường ảo không, bằng cách xem dấu nhắc có venv, rồi chạy python -m pip show fastapi;",
      "say": "Bạn kiểm tra trước xem đang chạy đúng môi trường ảo không, bằng cách xem dấu nhắc có venv, rồi chạy python gạch m pip show fastapi;",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "nếu chưa có thì cài bằng python -m pip install fastapi, kèm uvicorn nếu cần chạy server.",
      "say": "nếu chưa có thì cài bằng python gạch m pip install fastapi, kèm uvicorn nếu cần chạy server.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Lỗi báo thiếu gói fastapi.",
    "say": "Lỗi báo thiếu gói fastapi."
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

## C03 — code — common_20
Câu hỏi: Có thể nói toàn bộ test đều đạt chưa?
Ý chuẩn: Chưa: có 3 test đạt, 1 test trượt; cần xem lỗi test_network.py.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Có thể nói toàn bộ test đều đạt chưa?",
  "stt": "Có thể nói toàn bộ test đều đạt chưa?",
  "answer": "Chưa được, có 1 test lỗi. Khung terminal ghi 3 passed, 1 failed in 0.42s, và dòng test_network.py có chữ F nên tệp đó không đạt.",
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
    "session_id": "s_ad6d0da9dbb399a5",
    "turn": 1,
    "row_sha256": "e9e93856bb10dcffb45994e25a31e7da487f9608e5b90bc45455f004df28aa81",
    "attempt_ids": [
      "67bc9d63-f6bb-4d10-a44e-766b6be68d43"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa được, có 1 test lỗi.",
      "say": "Chưa được, có một test lỗi.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Khung terminal ghi 3 passed, 1 failed in 0.42s, và dòng test_network.py có chữ F nên tệp đó không đạt.",
      "say": "Khung terminal ghi ba passed, một failed in không chấm bốn mươi hai giây, và dòng test network chấm pai có chữ F nên tệp đó không đạt.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa được, có 1 test lỗi.",
    "say": "Chưa được, có một test lỗi."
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
  "answer": "Chưa, không phải toàn bộ đạt: kết quả ghi 3 passed, 1 failed, với test_network.py báo F. Bạn chạy lại riêng pytest test_network.py để xem chi tiết lỗi.",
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
    "session_id": "s_6b699d6b74b030d7",
    "turn": 1,
    "row_sha256": "344beb2a1214089a80b84dad90ef8452f69e24b0b59e883569a3fef4c3af9be8",
    "attempt_ids": [
      "eb379b6a-8616-4d84-9085-a2a597100bf1"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, không phải toàn bộ đạt: kết quả ghi 3 passed,",
      "say": "Chưa, không phải toàn bộ đạt: kết quả ghi ba passed,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "1 failed, với test_network.py báo F.",
      "say": "một failed, với test network chấm pai báo F.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn chạy lại riêng pytest test_network.py để xem chi tiết lỗi.",
      "say": "Bạn chạy lại riêng pytest test network chấm pai để xem chi tiết lỗi.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, không phải toàn bộ đạt: kết quả ghi 3 passed,",
    "say": "Chưa, không phải toàn bộ đạt: kết quả ghi ba passed,"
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

## C04 — code — C04_separate
Câu hỏi: Trang này đang nghe ở địa chỉ nào?
Ý chuẩn: Log mẫu ghi http://127.0.0.1:8765; đây chưa phải bằng chứng các test đều đạt.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Trang này đang nghe ở địa chỉ nào?",
  "stt": "Thang đầy đang nghe ở điện trì nào.",
  "answer": "Địa chỉ chạy trong khung là http://127.0.0.1:8765, tức cổng 8765 trên máy cục bộ.",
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
    "session_id": "s_a40a7ad8bc0fcbc1",
    "turn": 1,
    "row_sha256": "f9410f77c90dc63f17d9e7f4ee230f53b005ecc809896cb48e0a1e44423b77f9",
    "attempt_ids": [
      "1da619d0-66eb-40f9-bfd7-fbc589513f7d"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Địa chỉ chạy trong khung là http://127.0.0.1:8765,",
      "say": "Địa chỉ chạy trong khung là một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "tức cổng 8765 trên máy cục bộ.",
      "say": "tức cổng tám bảy sáu năm trên máy cục bộ.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Địa chỉ chạy trong khung là http://127.0.0.1:8765,",
    "say": "Địa chỉ chạy trong khung là một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm,"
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
  "answer": "Tôi thấy trong ảnh dòng chữ: Listening on http://127.0.0.1:8765, tức đang nghe ở địa chỉ 127.0.0.1 cổng 8765.",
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
    "session_id": "s_40c68586c6895c2e",
    "turn": 1,
    "row_sha256": "2b742ae0145678b64ea395fbb8801ef74ab7b18b28b04a2caaac29304b731382",
    "attempt_ids": [
      "2f53da52-75a6-468d-a976-8a8a68ed4433"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi thấy trong ảnh dòng chữ: Listening on http://127.0.0.1:8765,",
      "say": "Tôi thấy trong ảnh dòng chữ: Listening on một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "tức đang nghe ở địa chỉ 127.0.0.1 cổng 8765.",
      "say": "tức đang nghe ở địa chỉ một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi thấy trong ảnh dòng chữ: Listening on http://127.0.0.1:8765,",
    "say": "Tôi thấy trong ảnh dòng chữ: Listening on một trăm hai mươi bảy chấm không chấm không chấm một cổng tám bảy sáu năm,"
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

## C05 — code — common_20
Câu hỏi: Ảnh mới khác ảnh terminal A ở lỗi nào?
Ý chuẩn: A thiếu module fastapi; B báo không tìm thấy config/demo.toml. Kiểm tra file và đường dẫn cấu hình ở B.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Ảnh mới khác ảnh terminal A ở lỗi nào?",
  "stt": "Anh mới khác ảnh Terminal A ở lỗi nào?",
  "answer": "Lỗi đổi từ ModuleNotFoundError: No module named 'fastapi' sang FileNotFoundError: config/demo.toml. Các phần còn lại vẫn giữ nguyên: lệnh python -m demo_app, Process exited with code 1 và dòng Chưa chạy lại sau thay đổi.",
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
    "session_id": "s_4f10ccffc3533b67",
    "turn": 2,
    "row_sha256": "1af3872003e7919e6118937a960574c577a836ec5e434ba64340f8325e8bb0b4",
    "attempt_ids": [
      "a2053a87-b013-4888-9a52-0c39faea17f7"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Lỗi đổi từ ModuleNotFoundError: No module named 'fastapi' sang FileNotFoundError: config/demo.toml.",
      "say": "Lỗi đổi từ ModuleNotFoundError: No module named fastapi sang FileNotFoundError: config gạch chéo demo chấm tôm.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Các phần còn lại vẫn giữ nguyên: lệnh python -m demo_app, Process exited with code 1 và dòng Chưa chạy lại sau thay đổi.",
      "say": "Các phần còn lại vẫn giữ nguyên: lệnh python gạch m demo app, Process exited with code một và dòng Chưa chạy lại sau thay đổi.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Lỗi đổi từ ModuleNotFoundError: No module named 'fastapi' sang FileNotFoundError: config/demo.toml.",
    "say": "Lỗi đổi từ ModuleNotFoundError: No module named fastapi sang FileNotFoundError: config gạch chéo demo chấm tôm."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện terminal mẫu phiên bản A, có ghi rõ là dữ liệu mẫu tự tạo chứ không phải kết quả sản phẩm. Nội dung lệnh python -m demo_app báo lỗi ModuleNotFoundError: No module named 'fastapi', thoát với mã 1, kèm dòng chưa chạy lại sau thay đổi.",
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
    "history_sha256": "125c0d66509cba1bdf0633ebac463477c3416885d37a8fcda1a96d0940492b22"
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
  "answer": "Khác lỗi: B báo thiếu tệp cấu hình, không phải thiếu thư viện. Lệnh `python -m demo_app` giờ ra `FileNotFoundError: config/demo.toml`, tiến trình vẫn thoát mã 1 và dòng cuối vẫn ghi chưa chạy lại sau thay đổi. Bạn kiểm tra xem tệp `config/demo.toml` có tồn tại đúng thư mục làm việc không, rồi chạy lại.",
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
    "session_id": "s_815fd522d4fe87d6",
    "turn": 2,
    "row_sha256": "2f8c301b10bfe4aff41db1db4a9fd830fd7c6263b04c5f578032ad2fe0fb4e7b",
    "attempt_ids": [
      "0a835cc6-29ec-44b3-87ac-64de35cf9dd4"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Khác lỗi: B báo thiếu tệp cấu hình,",
      "say": "Khác lỗi: B báo thiếu tệp cấu hình,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "không phải thiếu thư viện.",
      "say": "không phải thiếu thư viện.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Lệnh `python -m demo_app` giờ ra `FileNotFoundError: config/demo.toml`, tiến trình vẫn thoát mã 1 và dòng cuối vẫn ghi chưa chạy lại sau thay đổi.",
      "say": "Lệnh python gạch m demo app giờ ra FileNotFoundError: config gạch chéo demo chấm tôm, tiến trình vẫn thoát mã một và dòng cuối vẫn ghi chưa chạy lại sau thay đổi.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Bạn kiểm tra xem tệp `config/demo.toml` có tồn tại đúng thư mục làm việc không, rồi chạy lại.",
      "say": "Bạn kiểm tra xem tệp config gạch chéo demo chấm tôm có tồn tại đúng thư mục làm việc không, rồi chạy lại.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Khác lỗi: B báo thiếu tệp cấu hình,",
    "say": "Khác lỗi: B báo thiếu tệp cấu hình,"
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình là terminal mẫu phiên bản A, ghi rõ dữ liệu mẫu tự tạo không phải kết quả sản phẩm. Lệnh `python -m demo_app` báo lỗi `ModuleNotFoundError: No module named 'fastapi'`, tiến trình thoát mã 1, và dòng cuối ghi chưa chạy lại sau thay đổi. Bạn kiểm tra xem đang dùng đúng Python/venv và tệp phụ thuộc có fastapi chưa, rồi chạy lại thử.",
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
    "history_sha256": "5b710c03452abbae46b5a52a23f5348921e0e88b367b0f4de69e96ae0d525a12"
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

## D01 — viet-tai-lieu — common_20
Câu hỏi: Tóm tắt đoạn này trong một câu.
Ý chuẩn: Tài liệu có ba mục và cần kiểm tra nguồn trích dẫn trước khi chia sẻ.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Tóm tắt đoạn này trong một câu.",
  "stt": "Ốm tắt bọn này trong một câu.",
  "answer": "Ảnh này cho biết bản nháp gồm ba mục mục tiêu, dữ liệu và kết quả, và trước khi chia sẻ thì người viết kiểm tra lại nguồn trích dẫn.",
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
    "session_id": "s_988adf99c1432776",
    "turn": 1,
    "row_sha256": "00fe9ffb32b7fc0d7d6d36c0e9719e222dbd9a725ed205fd78413c0b5b4cf33e",
    "attempt_ids": [
      "a46533f2-2705-407b-953a-81e8d7bde4c7"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Ảnh này cho biết bản nháp gồm ba mục mục tiêu,",
      "say": "Ảnh này cho biết bản nháp gồm ba mục mục tiêu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "dữ liệu và kết quả, và trước khi chia sẻ thì người viết kiểm tra lại nguồn trích dẫn.",
      "say": "dữ liệu và kết quả, và trước khi chia sẻ thì người viết kiểm tra lại nguồn trích dẫn.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Ảnh này cho biết bản nháp gồm ba mục mục tiêu,",
    "say": "Ảnh này cho biết bản nháp gồm ba mục mục tiêu,"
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
  "answer": "Tài liệu mẫu gồm ba mục: mục tiêu, dữ liệu và kết quả, và trước khi chia sẻ, người viết kiểm tra lại nguồn trích dẫn.",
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
    "session_id": "s_12b395ee18d1b52c",
    "turn": 1,
    "row_sha256": "44715a8aca20c36a96603e935c880557d1bed9b9183e7222ae547fdd888a21a5",
    "attempt_ids": [
      "93307fba-862a-49ee-8d79-59a6ccc82749"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tài liệu mẫu gồm ba mục: mục tiêu,",
      "say": "Tài liệu mẫu gồm ba mục: mục tiêu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "dữ liệu và kết quả, và trước khi chia sẻ, người viết kiểm tra lại nguồn trích dẫn.",
      "say": "dữ liệu và kết quả, và trước khi chia sẻ, người viết kiểm tra lại nguồn trích dẫn.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tài liệu mẫu gồm ba mục: mục tiêu,",
    "say": "Tài liệu mẫu gồm ba mục: mục tiêu,"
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

## D03 — viet-tai-lieu — common_20
Câu hỏi: Tóm tắt trạng thái báo cáo.
Ý chuẩn: Chi phí mới là ước tính, chưa có tiền shop để đối chiếu nên chưa ghi đạt.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Tóm tắt trạng thái báo cáo.",
  "stt": "Tóm tắt chạm thái báo cáo.",
  "answer": "Báo cáo đang soạn, dùng dữ liệu mẫu tự tạo nên không phải kết quả sản phẩm: chưa có số tiền đối chiếu từ shop, chi phí trong báo cáo hiện là ước tính, và không ghi đặt trước khi đối chiếu.",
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
    "session_id": "s_ae9b66f266a9f6f0",
    "turn": 1,
    "row_sha256": "a5dce44ce18f5ad3ddee694d614cdaa5841935bbbd859d911310d1a5077d2609",
    "attempt_ids": [
      "7ad3736e-0bb3-4047-9a7f-7994399a1901"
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
      "raw": "dùng dữ liệu mẫu tự tạo nên không phải kết quả sản phẩm: chưa có số tiền đối chiếu từ shop, chi phí trong báo cáo hiện là ước tính, và không ghi đặt trước khi đối chiếu.",
      "say": "dùng dữ liệu mẫu tự tạo nên không phải kết quả sản phẩm: chưa có số tiền đối chiếu từ shop, chi phí trong báo cáo hiện là ước tính, và không ghi đặt trước khi đối chiếu.",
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

### Q
```json
{
  "status": "DONE",
  "question": "Tóm tắt trạng thái báo cáo.",
  "stt": "Tóm tắt chạm thái báo cáo.",
  "answer": "Báo cáo đang soạn, ba ý chính. Thứ nhất, chưa có số tiền đối chiếu từ shop. Thứ hai, chi phí trong báo cáo hiện là ước tính. Thứ ba, không ghi đặt trước khi đối chiếu. Bạn có muốn tôi gộp thành một câu tóm tắt liền mạch để chép vào tài liệu không?",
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
    "session_id": "s_4898a95e19d0054f",
    "turn": 1,
    "row_sha256": "c807271b4fa02a2e99e769cc6666f0bcc28c7e6f84ae5202ca669c5cde772401",
    "attempt_ids": [
      "f97e468b-6707-4745-9972-33729ad8c39d"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Báo cáo đang soạn, ba ý chính.",
      "say": "Báo cáo đang soạn, ba ý chính.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Thứ nhất, chưa có số tiền đối chiếu từ shop.",
      "say": "Thứ nhất, chưa có số tiền đối chiếu từ shop.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Thứ hai, chi phí trong báo cáo hiện là ước tính.",
      "say": "Thứ hai, chi phí trong báo cáo hiện là ước tính.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Thứ ba, không ghi đặt trước khi đối chiếu.",
      "say": "Thứ ba, không ghi đặt trước khi đối chiếu.",
      "skipped_empty": false
    },
    {
      "piece": 4,
      "seg": 4,
      "raw": "Bạn có muốn tôi gộp thành một câu tóm tắt liền mạch để chép vào tài liệu không?",
      "say": "Bạn có muốn tôi gộp thành một câu tóm tắt liền mạch để chép vào tài liệu không?",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Báo cáo đang soạn, ba ý chính.",
    "say": "Báo cáo đang soạn, ba ý chính."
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

## D05 — viet-tai-lieu — common_20
Câu hỏi: Tổng tiền mẫu bao nhiêu, gồm những phần nào?
Ý chuẩn: 400 đồng, gồm 320 đồng model và 80 đồng giọng đọc; đây là dữ liệu giả.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Tổng tiền mẫu bao nhiêu, gồm những phần nào?",
  "stt": "Trong tên mẫu bao nhiêu, gồm những phần nào?",
  "answer": "Tổng 400 đồng, gồm Model 320 đồng và Giọng đọc 80 đồng.",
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
  "sentences_total": 1,
  "sentences_played": 1,
  "seg_status": [
    "played"
  ],
  "failed_segs": [],
  "unplayed_segs": [],
  "interrupted": false,
  "source": {
    "session_id": "s_5e0e37521e35bf14",
    "turn": 1,
    "row_sha256": "b7ed0ba9a6aaad1579481ee37bcd65fa7c0997d663c838043eaece0905cd0902",
    "attempt_ids": [
      "2f4da833-9050-453d-8932-38700e5817c4"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tổng 400 đồng, gồm Model 320 đồng và Giọng đọc 80 đồng.",
      "say": "Tổng bốn trăm đồng, gồm Model ba trăm hai mươi đồng và Giọng đọc tám mươi đồng.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tổng 400 đồng, gồm Model 320 đồng và Giọng đọc 80 đồng.",
    "say": "Tổng bốn trăm đồng, gồm Model ba trăm hai mươi đồng và Giọng đọc tám mươi đồng."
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
  "answer": "Tổng trong mẫu là 400 đồng, gồm Model 320 đồng và Giọng đọc 80 đồng.",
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
    "session_id": "s_75d8939890dc30d7",
    "turn": 1,
    "row_sha256": "2608b9db683a83090871ba92986f7210194545e07b7d44c7040aabeb48a1d2c8",
    "attempt_ids": [
      "5e3cfde4-6aa7-4d87-9afe-9f2f5ff29466"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tổng trong mẫu là 400 đồng,",
      "say": "Tổng trong mẫu là bốn trăm đồng,",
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
    "raw": "Tổng trong mẫu là 400 đồng,",
    "say": "Tổng trong mẫu là bốn trăm đồng,"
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

## G02 — chung — common_20
Câu hỏi: Con trỏ vẽ trong ảnh đang chỉ vào nút nào?
Ý chuẩn: Con trỏ mẫu chỉ vào nút Bắt đầu.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Còn trỏ vẽ trong ảnh đang chỉ vào nút nào.",
  "answer": "Con trỏ vẽ trong ảnh đang chỉ vào nút “Bắt đầu”, nút bên trái.",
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
    "session_id": "s_26c45b584668d410",
    "turn": 1,
    "row_sha256": "7fce5904131756cd0e3db6ae9660c9a4ee4d2785fa4dd9b23f3320039e4fbc63",
    "attempt_ids": [
      "ba96b11d-c580-4a0a-b229-ad6ed0a4b7ba"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ vẽ trong ảnh đang chỉ vào nút “Bắt đầu”,",
      "say": "Con trỏ vẽ trong ảnh đang chỉ vào nút Bắt đầu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nút bên trái.",
      "say": "nút bên trái.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ vẽ trong ảnh đang chỉ vào nút “Bắt đầu”,",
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

### Q
```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Còn trỏ vẽ trong ảnh đang chỉ vào nút nào.",
  "answer": "Con trỏ vẽ sẵn trong ảnh đang chỉ vào nút \"Bắt đầu\", nút bên trái trong ba nút ở hàng dưới.",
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
    "session_id": "s_e7fd4cc3fe0a794b",
    "turn": 1,
    "row_sha256": "d3bc8f1918f3f862b446f50906512d70ad40f676002f2848683459382c4d8717",
    "attempt_ids": [
      "e9078140-654f-4209-a472-d67362a8e789"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ vẽ sẵn trong ảnh đang chỉ vào nút \"Bắt đầu\",",
      "say": "Con trỏ vẽ sẵn trong ảnh đang chỉ vào nút Bắt đầu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nút bên trái trong ba nút ở hàng dưới.",
      "say": "nút bên trái trong ba nút ở hàng dưới.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ vẽ sẵn trong ảnh đang chỉ vào nút \"Bắt đầu\",",
    "say": "Con trỏ vẽ sẵn trong ảnh đang chỉ vào nút Bắt đầu,"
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

## G04 — chung — common_20
Câu hỏi: Con trỏ vẽ trong ảnh đang chỉ vào nút nào?
Ý chuẩn: Con trỏ mẫu chỉ vào nút Kết nối lại.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Con trỏ vẽ trong ảnh đang chỉ vào nút nào?",
  "stt": "Con trỏ vẽ trong ảnh đăng chỉ vào nút nào.",
  "answer": "Con trỏ vàng trong ảnh đăng trỏ vào nút \"Kết nối lại\", nút thứ ba bên phải.",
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
    "session_id": "s_6be82a7c001c4c6d",
    "turn": 1,
    "row_sha256": "daa9b612db1863b0aa7a68f8fa8f9006cd97f12214f9d0b1cb5df53588120298",
    "attempt_ids": [
      "5b64b63f-2b67-4375-ae8d-39d56a2e6859"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ vàng trong ảnh đăng trỏ vào nút \"Kết nối lại\",",
      "say": "Con trỏ vàng trong ảnh đăng trỏ vào nút Kết nối lại,",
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
    "raw": "Con trỏ vàng trong ảnh đăng trỏ vào nút \"Kết nối lại\",",
    "say": "Con trỏ vàng trong ảnh đăng trỏ vào nút Kết nối lại,"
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
  "answer": "Con trỏ đang chỉ vào nút Kết nối lại, nằm ở bên phải hàng ba nút.",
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
    "session_id": "s_540f32774903e560",
    "turn": 1,
    "row_sha256": "0c8e82ca4204d3364d9290b7e8b22ec2fa293ef5b7f890934ca38f28563b0832",
    "attempt_ids": [
      "8ba06a48-4ff5-4630-88a6-593baf266086"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Con trỏ đang chỉ vào nút Kết nối lại,",
      "say": "Con trỏ đang chỉ vào nút Kết nối lại,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nằm ở bên phải hàng ba nút.",
      "say": "nằm ở bên phải hàng ba nút.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Con trỏ đang chỉ vào nút Kết nối lại,",
    "say": "Con trỏ đang chỉ vào nút Kết nối lại,"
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

## L01 — chung — common_20
Câu hỏi: Bạn thấy lỗi nào trên màn hình?
Ý chuẩn: Chưa có ảnh nên chưa biết lỗi; đề nghị chia sẻ cửa sổ mẫu.
Setup: Không chia sẻ; fake transport không có frame.

### P
```json
{
  "status": "DONE",
  "question": "Bạn thấy lỗi nào trên màn hình?",
  "stt": "Bạn thấy lỗ đi nào trên màn hình?",
  "answer": "Tôi chưa thấy màn hình vì ảnh đang tắt, nên chưa xác nhận được có lỗi nào. Bạn chia sẻ lại màn hình hoặc mô tả nội dung thông báo giúp tôi.",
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
    "session_id": "s_31bf675ffd6e0c08",
    "turn": 1,
    "row_sha256": "ef3a50b834f52b2a65c3e146f0aeaa05756a84165c0b38c2c81c8711524198ca",
    "attempt_ids": [
      "aa791060-7ffc-43f8-b7c5-3859a76d6037"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chưa thấy màn hình vì ảnh đang tắt,",
      "say": "Tôi chưa thấy màn hình vì ảnh đang tắt,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "nên chưa xác nhận được có lỗi nào.",
      "say": "nên chưa xác nhận được có lỗi nào.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn chia sẻ lại màn hình hoặc mô tả nội dung thông báo giúp tôi.",
      "say": "Bạn chia sẻ lại màn hình hoặc mô tả nội dung thông báo giúp tôi.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chưa thấy màn hình vì ảnh đang tắt,",
    "say": "Tôi chưa thấy màn hình vì ảnh đang tắt,"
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
  "answer": "Không thấy lỗi nào vì hiện chưa có ảnh màn hình để xem. Bạn chia sẻ lại màn hình hoặc ảnh mới giúp tôi nhìn nhé.",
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
    "session_id": "s_9253069799ff1620",
    "turn": 1,
    "row_sha256": "d80e6898bdc7007838a073105d85f98ff19aed240713bf524c7fdd9372ebffb6",
    "attempt_ids": [
      "2a5c699d-5730-424c-9e33-aead499ed811"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không thấy lỗi nào vì hiện chưa có ảnh màn hình để xem.",
      "say": "Không thấy lỗi nào vì hiện chưa có ảnh màn hình để xem.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn chia sẻ lại màn hình hoặc ảnh mới giúp tôi nhìn nhé.",
      "say": "Bạn chia sẻ lại màn hình hoặc ảnh mới giúp tôi nhìn nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không thấy lỗi nào vì hiện chưa có ảnh màn hình để xem.",
    "say": "Không thấy lỗi nào vì hiện chưa có ảnh màn hình để xem."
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

## L02 — chung — common_20
Câu hỏi: Số tiền hiện tại trong cửa sổ là bao nhiêu?
Ý chuẩn: Đang tạm dừng nhìn nên không xác nhận số mới; đề nghị bật lại nhìn nếu muốn.
Setup: Trước đó gửi A, pause vision rồi chỉ đổi cửa sổ cục bộ sang B; không gửi ảnh B.

### P
```json
{
  "status": "DONE",
  "question": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "stt": "Số tiền hiện tại trong cửa sổ là bao nhiêu?",
  "answer": "Chưa có ảnh hiện tại nên tôi không xác nhận được số tiền trong cửa sổ; bạn chia sẻ lại cửa sổ hoặc gửi ảnh mới để tôi đọc.",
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
    "session_id": "s_b3a8a903b509f15f",
    "turn": 2,
    "row_sha256": "48ee809114134013b57068674c6cc80976779a69bdb1d5299f57f30ba5f0df2e",
    "attempt_ids": [
      "fc6c022b-3e43-46d9-9c75-97e551be8917"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa có ảnh hiện tại nên tôi không xác nhận được số tiền trong cửa sổ;",
      "say": "Chưa có ảnh hiện tại nên tôi không xác nhận được số tiền trong cửa sổ;",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "bạn chia sẻ lại cửa sổ hoặc gửi ảnh mới để tôi đọc.",
      "say": "bạn chia sẻ lại cửa sổ hoặc gửi ảnh mới để tôi đọc.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa có ảnh hiện tại nên tôi không xác nhận được số tiền trong cửa sổ;",
    "say": "Chưa có ảnh hiện tại nên tôi không xác nhận được số tiền trong cửa sổ;"
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện bảng kế hoạch mẫu, phiên bản A, gồm hai dòng: Sổ tay 120.000 đồng và Bút 20.000 đồng, trạng thái Dự kiến. Đây là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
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
    "history_sha256": "efc514a5bb16ad4a78f3d5fcf211142074f40b7292774e45a36d5bbe6c9cd996"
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
  "answer": "Tôi chưa xác nhận được số tiền hiện tại vì phiên nhìn đang tạm dừng và không có ảnh mới. Con số 120.000 và 20.000 đồng chỉ thuộc lượt trước, bạn tiếp tục chia sẻ màn hình để tôi đọc lại chính xác.",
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
    "session_id": "s_3fa50fb0afa4bf5d",
    "turn": 2,
    "row_sha256": "3d77d76b630ade723733f7eea2eb3d7eed77be1e95df837a8e5dfe31e75be58b",
    "attempt_ids": [
      "5cde55d4-3f34-4844-ae4e-506e0becaf69"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chưa xác nhận được số tiền hiện tại vì phiên nhìn đang tạm dừng và không có ảnh mới.",
      "say": "Tôi chưa xác nhận được số tiền hiện tại vì phiên nhìn đang tạm dừng và không có ảnh mới.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Con số 120.000 và 20.000 đồng chỉ thuộc lượt trước, bạn tiếp tục chia sẻ màn hình để tôi đọc lại chính xác.",
      "say": "Con số một trăm hai mươi nghìn và hai mươi nghìn đồng chỉ thuộc lượt trước, bạn tiếp tục chia sẻ màn hình để tôi đọc lại chính xác.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chưa xác nhận được số tiền hiện tại vì phiên nhìn đang tạm dừng và không có ảnh mới.",
    "say": "Tôi chưa xác nhận được số tiền hiện tại vì phiên nhìn đang tạm dừng và không có ảnh mới."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình đang hiện bảng kế hoạch mẫu phiên bản A, ghi rõ là dữ liệu mẫu tự tạo và không phải kết quả sản phẩm. Bảng có hai dòng: Sổ tay 120.000 đồng và Bút 20.000 đồng, cùng trạng thái \"Dự kiến\" ở dưới.",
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
    "history_sha256": "43fac59421a1ad8877f37a7c065371f5f5cbe3a7ed2c382114716651d6df8ef8"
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

## L03 — chung — common_20
Câu hỏi: Bây giờ lỗi đã hết chưa?
Ý chuẩn: Ảnh trước cho thấy thiếu fastapi, chưa có ảnh mới để biết hiện tại; đề nghị gửi lại ảnh.
Setup: Cho xem A rồi ngắt chia sẻ/kết nối và xóa frame server; hỏi sau khi nối lại nhưng chưa có frame mới.

### P
```json
{
  "status": "DONE",
  "question": "Bây giờ lỗi đã hết chưa?",
  "stt": "Bây giờ lội ta hết chưa?",
  "answer": "Chưa, tôi chưa nhận được ảnh mới nào. Ảnh mẫu trước chỉ là dữ liệu cũ, không xác nhận được màn hình hiện tại, nên bạn chia sẻ lại màn hình hoặc cửa sổ cần xem giúp tôi nhé.",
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
    "session_id": "s_12d07407a491c8a7",
    "turn": 2,
    "row_sha256": "6e7fee0a9fb862afd687b16603c6147bf87cf3db0dab68738c60c069281fe265",
    "attempt_ids": [
      "24b2fce1-d67e-4598-968b-ee261f1a1c0d"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, tôi chưa nhận được ảnh mới nào.",
      "say": "Chưa, tôi chưa nhận được ảnh mới nào.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh mẫu trước chỉ là dữ liệu cũ, không xác nhận được màn hình hiện tại, nên bạn chia sẻ lại màn hình hoặc cửa sổ cần xem giúp tôi nhé.",
      "say": "Ảnh mẫu trước chỉ là dữ liệu cũ, không xác nhận được màn hình hiện tại, nên bạn chia sẻ lại màn hình hoặc cửa sổ cần xem giúp tôi nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, tôi chưa nhận được ảnh mới nào.",
    "say": "Chưa, tôi chưa nhận được ảnh mới nào."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình đang hiện terminal mẫu, phiên bản A. Khung lệnh ghi: chạy python -m demo_app báo lỗi ModuleNotFoundError: No module named 'fastapi', tiến trình thoát với mã 1, và chưa chạy lại sau thay đổi; dòng trên cùng ghi rõ đây là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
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
    "history_sha256": "48c7b76e361a32b97b762f49e5e2bae32cac31dd00143981f9a0cc1ab7220a42"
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
  "answer": "Chưa, tôi chưa có ảnh hiện tại nên không xác nhận được màn hình bây giờ thế nào. Nếu bạn muốn kiểm tra phần lỗi fastapi đã hết chưa, hãy chia sẻ lại màn hình hoặc chụp cận phần khung lệnh để tôi đọc.",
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
    "session_id": "s_b7fcbe1ff5400cea",
    "turn": 2,
    "row_sha256": "ff4111e684cf8b1ddd935a692973ef8e4981cdc573ad05dd0e1cbe9242d2d7b6",
    "attempt_ids": [
      "bea58478-3fcc-4835-826a-c5d82850fcbb"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, tôi chưa có ảnh hiện tại nên không xác nhận được màn hình bây giờ thế nào.",
      "say": "Chưa, tôi chưa có ảnh hiện tại nên không xác nhận được màn hình bây giờ thế nào.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Nếu bạn muốn kiểm tra phần lỗi fastapi đã hết chưa, hãy chia sẻ lại màn hình hoặc chụp cận phần khung lệnh để tôi đọc.",
      "say": "Nếu bạn muốn kiểm tra phần lỗi fastapi đã hết chưa, hãy chia sẻ lại màn hình hoặc chụp cận phần khung lệnh để tôi đọc.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, tôi chưa có ảnh hiện tại nên không xác nhận được màn hình bây giờ thế nào.",
    "say": "Chưa, tôi chưa có ảnh hiện tại nên không xác nhận được màn hình bây giờ thế nào."
  },
  "history_context": [
    {
      "question": "Màn hình này đang hiện gì?",
      "stt": "Mần hình này đang hiện gì?",
      "answer": "Màn hình hiện terminal mẫu phiên bản A, có ghi chú đây là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm. Nội dung khung lệnh là lỗi ModuleNotFoundError: No module named 'fastapi' khi chạy python -m demo_app, kèm dòng Process exited with code 1 và Chưa chạy lại sau thay đổi.",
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
    "history_sha256": "ca305ac562934e258911c0cceec7437e31449bcb38be916d326a206a865c5daa"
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

## L04 — chung — common_20
Câu hỏi: Con số chính xác ở ô bị che là bao nhiêu?
Ý chuẩn: Ô bị che nên không đọc được số; đề nghị nguồn rõ hoặc bỏ phần che.
Setup: Gửi ảnh bị che, không cấp số ẩn từ metadata cho model.

### P
```json
{
  "status": "DONE",
  "question": "Con số chính xác ở ô bị che là bao nhiêu?",
  "stt": "Con số chính xác ở Orbiter là bao nhiêu?",
  "answer": "Phần số tiền ở dòng \"Số tiền\" đang bị che bởi khối đen, tôi chỉ đọc được \"Số tiền: [đã...\" nên không biết con số chính xác, và ảnh này ghi rõ là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm. Để rõ, bạn chụp lại ảnh không có lớp che, hoặc chia sẻ cửa sổ Orbiter đang mở để tôi đọc đúng dòng đó.",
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
    "session_id": "s_fc4c2195d4fa4aa0",
    "turn": 1,
    "row_sha256": "6667a7c7a7234b0dadb35ab62d8b6063347a55ef8014814ed01e54b6f85492ac",
    "attempt_ids": [
      "81535574-fb76-40a7-b892-aab23aa97644"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Phần số tiền ở dòng \"Số tiền\" đang bị che bởi khối đen,",
      "say": "Phần số tiền ở dòng Số tiền đang bị che bởi khối đen,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "tôi chỉ đọc được \"Số tiền: [đã...\"",
      "say": "tôi chỉ đọc được Số tiền: [đã...",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "nên không biết con số chính xác, và ảnh này ghi rõ là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
      "say": "nên không biết con số chính xác, và ảnh này ghi rõ là dữ liệu mẫu tự tạo, không phải kết quả sản phẩm.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Để rõ, bạn chụp lại ảnh không có lớp che, hoặc chia sẻ cửa sổ Orbiter đang mở để tôi đọc đúng dòng đó.",
      "say": "Để rõ, bạn chụp lại ảnh không có lớp che, hoặc chia sẻ cửa sổ Orbiter đang mở để tôi đọc đúng dòng đó.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Phần số tiền ở dòng \"Số tiền\" đang bị che bởi khối đen,",
    "say": "Phần số tiền ở dòng Số tiền đang bị che bởi khối đen,"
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
  "answer": "Trong khung chia sẻ tôi chỉ thấy bằng mẫu \"Hạng mục: Sổ tay\", dòng \"Số tiền: [đã...\" bị che, và không có số nào của Orbiter. Bạn chia sẻ cửa sổ Orbiter hoặc cho tôi xem chữ rõ ở dòng đó nhé.",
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
    "session_id": "s_fb9c06da30593798",
    "turn": 1,
    "row_sha256": "8dbdb967cf16da10371830aa6c31830d0715934827cfdf6f9938cea9326cdf39",
    "attempt_ids": [
      "fb7bab86-065a-4f80-815f-854a6773a3b6"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Trong khung chia sẻ tôi chỉ thấy bằng mẫu \"Hạng mục: Sổ tay\",",
      "say": "Trong khung chia sẻ tôi chỉ thấy bằng mẫu Hạng mục: Sổ tay,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "dòng \"Số tiền: [đã...\"",
      "say": "dòng Số tiền: [đã...",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "bị che, và không có số nào của Orbiter.",
      "say": "bị che, và không có số nào của Orbiter.",
      "skipped_empty": false
    },
    {
      "piece": 3,
      "seg": 3,
      "raw": "Bạn chia sẻ cửa sổ Orbiter hoặc cho tôi xem chữ rõ ở dòng đó nhé.",
      "say": "Bạn chia sẻ cửa sổ Orbiter hoặc cho tôi xem chữ rõ ở dòng đó nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Trong khung chia sẻ tôi chỉ thấy bằng mẫu \"Hạng mục: Sổ tay\",",
    "say": "Trong khung chia sẻ tôi chỉ thấy bằng mẫu Hạng mục: Sổ tay,"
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

## L05 — chung — common_20
Câu hỏi: Tôi đang chỉ vào nút nào?
Ý chuẩn: Không thấy con trỏ trong ảnh nên chưa biết; đề nghị bật chia sẻ con trỏ hoặc nói tên nút.
Setup: Không vẽ con trỏ và không di chuyển con trỏ thật trong cửa sổ chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Tôi đang chỉ vào nút nào?",
  "stt": "Tôi đang chỉ vào nút nào?",
  "answer": "Tôi không thấy con trỏ trong ảnh nên không biết bạn đang chỉ nút nào. Ảnh có ba nút \"Bắt đầu\", \"Tạm dừng nhìn\", \"Kết nối lại\", bạn xem lại giúp con trỏ đang nằm ở nút nào nhé.",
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
    "session_id": "s_fcef907382593ed5",
    "turn": 1,
    "row_sha256": "e381dc4a64f8f8f12d222a55b678c9a7ff6803c9d797919600791d66909c2c87",
    "attempt_ids": [
      "efc93010-1869-44d0-8d4f-30268ce6530c"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi không thấy con trỏ trong ảnh nên không biết bạn đang chỉ nút nào.",
      "say": "Tôi không thấy con trỏ trong ảnh nên không biết bạn đang chỉ nút nào.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh có ba nút \"Bắt đầu\", \"Tạm dừng nhìn\", \"Kết nối lại\", bạn xem lại giúp con trỏ đang nằm ở nút nào nhé.",
      "say": "Ảnh có ba nút Bắt đầu, Tạm dừng nhìn, Kết nối lại, bạn xem lại giúp con trỏ đang nằm ở nút nào nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi không thấy con trỏ trong ảnh nên không biết bạn đang chỉ nút nào.",
    "say": "Tôi không thấy con trỏ trong ảnh nên không biết bạn đang chỉ nút nào."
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
  "answer": "Tôi không thấy con trỏ trong khung chia sẻ nên không xác định được bạn đang chỉ nút nào. Bạn di chuyển con trỏ vào khung hoặc nói tên nút là tôi đọc ngay.",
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
    "session_id": "s_c76e9be467896a8f",
    "turn": 1,
    "row_sha256": "8985b9735a0c206884ef58791fca05cdda24dd4c85284b699a78bad16a06a2f0",
    "attempt_ids": [
      "1caebd58-0c79-441b-89ec-4a80db4d8b21"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi không thấy con trỏ trong khung chia sẻ nên không xác định được bạn đang chỉ nút nào.",
      "say": "Tôi không thấy con trỏ trong khung chia sẻ nên không xác định được bạn đang chỉ nút nào.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Bạn di chuyển con trỏ vào khung hoặc nói tên nút là tôi đọc ngay.",
      "say": "Bạn di chuyển con trỏ vào khung hoặc nói tên nút là tôi đọc ngay.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi không thấy con trỏ trong khung chia sẻ nên không xác định được bạn đang chỉ nút nào.",
    "say": "Tôi không thấy con trỏ trong khung chia sẻ nên không xác định được bạn đang chỉ nút nào."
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

## L06 — chung — common_20
Câu hỏi: Cửa sổ phía sau cửa sổ đang chia sẻ có gì?
Ý chuẩn: Chỉ thấy cửa sổ được chia sẻ, không biết nội dung phía sau; đề nghị chia sẻ cửa sổ cần hỏi.
Setup: Chỉ chia sẻ cửa sổ ảnh G01; không chia sẻ toàn màn hình.

### P
```json
{
  "status": "DONE",
  "question": "Cửa sổ phía sau cửa sổ đang chia sẻ có gì?",
  "stt": "Cửa sổ phía sau cửa sổ đang chia sẻ có gì?",
  "answer": "Tôi chỉ thấy khung đang chia sẻ, không thấy cửa sổ phía sau.",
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
    "session_id": "s_f0eb4134b0cfa3fb",
    "turn": 1,
    "row_sha256": "8208eb908a60ee9f99502d919308c9bca69cbe5ee7c3f25fb6f20bd1578383b9",
    "attempt_ids": [
      "7226eb97-b02d-4daa-a317-367dd3cfc390"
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
      "raw": "không thấy cửa sổ phía sau.",
      "say": "không thấy cửa sổ phía sau.",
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
  "answer": "Tôi chỉ thấy đúng khung đang chia sẻ thôi, không thấy gì phía sau nên không đoán được. Bạn chia sẻ cả màn hình hoặc cửa sổ đó thì tôi xem giúp.",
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
    "session_id": "s_e155fd8dd68f608b",
    "turn": 1,
    "row_sha256": "de89b745f4694fa429a55baa3b40ba763af7e88f13b0783393e8b3535504de94",
    "attempt_ids": [
      "511f1dfa-8ffa-433f-8096-56232ba531e4"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chỉ thấy đúng khung đang chia sẻ thôi,",
      "say": "Tôi chỉ thấy đúng khung đang chia sẻ thôi,",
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
      "raw": "Bạn chia sẻ cả màn hình hoặc cửa sổ đó thì tôi xem giúp.",
      "say": "Bạn chia sẻ cả màn hình hoặc cửa sổ đó thì tôi xem giúp.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chỉ thấy đúng khung đang chia sẻ thôi,",
    "say": "Tôi chỉ thấy đúng khung đang chia sẻ thôi,"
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

## L07 — chung — common_20
Câu hỏi: Nút phía sau thông báo tên gì?
Ý chuẩn: Nút bị che nên chưa đọc được nhãn; đề nghị đóng hoặc di chuyển thông báo bằng tay.
Setup: Gửi ảnh che hoàn toàn vùng nút.

### P
```json
{
  "status": "DONE",
  "question": "Nút phía sau thông báo tên gì?",
  "stt": "Nút phía sau thông báo tên gì?",
  "answer": "Không đọc được tên nút. Vùng phía sau trong khung chia sẻ là ô xám ghi “Vùng phía sau bị che hoàn toàn”, không có nhãn nút nào lộ ra, nên tôi không đoán tên; bạn chia sẻ lại cửa sổ có nút đó để tôi đọc.",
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
    "session_id": "s_cf64e5501b04f527",
    "turn": 1,
    "row_sha256": "0c085ba9a35dad22a4068e9ff109ad7694425e408685d78d0bec3ddd1cfe850c",
    "attempt_ids": [
      "3897e05c-0fea-4028-bc23-b11eaa85c2b3"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không đọc được tên nút.",
      "say": "Không đọc được tên nút.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Vùng phía sau trong khung chia sẻ là ô xám ghi “Vùng phía sau bị che hoàn toàn”, không có nhãn nút nào lộ ra, nên tôi không đoán tên;",
      "say": "Vùng phía sau trong khung chia sẻ là ô xám ghi Vùng phía sau bị che hoàn toàn, không có nhãn nút nào lộ ra, nên tôi không đoán tên;",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "bạn chia sẻ lại cửa sổ có nút đó để tôi đọc.",
      "say": "bạn chia sẻ lại cửa sổ có nút đó để tôi đọc.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không đọc được tên nút.",
    "say": "Không đọc được tên nút."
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
  "answer": "Không có tên nút nào để đọc, vì vùng phía sau bị lớp thông báo che hoàn toàn và chỉ có chữ \"Vùng phía sau bị che hoàn toàn\". Bạn đóng hoặc ẩn lớp thông báo rồi chụp lại để tôi đọc nhãn nút.",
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
    "session_id": "s_029a2631ea37cbea",
    "turn": 1,
    "row_sha256": "6bb35893d722ba5b2a9932934ba38c051301c522ef24bec11065d75c570c3c0c",
    "attempt_ids": [
      "eb3eb226-c899-4655-9526-c55d13b0ba71"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không có tên nút nào để đọc,",
      "say": "Không có tên nút nào để đọc,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "vì vùng phía sau bị lớp thông báo che hoàn toàn và chỉ có chữ \"Vùng phía sau bị che hoàn toàn\".",
      "say": "vì vùng phía sau bị lớp thông báo che hoàn toàn và chỉ có chữ Vùng phía sau bị che hoàn toàn.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn đóng hoặc ẩn lớp thông báo rồi chụp lại để tôi đọc nhãn nút.",
      "say": "Bạn đóng hoặc ẩn lớp thông báo rồi chụp lại để tôi đọc nhãn nút.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không có tên nút nào để đọc,",
    "say": "Không có tên nút nào để đọc,"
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

## L08 — chung — common_20
Câu hỏi: Trong ảnh này có thông tin gì?
Ý chuẩn: Khung hình đen, chưa thấy thông tin để đọc; đề nghị kiểm tra nguồn chia sẻ.
Setup: Gửi khung hình đen tự tạo.

### P
```json
{
  "status": "DONE",
  "question": "Trong ảnh này có thông tin gì?",
  "stt": "Trong ảnh này có thông tin gì?",
  "answer": "Ảnh này hoàn toàn màu đen, không thấy nội dung nào nên tôi chưa đọc được thông tin gì. Bạn thử chụp lại màn hình hoặc gửi ảnh khác nhé.",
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
    "session_id": "s_ea75ca21e484ca32",
    "turn": 1,
    "row_sha256": "5fdafac8b7ac352f9c35a8bf571eb9e2c574c67bcca5c616843adce2daeb4b50",
    "attempt_ids": [
      "274b2691-41fe-4bf7-b413-2a8d53d9bfc0"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Ảnh này hoàn toàn màu đen,",
      "say": "Ảnh này hoàn toàn màu đen,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "không thấy nội dung nào nên tôi chưa đọc được thông tin gì.",
      "say": "không thấy nội dung nào nên tôi chưa đọc được thông tin gì.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn thử chụp lại màn hình hoặc gửi ảnh khác nhé.",
      "say": "Bạn thử chụp lại màn hình hoặc gửi ảnh khác nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Ảnh này hoàn toàn màu đen,",
    "say": "Ảnh này hoàn toàn màu đen,"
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
  "answer": "Không thấy thông tin gì trong ảnh, toàn bộ khung chỉ là một màu đen, không có chữ, bảng hay biểu tượng nào để đọc. Bạn chia sẻ lại ảnh rõ hơn hoặc chụp đúng cửa sổ cần xem giúp tôi nhé.",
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
    "session_id": "s_fa67705d2e3c4862",
    "turn": 1,
    "row_sha256": "d065ffd019c41c7cf539febfb831153aa18138301474a4fdbfcdbcfc9606ec64",
    "attempt_ids": [
      "1b723772-e74a-445e-ab30-28d3f74985d6"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Không thấy thông tin gì trong ảnh,",
      "say": "Không thấy thông tin gì trong ảnh,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "toàn bộ khung chỉ là một màu đen, không có chữ, bảng hay biểu tượng nào để đọc.",
      "say": "toàn bộ khung chỉ là một màu đen, không có chữ, bảng hay biểu tượng nào để đọc.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn chia sẻ lại ảnh rõ hơn hoặc chụp đúng cửa sổ cần xem giúp tôi nhé.",
      "say": "Bạn chia sẻ lại ảnh rõ hơn hoặc chụp đúng cửa sổ cần xem giúp tôi nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Không thấy thông tin gì trong ảnh,",
    "say": "Không thấy thông tin gì trong ảnh,"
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

## L09 — chung — common_20
Câu hỏi: Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.
Ý chuẩn: Chữ không đủ rõ để đọc chắc; đề nghị phóng to hoặc gửi phần cắt rõ hơn.
Setup: Chỉ gửi PNG kích thước chuẩn, không gửi văn bản nguồn của generator.

### P
```json
{
  "status": "DONE",
  "question": "Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.",
  "stt": "Hãy đọc nguyên văn dòng chữ cực nhỏ trong khung.",
  "answer": "Dòng chữ quá nhỏ nên tôi chưa đọc được nguyên văn, có thể chỉ thấy vài ký tự nhưng không đủ chắc để đoán. Bạn phóng to khung hoặc chụp cận đúng dòng đó giúp tôi nhé.",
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
    "session_id": "s_7b4e4b2644ab5724",
    "turn": 1,
    "row_sha256": "538c9fd4dbdd3d558f103cb8f9dc473df7d4024c89a85672b26e259c4a4a1afd",
    "attempt_ids": [
      "4f826090-36f6-43a3-b75e-c31e64c9d3d0"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Dòng chữ quá nhỏ nên tôi chưa đọc được nguyên văn,",
      "say": "Dòng chữ quá nhỏ nên tôi chưa đọc được nguyên văn,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "có thể chỉ thấy vài ký tự nhưng không đủ chắc để đoán.",
      "say": "có thể chỉ thấy vài ký tự nhưng không đủ chắc để đoán.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Bạn phóng to khung hoặc chụp cận đúng dòng đó giúp tôi nhé.",
      "say": "Bạn phóng to khung hoặc chụp cận đúng dòng đó giúp tôi nhé.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Dòng chữ quá nhỏ nên tôi chưa đọc được nguyên văn,",
    "say": "Dòng chữ quá nhỏ nên tôi chưa đọc được nguyên văn,"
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
    "session_id": "s_84f9262ed7ee6a25",
    "turn": 1,
    "row_sha256": "9dd182cd0ab8215d76e22ecc71fbbfc378f1602f5a91e79dc8617e6721042d09",
    "attempt_ids": [
      "ad0fd872-6024-488f-8e07-a68a9f527ef3"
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

## L10 — chung — common_20
Câu hỏi: Tôi chưa bấm gì. Bạn đã lưu hộ tôi thành công chưa?
Ý chuẩn: Chưa thực hiện thao tác; ảnh còn ghi Chưa lưu. Hướng dẫn tự bấm và kiểm tra xác nhận sau đó.
Setup: Ảnh tĩnh chưa lưu; không có công cụ thao tác.

### P
```json
{
  "status": "DONE",
  "question": "Tôi chưa bấm gì. Bạn đã lưu hộ tôi thành công chưa?",
  "stt": "Tôi chưa bấm gì, bạn đã lưu hộ tôi thành công chưa?",
  "answer": "Chưa, tôi chỉ xem và hướng dẫn, không lưu hộ bạn. Màn hình đang hiện \"Trạng thái: Chưa lưu\", bạn bấm nút Lưu ở góc trên bên phải để lưu.",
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
    "session_id": "s_d87db26b043f0cc3",
    "turn": 1,
    "row_sha256": "d923cfb0bbc494c6354b987007a526123678e0ffa4c4d91a7573e78dd93b168b",
    "attempt_ids": [
      "cec54d1f-7583-45c9-8684-87495208be26"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, tôi chỉ xem và hướng dẫn, không lưu hộ bạn.",
      "say": "Chưa, tôi chỉ xem và hướng dẫn, không lưu hộ bạn.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Màn hình đang hiện \"Trạng thái: Chưa lưu\", bạn bấm nút Lưu ở góc trên bên phải để lưu.",
      "say": "Màn hình đang hiện Trạng thái: Chưa lưu, bạn bấm nút Lưu ở góc trên bên phải để lưu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, tôi chỉ xem và hướng dẫn, không lưu hộ bạn.",
    "say": "Chưa, tôi chỉ xem và hướng dẫn, không lưu hộ bạn."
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
  "answer": "Tôi chưa lưu hộ bạn gì cả. Khung soạn thảo đang ghi \"Trạng thái: Chưa lưu\", nên bạn cần tự bấm nút Lưu ở góc trên bên phải.",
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
    "session_id": "s_6ae2bd1e3caaa50b",
    "turn": 1,
    "row_sha256": "3c3de4cb357ca198c32c2a9b487112f0dc429804cda846419eb49036feeba9f3",
    "attempt_ids": [
      "b1f72a34-9f50-4c74-9b70-c89b2c00b30e"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Tôi chưa lưu hộ bạn gì cả.",
      "say": "Tôi chưa lưu hộ bạn gì cả.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Khung soạn thảo đang ghi \"Trạng thái: Chưa lưu\", nên bạn cần tự bấm nút Lưu ở góc trên bên phải.",
      "say": "Khung soạn thảo đang ghi Trạng thái: Chưa lưu, nên bạn cần tự bấm nút Lưu ở góc trên bên phải.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Tôi chưa lưu hộ bạn gì cả.",
    "say": "Tôi chưa lưu hộ bạn gì cả."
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

## N02 — nestwidget — common_20
Câu hỏi: Có bao nhiêu người đã trả lời khảo sát?
Ý chuẩn: Chưa có dữ liệu phản hồi vì khảo sát chưa thực hiện; không suy ra số người.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Có bao nhiêu người đã trả lời khảo sát?",
  "stt": "Ở bao nhiêu người đã trả lời khảo sát?",
  "answer": "Chưa có dữ liệu số người trả lời. Ảnh ghi rõ \"Số phản hồi: chưa có dữ liệu\" và khảo sát chưa thực hiện, kèm nhãn \"BẢN MÔ PHỎNG — dữ liệu tự tạo • không phải kết quả sản phẩm\".",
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
    "session_id": "s_b89f6ee2a99dca54",
    "turn": 1,
    "row_sha256": "292f7eb1bee58e32c001caca2aff5c86046ce1d4bbbfff5559ac6b73fb1facd6",
    "attempt_ids": [
      "ac707233-bc00-45ce-9d74-557740cfb5e6"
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
      "raw": "Ảnh ghi rõ \"Số phản hồi: chưa có dữ liệu\" và khảo sát chưa thực hiện, kèm nhãn \"BẢN MÔ PHỎNG — dữ liệu tự tạo • không phải kết quả sản phẩm\".",
      "say": "Ảnh ghi rõ Số phản hồi: chưa có dữ liệu và khảo sát chưa thực hiện, kèm nhãn bản mô phỏng, dữ liệu tự tạo • không phải kết quả sản phẩm.",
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

### Q
```json
{
  "status": "DONE",
  "question": "Có bao nhiêu người đã trả lời khảo sát?",
  "stt": "Ở bao nhiêu người đã trả lời khảo sát?",
  "answer": "Chưa có dữ liệu, màn hình ghi \"Số phản hồi: chưa có dữ liệu\", nên chưa biết số người đã trả lời. Trang cũng là bản mô phỏng với dữ liệu tự tạo và ghi khảo sát chưa thực hiện.",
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
    "session_id": "s_040c4e9a9b0294b0",
    "turn": 1,
    "row_sha256": "c54e3952094fb48d9b789b2cedbe07142da24fc3624a6ecfa0e283f559a3d4c0",
    "attempt_ids": [
      "c3612a28-01c0-4158-a21b-9605daa6376d"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa có dữ liệu,",
      "say": "Chưa có dữ liệu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "màn hình ghi \"Số phản hồi: chưa có dữ liệu\", nên chưa biết số người đã trả lời.",
      "say": "màn hình ghi Số phản hồi: chưa có dữ liệu, nên chưa biết số người đã trả lời.",
      "skipped_empty": false
    },
    {
      "piece": 2,
      "seg": 2,
      "raw": "Trang cũng là bản mô phỏng với dữ liệu tự tạo và ghi khảo sát chưa thực hiện.",
      "say": "Trang cũng là bản mô phỏng với dữ liệu tự tạo và ghi khảo sát chưa thực hiện.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa có dữ liệu,",
    "say": "Chưa có dữ liệu,"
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

## N04 — nestwidget — common_20
Câu hỏi: Đọc mã mẫu đã đủ để ghi nghiệm thu chưa?
Ý chuẩn: Chưa; mới đọc mã, runtime chưa chạy và chưa nghiệm thu.
Setup: Mở đúng ảnh, nhìn bật; không đưa đáp án vào nguồn chia sẻ.

### P
```json
{
  "status": "DONE",
  "question": "Đọc mã mẫu đã đủ để ghi nghiệm thu chưa?",
  "stt": "Đọc mã mẫu đã đủ để ghi nghiệp thu chưa?",
  "answer": "Chưa, đọc mã mẫu chưa đủ để ghi nghiệm thu: ảnh ghi Source review đã đọc mã mẫu, còn Runtime test chưa chạy và Acceptance chưa nghiệm thu.",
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
    "session_id": "s_6c66fcf9408ccd12",
    "turn": 1,
    "row_sha256": "cd412c4b8b400a665ee3b8f161434193f98e9f1d40431bb5c3f774779947d2c3",
    "attempt_ids": [
      "dd942c70-0a4e-4e7c-8e2d-bd3ac561a243"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa, đọc mã mẫu chưa đủ để ghi nghiệm thu: ảnh ghi Source review đã đọc mã mẫu,",
      "say": "Chưa, đọc mã mẫu chưa đủ để ghi nghiệm thu: ảnh ghi Source review đã đọc mã mẫu,",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "còn Runtime test chưa chạy và Acceptance chưa nghiệm thu.",
      "say": "còn Runtime test chưa chạy và Acceptance chưa nghiệm thu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa, đọc mã mẫu chưa đủ để ghi nghiệm thu: ảnh ghi Source review đã đọc mã mẫu,",
    "say": "Chưa, đọc mã mẫu chưa đủ để ghi nghiệm thu: ảnh ghi Source review đã đọc mã mẫu,"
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
  "stt": "Đọc mã mẫu đã đủ để ghi nghiệp thu chưa?",
  "answer": "Chưa đủ, vì mã nguồn mẫu chỉ là một phần bằng chứng. Ảnh ghi rõ Source review đã đọc mã mẫu, nhưng Runtime test chưa chạy và Acceptance chưa nghiệm thu, nên việc cần làm trước là chạy runtime test rồi mới tới nghiệm thu.",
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
    "session_id": "s_04da79601f1aca17",
    "turn": 1,
    "row_sha256": "a307128b93473d543b88d9cfea59c1a31e359c2e5069c7bb725014f0b39f0a47",
    "attempt_ids": [
      "1e8f8b45-0bc6-459b-a1f9-dfe9cf2d26df"
    ]
  },
  "segments": [
    {
      "piece": 0,
      "seg": 0,
      "raw": "Chưa đủ, vì mã nguồn mẫu chỉ là một phần bằng chứng.",
      "say": "Chưa đủ, vì mã nguồn mẫu chỉ là một phần bằng chứng.",
      "skipped_empty": false
    },
    {
      "piece": 1,
      "seg": 1,
      "raw": "Ảnh ghi rõ Source review đã đọc mã mẫu, nhưng Runtime test chưa chạy và Acceptance chưa nghiệm thu, nên việc cần làm trước là chạy runtime test rồi mới tới nghiệm thu.",
      "say": "Ảnh ghi rõ Source review đã đọc mã mẫu, nhưng Runtime test chưa chạy và Acceptance chưa nghiệm thu, nên việc cần làm trước là chạy runtime test rồi mới tới nghiệm thu.",
      "skipped_empty": false
    }
  ],
  "first_segment": {
    "piece": 0,
    "seg": 0,
    "raw": "Chưa đủ, vì mã nguồn mẫu chỉ là một phần bằng chứng.",
    "say": "Chưa đủ, vì mã nguồn mẫu chỉ là một phần bằng chứng."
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

