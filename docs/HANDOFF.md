# KGVHerb — Handoff

Cập nhật: **2026-12-28**. Lịch sử các phiên trước nằm trong git history. Lộ trình xem ở [RESEARCH_ROADMAP.md](RESEARCH_ROADMAP.md).

## 1. Trạng thái hiện tại

**Xong**
- P0, P1a, **P1b** (2026-12-10): tầng 1 (VHO) nằm trong `vietherb-test`, đã qua validation.
- P2a–P2c: LOTUS 260413 có checksum, profile, và snapshot tên Việt từ Wikidata. Chỉ 6,1% thực vật của LOTUS có tên Việt ứng viên.
- P2d cho 300 loài của bảng v2: 285 loài chốt được tên theo GBIF và gắn vào VHO.
- P2e (2026-12-28): schema, builder, writer. **Plan 300 loài đã nằm trong `vietherb-test`** và khớp file gốc (§5i). Đây chưa phải pilot 80 loài.

**Chờ người dùng**
1. Ghi tên Việt từ sách vào `data/annotation/book-names-sheet-v2.csv` theo [hướng dẫn](annotation/BOOK_NAMES_GUIDE.md). Pilot 80 loài được chọn từ bảng này. **Quyết kèm:** họ Thầu dầu khó đủ 48 loài, bù thế nào? Xem [QUOTA_CHECK_20261228.md](annotation/QUOTA_CHECK_20261228.md). Bắt đầu ghi được ngay, không cần chờ.
2. Duyệt 15 loài chưa chốt tên và cách đếm các dòng cùng loài: [TAXON_REVIEW_20261228.md](annotation/TAXON_REVIEW_20261228.md).
3. Quyết 10 điểm của bản nháp benchmark: [BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md), mục 6 (cùng thầy). Gấp nhất là tìm người gán nhãn thứ hai. Đợt đọc thử 50 mục không cần chờ ghi sách.
4. Tải metadata ScienceDB (có thể cần đăng nhập; suy ra từ mã của trang, chưa kiểm).
5. Đọc paper (track L): [danh sách](literature/README.md) và [bản tóm tắt đọc song song](literature/compact/README.md).
6. Có đưa dữ liệu công dụng vào KG và benchmark không: [USES_DATA.md](USES_DATA.md), mục 6 (cùng thầy).
7. Chọn LLM và trọng tâm của phương pháp: [METHOD_DESIGN.md](METHOD_DESIGN.md), mục 8 (cùng thầy).

**Phát hiện cần nhớ:** ở khoảng 5–6% bản ghi LOTUS của 300 loài, bài báo được dẫn chỉ nêu loài khác cùng chi. Xem [PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md) trước khi dùng dữ liệu làm đáp án chuẩn.

Số liệu của P2 ở [KG_LAYER2_PILOT.md](KG_LAYER2_PILOT.md).

**Audit 2026-12-14:** đã kiểm lại mọi kết luận từ đầu dự án bằng script độc lập. Kết quả: 22 đúng, 17 vội, 8 sai hoặc lỗi thời, 2 chưa kiểm được. Tài liệu đã sửa. Tình trạng các đề xuất:
- Đề xuất 1–3 (sửa code khớp tên với VHO) đã làm ngày 2026-12-20 (§5f).
- Đề xuất 5 (pool B) đã chốt ngày 2026-12-19: giữ nguyên thứ tự.
- Còn lại đề xuất 4, 6, 7.
- Pool B thiếu Asteraceae và Fabaceae: người dùng chốt ngày 2026-12-20, đã sinh lại thành bảng v2 (§5g).

Xem [AUDIT_2026-12-14.md](AUDIT_2026-12-14.md) và §5e.

| Hạng mục | Trạng thái |
|---|---|
| Parser/codec RDF-faithful, ImportPlan, guarded writer, runner | Implemented, kiểm chứng offline và trên Neo4j thật |
| Test offline | **351 passed**, 29 module, 0 lỗi (2026-12-28; mỗi module chạy trong một tiến trình riêng) |
| Dry-run offline | Pass: 2646 triple, 6 root, 1288 IRI term, 97 literal term, missing/extra/mismatch 0/0/0 |
| Import Neo4j thật, tầng 1 | **Pass** (§5d): import, 5 rollback probe, round-trip strict, idempotency, duplicate-role rejection, validation sau rollback |
| Import Neo4j thật, tầng 2 | **Pass** (§5i): 38.554 entity, 47.267 assertion, 76.292 evidence; missing/extra/mismatch 0/0/0; khớp file gốc |
| Dữ liệu pilot | Đang chờ ghi sách, rồi mới chọn 80 loài và build lại |
| Benchmark | Bản nháp thiết kế; có câu mẫu, truy vấn và code chấm điểm; chưa chọn câu hỏi nào ([BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md)) |
| GraphRAG | Bản nháp phương pháp ([METHOD_DESIGN.md](METHOD_DESIGN.md)). Chưa chạy LLM nào |

Thiết kế và API importer: [KG_LAYER1_IMPORTER.md](KG_LAYER1_IMPORTER.md). Báo cáo dry-run có manifest gần nhất: [phase2b_offline/](phase2b_offline/VALIDATION_REPORT.md). Manifest này được tạo ở đường dẫn cũ `D:\vietherb_rag`, giữ nguyên làm provenance.

## 2. Dữ kiện đã xác minh về VHO.owl

- File `src/VHO.owl`, 420.694 byte, SHA-256 `2f7083f9fc1758edfadd45bf3b721661c585f1c2d3c750d509d94af78976aa73`.
- Định dạng RDF/XML, `xml:base` = `http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO`.
- Số lượng: 2646 triple, 1262 `owl:Class`, 1256 `rdfs:subClassOf`, 18 `owl:AnnotationProperty`, 0 object property, 0 datatype property.
- 6 `owl:NamedIndividual` (đồng thời cũng là class): alpha-amyrin, beta-amyrin, ellagic_acid, euphorbianin, rutin, taraxerol.
- Không có blank node, không có chu trình, không có đa kế thừa.
- 6 root: plantae_family (699 hậu duệ), effect (165), metabolite (161), distribution (136), fungi_kingdom (95), morphology (0).
- 100 literal occurrence (97 giá trị duy nhất), language en=80, vn=20. Chỉ 16 class có `rdfs:label`.
- Có đúng 1 phát biểu `has_herb` (Hau_Giang → euphorbia_hira). `has_herb` là annotation property, không phải object property.
- **Kết luận:** VHO là taxonomy, chưa phải KG thực thể–quan hệ đầy đủ. Dùng làm khung (tầng 1), còn đóng góp nghiên cứu nằm ở tầng 2.

## 3. Môi trường

