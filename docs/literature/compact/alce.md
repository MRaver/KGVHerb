# alce — Enabling Large Language Models to Generate Text with Citations

Gao và cs., EMNLP 2023, [2023.emnlp-main.398](https://aclanthology.org/2023.emnlp-main.398/) ([arXiv 2305.14627](https://arxiv.org/abs/2305.14627)).
Mình đọc: toàn bài và phụ lục A–F; lướt phụ lục G–I (bảng đầy đủ, prompt, ví dụ).

**Ba câu:** ALCE là benchmark đầu tiên chấm **tự động** việc LLM trả lời kèm trích dẫn. Nó đo ba thứ: trôi chảy, đúng, và chất lượng trích dẫn; phần trích dẫn dùng một mô hình suy luận (NLI) thay người chấm. Hai chỉ số *citation recall* và *citation precision* của bài là thứ mình sẽ mượn cho C3.

## Đọc theo bài

| Mục | Ý chính | Đọc kỹ? |
|---|---|---|
| 1 Introduction | Bing Chat, Perplexity có trích dẫn nhưng khó đo và khó tái lập | Lướt |
| 2 Task setup | Câu trả lời = nhiều câu; mỗi câu trích tối đa 3 đoạn; mỗi đoạn 100 từ để người đọc kiểm được | Đọc |
| 3.1–3.2 | Trôi chảy (MAUVE); đúng (đối chiếu đáp án ngắn, hoặc claim recall) | Lướt; nhớ ý "claim recall" |
| **3.3 Citation quality (Figure 3)** | Định nghĩa citation recall và precision | **Kỹ**, tự tính lại ví dụ trong hình |
| **3.4 + Appendix D** | Vì sao phải đo **cùng lúc** đúng và trích dẫn: chép nguyên đoạn đầu được ~99% điểm trích dẫn nhưng trả lời dở | **Kỹ** |
| 4 Modeling | Các cách cho LLM dùng tài liệu: VANILLA, SUMM, SNIPPET, INTERACT, INLINESEARCH, CLOSEDBOOK; thêm RERANK, POSTCITE | Đọc VANILLA, CLOSEDBOOK+POSTCITE, RERANK |
| **5.1 Main results** | VANILLA gần như tốt nhất. Trả lời trước rồi tìm trích dẫn sau thì trích dẫn rất kém | Đọc |
| 5.3 Retrieval | Truy hồi là trần của chất lượng | Đọc |
| **6 Human evaluation** | Điểm tự động khớp người đến đâu | **Kỹ** |
| Limitations + **Appendix E** | NLI không nhận ra "đỡ một phần" | **Kỹ** |

## Hai chỉ số cần thuộc

Mỗi câu *s* có tập trích dẫn *C*. Hàm φ(đoạn, câu) = 1 nếu đoạn suy ra được câu.

- **Citation recall** của câu = 1 khi có ít nhất một trích dẫn và **gộp tất cả** đoạn trong *C* suy ra được *s*. Lấy trung bình trên các câu.
- **Citation precision** của từng trích dẫn = 1 khi câu đã có recall = 1 và trích dẫn đó **không thừa**. "Thừa" nghĩa là: một mình nó không đỡ được câu, **và** bỏ nó đi thì các đoạn còn lại vẫn đỡ được.

## Số liệu đáng nhớ

- Ba bộ câu hỏi, mỗi bộ 1.000 câu: ASQA, QAMPARI, ELI5.
- ChatGPT với 5 đoạn (VANILLA): citation recall/precision 73,6/72,5 trên ASQA; 51,1/50,0 trên ELI5.
- Trả lời không cần tài liệu rồi gắn trích dẫn sau (ASQA): 26,7/26,7.
- So với người: Cohen's κ **0,698** cho recall, **0,525** cho precision; độ chính xác 85,1% và 77,6%.

## Trả lời câu hỏi đọc (nháp)

**Dùng được cho assertion-level citation không?** Được, và đơn giản hơn. Thay "đoạn 100 từ" bằng "assertion trong KG":
- Recall: các assertion được trích có đủ để suy ra câu trả lời không?
- Precision: có assertion nào thừa không?

Với câu hỏi sinh từ KG, tập assertion đúng đã biết trước, nên phần lớn chấm được bằng **so khớp ID**, không cần NLI. NLI chỉ cần khi so câu trả lời tự do với nội dung assertion, hoặc so assertion với bài báo gốc.

## Dùng cho KGVHerb (ý của mình)

- **C3:** báo cáo luôn ba nhóm số cạnh nhau: đúng, trích dẫn, từ chối. Chỉ báo cáo điểm trích dẫn là dễ bị gian lận (ý ở §3.4).
- **Baseline nên có:** VANILLA (đưa thẳng kết quả truy hồi vào prompt) và CLOSEDBOOK + POSTCITE (trả lời trước, tìm nguồn sau). Cái thứ hai cho thấy vì sao cần truy hồi trước.
- **Hai lớp, đừng gộp:** (1) câu trả lời có khớp assertion không; (2) assertion có khớp bài báo gốc không. ALCE chỉ đo lớp 1. Lớp 2 là phần C2 gán nhãn tay theo AIS, và là điểm khác của mình.
- **Rủi ro tiếng Việt:** mô hình NLI họ dùng (TRUE) học trên dữ liệu tiếng Anh. Muốn dùng cho câu tiếng Việt thì phải kiểm trước, hoặc so khớp ID.

## Khi đọc, tự kiểm

- [ ] Figure 3: tự tính lại 2/3 và 4/6. Vì sao trích dẫn [2] của câu 3 bị 0 điểm?
- [ ] Table 8–9: điểm RERANK tự động cao hơn điểm người chấm. Vì sao? (Gợi ý: RERANK chọn câu bằng chính chỉ số đó.)
- [ ] Bài không có câu hỏi "không trả lời được". Mình phải thêm gì để chấm từ chối?
