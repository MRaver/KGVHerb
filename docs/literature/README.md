# Literature review — track L

Thiết lập ngày 2026-12-14 cho đợt **L1 (scoping)** trong [RESEARCH_ROADMAP.md](../RESEARCH_ROADMAP.md). Người dùng tự đọc; agent chỉ hỗ trợ chiến lược đọc, ma trận và thảo luận.

Từ 2026-12-28 có thêm **[bản tóm tắt đọc song song](compact/README.md)** cho 12 bài tier A, viết theo yêu cầu của người dùng. Các bản này đi theo thứ tự mục của từng bài để đối chiếu khi đọc. Chúng **không thay cho việc đọc bài gốc và không được trích dẫn**.

## Ma trận: [matrix.csv](matrix.csv)

66 paper, chia 4 cụm: (a) KG/CSDL cây thuốc và natural product, 18 bài; (b) KGQA, GraphRAG, text-to-Cypher, 20 bài; (c) attribution và abstention, 19 bài; (d) NLP y sinh tiếng Việt, 9 bài.

**Đã kiểm chứng (2026-12-14):** mọi `identifier` đều được tra trên Crossref (DOI), arXiv API (arXiv ID) hoặc file `.bib` của ACL Anthology (`acl:`). Kết quả tra khớp tiêu đề và năm ghi trong ma trận.
- `first_author` là **họ** của tác giả đầu. Lần tra đầu lấy từ cuối của tên trên arXiv, nên sai với tên Việt (thứ tự họ trước). Lần kiểm ngày 2026-12-14 đã tra lại cả 50 dòng và sửa 2 dòng: `vietmedmcq` (Huynh Trung Kiet → Huynh) và `vimq` (Ta Duc Huy → Ta).
- `vihealthbert`: bản ghi ACL Anthology ghi "Minh, Nguyen", nên ma trận giữ "Minh" theo nhà xuất bản. Theo thứ tự tên Việt thì họ có thể là Nguyen; kiểm lại khi trích dẫn.
- Venue ghi `arXiv` nghĩa là chỉ mới xác nhận bản arXiv. Khi trích dẫn, tra và ghi venue chính thức nếu bài đã được đăng.
- `year` lấy theo ngày đăng mà Crossref/arXiv trả về, có thể khác năm in của số tạp chí.

**Ba bài thêm ngày 2026-12-28** (tra Crossref cùng ngày), tìm được khi kiểm trích dẫn của LOTUS ([PAPER_SPECIES_CHECK.md](../PAPER_SPECIES_CHECK.md)):
- `slm_occurrence`: chấm tay hơn 1.500 bài theo câu hỏi "có báo cáo chất X trong cây Y không". Nên đọc trước khi viết hướng dẫn gán nhãn cho P3.
- `curation_accuracy` và `literature_consistency`: kiểm một cơ sở dữ liệu bằng chính tài liệu mà nó dẫn. Đọc trước khi nói phép kiểm của mình là mới.

**Mười bài thêm cùng ngày cho phương pháp C3** (tra arXiv API, Crossref hoặc ACL Anthology ngày 2026-12-28), tìm được khi viết [METHOD_DESIGN.md](../METHOD_DESIGN.md):
- Nên đọc trước khi họp với thầy về C3: `prove` (kiểm phát biểu của KG bằng nguồn nó dẫn), `brink` (KG thiếu dữ kiện), `biomedhop` (ghép KG với văn bản và chấm độ tin của chứng cứ).
- Đọc tóm tắt là đủ lúc này: `graphragprov`, `pagorag`, `a2rag`, `metabot`, `tibetan_rag`, `kg_validation_llm`, `citation_integrity`. Bài cuối có bản đính chính (doi:10.1093/bioinformatics/btag924, 30/11/2026).
- Mới tìm bằng 7 truy vấn web, nên danh sách này chưa đủ cho phần Related Work.

**Ba bài thêm ngày 2026-12-29** (tra arXiv API và ACL Anthology cùng ngày): `single_pass`, `chain_of_note`, `provenance_gap`. Hai bài đầu đã bắt LLM xét từng tài liệu trước khi trả lời, nên phải dẫn chúng khi viết về việc ghi nhãn từng trích dẫn ([METHOD_DESIGN.md](../METHOD_DESIGN.md) mục 7).

**Các cột do agent điền:** `id, cluster, tier, relevance, first_author, year, venue, identifier, title, reading_question`.
- `reading_question` là **câu hỏi cần trả lời khi đọc**, không phải tóm tắt nội dung bài.

**Các cột do bạn điền sau khi đọc:** `task, data, metric, gap, read_fulltext (y/n), note_file`.
- Số liệu (baseline, metric) chép trực tiếp từ bảng trong bài, ghi kèm số trang hoặc số bảng.

## Thứ tự đọc

| Tier | Ý nghĩa | Số bài |
|---|---|---|
| **A** | Đọc toàn văn trước, ghi chú vào `notes/<id>.md`. Đây là các bài dùng để định vị C1–C3 và quyết định P2/P3 | 12 |
| B | Đọc abstract, intro và phần phương pháp/đánh giá; điền ma trận | 27 |
| C | Đọc abstract; điền ma trận nếu liên quan | 27 |

Gợi ý thứ tự đọc tier A:
1. **lotus, vietherb, vietmedkg, viherbqa**: nguồn dữ liệu đang dùng và các công trình Việt Nam gần nhất. Cần đọc trước khi chốt định vị paper với thầy.
2. **tnrs, herb2**: nối tên taxon và phân mức chứng cứ, phục vụ P2d/P2e.
3. **ais, alce, abstention_survey**: khung gán nhãn attribution và abstention, phục vụ C2 và P3.
4. **graphrag_survey, kgrag_bio, cypherbench**: định vị phương pháp C3. Đọc tiếp ba bài tier B nêu ở trên: `prove`, `brink`, `biomedhop`.

## Quy ước

- Không trích dẫn paper chưa mở nguồn gốc. Không dùng tóm tắt do LLM sinh ra làm nguồn.
- Thêm paper mới thì phải có identifier tra được. Ghi rõ tra ở đâu và vào ngày nào.
- Ghi chú dài dùng mẫu [notes/_TEMPLATE.md](notes/_TEMPLATE.md).
