# kgrag_bio — Biomedical knowledge graph-optimized prompt generation for large language models

Soman và cs., Bioinformatics 40(9), 2024, [10.1093/bioinformatics/btae560](https://doi.org/10.1093/bioinformatics/btae560) (đọc miễn phí).
Mình đọc: toàn văn. Không có phần Supplementary, mà bài dẫn sang đó khá nhiều.

**Ba câu:** KG-RAG lấy ngữ cảnh từ KG y sinh SPOKE rồi đưa vào prompt cho LLM. Thay vì để LLM viết Cypher, họ nối tên bệnh bằng embedding, lấy các cạnh kề, đổi thành câu tiếng Anh rồi tỉa bớt theo độ tương đồng. Đây là bài gần với C3 của mình nhất về cách làm, và cho thấy text-to-Cypher dễ gãy ở chỗ nào.

## Đọc theo bài

| Mục | Ý chính | Đọc kỹ? |
|---|---|---|
| 1 Introduction | Vì sao dùng KG thay vì huấn luyện lại | Lướt |
| **2.2 Disease entity recognition** | GPT-3.5 tách tên bệnh, rồi so embedding với tên node | **Kỹ** |
| **2.3 Context retrieval** | Lấy hàng xóm, **lọc theo chất lượng nguồn**, đổi triple thành câu, kèm provenance | **Kỹ** |
| **2.4 Context pruning** | Chỉ giữ ngữ cảnh có cosine trên phân vị 75 **và** ≥ 0,5 | **Kỹ** |
| 2.6 Hyperparameter | Số cạnh tối đa và mô hình embedding, chọn trên 165 câu riêng | Đọc |
| **2.7 Test dataset** | 311 câu Đúng/Sai, 306 câu trắc nghiệm, 100 câu so sánh RAG | **Kỹ** |
| 2.8–2.9 | Hai đối thủ: Cypher-RAG, full-text index | Đọc |
| **3.3 (Figure 4B)** | So ba cách truy hồi | **Kỹ** |
| **3.4 (Table 1)** | Điểm của ba LLM, có và không có KG-RAG | Xem bảng, đọc kỹ đoạn kiểm định |
| Discussion | Hạn chế: chỉ hỏi được câu xoay quanh bệnh | Đọc |

## Số liệu đáng nhớ

- SPOKE: 42 triệu node, 160 triệu cạnh, 41 cơ sở dữ liệu.
- Truy hồi trên 100 câu:

  | Cách | Đúng | Khi viết thường tên | Token trung bình |
  |---|---|---|---|
  | Full-text index | 61% | 58% | 10.590 |
  | Cypher-RAG | 75% | **0%** | 8.006 |
  | KG-RAG | 97% | 97% | 3.693 |

- Trắc nghiệm, từ không có KG sang có KG: Llama-2-13b 0,31 → 0,53; GPT-3.5 0,63 → 0,79; GPT-4 0,68 → 0,74.
- Đúng/Sai: cả ba mô hình đã 0,87–0,90 khi chưa có KG, nên bộ này ít phân biệt.

## Trả lời câu hỏi đọc (nháp)

- **Chọn context:** nối thực thể → lấy cạnh kề → lọc nguồn yếu → tỉa theo độ tương đồng với câu hỏi.
- **Metric:** accuracy cho câu trả lời; Jaccard khi chỉnh tham số; độ đúng khi truy hồi; số token.
- **Baseline:** LLM không có KG, Cypher-RAG (LangChain), full-text index.
- **Không có:** câu hỏi không trả lời được, và điểm cho provenance. Bài nói câu trả lời có kèm nguồn, nhưng phần mình đọc không thấy đo nguồn đó đúng bao nhiêu.

## Dùng cho KGVHerb (ý của mình)

- **Provenance ở mức cạnh** của họ gần với C1 của mình nhất. Khác biệt mình nên nhấn: mình **đo** chất lượng trích dẫn, và có câu phải từ chối.
- **Lọc theo chất lượng nguồn trước khi đưa vào prompt** (§2.3) là ý nên học: họ loại quan hệ lấy từ text mining.
- **Đừng dựng đối thủ yếu.** Cypher-RAG rớt về 0% chỉ vì chữ thường, tức là vì so tên chính xác. Khi làm baseline text-to-Cypher, mình phải cho nó cùng bước chuẩn hóa tên như hệ đề xuất. Không thì phản biện sẽ hỏi ngay.
- **Tên Việt:** họ dùng embedding để nối tên bệnh tiếng Anh. Với tên Việt, dấu thanh đổi nghĩa, và một tên có thể chỉ nhiều loài, nên cần liệt kê các khả năng chứ không chỉ lấy ứng viên gần nhất.

## Một chỗ cần cẩn thận về thống kê

§3.4 so GPT-4 với GPT-3.5 bằng t-test với **N = 1000**, trong đó 1000 là số lần bootstrap. Số lần lấy mẫu lại là do mình chọn, nên p-value kiểu này muốn nhỏ bao nhiêu cũng được. Mình thử tính với độ lệch chuẩn trong Table 1 và N = 1000 thì ra |t| ≈ 44, cùng cỡ với 47,7 trong bài, nên cách hiểu này có vẻ đúng.

⇒ Bài của mình nên so theo cặp trên **cùng câu hỏi** (McNemar, hoặc bootstrap của hiệu số) và lấy N là số câu hỏi.

## Khi đọc, tự kiểm

- [ ] §2.7: câu Đúng/Sai lấy từ DisGeNET, MONDO, SemMedDB. Các nguồn này có nằm trong 41 nguồn của SPOKE không? Nếu có thì câu hỏi và KG cùng gốc, ảnh hưởng thế nào đến kết luận?
- [ ] 100 câu so sánh RAG được sinh từ chính SPOKE. Benchmark của mình cũng sinh từ KG của mình. Cách nào để công bằng với baseline không dùng KG?
- [ ] §2.4: ngưỡng "phân vị 75 và 0,5" có thể làm mất đáp án đúng khi câu hỏi yêu cầu liệt kê hết không?
