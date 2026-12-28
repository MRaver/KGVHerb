# KGVHerb — Tầng 2 (enrichment) pilot — P2

Cập nhật: 2026-12-28. Mới trong ngày: nghĩa của `manual_validation`, tên chi VHO so với GBIF, các loài trùng bộ bản ghi, tên khác của 300 loài, kiểm tra database với file gốc, kiểm tra trích dẫn. Tài liệu thiết kế, kèm dữ kiện đã đo. Chưa có kết quả thực nghiệm.

## 1. Quyết định (người dùng chốt 2026-12-10)

- **Phạm vi:** 50–100 loài. Khoảng 60% thuộc họ Thầu dầu (Euphorbiaceae), vì đây là nhánh sâu nhất của VHO và map được xuống bậc chi. Khoảng 40% là cây thuốc phổ biến ở các họ khác, chỉ gắn với VHO ở bậc họ.
- **Tên tiếng Việt:** Wikidata là nguồn chính (CC0; lưu câu truy vấn, kết quả, hash và thời điểm). ScienceDB dùng để đối chiếu và đo độ phủ. Repo GitHub VietMediSpecies **không có license**, nên chỉ dùng để tham khảo nội bộ, không phát hành lại.
- **Compound–taxon–reference:** dùng bản LOTUS đóng băng (CC BY 4.0, có phiên bản và checksum) thay cho dữ liệu sống.

## 2. Dữ kiện đã đo

**VHO (offline, `src/VHO.owl`):**
- Nhánh `plantae_family` có 699 hậu duệ: 410 họ (408 tên `*aceae` cùng `compositae` và `leguminosae`), 287 chi và chỉ 2 loài (`euphorbia_hira`, `euphorbia_thymifolia`). **Cả 287 chi đều nằm dưới `euphorbiaceae`.** (Bản trước ghi "408 họ, khoảng 289 chi" là đếm nhầm 2 họ vào chi.)
- ⇒ Loài ở tầng 2 phải gắn vào chi/họ của VHO qua một bước mapping có ghi phương pháp. Mapping này cũng là một đóng góp có thể đánh giá.

**LOTUS frozen 260413** (`data/manifests/lotus-frozen-260413.json`; DOI 10.5281/zenodo.19360665; md5 khớp Zenodo):
- `260413_frozen.csv.gz`: 674.454 dòng occurrence.
- 7 cột: `structure_inchikey`, `organism_name`, `reference_doi`, `manual_validation`, `organism_wikidata`, `structure_wikidata`, `reference_wikidata`.
- `reference_wikidata` có ở mọi dòng; `reference_doi` có ở 674.279 dòng.
- File không có cột phân loại (họ/chi). Muốn lọc theo họ cần `260413_frozen_metadata.csv.gz` (90 MB, đã tải ở P2b) hoặc tra phân loại qua Wikidata/GBIF.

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
- **`manual_validation`: chỉ 187 dòng `Y`, còn lại là `NA`.** Trong file frozen: 178 dòng `Y`, còn lại để trống.
  - **Nghĩa của cột (tra 2026-12-28, trong mã nguồn; bài báo không nhắc tên cột này):** `Y` là cặp nằm trong tập tác giả đã chấm tay là đúng (`ssot_union_wikidata.R`). `lotus_exporter.py` đặt mọi dòng là trống rồi chép lại các `Y` của bản trước. Vậy ô trống nghĩa là **"không nằm trong mẫu kiểm tay"**, không phải "sai" hay "chưa ai lọc".
  - Bài báo kiểm tay 420 cặp để đặt luật lọc, rồi kiểm thêm 100 cặp: 97 đúng (khoảng tin cậy 95% là 91,5–99,0%, mình tính). Con số này đo trên dữ liệu năm 2021. **Không được viết "dữ liệu của mình đúng 97%".**
  - Ở tầng 2, dòng không có `Y` được gắn `source-asserted`, nghĩa là "nguồn khẳng định, không có cờ kiểm định thủ công". Cách gắn này vẫn đúng.
  - Việc tự gán nhãn source-entailment (C2) vẫn cần, vì citation không đồng nghĩa với entailment, bất kể LOTUS đã kiểm định đến đâu.

**Bản 260413 lấy từ đâu:** theo `lotus_exporter.py`, bản này xuất thẳng từ Wikidata hiện tại (các phát biểu `P703` có nguồn), nên có cả dữ liệu do người khác thêm sau bài báo. Mã GBIF trong file cũng lấy từ Wikidata (`P846`).

