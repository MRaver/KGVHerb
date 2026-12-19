# KGVHerb — Handoff

Cập nhật: **2026-12-20**. Lịch sử các phiên trước nằm trong git history. Lộ trình xem ở [RESEARCH_ROADMAP.md](RESEARCH_ROADMAP.md).

## 1. Trạng thái hiện tại

**Phase:** P0, P1a và **P1b đã xong** (2026-12-10). Tầng 1 (VHO) đã nằm trong `vietherb-test` và qua validation trên server thật. **P2 đang làm:** P2a (thu thập LOTUS frozen 260413 có checksum), P2b (profile) và P2c (snapshot tên Việt từ Wikidata, 2026-12-14) đã xong. Chỉ 6,1% organism thực vật của LOTUS có tên Việt ứng viên, và Wikidata không có tên Việt cho *Euphorbia hirta* (VHO thì có nhãn "cỏ sữa lá lớn") ⇒ P2c-2 (người dùng chốt 2026-12-14 làm cả hai): (1) người dùng tự tải metadata ScienceDB (có thể cần đăng nhập: suy ra từ mã của trang, chưa kiểm); (2) người dùng ghi tên Việt từ sách vào bảng ghi mù `data/annotation/book-names-sheet-v2.csv` (v2 thay v1 từ 2026-12-20, §5g) theo [hướng dẫn](annotation/BOOK_NAMES_GUIDE.md). Sau đó là P2d. Đã làm trước những phần không cần dữ liệu ghi sách: snapshot GBIF và mapping VHO cho 300 loài của bảng v2 (285 loài phân giải được, 15 loài cần review); schema tầng 2 cùng builder offline ([KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md)). Writer Neo4j cho tầng 2 đã viết và test offline, chưa chạy trên server thật (§5h). Chi tiết và số liệu ở [KG_LAYER2_PILOT.md](KG_LAYER2_PILOT.md). Song song: track L (literature review, người dùng tự đọc). Danh sách đọc L1 gồm 50 paper đã kiểm chứng identifier, ở [docs/literature/](literature/README.md).

**Audit 2026-12-14:** đã kiểm lại mọi kết luận từ đầu dự án bằng script độc lập. Kết quả: 22 đúng, 17 vội, 8 sai hoặc lỗi thời, 2 chưa kiểm được. Tài liệu đã sửa. Tình trạng các đề xuất:
- Đề xuất 1–3 (sửa code khớp tên với VHO) đã làm ngày 2026-12-20 (§5f).
- Đề xuất 5 (pool B) đã chốt ngày 2026-12-19: giữ nguyên thứ tự.
- Còn lại đề xuất 4, 6, 7.
- Pool B thiếu Asteraceae và Fabaceae: người dùng chốt ngày 2026-12-20, đã sinh lại thành bảng v2 (§5g).

Xem [AUDIT_2026-12-14.md](AUDIT_2026-12-14.md) và §5e.

| Hạng mục | Trạng thái |
|---|---|
| Parser/codec RDF-faithful, ImportPlan, guarded writer, runner | Implemented, kiểm chứng offline và trên Neo4j thật |
| Test offline | **171 passed, 81.588s** (2026-12-20, sau khi có writer tầng 2, §5h) |
| Dry-run offline | Pass: 2646 triple, 6 root, 1288 IRI term, 97 literal term, missing/extra/mismatch 0/0/0 |
| Import Neo4j thật | **Pass** (§5d): import, 5 rollback probe, round-trip strict, idempotency, duplicate-role rejection, validation sau rollback |
| Layer 2 (dữ liệu làm giàu) | Đang làm (P2): snapshot LOTUS, Wikidata và GBIF; mapping VHO ở bậc loài, chi, họ; schema, builder và writer (test offline, chưa chạy trên server thật). Xem [KG_LAYER2_PILOT.md](KG_LAYER2_PILOT.md) |
| Benchmark, GraphRAG | Chưa bắt đầu |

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
- Thông tin Neo4j do người dùng báo, agent chưa tự đo: Desktop 2.3.1, server Enterprise 2026.10.2, DBMS `VietherbDB`, Bolt `bolt://127.0.0.1:7687`, data `D:\Neo4jData` (`NEO4J_DESKTOP_DATA_PATH`). Các database `neo4j`, `system`, `vietherb-test` ONLINE. `vietherb-test` được tạo lại với store `record-aligned-1.1` ngày 2026-12-10 (§5c), có 5 unique constraint và hiện chứa tầng 1 đã VALIDATED (§5d).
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
2. Chưa có nguồn công dụng tiếng Việt vừa có quyền sử dụng vừa có provenance (HERBAL_DATA_FEASIBILITY).
3. ~~snapshotKey phụ thuộc đường dẫn~~ → **đã sửa ở P1a**, xem §5.

## 5h. Writer Neo4j cho tầng 2 (2026-12-20)

- Thêm `vietherb_layer2/writer.py`, `vietherb_layer2/integration_runner.py`, `tools/layer2_constraints.cypher`, `tests/test_layer2_writer.py`. Thiết kế và lệnh ở [KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md) §6.
- **Chưa ghi gì vào Neo4j.** Server đang tắt lúc viết, nên Cypher mới chỉ được test bằng driver giả.
- Đổi trong code cũ:
  - Key evidence sang `l2-evidence-v2` (phủ toàn bộ nội dung). Fingerprint plan v2 thành `7e2b51cf5e5ba737…`, số đếm không đổi.
  - `Builder.build` từ chối entity hoặc nguồn không có evidence nào dẫn tới. Adapter GBIF vì thế bỏ qua loài không có claim nào, vẫn đếm vào `needsReview`.
  - `inspect_target` và `rollback_probes` nhận thêm tham số `required`; mặc định vẫn là tầng 1.
- Plan v1 và v2 dùng chung 32.256 entity, 38.413 assertion và 60.817 evidence, không có xung đột payload. Hai snapshot có thể cùng nằm trong một database.
- **Bước tiếp (người dùng):** bật `VietherbDB`, chạy script constraint trên `vietherb-test`, chạy `--read-only`, rồi chạy `--execute-writes`.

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
- Việc có thể làm sau (chưa làm): đối chiếu 287 chi VHO với tên accepted trong GBIF, để biết trong 220 chi không khớp có bao nhiêu chi mang tên cũ như *Anabaena* → *Romanoa*.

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
