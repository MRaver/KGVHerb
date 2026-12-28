# Script audit 2026-12-14

Các script của lần kiểm lại kết luận ngày 2026-12-14. Báo cáo đã gỡ khỏi repo; mã mục trong bảng dưới (A1, B4…) tra bằng `git show 17e0b52:docs/AUDIT_2026-12-14.md`. Đây là script kiểm tra dùng một lần, không thuộc pipeline, nên không có unit test.

- Script **không import code của dự án**. Chúng đọc thẳng file gốc hoặc API gốc, để kết quả độc lập với phần code đang được kiểm.
- Chạy từ thư mục gốc repo bằng `venv\Scripts\python.exe -I -B tools/audit_20261214/<script> …`.
- Script gọi API dùng User-Agent chung `research-data-client` và không gửi thông tin cá nhân. (Trước 2026-12-28 là `kgvherb-research-client`, có tên dự án nên đã đổi.)

| Script | Đầu vào | Mạng | Kiểm cho mục |
|---|---|---|---|
| `audit_vho.py` | `src/VHO.owl`, file tên LOTUS do `audit_lotus.py` ghi ra | Không | A1, B4, B7, B8, E6 |
| `audit_lotus.py` | `data/raw/lotus/260413`, đường dẫn file JSON tên chi/họ để ghi ra | Không | B1, B2 |
| `audit_lotus2.py` | `data/raw/lotus/260413`, `src/VHO.owl` | Không | A1, B1, B7, C1 |
| `audit_misc.py` | Như trên, cộng `D:/VietMedKG` (chỉ đọc) | GBIF API (3 truy vấn) | B1, B5, C2, D6, E3, E4, G1, G2 |
| `audit_gbif.py` | `data/raw/gbif/gbif-pilot-20261214`, bảng ghi sách, `data/derived/gbif-pilot-20261214.tsv` | Không | E1, E2, E5, E7 |
| `audit_wd.py` | `data/raw/wikidata/wikidata-vi-names-20261214`, TSV tên, đường dẫn file mẫu để ghi ra | vi.wikipedia API (khoảng 41 truy vấn) | C1, C2, C3 |
| `audit_refs.py` | `docs/literature/matrix.csv` | arXiv, Crossref, ACL Anthology | H1, H2 |

Ví dụ:

```powershell
$env:PYTHONIOENCODING='utf-8'
.\venv\Scripts\python.exe -I -B tools/audit_20261214/audit_lotus.py data/raw/lotus/260413 .tmp/lotus_names.json
.\venv\Scripts\python.exe -I -B tools/audit_20261214/audit_vho.py src/VHO.owl .tmp/lotus_names.json
.\venv\Scripts\python.exe -I -B tools/audit_20261214/audit_misc.py D:/VietMedKG
```

Ghi chú:
- Mẫu ngẫu nhiên dùng seed 20261214.
- Kết quả gọi API sống (GBIF, vi.wikipedia, arXiv, Crossref) có thể đổi theo thời gian. Số ghi trong báo cáo là kết quả ngày 2026-12-14.
- `audit_wd.py` in tên tài khoản tạo bài trên vi.wikipedia. Đây là thông tin công khai, nhưng không chép vào tài liệu của repo.
