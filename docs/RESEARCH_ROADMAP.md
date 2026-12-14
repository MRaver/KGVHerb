# KGVHerb — Research Roadmap

Cập nhật: 2026-12-14 (sửa hai nhận xét về VietMedKG theo [audit](AUDIT_2026-12-14.md)). Đây là **kế hoạch**, không phải kết quả. Không số liệu nào ở đây là kết quả thực nghiệm.

## 1. Định vị bài báo

**KGVHerb: knowledge graph cây thuốc Việt Nam có provenance ở mức assertion, kèm benchmark hỏi đáp có gán chứng cứ, và GraphRAG biết kiểm chứng và biết từ chối trả lời.**

Bài thuộc mảng NLP/IR, không phải y sinh lâm sàng. Câu hỏi nghiên cứu là: *hệ thống có truy hồi đúng chứng cứ, trích dẫn đúng nguồn và từ chối khi không đủ chứng cứ không?* Bài không đặt câu hỏi *cây X có chữa được bệnh Y không*.

### Lý do
- **VHO.owl không đủ làm đóng góp chính.** Ontology chủ yếu là taxonomy: 1262 class, 0 object property, 6 individual, 1 phát biểu `has_herb`. Xem [HANDOFF](HANDOFF.md).
- **Baseline VietMedKG (ACM TALLIP 2025) có các điểm yếu đã được audit** trong `D:\VietMedKG\docs\`:
  - dữ liệu bệnh học Trung Quốc, dịch tự động theo code trong repo; schema 18 cột xoay quanh bệnh, không có cột hay kiểu thực thể cây thuốc (tỷ lệ nội dung nói về cây thuốc chưa đo);
  - không có provenance;
  - benchmark sinh theo template (2-hop thực chất là hai cột trong cùng một dòng; ~92% câu 2-hop là về chế độ ăn; 63% đáp án là chuỗi gộp);
  - code đánh giá công khai chỉ chấm BLEU/ROUGE/METEOR trên 10–20 câu đầu của file đầu vào không có trong repo, và repo không lưu kết quả. **Phần đánh giá trong bài báo chưa được đối chiếu**; phải đọc bài trước khi đưa nhận xét này vào paper.

## 2. Ba đóng góp

**C1 — Resource (KG hai tầng)**
- Tầng 1: VHO RDF-faithful (đã implement, offline).
- Tầng 2: dữ liệu làm giàu. Mỗi assertion ghi nguồn, phiên bản, hash, locator, license và loại chứng cứ. Nguồn ứng viên lấy từ [HERBAL_DATA_FEASIBILITY](HERBAL_DATA_FEASIBILITY.md):
  - ScienceDB: tên Việt ↔ taxon GBIF (CC BY);
  - LOTUS/Wikidata: compound ↔ taxon ↔ reference (CC BY/CC0);
  - công dụng truyền thống: chỉ thêm khi đã rõ quyền sử dụng.

**C2 — Benchmark**
- Gán chứng cứ cho từng câu hỏi.
- Gồm các loại: 1-hop và 2-hop đi trên đồ thị thật, câu nhiều đáp án, tên Việt mơ hồ, câu không đủ chứng cứ (đáp án đúng là từ chối).
- Chia tập có chống leakage.
- Gán nhãn kiểu *source-entailment* (đoạn nguồn có nói đúng claim không), 2 người gán, báo cáo Cohen's κ.

**C3 — Method**
- Entity linking theo alias tiếng Việt.
- Truy hồi hybrid (đồ thị + văn bản).
- Bộ kiểm chứng chứng cứ và cơ chế từ chối.
- Baseline so sánh: zero-shot, BM25/dense RAG, text-to-Cypher kiểu VietMedKG.
- Ablation từng thành phần.
- Metric: EM/F1 trên tập đáp án, retrieval recall@k, citation precision, chất lượng từ chối, kèm bootstrap CI và kiểm định ý nghĩa.

## 3. Ràng buộc

- **Nhân sự:** chỉ có thầy hướng dẫn chuyên NLP/LLM, chưa có chuyên gia Dược/YHCT. Vì vậy không đưa ra claim lâm sàng. Ở giai đoạn B nên tìm thêm đồng tác giả bên Dược.
- **Tài nguyên:** GPU local ≥16GB, Colab/Kaggle, API trả phí; có thể xin dùng DGX A100/H200 của lab UIT.
- **Thời hạn:** báo cáo NCKH xong trước Tết 2027 (~06/02/2027).

## 4. Giai đoạn A — báo cáo NCKH (8 tuần)

| Tuần | Phase | Việc | Gate |
|---|---|---|---|
| 1 | P0 | Dọn repo, sửa đường dẫn, test xanh, viết roadmap | ✅ 2026-12-09 |
| 1 | P1a | Ổn định snapshot identity | ✅ 2026-12-09 |
| 1 | P1b | Import VHO vào `vietherb-test`, chạy integration suite | ✅ 2026-12-10 |
| 2–3 | P2 | Dữ liệu pilot 50–100 loài: tên Việt ↔ taxon, compound ↔ taxon ↔ reference, có provenance | Kiểm tra license, round-trip provenance |
| 3–4 | P3 | Benchmark pilot 200–300 câu, guideline gán nhãn, IAA | κ được báo cáo, không tự tạo gold |
| 5–6 | P4 | Baseline và phương pháp đề xuất | Pipeline tái lập được, log đầy đủ |
| 7 | P5 | Thực nghiệm và ablation | Chỉ báo cáo kết quả thật |
| 8 | P6 | Viết báo cáo NCKH | — |

### Track song song L — Literature review

Người dùng làm trong lúc chờ các bước kỹ thuật, ví dụ khi đang chạy import hay thực nghiệm. Mỗi đợt review phải xong trước phase dùng đến nó.

| Tuần | Đợt | Phạm vi | Phục vụ | Gate |
|---|---|---|---|---|
| 1–2 | L1 — Scoping | Quét rộng 4 cụm: (a) KG cây thuốc/dược liệu và YHCT (ví dụ TCMSP, HERB, SymMap, LOTUS, VietMedKG); (b) KGQA, GraphRAG, text-to-Cypher; (c) attribution/citation và abstention/selective QA; (d) tài nguyên NLP y sinh tiếng Việt | Định vị C1–C3, chọn nguồn cho P2 | Ma trận 30–50 paper; mỗi dòng có DOI/arXiv ID kiểm chứng được |
| 3–4 | L2 — Focused | Cách xây benchmark (guideline gán nhãn, IAA, chống leakage, câu không trả lời được) và chọn baseline/metric | Thiết kế P3, P4 | ~10 paper cốt lõi đọc toàn văn, có ghi chú phương pháp |
| 6–8 | L3 — Related work | Cập nhật paper mới nhất, viết mục Related Work và bảng so sánh với các công trình gần nhất | P6 | Mọi trích dẫn đều đã đọc nguồn gốc |

**Trạng thái:** L1 đã có danh sách đọc (2026-12-14): [docs/literature/](literature/README.md), 50 paper với identifier đã tra Crossref/arXiv/ACL Anthology, 12 bài tier A đọc toàn văn trước. Người dùng đang đọc.

**Quy ước:**
- Lưu ở `docs/literature/`: `matrix.csv` gồm các cột paper, năm, venue, DOI/arXiv, task, dữ liệu, metric, liên quan C1/C2/C3, gap, đã đọc toàn văn (y/n); ghi chú dài để trong `notes/<id>.md`.
- **Không trích dẫn paper chưa mở nguồn gốc.** Không dùng tóm tắt do LLM sinh ra làm nguồn, kể cả tóm tắt từ công cụ đọc paper. LLM có thể bịa paper hoặc bịa con số, nên số liệu baseline phải lấy trực tiếp từ bảng trong bài.
- Ưu tiên paper từ 2023 trở đi cho cụm (b) và (c), vì lĩnh vực thay đổi nhanh. Cụm (a) cần cả các resource kinh điển.

## 5. Giai đoạn B — bài báo journal (sau Tết, ~3–4 tháng)
Mở rộng KG và benchmark, chạy model lớn hơn (DGX), kiểm định với chuyên gia trên một tập con, viết bài. Venue ứng viên (kiểm tra quartile trên SCImago khi chốt): J. Biomedical Informatics, BMC Med. Inform. Decis. Mak., Database (Oxford), J. Biomedical Semantics, ACM TALLIP, Scientific Data.

## 6. Rủi ro chính
1. Chưa có nguồn công dụng tiếng Việt vừa có quyền sử dụng vừa có provenance → giai đoạn A tập trung vào định danh và occurrence.
2. Tên Việt bị đồng âm/đồng nghĩa với nhiều loài → nối nhầm thực thể.
3. Citation không đồng nghĩa với entailment: có trích dẫn chưa chắc nguồn nói đúng claim.
4. Thiếu chuyên gia lĩnh vực.
5. Deadline ngắn → giữ phạm vi pilot.
