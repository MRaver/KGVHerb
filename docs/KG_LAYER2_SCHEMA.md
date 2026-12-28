# KG Layer 2 — schema assertion-level provenance (P2e) — v1 draft

Cập nhật 2026-12-29. Builder (§5) và writer Neo4j (§6) đã chạy trên server thật: plan của 300 loài nằm trong `vietherb-test`, trạng thái `VALIDATED`. Phần mở rộng (tên chất, nhóm chất) là một snapshot thứ hai, cũng `VALIDATED` (§5b). Tài liệu này không chứa số liệu thực nghiệm.

## 1. Nguyên tắc

1. **Tách khỏi tầng 1.** Tầng 2 không sửa, không xóa và không thêm property vào các node `RdfTerm`/`RdfTriple` của VHO. Nối với VHO bằng assertion `MAPPED_TO`; assertion này trỏ tới IRI và term key của tầng 1.
2. **Một sự kiện (claim) là một `Assertion`, độc lập với nguồn.** Mỗi nguồn ủng hộ claim đó là một `Evidence` riêng. Nhờ vậy:
   - đếm được claim nào có nhiều nguồn độc lập xác nhận;
   - thấy được chỗ các nguồn mâu thuẫn nhau;
   - mỗi câu trả lời trích dẫn được tới đúng record nguồn.
3. **Không merge ngầm.** Bản ghi taxon của từng nguồn (LOTUS QID, ScienceDB speciesKey, mục trong sách) là entity riêng. Taxon chuẩn chỉ được nối với chúng qua assertion có `method` và `confidence`.
4. **Content-addressed và bất biến** như tầng 1. Key là SHA-256 của JSON canonical có tag phiên bản. Gặp key trùng mà payload khác thì fail, không ghi đè.
5. **Trạng thái chứng cứ phải ghi rõ, không suy rộng ra.** Ví dụ: hợp chất có trong một loài không có nghĩa loài đó có tác dụng chữa bệnh. Tên ứng viên lấy bằng heuristic không phải tên đã xác minh.

Nguyên tắc 2 giống mô hình statement–reference của Wikidata và ý tưởng tách assertion/provenance của nanopublication (sẽ kiểm chứng trích dẫn trong track L trước khi viết vào bài).

## 2. Mô hình

```text
(:L2Snapshot {key, state}) -[:INCLUDES]-> (:Evidence)
(:Evidence {key, evidenceType, status, method, confidence, locator})
    -[:EVIDENCE_FOR]-> (:Assertion {key, type, predicate, qualifiers})
    -[:FROM_SOURCE]->  (:L2Source {key, artifact, version, license, manifestSha256})
    -[:CITES]->        (:Reference)                      # khi nguồn tự trích dẫn tài liệu
(:Assertion) -[:SUBJECT]-> (entity)   (:Assertion) -[:OBJECT]-> (entity)
entity ∈ Taxon | Compound | Reference | VernacularName | ExternalId | VhoClass
         | CompoundName | ChemicalClass                  # chỉ có trong plan mở rộng
```

| Assertion `type` | Subject → Object | Nguồn pilot | Qualifier |
|---|---|---|---|
| `FOUND_IN` | Compound (InChIKey) → Taxon | LOTUS frozen 260413 | — (reference là `CITES` của Evidence) |
| `HAS_VERNACULAR_NAME` | Taxon → VernacularName (`text`, `lang`) | Wikidata snapshot, sách, ScienceDB | — |
| `HAS_IDENTIFIER` | Taxon → ExternalId (`scheme`, `value`) | LOTUS metadata, GBIF | — |
| `MAPPED_TO` | Taxon → VhoClass (IRI của tầng 1) | Bước mapping P2d | `matchRank` (genus/family/species) |
| `SAME_TAXON_AS` | Taxon → Taxon | GBIF backbone (synonym → accepted) | `backboneVersion` |
| `HAS_COMPOUND_NAME` (mở rộng) | Compound → CompoundName (`text`) | LOTUS metadata | — |
| `HAS_CHEMICAL_CLASS` (mở rộng) | Compound → ChemicalClass (`level`, `name`) | NPClassifier, do LOTUS phân phối | — |
| `CLASS_MAPPED_TO` (mở rộng) | ChemicalClass → VhoClass | So tên nhóm với VHO | — |