**Loài trùng bộ bản ghi (đo 2026-12-28 trên 300 loài của bảng v2):** 25 loài nằm trong 12 nhóm có bộ bản ghi (chất, bài báo) gần như trùng nhau: phần chung từ 90% trở lên và đến từ ít nhất 3 bài.
- Trùng hoàn toàn và nhiều bản ghi nhất: *Citrus deliciosa* / *C. reticulata* (987), *C. grandis* / *C. maxima* (471), *Malus domestica* / *M. pumila* (448), *Matricaria chamomilla* / *Chamomilla recutita* (403).
- Đây là số đo về dữ liệu, không phải kết luận phân loại. Bài báo LOTUS cho biết một tên gốc có thể ứng với nhiều tên chấp nhận; đó có thể là lý do, nhưng chưa kiểm từng ca.
- Hệ quả: các loài này không phải quan sát độc lập. Khi đếm "chất C có ở bao nhiêu cây" hoặc chia tập dev/test, phải tính chúng là một nhóm. Danh sách đầy đủ ở `data/profiles/benchmark-counts-20261228.json`, mục `taxaWithTheSameRecords`.
- KG **không** gộp các node này. Việc ghi sách cũng không đổi: cứ ghi từng dòng theo rank.
- Đã xem từng nhóm (2026-12-28): 6 trong 12 nhóm là hai tên của cùng một loài, các nhóm còn lại có loài khác nhau theo GBIF. Danh sách và đề xuất ở [TAXON_REVIEW_20261228.md](annotation/TAXON_REVIEW_20261228.md).

**Họ Thầu dầu (Euphorbiaceae):** 9.634 dòng, 486 organism, 445 loài, 4.791 cấu trúc, 1.264 reference.
- Top 25 loài theo số reference nằm trong file JSON. Ví dụ: Euphorbia hirta 38 ref / 87 chất; Ricinus communis 29 / 35; Jatropha curcas 19 / 75; Croton tiglium 19 / 45.
- Các loài này **chưa** được xác nhận là có ở Việt Nam hay có tên Việt; việc đó thuộc P2c.

**Khớp tên với VHO** (khớp chính xác tên, không phân biệt hoa thường; rank suy ra từ tên). Từ 2026-12-20, `lotus_profile` theo ba quy tắc sau (đề xuất 1 và 3 của audit):
- Tên họ và tên chi chỉ tính ở dòng LOTUS có kingdom `Archaeplastida`. Tên chỉ khớp ở dòng thuộc giới khác (hoặc không ghi giới) được liệt kê riêng trong `matchedOnlyOutsideKingdom`, không tính vào số khớp.
- Tên họ được so sau khi quy đổi các tên họ dùng lâu đời không có đuôi -aceae (ICN Điều 18.5, ví dụ Compositae, Leguminosae) về tên thay thế -aceae của chúng (nom. alt., được phép dùng theo Điều 18.6: Asteraceae, Fabaceae). Văn bản ICN đã tra trên trang IAPT ngày 2026-12-20; trang không ghi phiên bản Code.
  - Papilionaceae không được quy đổi. Điều 18.5 cũng liệt kê nó với nom. alt. Fabaceae, nhưng chỉ áp dụng khi Papilionaceae được coi là một họ riêng, tách khỏi phần còn lại của Leguminosae. Khi đó nó là một nhóm hẹp hơn Fabaceae của GBIF. VHO cũng không có `papilionaceae`.
- Tên loài được so với cả local name lẫn `rdfs:label` của VHO.

- Họ: **312/410** (25.205 organism thuộc các họ khớp).
  - 310 họ khớp đúng tên, gồm 18.361 organism. Hai họ còn lại khớp nhờ quy đổi tên: `compositae` = Asteraceae (4.283 organism) và `leguminosae` = Fabaceae (2.561 organism). LOTUS chỉ ghi Asteraceae/Fabaceae, không có dòng nào ghi Compositae hay Leguminosae.
  - Bản trước ghi 310/410 (18.361). Số đó đúng nếu so tên y hệt, nhưng bỏ sót hai họ lớn này.
  - Không họ nào chỉ khớp ở giới khác.
