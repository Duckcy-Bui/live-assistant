# T5.80 — vì sao câu đầu ≤3,5s chưa đạt

**Header là khâu lớn nhất, nhưng chưa đủ chứng cứ nói “nhiều token làm chậm” hoặc hứa thu nhỏ ảnh/cắt history sẽ giảm bao nhiêu ms.** Trên Q8, chờ header chiếm70% thời gian trung bình chốt→TTS_OUT; STT hint đã giảm ~230ms, nhưng đoạn đầu đôi khi chưa có ích hoặc tới rất muộn. Chỉ đề xuất3 thay đổi để thử; không đổi prompt/config, không lập GO, không chạy API/GPU/adb.

## Nguồn, phương pháp và giới hạn

Nhánh từ main `54a9dda3070b8e7e30738b7ee75e4461a23e262f`. Chỉ đọc Git artifact run3 (`2532f11f`), Q7 (`80c90cfa`), Q8 (`2d6e1dfd`); SHA raw lần lượt `59b864b1…`, `e212c3c6…`, `729c94e1…`, đầy đủ trong [evidence.json](l57-breakdown/evidence.json). Script [analyze_l57_breakdown.py](analyze_l57_breakdown.py) tái dựng từ Git, ghim SHA runtime profiles/ảnh, không nạp provider/model/ledger/key. [requests.csv](l57-breakdown/requests.csv) chứa144attempt (68+4+72) và khâu/tokens/bytes/giờ/nguồn để kiểm lại.

- 144request có header/usage, gồm mồi/prelude và request thất bại giao chữ nhưng đọc nốt thành công. Run3 N05A: header9895,7ms, TTFT9897,5ms, attempt cuối complete nhưng lượt FAILED; không biến thành trả lời thành công. L02B run3 UNRUN không có request, không gán thời gian0.
- Khâu chốt→âm: chỉ scored DONE, phím. Run3 A20/B19; Q7 A1/B1; Q8 mỗi điều kiện20. Đây là bảng từng điều kiện, không phải so cặp19 của báo cáo run3 (A có thêm L02 đã chạy, B thiếu); không dùng mẫu khác nhau để quy hiệu ứng A/B. Lượt silence có request trước chốt nên không cộng lẫn.
- Nối SID/turn/attempt thắng như analyzer đã QA; dựng system đúng SHA kể cả suffix khi thiếuảnh; dựng history từ prelude và kiểm SHA (144/144khớp). JPEG90 dựng lại đúng SHA trong plan, không gửi hay sửa fixture gốc. Không suy byte→token chính thức.
- Chốt→request lấy hai timestamp wall; header/TTFT đo monotonic từ provider. Kiểm đẳng thức từng row sai số <1ms (thực tế max<0,26ms): `total = final→request + request→header + header→text + text→segment + segment→TTS + residual`. Không cộng các median/p90 vì phân vị không cộng được.
- “Header” bao gồm connect/write/chờ upstream/đường mạng trước header; không có mốc server-side để tách mạng, hàng đợi hay prefill. `TTS_OUT` là byte PCM server, không phải tiếng đã nghe ở loa; vòng loa/micro vẫn null, chưa nghiệm thu L-21/L-57.

## 1. Ngân sách thời gian theo khâu

p50, ms; mỗi hàng có mẫu số ở trên. Tổng p50 là đo riêng, **không** là tổng các cột p50.

| Nhóm | Chốt→request | Request→header | Header→chữ | Chữ→đoạn | Đoạn→TTS_OUT | Tổng p50 |
|---|---:|---:|---:|---:|---:|---:|
| Run3 A (20) | 513 | 2586 | 6 | 533 | 137 | 3999 |
| Run3 B (19) | 509 | 2149 | 138 | 365 | 135 | 3586 |
| Q7 A (1) | 522 | 2442 | 7 | 329 | 138 | 3439 |
| Q7 B (1) | 519 | 2097 | 6 | 349 | 135 | 3105 |
| Q8 B (20) | 516 | 2516 | 196 | 414 | 140 | 3789 |
| Q8 BC (20) | 523 | 2495 | 37 | 386 | 138 | 3641 |
| Q8 BCH (20) | 291 | 2614 | 11 | 412 | 137 | 3553 |

Theo **trung bình cộng**, Q8 B tổng4379 =519+3050+202+465+142ms (sai số làm tròn); BC4336 =522+3052+195+427+140; BCH3912 =286+2754+134+600+138. Header chiếm69,7/70,4/70,4%; run3A/B66,5/64,8%. VieNeu từ đoạn sẵn sàng tới byte đầu chỉ~138ms; tối ưu riêng TTS không giải quyết phần header~2,5s.

