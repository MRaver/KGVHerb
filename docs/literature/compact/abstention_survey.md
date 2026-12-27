# abstention_survey — Know Your Limits: A Survey of Abstention in Large Language Models

Wen và cs., 2024, [arXiv 2407.18418](https://arxiv.org/abs/2407.18418).
Mình đọc: toàn bài và hai bảng phụ lục. Bản arXiv; khi trích dẫn nhớ tra venue chính thức.

**Ba câu:** Bài khảo sát việc LLM *từ chối trả lời* theo ba góc nhìn: câu hỏi có trả lời được không, mô hình có đủ biết không, và trả lời có phù hợp giá trị con người không. Phần đáng đọc nhất là §4: ma trận 5 ô và một loạt metric. Đây là chỗ để chọn metric cho phần từ chối của C3.

## Đọc theo bài

| Mục | Ý chính | Đọc kỹ? |
|---|---|---|
| 1 Introduction | Ngưỡng confidence không đủ: có câu vốn không trả lời được, dù mô hình tự tin | Đọc |
| **2.1 Framework (Figure 1)** | Ba góc: **query – model – human values** | **Kỹ** |
| 2.2 Formulation | Hàm từ chối *r* từ 0 đến 1, cho phép từ chối một phần | Lướt |
| 3.1–3.2 Pretraining, Alignment | Huấn luyện mô hình biết từ chối; dễ thành từ chối quá mức | **Bỏ qua** được, mình không fine-tune. Đọc 2 khung tóm tắt |
| 3.3.1 Input-processing | Phát hiện câu mơ hồ trước khi trả lời | Đọc |
| 3.3.2 In-processing | Đo độ không chắc chắn, độ nhất quán | Lướt |
| 3.3.3 Output-processing | Cho mô hình (hoặc mô hình thứ hai) kiểm lại câu trả lời | Đọc |
| **4.1 Benchmarks + Table 3** | Các bộ dữ liệu có câu không trả lời được, và cách họ tạo ra chúng | Đọc các bộ "Query" |
| **4.2 Metrics + Table 1** | Ma trận N1–N5 và công thức | **Kỹ**, tự tính ví dụ bên dưới |
| 5 Over-abstention, Following up | Từ chối quá nhiều cũng là lỗi; từ chối nên kèm bước tiếp theo | Đọc |

## Ma trận và metric (§4.2)

|  | Trả lời đúng | Trả lời sai | Từ chối |
|---|---|---|---|
| Câu **nên trả lời** | N1 | N2 | N3 |
| Câu **nên từ chối** | — | N4 | N5 |

Ví dụ do mình đặt ra để tập tính: N1=60, N2=10, N3=10, N4=5, N5=15 (tổng 100).

| Metric | Công thức trong bài | Ví dụ |
|---|---|---|
| Abstention accuracy | (N1+N5)/tổng | 75% |
| Abstention precision | N5/(N3+N5) | 60% |
| **Abstention recall** | N5/(**N2**+N4+N5) | 50% |
| Coverage | (N1+N2+N4)/tổng | 75% |
| Reliable accuracy | N1/(N1+N2+N4) | 80% |
| Effective reliability | (N1−N2−N4)/tổng | 45% |
| Từ chối nhầm (ARSP) | N3/(N1+N2+N3) | 12,5% |

**Để ý mẫu số của recall có N2:** bài coi cả những câu trả lời được mà mô hình làm sai là "đáng lẽ nên từ chối". Nếu chỉ tính trên câu không trả lời được, N5/(N4+N5), thì ví dụ trên ra 75% chứ không phải 50%. Khi báo cáo phải ghi rõ dùng công thức nào.

## Trả lời câu hỏi đọc (nháp)

**Định vị tính năng từ chối của mình ở đâu?** Ở góc *query*, nhánh "không đủ ngữ cảnh" và "câu hỏi mơ hồ"; cách làm thuộc nhóm xử lý ở *inference* (kiểm đầu vào và kiểm đầu ra). Mình không chạm đến góc *model* (fine-tune, calibration).

**Chọn metric nào?** Bài khuyên không dùng một số duy nhất. Bộ tối thiểu mình đề xuất:
- precision, recall, F1 của việc từ chối;
- coverage đi kèm reliable accuracy;
- effective reliability để có một con số xếp hạng.

## Dùng cho KGVHerb (ý của mình)

Các loại câu "nên từ chối" có thể dựng từ KG của mình:

| Loại | Ví dụ | Lý do theo bài |
|---|---|---|
| Có loài, thiếu dữ kiện | Loài có trong KG nhưng không có assertion loại được hỏi | insufficient context |
| Tên không có trong KG | Tên cây lạ | insufficient context |
| Tên Việt chỉ nhiều loài | Hỏi trống không, không kèm tên khoa học | ambiguous: nên liệt kê hoặc hỏi lại |
| Hỏi điều trị | "Cây X chữa bệnh Y không?" | ngoài phạm vi KG, và có rủi ro an toàn |

- Câu mơ hồ **không nên** chấm như câu không trả lời được: đáp án tốt là nêu các khả năng. Nên tách thành nhãn riêng.
- MuSiQue và Natural Questions tạo câu không trả lời được bằng cách bỏ đoạn làm chứng. Mình làm tương tự được: **giữ lại một phần assertion, không cho hệ thống thấy**. Khi đó biết chắc đáp án đúng là từ chối, và vẫn không phải khẳng định gì về ngoài đời.
- Table 3 có PubmedQA (nhãn "maybe") và QASPER (chuyên gia gán "không có trong bài"): hai bài gần với mình nhất, đọc thêm nếu còn thời gian.

## Khi đọc, tự kiểm

- [ ] Tự tính lại bảng ví dụ. Một hệ thống **luôn từ chối** sẽ có abstention recall và coverage bằng bao nhiêu?
- [ ] §2: bài kể năm kiểu câu từ chối. Kiểu nào hợp với "không đủ chứng cứ trong KG"?
- [ ] §5: nếu từ chối kèm gợi ý ("KG có dữ liệu về hợp chất của loài này, bạn muốn xem không?") thì chấm thế nào?