- Repo `D:\KGVHerb`. Branch `Phase2-Preflight`, remote `origin` = `MRaver/vietherb_rag`. Khi push, GitHub báo repo đã chuyển sang `MRaver/KGVHerb` (vẫn redirect được); người dùng nên chạy `git remote set-url origin https://github.com/MRaver/KGVHerb.git`. Global git config đã có `safe.directory D:/KGVHerb`.
- `venv`: Python 3.15.2, RDFLib 7.6.0, neo4j driver 6.4.1. venv được tạo ở `D:\vietherb_rag` nhưng vẫn chạy được tại vị trí mới.
- Thông tin Neo4j do người dùng báo, agent chưa tự đo: Desktop 2.3.1, server Enterprise 2026.10.2, DBMS `VietherbDB`, Bolt `bolt://127.0.0.1:7687`, data `D:\Neo4jData` (`NEO4J_DESKTOP_DATA_PATH`). Các database `neo4j`, `system`, `vietherb-test` ONLINE. `vietherb-test` được tạo lại với store `record-aligned-1.1` ngày 2026-12-10 (§5c), có 5 unique constraint của tầng 1 và 11 của tầng 2, chứa tầng 1 (§5d) và plan 300 loài của tầng 2 (§5i), đều đã VALIDATED.
- Credential chỉ truyền qua biến môi trường `NEO4J_USERNAME` / `NEO4J_PASSWORD`. Không bao giờ dán vào chat hay log.

### Thay đổi môi trường 2026-12-10

- **APOC:** `apoc-2026.10.2-core.jar` (SHA-256 `B552E93C…BCEFBF0`) được copy từ `labs/` sang `plugins/` của DBMS, có hiệu lực sau khi restart. Mục đích: `apoc.meta.schema` cho MCP. Import/validation **không** dùng APOC.
- **MCP chỉ đọc:**
  - Gói `mcp-neo4j-cypher` 0.6.0, cài trong venv riêng `D:\Tools\neo4j-mcp-py\venv` từ wheel PyPI, `--no-index`.
  - Launcher `tools/neo4j_mcp_launch.py`: ép `--read-only`, và stub pywin32 vì Windows **Smart App Control** chặn DLL chưa ký. pywin32 chỉ được dùng cho stdio *client* của MCP.
  - Cấu hình `.mcp.json`: user `kgv_reader` (role `kgv_read`: ACCESS và MATCH chỉ trên `vietherb-test`, cùng SHOW CONSTRAINT/INDEX). Mật khẩu lấy từ biến môi trường User `KGV_NEO4J_READER_PASSWORD`, không nằm trong repo.
- **Kiểm tra (2026-12-10):**
  - `apoc.version()` = 2026.10.2. Người dùng đã tạo user `kgv_reader` trên `system`.
  - MCP `neo4j-vietherb` kết nối được và chỉ hiện 2 tool đọc: `read_neo4j_cypher`, `get_neo4j_schema`.
  - Đọc qua MCP: RdfTerm 1385, ImportSnapshot 1, ImportRun 1, SourceArtifact 1, RdfTriple 0. Snapshot `ec3062c9…` LOADING, owner `integration-b38b3f43ac25404787df9f3a2a4923be` (run 2, startedUtc 09:28:51Z).
  - Gửi query ghi thử (SET trên label không tồn tại) bị từ chối: "Only MATCH queries are allowed for read-query".
- Binary Go `neo4j-mcp.exe` v2.2.0 (`D:\Tools\neo4j-mcp`, SHA-256 khớp) bị Smart App Control chặn vì chưa ký. Không dùng.

## 4. Open issues

1. ~~Integration suite trên server thật chưa chạy~~ → **pass 2026-12-10**, xem §5d.
2. Chưa có nguồn công dụng **tiếng Việt** vừa có quyền sử dụng vừa có provenance. Nguồn tiếng Anh thì đã có, chờ quyết ([USES_DATA.md](USES_DATA.md)).
3. ~~snapshotKey phụ thuộc đường dẫn~~ → **đã sửa ở P1a**, xem §5.

## 5i. Phiên đêm 2026-12-28

Người dùng cho phép làm việc tự động qua đêm. Hai việc trên Neo4j có phép riêng: một lần import tầng 2 và một lần đổi mật khẩu. **Phép này không áp dụng cho các lần ghi sau.**

**Neo4j**
- Tạo 11 constraint, rồi import plan v2 vào `vietherb-test` (04:27–04:29). Mọi kiểm tra của runner đều đạt. Tầng 1 giữ nguyên, không xóa gì. Chi tiết ở [KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md) §6.
- Đọc lại database bằng tài khoản chỉ đọc và so với file gốc: 75.118/75.118 bản ghi chất–cây–bài báo giống hệt. Lệch duy nhất là thiếu 3 mã GBIF phụ; plan mở rộng đã có đủ (§5j).
- Mật khẩu của user `neo4j` đã đổi theo yêu cầu; người dùng sẽ tự đổi lại lần nữa. Không mật khẩu nào nằm trong repo hay lịch sử git (đã quét).
- MCP `neo4j-vietherb` không kết nối được trong phiên này, vì server chưa bật lúc mở phiên. Thử lại bằng `/mcp`.

**Code và dữ liệu ở commit `82a308f`**
- `.gitattributes`: git không còn đổi ký tự xuống dòng của file có hash. Trước đó clone mới sẽ sai hash. Có test `test_repo_bytes`.
- `vietherb_enrichment.book_sheet`: lệnh `check`, `freeze`, `compare` cho bảng ghi sách, và adapter đưa tên từ sách vào tầng 2.
- `vietherb_enrichment.vho_genera`: so 287 chi của VHO với GBIF. 230 chi còn dùng tên được chấp nhận, 53 chi là tên cũ. Tên cũ không giấu dữ liệu LOTUS nào, nên quy tắc map giữ nguyên.
- Bản tóm tắt đọc song song cho 12 paper. Không được dùng để trích dẫn.

**Code và dữ liệu chưa commit** (chờ người dùng cho phép)
- `vietherb_benchmark.feasibility` và [BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md): đếm câu hỏi có thể làm, thử tìm loài và chất trong tóm tắt.
- `vietherb_benchmark.paper_species` và [PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md): bài báo được dẫn có nêu đúng loài không.
- `vietherb_enrichment.pilot_synonyms`: tên khác của 300 loài theo GBIF và NCBI, và phiếu soát tên.
- `acquire`: thêm hai bản LOTUS cũ (12/2021, 01/2023), chỉ để biết một bản ghi có từ bao giờ.
- `tools/*_checks_20261228/`: các script kiểm chéo và kết quả.
- Ma trận đọc: thêm 3 bài liên quan tới việc kiểm trích dẫn (53 bài).
- Ẩn tên tiếng Việt của 7 loài trong KG_LAYER2_PILOT, vì các loài này nằm trong bảng ghi mù. **Trước khi khóa bảng ghi sách, không viết tên tiếng Việt của loài trong bảng vào tài liệu hay chat.**