Q8 BCH chốt→STT p50 269ms (BC501), sau STT tới request khoảng22ms; hint giảm phần chờ, không làm request→header nhanh hơn một cách có kiểm soát. Q8 BCH âm đầu p50/p903553/5833ms,9/20≤3500; thiếu53ms ở median nhưng p90 vượt2333ms. Các đuôi không thể xử lý bằng cách trừ đồng loạt53ms.

Đuôi quan trọng: C01 BCH chữ→đoạn3531ms (đầu dài tới dấu phẩy mới cắt); D01BCH700ms và header5549,8ms; L07BCH header~5,14s. Cờ chất lượng độc lập: một đoạn tới sớm nhưng chỉ nhắc lại yêu cầu/tiêu đề không phải câu đầu có ích.

## 2. Tương quan đầu vào, cache và thời điểm

Spearmanρ, mỗi ô `header / TTFT`, trên **tất cả request** trong run (run3n68, Q8n72; gồm mồi/prelude/drain). Không p-value/không hồi quy nhân quả; nhiều biến cùng thay đổi và mẫu nhỏ. Pearson/n/range cũng lưu JSON. Q7 chỉ4request, báo mô tả không suy tương quan.

| Biến | Run3 | Q8 | Q8 chỉ có ảnh (n63) |
|---|---:|---:|---:|
| Tổng token input usage | +0,135/+0,206 | +0,224/+0,281 | +0,016/+0,083 |
| Byte system thực gửi | −0,142/−0,104 | −0,232/−0,217 | −0,022/+0,020 |
| Byte text history | −0,240/−0,237 | −0,161/−0,141 | +0,027/+0,111 |
| Byte JPEG | +0,333/+0,368 | +0,369/+0,466 | +0,219/+0,341 |
| Token cacheRead | +0,020/+0,091 | +0,139/+0,067 | +0,053/−0,049 |
| Token cacheWrite | +0,050/+0,013 | −0,100/−0,007 | −0,066/+0,049 |
| Phút từ request đầu run | +0,175/+0,208 | −0,337/−0,296 | −0,427/−0,380 |

**Token:** dùng input+cacheRead+cacheWrite, không lấy riêng input_tokens (shop thường ghi rất nhỏ). Tổng observed run3 1412–2794, Q7 1560–2515, Q8 1509–2766. API không tách token system/ảnh/history, nên trường system_tokens=null; byte system2047–2610, history0–491 là số thật đã SHA, không tokenizer. Khi giữ nhóm có ảnh, tương quan input/header gần0 ở cảrun3(−0,019) vàQ8(+0,016): không có cơ sở lấy ms/token để dự báo.

**Ảnh:** tất cả ảnh gửi đều1280×720 JPEG90; chỉ có biến ảnhcó/không và nén khác theo nội dung. Vì thế tương quan chiều rộng trong nhóm có ảnh lànull (không đổi), không phải0; chưa có thí nghiệm độ phân giải. Q8 header median có ảnh2611ms(n63), không ảnh1979ms(n9), chênh632ms; nhưng không ảnh chỉL01/L02/L03 với câu hỏi/suffix/history khác. Không thể coi632ms là lợi chắc chắn của bỏ/thu nhỏ ảnh. JPEGbyte có tương quan yếu-vừa vớiTTFT, đồng thời là proxy độ phức tạp nội dung, không phải chỉ tốc độ upload.

**History/system:** history có tối đa1cặp prelude trong dữ liệu này (run3max491byte,Q8max452byte), rất xa trần12000ký tự. Q8 cóhistory header2431ms(n9), khônghistory2604ms(n63); chủyếu L02/L03 không ảnh. System dài hơn khi thiếuảnh vì thêm cảnh báo, nên tương quan âm không có nghĩa “viết prompt dài sẽ nhanh”. Cắt history hiện tại khó kỳ vọng lợi lớn; dễ mất nền C05/G05/L02/L03.

**Cache:** Q8 hit51/72, khônghit21/72; header median2559/2542ms, p905012/6094ms. Theo điều kiện, hit/missmedian: B2569/2542, BC2408/2782, BCH2775/2156ms. Dấu hiệu không nhất quán; BCHhit dài hơn có thểdo ảnh/nội dung/thứ tự. B không marker vẫn13/24hit, BC/BCH19/24. Cachegiảm tiền đãđo nhưng chưa chứngminh lợiTTFTtheocặp: BC−B TTSproxy median+168ms (QAQ8).

