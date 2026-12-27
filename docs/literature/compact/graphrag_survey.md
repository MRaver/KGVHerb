# graphrag_survey — Graph Retrieval-Augmented Generation: A Survey

Peng và cs., 2024, [arXiv 2408.08921](https://arxiv.org/abs/2408.08921).
Mình đọc: §1–§7, §9.3, §10; lướt §8 (huấn luyện) và Table 1. Bản arXiv; dòng "J. ACM" ở chân trang là chữ của mẫu trình bày, khi trích dẫn phải tra lại venue.

**Ba câu:** Bài chia mọi hệ GraphRAG thành ba bước: **lập chỉ mục đồ thị → truy hồi → sinh câu trả lời**, và ở mỗi bước liệt kê các lựa chọn. Dùng bài này như bản đồ: mình chỉ cần xác định KGVHerb đứng ở ô nào. Bài cũng thừa nhận lĩnh vực **chưa có benchmark chuẩn** (§10.6).

## Đọc theo bài

| Mục | Ý chính | Đọc kỹ? |
|---|---|---|
| 1 Introduction | Ba điểm yếu của RAG thường: bỏ qua quan hệ, dư thừa, không thấy toàn cục | Đọc |
| **2.3 KBQA** | KBQA có hai hướng: truy hồi thông tin (IR) và sinh câu truy vấn (SP). Text-to-Cypher thuộc hướng thứ hai | **Kỹ**, cần cho Related Work |
| 3 Preliminaries | Ôn GNN, LM | Bỏ qua được |
| **4 Overview (Figure 2)** | Sơ đồ ba bước | **Kỹ** |
| 5.1 Graph data | KG mở và KG tự dựng | Đọc |
| 5.2 Indexing | Đồ thị, văn bản, vector, lai | Đọc |
| **6.1–6.3 Retriever, paradigm, granularity** | Ai truy hồi, truy hồi mấy lần, lấy về cái gì (node, triple, đường đi, subgraph) | **Kỹ** |
| 6.4 Enhancement | Mở rộng truy vấn, tách câu hỏi, gộp và tỉa kết quả | Đọc |
| 7.1 Generators | GNN, LM, lai | Lướt; mình chỉ dùng LM |
| **7.2.1 Graph languages (Figure 6)** | Năm cách viết đồ thị thành chữ cho LLM | Đọc, xem hình |
| 7.3 Enhancement | Trước, trong, sau khi sinh | Lướt; nhớ ý constrained decoding |
| 8 Training | Huấn luyện retriever và generator | **Bỏ qua** |
| 9.1–9.2 | Ứng dụng; đoạn Biomedical dài một đoạn | Đọc §9.2.2 |
| **9.3 Benchmarks & metrics** | EM/F1 cho KBQA; đo riêng chất lượng truy hồi | **Kỹ** |
| 9.4 Industry | Microsoft, Neo4j… | Lướt |
| **10.6 Standard benchmarks** | Chưa có benchmark chuẩn | Đọc, có thể trích |

## Bản đồ, và chỗ đứng của KGVHerb

| Trục | Các lựa chọn trong bài | KGVHerb (đề xuất, chưa chốt) |
|---|---|---|
| Dữ liệu | KG mở / KG tự dựng | Tự dựng từ nguồn mở, có provenance |
| Chỉ mục | đồ thị / văn bản / vector / lai | **Lai**: Neo4j + chỉ mục tên (Việt, Latin) |
| Retriever | không tham số / dùng LM / dùng GNN | Không tham số + LM; không GNN |
| Số lần truy hồi | một lần / lặp / nhiều giai đoạn | **Nhiều giai đoạn**: nối tên → lấy assertion → kiểm chứng cứ |
| Đơn vị lấy về | node / triple / đường đi / subgraph | **Assertion kèm evidence** (triple có nguồn) |
| Cách viết cho LLM | bảng cạnh / câu tự nhiên / mã / cây / chuỗi node | Bảng cạnh có mã assertion, để LLM trích lại mã |
| Sau khi sinh | gộp nhiều câu trả lời | **Kiểm trích dẫn và từ chối** |

## Trả lời câu hỏi đọc (nháp)

**Định vị C3:** GraphRAG kiểu truy hồi thông tin, retriever không huấn luyện, nhiều giai đoạn, đơn vị là assertion có nguồn. Baseline text-to-Cypher là nhánh *semantic parsing* của KBQA.

**Khoảng trống có thể nêu:** khi đo truy hồi, §9.3.2 có nhắc "faithfulness", nhưng trong phần mình đọc không thấy trục nào nói về **nguồn gốc của từng cạnh** hay **từ chối khi thiếu chứng cứ**. Đây là nhận xét từ việc đọc bài khảo sát này, chưa phải khẳng định về cả lĩnh vực. Muốn viết "chưa ai làm" thì phải tìm riêng.

## Dùng cho KGVHerb (ý của mình)

- **Từ khóa cho Related Work:** IR-based và SP-based KBQA; once/iterative/multi-stage retrieval; knowledge pruning.
- **§6.4.1 có ý rất hợp:** Cheng và cs. lấy mọi *alias* của thực thể từ Wikidata để mở rộng truy vấn. Mình làm đúng vậy với tên Việt, nên nhớ trích.
- **§6.1:** bài nói rõ là **không bàn** entity linking. Đó lại là phần khó nhất của mình (tên Việt mơ hồ), nên phải tìm tài liệu khác cho phần này.
- **§9.3.2:** báo cáo riêng điểm truy hồi và điểm câu trả lời. Nếu chỉ có một điểm cuối thì không biết lỗi nằm ở đâu.

## Khi đọc, tự kiểm

- [ ] Vẽ lại Figure 2 theo hệ của mình trên một tờ giấy. Bước nào mình chưa có?
- [ ] §7.2.1: với tên Latin và mã hợp chất, cách viết nào ngắn nhất mà không mất thông tin?
- [ ] §9.3: bài kể BLEU/ROUGE/METEOR là metric hay dùng cho hỏi đáp. Với đáp án là *danh sách hợp chất* thì các metric này sai ở đâu?