**Key của entity:** `["l2-entity-v1", kind, id]`. Trong đó:
- `Taxon` có id `"<scheme>:<value>"`, ví dụ `wikidata:Q36177`, `gbif:3068937` hoặc `book:dtl2004/Q155867` (mục trong sách, xem bên dưới);
- `Compound` có id là InChIKey đầy đủ;
- `Reference` có id là QID trên Wikidata;
- `VernacularName` có id `"<lang>:<text NFC>"`, giữ nguyên hoa thường và dấu. Khi so khớp thì dùng khóa chuẩn hóa riêng;
- `CompoundName` có id là chính tên đó (NFC). Hai chất trùng tên thì dùng chung một node;
- `ChemicalClass` có id `npclassifier:<level>:<name>`, với `level` là `pathway`, `superclass` hoặc `class`.

**Mục trong sách** (theo nguyên tắc 3) là một `Taxon` riêng, id `book:<bookId>/<QID>`:
- `SAME_TAXON_AS` nối mục đó với taxon của LOTUS. Evidence là phán đoán của người ghi: tìm thấy mục bằng tên khoa học. Locator giữ số trang, tên đã tra (`lookedUpName`) và ghi chú của người ghi (`annotatorNote`).
- `HAS_VERNACULAR_NAME` gắn vào mục trong sách, không gắn thẳng vào taxon của LOTUS. Muốn đếm tên được cả sách và Wikidata xác nhận thì đi qua `SAME_TAXON_AS`.
- Bảng ghi không có cột "tên khoa học in trong sách", nên mục này không mang `scientificName`.
- Mỗi cuốn sách là một `L2Source`, artifact `book:<bookId>`, cùng ghim vào SHA-256 của manifest đã khóa.

**Key của assertion:** `["l2-assertion-v1", type, subjectKey, predicate, objectKey, qualifiers]`. Key này **không chứa nguồn**.

**Key của evidence:** `["l2-evidence-v2", {assertionKey, sourceKey, locator, evidenceType, status, method, confidence, citesKey}]`.
- Key chứa toàn bộ nội dung (v1 chỉ có ba trường đầu). Nhờ vậy, khi đổi `method` hoặc `status`, snapshot mới tạo evidence mới, không xung đột với snapshot cũ.
- Trong một plan, một record nguồn chỉ được nói một điều về mỗi assertion. Vi phạm thì build fail.
- `locator` là JSON chỉ ra đúng chỗ trong nguồn: số dòng, QID và kind, hoặc số trang. Dựa vào locator, người đọc tự mở lại nguồn để kiểm tra.

## 3. Từ vựng có kiểm soát

`evidenceType` (nguồn thuộc loại gì):

| Giá trị | Ý nghĩa |
|---|---|
| `database-aggregation` | CSDL tổng hợp từ tài liệu, ví dụ LOTUS |
| `knowledge-base` | Cơ sở tri thức cộng đồng, ví dụ Wikidata |
| `curated-dataset` | Bộ dữ liệu có công bố, ví dụ ScienceDB |
| `reference-book` | Sách tham khảo, do người ghi đọc trực tiếp |
| `taxonomic-backbone` | GBIF |
| `derived-mapping` | Do pipeline của mình tạo, kèm `method` |
| `model-prediction` | Do một mô hình đoán, ví dụ nhóm chất của NPClassifier. Không phải điều bài báo nói |

`status` (mình đã kiểm tra đến mức nào):

| Giá trị | Ý nghĩa |
|---|---|
| `source-asserted` | Nguồn khẳng định; mình chưa kiểm |
| `source-validated` | Nguồn tự đánh dấu đã kiểm, ví dụ `manual_validation = Y` của LOTUS |
| `heuristic-candidate` | Phân loại tự động của mình, ví dụ `vietnameseCandidate` |
| `annotator-attested` | Người ghi đã đọc thấy trong nguồn |
| `reviewed-accepted` / `reviewed-rejected` | Đã review |

**Không có giá trị nào mang nghĩa "hiệu quả lâm sàng".** Tầng 2 của pilot không chứa claim về công dụng.

## 4. Snapshot và gate

