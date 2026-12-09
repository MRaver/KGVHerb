# KGVHerb — Handoff

Cập nhật: **2026-12-09**. Lịch sử các phiên trước nằm trong git history. Lộ trình xem ở [RESEARCH_ROADMAP.md](RESEARCH_ROADMAP.md).

## 1. Trạng thái hiện tại

**Phase:** P0 và P1a (snapshot identity) đã xong. **Bước tiếp theo là P1b:** import VHO vào `vietherb-test`. Bước này cần người dùng kiểm tra DB thủ công và duyệt trước khi ghi.

| Hạng mục | Trạng thái |
|---|---|
| Parser/codec RDF-faithful, ImportPlan, guarded writer, runner | Implemented. Chỉ kiểm chứng offline |
| Test offline | **65 passed, 0 failures/errors, 32.789s, exit 0** (2026-12-09, sau P1a) |
| Dry-run offline | Pass: 2646 triple, 6 root, 1288 IRI term, 97 literal term, missing/extra/mismatch 0/0/0 |
| Import Neo4j thật | **Chưa chạy.** Cypher, rollback và constraint chưa được kiểm chứng trên server |
| Layer 2 (dữ liệu làm giàu), benchmark, GraphRAG | Chưa bắt đầu. Xem [HERBAL_DATA_FEASIBILITY.md](HERBAL_DATA_FEASIBILITY.md) |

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

- Repo `D:\KGVHerb`. Branch `Phase2-Preflight`, remote `origin` = `MRaver/vietherb_rag`. Global git config đã có `safe.directory D:/KGVHerb`.
- `venv`: Python 3.15.2, RDFLib 7.6.0, neo4j driver 6.4.1. venv được tạo ở `D:\vietherb_rag` nhưng vẫn chạy được tại vị trí mới.
- Thông tin Neo4j do người dùng báo, agent chưa tự đo: Desktop 2.3.1, server Enterprise 2026.10.2, DBMS `VietherbDB`, Bolt `bolt://127.0.0.1:7687`, data `D:\Neo4jData` (`NEO4J_DESKTOP_DATA_PATH`). Các database `neo4j`, `system`, `vietherb-test` ONLINE; `vietherb-test` có 0 node và 5 unique constraint (2026-11-15).
- Credential chỉ truyền qua biến môi trường `NEO4J_USERNAME` / `NEO4J_PASSWORD`. Không bao giờ dán vào chat hay log.

## 4. Open issues

1. Integration suite trên server thật chưa chạy (ma trận test ở KG_LAYER1_IMPORTER §6).
2. Chưa có nguồn công dụng tiếng Việt vừa có quyền sử dụng vừa có provenance (HERBAL_DATA_FEASIBILITY).
3. ~~snapshotKey phụ thuộc đường dẫn~~ → **đã sửa ở P1a**, xem §5.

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
