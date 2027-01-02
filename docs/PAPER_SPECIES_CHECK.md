# Bài báo được dẫn có nêu đúng loài không?

Cập nhật: 2026-12-28. Đo trên 300 loài của bảng ghi sách v2, dữ liệu LOTUS 260413. Phân loại tự động; một người đã đọc một mẫu ngẫu nhiên 100 cặp (mục 7).

## 1. Kết luận

Mỗi bản ghi của LOTUS nói: chất C có trong cây T, theo bài báo P.

- Ở khoảng **5–6% bản ghi**, tiêu đề và tóm tắt của bài P chỉ nêu loài khác cùng chi, không nêu cây T.
- Đây là vấn đề của **trích dẫn**, chưa chắc là dữ kiện sai. Chất C vẫn có thể có trong cây T, nhưng bài P không phải bằng chứng cho điều đó.
- Kết quả không mâu thuẫn với bài báo LOTUS. Họ chấm tay 100 cặp và thấy 97 cặp đúng (khoảng tin cậy 95% là 91,5–99,0%, mình tính).
- **Đề xuất:** benchmark chỉ dùng bản ghi mà bài báo có nêu đúng loài. Vẫn còn khoảng 13.000 cặp chất–cây cho 80 loài đầu bảng.

## 2. Cách đo và kết quả

1. Lấy tiêu đề và tóm tắt của 11.524 DOI từ OpenAlex. Các DOI này thuộc 11.530 bài mà LOTUS dẫn cho 300 loài.
2. Tìm tên loài trong văn bản. Tên đồng nghĩa lấy từ GBIF và NCBI. Sai khác nhỏ về chính tả vẫn tính là đúng loài.
3. Xếp từng cặp (cây, bài báo) vào một trong bốn loại:

| Loại (mã trong file) | Cặp cây–bài | Bản ghi |
|---|---|---|
| Nêu đúng loài (`own`) | 7.856 (54,5%) | 50.084 (66,7%) |
| **Chỉ nêu loài khác cùng chi** (`other`) | **1.690 (11,7%)** | **4.493 (6,0%)** |
| Không nêu loài nào của chi (`none`) | 4.625 (32,1%) | 19.000 (25,3%) |
| Không lấy được tiêu đề (`noText`) | 233 (1,6%) | 1.541 (2,1%) |
| Tổng | 14.404 | 75.118 |

- Bỏ 15 loài chưa chốt được tên khoa học thì tỷ lệ bản ghi "loài khác" là 5,1% (3.592/70.822). Vì vậy mình ghi "5–6%".
- Theo việc loài có ở Việt Nam hay không ([vietnam-presence](../data/derived/vietnam-presence-20261228.tsv)): 164 loài có ở Việt Nam thì 4,0% bản ghi "loài khác" (2.209/54.739), và 121 trong 164 loài có ít nhất một cặp như vậy. 121 loài không thấy ghi nhận: 8,6% (1.383/16.083). 15 loài chưa xác định: 21,0% (901/4.296).
- Họ Thầu dầu bị nhiều hơn: 12,6% bản ghi (802/6.363). Các họ khác: 5,4% (3.691/68.755).
- Nhóm "không nêu loài nào" chưa nói lên điều gì. Bài có thể chỉ ghi tên chi, ghi tên thường, hoặc chỉ nói về chất.