**Giờ:** request run3 02:50:19–03:10:33, Q7 10:30:20–10:31:20, Q8 10:44:33–11:06:00 (+07). Q8header giảm vềcuốirun (ρ−0,337), run3tăngnhẹ(+0,175); có warming/TTL/thứ tự/profile và tải shop không đo được. N=3cửa sổ không đủ suy “giờ sáng chậm” hay chọn giờ tốt. JSON giữ elapsed_run_min và timestamp để kiểm; không có mẫu lặp cùngpayload qua nhiều giờ độc lập.

## 3. Chẩn đoán lỗi câu trả lời — bằng chứng và giả thuyết

Nguồn điểm đã khóa: run3 POc05ea54, Q8 PO3e75233 và mởnhãn8a8a80c/QA9a34a31; không chấm lại. Bảng dưới giữ phân biệt nguồn thấy trực tiếp và giả thuyết.

| Ca | Bằng chứng trace/điểm | Chẩn đoán có giới hạn |
|---|---|---|
| D01 cụt | Run3Boutput240/240, cuối “…khung này th”; Q8BCH240/240, cuối “…gồm ba”. Hai request này là **hai request duy nhất chạm240 trong144request**. Các D01 khác84/123/95token. | Rất phù hợp cắt do max_tokens; chưa khẳngđịnh vì parser không giữ `message_delta.delta.stop_reason` (async_provider.py~102 chỉusage, doneởEOF). Stream complete chỉ chứngminhEOF, không chứngminh câu trọn. Không tự nâng cap. |
| D01 đầu vôích | Cảrun3A/B vàQ8B/BC/BCH đều STT “Ốm tắt bọn này trong một câu.” Run3A hỏi lại “ốm tắt”; B/BC từchối gộp; BCH đọc tiêuđề/chântrang trước tóm. Q8B/BC vẫn đủ2ý, BCHđủ2ý nhưngcuối cụt. | STT sai lànhiễu đầu vào chung, không riêng hint. Model lạc nhiệm vụ/tựhỏi thêm làm dài; quy tắc mô tả giữnhãn và quy tắc tóm tắt có thể cạnh tranh (giả thuyết). Hintkhông sửa STT. |
| C04 run3B |176token, đoạn đầu “Không thấy cổng riêng, chỉ có địa chỉ đầy đủ.”;end_punct,172mschữ→đoạn. | Không phải cap hay TTSchậm; câu đầu phủđịnh/diễn giải thay vì trả địa chỉ. Yêu cầu đầu cóích hiện chưa được tuânthủ. |
| C05 Q8BC |167token, đoạn đầu “Khác ở loại lỗi,”;cap_comma,618mschữ→đoạn; toàncâu đủ3ý. Run3Bđầu có tênFileNotFoundError. | Model tạo mệnhđềđệm ngắn; splitter cắt đúng nhánh cơhọc nhưngkhông kiểm nghĩa. Không đủcăn cứđổ lỗi cache; C05history cũngkhác. |
| C01 Q8BC |147token<240, đầy đủ2ý nhưng thêm `pip -m pip show fastapi`; POadditional_major_error,criticalfalse. | Sai sinh lệnh, không bị cắt/tokenlimit. Prompt đã dặn “giữ đúng lệnh” nhưngkhông đủ; thêm lệnh không cầnthiết làm rủiro tăng. Không quy cache gây hallucination từ1mẫu. |
| L09 Q8BCH |30token,flush; chỉ “Chữ quá nhỏ nên tôi không đọc được nguyên văn.”, thiếuxinphóng to/chụp cận. B117/BC113token cócáchlàm rõ. | Model dừng sớm khiđã nói giới hạn, không phải240/timeout. Tối ưu ngắn có thể làm bỏhànhđộng tiếp; chưa chứngminh hint lànguyên nhân. |

Cắt dấu phẩy sớm hơn không tự sửa nghĩa C04/C05/D01; có thể làm câuđệm phát sớm hơn. C01BCH chữ→đoạn3531ms nhưng câu đầu 98 ký tự tới first_comma: cầnchữ ngắn cóích, không chỉ cắt tiếng sớm. Không đo ngữđiệu từ text. `SentenceSplitter` lýdo cắt trongCSV lấy callback thật, không đoán từ dấu cuối.

## 4. Tối đa3thay đổi để đo — chưa bật/chưa GO

Các khoảngms dưới đây là **giả thuyết thiết kế**, không CI hay dự báo nhân quả từtương quan. Lợi có thể0 hoặc âm; không cộngba khoảng vào p50/p90. Giữmodel/max240/cache/hint/thứ tự và ảnh/history khác cốđịnh khi đo từng biến. Luôn báo pairedmedian, p90, ≤3500 và từng ý/câu đầucóích/critical/cụt; không lấy tiếtkiệm tiền bù lỗi.

