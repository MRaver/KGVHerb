# KG Layer 2 — schema assertion-level provenance (P2e) — v1 draft

Cập nhật 2026-12-14. Builder offline (`vietherb_layer2`) đã implement và chạy thử, xem §5. Writer Neo4j chưa làm. Tài liệu này không chứa số liệu thực nghiệm.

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
```

| Assertion `type` | Subject → Object | Nguồn pilot | Qualifier |
|---|---|---|---|
| `FOUND_IN` | Compound (InChIKey) → Taxon | LOTUS frozen 260413 | — (reference là `CITES` của Evidence) |
| `HAS_VERNACULAR_NAME` | Taxon → VernacularName (`text`, `lang`) | Wikidata snapshot, sách, ScienceDB | — |
| `HAS_IDENTIFIER` | Taxon → ExternalId (`scheme`, `value`) | LOTUS metadata, GBIF | — |
| `MAPPED_TO` | Taxon → VhoClass (IRI của tầng 1) | Bước mapping P2d | `matchRank` (genus/family/species) |
| `SAME_TAXON_AS` | Taxon → Taxon | GBIF backbone (synonym → accepted) | `backboneVersion` |

**Key của entity:** `["l2-entity-v1", kind, id]`. Trong đó:
- `Taxon` có id `"<scheme>:<value>"`, ví dụ `wikidata:Q36177` hoặc `gbif:3068937`;
- `Compound` có id là InChIKey đầy đủ;
- `Reference` có id là QID trên Wikidata;
- `VernacularName` có id `"<lang>:<text NFC>"`, giữ nguyên hoa thường và dấu. Khi so khớp thì dùng khóa chuẩn hóa riêng.

**Key của assertion:** `["l2-assertion-v1", type, subjectKey, predicate, objectKey, qualifiers]`. Key này **không chứa nguồn**.

**Key của evidence:** `["l2-evidence-v1", assertionKey, sourceKey, locator]`.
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

- `L2Snapshot.key` = hash của (danh sách `L2Source.manifestSha256` đã sắp xếp, `mappingVersion`, tập pilot).
- Thứ tự gate giống tầng 1: build plan offline → validate (từ vựng, ràng buộc tham chiếu, xung đột key) → ghi → export và so sánh strict → `VALIDATED`.
- Writer chỉ ghi vào `vietherb-test`.
- Constraint của tầng 2 (unique `key` cho từng label) là DDL, nên **người dùng tự tạo** khi tới bước ghi. Agent sẽ gửi script.
- Projection cho GraphRAG (ví dụ cạnh `(:Compound)-[:FOUND_IN]->(:Taxon)` mang `assertionKey`) chỉ được sinh sau validation và luôn có thể tạo lại.

## 5. Đã implement (offline) và chạy thử

- `vietherb_layer2.model`: `Builder` và `Plan`. Gồm key, từ vựng có kiểm soát, ràng buộc kiểu của subject/object, phát hiện xung đột payload và fingerprint không phụ thuộc thứ tự.
- `vietherb_layer2.adapters`: `lotus_occurrences`, `wikidata_names` (chỉ lấy `vietnameseCandidate`), `gbif_taxa` (chỉ lấy loài đã phân giải `agree`/`matchOnly`), `source_from_manifest`.
- `python -m vietherb_layer2.build`: kiểm tra lại các manifest đầu vào rồi build plan. Chỉ ghi file tóm tắt vào `.tmp/`; không ghi vào Neo4j.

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

- Fingerprint v2: `2af694cdcc54786a…`.
- Lệnh build mặc định dùng v2. Muốn build lại v1 thì thêm `--sheet data/annotation/book-names-sheet-v1.csv --gbif-snapshot gbif-pilot-20261214`.

## 6. Chưa làm

- Writer Neo4j và constraint.
- Adapter cho sách và ScienceDB (chờ dữ liệu).
- `SAME_TAXON_AS` từ GBIF: đã có trong plan offline (284 assertion, xem §5); chưa ghi vào Neo4j.
- Review UI.