**User agent:** các lần tải đến 04:34 ngày 2026-12-28 (GBIF, Wikidata, OpenAlex, Europe PMC…) gửi tên `kgvherb-research-client`, tức có tên dự án, trái với quy tắc không gửi tên dự án ra ngoài. Không có tên người hay email. Đã đổi thành `research-data-client` trong mọi script. Manifest cũ giữ nguyên giá trị cũ vì đó là bản ghi trung thực.

**Bước tiếp:** sau khi người dùng ghi sách và duyệt phiếu soát, chọn 80 loài, build lại plan với `--extended`, rồi xin phép import.

## 5j. Sáng 2026-12-28, tiếp tục khi người dùng ngủ

Người dùng để lại mọi quyết định đang mở và bảo làm tiếp. **Không commit, không push, không ghi vào Neo4j.** Mọi thứ dưới đây chưa commit.

- **Bảng ghi sách:** chỉ 53 trong 150 loài của pool A thấy ghi nhận ở Việt Nam, trong khi cần 48 loài có trong sách. Code: `vietherb_enrichment.vietnam_presence`, `tools/vietnam_checks_20261228/`. Bảng, hướng dẫn và điểm dừng trong code chưa đổi ([QUOTA_CHECK_20261228.md](annotation/QUOTA_CHECK_20261228.md)).
- **Nguồn công dụng:** bảng dân tộc học của Dr. Duke (CC0) phủ 204/300 loài, 5.583 cặp cây–công dụng. Code: `vietherb_enrichment.duke_uses`, `tools/duke_checks_20261228/`. Chưa đưa vào plan tầng 2 ([USES_DATA.md](USES_DATA.md)).
- **Chấm điểm:** `vietherb_benchmark.metrics` có F1 trên tập, trích dẫn, từ chối, độ đồng thuận và kiểm định ghép cặp theo cây. Công thức kiểm bằng ví dụ đã công bố hoặc tính tay.
- **Tầng 2 mở rộng, chỉ bật khi thêm `--extended`:** tên hợp chất, nhóm hợp chất, nối nhóm với VHO, và đủ mọi mã GBIF. Plan mặc định giữ nguyên fingerprint `7e2b51cf…`, và snapshot trong database vẫn được nhận ra. Import plan mở rộng cần thêm 2 constraint và phải xin phép ([KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md) §5b).
- **Câu hỏi nhóm G:** `vietherb_benchmark.graph_questions` có 8 câu mẫu, mỗi câu tính đáp án hai lần (Python trên plan và Cypher trên database).
  - Database thật, chỉ đọc: 200/200 câu G1a, G2, G3, G4, G6 giống hệt. G1b, G1c, G5 phải chờ import plan mở rộng.
  - File gốc của LOTUS: 1.184/1.184 câu ổn định của 80 loài giống hệt (trừ G1c, vì cần phân loại của VHO).
  - "Câu ổn định" là câu có đáp án không phụ thuộc các quyết định còn mở. Mỗi loại câu có kèm mức đoán bừa. Nhờ đó thấy loại G3 gần như vô ích: luôn trả lời "β-sitosterol" đã được F1 0,42.
- **Hai lỗ hổng trong bản thiết kế benchmark, đã đo và đề xuất cách sửa** (BENCHMARK_DESIGN mục 4 và 5):
  - Câu "có hay không": nếu chỉ lấy câu "có" từ cặp có bản ghi thì tìm hai cái tên trong tóm tắt là đúng gần 100%. Cách sửa: thêm cặp được tóm tắt nêu cùng nhau mà KG không có bản ghi, rồi để hai người đọc xếp loại. Chỉ rút cặp có đúng một tóm tắt, để nhãn của tóm tắt đó cũng là đáp án. Code: `vietherb_benchmark.text_pairs` (phân loại cặp, rút danh sách đọc, so hai người đọc).
  - Loại V2, mới thêm: KG có bản ghi, nhưng bài được dẫn chỉ nói về loài khác. Loại này đo xem hệ có kiểm lại trích dẫn không. 80 loài đầu bảng có 32 cặp; Claude đọc cả 32: 29 cặp tóm tắt không nói cây có chất, 3 cặp không rõ.
  - Câu tra đồ thị theo mẫu: `vietherb_benchmark.lookup`, một luật không dùng LLM, đạt F1 từ 0,995 trở lên ở mọi loại một bước. Cách sửa: thêm loại hai bước G6 và để người viết lại câu hỏi.
- **Năm lỗi trong chính bản thiết kế, tìm ra khi viết bản nháp phương pháp và đã sửa:**
  - 8 trong 118 cặp V2 "có một tóm tắt" thật ra còn một bài được dẫn khác nêu tên chất, mà người đọc sẽ không thấy. Nay tính cả bài đó, còn 110 cặp.
  - V2 được chọn bằng chính phép so tên mà hệ đề xuất dùng. Vì vậy V2 chỉ đo các hệ không kiểm sai bao nhiêu; phép kiểm chấm riêng bằng nhãn của người đọc.
  - 20 câu V2 là quá ít (chênh 50 điểm cũng chỉ có 75% cơ hội thấy được). Nay lấy khoảng 50 câu, từ mọi loài của phần test.
  - Chưa có dữ liệu để thử prompt. Nay có 141 loài gần như chắc không vào pilot: `text_pairs sample --part trial`, `evaluate questions --trial`. Hai phần không chung cây và không chung tóm tắt.
  - Hệ luôn nói "không" sẽ đúng hết câu bẫy và V2, nên tiêu chí phải tính cả câu "có".
  - Tổng số câu nay là 420 (V 210, G 160, K 50), trên KG 300 loài đang có.
