# lotus — The LOTUS initiative for open knowledge management in natural products research

Rutz và cs., eLife 2022, [10.7554/eLife.70780](https://doi.org/10.7554/eLife.70780) (đọc miễn phí).
Mình đọc: toàn văn bản eLife, thêm mã nguồn `lotus-processor` và `lotus_exporter.py`.

**Ba câu:** LOTUS gom hơn 30 cơ sở dữ liệu về hợp chất thiên nhiên thành các bộ ba *hợp chất – sinh vật – tài liệu gốc*. Dữ liệu được làm sạch tự động, kiểm tay một mẫu nhỏ, rồi đưa lên Wikidata. Đây là nguồn chính cho cạnh `FOUND_IN` của mình.

## Đọc theo bài

| Mục trong bài | Ý chính | Đọc kỹ? |
|---|---|---|
| Introduction | Một "occurrence" cần đủ ba thứ: cấu trúc, sinh vật, tài liệu thực nghiệm. KNApSAcK chưa chuẩn hóa tên sinh vật, NAPRALERT không mở, NPAtlas chỉ có vi sinh vật | Lướt |
| Accommodating principles… | Chọn Wikidata vì mở, CC0, ai cũng sửa được. Điểm yếu: SPARQL khó, không tìm được theo cấu trúc | Lướt |
| Blueprint (Figure 1) | Bốn bước: harmonization → processing → validation → dissemination | Xem hình |
| **Data processing and validation** | 2,5 triệu+ dòng vào, giữ lại 750.000+ (khoảng 30%). Kiểm tay 420 cặp để đặt luật lọc, rồi kiểm thêm 100 cặp: **97% đúng** | **Kỹ** |
| User interaction (Table 2) | Ví dụ truy vấn SPARQL | Bỏ qua được |
| Data interpretation (Table 3, Figure 4) | Số liệu tổng quan, xem bên dưới | Xem bảng và hình |
| Figure 5 | Các nguồn con trùng nhau rất ít, nên gom nguồn là có ích | Lướt |
| **Shortcomings and challenges** | Tác giả tự nêu lỗi: chuẩn hóa có thể làm hỏng cấu trúc đúng; tên sinh vật mơ hồ; vẫn có cặp sai đã lên Wikidata | **Kỹ** |
| **Methods: Biological organisms, Dictionaries, Translation** | Cách nối tên thường và tên thuốc Trung Quốc sang tên khoa học | **Kỹ** (cho C3) |
| **Methods: Data validation** + Appendix 2 | Ba tiêu chí chấm, luật lọc, bảng precision/recall | **Kỹ** (cho C2) |

## Số liệu đáng nhớ

- Kết quả phát hành: 750.000+ cặp có tài liệu, 290.000+ cấu trúc, 40.000+ sinh vật, 75.000+ tài liệu.
- Thực vật (Table 3): 28.439 sinh vật, 342.891 cặp (tính theo cấu trúc 2D).
- Độ thưa (Figure 4): trung bình 11 cấu trúc mỗi sinh vật và 3 sinh vật mỗi cấu trúc. Một nửa sinh vật có từ 5 cấu trúc trở xuống. Một nửa cấu trúc chỉ được báo cáo ở một sinh vật.
- Kiểm định (Appendix 2):

  | Mẫu | Kết quả |
  |---|---|
  | 420 cặp đầu | đúng/giữ 279, sai/giữ 15, đúng/loại 28, sai/loại 98. Tổng đã hiệu chỉnh: precision 0,96; recall 0,89; F0,5 0,91 |
  | 100 cặp sau | 97 đúng, 3 không |

- Tên sinh vật: 88.395 chuỗi "sạch" → 43.936 tên chuẩn (50%) → 32.285 lên Wikidata (37%).
- Từ điển tên thường: 181.891 cặp; tên thuốc Trung Quốc: 7.070 cặp. Không có từ điển tiếng Việt.

## Trả lời câu hỏi đọc (nháp, để bạn đối chiếu)

**Họ kiểm occurrence thế nào?** Một cặp chỉ được coi là đúng khi đủ ba điều: (i) tài liệu có mô tả cấu trúc đó, (ii) tài liệu có nhắc sinh vật đó, (iii) tài liệu nói chất đó *có trong* sinh vật đó.

**Có ước tính tỷ lệ lỗi không?** Có, 97/100 ở mẫu thứ hai. Mẫu chỉ có 100 cặp nên khoảng tin cậy 95% là 91,5–99,0% (mình tính, Wilson).

**Cột `manual_validation` từ đâu ra?** Bài **không nhắc** tên cột này. Mình tra mã nguồn:
- `ssot_union_wikidata.R` gán `Y` cho những cặp nằm trong tập tác giả đã chấm tay là đúng.
- `lotus_exporter.py` của bản 260413 đặt mọi dòng là trống, rồi chép lại các `Y` từ bản trước.
- ⇒ Ô trống nghĩa là **"không nằm trong mẫu kiểm tay"**. Nó không có nghĩa là "sai" hay "chưa ai lọc".

## Dùng cho KGVHerb (ý của mình, không có trong bài)

- **C2, guideline gán nhãn:** ba tiêu chí (i)–(iii) dùng được gần như nguyên vẹn để chấm "nguồn có nói đúng claim `FOUND_IN` không", và có bài để trích.
- **C2, câu không trả lời được:** dữ liệu rất thưa và thiên về chất mới hoặc có hoạt tính. Vì vậy "không có trong KG" **không** đồng nghĩa với "không có trong cây". Đáp án đúng phải là "không đủ chứng cứ trong KG".
- **C2, chọn bản ghi làm đáp án chuẩn:** bộ lọc của họ chỉ kiểm tên *chi* trong tiêu đề (mục Methods: Data validation), nên bài về loài khác cùng chi vẫn lọt. Mình đã đo trên 300 loài của pilot: khoảng 5–6% bản ghi, xem [PAPER_SPECIES_CHECK.md](../../PAPER_SPECIES_CHECK.md). Khi đọc mục này, để ý chỗ tác giả viết bước nối tài liệu ban đầu chưa đạt, và những nguồn nào được miễn bộ lọc.
- **C3, tên mơ hồ:** ví dụ hay để trích: *Lotus* là một chi họ Đậu, cũng là tên thường của *Nelumbo nucifera*; *Ficus variegata* vừa là cây vừa là ốc. Tên thường nào dịch ra thêm tính ngữ loài thì họ bỏ ("Aloe" → "Aloe vera").
- **Cẩn thận:** con số 97% đo trên dữ liệu năm 2021. Bản 260413 mình dùng được xuất thẳng từ Wikidata hiện tại (mọi phát biểu `P703` có nguồn), nên có cả dữ liệu người khác thêm sau này. Không được viết "dữ liệu của mình đúng 97%".

## Khi đọc, tự kiểm

- [ ] Appendix 2: ở mẫu thứ hai, 3 cặp hỏng nằm dưới cột "False negative" (theo bản XML). Trong PDF có đúng vậy không? Theo chữ thì mình nghĩ phải là false positive.
- [ ] Luật lọc cho nguồn không phải DOI đòi tên chi phải có trong tựa bài. Luật này làm lệch dữ liệu về phía bài loại nào?
- [ ] Phần mở đầu nói "over 40" nguồn, Methods nói 36. Hai số này đếm khác nhau ở đâu? (Gợi ý: Appendix 1.)
