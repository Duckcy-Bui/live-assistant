Fixture hoàn toàn GIẢ của review997188a, không log A06 hoặc hội thoại chủ dự án.
QaA4CandidateReviewTest.kt chạy trong archive ứng viên, xuất các dòng moc và
nghe_lai từ DieuPhien thật với đồng hồ/nhận giọng/nguồn trả lời/TTS giả.
qa-a4-word.txt gồm hai bối cảnh riêng (Xong và Doan), mỗi bối cảnh hai lượt;
không ghép chúng thành một SID. qa-a4-frames.txt dùng BangChungKhung.moTa thật,
byte ảnh và điểm pixel giả; prefix NguonShop được dựng theo schema đã kiểm
bằng owner test trong bộ286. Đây là kiểm tên trường/identity, không so ảnh thật.
Các .txt được chép nguyên byte từ build/qa-a4-*.log của archive QA997188a.
Không đổi quyền/chuyển log cá nhân thành fixture; không GO/API/adb/thiết bị.