- `L2Snapshot.key` = hash của `["l2-snapshot-v1", mappingVersion, fingerprint của plan]`. Fingerprint phủ mọi record, kể cả `manifestSha256` của từng nguồn.
- Thứ tự gate giống tầng 1: build plan offline → validate (từ vựng, ràng buộc tham chiếu, xung đột key) → ghi → export và so sánh strict → `VALIDATED`.
- Writer chỉ ghi vào `vietherb-test`.
- Constraint của tầng 2 (11 unique constraint) là DDL, nên **người dùng tự tạo** bằng [layer2_constraints.cypher](../tools/layer2_constraints.cypher). Plan mở rộng cần thêm 2 constraint ở [layer2_constraints_extended.cypher](../tools/layer2_constraints_extended.cypher).
- Projection cho GraphRAG (ví dụ cạnh `(:Compound)-[:FOUND_IN]->(:Taxon)` mang `assertionKey`) chỉ được sinh sau validation và luôn có thể tạo lại.

## 5. Đã implement (offline) và chạy thử

- `vietherb_layer2.model`: `Builder` và `Plan`. Gồm key, từ vựng có kiểm soát, ràng buộc kiểu của subject/object, phát hiện xung đột payload và fingerprint không phụ thuộc thứ tự.
- `vietherb_layer2.adapters`: `lotus_occurrences`, `wikidata_names` (chỉ lấy `vietnameseCandidate`), `gbif_taxa` (chỉ lấy loài đã phân giải `agree`/`matchOnly`), `book_names` (bảng ghi sách đã khóa), `source_from_manifest`.
- `python -m vietherb_layer2.build`: kiểm tra lại các manifest đầu vào rồi build plan. Chỉ ghi file tóm tắt vào `.tmp/`; không ghi vào Neo4j.
- `--book-snapshot book-names-YYYYMMDD` (cả ở `build` lẫn `integration_runner`): lấy pilot từ bảng ghi sách đã khóa thay vì cả 300 loài, và thêm tên từ sách. Đã chạy thử đến hết bước build bằng bảng ghi **giả** trong thư mục tạm (2026-12-28); chưa có dữ liệu thật.

**Chạy thử 2026-12-14** trên 300 loài của bảng ghi sách. Đây **chưa phải pilot**: pilot chọn sau khi ghi xong sách, khoảng 80 loài.
- Không record nào vi phạm ràng buộc.
- 579 entity `Taxon` (300 taxon LOTUS và 279 taxon GBIF), 24.539 hợp chất, 10.614 tài liệu.
- Assertion:

  | Loại | Số lượng |
  |---|---|
  | `FOUND_IN` | 42.872 |
  | `HAS_VERNACULAR_NAME` | 247 |
  | `HAS_IDENTIFIER` | 297 |
  | `SAME_TAXON_AS` | 284 |
  | `MAPPED_TO` | 282 |

- Evidence theo trạng thái: `source-asserted` 69.627, `source-validated` 22, `heuristic-candidate` 596.

**Chạy lại 2026-12-20**, sau khi sửa mapping VHO (thêm bậc loài qua `rdfs:label` và guard nhất quán họ; xem KG_LAYER2_PILOT, mục GBIF). Kết quả:
- `MAPPED_TO` vẫn là 282 assertion, chia thành 1 bậc loài, 143 bậc chi và 138 bậc họ (trước đó 144 bậc chi và 138 bậc họ).
- Entity `VhoClass` tăng từ 73 lên 74, vì có thêm `euphorbia_hira`. Tổng số entity tăng từ 36.349 lên 36.350.
- Các số đếm khác giữ nguyên.
- Locator của evidence `derived-mapping` có thêm trường `gbifSpecies`.
- Fingerprint đổi từ `0e4e7f12…` sang `10a53f96b97dd164…`, vì method của 143 mapping bậc chi giờ ghi thêm phần kiểm tra họ.

**Chạy cho bảng v2 (2026-12-20)**, snapshot `gbif-pilot-20261220`. Đây là plan hiện tại, vẫn chưa phải pilot:

| | v1 | v2 |
|---|---|---|
| Entity | 36.350 | 38.554 |
| `Taxon` / `Compound` / `Reference` | 579 / 24.539 / 10.614 | 579 / 25.840 / 11.530 |
| `VernacularName` / `ExternalId` / `VhoClass` | 247 / 297 / 74 | 238 / 296 / 71 |
| `FOUND_IN` | 42.872 | 46.163 |
| `HAS_VERNACULAR_NAME` / `HAS_IDENTIFIER` | 247 / 297 | 238 / 296 |
| `SAME_TAXON_AS` / `MAPPED_TO` | 284 / 282 | 285 / 285 |
| Evidence | 70.245 | 76.292 |
| `source-asserted` / `source-validated` / `heuristic-candidate` | 69.627 / 22 / 596 | 75.681 / 18 / 593 |

