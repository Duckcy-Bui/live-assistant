# B2-ngắn c3a2abb — ĐẠT byte/SHA, chưa đo chất lượng

Ghim tài liệu `c3a2abb3642883f4505e55b2e20a648d5f89092a:docs/spec/prompt-b2-short-draft.md`, nguồn loader/manifest Chung/NestWidget `a608a36e7df4308d672c6f3acf41543c8bf8c4f6`, Code/Tài liệu B2 đầy đủ `fdd6421194873eacae79cd4f8a625d851c54b6aa`.

Checker stdlib độc lập chỉ đọc Git. Đã đọc nguồn loader để xác nhận chính xác `shared.strip() + "\n\n" + private.strip()` và trần byte UTF-8 sau ghép; không nhập ứng dụng/loader, không ghi profile. Dùng đúng mỗi hồ sơ riêng, không cộng bốn hồ sơ.

System sau strip **1560 byte**, SHA `c77d92dfdb45912dbeb04008564f0da23464c61e141f6b32edc7ff7211959e19`.

| Hồ sơ | Byte riêng sau strip | Tổng gồm 2 LF | Còn dưới2400 |
|---|---:|---:|---:|
| Code | 654 | 2216 | 184 |
| NestWidget | 746 | 2308 | 92 |
| Viết tài liệu | 762 | 2324 | 76 |
| Chung | 403 | 1965 | 435 |

**4/4 tổ hợp ≤2400 và cả bốn SHA chuỗi ghép khớp bảng PO.** Các block Code/Tài liệu đúng nguyên byte B2 đầy đủ; Chung/NestWidget đúng nguyên byte Git nguồn. Không sửa manifest, initial_prompt hoặc loader. Full SHA từng tổ hợp, SHA tài liệu và loader ở `bench/results/b2-short-review/check.json`; tái lập `CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 .venv/bin/python tests/fixtures/b2-short-review/verify.py` từ QA (hoặc dùng venv cây chính).

Đây là bản dự phòng khác byte/SHA với B2 Q11. **Không đưa B2-ngắn vào Q11**, không dùng kết quả B2 đầy đủ làm nghiệm thu bản ngắn, không bật mặc định. Byte đúng không chứng minh giữ đủ ý/nhanh hơn/chất lượng runtime. Không API/key/GPU/ADB/GO hoặc ghi tệp sản phẩm.