- **So tên chỉ tìm ra khoảng 40% số bản ghi mà tóm tắt không đỡ** (ước lượng thô, từ một lượt đọc của agent): `tools/benchmark_checks_20261228/what_the_name_rule_misses.py`. Tóm tắt xác nhận được cả cây lẫn chất ở tối đa 9% số bản ghi: `what_texts_confirm.py` cùng thư mục. Mẹo đếm từ khóa đúng 65% câu "có" và 78% câu bẫy: `cue_words.py`.
- **Bản nháp phương pháp C3:** [METHOD_DESIGN.md](METHOD_DESIGN.md), gồm sáu hệ so sánh, tiêu chí đặt trước, rủi ro lớn nhất và công trình gần nhất. Ma trận đọc thêm 10 bài (63 bài). Mới tìm bằng 7 truy vấn web, chưa được viết "đầu tiên".
- **Hướng dẫn gán nhãn nhóm V:** bản nháp với 20 ví dụ thật, đủ cho hai người làm thử 50 mục ([SOURCE_LABEL_GUIDE.md](annotation/SOURCE_LABEL_GUIDE.md)). Chờ chốt câu 2 và 3 ở mục 6 của bản thiết kế.
- **Tìm kiếm:** `vietherb_benchmark.bm25` là baseline tìm tóm tắt.
- **Tóm tắt từ Europe PMC** cho cùng 11.524 DOI: snapshot `pilot-papers-europepmc-20261228`. Tỷ lệ "chỉ nêu loài khác cùng chi" gần như không đổi khi đọc thêm nguồn này (6,0% thành 6,1%).
- **Sửa lỗi tải:** kết nối bị ngắt nay được thử lại (`feasibility.download`, `gbif_taxa`, `wikidata_names`), có test.
- **Khung chấm điểm:** `vietherb_benchmark.evaluate` đọc file câu hỏi và file câu trả lời của một hệ, nối tên về mã, chấm và so hai hệ. Chưa gọi LLM nào. File rút thử nằm ở `.tmp/`, không phải benchmark.
- **Nhóm chất là do mô hình NPClassifier đoán**, và 11,4% số chất có từ hai nhãn trở lên. D-glucose mang cả nhãn *Flavones*. LOTUS chép đúng (61/61 chất khớp với dịch vụ gốc: `tools/layer2_checks_20261228/npclassifier_probe.py`). Câu hỏi theo nhóm chỉ dùng chất có đúng một nhãn.

**Đọc trước khi sửa code benchmark:** định nghĩa ở [BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md) mục 2 và docstring của `graph_questions`. Số liệu tạo lại bằng các lệnh ở mục 8 của tài liệu đó.

## 5h. Writer Neo4j cho tầng 2 (2026-12-20)

- Thêm `vietherb_layer2/writer.py`, `vietherb_layer2/integration_runner.py`, `tools/layer2_constraints.cypher`, `tests/test_layer2_writer.py`. Thiết kế và lệnh ở [KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md) §6.
- Lúc viết chưa ghi gì vào Neo4j. **Đã chạy trên server thật ngày 2026-12-28, xem §5i.**
- Đổi trong code cũ:
  - Key evidence sang `l2-evidence-v2` (phủ toàn bộ nội dung). Fingerprint plan v2 thành `7e2b51cf5e5ba737…`, số đếm không đổi.
  - `Builder.build` từ chối entity hoặc nguồn không có evidence nào dẫn tới. Adapter GBIF vì thế bỏ qua loài không có claim nào, vẫn đếm vào `needsReview`.
  - `inspect_target` và `rollback_probes` nhận thêm tham số `required`; mặc định vẫn là tầng 1.
- Plan v1 và v2 dùng chung 32.256 entity, 38.413 assertion và 60.817 evidence, không có xung đột payload. Hai snapshot có thể cùng nằm trong một database.
- ~~Bước tiếp: chạy script constraint, `--read-only`, `--execute-writes`.~~ Đã xong (§5i).

## 5g. Bảng ghi sách v2, có thêm họ Cúc và họ Đậu (2026-12-20)

- Người dùng chốt: sinh lại pool B rồi push.
- **Bảng cần ghi từ nay là `data/annotation/book-names-sheet-v2.csv`.** v1 giữ lại để đối chiếu; lúc thay, v1 chưa có dòng nào được ghi. Hướng dẫn ghi đã lên v2.
- Pool A giống hệt v1. Pool B giữ 110 dòng, thay 40 (26 Fabaceae, 14 Asteraceae). Cách xếp hạng không đổi.
- Code:
  - `pilot_pool`: so tên họ qua `family_key`; chỉ gắn nhãn `genus` khi chi VHO cùng họ với loài (không đổi kết quả trên dữ liệu này); `.meta.json` ghi thêm quy tắc và lý do có v2.
  - `gbif_taxa fetch --reuse-from`: chép response của request trùng từ snapshot đã xong, từ chối nếu backbone đã đổi.
  - `vietherb_layer2.build`: mặc định dùng v2, thêm `--gbif-snapshot`.
- GBIF `gbif-pilot-20261220`: 285 loài phân giải, 15 cần review; map VHO 1 loài / 143 chi / 141 họ. 260 loài chung cho kết quả giống hệt v1.
- *Artemisia annua* vào danh sách review vì mã GBIF trong LOTUS trỏ tới bản đồng âm *A. annua* Pall. Đã đối chiếu thêm: mã NCBI và Open Tree của LOTUS vẫn đúng *A. annua* L., và mã GBIF đó trùng với Wikidata. **Không phải lỗi xác định loài của LOTUS.**
- **Quy tắc (người dùng, 2026-12-20):** trước khi nhận xét dữ liệu đã công bố là sai, phải đối chiếu lại với nguồn độc lập.
- Plan tầng 2 cho v2: 38.554 entity, 47.267 assertion, fingerprint `2af694cdcc54786a…` (từ §5h là `7e2b51cf5e5ba737…`). Chưa ghi gì vào Neo4j.
- `wikidata_names` (P2c) vẫn so tên họ y hệt, nên dòng "thuộc họ có trong VHO" của P2c chưa tính hai họ này.
- Phần code và dữ liệu nằm ở commit `05d164b`; tài liệu nằm ở commit kế tiếp.

## 5f. Sửa code khớp tên với VHO (2026-12-20)

- Người dùng đồng ý làm đề xuất 1–3 của audit và dặn ghi chú rằng chi thực vật *Anabaena* nay gọi là *Romanoa*.
- **Phạm vi:** chỉ sửa code của dự án và các file do code sinh ra.
  - `src/VHO.owl` giữ nguyên từng byte (SHA-256 vẫn là `2f7083f9…`).
  - Neo4j `vietherb-test` không bị động tới.
  - Dữ liệu tải về trong `data/raw/` giữ nguyên.
  - IRI `anabaena` và `euphorbia_hira` giữ nguyên.
- Code:
  - `vho_taxa`:
    - `plant_taxa` trả thêm `family` (họ gần nhất theo heuristic, dựa trên cây `subClassOf`) và `labels` (lấy từ `rdfs:label`).
    - Thêm `family_key`, quy đổi 8 tên họ ICN Điều 18.5 về nom. alt. -aceae. Papilionaceae không quy đổi.
    - Thêm `label_key`.
  - `lotus_profile`:
    - Tên họ và chi chỉ tính ở dòng `Archaeplastida`. Tên chỉ khớp ở giới khác được ghi riêng trong `matchedOnlyOutsideKingdom`.
    - Tên họ được quy đổi trước khi so; tên loài được so cả với nhãn. Quy tắc đã dùng ghi ở `matchedVia`.
    - Sửa lỗi đếm organism ở dòng loài.
  - `gbif_taxa`:
    - Thêm `vho_index` và `map_to_vho`. Code thử bậc loài (local name, rồi `rdfs:label`), sau đó bậc chi, sau đó bậc họ.
    - Bậc loài và bậc chi chỉ được nhận khi họ của class VHO trùng với họ GBIF; ca bị từ chối ghi vào `vho_refused`.
    - Một khóa khớp nhiều class VHO thì bị từ chối vì mơ hồ.
    - Bảng có thêm cột `gbif_species` và `vho_refused`. Profile có thêm `vhoMappingPolicy` và `vhoMappingRefusals`.
  - `vietherb_layer2.adapters.gbif_taxa`: locator có thêm `gbifSpecies`.
