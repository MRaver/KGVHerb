# KGVHerb — Research Roadmap

Cập nhật: 2026-12-28 (thêm bản nháp thiết kế benchmark và phương pháp, các bản tóm tắt đọc song song, kết quả kiểm trích dẫn, nguồn công dụng, và phần P4 làm sớm được). Đây là **kế hoạch**, không phải kết quả. Không số liệu nào ở đây là kết quả thực nghiệm.

## 1. Định vị bài báo

**KGVHerb: knowledge graph cây thuốc Việt Nam có provenance ở mức assertion, kèm benchmark hỏi đáp có gán chứng cứ, và GraphRAG biết kiểm chứng và biết từ chối trả lời.**

Bài thuộc mảng NLP/IR, không phải y sinh lâm sàng. Câu hỏi nghiên cứu là: *hệ thống có truy hồi đúng chứng cứ, trích dẫn đúng nguồn và từ chối khi không đủ chứng cứ không?* Bài không đặt câu hỏi *cây X có chữa được bệnh Y không*.

### Lý do
- **VHO.owl không đủ làm đóng góp chính.** Ontology chủ yếu là taxonomy: 1262 class, 0 object property, 6 individual, 1 phát biểu `has_herb`. Xem [HANDOFF](HANDOFF.md).
- **Baseline VietMedKG (ACM TALLIP 2025) có các điểm yếu đã được audit** trong `D:\VietMedKG\docs\`:
  - dữ liệu bệnh học Trung Quốc, dịch tự động theo code trong repo; schema 18 cột xoay quanh bệnh, không có cột hay kiểu thực thể cây thuốc (tỷ lệ nội dung nói về cây thuốc chưa đo);
  - không có provenance;
  - benchmark sinh theo template (2-hop thực chất là hai cột trong cùng một dòng; ~92% câu 2-hop là về chế độ ăn; 63% đáp án là chuỗi gộp);
  - code đánh giá công khai chỉ chấm BLEU/ROUGE/METEOR trên 10–20 câu đầu của file đầu vào không có trong repo, và repo không lưu kết quả. Preprint v3 có chấm accuracy cho truy xuất, cùng BLEU/ROUGE/METEOR, nhưng không ghi số câu đã chấm (đọc 2026-12-28). **Bản tạp chí chưa được đọc**; phải đọc trước khi đưa nhận xét này vào paper.

## 2. Ba đóng góp

**C1 — Resource (KG hai tầng)**
- Tầng 1: VHO RDF-faithful (đã implement, offline).
- Tầng 2: dữ liệu làm giàu. Mỗi assertion ghi nguồn, phiên bản, hash, locator, license và loại chứng cứ. Nguồn ứng viên lấy từ [HERBAL_DATA_FEASIBILITY](HERBAL_DATA_FEASIBILITY.md):
  - ScienceDB: tên Việt ↔ taxon GBIF (CC BY);
  - LOTUS/Wikidata: compound ↔ taxon ↔ reference (CC BY/CC0);
  - công dụng truyền thống: đã có một nguồn CC0 (bảng của Dr. Duke, tiếng Anh). Đây là phần phụ, không bắt buộc ([USES_DATA.md](USES_DATA.md)). Chỉ ghi là "được ghi nhận dùng", không phải bằng chứng hiệu quả.

**C2 — Benchmark**
- Gán chứng cứ cho từng câu hỏi.
- Gồm các loại: 1-hop và 2-hop đi trên đồ thị thật, câu nhiều đáp án, tên Việt mơ hồ, câu không đủ chứng cứ (đáp án đúng là từ chối).
- Chia tập có chống leakage.
- Gán nhãn kiểu *source-entailment* (đoạn nguồn có nói đúng claim không). Hiện chỉ có một người gán: đọc lại 20% sau ít nhất 14 ngày và báo cáo κ của cùng một người; LLM đọc phụ thì báo cáo riêng. Bản gửi tạp chí nên có thêm người thứ hai để có κ giữa hai người.
- **Bản nháp thiết kế và số liệu khả thi:** [BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md) (2026-12-28). 10 điểm thiết kế đã quyết tạm theo đề xuất, người dùng có thể đổi (mục 6).

**C3 — Method**
- Entity linking theo alias tiếng Việt.
- Truy hồi hybrid (đồ thị + văn bản).
- Bộ kiểm chứng chứng cứ và cơ chế từ chối. Đề xuất: kiểm từng bản ghi bằng chính bài mà nó dẫn, trước khi trả lời.
- **Bản nháp phương pháp:** [METHOD_DESIGN.md](METHOD_DESIGN.md) (2026-12-28), gồm các hệ so sánh, tiêu chí đặt trước, rủi ro và công trình gần nhất. Chưa chạy LLM nào.
- Baseline so sánh: zero-shot, BM25/dense RAG, text-to-Cypher kiểu VietMedKG.
- Mốc không dùng LLM, luôn báo cáo kèm: đoán bừa, luật tra cứu theo tên, và "thấy hai tên trong một tóm tắt thì nói có". Đã đo thử trên câu nháp: các mốc này có thể rất cao nếu chọn câu không khéo.
- Ablation từng thành phần.
- Metric: EM/F1 trên tập đáp án, retrieval recall@k, citation precision, chất lượng từ chối, kèm bootstrap CI và kiểm định ý nghĩa.

## 3. Ràng buộc

- **Nhân sự:** chỉ có thầy hướng dẫn chuyên NLP/LLM, chưa có chuyên gia Dược/YHCT. Vì vậy không đưa ra claim lâm sàng. Ở giai đoạn B nên tìm thêm đồng tác giả bên Dược. Chỉ có một người gán nhãn. Các điểm thiết kế do người dùng tự quyết, không chờ duyệt.
- **Tài nguyên:** GPU local ≥16GB, Colab/Kaggle, API trả phí; có thể xin dùng DGX A100/H200 của lab UIT. Máy đang chứa repo này chỉ có GPU 4 GB (RTX 2050, xem ngày 2026-12-28), nên phần chạy LLM của P4 cần một trong các nguồn trên.
- **Thời hạn:** báo cáo NCKH xong trước Tết 2027 (~06/02/2027).

## 4. Giai đoạn A — báo cáo NCKH (8 tuần)

| Tuần | Phase | Việc | Gate |
|---|---|---|---|
| 1 | P0 | Dọn repo, sửa đường dẫn, test xanh, viết roadmap | ✅ 2026-12-09 |
| 1 | P1a | Ổn định snapshot identity | ✅ 2026-12-09 |
| 1 | P1b | Import VHO vào `vietherb-test`, chạy integration suite | ✅ 2026-12-10 |
| 2–3 | P2 | Dữ liệu pilot 50–100 loài: tên Việt ↔ taxon, compound ↔ taxon ↔ reference, có provenance | Kiểm tra license, round-trip provenance |
| 3–4 | P3 | Benchmark pilot (bản nháp đề xuất 420 câu), guideline gán nhãn, đọc lại 20% sau 14 ngày | κ của cùng một người được báo cáo và không gọi là IAA; không tự tạo gold |
| 5–6 | P4 | Baseline và phương pháp đề xuất | Pipeline tái lập được, log đầy đủ |
| 7 | P5 | Thực nghiệm và ablation | Chỉ báo cáo kết quả thật |
| 8 | P6 | Viết báo cáo NCKH | — |

**P4 làm sớm được một phần, không cần chờ ghi sách.** Câu nhóm G gọi cây bằng tên khoa học, nên có thể dựng và thử hệ hỏi đáp trên đó trước. Nên thử sớm nhất điều có thể làm hỏng ý tưởng: LLM mạnh có tự nhận ra bài được dẫn nói về loài khác không ([METHOD_DESIGN.md](METHOD_DESIGN.md), mục 4). Hai điều kiện:
- KG phải có tên và nhóm hợp chất: đã có từ 2026-12-29, khi import plan mở rộng của tầng 2;
- chọn LLM để chạy thử.

### Lịch từ 29/12/2026 tới Tết (đề xuất, người dùng đổi được)

P2 đã xong phần dữ liệu, P3 đang gán nhãn, P4 đã có đủ hệ và đã chạy thử. Còn khoảng năm tuần rưỡi.

| Hạn | Người dùng | Agent |
|---|---|---|
| 05/01 | Đọc xong 230 mục nhóm V. Tìm người đọc thứ hai | Chốt cách chấm câu từ chối. Khóa prompt: xong ngày 30/12 |
| 10/01 | Đọc 40 bài của V3, viết lại 160 câu nhóm G và 20 câu K3; đọc 107 mục trích dẫn nhầm ([METHOD_DESIGN.md](METHOD_DESIGN.md) mục 12, đã quyết làm ngày 29/12). Người thứ hai xong ít nhất 46 mục | Khóa bảng nhãn lần một, ghép câu hỏi, tính SHA-256 |
| 18/01 | Bắt đầu viết phần giới thiệu và công trình liên quan từ các bài đã đọc | Lượt chạy chính thức trên Kaggle: khoảng 16 giờ GPU, chia nhiều phiên |
| 24/01 | Không có người thứ hai thì tự đọc lại 46 mục, sớm nhất 14 ngày sau lần đọc đầu | Chấm điểm, kiểm định, bảng và hình |
| 31/01 | Đọc và sửa bản nháp báo cáo | Viết nháp phần phương pháp, thực nghiệm, giới hạn |
| 03/02 | Nộp | Kiểm lần cuối mọi con số với file kết quả |

**Chỗ dễ trễ:**
- *GPU miễn phí:* hai lượt thử gần nhất đều phải xếp hàng hơn một tiếng. Hạn 18/01 chừa sẵn vài ngày để chạy lại.
- *Lượt chạy phụ thuộc vào nhãn ít hơn vẻ ngoài.* Với nhóm V, nhãn chỉ cần khi chấm. Nếu trễ nhãn thì có thể chạy mọi cặp trước, rồi chỉ chấm các cặp có nhãn rõ. Muốn vậy, prompt phải khóa trước và không ai được xem câu trả lời khi chưa đọc xong.
- *Thiếu thời gian thì bỏ theo thứ tự này:* K2, tên Việt từ sách, V3, câu trích dẫn nhầm. Không bỏ việc đo độ nhất quán của nhãn.

### Track song song L — Literature review

Người dùng làm trong lúc chờ các bước kỹ thuật, ví dụ khi đang chạy import hay thực nghiệm. Mỗi đợt review phải xong trước phase dùng đến nó.

| Tuần | Đợt | Phạm vi | Phục vụ | Gate |
|---|---|---|---|---|
| 1–2 | L1 — Scoping | Quét rộng 4 cụm: (a) KG cây thuốc/dược liệu và YHCT (ví dụ TCMSP, HERB, SymMap, LOTUS, VietMedKG); (b) KGQA, GraphRAG, text-to-Cypher; (c) attribution/citation và abstention/selective QA; (d) tài nguyên NLP y sinh tiếng Việt | Định vị C1–C3, chọn nguồn cho P2 | Ma trận 30–50 paper; mỗi dòng có DOI/arXiv ID kiểm chứng được |
| 3–4 | L2 — Focused | Cách xây benchmark (guideline gán nhãn, IAA, chống leakage, câu không trả lời được) và chọn baseline/metric | Thiết kế P3, P4 | ~10 paper cốt lõi đọc toàn văn, có ghi chú phương pháp |
| 6–8 | L3 — Related work | Cập nhật paper mới nhất, viết mục Related Work và bảng so sánh với các công trình gần nhất | P6 | Mọi trích dẫn đều đã đọc nguồn gốc |

**Trạng thái:** L1 đã có danh sách đọc (2026-12-14): [docs/literature/](literature/README.md), 66 paper (13 bài thêm ngày 2026-12-28, 3 bài ngày 2026-12-29) với identifier đã tra Crossref/arXiv/ACL Anthology, 12 bài tier A đọc toàn văn trước. Người dùng đang đọc. Từ 2026-12-28 có [bản tóm tắt đọc song song](literature/compact/README.md) cho 12 bài này; không trích dẫn từ các bản đó.

**Quy ước:**
- Lưu ở `docs/literature/`: `matrix.csv` gồm các cột paper, năm, venue, DOI/arXiv, task, dữ liệu, metric, liên quan C1/C2/C3, gap, đã đọc toàn văn (y/n); ghi chú dài để trong `notes/<id>.md`.
- **Không trích dẫn paper chưa mở nguồn gốc.** Không dùng tóm tắt do LLM sinh ra làm nguồn, kể cả tóm tắt từ công cụ đọc paper. LLM có thể bịa paper hoặc bịa con số, nên số liệu baseline phải lấy trực tiếp từ bảng trong bài.
- Ưu tiên paper từ 2023 trở đi cho cụm (b) và (c), vì lĩnh vực thay đổi nhanh. Cụm (a) cần cả các resource kinh điển.

## 5. Giai đoạn B — bài báo journal (sau Tết, ~3–4 tháng)
Mở rộng KG và benchmark, chạy model lớn hơn (DGX), thêm người gán nhãn thứ hai, kiểm định với chuyên gia trên một tập con, viết bài. Venue ứng viên (kiểm tra quartile trên SCImago khi chốt): J. Biomedical Informatics, BMC Med. Inform. Decis. Mak., Database (Oxford), J. Biomedical Semantics, ACM TALLIP, Scientific Data.

## 6. Rủi ro chính
1. Chưa có nguồn công dụng **tiếng Việt** vừa có quyền sử dụng vừa có provenance → giai đoạn A tập trung vào định danh và occurrence. Có thể bù một phần bằng nguồn tiếng Anh ([USES_DATA.md](USES_DATA.md)); nguồn này gần như không có dữ liệu về Việt Nam.
2. Tên Việt bị đồng âm/đồng nghĩa với nhiều loài → nối nhầm thực thể.
3. Citation không đồng nghĩa với entailment: có trích dẫn chưa chắc nguồn nói đúng claim. Đã đo một phần (2026-12-28): ở khoảng 5–6% bản ghi LOTUS của 300 loài, tiêu đề và tóm tắt của bài được dẫn chỉ nêu loài khác cùng chi ([PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md)). Đây cũng có thể thành một đóng góp phụ ([METHOD_DESIGN.md](METHOD_DESIGN.md), mục 8).
4. Thiếu chuyên gia lĩnh vực.
5. Deadline ngắn → giữ phạm vi pilot.
6. Họ Thầu dầu có thể không đủ 48 loài trong sách: chỉ 53 trong 150 loài của bảng thấy ghi nhận ở Việt Nam → đã bỏ phụ thuộc vào sách (2026-12-28): 80 loài lấy từ các loài thấy ghi nhận ở Việt Nam, sách chỉ còn cho tên Việt và cho biết loài nào là cây thuốc ([BOOK_NAMES_GUIDE.md](annotation/BOOK_NAMES_GUIDE.md) mục 4).
7. Câu hỏi có thể quá dễ mà không ai nhận ra → đo các mốc không dùng LLM cho từng loại câu trước khi chốt, và báo cáo kèm. Đã gặp hai lần trong bản nháp ([BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md), mục 4).