- Fingerprint v2: `7e2b51cf5e5ba737…`; v1: `6db9d86cf32aba58…`. Trước khi đổi key evidence sang `l2-evidence-v2` (cùng ngày), hai giá trị này là `2af694cdcc54786a…` và `10a53f96b97dd164…`. Các số đếm trong bảng không đổi.
- Lệnh build mặc định dùng v2. Muốn build lại v1 thì thêm `--sheet data/annotation/book-names-sheet-v1.csv --gbif-snapshot gbif-pilot-20261214`.

## 5b. Plan mở rộng (đã import 2026-12-29)

Thêm cờ `--extended` thì plan có thêm tên chất, nhóm chất và đủ mọi mã GBIF. Benchmark cần phần này để hỏi theo tên chất và theo nhóm chất.

| | Plan mặc định | Plan mở rộng |
|---|---|---|
| Entity | 38.554 | 64.032 |
| `CompoundName` / `ChemicalClass` / `VhoClass` | 0 / 0 / 71 | 24.962 / 486 / 98 |
| `HAS_COMPOUND_NAME` | 0 | 24.962 |
| `HAS_CHEMICAL_CLASS` / `CLASS_MAPPED_TO` | 0 / 0 | 77.389 / 36 |
| `HAS_IDENTIFIER` | 296 | 299 |
| Assertion / Evidence | 47.267 / 76.292 | 149.657 / 178.682 |
| Fingerprint | `7e2b51cf5e5ba737…` | `f142415b65fe516c…` |

- **Không ảnh hưởng plan đang có.** Không có cờ thì plan giữ nguyên fingerprint và số đếm của snapshot đã import.
- **Nhóm chất là kết quả của mô hình.** NPClassifier là mạng nơ-ron đoán nhóm từ cấu trúc, nên evidence mang loại `model-prediction`. 2.677 trong 23.535 chất có nhóm (11,4%) mang từ hai nhãn trở lên ở mức `class`, có nhãn rõ ràng lạ: D-glucose được xếp vào cả *Monosaccharides* lẫn *Flavones*. LOTUS chép đúng: hỏi thẳng dịch vụ NPClassifier 61 chất thì cả 61 trùng khớp. Plan giữ mọi nhãn; câu hỏi benchmark chỉ dùng nhãn duy nhất ở mức của nó.
- **Nối với VHO theo tên.** Nhánh `phytochemical_classification` của VHO có 93 nhóm và không nhóm nào có định nghĩa, nên chỉ so được tên. 27 nhóm khớp, phủ 19.581 trong 25.840 chất (75,8%). Trạng thái là `heuristic-candidate`.
- **Hai phân loại không trùng nhau.** VHO đặt isoflavonoid dưới flavonoid, NPClassifier thì không. Câu hỏi theo nhóm phải nói rõ theo phân loại nào.
- **Thiếu ở nguồn:** 864 chất không có tên và 14 chất không có dòng metadata nào.
- **Đã kiểm** bằng cách đọc riêng file gốc của LOTUS: 77.389/77.389 cặp chất–nhóm khớp, tên khớp, mã GBIF khớp.

**Đã import vào `vietherb-test`** (2026-12-29, 02:39–02:44, người dùng cho phép): thêm 2 constraint ở §4 rồi chạy `integration_runner` với `--extended --execute-writes`.
- Snapshot `2ef2a06125384a02…`, 945 lô. Entity, nguồn, assertion, evidence đều khớp plan: thiếu, thừa, sai khác 0/0/0. Lần import thứ hai không tạo thêm gì, số node và quan hệ của tầng 1 giữ nguyên. Hai lượt chạy đều `VALIDATED`.
- Snapshot cũ `2ed6f3d9…` vẫn còn và vẫn `VALIDATED`. Hai snapshot dùng chung node, nên **mọi truy vấn phải lọc theo khóa của snapshot**; đếm node mà không lọc sẽ ra số của plan mở rộng.
- Đối chiếu câu hỏi: 40 câu mẫu cho mỗi loại G1a, G1b, G1c, G2, G3, G4, G5, G6, database trả lời giống phép tính từ plan ở cả 320 câu ([kết quả](../data/profiles/graph-questions-check-20261229.json)). 160 câu nhóm G của benchmark cũng khớp cả 160.

## 6. Writer Neo4j

