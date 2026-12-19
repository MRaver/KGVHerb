# data/derived

Các bảng sinh ra **một cách tất định** từ snapshot đã có manifest. Không sửa tay. Muốn tạo lại thì chạy đúng lệnh ghi cho từng file bên dưới.

## wikidata-vi-names-20261214.tsv

- Lệnh tạo: `python -m vietherb_enrichment.wikidata_names analyze --snapshot wikidata-vi-names-20261214`
- Nguồn:
  - Wikidata snapshot `data/manifests/wikidata-vi-names-20261214.json` (CC0 1.0);
  - danh sách organism lấy từ LOTUS frozen 260413, DOI 10.5281/zenodo.19360665, **CC BY 4.0**. Khi dùng lại phải ghi nguồn LOTUS.
- Nội dung: các giá trị có nhãn tiếng Việt **không phải** bản chép tên Latin. Gồm nhãn `vi`, alias `vi`, P1843@vi và tiêu đề bài vi.wikipedia.
- Cột `category`:
  - `rankPrefixed`: tên của bậc cao hơn, ví dụ "chi …";
  - `asciiReview`: toàn ASCII, cần review;
  - `vietnameseCandidate`.
- **Đây là phân loại heuristic, chưa ai review.** Chưa được dùng làm alias đã xác nhận trong KG.
- Số liệu tổng hợp ở `data/profiles/wikidata-vi-names-20261214.json`.

## gbif-pilot-20261214.tsv

- Lệnh tạo: `python -m vietherb_enrichment.gbif_taxa analyze --snapshot gbif-pilot-20261214`
- Nguồn:
  - GBIF Backbone Taxonomy, bản 2023-08-28, DOI 10.15468/39omei, **CC BY 4.0**; snapshot các response ở `data/manifests/gbif-pilot-20261214.json`;
  - danh sách loài lấy từ `data/annotation/book-names-sheet-v1.csv` (lấy từ LOTUS frozen 260413, CC BY 4.0).
- Mỗi dòng ứng với một loài của bảng ghi sách, gồm:
  - mã GBIF mà LOTUS ghi và trạng thái của mã đó;
  - kết quả khớp tên;
  - kết quả phân giải (`resolution`);
  - tên loài, chi, họ accepted trong backbone (`gbif_species`, `gbif_genus`, `gbif_family`);
  - mapping VHO đề xuất (`vho_iri`, `vho_match_rank`, `vho_method`) và các mức bị từ chối (`vho_refused`).
- **Mapping VHO chỉ là `heuristic-candidate`, chưa ai review.** Quy tắc nằm ở `gbif_taxa.map_to_vho` và được chép vào trường `vhoMappingPolicy` của profile. IRI của VHO không bị sửa.
- Cột `gbif_species` và `vho_refused` có từ 2026-12-20.
- Số liệu tổng hợp ở `data/profiles/gbif-pilot-20261214.json`.
- Đây là bảng của bản ghi sách **v1**. Lệnh trên cần thêm `--sheet data/annotation/book-names-sheet-v1.csv`, vì mặc định nay là v2.

## gbif-pilot-20261220.tsv

- Bảng đang dùng, cho `data/annotation/book-names-sheet-v2.csv`. Cột, nguồn và giấy phép như bảng trên.
- Lệnh tạo: `python -m vietherb_enrichment.gbif_taxa analyze --snapshot gbif-pilot-20261220`
- Manifest `data/manifests/gbif-pilot-20261220.json` ghi `reusedFrom` cho các response chép từ snapshot 20261214.
