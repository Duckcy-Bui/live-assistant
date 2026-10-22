# Bảng giọng VieNeu-TTS v3 Turbo (L-37, T4.40)

- **Nguồn:** file `vieneu/assets/voices_v3_turbo.json` trong gói `vieneu` 3.8.3, chính file mà engine đọc. Đã cài ở `~/.cache/la-voice-ttsr/venv-vieneu/lib/python3.12/site-packages/vieneu/assets/voices_v3_turbo.json`.
- **Model:** https://huggingface.co/pnnbao-ump/VieNeu-TTS-v3-Turbo (Apache-2.0). Repo: https://github.com/pnnbao97/VieNeu-TTS
- **ID** là chuỗi trong cột "ID dùng trong config", viết đúng hoa thường và có dấu. Bí danh cũng dùng được, máy chủ tự quy về ID gốc.
- Thẻ model nói 23 giọng; gói 3.8.3 có 25 giọng, đúng như bảng dưới. Mặc định của gói là `Hải Đăng`; dự án chọn `Ngọc Huyền` (L-37).
- **Đổi giọng:** trong `config/config.toml`, ở mục `[[tts.chain]]` có `engine = "vieneu_local"`, sửa khoá `voice`, ví dụ `voice = "Ngọc Huyền"`. Khởi động lại máy chủ để áp dụng.
- **"Minh Quân" là bí danh của "Hải Đăng".** Số đo T4.37 ghi "Minh Quân" chính là giọng này.

| # | ID dùng trong config | Nam/Nữ | Vùng | Phong cách | Bí danh | Nổi bật |
|---|---|---|---|---|---|---|
| 1 | `Adam bựa` | Nam | Bắc | tự nhiên | — | ⭐ 1 |
| 2 | `Trúc Ly` | Nữ | Bắc | tự nhiên | — | ⭐ 2 |
| 3 | `Thiện Minh` | Nam | Bắc | kể chuyện / đọc truyện | Anh Khôi | ⭐ 3 |
| 4 | `Mai Anh` | Nữ | Bắc | tin tức | — | ⭐ 4 |
| 5 | `Hải Đăng` (mặc định của gói vieneu) | Nam | Bắc | tự nhiên | Minh Quân Pro, Minh Quân | ⭐ 5 |
| 6 | `Thùy Dung` | Nữ | Nam | tin tức | — | ⭐ 6 |
| 7 | `Thiền Tâm Đức` | Nam | Bắc | kể chuyện / đọc truyện | — | ⭐ 7 |
| 8 | `Ngọc Huyền` **(mặc định dự án, L-37)** | Nữ | Bắc | tự nhiên | — | ⭐ 8 |
| 9 | `Quang Sơn` | Nam | Trung | tự nhiên | — | ⭐ 9 |
| 10 | `Ngọc Trân` | Nữ | Trung | tự nhiên | — | ⭐ 10 |
| 11 | `Minh Đức` | Nam | Bắc | tin tức | — | — |
| 12 | `Phạm Tuyên` | Nam | Bắc | tự nhiên | — | — |
| 13 | `Thái Sơn` | Nam | Nam | kể chuyện / đọc truyện | — | — |
| 14 | `Xuân Vĩnh` | Nam | Bắc | tự nhiên | — | — |
| 15 | `Thanh Bình` | Nam | Bắc | kể chuyện / đọc truyện | — | — |
| 16 | `Ngọc Linh` | Nữ | Bắc | kể chuyện / đọc truyện | — | — |
| 17 | `Đoan Trang` | Nữ | Bắc | tự nhiên | — | — |
| 18 | `Thục Đoan` | Nữ | Nam | kể chuyện / đọc truyện | — | — |
| 19 | `Minh Triết` | Nam | Nam | tin tức | — | — |
| 20 | `Mỹ Duyên` | Nữ | Nam | kể chuyện / đọc truyện | — | — |
| 21 | `Quỳnh Anh` | Nữ | Bắc | kể chuyện / đọc truyện | — | — |
| 22 | `Đức Trí` | Nam | Nam | kể chuyện / đọc truyện | — | — |
| 23 | `Kim Thanh` | Nữ | Nam | kể chuyện / đọc truyện | — | — |
| 24 | `Adam` | Nam | Nam | tự nhiên | — | — |
| 25 | `Quốc Tuấn` | Nam | Bắc | tự nhiên | Mạnh Dũng | — |

Số đo T4.37 (`docs/spike/voice.md` mục 16): Ngọc Huyền WER 1,6–2,1%, Hải Đăng ("Minh Quân") WER 4,0%; byte đầu ~0,11 s trên RTX 3050.
