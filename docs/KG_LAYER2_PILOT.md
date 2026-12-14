# KGVHerb — Tầng 2 (enrichment) pilot — P2

Cập nhật: 2026-12-14. Tài liệu thiết kế, kèm dữ kiện đã đo. Chưa có kết quả thực nghiệm.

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

### P2c — tên tiếng Việt từ Wikidata (2026-12-14)

Tạo bởi `python -m vietherb_enrichment.wikidata_names fetch|analyze --snapshot wikidata-vi-names-20261214`.

**Snapshot:**
- Manifest `data/manifests/wikidata-vi-names-20261214.json` ghi các thông tin sau:
  - query template (SHA-256 `1249445a…`);
  - SHA-256 của danh sách QID (`b4563820…`);
  - SHA-256 và `retrievedUtc` của từng lô trong 140 lô × 200 QID;
  - endpoint WDQS, User-Agent chung chung, CC0.
- Response thô nằm ở `data/raw/wikidata/` (gitignored, 34 MB). Response header **không lưu**, vì header có chứa IP của máy.
- Quá trình tải: lô 1–21 tải khoảng 06:40–06:43Z. Lô 22 bị cắt giữa chừng (`IncompleteRead`); sau khi thêm retry, chạy tiếp lô 22–140 lúc 06:45–06:50Z.
  - `startedUtc` trong manifest là thời điểm của lần chạy tiếp; mốc thời gian chuẩn là `retrievedUtc` của từng lô.
  - `analyze` kiểm tra lại hash của mọi lô và chỉ đọc local.
- Kết quả: `data/profiles/wikidata-vi-names-20261214.json`. Bảng tên không phải bản chép Latin: `data/derived/wikidata-vi-names-20261214.tsv`.

**Ứng viên:** 27.946 organism của LOTUS frozen có kingdom = Archaeplastida trong metadata.
- Bị loại: 3.905 Fungi, 2.566 Metazoa và **3.069 organism không có kingdom**. Nhóm cuối có thể chứa cây; đây là một giới hạn cần ghi nhận.
- Số QID có P225: 27.941. Số QID đã thành redirect: 5.
- Có 958 organism mang tên bậc chi hoặc họ (tên không có dấu cách).

**Phân loại mỗi giá trị có nhãn `vi`.** Có 51.144 giá trị lấy từ nhãn `vi`, alias `vi`, P1843@vi và tiêu đề vi.wikipedia. Phân loại là heuristic, **chưa review**:

| Nhóm | Số giá trị | Khác nhau | Ý nghĩa |
|---|---|---|---|
| `latinCopy` | 45.876 | 27.083 | Trùng tên P225 hoặc tên LOTUS (đã bỏ phần "(…)" ở cuối tiêu đề wiki) |
| `rankPrefixed` | 842 | 469 | Bắt đầu bằng "chi/họ/bộ/tông…": tên của bậc cao hơn |
| `asciiReview` | 986 | 789 | Toàn ASCII: synonym hoặc lỗi chính tả Latin, tên tiếng Anh, hoặc tên Việt không dấu |
| `vietnameseCandidate` | 3.440 | 2.323 | Ứng viên tên Việt |

**Độ phủ** (số organism có ít nhất một `vietnameseCandidate`):

| Tập | Organism | Có tên Việt ứng viên | Chỉ có bản chép Latin |
|---|---|---|---|
| Toàn bộ thực vật LOTUS | 27.946 | **1.709 (6,1%)** | 25.382 (90,8%) |
| Euphorbiaceae | 486 | **36 (7,4%)** | 435 |
| Thuộc họ có trong VHO | 18.361 | 1.301 (7,1%) | 16.439 |
| Thuộc chi có trong VHO | 483 | 36 | 433 |

- **Gần như mọi taxon đều "có nhãn tiếng Việt" (27.930), nhưng 90,8% chỉ là tên Latin chép lại**, phần lớn đến từ bài vi.wikipedia do bot tạo. Nếu đếm thô, độ phủ sẽ bị thổi phồng khoảng 16 lần.
- Nguồn của tên ứng viên, tính theo số organism: tiêu đề vi.wikipedia 1.570, nhãn 1.042, alias 355, P1843 164.
- **Thiếu những loài quan trọng:** *Euphorbia hirta* (Q36177, 38 reference, nhiều nhất họ) chỉ có bản chép Latin. Tương tự với *E. helioscopia*, *Mallotus japonicus*, *E. fischeriana*… ⇒ Wikidata một mình không đủ làm nguồn tên Việt, nên P2c-2 (ScienceDB hoặc nguồn khác) là cần thiết.
- Euphorbiaceae có tên ứng viên, xếp theo số reference:

  | Loài | Tên ứng viên |
  |---|---|
  | *E. lathyris* | tục tùy |
  | *Excoecaria agallocha* | trà mủ |
  | *Ricinus communis* | thầu dầu |
  | *E. kansui* | cam toại |
  | *Croton tiglium* | ba đậu |
  | *Jatropha curcas* | cọc giậu, dầu mè |
  | *Manihot esculenta* | sắn, khoai mì |
  | … | danh sách đủ trong profile |