Code: `vietherb_layer2.writer` và `vietherb_layer2.integration_runner`. Quy tắc an toàn giống tầng 1 ([KG_LAYER1_IMPORTER.md](KG_LAYER1_IMPORTER.md)): chỉ `vietherb-test`, mặc định tắt ghi, một writer tại một thời điểm, không DDL, không xóa, không tự phục hồi.

**Cách lưu:**
- `qualifiers` và `locator` lưu thành chuỗi JSON canonical (`qualifiersJson`, `locatorJson`), vì property của Neo4j không chứa được map.
- `confidence` và `citesKey` vắng mặt khi không có giá trị.
- `(:L2Run {id})-[:TARGETS]->(:L2Snapshot)` ghi lại môi trường, git HEAD, hash của code và kết quả validation.

**Trình tự:**
1. Dựng lại plan từ từng record và so fingerprint. Plan bị sửa thì dừng trước khi mở kết nối.
2. Kiểm tra database và 11 constraint.
3. Kiểm tra mọi `VhoClass` đều là `RdfTerm` có cùng IRI trong snapshot tầng 1 đã `VALIDATED`.
4. Ghi theo lô, tối đa 500 dòng mỗi transaction, và so payload trả về. Plan v2 có 483 lô.
5. Đọc lại toàn bộ snapshot, so nhãn, property và số lượng từng quan hệ. Khớp hết mới đặt `VALIDATED`.

Người đọc chỉ được dùng snapshot `VALIDATED`. Nếu tiến trình bị ngắt, snapshot ở lại `LOADING` và chạy tiếp được bằng đúng `--run-id` cũ. Nếu ghi hoặc validate lỗi, snapshot thành `FAILED` và phải xem lại thủ công.

**`--execute-writes` chạy thêm các kiểm tra sau:**
- rollback probe cho 11 constraint;
- smoke test: ghi và đọc lại khoảng 1.000 evidence, đủ 5 loại assertion, trong một transaction luôn rollback;
- import lần hai để kiểm tra idempotency;
- tạo một quan hệ trùng trong transaction rollback để chắc validator bắt được;
- so số node và quan hệ của tầng 1 trước và sau.

**Kết quả chạy thật (2026-12-28, 04:27–04:29, khoảng 2 phút):** mọi bước ở trên đều đạt.
- 11 constraint đã tạo. Người dùng cho phép Claude làm thay việc này và lần import này; các lần ghi sau vẫn phải hỏi lại.
- Snapshot `2ed6f3d9a5efca1a…`, plan `7e2b51cf5e5ba737…`: 38.554 entity, 3 nguồn, 47.267 assertion, 76.292 evidence. Thiếu, thừa, sai khác: 0/0/0.
- Lần import thứ hai không tạo thêm gì. Số node và quan hệ của tầng 1 giữ nguyên. Không xóa gì.
- Hai lượt chạy `l2-edac8b28…` và `l2-again-7cac5101…` đều `VALIDATED`.
- Kiểm tra độc lập với file gốc: [KG_LAYER2_PILOT.md](KG_LAYER2_PILOT.md), mục "Kiểm tra database với file gốc".

Test tự động vẫn dùng driver giả, không chạy Cypher. Khi sửa Cypher phải chạy lại `--execute-writes` trên server thật.

**Lệnh** (PowerShell; credential lấy từ biến môi trường như tầng 1):

```powershell
$env:PYTHONPATH='src'
.\venv\Scripts\python.exe -B -m vietherb_layer2.integration_runner --database vietherb-test               # offline
.\venv\Scripts\python.exe -B -m vietherb_layer2.integration_runner --database vietherb-test --read-only   # chỉ đọc
.\venv\Scripts\python.exe -B -m vietherb_layer2.integration_runner --database vietherb-test `
    --execute-writes --confirm-database vietherb-test --exclusive-writer                                  # ghi
```

## 7. Chưa làm

- Dùng kết quả duyệt 15 loài ở [TAXON_REVIEW_20261228.md](annotation/TAXON_REVIEW_20261228.md) (trạng thái `reviewed-accepted`), sau khi người dùng duyệt.
- Lưu kết quả kiểm trích dẫn ([PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md)) thành chứng cứ dẫn xuất, nếu người dùng muốn.
- Adapter cho ScienceDB (chờ dữ liệu). Adapter cho sách đã có, chờ người dùng ghi bảng.
- Projection cho GraphRAG.
- Review UI.
