# KGVHerb — Tầng 2 (enrichment) pilot — P2

Cập nhật: 2026-12-10. Tài liệu thiết kế, kèm dữ kiện đã đo. Chưa có kết quả thực nghiệm.

## 1. Quyết định (người dùng chốt 2026-12-10)

- **Phạm vi:** 50–100 loài. Khoảng 60% thuộc họ Thầu dầu (Euphorbiaceae), vì đây là nhánh sâu nhất của VHO và map được xuống bậc chi. Khoảng 40% là cây thuốc phổ biến ở các họ khác, chỉ gắn với VHO ở bậc họ.
- **Tên tiếng Việt:** Wikidata là nguồn chính (CC0; lưu câu truy vấn, kết quả, hash và thời điểm). ScienceDB dùng để đối chiếu và đo độ phủ. Repo GitHub VietMediSpecies **không có license**, nên chỉ dùng để tham khảo nội bộ, không phát hành lại.
- **Compound–taxon–reference:** dùng bản LOTUS đóng băng (CC BY 4.0, có phiên bản và checksum) thay cho dữ liệu sống.

## 2. Dữ kiện đã đo

**VHO (offline, `src/VHO.owl`):**
- Nhánh `plantae_family` có 699 hậu duệ: 408 họ (`*aceae`), khoảng 289 chi và chỉ 2 loài (`euphorbia_hira`, `euphorbia_thymifolia`).
- ⇒ Loài ở tầng 2 phải gắn vào chi/họ của VHO qua một bước mapping có ghi phương pháp. Mapping này cũng là một đóng góp có thể đánh giá.

**LOTUS frozen 260413** (`data/manifests/lotus-frozen-260413.json`; DOI 10.5281/zenodo.19360665; md5 khớp Zenodo):
- `260413_frozen.csv.gz`: 674.454 dòng occurrence.
- 7 cột: `structure_inchikey`, `organism_name`, `reference_doi`, `manual_validation`, `organism_wikidata`, `structure_wikidata`, `reference_wikidata`.
- `reference_wikidata` có ở mọi dòng; `reference_doi` có ở 674.279 dòng.
- File không có cột phân loại (họ/chi). Muốn lọc theo họ cần `260413_frozen_metadata.csv.gz` (90 MB, chưa tải) hoặc tra phân loại qua Wikidata/GBIF.

### P2b — profile LOTUS 260413 (2026-12-10)

Tạo bởi `python -m vietherb_enrichment.lotus_profile`. Kết quả ở `data/profiles/lotus-260413.json`, có ghi SHA-256 của file đầu vào.

**Đối chiếu 2 file của cùng bản phát hành**, theo khóa bộ ba (InChIKey, organism Wikidata, reference Wikidata), là khóa mà exporter dùng:

| File | Dòng | Bộ ba duy nhất |
|---|---|---|
| `260413_frozen.csv.gz` | 674.454 | **674.151**, khớp `changes_report` của nhà phát hành |
| `260413_frozen_metadata.csv.gz` | 709.740 | 673.972 |

- 567 bộ ba chỉ có trong frozen, 388 bộ ba chỉ có trong metadata (khoảng 0,1%).
- **Quy ước: `frozen` là danh sách occurrence chuẩn.** `metadata` chỉ dùng để join lấy phân loại, tên và ID. Bộ ba không có trong frozen thì không dùng.
- Dòng lặp xuất hiện do một bộ ba có nhiều DOI (frozen) hoặc nhiều chú thích (metadata). Assertion của tầng 2 sẽ ở mức bộ ba; các DOI là thuộc tính của reference.

**Metadata (709.740 dòng):**
- 37.476 organism, 227.298 cấu trúc, 91.421 reference.
- Độ phủ:

  | Trường | Số dòng có giá trị |
  |---|---|
  | DOI | 709.549 |
  | GBIF ID | 700.779 |
  | NCBI ID | 614.393 |
  | họ | 680.001 |
  | chi | 689.464 |
  | loài | 656.809 |
  | tên thường của hợp chất | 695.916 |

- Kingdom: Archaeplastida 558.566, Fungi 57.029, Metazoa 34.551, để trống 59.594.
- **`manual_validation`: chỉ 187 dòng `Y`, còn lại là `NA`.** Gần như toàn bộ occurrence chưa được kiểm tra thủ công. Đây là lý do đúng đắn cho bước gán nhãn source-entailment của chính mình (C2), và cũng là giới hạn phải nêu trong bài.

**Họ Thầu dầu (Euphorbiaceae):** 9.634 dòng, 486 organism, 445 loài, 4.791 cấu trúc, 1.264 reference.
- Top 25 loài theo số reference nằm trong file JSON. Ví dụ: Euphorbia hirta 38 ref / 87 chất; Ricinus communis 29 / 35; Jatropha curcas 19 / 75; Croton tiglium 19 / 45.
- Các loài này **chưa** được xác nhận là có ở Việt Nam hay có tên Việt; việc đó thuộc P2c.

**Khớp tên với VHO** (chỉ khớp chính xác tên, không phân biệt hoa thường; rank suy ra từ tên):
- Họ: 310/410 tên họ của VHO có trong LOTUS (18.361 organism thuộc các họ khớp).
- **Chi: chỉ 68/287** (493 organism). Phần lớn chi thuộc họ Thầu dầu trong VHO không có dữ liệu hóa học trong LOTUS.
- Loài: 1/2. `euphorbia_hira` của VHO **không khớp**. Nhiều khả năng đây là lỗi chính tả của *Euphorbia hirta*, nhưng **chưa sửa và không sửa IRI gốc**. P2d sẽ ghi nhận đây là một candidate mapping, có method và cần review.

## 3. Các bước P2

| Bước | Việc | Trạng thái |
|---|---|---|
| P2a | Thu thập có checksum và manifest (`vietherb_enrichment.acquire`) | LOTUS frozen + metadata ✅ |
| P2b | Profile LOTUS: tải metadata phân loại, đếm Euphorbiaceae, ngữ nghĩa cột `manual_validation` | ✅ 2026-12-10 |
| P2c | Tên Việt từ Wikidata: SPARQL có phiên bản (query, response hash, UTC); đối chiếu ScienceDB | — |
| P2d | Chọn loài pilot và map sang chi/họ VHO (exact match tên khoa học cùng backbone GBIF; ghi method/confidence) | — |
| P2e | Schema assertion-level provenance cho tầng 2, importer có test, tách khỏi tầng 1 | — |
