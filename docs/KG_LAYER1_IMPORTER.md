# KG Layer 1 — RDF-faithful importer (VHO.owl → Neo4j)

Gộp từ IMPORT_DESIGN, PHASE2_PREFLIGHT và PHASE2B_IMPLEMENTATION (2026-12-09). Bản gốc vẫn còn trong git history, xem commit 38613bb trở về trước. File này ghi thiết kế và API **hiện hành**. Trạng thái và kết quả đo nằm ở [HANDOFF.md](HANDOFF.md).

## 1. Kiến trúc

Ở đây không dùng cách "class → label, predicate → relationship type, literal → property", vì cách đó làm mất giá trị đa trị, language, datatype và provenance. Thay vào đó mỗi triple RDF được lưu nguyên vẹn thành một node riêng trên property graph.

```text
bytes nguồn + SHA-256 → RDFLib (asserted graph, không inference, không normalize literal)
  → term codec term-v1 + triple codec triple-v1
  → ImportSnapshot -[:ASSERTS]-> RdfTriple -[:SUBJECT|:PREDICATE|:OBJECT]-> RdfTerm
  → export + so sánh strict → snapshot VALIDATED
  → (sau này) projection phục vụ GraphRAG, tái tạo được
```

Các label và relationship ở trên chỉ là **cấu trúc lưu trữ nội bộ**. Chúng không phải entity hay quan hệ y học, và không được xuất ngược ra ontology.

| RDF / metadata | Property graph | Quy tắc |
|---|---|---|
| IRI | `RdfTerm {key, kind:'iri', iri}` | Giữ nguyên chuỗi đầy đủ: không lowercase, không decode, không rút gọn |
| Literal | `RdfTerm {key, kind:'literal', lexical, datatypePresent, datatype, languagePresent, language}` | `lexical=str(term)`. Giữ tag `vn` như trong nguồn, không đổi thành `vi`. Field vắng thì lưu `''` kèm flag, vì Neo4j không lưu null |
| Triple | `RdfTriple {key, subjectKey, predicateKey, objectKey}` + 3 role link | Mỗi role đúng 1 link; validator kiểm tra riêng điều này vì constraint không bảo đảm được |
| Nguồn | `SourceArtifact {sha256, byteCount}` ←`FROM_SOURCE`– `ImportSnapshot {key, state}` | Snapshot đã VALIDATED thì bất biến |
| Lần chạy | `ImportRun {id, status, settings, versions, code hashes, git state, timestamps}` –`TARGETS`→ snapshot | Không lưu credential |
| Blank node | — | **Reject** (fail closed). Chưa hỗ trợ named graph và RDF-star |

**Key:** SHA-256 của JSON canonical (UTF-8, `ensure_ascii=False`, không normalize Unicode).
- Term: `["iri", iri]`, hoặc `["literal", lexical, datatype|null, language|null]`.
- Triple: `["triple-v1", s, p, o]`.

Nếu một key đã tồn tại thì phải so toàn bộ payload; lệch bất kỳ chỗ nào là fail và rollback, không bao giờ ghi đè.

**Snapshot key** = hash của `(sourceSha256, parserPolicy, mappingVersion, effectiveBaseIRI, graphScope)`. Key này không phụ thuộc vào đường dẫn file (đã sửa ngày 2026-12-09).
- `effectiveBaseIRI` mặc định là `urn:vietherb:source:sha256:<sha>`, tức chỉ phụ thuộc vào bytes của nguồn. `path` chỉ được ghi làm metadata của lần chạy, không lưu vào manifest trong DB.
- Có thể truyền `base=` tường minh. Khi đó base cũng trở thành một phần của identity.
- **Fail closed:** IRI không có scheme bị từ chối. Lý do: với base `urn:`, RDFLib giữ nguyên `#frag` mà không resolve. IRI bị "đúc" dưới base tổng hợp cũng bị từ chối. Nguồn nào cần resolve IRI tương đối thì phải truyền `base=`.
- VHO có `xml:base`, nên đổi base không làm thay đổi bất kỳ term hay triple nào. Điều này đã có test kiểm chứng (`tests/test_snapshot_identity.py`).

**Projection (chưa implement):** chỉ được tạo sau validation. Gồm `SUBCLASS_OF` và `RDF_TYPE` lấy từ các triple asserted, cộng một label index (có language và triple key). Mỗi edge mang `snapshotKey`, `tripleKey`, `projectionVersion`. Kết quả suy luận phải để ở tầng riêng, có `ruleId` và premise keys. Không suy `has_herb` hay `meta:has_effect` thành quan hệ điều trị.

## 2. API và thứ tự gate

```python
plan = build_plan(source, expected_sha256=BASELINE_SHA256)       # immutable, byte-backed
writer = Neo4jWriter(driver, database="vietherb-test", enabled=True)
report = writer.import_plan(plan, run_id="unique-non-secret-run-id")
```

Các gate chạy theo thứ tự sau, gate nào lỗi thì dừng ngay:
1. Kiểm tra `enabled`, `database` và `run_id`.
2. Parse lại bytes của plan, tính lại SHA, key và fingerprint, rồi validate toàn bộ record và batch.
3. Preflight target và schema chỉ đọc: `SHOW DATABASES` (standard, online, read-write, không phải alias); `db.info()` khớp tên và ID; `SHOW CONSTRAINTS/INDEXES` có đúng 5 constraint với RANGE index ONLINE.
4. Transaction INIT kiểm tra identity hiện có.
5. Ghi các batch.
6. Export, validate strict, publish VALIDATED.

