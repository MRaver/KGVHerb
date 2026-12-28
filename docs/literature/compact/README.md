# Bản tóm tắt đọc song song — 12 bài tier A

Viết ngày 2026-12-28 theo yêu cầu của bạn: bạn vẫn tự đọc bài gốc, mở file tóm tắt bên cạnh để đối chiếu.

> **Không trích dẫn từ các file này.** Tóm tắt do LLM viết, có thể sai. Mọi con số và nhận xét đưa vào báo cáo phải lấy từ bài gốc, theo quy ước của [roadmap](../../RESEARCH_ROADMAP.md).

## Cách dùng

1. Mở bài gốc và file tóm tắt cạnh nhau. Đọc "Ba câu" trước.
2. Đi theo bảng "Đọc theo bài". Dòng ghi **Kỹ** thì đọc hết mục đó; dòng khác đọc nhanh.
3. Tự trả lời câu hỏi đọc, rồi mới so với phần "nháp".
4. Làm các ô "Khi đọc, tự kiểm". Đó là những chỗ mình thấy lạ hoặc chưa chắc.
5. Ghi `read_fulltext = y` trong [matrix.csv](../matrix.csv) và viết ghi chú theo [mẫu](../notes/_TEMPLATE.md).

Phần **"Dùng cho KGVHerb"** là ý của mình, không phải nội dung bài.

## Thứ tự đọc

| # | Bài | Đọc để trả lời |
|---|---|---|
| 1 | [lotus](lotus.md) | Dữ liệu hợp chất của mình đáng tin đến đâu? |
| 2 | [vietmedkg](vietmedkg.md) | Baseline Việt Nam đã làm gì, chưa làm gì? |
| 3 | [viherbqa](viherbqa.md) | Benchmark dược liệu tiếng Việt gần nhất được dựng thế nào? |
| 4 | [vietherb](vietherb.md) | Nguồn gốc của ontology VHO. **Chỉ có abstract** |
| 5 | [ais](ais.md) | Thế nào là "nguồn có đỡ câu này"? |
| 6 | [alce](alce.md) | Chấm trích dẫn bằng số nào? |
| 7 | [abstention_survey](abstention_survey.md) | Chấm việc từ chối trả lời bằng số nào? |
| 8 | [cypherbench](cypherbench.md) | Dựng benchmark từ một KG theo các bước nào? |
| 9 | [kgrag_bio](kgrag_bio.md) | Hệ gần với mình nhất làm gì? |
| 10 | [graphrag_survey](graphrag_survey.md) | Mình đứng ở đâu trên bản đồ GraphRAG? |
| 11 | [herb2](herb2.md) | Phân loại chứng cứ thế nào? |
| 12 | [tnrs](tnrs.md) | Nối tên khoa học sai ở đâu? |

Nếu chỉ có một buổi: **lotus, ais, cypherbench**. Ba bài này ảnh hưởng trực tiếp đến thiết kế benchmark P3.

## Các bài nói gì với nhau

Đây là nhận xét của mình sau khi đọc cả 12 bài. Bạn đọc xong thì phản biện lại.

1. **Hai bài kết luận ngược nhau về text-to-Cypher, vì hỏi khác loại câu.**
   - `kgrag_bio` thấy Cypher thua cách lấy hàng xóm. Câu hỏi của họ xoay quanh một bệnh và các cạnh kề.
   - `cypherbench` nói cách lấy hàng xóm không trả lời được câu gộp hoặc đếm trên nhiều thực thể.
   - ⇒ Benchmark của mình cần **cả hai loại câu**, không thì kết quả so sánh sẽ nghiêng về một phía.
2. **"Có trích dẫn" có hai lớp.** `alce` đo câu trả lời có khớp đoạn được trích không. `lotus` và `ais` cho thấy còn lớp dưới: bản ghi trong KG có khớp bài báo gốc không. Mình có thể đo cả hai.
3. **Đừng tin LLM chấm thay người khi chưa đo.** `herb2`: LLM lọc thử nghiệm lâm sàng đúng 51,3%. `alce`: NLI khớp người 85,1% trên câu hỏi phổ thông. Độ tin cậy tùy lĩnh vực, nên phải đo trên mẫu của chính mình.
4. **Đáp án "vàng" cũng cần kiểm.** `ais`: có bộ dữ liệu mà chỉ 15,6% đáp án vàng thật sự có nguồn đỡ. `viherbqa`: không có gold do người làm.
5. **Trong 12 bài, mình chưa thấy bài nào vừa có provenance từng cạnh, vừa có câu phải từ chối, vừa hỏi bằng tên thường tiếng Việt.** Đây là chỗ KGVHerb có thể đứng. Nhưng 12 bài chưa đủ để viết "chưa ai làm": phải tìm thêm ở đợt L3.

## Việc cần bạn quyết sau khi đọc

- Nhãn gán có mấy mức: có / không, hay thêm "một phần"? (`ais` dùng hai mức; `alce` cần mức "một phần" cho precision.)
- Có cho người gán nhãn tra bảng đồng nghĩa khi bài gốc dùng tên cũ không?
- Câu hỏi bằng tên Việt chỉ nhiều loài: đáp án đúng là liệt kê hết, hay hỏi lại?

Ba câu này và bốn câu khác được theo dõi ở [BENCHMARK_DESIGN](../../BENCHMARK_DESIGN.md), mục 6, kèm số liệu đo trên dữ liệu của mình và đề xuất cho từng câu.

## Bản mình đã đọc

Văn bản tải về nằm ở `.tmp/papers/` (không commit). Mã là 16 ký tự đầu của SHA-256.

| Bài | Bản đọc | SHA-256 |
|---|---|---|
| lotus | PMC9135406, XML | `56eff0977d963baf` |
| vietherb | chỉ abstract | — |
| vietmedkg | preprint bioRxiv v3, PDF. **Không phải** bản tạp chí | `89288a8de288b37f` |
| viherbqa | ACL Anthology, PDF | `301d8d207f8ce3c4` |
| ais | ACL Anthology 2023.cl-4.2, PDF | `98534be7525fae68` |
| alce | ACL Anthology, PDF | `ae9868f07f0f7ffa` |
| abstention_survey | arXiv v3 (12/02/2025), PDF | `f7aae419ec81c104` |
| cypherbench | arXiv v2 (04/04/2025), PDF | `c6fdabe4939022bc` |
| kgrag_bio | PMC11441322, XML | `c347c21e74da8c27` |
| graphrag_survey | arXiv v2 (10/09/2024), PDF | `345fa9030560d7f9` |
| herb2 | PMC11701625, XML | `958afb7c7c894ef4` |
| tnrs | PMC3554605, XML | `f2b4e5eb1b6aec4b` |

Mình đọc bằng văn bản trích ra, **không nhìn thấy hình**. Chỗ nào tóm tắt nhắc đến hình là theo chú thích và lời văn; bạn nhớ xem hình trong bài.

**Hai việc cần bạn làm vì mình không vào được:**
- `vietmedkg` bản tạp chí: mở <https://doi.org/10.1145/3744740> bằng trình duyệt (OpenAlex ghi là mở, CC BY).
- `vietherb`: tìm qua mạng trường hoặc thư viện; nếu không có thì viết mail xin tác giả.
