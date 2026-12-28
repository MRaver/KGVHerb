# ais — Measuring Attribution in Natural Language Generation Models

Rashkin và cs., Computational Linguistics 49(4), 2023, [10.1162/coli_a_00486](https://doi.org/10.1162/coli_a_00486) (đọc miễn phí).
Mình đọc: §1–§6 và Appendix B (hướng dẫn gán nhãn cho hỏi đáp), phần đầu Appendix C. Lướt các phụ lục ví dụ còn lại.

**Ba câu:** Bài đưa ra khung AIS để hỏi một câu duy nhất: *"Theo nguồn P thì s" có đúng không?* Người gán nhãn làm hai bước: câu có hiểu được không, rồi nguồn có đỡ **toàn bộ** câu không. Đây là khung chính nên theo khi viết guideline C2, và bài công khai cả bộ hướng dẫn.

## Đọc theo bài

| Mục | Ý chính | Đọc kỹ? |
|---|---|---|
| 1 Introduction | Vì sao cần đo "có nguồn đỡ không" thay vì "đúng hay sai" | Đọc |
| 2 Background | Khác fact verification: AIS **không** phán xét sự thật, cũng không chấm chất lượng nguồn | Đọc |
| **3.1 Definition 2** | Phép thử "According to P, s". P có thể là đoạn văn, hoặc **một phần của knowledge graph** (bài nói rõ) | **Kỹ** |
| 3.2–3.3 Explicature | Viết lại câu trả lời thành mệnh đề đứng một mình ("25 tuổi" → "George Harrison 25 tuổi khi…") rồi mới chấm | Đọc ví dụ ở Figure 1, bỏ qua ký hiệu |
| **4.1 Task design** | Bước 1 **giấu nguồn**. Bước 2 mới cho xem nguồn. Có nút "Flag" cho mục hỏng | **Kỹ** |
| **4.2 Procedure** | Cách huấn luyện người gán: pilot 50–100 mục, bắt buộc viết lý do, sửa guideline, rồi mới làm thật | **Kỹ** |
| 5.1–5.4 (Table 3–6) | AIS phân biệt được mô hình có và không dùng tài liệu | Xem bảng |
| **5.5.1 Table 7** | Độ đồng thuận | **Kỹ** |
| **5.5.4 Expert ratings** | Người gán dễ dãi hơn chuyên gia; hay lệch vì **cùng một thực thể nhưng gọi tên khác nhau** | **Kỹ** |
| **5.5.5 Gold references** | Ngay cả đáp án "vàng" cũng nhiều câu không có nguồn đỡ | Đọc |
| 5.7 Ablations | Bỏ bước 1, dùng thang 5 mức, hoặc chấm từng câu: khác biệt không có ý nghĩa thống kê | Đọc kết luận |
| **Appendix B** | Hướng dẫn nguyên văn đưa cho người gán | **Kỹ**, đây là mẫu để viết guideline |

## Số liệu đáng nhớ

- 5 người chấm mỗi mục, trong nhóm 9 người làm toàn thời gian; không ai có nền ngôn ngữ học.
- Đồng thuận ở câu hỏi AIS (Table 7), Krippendorff's α:

  | Bộ dữ liệu | Giữa người gán | So với chuyên gia |
  |---|---|---|
  | QReCC (hỏi đáp) | 0,76 | 0,54 |
  | WoW (hỏi đáp) | 0,79 | — |
  | ToTTo (bảng → câu) | 0,74 | — |
  | CNN/DM (tóm tắt) | 0,69 | 0,61 |

- Tỷ lệ đáp án vàng thật sự có nguồn đỡ: ToTTo 91,0%; QReCC 87,8%; CNN/DM 54,1%; WoW 15,6%.
- Thời gian trung bình mỗi mục khi đã quen: hỏi đáp 73 giây, bảng 194 giây, tóm tắt 264 giây. Lúc pilot có viết lý do: 325–687 giây.
- Phần so với chuyên gia chỉ dùng 50 mục mỗi bộ, "chuyên gia" là hai đồng tác giả.

## Trả lời câu hỏi đọc (nháp)

**Lấy gì từ AIS cho guideline "nguồn có hỗ trợ claim không"?**
1. Câu hỏi chấm: *"Có thể nói 'theo nguồn này, …' rồi đọc nguyên claim không?"*
2. Có/không, và chỉ "có" khi **mọi phần** của claim được đỡ. Sai một chi tiết nhỏ là "không" (ví dụ trong Appendix B: "1904" thành "late 1904").
3. Không chấm nguồn có đáng tin không, cũng không chấm câu trả lời có đúng trọng tâm không.
4. Có nhãn riêng cho mục không chấm được: thiếu phần, chữ hỏng, nguồn quá ngắn, hoặc **cần kiến thức chuyên gia**.
5. Pilot có viết lý do, rồi mới làm chính thức.

## Dùng cho KGVHerb (ý của mình)

- **Hợp với ràng buộc của mình:** AIS tách "nguồn có nói vậy không" khỏi "điều đó có đúng về y học không". Mình không có chuyên gia Dược nên chỉ làm được vế đầu, và có bài uy tín để dẫn.
- **Bước viết lại claim gần như miễn phí:** assertion trong KG vốn đã đứng một mình ("chất X được tìm thấy ở loài Y"), nên không cần bước hiểu ngữ cảnh hội thoại.
- **Phải viết luật cho tên đồng nghĩa.** Lỗi hay gặp nhất của họ là "john mayer" với "mayer". Của mình sẽ là: bài gốc ghi tên cũ, KG ghi tên chấp nhận (đúng kiểu chi *Anabaena* nay là *Romanoa*). Guideline cần nói rõ có được tra bảng đồng nghĩa không.
- **Quy mô vừa sức:** 2 người, κ và một vòng pilot 50 mục. Với tốc độ hỏi đáp của họ, 300 câu mất khoảng 6 giờ mỗi người; bài báo hóa học đọc chậm hơn nhiều, nên cứ đo ở pilot.
- **Ngưỡng để so:** α 0,69–0,79 là mức của người được huấn luyện kỹ. Đừng hứa cao hơn.

## Khi đọc, tự kiểm

- [ ] §4.1.1: vì sao phải giấu nguồn ở bước 1? Với câu hỏi từ KG thì bước này có còn cần không?
- [ ] Table 7: α = −0,04 cho interpretability của CNN/DM so với chuyên gia, trong khi F1 = 0,48. Đọc hai số này cùng nhau thế nào?
- [ ] Appendix B, mục "Flag" số 4: ví dụ chu trình Krebs. Bao nhiêu câu của mình sẽ rơi vào loại này?
