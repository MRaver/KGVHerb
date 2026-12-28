# viherbqa — ViHerbQA: A Robust QA Model for Vietnamese Traditional Herbal Medicine

Truong, Nguyen, Dinh (HCMUS), PACLIC 38, 2024, [2024.paclic-1.45](https://aclanthology.org/2024.paclic-1.45/) (đọc miễn phí).
Mình đọc: toàn văn.

**Ba câu:** Lấy 745 bài dược liệu trên YouMed, cho LLM sinh 208.203 cặp hỏi – đáp. Huấn luyện ViT5 hai giai đoạn: có ngữ cảnh (open-book) rồi không ngữ cảnh (closed-book). Mô hình đạt BERTScore F1 khoảng 81–82, cao hơn các mô hình khác **trên chính bộ dữ liệu đó**.

## Đọc theo bài

| Mục | Ý chính | Đọc kỹ? |
|---|---|---|
| 1–2 Introduction, Related works | Chưa có bộ hỏi đáp cho dược liệu Việt Nam | Lướt |
| **3.1 Generation** (Figure 1, Table 1) | Mỗi bài viết: LLM sinh 20 câu từ toàn bài, thêm 5 câu từ phần bài thuốc. LLM cũng sinh câu trả lời và trích đoạn ngữ cảnh | **Kỹ** |
| **3.2 Evaluation** (Table 3, 4) | Không có gold do người làm. Họ đo độ giống từ vựng giữa dữ liệu sinh ra và bài gốc | **Kỹ** |
| 4 Experiments (Table 6) | So với GPT-3.5, Gemini Flash, Llama 3.1, ViT5, BartPho | Xem bảng |
| 6 Future work | Giải thích được mô hình; DPO với phản hồi của người | Lướt |

## Số liệu đáng nhớ

- Nguồn: 745 bài YouMed. Sinh bởi GPT-3.5, GPT-4o-mini, Gemini Flash và Gemini Pro.
- Độ giống giữa dữ liệu và bài gốc (Table 3): BLEU 60,26; ROUGE 55,82; semantic similarity 99,58.
- Table 6, BERTScore F1:

  | Mô hình | F1 |
  |---|---|
  | ViHerbQA open-book large | 81,87 |
  | ViHerbQA closed-book large | 81,62 |
  | BartPho base | 73,43 |
  | GPT-3.5 | 69,93 |
  | Llama 3.1-8B fine-tune | 69,38 |

## Trả lời câu hỏi đọc (nháp)

- **Gold do ai làm?** Do LLM. Bài viết thẳng: *"there is no gold answer to evaluate"* (§3.2). Không thấy bước người kiểm từng cặp.
- **Chia tập thế nào?** Bài nói tỷ lệ 7:2:1.
- **Có kiểm leakage không?** Không thấy nhắc. Mỗi bài viết sinh khoảng 25 câu mỗi lượt và nhiều LLM cùng sinh từ một bài. Nếu chia ngẫu nhiên theo cặp hỏi – đáp thì cùng một bài sẽ có mặt ở cả train lẫn test. Bài không nói chia theo cặp hay theo bài viết.

## Dùng cho KGVHerb (ý của mình)

- **C2:** đây là ví dụ tốt để giải thích vì sao benchmark của mình cần người kiểm và phải **chia tập theo loài**, không chia theo câu hỏi.
- **C2:** semantic similarity 99,58 đo việc *dùng cùng từ vựng*, không đo việc *câu trả lời đúng với nguồn*. Mình dùng lập luận này để biện minh cho gán nhãn source-entailment.
- Dữ liệu không công khai (README yêu cầu xin qua email), nên không dùng làm tập test được.
- Có thể nhắc ở Related Work cạnh VietMedKG và ViMedAQA.

## Khi đọc, tự kiểm

- [ ] Table 4 ghi 145.742 / 56.214 / 6.247. Tính ra là 70% / 27% / 3%, không phải 7:2:1. Bài có giải thích chỗ này không?
- [ ] Table 7: cả sáu câu trả lời mẫu có trùng khít từng chữ với gold không? Điều đó gợi ý gì về train/test?
- [ ] Bài có câu nào nói tới người kiểm dữ liệu không? (Mình không thấy, nhưng bạn đọc lại §3.1.)