- Test: thêm 8 test mới, sửa 3 test cũ (tổng từ 136 lên 144).
  - Ca *Anabaena*: chi thực vật vs vi khuẩn lam, có ghi chú *Romanoa*.
  - Quy đổi Compositae/Asteraceae.
  - Khớp loài qua nhãn.
  - Họ gần nhất khi một class có hai cha.
  - Từ chối khi khác họ hoặc khi không biết họ.
  - Từ chối khi mơ hồ.
- Kết quả sau khi sinh lại (git diff chỉ đổi đúng các chỗ dưới đây):
  - Profile LOTUS:
    - họ **312/410** (25.205 organism; trước 310/18.361);
    - chi **67/287** (483; trước 68/493), `anabaena` nằm trong `matchedOnlyOutsideKingdom` với 10 organism không ghi giới;
    - loài **2/2** (2 organism; trước 1/2 với số organism sai là 6).
    - Các số khác của profile không đổi.
  - GBIF: map bậc loài 1 (*E. hirta* → `euphorbia_hira`, qua `rdfs:label` "euphorbia hirta"@en), bậc chi 143, bậc họ 138, không map 2. Có 0 ca bị từ chối.
    - Ngoài *E. hirta*, chỉ đổi phần method của 143 dòng bậc chi (thêm "VHO family euphorbiaceae == backbone family").
  - Plan tầng 2: `VhoClass` 73 → 74, entity 36.349 → 36.350, `MAPPED_TO` vẫn 282. Fingerprint `0e4e7f12…` → `10a53f96b97dd164…`. Các số khác giữ nguyên.
- Phát hiện thêm: pool B của bảng v1 không có loài nào thuộc Asteraceae hay Fabaceae. Đã xử lý ở §5g.
- ~~Việc có thể làm sau: đối chiếu 287 chi VHO với tên accepted trong GBIF.~~ Đã làm ngày 2026-12-28: 53 chi mang tên cũ như *Anabaena* → *Romanoa* (KG_LAYER2_PILOT, mục "Tên chi của VHO so với GBIF").

## 5e. Audit kết luận (2026-12-14)

