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

## 3. Các bước P2

| Bước | Việc | Trạng thái |
|---|---|---|
| P2a | Thu thập có checksum và manifest (`vietherb_enrichment.acquire`) | LOTUS frozen ✅ |
| P2b | Profile LOTUS: tải metadata phân loại, đếm Euphorbiaceae, ngữ nghĩa cột `manual_validation` | Đang làm |
| P2c | Tên Việt từ Wikidata: SPARQL có phiên bản (query, response hash, UTC); đối chiếu ScienceDB | — |
| P2d | Chọn loài pilot và map sang chi/họ VHO (exact match tên khoa học cùng backbone GBIF; ghi method/confidence) | — |
| P2e | Schema assertion-level provenance cho tầng 2, importer có test, tách khỏi tầng 1 | — |