- **Chi: 67/287** (483 organism thực vật).
  - Bản trước ghi 68/287 (493 organism) là **sai** (audit 2026-12-14). Chi thực vật `anabaena` của VHO (dưới `euphorbiaceae`) đã khớp tên với 10 organism *Anabaena*/*Dolichospermum* của LOTUS; đó là vi khuẩn lam, kingdom để trống. Khớp tên mà không ràng buộc kingdom sẽ gặp đồng âm khác giới.
    - Nguồn (tra 2026-12-19): IPNI có *Anabaena* A.Juss., Euphorbiaceae. GBIF backbone ghi đây là synonym, tên accepted là *Romanoa* Trevis. Vì là tên cũ nên tìm kiếm thông thường chỉ ra vi khuẩn lam (*Anabaena* Bory ex Bornet & Flahault).
    - Class `anabaena` của VHO không có nhãn. Chi này của VHO mang tên cũ; các chi khác xem mục "Tên chi của VHO so với GBIF" bên dưới.
    - **Ghi chú về tên (2026-12-20):** chi thực vật này nay gọi là *Romanoa* Trevis. Code của mình **không đổi tên, không sửa VHO**: IRI `anabaena` vẫn giữ nguyên trong `src/VHO.owl` và trong Neo4j `vietherb-test`. Chỉ code khớp tên của mình biết đến chuyện này. Tên accepted được ghi trong docstring của `lotus_profile`, `gbif_taxa.map_to_vho` và trong test.
  - Đã sửa code (2026-12-20). Profile giờ ghi 67/483 và `matchedOnlyOutsideKingdom: {"anabaena": {"EMPTY": 10}}`.
  - 220/287 chi (77%) không khớp chính xác tên chi nào trong LOTUS. Điều này **không** chứng minh các chi đó không có dữ liệu hóa học. Phần do tên đồng nghĩa đã đo ở mục "Tên chi của VHO so với GBIF" bên dưới.
- Loài: **2/2** (2 organism).
  - `euphorbia_hira` khớp *Euphorbia hirta* qua `rdfs:label` "euphorbia hirta"@en của chính VHO. Nhãn còn lại là "cỏ sữa lá lớn"@vn. Local name lệch với nhãn của chính class này, nhiều khả năng do lỗi chính tả. Bằng chứng về nhãn được tìm thấy khi audit.
  - **Không sửa IRI gốc.** Đây chỉ là khớp tên; quy tắc đã dùng được ghi trong `matchedVia`, và kết quả chưa được review.
  - Bản trước ghi 1/2. Số organism của dòng loài khi đó là 6, và đó là **lỗi code**: code cũ đếm số khóa trong bản ghi theo loài thay vì số organism. Đã sửa; số đúng là 2.

### Tên chi của VHO so với GBIF (2026-12-28)

Câu hỏi: trong 287 chi của VHO, bao nhiêu chi mang tên cũ như *Anabaena* → *Romanoa*, và tên cũ có đang giấu dữ liệu LOTUS không? Tạo bởi `python -m vietherb_enrichment.vho_genera`, snapshot `gbif-vho-genera-20261228` (một yêu cầu cho mỗi chi). Chỉ tính tên bậc chi thuộc giới Plantae. **Chỉ là báo cáo: VHO, Neo4j và quy tắc map đều không đổi.**

| Trạng thái trong GBIF backbone | Số chi | Khớp tên với LOTUS | Chỉ khớp qua tên chấp nhận | Không có trong LOTUS |
|---|---|---|---|---|
| Tên được chấp nhận, thuộc Euphorbiaceae | 230 | 66 | – | 164 |
| Tên đồng nghĩa của một chi Euphorbiaceae | 53 | 0 | 44 | 9 |
| Trỏ tới nhiều chi (`anisophyllum` → *Euphorbia* và *Croton*) | 1 | 0 | 1 | 0 |
| Trỏ sang họ khác (`coulejia` → *Antidesma*, Phyllanthaceae) | 1 | 0 | 1 | 0 |
| Chỉ có bản ghi DOUBTFUL (`euphorbia`, `leonardia`) | 2 | 1 | 0 | 1 |

- **Tên cũ không giấu thêm chi nào.** LOTUS có 67 chi thuộc Euphorbiaceae, và cả 67 đều trùng tên với một class của VHO.
- **VHO giữ song song tên cũ và tên mới.** Trong 53 chi đồng nghĩa, 52 chi có tên chấp nhận cũng là một class riêng của VHO, ví dụ `anabaena` và `romanoa`. Ngoại lệ là `dimorphocalyx` → *Tritaxis*.
- 164 chi được GBIF chấp nhận nhưng không có organism nào trong LOTUS 260413. Điều này chỉ nói về bản LOTUS này, không nói rằng tài liệu hóa học không có.
- ***Euphorbia* L. bị GBIF ghi là `DOUBTFUL`** trong bản backbone này (mã 11397237; endpoint `match` trả về giống vậy), dù chín chi đồng nghĩa của VHO vẫn trỏ về nó. Đây là trạng thái của bản ghi trong GBIF, không phải nhận xét về chi *Euphorbia*.
- **Không được suy ngược.** Chi đồng nghĩa thường chỉ là một phần của chi chấp nhận. Một loài *Euphorbia* vì vậy không tự động thuộc class `agaloma`, dù GBIF ghi *Agaloma* là đồng nghĩa của *Euphorbia*. Quy tắc map hiện tại (theo tên chấp nhận) giữ nguyên.
- **GBIF đổi DOI của backbone ngày 2026-12-25:** từ `10.15468/39omei` sang `10.48580/d477p`. Ngày xuất bản vẫn là 2023-08-28, và 6 bản ghi loài tải lại giống hệt bản cũ. Hệ quả: `gbif_taxa fetch --reuse-from` sẽ từ chối dùng lại hai snapshot pilot cũ; lần lấy sau phải tải mới.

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

- Hai dòng "thuộc họ/chi có trong VHO" lấy từ profile P2c (`wikidata_names`, chạy 2026-12-14). Ở đó tên được so y hệt, và code P2c giữ nguyên. Vì vậy dòng họ chưa tính 6.844 organism thuộc Asteraceae và Fabaceae (VHO ghi hai họ này là Compositae và Leguminosae; xem P2b). Độ phủ tên Việt trong hai họ này chưa đo.

- **Gần như mọi taxon đều "có nhãn tiếng Việt" (27.930), nhưng 90,8% chỉ là tên Latin chép lại.** Nếu đếm thô, độ phủ sẽ bị thổi phồng khoảng 16 lần (tính theo phân loại heuristic ở trên).
  - Nguồn gốc của bản chép Latin. Bản trước khẳng định "phần lớn từ bài do bot tạo" khi chưa kiểm; số dưới đây đo khi audit 2026-12-14:
    - 18.726/25.382 organism (73,8%) có bài vi.wikipedia mang tên Latin.
    - Trong mẫu ngẫu nhiên 40 bài (seed 20261214), 35 bài do tài khoản có tên chứa "bot" tạo, đều trong 2013–2014.
    - Ước tính khoảng 65% organism "chỉ có bản chép Latin" có bài do bot tạo. Đây là ước tính từ mẫu nhỏ.
  - Kiểm độ chính xác của heuristic trên mẫu. Agent tự đọc, chưa phải chuyên gia:
    - 60/60 giá trị `vietnameseCandidate` lấy ngẫu nhiên đều là chuỗi tiếng Việt. 3 giá trị cần chuẩn hóa: "Si rô (thực vật)", "Một dược (cây)", "cây hồ tiêu". Tên có đúng loài không thì chưa kiểm.
    - Ngược lại, 2/25 giá trị `asciiReview` lấy mẫu là tên Việt viết toàn ASCII ("Ba chia", "Nim"). Vì vậy con số 6,1% có thể hơi thấp.
- Nguồn của tên ứng viên, tính theo số organism: tiêu đề vi.wikipedia 1.570, nhãn 1.042, alias 355, P1843 164.
- **Thiếu những loài quan trọng:** *Euphorbia hirta* (Q36177, 38 reference, nhiều nhất họ) chỉ có bản chép Latin. Tương tự với *E. helioscopia*, *Mallotus japonicus*, *E. fischeriana*… ⇒ Wikidata một mình không đủ làm nguồn tên Việt, nên P2c-2 (ScienceDB hoặc nguồn khác) là cần thiết.
- Euphorbiaceae có tên ứng viên, xếp theo số reference: *E. lathyris*, *Excoecaria agallocha*, *Ricinus communis*, *E. kansui*, *Croton tiglium*, *Jatropha curcas*, *Manihot esculenta*… Danh sách đủ nằm trong profile.
  - **Tên cụ thể được ẩn ở đây từ 2026-12-28**, vì các loài này nằm trong bảng ghi sách và việc ghi phải mù. Chỉ mở profile hoặc bảng tên Wikidata sau khi đã khóa bảng ghi sách.

**Độ mơ hồ:** 38 tên ứng viên gắn với 72 organism.
- 15 trường hợp là `rankCollision`: chi và loài, hoặc họ và chi, dùng chung tên. Ví dụ "vạn thọ" gắn cho *Tagetes* lẫn *T. patula*; "cà phê" gắn cho *Coffea* lẫn Rubiaceae.
- 23 trường hợp là `distinctTaxa`: cùng một tên gắn cho hai QID khác nhau. Danh sách đủ nằm trong profile. **Chưa xếp loại được từng ca** khi chưa có nguồn phân loại học. Bản trước chia sẵn thành "đồng âm thật" và "synonym" là quá vội (audit 2026-12-14). Có hai trường hợp, và trường hợp thứ hai lại tách đôi:
  - Hai QID có thể là **cùng một loài** do synonym, ví dụ *Eichhornia crassipes* / *Pontederia crassipes*, *Thevetia peruviana* / *Cascabela thevetia*, *Mahonia bealei* / *Berberis bealei*.
  - Hai QID là **hai taxon khác nhau**, ví dụ "dâu" (*Fragaria* / *Morus*), "vừng" (*Careya arborea* / *Sesamum indicum*), "tiểu hồi hương" (*Pimpinella anisum* / *Foeniculum vulgare*), "hoàng lan" (*Cananga odorata* / *Cymbidium iridioides*), "thảo quả" (*Amomum subulatum* / *Lanxangia tsao-ko*). Khi đó tên có thể dùng chung thật, hoặc nhãn trên Wikidata gán nhầm. Cần đối chiếu sách mới phân biệt được.
- ⇒ Đây là dữ kiện đo được cho vấn đề nối thực thể tên Việt (rủi ro 2 trong roadmap). LOTUS cũng có trùng lặp organism ở mức QID, nên P2d phải gộp synonym theo một backbone (GBIF) có ghi method.

### P2c-2 — nguồn tên Việt thứ hai (2026-12-14, đang làm)

Người dùng chốt làm **cả hai** hướng.

**(1) ScienceDB "Viet Medi Species 2026".** Metadata đã đọc từ JSON-LD Croissant của trang:
- DOI `10.57760/sciencedb.013q9`, CC BY 4.0, phiên bản V1, công bố 2026-09-24. Tác giả Tran, Ud Din, Brankovic, Sanin, Hester (University of New England).
- **Theo mô tả của bộ dữ liệu, chưa kiểm:** 4.799 loài gắn speciesKey của GBIF; 4.031 loài (~84%) có tên Việt (`vietnameseName`, phân tách bằng `;`); 310.647 ảnh.
- JSON-LD **không liệt kê file**. Mã JS của trang tạo link tải có tham số `username`, nên **nhiều khả năng cần đăng nhập**. Đây là suy luận, chưa kiểm. Agent không đăng nhập thay người dùng.
- Người dùng quan sát trên trang (2026-12-14): **không có mục tải riêng cho CSV**, "hình như" CSV nằm chung trong `Archive.zip` (21,67 GB). Chưa kiểm; `remote_zip list` sẽ cho biết. (Bản trước ghi "người dùng xác nhận" là quá mức.)
- Cách lấy: `vietherb_enrichment.remote_zip` đọc zip qua HTTP Range, nên chỉ tải central directory và đúng file CSV, không tải ảnh. Nếu mỗi ảnh là một mục trong zip thì central directory ước tính khoảng 30–50 MB (chưa đo).
  - Link tải được lấy từ biến môi trường `SCIDB_ARCHIVE_URL`, **không ghi ra đĩa, không in ra**, vì link có chứa tên tài khoản.
  - Manifest ghi `bytesFetched`, CRC-32 (zipfile tự kiểm khi đọc) và SHA-256.
  - Nếu server không hỗ trợ Range: tải nguyên archive (ổ D còn trống 132 GB) rồi chạy với `--local`.
- Mô tả của bộ dữ liệu nói tên Việt là "curated", nhưng nguồn của từng tên chưa rõ. Đối chiếu với bộ ghi từ sách sẽ cho biết ScienceDB đúng đến đâu.

**(2) Bảng ghi mù từ sách** (`vietherb_enrichment.pilot_pool`):
- **Từ 2026-12-28, file cần ghi là `book-names-sheet-v3.csv`: 80 loài chọn sẵn** ([BOOK_NAMES_GUIDE.md](annotation/BOOK_NAMES_GUIDE.md) mục 4). Các dòng dưới đây nói về v2, nay là danh sách 300 loài để chọn.
- `data/annotation/book-names-sheet-v2.csv` (UTF-8 có BOM để Excel hiển thị đúng dấu), kèm `.meta.json`. Bản v1 (2026-12-14) được giữ lại để đối chiếu, không dùng để ghi.
- Pool A: loài (chỉ tên hai từ) thuộc Euphorbiaceae. Pool B: loài thuộc các họ khác có trong VHO. Mỗi pool 150 dòng, xếp theo số reference trong LOTUS, sau đó theo số cấu trúc, sau đó theo QID.
  - **Lưu ý (audit 2026-12-14):** số reference trong LOTUS đo mức độ được nghiên cứu hóa học, không đo mức độ dùng làm thuốc. Vì vậy trong 32 dòng đầu của pool B có *Arabidopsis thaliana* (rank 2), *Solanum lycopersicum*, *Zea mays*, *Nicotiana tabacum* (đúng với cả v1 và v2).
  - Quyết định ở §1 ("cây thuốc phổ biến") chỉ được bảo đảm nhờ bước lọc `in_book = y` với sách cây thuốc.
  - **Người dùng chốt giữ nguyên thứ tự này (2026-12-19).** Vì vậy pool B của pilot được hiểu là "loài thuộc họ khác có trong VHO, được nghiên cứu hóa học nhiều (theo LOTUS) và có trong sách cây thuốc". Loài sách không có thì ghi `n` rồi đi tiếp.
  - **v2 thay v1 (người dùng chốt 2026-12-20).** Pool B của v1 không có loài nào thuộc Asteraceae hay Fabaceae, vì `pilot_pool` so tên họ y hệt: VHO ghi `compositae`/`leguminosae`, còn LOTUS ghi Asteraceae/Fabaceae. Từ v2, tên họ được quy đổi theo ICN Điều 18.5 trước khi so.
    - Pool A giống hệt v1. Cách xếp hạng không đổi.
    - Số loài đủ điều kiện vào pool B tăng từ 17.054 lên 23.667.
    - Trong 150 dòng pool B: giữ 110, thay 40 (v1 rank 111–150 ra; 26 Fabaceae và 14 Asteraceae vào).
    - 32 dòng đầu có thêm 6 loài: *Glycine max* (10), *Artemisia annua* (14), *Phaseolus vulgaris* (15), *Pisum sativum* (19), *Glycyrrhiza glabra* (23), *Sophora flavescens* (27).
    - v1 chưa có dòng nào được ghi, nên không mất dữ liệu. Muốn sinh lại v1 thì dùng code ở commit `4bdd03e`; đã kiểm code đó cho ra đúng các loài và thứ tự của v1.
- **Không hiện tên Wikidata**, để bộ ghi từ sách dùng được làm chuẩn đánh giá không thiên lệch.
- Quy tắc chọn pilot (2026-12-28, thay quy tắc dựa vào `in_book`): 48 loài đầu tiên của pool A và 32 loài đầu tiên của pool B, tính theo rank, trong số loài thấy ghi nhận ở Việt Nam. Vì vậy câu "được bảo đảm nhờ bước lọc `in_book = y`" ở trên không còn đúng: phải báo cáo riêng loài nào có trong sách.
- Hướng dẫn ở [annotation/BOOK_NAMES_GUIDE.md](annotation/BOOK_NAMES_GUIDE.md). Giới hạn: chỉ một người ghi.

### P2d (phần không phụ thuộc vào việc ghi sách) — GBIF backbone

#### Bảng v2 — snapshot `gbif-pilot-20261220` (bản đang dùng)

- Tạo bởi `gbif_taxa fetch --snapshot gbif-pilot-20261220 --reuse-from gbif-pilot-20261214`, rồi `analyze`. Kết quả nằm ở `data/profiles/` và `data/derived/`.
- 599 response: 519 chép nguyên byte từ snapshot cũ (manifest giữ thời điểm lấy gốc và ghi `reusedFrom`), 80 lấy mới.
- Kiểm tra hai lần lấy có cùng backbone không:
  - bản ghi backbone lấy lại có DOI, `pubDate` (2023-08-28) và `modified` như cũ; code từ chối dùng lại nếu khác;
  - cả 39 bản ghi loài mới đều mang `datasetKey` của backbone này;
  - gọi lại 2 request cũ của *E. hirta* cho các trường chính giống hệt. Đây chỉ là mẫu 2 request.

| | v1 (300 loài) | v2 (300 loài) |
|---|---|---|
| `agree` / `matchOnly` (chấp nhận) | 277 / 7 = 284 | 278 / 7 = **285** |
| `conflict` / `lotusOnly` / `unresolved` (review) | 6 / 8 / 2 = 16 | 5 / 7 / 3 = **15** |
| Map VHO: loài / chi / họ / không map | 1 / 143 / 138 / 2 | 1 / 143 / 141 / 0 |
| Mapping bị từ chối vì khác họ | 0 | 0 |

- 260 loài chung có kết quả giống hệt nhau giữa hai bản. Hai loài không map được ở v1 (*Peganum harmala*, *Rehmannia glutinosa*) không còn trong v2.
- Trong 40 loài mới, 37 map ở bậc họ nhờ quy đổi tên (`compositae`, `leguminosae`), 3 cần review:
  - ***Artemisia annua*** (pool B rank 14, `conflict`): mã LOTUS trỏ tới *A. annua* **Pall.**, synonym của *A. gmelinii*. So tên chính xác ra *A. annua* **L.** (ACCEPTED). Cùng kiểu với *Euphorbia esula*: hai bản ghi đồng âm khác tác giả.
    - **Đây không phải lỗi xác định loài của LOTUS** (đối chiếu thêm ba nguồn ngày 2026-12-20). Trong cùng dòng LOTUS, mã NCBI và mã Open Tree đều chỉ đúng loài; chỉ mã GBIF trỏ vào bản đồng âm, và mã đó **trùng với mã GBIF trên Wikidata** (P846).

      | Loài | NCBI trong LOTUS | Open Tree trong LOTUS → mã GBIF của Open Tree | GBIF trong LOTUS = Wikidata P846 |
      |---|---|---|---|
      | *A. annua* | 35608 = *A. annua* L., 1753 | 637444 → 8373355 (*A. annua* L.) | 3121605 (*A. annua* Pall.) |
      | *E. esula* | 3993 = *E. esula* L., 1753 | 864028 → 8203538 | 3064250 (*E. esula* Kotschy) |

    - Khi viết bài: gọi đây là "một mã định danh ngoài trỏ vào bản ghi đồng âm, cả LOTUS và Wikidata cùng ghi", không viết "LOTUS sai". Trong bản 260413, mã đi từ Wikidata sang LOTUS (theo `lotus_exporter.py`, tra 2026-12-28).
  - *Astragalus membranaceus* (rank 125, `lotusOnly`): mã LOTUS là synonym của *A. mongholicus* Bunge, nhưng so tên strict chỉ ra tới chi.
  - *Cullen corylifolia* (rank 109, `unresolved`): LOTUS không có mã GBIF; so tên chỉ khớp gần đúng với *Cullen corylifolium* (L.) Medik.
- Cặp QID trùng accepted key: 11 theo mã thô, 6 sau khi phân giải. Cặp mới đã phân giải là *Matricaria chamomilla* / *Chamomilla recutita*.

#### Tên khác của 300 loài (2026-12-28)

Tạo bởi `python -m vietherb_enrichment.pilot_synonyms fetch|fetch-ncbi|analyze`. Kết quả: `data/annotation/pilot-synonyms-20261228.tsv`, một dòng cho mỗi loài.
- Hai nguồn: đồng nghĩa trong GBIF (280 phản hồi) và NCBI Taxonomy (279 loài có mã NCBI trong LOTUS). Tên chỉ có ở NCBI được đánh dấu `[NCBI]`.
- 274 trong 300 loài có ít nhất một tên khác.
- Tên có kèm tác giả, vì tên không tác giả dễ nhầm. Có 32 tên trùng chữ với tên của một dòng khác trong bảng; có khi là cùng loài, có khi không. Ví dụ *E. lathyris* Georgi là đồng nghĩa của *E. fischeriana*, không phải *E. lathyris* L.
- Hai nguồn có lúc khác nhau. *Euphorbia pilulifera* L. là tên cũ của *E. hirta* theo NCBI, còn GBIF xếp nó vào *E. parviflora*.
- Bảng này chỉ chứa tên khoa học, nên không ảnh hưởng tới việc ghi mù tên tiếng Việt.
- 15 loài chưa chốt được tên: đề xuất cho từng loài ở [TAXON_REVIEW_20261228.md](annotation/TAXON_REVIEW_20261228.md), chờ người dùng duyệt.

#### Bảng v1 — snapshot `gbif-pilot-20261214` (lịch sử)

Các số và phân tích từ đây tới hết mục P2d là của v1.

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
| *Euphorbia esula* | *E. esula* **Kotschy**, accepted là *E. esula* Kotschy ex Boiss. | Tra tên EXACT ra *E. esula* **L.** (ACCEPTED). Mã GBIF trong LOTUS trỏ vào **bản ghi đồng âm của tác giả khác**. Mã NCBI và Open Tree của LOTUS vẫn chỉ đúng *E. esula* L.; mã GBIF này trùng với Wikidata (xem mục v2) |
| *Cinnamomum cassia* | *C. cassia* **(L.) J.Presl** (tên gốc *Laurus cassia* L.); backbone coi là synonym của *Neolitsea cassia* | Backbone có **5** bản ghi mang tên *C. cassia*, **không bản nào ACCEPTED**: 4 synonym trỏ về 3 taxon khác nhau (*Neolitsea cassia* ×2, *C. burmanni*, *C. cassia* Nees ex Blume) và 1 DOUBTFUL. Vì vậy so tên strict chỉ ra bậc họ. LOTUS dùng tên này làm tên organism, còn backbone 2023 không có bản ghi ACCEPTED nào cho nó: các nguồn **xử lý tên này khác nhau**, chưa kết luận được LOTUS sai. Cần đối chiếu một nguồn thứ hai (POWO/WFO); tra POWO tự động không thành công. (Bản trước viết "và accepted *C. aromaticum* Nees" dễ hiểu nhầm: *C. aromaticum* Nees là một bản ghi ACCEPTED riêng, không bản *C. cassia* nào trỏ tới nó.) |
| *Piper methysticum* (kava) | *P. methysticum* **G.Forst.**: đúng tên của kava | Backbone 2023 chấp nhận *Macropiper methysticum* (G.Forst.) Hook. & Arn. Theo cách ghi tác giả "(G.Forst.)", tên này được lập từ *P. methysticum* G.Forst. ⇒ **cùng một loài, khác cách xếp chi**. **Không phải lỗi của LOTUS.** Lưu ý: bản ghi GBIF không có trường basionym và lại gắn nhãn HETEROTYPIC_SYNONYM, không khớp với suy luận trên (cùng tên gốc thì phải là homotypic). So tên strict chỉ ra bậc họ vì backbone có 3 bản ghi cùng tên (Roxb., L.fil., G.Forst.) |

- 6 mã LOTUS ở trạng thái DOUBTFUL trỏ vào bản ghi trùng tên:
  - 3 bản ghi **không có tác giả**: *Brassica rapa*, *Triticum aestivum*, *Prunus armeniaca*;
  - 3 bản ghi **ghi tác giả khác cách**: *Mallotus repandus* "(Rottler ex Willd.) Mull. Arg." so với "(Rottler) Müll.Arg."; *Tabernaemontana corymbosa* "Roxb., 1814" so với "Roxb. ex Wall."; *Valeriana jatamansi* "Jones ex Roxb." so với "Jones".
  - Tra tên chính xác ra bản ghi ACCEPTED có tác giả, và chính sách `matchOnly` chấp nhận các ca này. **Nhiều khả năng** là cùng loài, nhưng chưa kiểm bằng nguồn danh pháp. Bản trước viết "vẫn là cùng loài" là quá chắc.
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

**Map sang VHO** (chỉ tính 284 loài đã phân giải; theo tên loài, chi, họ của backbone, khớp chính xác chữ thường). Quy tắc đầy đủ nằm ở `gbif_taxa.map_to_vho` và được chép vào trường `vhoMappingPolicy` của profile:
- Từ 2026-12-20: **1 loài map ở bậc loài** (*Euphorbia hirta* → `euphorbia_hira`, qua `rdfs:label` của VHO), 143 ở bậc chi, 138 ở bậc họ, 2 không map được. Code cũ chỉ thử chi rồi đến họ, cho kết quả 144 / 138 / 2.
- Map ở bậc loài hoặc bậc chi chỉ được nhận khi class VHO nằm dưới cùng họ với bản ghi GBIF. Hai họ được so sau khi quy đổi tên theo ICN Điều 18.5. Nếu khác họ, mức đó bị từ chối và ghi vào cột `vho_refused` cùng trường `vhoMappingRefusals`, rồi code thử mức kế tiếp (đề xuất 2 của audit).
  - Lần chạy 2026-12-20: **không có ca nào bị từ chối**. Cả 143 loài map bậc chi đều có họ GBIF là Euphorbiaceae, trùng với họ của các chi VHO.
- Tên họ ở bậc họ cũng được quy đổi như vậy (VHO `compositae` khớp GBIF Asteraceae). Trong 300 loài của v1 không có loài nào thuộc Asteraceae hay Fabaceae, nên quy tắc này chỉ được dùng tới từ v2.
- *Peganum harmala* không map được vì GBIF xếp vào Tetradiclidaceae; *Rehmannia glutinosa* vì GBIF xếp vào Rehmanniaceae.
  - VHO không có hai họ này, nhưng có `zygophyllaceae`, `nitrariaceae`, `scrophulariaceae` và `orobanchaceae`. Theo hiểu biết của agent (chưa kiểm nguồn), đây là các họ mà hệ phân loại khác từng dùng cho hai chi này.
  - Vì vậy đây **có thể** là khác biệt về cách giới hạn họ giữa các hệ phân loại. Đây là diễn giải, chưa kiểm bằng nguồn thứ hai.
- Mọi mapping là `heuristic-candidate`.

**`euphorbia_hira` (VHO):** GBIF (strict=false) chỉ khớp tới chi *Euphorbia* (HIGHERRANK, DOUBTFUL). Các phương án khác có confidence 16, và *E. hirta* không nằm trong 5 phương án đầu. GBIF không giúp được ca này.
- Nhưng **bằng chứng có sẵn trong VHO**, mà bản trước bỏ sót (audit 2026-12-14): class này có `rdfs:label` "euphorbia hirta" và "cỏ sữa lá lớn". Local name `euphorbia_hira` lệch với nhãn của chính nó. Bản trước viết "vẫn chỉ là giả thuyết" là thấp hơn mức bằng chứng cho phép.
- ⇒ **Đã làm (2026-12-20):** `gbif_taxa.map_to_vho` map *E. hirta* (Q36177, pool A rank 1) → `euphorbia_hira` ở bậc loài. Method ghi `VHO rdfs:label "euphorbia hirta"@en`, trạng thái `heuristic-candidate`, IRI giữ nguyên. Tên Việt từ sách cho *E. hirta* sẽ là bằng chứng độc lập thứ hai.

### Kiểm tra database với file gốc (2026-12-28)

Plan v2 (300 loài, chưa phải pilot) đã nằm trong `vietherb-test`, chi tiết ở [KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md) §6. Để chắc chắn dữ liệu trong database đúng với nguồn, `tools/layer2_checks_20261228/compare_db_with_raw.py` đọc lại database bằng tài khoản chỉ đọc và so với file gốc. Script không dùng code nào của dự án.

| So với | Kết quả |
|---|---|
| LOTUS: chất, cây, bài báo | 75.118/75.118 bản ghi giống hệt; trạng thái, DOI và tên loài không lệch chỗ nào |
| Wikidata: tên tiếng Việt | 238/238 tên có trong phản hồi gốc |
| GBIF: nối loài và gắn vào VHO | 285/285 và 285/285; mọi class VHO đều có trong tầng 1 |
| LOTUS: mã GBIF của loài | 296/299. **Thiếu 3 mã**, giải thích bên dưới |

Ba mã thiếu là do LOTUS ghi hai mã GBIF cho cùng một loài, còn code chỉ giữ mã đầu tiên:
- *Euphorbia lathyris*: 3066965 và 3917809 (tên đồng nghĩa);
- *Euphorbia burmanni*: 3068433 và 4924295 (GBIF đã xóa năm 2016);
- *Datura inoxia*: 2928745 và 2928755 (tên được chấp nhận).

Không liên kết loài nào sai vì chuyện này. Trong toàn bộ LOTUS, 54 trên 27.543 thực vật có mã GBIF mang hai mã. Đã sửa trong plan mở rộng (`--extended`, đã import 2026-12-29; [KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md) mục 5b). Plan mặc định giữ nguyên để vẫn tái lập đúng snapshot đã import.

### Bài báo được dẫn có nêu đúng loài không? (2026-12-28)

Ở khoảng 5–6% bản ghi LOTUS của 300 loài, tiêu đề và tóm tắt của bài được dẫn chỉ nêu loài khác cùng chi. Riêng họ Thầu dầu là 12,6%. Đây là vấn đề của trích dẫn, chưa chắc là dữ kiện sai. Số liệu, cách kiểm lại và cách viết cho đúng ở [PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md). KG chưa đổi gì; benchmark nên lọc.

## 3. Các bước P2

| Bước | Việc | Trạng thái |
|---|---|---|
| P2a | Thu thập có checksum và manifest (`vietherb_enrichment.acquire`) | LOTUS frozen + metadata ✅ |
| P2b | Profile LOTUS: tải metadata phân loại, đếm Euphorbiaceae, ngữ nghĩa cột `manual_validation` | ✅ 2026-12-10 |
| P2c | Tên Việt từ Wikidata: SPARQL có phiên bản (query, response hash, UTC) | ✅ 2026-12-14 (Wikidata) |
| P2c-2 | Nguồn tên Việt thứ hai: (1) ScienceDB, (2) bảng ghi mù từ sách. Người dùng chốt làm cả hai (2026-12-14) | Đang làm: chờ người dùng tải ScienceDB và ghi sách |
| P2d | Chọn loài pilot và map sang chi/họ VHO (exact match tên khoa học cùng backbone GBIF; ghi method/confidence) | GBIF + mapping cho 300 loài ✅; đã chọn 80 loài pilot ✅ 2026-12-28 |
| P2e | Schema assertion-level provenance cho tầng 2, importer có test, tách khỏi tầng 1 | ✅ 2026-12-28: schema, builder và writer ([KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md)). Plan 300 loài đã import vào `vietherb-test` và qua kiểm tra với file gốc. Import lại khi có pilot thật |