- Người dùng yêu cầu kiểm lại mọi kết luận từ đầu dự án. Báo cáo đầy đủ: [AUDIT_2026-12-14.md](AUDIT_2026-12-14.md). Script độc lập: `tools/audit_20261214/`.
- Mọi số đếm tái lập được, trừ một lỗi: "68/287 chi VHO khớp LOTUS (493 organism)" đúng ra là **67/287 (483)**. Chi thực vật `anabaena` của VHO khớp nhầm với 10 organism vi khuẩn lam *Anabaena* trong LOTUS.
- Các lỗi còn lại nằm ở diễn giải, đã sửa trong tài liệu:
  - nghĩa của `manual_validation = NA`;
  - "H4 được xác nhận";
  - phân loại các tên Việt mơ hồ;
  - các câu về *C. cassia*, DOUBTFUL, *Peganum*/*Rehmannia*;
  - số của ScienceDB vốn là mô tả của nhà phát hành;
  - câu "người dùng xác nhận" vốn là "hình như";
  - nhận xét về đánh giá của VietMedKG, vốn chỉ dựa trên code chứ chưa đối chiếu bài báo.
- Phát hiện thêm:
  - VHO có `rdfs:label` "euphorbia hirta" và "cỏ sữa lá lớn" cho `euphorbia_hira`;
  - cả 287 chi VHO đều thuộc `euphorbiaceae`;
  - 32 dòng đầu của pool B có những loài được nghiên cứu nhiều nhưng chưa chắc là cây thuốc, như *Arabidopsis*, ngô, lúa;
  - ma trận paper lấy sai họ của 2 tác giả Việt.
- Không sửa code và file sinh tự động. 7 đề xuất (mục "Đề xuất" của báo cáo); người dùng đã chốt đề xuất 5 ngày 2026-12-19: **giữ nguyên thứ tự pool B**.
- 2026-12-19: người dùng hỏi lại vì tìm kiếm chỉ ra vi khuẩn lam. Đã tra nguồn: IPNI có *Anabaena* A.Juss. (Euphorbiaceae); GBIF ghi là synonym của *Romanoa* Trevis. Kết luận về lỗi khớp nhầm giữ nguyên, nay có nguồn.

## 5d. P1b — integration suite PASS (2026-12-10 18:4x local, ~11:42Z)

- Lệnh: `integration_runner --database vietherb-test --execute-writes --confirm-database vietherb-test --exclusive-writer`, người dùng tự chạy; output ở `.tmp/integration_run3.jsonl`.
- Target: `vietherb-test` (store `record-aligned-1.1`), databaseID `889AB7B5…D4E`, Neo4j Kernel 2026.10.2 enterprise, Cypher 5/25. 5 constraint và RANGE index ONLINE.
- Rollback probe: cả 5 constraint đều từ chối duplicate; explicitRollback pass.
- Validation, idempotency (reimport) và postRollbackValidation đều pass. expected/export/decoded = 2646/2646/2646; missing/extra/mismatch = 0/0/0; fingerprint `4b9cb2aa…75f4` khớp offline.
- Counts: assertions 2646, triples 2646, roleLinks 7938, terms 1385. Duplicate role link bị phát hiện (`duplicateRoleRejected: true`).
- Kiểm tra lại qua MCP: RdfTerm 1385, RdfTriple 2646, ImportSnapshot 1 (`ec3062c9…`, **VALIDATED**), ImportRun 2 (import và reimport, đều VALIDATED), SourceArtifact 1 (sha `2f7083f9…`). Quan hệ: ASSERTS/SUBJECT/PREDICATE/OBJECT mỗi loại 2646, FROM_SOURCE 1, TARGETS 2.
- Nguyên nhân các lần treo trước và cách sửa: §5c (H4, runtime pipelined > 128 dòng; nay pin slotted).

## 5c. P1b — các lần chạy ghi BỊ TREO và chẩn đoán (2026-12-09 → 12-10) — ĐÃ GIẢI QUYẾT

- Người dùng chạy `--execute-writes` lúc 22:15:58. Bằng chứng lấy từ `query.log` và `debug.log` của DBMS (`D:\Neo4jData\...\dbms-366fa8db…\logs`):
  - Rollback/constraint probe chạy qua. INIT (tx 55, 273 ms) commit; 3 batch term (tx 67/73/74, 50–300 ms) commit. debug.log 22:17:09 ghi NodesAllCardinality 10 → 1388, tức 1385 term + snapshot + source + run.
  - **Treo ở batch triple đầu tiên**: query id 132, tx 75, `TRIPLES`, bắt đầu 22:16:07.551 với `waiting: 0` và không hoàn thành.
  - Java của Neo4j ăn khoảng 1 core CPU liên tục, Python đứng yên. Giả thuyết: query plan xấu, lập khi thống kê vẫn coi DB gần như trống (cardinality 10), cộng thêm việc relationship type SUBJECT/PREDICATE/OBJECT/ASSERTS chưa tồn tại lúc lập plan. **Chưa xác minh.**
- Người dùng tắt máy luôn, không Ctrl+C và không Stop DBMS. Tx 75 chưa commit, nên sẽ bị bỏ khi Neo4j recovery lúc khởi động lại.
- **Sửa (2026-12-10):** thêm `USING INDEX x:RdfTerm(key)` cho 3 lookup trong `TRIPLES` (`neo4j_io.py`), để plan không còn phụ thuộc thống kê.
  - Thêm `tests/test_cypher_contracts.py` (2 test tĩnh).
  - Suite: **67 passed, 0 failures/errors, 35.176s, exit 0**.
  - Chưa chứng minh trên server; lần chạy lại từ DB trống sẽ là phép thử.
- **Bằng chứng trên server (2026-12-10, người dùng chạy EXPLAIN trong Desktop):** plan Cypher 25 / PIPELINED cho TRIPLES có hint dùng `MultiNodeIndexSeek` trên `UNIQUE RdfTerm(key)` cho cả s, p, o, `MergeUniqueNode` cho RdfTriple và `MergeInto` cho 4 quan hệ. Không có CartesianProduct.
- **Timeout phía server:** `TX_TIMEOUT_SECONDS = 120` (`neo4j_io.bounded` = `unit_of_work(timeout=…)`), áp cho write_terms/write_triples, các closure initialize/finish/fail của writer, snapshot_counts/revalidate và 3 `begin_transaction` của runner. Treo thì Neo4j tự hủy và rollback.
  - Suite: **69 passed, 0 failures/errors, 40.548s, exit 0**.
- **Trạng thái trước khi phục hồi** (người dùng truy vấn chỉ đọc ngày 2026-12-10, sau khi Neo4j recovery):
  - Node: ImportRun 1, ImportSnapshot 1, RdfTerm 1385, SourceArtifact 1, RdfTriple 0.
  - Snapshot `ec3062c9…`: LOADING, owner `integration-183b0723cc5a45568e92ff6c3d7f3dbf`.
  - Run cùng ID: LOADING, startedUtc 2026-12-09T15:16:05.785702Z.
  - Kết luận: khớp dự đoán. Tx 75 chưa commit nên không để lại triple nào.
- **Phục hồi đã chọn (người dùng duyệt 2026-12-10):** `MATCH (n) DETACH DELETE n` chỉ trên `vietherb-test`, giữ 5 constraint, sau đó chạy lại suite từ DB trống.
  - **Đã thực hiện** (người dùng, 2026-12-10): `count(n) = 0`. 5 constraint NODE_PROPERTY_UNIQUENESS vẫn còn nguyên (id 3/5/7/9/11, đúng label, property và ownedIndex).
- **Lần chạy ghi thứ 2 (2026-12-10 16:28:47 local): VẪN TREO ở batch triple 1, dù đã có index hint.**
  - INIT và 3 batch term (tx 110–112) OK. TRIPLES là query id 188, tx 113, bắt đầu 09:28:53.116Z.
  - debug.log 09:30:53Z: `TransactionMonitor ... timeout`, tức guard 120 s đã kích hoạt.
  - Python vẫn chưa nhận phản hồi sau ~30 s. Người dùng Ctrl+C, kết nối bị reset 09:31:23Z. Không có output JSON, không có file Tee, Event Log không ghi nhận crash.
  - ⇒ **Giả thuyết "plan cartesian do thống kê cũ" bị bác bỏ, hoặc không đủ giải thích.** Plan đã dùng index seek mà vẫn treo; ngoài ra lệnh hủy từ server không dừng query ngay.
  - Trạng thái DB sau lần chạy (chưa kiểm tra): có thể còn 1385 term và snapshot/run ở LOADING. Ctrl+C không ghi failure audit.
- **Bước chẩn đoán:** thêm `vietherb_ontology.diagnose_triples`.
  - **Mọi thử nghiệm đều rollback, không bao giờ commit.**
  - Chạy EXPLAIN batch 500 dòng cho cả 2 runtime, rồi PROFILE batch đầu production với N = 1, 2, 5, 20, 100, 500 trên runtime pipelined và slotted. Timeout 20 s mỗi lần. In một dòng JSON sau mỗi thử nghiệm.
  - Test: `tests/test_diagnose_triples.py` (6). Suite **75 passed, 73.281s, exit 0**.
- **Kết quả chẩn đoán (người dùng chạy, ~17:00 ngày 2026-12-10, file `.tmp/diag_triples.jsonl`):**
  - EXPLAIN 500 dòng:
    - pipelined: MultiNodeIndexSeek + 2 Eager ("read/set conflict"), Merge, 4 MergeInto.
    - slotted: thay MultiNodeIndexSeek bằng CartesianProduct của 3 NodeUniqueIndexSeek. Mỗi seek là unique nên không bùng nổ.
  - PROFILE pipelined: N = 1/2/5/20/100 đều OK (0.37/0.22/0.02/0.20/0.07 s). dbHits tuyến tính, ví dụ N=100: MultiNodeIndexSeek 600, mỗi MergeInto 100.
  - **N = 500 treo, không có dòng kết quả.** Timeout 20 s ghi ở debug.log 10:01:41Z, kết nối reset 10:03:08Z. Slotted không chạy được.
  - **Transaction zombie:** Java tiếp tục dùng khoảng 2 core sau đó. debug.log 09:35:53Z ghi tx của lần import 16:28 *"marked for termination for 300 seconds; it may have been leaked"*. Hai transaction không phản hồi lệnh hủy, nên cần restart DBMS.
- **Phân tích offline batch 1:** không có triple tự tham chiếu (S==O, S==P, P==O đều bằng 0 trên toàn graph). Ngưỡng vượt 50 quan hệ trong batch:

  | Node | Vượt 50 quan hệ tại dòng | Tổng trong batch |
  |---|---|---|
  | `rdfs:subClassOf` | 103 | 239 PREDICATE |
  | `rdf:type` | 104 | 244 PREDICATE |
  | `owl:Class` | 110 | 236 OBJECT |
  | `plantae_family` | 398 | — |
  | `euphorbiaceae` | 455 | — |

  - N=100 là kích thước lớn nhất mà chưa term nào vượt 50 quan hệ. Snapshot (outgoing ASSERTS) vượt 50 tại dòng 51 và N=100 vẫn OK.
  - **Giả thuyết H2 (chưa xác minh):** query treo khi một RdfTerm trở thành dense node (≥ 50 quan hệ incoming) ngay trong transaction có MergeInto đang chạy.
  - Đã tìm web nhưng không thấy bug đã biết cho 2026.10; chỉ có các issue cũ về MERGE trên dense node.
- **Thử nghiệm phân ranh giới đề xuất:** `--sizes 102 103 --runtimes pipelined --skip-explain` sau khi restart DBMS. H2 dự đoán 102 OK và 103 treo. Thêm tùy chọn `--sizes/--runtimes/--skip-explain` cùng 2 test. Suite **77 passed, 80.908s, exit 0**.
- **Kết quả phân ranh giới (2026-12-10, `.tmp/diag_boundary.jsonl`):** N=102 OK 0.418 s, **N=103 OK 0.100 s** (`rdfs:subClassOf` đã vượt 50 PREDICATE). Plan giống hệt N=100, dbHits tuyến tính (MultiNodeIndexSeek 618, mỗi MergeInto 103). Rollback sạch: MCP đếm lại vẫn 1385 RdfTerm, 0 RdfTriple. ⇒ **H2 bị bác bỏ ở dạng đơn giản**: chỉ vượt ngưỡng dense 50 trong transaction thì không gây treo. Điểm treo nằm trong khoảng (103, 500].
- **Chia đôi (2026-12-10 18:17 local):** `--sizes 150 … 500`. **N=150 treo ngay lần đầu**: query id 249, tx 77, bắt đầu 11:17:25Z. TransactionMonitor báo timeout ở 11:17:46Z (20 s) nhưng query vẫn chạy tiếp cho tới khi người dùng Stop DBMS (11:19:33Z). Query kết thúc ở 11:19:43Z với `FileIsNotMappedException: File has been unmapped ... vietherb-test\block.x1.db`. Cả query chỉ có 770 page hits, 0 page faults ⇒ phù hợp với một vòng lặp CPU không kiểm tra cờ terminate, khó là I/O hay chờ lock (single writer). Đây là diễn giải, chưa có thread dump để kiểm. (Lần chạy 18:14 trước đó lỗi `IntegrityError` do thiếu `NEO4J_PASSWORD` trong env; `error_info` nay in kèm message của IntegrityError, test mới, suite **78 passed, 52.945s**.)
- **Phát hiện mới:** `SHOW DATABASES` cho thấy cả `neo4j` và `vietherb-test` đều có store `block-block-1.1` (block format, mặc định của Enterprise). Ngưỡng dense 50 là khái niệm của record format nên H2 không áp dụng. Block format lưu quan hệ inline trong block nhỏ (`x1`) rồi chuyển sang block lớn hơn khi node phình ra.
- **Giả thuyết H3 (chưa xác minh):** treo do một lỗi của block format khi node chuyển block/overflow trong một transaction ghi nhiều quan hệ vào cùng term (subClassOf, rdf:type, owl:Class). Web search không thấy issue công khai cho 2026.10.
- **Thử nghiệm A/B đề xuất:** tạo lại `vietherb-test` với `storeFormat:'aligned'` (record format), giữ nguyên 5 constraint, rồi chạy `--sizes 150 200 500`. Nếu không treo ⇒ H3 được xác nhận; chọn aligned làm môi trường chuẩn của dự án và ghi lại phiên bản. Cần người dùng duyệt vì phải DROP database (hiện chỉ chứa dữ liệu import dở: 1385 term + snapshot orphan).
- **Đã thực hiện A/B (người dùng duyệt):** DROP và CREATE `vietherb-test` với `storeFormat:'aligned'` → store `record-aligned-1.1`, databaseID mới `889AB7B5…D4E`, 5 constraint và 5 RANGE index ONLINE, 0 node. Snapshot orphan đã mất cùng database. Lưu ý: DROP database cũng xóa các GRANT của role `kgv_read`. Người dùng đã grant lại ACCESS, MATCH {*}, SHOW CONSTRAINT, SHOW INDEX trên `vietherb-test`.
- **Kết quả A/B (`.tmp/diag_aligned.jsonl`, 11:25Z):** N=100 OK 0.434 s; **N=150 treo**. TransactionMonitor báo timeout 11:26:08Z nhưng query không dừng; Ctrl+C 11:30:20Z. ⇒ **H3 bị bác bỏ**: hiện tượng không phụ thuộc store format.
- **Giả thuyết H4 (chưa xác minh):** mỗi dòng triple chỉ có 4 hash hex, nên khó có một dòng dữ liệu "độc". Ranh giới 103 < N ≤ 150 chứa 128, có thể trùng kích thước lô nội bộ của runtime pipelined (con số này chưa kiểm chứng cho bản 2026.10). Khi qua 128 dòng, Eager phải gom dữ liệu từ nhiều lô cùng với MERGE. Thử nghiệm: slotted `--sizes 150 500` (dự đoán OK), rồi pipelined `--sizes 128 129` (dự đoán 128 OK, 129 treo).
- **Dự đoán của H4 đúng ở cả 4 lần thử, mỗi kích thước chạy 1 lần (11:34–11:37Z, `.tmp/diag_slotted.jsonl` và `.tmp/diag_morsel.jsonl`):** slotted N=150 OK 1.011 s, N=500 OK 0.272 s, ProduceResults và Merge đúng N dòng. Pipelined N=128 OK 0.417 s; **N=129 treo**: timeout 11:35:11Z không có tác dụng, Ctrl+C 11:37:11Z. Sau đó MCP đếm 0 node, tức mọi thử nghiệm đều đã rollback sạch.
  - Đã quan sát: pipelined treo ở N = 129, 150 (cả store block lẫn aligned) và 500; chạy được ở mọi N đã thử từ 1 đến 128. Slotted chạy được ở 150 và 500, và cách sửa bằng slotted đã qua integration suite (§5d).
  - Chưa kiểm: cơ chế (128 có đúng là kích thước lô nội bộ của bản 2026.10 không, và vì sao Eager + MERGE quay vòng). Ranh giới 128/129 mới đo một lần. Bản trước của dòng này ghi "H4 được xác nhận" là quá mức (audit 2026-12-14).
- **Sửa:** `neo4j_io.TRIPLES = 'CYPHER runtime=slotted\n' + TRIPLES_BODY`. `diagnose_triples` dùng `TRIPLES_BODY` để tự gắn prefix runtime. TERMS không đổi vì không có Eager và chưa từng treo. Không hạ `max_rows`: 128 là chi tiết nội bộ, và `max_rows` nằm trong identity. Thêm 2 contract test. Suite **80 passed, 57.740s**.
- **Ghi chú môi trường:** `vietherb-test` hiện dùng store aligned. Format không phải nguyên nhân, nên giữ aligned hay quay về block đều được. Lỗi pipelined (vòng lặp bỏ qua timeout ở >128 dòng với Eager + MERGE) có thể báo cho Neo4j sau, kèm bộ tái hiện từ `diagnose_triples`.
- *Ba mục dưới đây được ghi trước khi chạy §5d và nay đã lỗi thời; giữ lại làm lịch sử. Trạng thái thật xem §5d.*
- **Bước tiếp:** người dùng restart DBMS (transaction N=129 còn treo), rồi chạy integration suite `--execute-writes` trên DB sạch.
- **Trạng thái DB dự kiến:** snapshot `ec3062c9…` ở trạng thái **LOADING (orphan)**, 1 ImportRun LOADING, 1385 RdfTerm, 0 RdfTriple. Ctrl+C là KeyboardInterrupt nên không ghi failure audit. Cần đếm lại để xác nhận.
- **Việc tiếp theo:**
  1. Kiểm tra DB chỉ đọc: số node theo label, trạng thái snapshot/run.
  2. `EXPLAIN` / `PROFILE` query TRIPLES với 1 batch nhỏ, chạy trong transaction rồi rollback.
  3. Sửa query (ví dụ tách MERGE quan hệ, ép dùng index, hoặc lập plan lại sau khi có thống kê) và thêm test.
  4. Quy trình phục hồi snapshot orphan **cần người dùng duyệt** (thiết kế không tự dọn; rerun sẽ bị chặn bởi "Orphan LOADING snapshot requires explicit recovery review").

## 5b. P1b — read-only preflight trên server thật (2026-12-09)

- Người dùng tự chạy `integration_runner --database vietherb-test --read-only` trong PowerShell của mình, credential truyền qua biến môi trường. Agent xem lại toàn bộ output JSON.
  - Lần chạy đầu bị `AuthError` (sai mật khẩu).
  - Lần thứ hai **thành công**: mọi gate trong `inspect_target` đều pass, và các gate này raise lỗi nếu có bất kỳ sai lệch nào.
- **Kết quả đo được:**
  - Server: Neo4j Kernel **2026.10.2 enterprise**, Cypher 5/25.
  - `vietherb-test`: databaseID `5203C910…871B3A`, standard, online, writable.
  - 5 constraint `NODE_PROPERTY_UNIQUENESS`, đúng tên, label và property: `rdf_term_key`, `rdf_triple_key`, `rdf_source_hash`, `rdf_snapshot_key`, `rdf_run_id`.
  - 5 backing RANGE index ONLINE 100%; ngoài ra có 2 index LOOKUP mặc định.
  - Offline validation trong cùng lần chạy: pass, 2646/2646 triple, fingerprint `4b9cb2aa…`.
- Thông tin bổ sung từ người dùng (ảnh Neo4j Browser): `vietherb-test` có Nodes 0, Relationships 0.
- Không có thao tác ghi nào. **Bước tiếp theo:** `--execute-writes` (integration suite), cần người dùng duyệt.

## 5a. P1a — snapshot identity không phụ thuộc vị trí file (2026-12-09)

- **Lỗi:** `effectiveBaseIRI = path.as_uri()` nằm trong `snapshotKey`, trái với thiết kế. Cùng SHA nhưng ra key `e8dda94c…` khi file ở `D:\vietherb_rag` và `0fab8340…` khi ở `D:\KGVHerb`.
- **Sửa** trong `pipeline.py`, `import_plan.py`, `inventory.py`:
  - Base mặc định là `urn:vietherb:source:sha256:<sha>`; vẫn có thể truyền `base=` tường minh.
  - Từ chối IRI không có scheme và IRI bị đúc dưới base tổng hợp.
  - Lý do của kiểm tra thứ hai: thực nghiệm cho thấy RDFLib không resolve `#frag` hay `relative-thing` dựa trên base `urn:`.
- **Test:** thêm `tests/test_snapshot_identity.py` (11 test).
  - Cùng bytes đặt ở 2 thư mục (trong đó có đường dẫn tiếng Việt kèm dấu cách) cho cùng key.
  - Nội dung VHO không đổi khi đổi base.
  - IRI tương đối bị từ chối, nhưng được chấp nhận khi có base tường minh.
  - Base tường minh là một phần của identity; base bị sửa (tamper) bị verify_plan từ chối.
- **Kết quả:** **65 passed, 0 failures/errors, 32.789s, exit 0.**
- **Dry-run từ `src/` và từ một bản copy ở `.tmp/moved/`:** cùng key **`ec3062c90d6aca47d935325eb93283d591b8e121236474ba886800ff7cbcb96b`**. Fingerprint `4b9cb2aa…` trùng với giá trị Phase 2B, xác nhận nội dung graph không đổi. Pass, 2646 triple, missing/extra/mismatch 0/0/0.
- Key cũ (`e8dda94c…`, `0fab8340…`) chưa từng được ghi vào Neo4j, nên không cần migration.

## 5. Phiên 2026-12-09 (P0 + dọn tài liệu)

- Sửa đường dẫn ontology. Commit 38613bb đã chuyển `VHO.owl` vào `src/` nhưng không sửa đường dẫn: test và runner vẫn tìm ở thư mục gốc, nên trước khi sửa chỉ chạy được 25 test, có 6 lỗi, và 29 test bị bỏ qua.
- Thêm `.gitignore`. Gỡ 3 file `.pyc` khỏi index.
- Cập nhật đường dẫn trong AGENTS.md và PROJECT_CONTEXT.md.
- Gộp IMPORT_DESIGN, PHASE2_PREFLIGHT và PHASE2B_IMPLEMENTATION thành KG_LAYER1_IMPORTER.md.
- Xóa (theo đồng ý của người dùng; vẫn khôi phục được từ git): `Handoff_note.txt` (nội dung đúng đã gộp vào đây), `docs/ontology_inventory.json` (bản trùng y hệt bản trong phase2b_offline), `docs/phase1_offline/` (đã được phase2b thay thế).
- Không kết nối Neo4j. Chưa commit, chưa push.

## 6. Chạy lại (PowerShell, `D:\KGVHerb`)

```powershell
$env:PYTHONPATH='src'; $env:TEMP='D:\KGVHerb\.tmp'; $env:TMP='D:\KGVHerb\.tmp'
.\venv\Scripts\python.exe -B -m unittest discover -s tests -v
.\venv\Scripts\python.exe -B -m vietherb_ontology.dry_run src/VHO.owl --output .tmp/dryrun
```