Quy tắc an toàn:
- Database chỉ được là `vietherb-test`. `neo4j`, `system` và alias đều bị từ chối. Writer mặc định ở trạng thái tắt.
- Code không chứa DDL, delete, reset, cleanup hay cơ chế tự phục hồi.
- Chỉ một writer được chạy tại một thời điểm; chưa có distributed lock.
- Snapshot FAILED hoặc LOADING mồ côi không tự resume; phải được review.
- Nếu không rõ commit có thành công hay không thì cần người review.
- Dùng lại cùng run ID chỉ là replay. Run ID mới chạy trên cùng nguồn chỉ thêm audit; số canonical term và triple không tăng.
- Mã lỗi lưu vào DB là `IMPORT_OR_VALIDATION_FAILED`, không chứa raw exception.

Batch mặc định là 500 row hoặc 4 MiB, tức 3 batch term và 6 batch triple. Đây là giá trị chọn sẵn, chưa tối ưu.

## 3. Integration runner

```powershell
$env:PYTHONPATH='src'
.\venv\Scripts\python.exe -B -m vietherb_ontology.integration_runner --database vietherb-test             # offline, không kết nối
.\venv\Scripts\python.exe -B -m vietherb_ontology.integration_runner --database vietherb-test --read-only # chỉ đọc
.\venv\Scripts\python.exe -B -m vietherb_ontology.integration_runner --database vietherb-test `
    --execute-writes --confirm-database vietherb-test --exclusive-writer                                  # ghi
```

- Credential chỉ được đọc từ `NEO4J_USERNAME` và `NEO4J_PASSWORD` trong môi trường process.
- URI cố định là local Bolt. Không nhận password qua CLI.
- Khi lỗi chỉ in loại lỗi an toàn, không in traceback.
- Mặc định là offline; mode `--source` mặc định đọc `src/VHO.owl`.

## 4. Database test và constraint

Theo xác nhận thủ công của người dùng (2026-11-15), `vietherb-test` đang ONLINE, ban đầu có 0 node và đã tạo 5 constraint sau:

```cypher
CREATE CONSTRAINT rdf_term_key     FOR (n:RdfTerm)        REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT rdf_triple_key   FOR (n:RdfTriple)      REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT rdf_source_hash  FOR (n:SourceArtifact) REQUIRE n.sha256 IS UNIQUE;
CREATE CONSTRAINT rdf_snapshot_key FOR (n:ImportSnapshot) REQUIRE n.key IS UNIQUE;
CREATE CONSTRAINT rdf_run_id       FOR (n:ImportRun)      REQUIRE n.id IS UNIQUE;
```

Agent chưa tự xác minh trạng thái này.

*Cập nhật 2026-12-14:* preflight chỉ đọc ngày 2026-12-09 đã xác minh 5 constraint (HANDOFF §5b). Ngày 2026-12-10 database được tạo lại với store aligned và cùng 5 constraint (HANDOFF §5c).

## 5. Acceptance sau import (kỳ vọng tính từ graph nguồn, chưa phải số đo)

Đếm trong phạm vi snapshot, không đếm toàn database:
- 1385 `RdfTerm` (1288 IRI + 97 literal), 2646 `RdfTriple`, 7938 role link, 2646 `ASSERTS`;
- 6 root; 100 literal occurrence với en=80, vn=20;
- missing/extra/mismatch = 0/0/0; SHA khớp;
- reimport không làm tăng canonical count.

*Cập nhật 2026-12-14:* đã đo trên server ngày 2026-12-10, khớp toàn bộ (HANDOFF §5d).

## 6. Ma trận integration test

*Cập nhật 2026-12-14:* lần chạy trên server ngày 2026-12-10 (HANDOFF §5d) đã phủ các dòng Constraints (5 probe), Transaction (explicit rollback), Corruption (role link trùng), Full import/export và Idempotency. Các dòng Routing, Payload/MATCH, Lifecycle, Run identity và Recovery **chưa chạy như test riêng trên server**; hiện chỉ có test offline dùng test double.

| Nhóm | Thao tác (chỉ trên `vietherb-test`) | Kỳ vọng |
|---|---|---|
| Routing | Allowlist, alias | Không mở được write session vào neo4j/system |
| Constraints | Tạo key trùng trong tx rồi rollback | Lỗi constraint, không để lại dấu vết |
| Transaction | Tạo sentinel, sau đó rollback | Không còn thấy sentinel |
| Payload / MATCH | Term xung đột; thiếu endpoint | Batch bị rollback, không có triple ghi dở |
| Corruption | Role link trùng trong tx rồi rollback | Validator fail |
| Lifecycle | Fixture LOADING / FAILED / VALIDATED | Visibility đúng, lỗi không bị publish |
| Full import/export | VHO | Round-trip strict 2646 triple |
| Idempotency | Reimport với run ID mới | Canonical count không tăng |
| Run identity | Dùng run ID cũ với nguồn khác | Bị reject |
| Recovery | Inject lỗi giữa các batch | Phần đã commit dở không được dùng cho retrieval, không reset |

Teardown không xóa dữ liệu. Test negative chạy trong tx rồi rollback; fixture cần commit thì dùng namespace hoặc snapshot riêng.

## 7. Giới hạn

- Các test double chỉ kiểm tra luồng điều khiển Python. Chúng không chứng minh rollback, cú pháp Cypher hay isolation thật trên Neo4j.
- Parser đổi một global setting của RDFLib, nên phải chạy trong process riêng.
- Đã chặn DTD/entity, nhưng không phải sandbox an toàn cho input độc hại nói chung.
- Chưa đo hiệu năng.
- Bảo toàn graph không có nghĩa là đã reasoning OWL hay kiểm chứng lâm sàng.