**Độ mơ hồ:** 38 tên ứng viên gắn với 72 organism.
- 15 trường hợp là `rankCollision`: chi và loài, hoặc họ và chi, dùng chung tên. Ví dụ "vạn thọ" gắn cho *Tagetes* lẫn *T. patula*; "cà phê" gắn cho *Coffea* lẫn Rubiaceae.
- 23 trường hợp là `distinctTaxa`. Theo quan sát danh sách (chưa review), nhóm này gồm hai loại:
  - Đồng âm thật: "dâu" (*Fragaria* / *Morus*), "vừng" (*Careya arborea* / *Sesamum indicum*), "tiểu hồi hương" (*Pimpinella anisum* / *Foeniculum vulgare*), "hoàng lan" (*Cananga odorata* / *Cymbidium iridioides*).
  - Các cặp tên trông như synonym, khiến một loài xuất hiện dưới 2 QID trong LOTUS: *Eichhornia* / *Pontederia crassipes*, *Thevetia peruviana* / *Cascabela thevetia*, *Mahonia* / *Berberis bealei*.
- ⇒ Đây là dữ kiện đo được cho vấn đề nối thực thể tên Việt (rủi ro 2 trong roadmap). LOTUS cũng có trùng lặp organism ở mức QID, nên P2d phải gộp synonym theo một backbone (GBIF) có ghi method.

### P2c-2 — nguồn tên Việt thứ hai (2026-12-14, đang làm)

Người dùng chốt làm **cả hai** hướng.

**(1) ScienceDB "Viet Medi Species 2026".** Metadata đã đọc từ JSON-LD Croissant của trang:
- DOI `10.57760/sciencedb.013q9`, CC BY 4.0, phiên bản V1, công bố 2026-09-24. Tác giả Tran, Ud Din, Brankovic, Sanin, Hester (University of New England).
- 4.799 loài gắn speciesKey của GBIF. 4.031 loài (~84%) có tên Việt (`vietnameseName`, phân tách bằng `;`). 310.647 ảnh.
- JSON-LD **không liệt kê file**. Link tải của site có tham số `username` ⇒ **cần đăng nhập**. Agent không đăng nhập thay người dùng.
- Người dùng xác nhận (2026-12-14): **CSV nằm trong `Archive.zip` (21,67 GB), không có mục tải riêng.**
- Cách lấy: `vietherb_enrichment.remote_zip` đọc zip qua HTTP Range, nên chỉ tải central directory và đúng file CSV, không tải ảnh.
  - Link tải được lấy từ biến môi trường `SCIDB_ARCHIVE_URL`, **không ghi ra đĩa, không in ra**, vì link có chứa tên tài khoản.
  - Manifest ghi `bytesFetched`, CRC-32 (zipfile tự kiểm khi đọc) và SHA-256.
  - Nếu server không hỗ trợ Range: tải nguyên archive (ổ D còn trống 132 GB) rồi chạy với `--local`.
- Mô tả của bộ dữ liệu nói tên Việt là "curated", nhưng nguồn của từng tên chưa rõ. Đối chiếu với bộ ghi từ sách sẽ cho biết ScienceDB đúng đến đâu.

**(2) Bảng ghi mù từ sách** (`vietherb_enrichment.pilot_pool`):
- File `data/annotation/book-names-sheet-v1.csv` (UTF-8 có BOM để Excel hiển thị đúng dấu), kèm `.meta.json`.
- Pool A: loài (chỉ tên hai từ) thuộc Euphorbiaceae. Pool B: loài thuộc các họ khác có trong VHO. Mỗi pool 150 dòng, xếp theo số reference trong LOTUS, sau đó theo số cấu trúc, sau đó theo QID.
- **Không hiện tên Wikidata**, để bộ ghi từ sách dùng được làm chuẩn đánh giá không thiên lệch.
- Quy tắc chọn pilot: 48 dòng `in_book = y` đầu tiên của pool A và 32 dòng đầu tiên của pool B, tính theo rank, tổng khoảng 80 loài.
- Hướng dẫn ở [annotation/BOOK_NAMES_GUIDE.md](annotation/BOOK_NAMES_GUIDE.md). Giới hạn: chỉ một người ghi.

