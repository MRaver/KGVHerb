# tnrs — The taxonomic name resolution service

Boyle và cs., BMC Bioinformatics 14:16, 2013, [10.1186/1471-2105-14-16](https://doi.org/10.1186/1471-2105-14-16) (đọc miễn phí).
Mình đọc: toàn văn.

**Ba câu:** Công cụ chuẩn hóa tên khoa học thực vật hàng loạt: tách tên, sửa lỗi chính tả, đổi synonym sang tên accepted. Kết quả có điểm tin cậy và **cờ cảnh báo** cho ca mơ hồ. Bài cho mình bảng phân loại lỗi tên và lý do phải dùng họ để tách đồng âm.

## Đọc theo bài

| Mục | Ý chính | Đọc kỹ? |
|---|---|---|
| **Background** | Tên sai phổ biến tới đâu, và **năm loại** vấn đề về tên | **Kỹ** |
| Taxonomic sources (Table 1) | Tropicos, USDA, Global Compositae Checklist, NCBI. Khuyên **không** dùng NCBI để chuẩn hóa tên | Đọc |
| Pre-processing, Name parsing | Bỏ tên họ đứng trước, "cf.", "aff."; tách chi, loài, tác giả | Lướt |
| **Fuzzy matching** | So theo âm và theo khoảng cách sửa (Damerau–Levenshtein cải tiến) | Đọc |
| Post-processing | Công thức điểm. Phần đáng đọc là **ràng buộc theo bậc cao hơn** và **bốn loại cảnh báo** | **Kỹ** hai phần đó, bỏ qua công thức |
| **Performance evaluation** (Table 3–5) | So với công cụ khác, và thử nối hai CSDL | Xem bảng |
| Future directions | Khó nhất: cùng tên nhưng khác *khái niệm* loài | Đọc |

## Năm loại vấn đề về tên (Background)

| Loại | Máy xử lý được? | Ca của mình |
|---|---|---|
| 1. Lỗi chính tả, biến thể cách viết | Thường được | `euphorbia_hira` → *E. hirta* |
| 2. Homotypic synonym (cùng mẫu chuẩn, đổi chi) | Thường được | *Piper methysticum* / *Macropiper methysticum* (nhiều khả năng, xem KG_LAYER2_PILOT) |
| 3. Heterotypic synonym (tùy ý kiến chuyên gia) | Khó | Các cặp *Croton* trùng accepted key |
| 4. Homonym (cùng tên, khác taxon) | Khó, **cần họ hoặc giới**; cùng họ thì phải có tên tác giả | *Anabaena*; *A. annua* L. / Pall.; *E. esula* L. / Kotschy |
| 5. Khác khái niệm taxon | Không, nếu chỉ có tên | Chưa gặp |

## Số liệu đáng nhớ

- Dữ liệu thực vật châu Mỹ: 22.100 tên rút còn 12.980 loài accepted, tức hơn 42% tên có vấn đề.
- 1.000 tên bẩn, số tên sửa đúng: TNRS 980, Plantminer 881, GNResolver 745.
  - Cẩn thận khi trích: phần lớn lỗi của GNResolver (217/255) là do tên viết HOA toàn bộ.
- Nối ITIS với NCBI: tên chung tăng từ 4.412 lên 20.670. Phần lớn mức tăng đến từ khớp tên, không phải từ đổi synonym.

## Trả lời câu hỏi đọc (nháp)

- **Gợi ý cho `euphorbia_hira`:** hai tên chỉ cách nhau 1 ký tự, nên một công cụ fuzzy sẽ đưa *E. hirta* vào danh sách ứng viên. Mình đang nối bằng `rdfs:label` của chính VHO, bằng chứng này mạnh hơn fuzzy.
- **Gợi ý cho tên Việt:** bài chỉ xử lý tên khoa học. Ý tưởng dùng lại được: trả về nhiều ứng viên kèm điểm, và gắn cờ "mơ hồ" thay vì tự chọn một.

## Dùng cho KGVHerb (ý của mình)

- Quy tắc của mình (chỉ nhận mapping khi cùng họ; ca mơ hồ thì review) có chỗ dựa trong bài: homonym cần thông tin bậc cao hơn, và ca mơ hồ phải được gắn cờ.
- Năm loại trên dùng làm khung cho mục "lỗi nối thực thể" trong bài. Tên Việt cần thêm loại thứ sáu: **một tên thường chỉ nhiều loài**.
- Mình hơn ở chỗ lưu lại bằng chứng của từng lần nối (method, nguồn, phiên bản backbone) như một phần của KG.

## Khi đọc, tự kiểm

- [ ] Ví dụ *Fucus insipida*: có và không có ràng buộc bậc cao cho hai kết quả khác nhau thế nào? Mình đang theo kiểu nào?
- [ ] Vì sao 5 loại vấn đề lại chia thành "máy làm được" và "không"? Bạn cần giải thích được điều này khi bảo vệ.
- [ ] Bài năm 2013. Khi trích, nên kiểm TNRS hiện nay đã đổi nguồn và phiên bản thế nào.