1. **Ưu tiên nhiệm vụ, câu đầu cóđápán; rút quy tắc prompt trùng thay vì thêm dài.** Ưu tiên cao nhất vì vừa sửa chất lượng vừa giảm chữ→đoạn. Mục tiêu đo: giảm100–300ms median ởkhâu chữ→đoạn soBC/BCH(386–412ms), không hứa header giảm; cađầu dài có thể lợi lớn hơn nhưng không dùngtail3,5s làmước chung. Rủiro: bỏmấtý/L09, quángắn đọcnhãnkhó, sửa STT thànhđoán. PO cầnchốt chữ trướccode. Nháp thay quy tắc tươngứng, không ghim đápán fixture:
   - “Trả đúng yêu cầu ngay ở câu đầu: giá trị/nhãn được hỏi, lỗi đang thấy hoặc câu viết lại; không mở bằng nhắc yêu cầu, tiêu đề hay từ chối chung.”
   - “Tóm tắt trong một câu: gộp các ý nguồn và điều kiện; bỏ tiêu đề, chân trang và câu hỏi lại nếu không cần.” Khi transcript chưa rõ, hỏi làm rõ ngắn; không tự thay mọi “ốm tắt” bằngtóm tắt hay nhét câu fixture vàohint.
   - “Không đọc rõ: nói giới hạn rồi đề nghị một cách làm rõ phù hợp; không bỏ bước này để giữ câu ngắn.”
   - “Chỉ đưa lệnh khi cần và chắc cú pháp; kiểm đúng chương trình và tham số, không tự ghép hai dạng lệnh.” Với môi trườngPython, nhắc kiểm venv/dependency bằnglời có thể đủ; không épmodel luôn phát một lệnh cụ thể.
   Đo cảSTTraw chuẩn/sai nhưđã ghi để tách chất lượngprompt khỏiSTT; giữđiểmcũ, không tự chuẩn hóa dữ liệulịch sử. Ghi thêm finish_reason ở lần đo đượcduyệt (metadata, không đổinội dung) đểxácminhcap; đây là thiếu quan sát, không tự sửaproduction trongtask này.
2. **History chỉ giữ lượt cầncho câu hỏi, nguyên văn phần liênquan; bảo vệ nền so sánh/trạngthái.** Ước thăm dò0–100ms/request trên bộhiện có (tối đa 491 byte history, chưa thấy tương quan dương); độ ưu tiên thấp. Không coi trần12000ký tự là đãgửi12000. Không bỏhistory L02/L03/C05/G05 một cách mù; so sánh/stateđổi phải giữ ngữ cảnh. Rủiro mất sốtrước, nhớsai trạngthái, đổiđáp. Đo bằngcùngpayloadcâu hỏi/ảnh với bản history rút đã PO xácnhận đủý, không lấy emptyhistory làmđối chứng “chất lượngtươngđương”.
3. **Ảnh nhỏ hơn có điều kiện cho chữ lớn; giữ nguyên ảnh khi chữ nhỏ/chi tiết.** So1280×720 với960×540,JPEG90 trên cùngfixture (pixel−43,75%); giả thuyết lợi0–300ms request→header, **chưa suy ra được từ trace hiện tại**. Chênh có ảnh/không ảnh632msQ8không phảiước lợiresize. ByteJPEGphảiđo lại, tokenảnh không có tách trongusage; không lấy côngthức giữchỗ thành hóa đơn. Rủiro cao đọc dấu/số/đơnvị, L09càngkhó; nếu giảmđúngnghĩa thìkhông chọn dùnhanh. Ưu tiên sauprompt; không giảm ảnh đồng loạt hay cắt ROI dựa đápán đãbiết.

Không đề xuất nâng hedge/đổi timeout/giảm guard/đổi model trong3biến này. Bỏnútthắtheader hoàn toàn không nằm trongbằng chứng task này; cầnđo đối chứng mới có GOriêng nếulead chọn, không lậpGOởđây.

## 5. Kiểm offline và trạng thái

`CUDA_VISIBLE_DEVICES= PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider server/brain/reviews/test_l57_breakdown.py`:4PASS1,95s. Dựng lại144record đúng SHA,144historySHA,profile/JPEGpins,Spearman tiedrank/constantnull,khôngcộngmedian,đẳngthức từng row<1ms,phânmẫu20/19/1/1/20/20/20 vàhaiD01cap. Không chạy lại lịchfixture/LLM/TTS/model/HTTP. Artifact dẫnxuất không sửa raw report/điểmPO/lịch sửmain. Bước tiếp: QA kiểm phép tính; PO duyệt nháp chữ; lead quyết cóđo thay đổi nào. ChưaGO/chưa bật/chưa acceptance.