**Ví dụ**
- [10.1021/np900305j](https://doi.org/10.1021/np900305j) có tiêu đề "Chemical Constituents of the Roots of *Euphorbia micractina*". LOTUS gắn bài này với 31 loài *Euphorbia* trong bảng của mình.
- *Euphorbia fischeri* (A-50): cả 11 bài được dẫn đều có tiêu đề về *Euphorbia fischeriana*, một loài khác.
- [10.3390/molecules23112761](https://doi.org/10.3390/molecules23112761) nghiên cứu *Vitis rotundifolia* nhưng được dẫn cho *V. vinifera*. Trong bài, tác giả viết rằng chất này **từng** được phân lập từ *V. vinifera* và dẫn một bài khác. Dữ kiện đúng, chỉ là trích dẫn chưa tới nguồn gốc.

## 3. Đã kiểm lại thế nào

| Nghi ngờ | Cách kiểm | Kết quả |
|---|---|---|
| OpenAlex gắn nhầm tiêu đề, hoặc loài chỉ được nêu trong toàn văn | Tìm tên loài trong toàn văn mở ở Europe PMC: 37 cặp "loài khác", và 149 cặp "đúng loài" để đối chứng | Đối chứng: tìm thấy 149/149. Trong 37 cặp: 19 không nêu loài ở đâu cả, 2 chỉ nêu trong danh mục tham khảo, 11 chỉ nhắc qua, **5 có nghiên cứu loài đó thật** (cùng một bài về 22 kiểu gen *Citrus*) |
| Nhiều bài chỉ có tiêu đề trong OpenAlex, còn tóm tắt thì nêu đúng loài | Đọc thêm tóm tắt từ Europe PMC: số cặp có tóm tắt tăng từ 6.989 lên 9.566 | Gần như không đổi: 6,1% bản ghi thay vì 6,0%. Chỉ 4 trong 1.690 cặp chuyển sang "đúng loài" |
| Bài gọi cây bằng tên thường (*tomato*, *onion*) thay vì tên khoa học | Tìm tên tiếng Anh thông dụng của loài được ghi trong 1.690 cặp "loài khác" | Có ở 57 cặp (340 bản ghi), nhiều ca trong đó vẫn là tên của loài khác. Bỏ hết 57 cặp thì tỷ lệ còn 5,5% |
| Lỗi do bước xuất file từ Wikidata | Hỏi thẳng Wikidata 100 bản ghi "loài khác" và 100 bản ghi "đúng loài" | 200/200 phát biểu trên Wikidata dẫn đúng bài báo đó |
| Do người khác thêm vào Wikidata sau này | So với bản LOTUS đầu tiên (12/2021) và bản 01/2023 | Không phải. 71% bản ghi đã có từ bản đầu. Tỷ lệ "loài khác" gần như nhau: 8,0% ở bản ghi có từ 2021, 8,7% ở bản ghi thêm đến 2023, 8,5% ở bản ghi thêm sau đó (tính trên các bản ghi có nêu loài) |
| LOTUS bỏ sót loài thật của bài | Tìm loài mà bài nêu trong các dòng khác của cùng bài đó | Không bỏ sót: 1.516/1.690 cặp (90%) có dòng đúng. Dòng lệch phần lớn là dòng **thừa** bên cạnh dòng đúng |

## 4. Dấu hiệu nhận ra mà không cần đọc bài

Đếm xem LOTUS liệt kê bao nhiêu loài cho cùng một chất và cùng một bài:

| Số loài | Bản ghi | "Loài khác" trong số bản ghi có nêu loài |
|---|---|---|
| 1 | 56.505 | 2,0% |
| 2 | 8.672 | 22,6% |
| 3 | 3.153 | 29,3% |
| 4–5 | 2.697 | 52,3% |
| 6–10 | 2.179 | 71,9% |
| 11–20 | 881 | 76,4% |
| Trên 20 | 1.031 | 93,7% |

Dấu hiệu này không cần tải bài báo nào, nên có thể thử cho toàn bộ LOTUS. Mình mới đo trên 300 loài này.

## 5. Tên đồng nghĩa cũng có thể gây nhầm

967 cặp được xếp "đúng loài" chỉ nhờ tên đồng nghĩa. Tên không kèm tác giả có thể chỉ nhiều loài. Ví dụ, GBIF ghi *Astragalus membranaceus* là đồng nghĩa của cả *A. mongholicus* lẫn *A. trimestris*. Vì vậy 35 bài viết *A. membranaceus* bị tính là "đúng loài" cho *A. trimestris*, dù không bài nào viết tên *A. trimestris*.

Mình tra GBIF cho 151 tên đồng nghĩa đó:

| Cặp "đúng loài" nhờ | Cặp cây–bài | Bản ghi |
|---|---|---|
| Chính tên ghi trong LOTUS | 6.889 | 44.770 |
| Đồng nghĩa chỉ của loài này | 541 | 3.205 |
| **Đồng nghĩa mà GBIF ghi cho cả loài khác** | 389 | 2.008 |
| Chưa xác định được | 37 | 101 |

Không phải ca nào trong 389 cặp cũng sai: *Lycopersicon esculentum* vẫn là *Solanum lycopersicum* (B-6). Danh sách ở [ambiguous_synonyms.tsv](../tools/paper_species_checks_20261228/ambiguous_synonyms.tsv); 16 dòng đầu của nhóm này chiếm phần lớn số bài.

## 6. Dùng cho dự án (đề xuất, chờ bạn quyết)

1. **Lọc dữ liệu cho benchmark.** Chỉ lấy bản ghi có bài nêu tên trong LOTUS, hoặc nêu một đồng nghĩa chỉ của loài đó.

   | Cặp chất–cây | 300 loài | 80 loài đầu bảng |
   |---|---|---|
   | Trước khi lọc | 46.163 | 18.617 |
   | Còn bài nêu đúng loài | 34.331 (287 loài) | 13.410 (77 loài) |
   | Bỏ thêm đồng nghĩa mơ hồ | **32.910 (280 loài)** | **13.006 (74 loài)** |

2. **Dùng làm câu bẫy cho benchmark, và đo luôn độ chính xác của phép phân loại.** Danh sách đọc của nhóm V trộn cả các cặp loại này, không cho người chấm biết cặp nào thuộc loại nào ([BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md), mục 5, câu V2).
3. **Không sửa KG.** Dữ liệu gốc giữ nguyên với trạng thái "nguồn khẳng định". Nếu cần, lưu kết quả kiểm này thành một loại chứng cứ dẫn xuất riêng; phần này chưa thiết kế.
4. **Có thể là một đóng góp phụ của bài báo:** cách kiểm trích dẫn của một cơ sở dữ liệu hóa thực vật, kèm dấu hiệu ở mục 4. Cần hỏi thầy, và cần người đọc một mẫu ngẫu nhiên trước khi công bố con số nào.
   - Tìm nhanh trên web ngày 2026-12-28 (3 truy vấn) chưa thấy ai đo điều này cho LOTUS. Như vậy chưa đủ để nói là mới.
   - Cách làm tương tự đã có ở cơ sở dữ liệu khác: [Keseler 2014](https://doi.org/10.1093/database/bau058) và [Bouadjenek 2017](https://doi.org/10.1093/database/bax021). Hai bài này đã thêm vào [danh sách đọc](literature/README.md).

## 7. Mẫu ngẫu nhiên có người đọc (viết ngày 2027-01-02, trước khi rút và trước khi đọc)

**Vì sao cần.** Số ở mục 2 do code đếm. Người dùng đã đọc 107 mục của nhóm S, trong đó 45 mục thuộc loại "loài khác" (39 `không`, 5 `không rõ`, 1 `có`) và 57 mục thuộc loại "đúng loài" (2 `không`, 1 `không rõ`, 54 `có`). Nhưng 107 mục đó chọn theo câu hỏi, không ngẫu nhiên, nên không suy được cho 14.404 cặp.

**Rút mẫu.** `vietherb_benchmark.citation_sample draw`, seed 20270102:
- 40 cặp từ 1.690 cặp `other` và 60 cặp từ 7.855 cặp `own` (7.856 dòng; một bài có hai mã Wikidata nên gộp làm một). Trong mỗi loại, mọi cặp có cơ hội như nhau. Loại `own` lấy nhiều hơn vì nó lớn, nên sai số của nó ảnh hưởng nhiều hơn đến con số chung.
- Cặp nào đã đọc ở nhóm S mà được rút lại thì giữ nhãn đã khóa, không đọc lần nữa.
- Không lấy `none` và `noText`: văn bản không cho biết bài làm trên cây nào. Tỷ lệ tính ra vì vậy chỉ nói về 9.545 cặp mà văn bản có nêu loài.
- Các cặp trộn lẫn. Người đọc không biết cặp nào thuộc loại nào, và cột loại nằm ở file riêng.

**Đã rút lúc 00:42 ngày 2027-01-02:** 100 cặp, trong đó 3 cặp đã đọc ở nhóm S, còn 97 mục phải đọc (96 bài, 76 cây, 28 mục chỉ có tiêu đề). SHA-256 của file ghi loại từng cặp bắt đầu bằng `23a501bf80074f8f`. Bảng đọc và bản dịch nằm ở `nhan/`, không commit. Bản dịch do Claude viết, dịch sát phần nói về cây và dịch gọn phần công thức hóa học.

**Đã đọc xong và khóa nhãn lúc 01:21 ngày 2027-01-02, trước khi chấm:** 97 mục, 56 `có`, 41 `không`, 0 `không rõ`. SHA-256 của bảng nhãn bắt đầu bằng `aecdcb2b240f0a34`. Cách rút và cách tính ở trên nằm trong commit `70e0726` (00:46, trên máy); commit này chưa được đẩy lên GitHub trước khi đọc, nên mốc 00:46 chỉ dựa vào đồng hồ của máy.

**Đọc.** Quy tắc giống hệt bảng trích dẫn nhầm trong [SOURCE_LABEL_GUIDE.md](annotation/SOURCE_LABEL_GUIDE.md). Người đọc xem tiêu đề và tóm tắt, không xem toàn văn.

**Tính, và sẽ báo cáo đủ dù kết quả ra sao:**
- Tỷ lệ `không` trong loại `other`: code nghi thì đúng bao nhiêu phần. Khoảng tin cậy 95% Wilson.
- Tỷ lệ `không` trong loại `own`: code bỏ sót bao nhiêu phần. Khoảng tin cậy 95% Wilson.
- Tỷ lệ chung trên 9.545 cặp, cân theo cỡ hai loại, khoảng tin cậy MOVER.
- Mỗi số tính ba cách: bỏ `không rõ`; coi `không rõ` là `không`; coi `không rõ` là `có`. Số chính là cách bỏ `không rõ`.
- Nhãn khóa bằng SHA-256 trước khi chấm. Không rút lại mẫu khác, không đọc thêm vì kết quả chưa đẹp.

**Cỡ mẫu nhỏ.** Ví dụ 2/60 mục `không` ở loại `own` thì khoảng tin cậy là 0,9–11,4%. Mẫu này cho biết độ lớn, không cho con số chính xác.

**Kết quả** (chấm lúc 01:22 ngày 2027-01-02, không có nhãn `không rõ` nên ba cách tính ra cùng số):

| Cách tính | Code nghi, người đọc chọn `không` | Code cho là đúng cây, người đọc chọn `không` | Chung trên 9.545 cặp có nêu loài |
|---|---|---|---|
| **Nhãn đã khóa (số chính)** | 40/40 = 100% (91,2–100) | 4/60 = 6,7% (2,6–15,9) | **23,2% (19,5–30,8)** |
| Theo tên của Kew (tính thêm **sau khi** đã thấy kết quả) | 38/40 = 95,0% (83,5–98,6) | 2/60 = 3,3% (0,9–11,4) | 19,6% (16,7–26,2) |

- Nói gọn: trong các cặp mà văn bản có nêu loài, khoảng **một phần năm** dẫn tới bài về cây khác. Code gần như không nghi oan, và bỏ sót thêm một ít.
- **Vì sao có dòng thứ hai.** Người đọc hỏi bằng chứng cho các tên đồng nghĩa. Mình tra lại từng tên ở danh lục của Kew (WCVP, bản trên GBIF), GBIF và NCBI. Bốn nhãn `không` trong mẫu này không khớp với Kew: một tên chỉ khác đuôi chữ (Kew chỉ có cách viết đúng luật đặt tên; cách viết trong bài thì NCBI ghi là tên khác của cùng cây), một tên đồng nghĩa, một cặp *Citrus* mà Kew gộp làm một, và một bài về hai phân loài của cây được hỏi. Trang đọc đã không báo các tên đó cho người đọc, vì nó chỉ báo tên đồng nghĩa mà GBIF ghi cho một loài duy nhất. Đây là lỗi của cách chuẩn bị bảng. Nhãn giữ nguyên như đã khóa.
- **11 tên đồng nghĩa mà trang đọc đã báo là cùng cây** (ở cả ba bảng 107, 230 và 97 mục) đều được Kew xác nhận. NCBI để riêng ba tên trong số đó.
- Với mọi mục mà văn bản không có tên cây được hỏi (171 mục của ba bảng), mình dò thêm mọi tên đồng nghĩa của Kew. Ở hai bảng 107 và 230 mục, không tìm thấy tên đồng nghĩa nào bị bỏ sót, nên điểm chính thức không bị ảnh hưởng.
- Một tên có thể chỉ nhiều cây. *Croton oblongifolius* là tên cũ của ba loài, tùy tác giả đặt tên. LOTUS gắn một bài của nhóm tác giả Thái Lan với *Chrozophora oblongifolia*, loài mà theo Kew không mọc ở Thái Lan.
- **Giới hạn:** người đọc chỉ xem tiêu đề và tóm tắt (12 trong 40 cặp bị nghi chỉ có tiêu đề). Bài vẫn có thể nghiên cứu cây đó trong toàn văn, như 5 trong 37 cặp ở mục 3. Một người đọc.

## 8. Viết thế nào cho đúng

- **Được viết:** "tiêu đề và tóm tắt của bài được dẫn không nêu loài được ghi"; "trích dẫn này không đỡ cho bản ghi".
- **Không viết:** "LOTUS sai", "6% dữ liệu sai", "chất này không có trong cây đó".
- **Vì sao các cặp này lọt qua bộ lọc của LOTUS:** phần Methods của họ viết rằng bộ lọc kiểm **tên chi** trong tiêu đề. Tài liệu có sẵn DOI được miễn bước này, trừ nguồn COCONUT. Một bài về loài khác cùng chi vì vậy vẫn qua được. Tác giả cũng viết rằng bước nối tài liệu ban đầu chưa đạt, nên họ mới thêm bộ lọc.
- **Vì sao các cặp này xuất hiện từ đầu thì chưa biết.** Có hai kiểu nhìn thấy được: hai tên gần giống nhau (*fischeri* và *fischeriana*), và một bài bị gắn cho nhiều loài cùng chi. Mình đã thử giả thuyết "mọi chất bị ghép với mọi loài trong chi"; dữ liệu không ủng hộ.

## 9. Giới hạn

- Số ở mục 2 dựa trên khớp chuỗi trong tiêu đề và tóm tắt, không phải đọc toàn văn.
- 16 cặp có loài xuất hiện trong toàn văn do Claude đọc, cần người kiểm lại: [fulltext_reading.tsv](../tools/paper_species_checks_20261228/fulltext_reading.tsv).
- 37 cặp có toàn văn mở không phải mẫu ngẫu nhiên. Không được suy từ 32/37 ra tỷ lệ cho toàn bộ.
- Thiếu tên đồng nghĩa có thể đẩy một cặp sang "loài khác". Ví dụ *Citrus decumana* là đồng nghĩa của *C. maxima*, nhưng danh sách của *C. grandis* không có tên này, vì dòng đó chưa chốt được mã GBIF.
- *Cullen corylifolia* (B-109) không có bài nào nêu tên, vì LOTUS không có mã GBIF hay NCBI của nó để tra đồng nghĩa. Đây là cùng loài với B-101.
- 300 loài này được nghiên cứu nhiều nhất trong LOTUS, nên tỷ lệ có thể khác ở loài ít được nghiên cứu.

## 10. Tái lập

```powershell
$env:PYTHONPATH='src'
.\venv\Scripts\python.exe -B -m vietherb_benchmark.paper_species analyze --id pilot-papers-20261228
.\venv\Scripts\python.exe -B tools\paper_species_checks_20261228\first_seen.py           # có từ bản LOTUS nào
.\venv\Scripts\python.exe -B tools\paper_species_checks_20261228\extra_rows.py           # loài thật có được liệt kê không
.\venv\Scripts\python.exe -B tools\paper_species_checks_20261228\common_names.py         # tên thường tiếng Anh
.\venv\Scripts\python.exe -B tools\paper_species_checks_20261228\both_sources.py         # thêm tóm tắt của Europe PMC
.\venv\Scripts\python.exe -B tools\paper_species_checks_20261228\ambiguous_synonyms.py   # cần mạng
.\venv\Scripts\python.exe -B tools\paper_species_checks_20261228\wikidata_check.py       # cần mạng
.\venv\Scripts\python.exe -B tools\paper_species_checks_20261228\fulltext_check.py       # cần mạng, khoảng 4 phút
```

- Từng cặp cây–bài: `data/derived/pilot-papers-20261228.tsv`. Số tổng hợp: `data/profiles/pilot-papers-20261228.json`.
- Manifest `data/manifests/pilot-papers-20261228.json` ghi SHA-256 của 231 phản hồi OpenAlex. Tóm tắt nằm ở `data/raw/papers/`, không commit.
- Hai bản LOTUS cũ: `vietherb_enrichment.acquire lotus-frozen-211220` và `lotus-frozen-230106`.
