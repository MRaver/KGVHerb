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
