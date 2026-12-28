# cypherbench — CypherBench: Towards Precise Retrieval over Full-scale Modern Knowledge Graphs in the LLM Era

Feng và cs., 2024, [arXiv 2412.18702](https://arxiv.org/abs/2412.18702).
Mình đọc: §1–§8, Table 11 (mẫu đồ thị) và Table 13 (loại lỗi); lướt các phụ lục còn lại. Bản arXiv; khi trích dẫn nhớ tra venue chính thức.

**Ba câu:** Bài lập luận rằng RDF khổng lồ khó cho LLM truy vấn, nên dựng các **property graph nhỏ theo miền** từ Wikidata rồi hỏi bằng Cypher. Trên đó họ sinh hơn 10.000 câu hỏi bằng mẫu, nhờ LLM viết lại cho tự nhiên và kiểm tay toàn bộ tập test. Đây là mẫu quy trình để dựng benchmark P3 của mình.

## Đọc theo bài

| Mục | Ý chính | Đọc kỹ? |
|---|---|---|
| 1 Introduction | GPT-4o chỉ đúng khoảng 60% | Đọc |
| **2.1–2.2 RDF và property graph** | Vì sao RDF khó cho LLM: schema quá lớn, dùng mã thay tên, quan hệ chồng nghĩa, đơn vị lẫn lộn | **Kỹ**, đúng chuyện VHO của mình |
| 2.3–2.4 | KBQA cũ hay giả định đã biết sẵn mã thực thể | Đọc |
| 3 RDF → property graph | Người viết schema, máy chuyển dữ liệu, ép kiểu | Lướt |
| 4.1–4.3 Graph patterns | 7 mẫu cơ bản, 5 mẫu đặc biệt | Đọc kèm **Table 11** |
| **4.4 Task generation** | Điền mẫu; chỉ giữ câu có kết quả khác rỗng; **loại câu vô nghĩa** bằng cardinality và participation | **Kỹ** |
| **4.5 Rewriting & verification** | LLM viết lại, 3 vòng kiểm bằng LLM, rồi tác giả đọc hết tập test | **Kỹ** |
| **5 Metrics** | Execution accuracy và PSJS | **Kỹ** |
| 6.2–6.5 | Kết quả theo mẫu, theo miền | Xem Table 3, Figure 5 |
| **6.6 + Table 13** | 10 loại lỗi | **Kỹ**, dùng lại được cho phần phân tích lỗi |
| 7.1–7.2 (Table 5–6) | So với benchmark khác | Đọc, dùng cho Related Work |

## Số liệu đáng nhớ

- 11 đồ thị, 7,8 triệu thực thể. Trung bình mỗi đồ thị 7,5 loại quan hệ và 18,7 thuộc tính.
- 8.817 câu train (4 đồ thị) và 2.488 câu test (7 đồ thị). Chia **theo miền**, không chia ngẫu nhiên theo câu.
- Kết quả không cho ví dụ mẫu (Table 3):

  | Mô hình | EX | PSJS | Chạy được |
  |---|---|---|---|
  | claude3.5-sonnet | 61,58 | 80,85 | 96,34 |
  | gpt-4o | 60,18 | 76,87 | 94,93 |
  | qwen2.5-72b (mở, tốt nhất) | 41,87 | 56,39 | 86,84 |
  | llama3.1-8b | 18,82 | 30,98 | 90,67 |

- Lỗi hay gặp ở cả hai mô hình được xem kỹ: **ngược chiều quan hệ**, **sai tên thực thể**, mẫu không khớp câu hỏi (50 câu sai mỗi mô hình).

## Trả lời câu hỏi đọc (nháp)

**Quy trình dựng benchmark, sáu bước:**
1. Chọn các *mẫu đồ thị* cần phủ.
2. Viết cặp mẫu (câu hỏi, Cypher) cho từng mẫu.
3. Lấy mẫu thực thể từ đồ thị, chỉ giữ câu có kết quả.
4. Loại câu vô nghĩa ("liệt kê phim có đạo diễn").
5. LLM viết lại câu hỏi, giữ nguyên tên thực thể.
6. Kiểm bằng LLM nhiều vòng, rồi **người đọc toàn bộ tập test**.

**Metric:**
- **EX:** bảng kết quả của hai truy vấn giống nhau, không kể thứ tự dòng và cột. Rất nghiêm: thừa một cột là 0 điểm.
- **PSJS:** Jaccard giữa hai *subgraph* mà phần `MATCH` chạm tới. Cho điểm từng phần, và cho biết lỗi nằm ở truy hồi hay ở định dạng.

## Dùng cho KGVHerb (ý của mình)

- **PSJS gần như có sẵn:** mỗi câu trả lời của mình dựa trên một tập assertion có mã. Jaccard giữa tập assertion hệ thống dùng và tập đúng là phiên bản PSJS, chạy được cả cho hệ không dùng Cypher.
- **Lý do cho hai tầng KG:** §2.2 giải thích vì sao đưa thẳng RDF cho LLM là khó. Trích được khi mình giải thích vì sao tầng 1 giữ nguyên RDF của VHO, còn hỏi đáp chạy trên tầng 2.
- **Hai chỗ họ bỏ trống, cũng là chỗ của mình:**
  1. Họ **cố ý giữ nguyên tên thực thể** để khỏi phải nối thực thể. Câu hỏi bằng tên Việt thì nối thực thể là phần chính.
  2. Họ chỉ giữ câu **có kết quả**, nên không có câu phải từ chối.
- **Chống leakage:** họ chia theo đồ thị. Mình chỉ có một đồ thị, nên chia theo **loài**, và để ý hợp chất hay tài liệu dùng chung giữa hai phần.
- **Ba quy tắc lọc câu vô nghĩa** (cardinality, participation, entailment) nên viết sẵn cho từng quan hệ của mình trước khi sinh câu.

## Khi đọc, tự kiểm

- [ ] Table 11: trong 12 mẫu, những mẫu nào có nghĩa với *loài – hợp chất – tài liệu – tên Việt*?
- [ ] §5.1: đáp án là 200 hợp chất, hệ thống trả đúng 199. EX cho mấy điểm? Mình có nên dùng thêm F1 trên tập đáp án không?
- [ ] §4.5: vì sao vẫn phải đọc tay toàn bộ tập test dù đã có ba vòng LLM?