### P2d (phần không phụ thuộc vào việc ghi sách) — GBIF backbone (2026-12-14)

Tạo bởi `python -m vietherb_enrichment.gbif_taxa fetch|analyze --snapshot gbif-pilot-20261214`.
- Đầu vào: 300 loài của bảng ghi sách (pool A + B).
- 600 response GBIF API v1. Backbone là **GBIF Backbone Taxonomy, bản 2023-08-28**, DOI 10.15468/39omei, CC BY 4.0.
- Manifest ghi đường dẫn của từng request (chỉ chứa tên khoa học và key) cùng SHA-256 và thời điểm UTC của từng response. Response thô nằm ở `data/raw/gbif/`.
- Kết quả: `data/profiles/gbif-pilot-20261214.json` và `data/derived/gbif-pilot-20261214.tsv`.

**Trạng thái mã GBIF mà LOTUS ghi** (300 loài):

| Trạng thái | Số loài |
|---|---|
| ACCEPTED | 261 |
| SYNONYM | 19 |
| HETEROTYPIC_SYNONYM | 7 |
| DOUBTFUL | 6 |
| HOMOTYPIC_SYNONYM | 2 |
| PROPARTE_SYNONYM | 2 |
| Không có mã | 3 |

So tên ở chế độ strict, giới Plantae: EXACT 290, HIGHERRANK 8, FUZZY 1, NONE 1.

**Chính sách phân giải bảo thủ** (`gbif_taxa.resolve`; kiểu FUZZY và HIGHERRANK không bao giờ được tự chấp nhận):

| Kết quả | Số loài | Điều kiện | Xử lý |
|---|---|---|---|
| `agree` | **277** | Mã LOTUS và kết quả so tên chính xác cùng chỉ về một accepted usage | Chấp nhận |
| `matchOnly` | **7** | Mã LOTUS thiếu hoặc DOUBTFUL; kết quả so tên là EXACT + ACCEPTED | Chấp nhận |
| `conflict` | 6 | Hai bên chỉ về hai usage khác nhau | Review |
| `lotusOnly` | 8 | Có mã LOTUS nhưng tên không khớp chính xác | Review |
| `unresolved` | 2 | Không bên nào phân giải được | Review |

**Phát hiện (đã kiểm lại từ response gốc ngày 2026-12-14; bản trước của đoạn này diễn giải quá mức):**

Tên khoa học không kèm tác giả là mơ hồ, và các hệ phân loại xử lý cùng một tên theo cách khác nhau. Vì thế ID do một nguồn gán có thể dẫn tới accepted taxon khác dưới một backbone khác. Ba trường hợp cụ thể đều đã bị chính sách bảo thủ chuyển sang review:

| Loài | Mã LOTUS trỏ tới | Phân tích |
|---|---|---|
| *Euphorbia esula* | *E. esula* **Kotschy**, accepted là *E. esula* Kotschy ex Boiss. | Tra tên EXACT ra *E. esula* **L.** (ACCEPTED). Mã LOTUS trỏ vào **bản ghi đồng âm của tác giả khác**. Chưa kiểm tra tài liệu LOTUS trích dẫn nói về taxon nào |
| *Cinnamomum cassia* | *C. cassia* **(L.) J.Presl** (tên gốc *Laurus cassia* L.); backbone coi là synonym của *Neolitsea cassia* | Backbone có **5** bản ghi cùng tên và accepted *C. aromaticum* Nees. Đây là **tranh chấp danh pháp giữa các nguồn**, chưa kết luận được LOTUS sai. Cần đối chiếu một nguồn thứ hai (POWO/WFO); tra POWO tự động không thành công |
| *Piper methysticum* (kava) | *P. methysticum* **G.Forst.**: đúng tên của kava | Backbone 2023 chấp nhận *Macropiper methysticum* (G.Forst.) Hook. & Arn., có tên gốc chính là *P. methysticum* G.Forst. ⇒ **cùng một loài, khác cách xếp chi**. **Không phải lỗi của LOTUS** |

