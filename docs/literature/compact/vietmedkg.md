# vietmedkg — VietMedKG: Knowledge Graph and Benchmark for Traditional Vietnamese Medicine

Trinh và cs., ACM TALLIP 24(7), bài 69, 2025, [10.1145/3744740](https://doi.org/10.1145/3744740).

> **Mình đọc bản preprint v3** ([bioRxiv, 17/08/2024](https://doi.org/10.1101/2024.08.07.606195), 10 trang, tên lúc đó là *VieMedKG*). Bản tạp chí 17 trang chặn tải tự động nên mình chưa đọc. OpenAlex ghi bản đó **mở, CC BY**, nên bạn mở được bằng trình duyệt. **Hãy đọc bản tạp chí**; nhận xét nào ở đây cũng phải kiểm lại theo bản đó trước khi đưa vào paper.

**Ba câu:** Họ lấy dữ liệu bệnh học y học cổ truyền Trung Quốc có sẵn, dịch Trung → Anh → Việt và đưa vào Neo4j. Từ đồ thị đó họ sinh hơn 4.200 câu hỏi. Kết quả: cho LLM truy vấn đồ thị thì điểm cao hơn hẳn hỏi thẳng LLM.

## Đọc theo bài (số mục theo preprint)

| Mục | Ý chính | Đọc kỹ? |
|---|---|---|
| 1 Introduction | Lý do: chưa có KG cho y học cổ truyền Việt Nam; dùng nguồn Trung Quốc làm nền vì hai nền y học gần nhau | Lướt |
| 2 Related works | Có nhắc VIETHERB và ViMQ | Lướt |
| **3.1.1 Access…** | Nguồn: OpenKG (Trung Quốc), 9.464 bệnh kèm triệu chứng, điều trị, thuốc, lời khuyên | **Kỹ** |
| **3.1.2 Translation** | Baidu Translator, sau đó GPT-4 và một tiến sĩ ngôn ngữ Trung kiểm bản dịch | **Kỹ** |
| 3.1.3 Construction | 5 loại node, 5 loại quan hệ; 41.549 node và 42.112 quan hệ (Table 3, 4) | Xem bảng |
| **3.1.4 Benchmark** | Sinh câu hỏi từ triple, xem bên dưới | **Kỹ** |
| 3.2 RAG | LLM viết Cypher (few-shot), lấy kết quả JSON, rồi viết câu trả lời | Đọc |
| **4 Experiments** | GPT-4 và Gemini 1.0 Pro, có và không có RAG | **Kỹ** |
| 5 Conclusion | Bản preprint không có mục hạn chế | Lướt |

## Benchmark được tạo thế nào (§3.1.4)

1. Lấy triple (bệnh, thuộc tính, giá trị), ghép nhãn thành câu thô.
2. GPT-4 rút gọn giá trị dài (dưới 25 từ) và viết lại câu cho tự nhiên.
3. Câu cùng loại có thuộc tính giống nhau (Jaccard > 0,9) thì gộp đáp án.
4. Người đọc loại câu vô nghĩa, rồi lấy mẫu đều.

Có 32 loại câu 1-hop và 10 loại 2-hop. Loại 2-hop có dạng *thuộc tính → bệnh → thuộc tính khác*, ví dụ `disease_symptom_to_nutrition_do_eat` (Table 5).

## Kết quả (Table 1, 2)

| | Đúng khi truy xuất, 1-hop | 2-hop | BLEU 1-hop | BLEU 2-hop |
|---|---|---|---|---|
| GPT-4 | – | – | 0,058 | 0,021 |
| Gemini 1.0 Pro | – | – | 0,051 | 0,035 |
| GPT-4 + RAG | 0,4143 | 0,4 | 0,417 | 0,235 |
| Gemini + RAG | 0,5075 | 0,4909 | 0,345 | 0,204 |

METEOR và ROUGE cũng có trong Table 2. Truy xuất chỉ đúng khoảng 40–50% là chỗ yếu rõ nhất.

## Trả lời câu hỏi đọc (nháp)

- **Đánh giá thế nào?** Accuracy cho truy xuất; BLEU, ROUGE, METEOR cho câu trả lời. Preprint **không ghi đã chấm bao nhiêu câu**.
- **Có provenance không?** Mình không thấy preprint nói tới nguồn của từng triple hay trích dẫn trong câu trả lời.
- **Có từ chối trả lời không?** Không thấy.

## Dùng cho KGVHerb (ý của mình)

- Khác biệt để định vị: KG của họ xoay quanh **bệnh**, dịch từ nguồn Trung Quốc. KG của mình xoay quanh **loài cây**, mỗi phát biểu có nguồn mở lại được. Hai bên bổ sung cho nhau, không nên viết theo kiểu chê.
- Baseline cần tái hiện trong C3: text-to-Cypher few-shot kiểu §3.2.
- Điểm mình phải làm hơn: báo cỡ mẫu đánh giá, chấm theo **tập đáp án** thay vì chỉ độ giống chữ, có câu phải từ chối.

## Khi đọc bản tạp chí, tự kiểm

- [ ] **Cỡ mẫu đánh giá.** Code công khai chỉ chạy 10 hoặc 20 câu đầu. Bài tạp chí nói bao nhiêu?
- [ ] **Bước "filtration".** Abstract nói có dịch *và lọc* cho hợp với Việt Nam, nhưng mình không thấy preprint nêu tiêu chí lọc. Bản tạp chí có không?
- [ ] **Số câu hỏi.** Phần chữ ghi 4.232 (2.164 câu 1-hop và 2.068 câu 2-hop), còn Table 6 cộng lại được 4.229 (2.161 và 2.068). File công khai cũng có 4.229 câu, nhưng nhãn **ngược lại**: `1hop.json` có 2.068 câu, `2hop.json` có 2.161. Bản tạp chí ghi thế nào?
- [ ] Có kiểm tra trùng lặp giữa ví dụ few-shot và câu hỏi đánh giá không?