- 6 mã LOTUS ở trạng thái DOUBTFUL (*Brassica rapa*, *Triticum aestivum*, *Prunus armeniaca*…) trỏ vào **bản ghi trùng tên không có (hoặc khác cách ghi) tác giả**, vẫn là cùng loài. Tra tên chính xác ra bản ghi ACCEPTED có tác giả; chính sách `matchOnly` chấp nhận các ca này.
- ⇒ Dùng cho bài: lỗi nối thực thể ở mức tên khoa học có nhiều nguồn khác nhau (homonym, tranh chấp danh pháp, bản ghi trùng). Không được quy hết thành "lỗi của LOTUS".

**Trùng lặp synonym trong LOTUS:**
- Theo mã GBIF thô có 9 accepted key bị 2 organism QID cùng trỏ tới, ví dụ *Citrus grandis* / *C. maxima*, *Malus pumila* / *M. domestica*, *Trewia nudiflora* / *Mallotus nudiflorus*.
- Sau khi áp chính sách bảo thủ còn **5 cặp đã phân giải** (đều là `agree`): 3 cặp *Croton* (*pulegiodorus*/*regelianus*, *cascarilloides*/*cumingii*, *grewioides*/*zehntneri*) và 2 cặp *Euphorbia* (*jolkinii*/*formosana*, *decipiens*/*polycaulis*).
- Các cặp *Citrus*, *Malus* và *Trewia* chuyển sang review, vì một bên là `conflict` hoặc `lotusOnly`.
- Ở tầng 2, hai QID được nối bằng `SAME_TAXON_AS` tới cùng một `gbif:<key>`, **không merge**.

**Danh sách review (16 loài)** nằm trong `needsReview` của profile. Gồm:
- biến thể chính tả: *Datura inoxia* / *innoxia* (FUZZY);
- mã LOTUS trỏ vào bản ghi đồng âm khác tác giả: *Euphorbia esula*;
- tranh chấp danh pháp hoặc khác cách xếp giữa các hệ phân loại: *Cinnamomum cassia*, *Piper methysticum*, *Citrus deliciosa*, *Citrus unshiu*, *Malus pumila*, *Prunus domestica*…
- Phân loại này là quan sát trên từng ca, cần review lại khi có nguồn phân loại thứ hai.

**Map sang VHO** (chỉ tính 284 loài đã phân giải; theo tên chi/họ của backbone, khớp chính xác chữ thường):
- 144 loài map ở bậc chi, 138 ở bậc họ, 2 không map được.
- *Peganum harmala* không map được vì GBIF xếp vào Tetradiclidaceae; *Rehmannia glutinosa* vì GBIF xếp vào Rehmanniaceae. VHO không có hai họ này. Đây là khác biệt về cách giới hạn họ giữa các hệ phân loại.
- Mọi mapping là `heuristic-candidate`.

**`euphorbia_hira` (VHO):** GBIF (strict=false) chỉ khớp tới chi *Euphorbia* (HIGHERRANK, DOUBTFUL). Các phương án khác có confidence 16, và *E. hirta* không nằm trong 5 phương án đầu.
- ⇒ "lỗi chính tả của *E. hirta*" **vẫn chỉ là giả thuyết của mình**; GBIF không xác nhận.
- Cần bằng chứng khác, ví dụ ngữ cảnh trong VHO, hoặc tên Việt từ sách cho *E. hirta* (pool A rank 1). Không tạo mapping tự động.

## 3. Các bước P2

| Bước | Việc | Trạng thái |
|---|---|---|
| P2a | Thu thập có checksum và manifest (`vietherb_enrichment.acquire`) | LOTUS frozen + metadata ✅ |
| P2b | Profile LOTUS: tải metadata phân loại, đếm Euphorbiaceae, ngữ nghĩa cột `manual_validation` | ✅ 2026-12-10 |
| P2c | Tên Việt từ Wikidata: SPARQL có phiên bản (query, response hash, UTC) | ✅ 2026-12-14 (Wikidata) |
| P2c-2 | Nguồn tên Việt thứ hai: (1) ScienceDB, (2) bảng ghi mù từ sách. Người dùng chốt làm cả hai (2026-12-14) | Đang làm: chờ người dùng tải ScienceDB và ghi sách |
| P2d | Chọn loài pilot và map sang chi/họ VHO (exact match tên khoa học cùng backbone GBIF; ghi method/confidence) | GBIF + mapping cho 300 loài ✅; chọn pilot chờ ghi sách |
| P2e | Schema assertion-level provenance cho tầng 2, importer có test, tách khỏi tầng 1 | Schema + builder offline ✅ ([KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md)); writer Neo4j chưa làm |
