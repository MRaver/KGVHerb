# Hướng dẫn gán nhãn: tóm tắt có nói cây có chất không?

Bản nháp 2026-12-28, dùng cho nhóm V của benchmark. Còn chờ chốt hai điểm: ba nhãn dưới đây, và có được dùng tên đồng nghĩa của cây không ([BENCHMARK_DESIGN.md](../BENCHMARK_DESIGN.md), mục 6, câu 2 và 3). Làm thử 50 mục rồi sửa lại hướng dẫn này.

## 1. Việc cần làm

Mỗi dòng trong bảng có một chất (`compound`), một cây (`plant`), tiêu đề và tóm tắt của một bài báo. Với mỗi dòng, trả lời đúng một câu:

> **Tiêu đề hoặc tóm tắt này có nói cây đó chứa chất đó không?**

Ghi vào cột `answer` một trong ba nhãn: `có`, `không`, `không rõ`.

- Chỉ dựa vào tiêu đề và tóm tắt trong dòng đó. Không tìm đọc thêm, không dùng kiến thức riêng, kể cả khi biết chắc cây có chất đó.
- Được dùng từ điển. Nếu tóm tắt gọi cây bằng tên khoa học khác, cột `plant_in_text` ghi sẵn tên đó. Cột này trống mà không thấy tên cây trong bài thì bài nói về cây khác.
- Hai người làm riêng, không hỏi nhau cho tới khi cả hai xong.
- Phân vân thì ghi `không rõ`. Cặp đó chỉ bị bỏ khỏi bộ câu, không ai bị tính là sai.
- Mỗi mục dài trung bình khoảng 160 từ tiếng Anh.

## 2. Ba nhãn

**`có`**: tóm tắt nói rõ đã tìm thấy, phân lập hoặc đo được chất trong cây. Tính cả:
- mọi bộ phận và mọi giống của cây;
- tế bào, mô hoặc rễ nuôi cấy của chính cây đó;
- cây được gọi bằng tên đồng nghĩa, hoặc bằng tên thường chỉ đúng loài đó (*tomato* là *Solanum lycopersicum*).

**`không`**: tóm tắt nhắc tới chất, nhưng với vai trò khác:
- thuốc thử, thuốc đối chứng, đơn vị quy đổi, hoặc thứ đo được ở người, chuột, tế bào động vật;
- thứ người thí nghiệm cho vào: hormone, chất kích thích, đường trong môi trường nuôi;
- chất của cây khác trong cùng bài, hoặc cả bài chỉ nói về loài khác, kể cả loài cùng chi;
- chất mang ra so sánh;
- cây chỉ có este, glycoside hoặc dẫn xuất của chất, và tóm tắt không nói có chính chất đó.

**`không rõ`**: tóm tắt gợi ý nhưng không nói thẳng:
- chỉ nói enzym hoặc gen của cây tạo ra hay biến đổi chất, dù ở trong cây, trong ống nghiệm hay trong vi khuẩn;
- có nhiều cây và nhiều chất, không nói chất nào của cây nào;
- chỉ nêu tên chi hoặc tên vị thuốc, không nêu loài;
- chỉ thấy chất sau khi cho cây hấp thụ một chất khác, hoặc chỉ ở cây chuyển gen;
- chất có trong sản phẩm đã chế biến hoặc lên men, hoặc chỉ sinh ra khi thủy phân;
- tên chất được dùng như tên cả nhóm ("an acetophenone"), hoặc chỉ nằm trong danh sách từ khóa.

## 3. Ví dụ thật

Chữ trong ngoặc kép là nguyên văn. Các bài này sẽ không xuất hiện trong danh sách cần gán.

| Nhãn | Cây | Chất | Vì sao | Chữ trong bài | DOI |
|---|---|---|---|---|---|
| `có` | *Azadirachta indica* | Germacrene B | Đo được trong tinh dầu của cây | "germacrene-B (20.3%)" | [10.1080/0972060x.2010.10643835](https://doi.org/10.1080/0972060x.2010.10643835) |
| `có` | *Salvia officinalis* | Carnosic Acid | Chỉ có tiêu đề, nhưng tiêu đề nói rõ | "determination of carnosic acid and carnosol in" | [10.1016/0021-9673(94)80582-2](https://doi.org/10.1016/0021-9673%2894%2980582-2) |
| `có` | *Zingiber officinale* | 1,8-Cineole | Câu có "respectively": nhóm chất thứ hai là của cây thứ hai | "1,8-cineole, neral and geranial" | [10.1016/j.phytochem.2009.03.012](https://doi.org/10.1016/j.phytochem.2009.03.012) |
| `có` | *Morus alba* | Kuwanon C | Tóm tắt gọi cây bằng tên đồng nghĩa *Morus lhou* | "isolated from the root bark of Morus lhou" | [10.1021/jf200423g](https://doi.org/10.1021/jf200423g) |
| `có` | *Catharanthus roseus* | 2,3-Dihydroxybenzoic Acid | Tế bào nuôi cấy của chính cây đó tự tạo ra | "isolated and identified as 2,3-dihydroxybenzoic acid" | [10.1007/bf00233788](https://doi.org/10.1007/bf00233788) |
| `không` | *Allium sativum* | ABTS | Thuốc thử của phép đo chống oxy hóa | "free radical scavenging (DPPH" | [10.1515/pjfns-2017-0005](https://doi.org/10.1515/pjfns-2017-0005) |
| `không` | *Hypericum perforatum* | Gallic Acid | Chỉ là đơn vị quy đổi kết quả | "gallic acid equivalents (GAE)" | [10.1021/jf010697n](https://doi.org/10.1021/jf010697n) |
| `không` | *Panax ginseng* | Mannitol | Đường trong môi trường nuôi cấy, do người thí nghiệm cho vào | "mannitol did not show this effect" | [10.1055/s-2006-959438](https://doi.org/10.1055/s-2006-959438) |
| `không` | *Catharanthus roseus* | Nicotine | Cho vào tế bào; tóm tắt nói rõ không phải chất của cây | "not endogenous to Catharanthus" | [10.1104/pp.87.2.402](https://doi.org/10.1104/pp.87.2.402) |
| `không` | *Salvia miltiorrhiza* | Horminone | Là chất của cây khác trong cùng bài (*Salvia deserta*) | "These differed from the constituents of roots of S. miltiorhiza" | [10.1248/cpb.46.107](https://doi.org/10.1248/cpb.46.107) |
| `không` | *Glycyrrhiza glabra* | (-)-Kanzonol F | Cả bài chỉ nói về loài khác cùng chi (*Glycyrrhiza uralensis*) | "were isolated from Glycyrrhiza uralensis" | [10.3987/com-93-6486](https://doi.org/10.3987/com-93-6486) |
| `không` | *Euphorbia lathyris* | Ingenol | Cây có este của ingenol, không nói có chính ingenol | "They are esters of several polyols" | [10.1002/pca.592](https://doi.org/10.1002/pca.592) |
| `không` | *Sophora flavescens* | (+-)-Naringenin | Chất mang ra so sánh hoạt tính | "flavonoids without side chains (hesperetin, naringenin" | [10.1055/s-2004-815545](https://doi.org/10.1055/s-2004-815545) |
| `không rõ` | *Salvia officinalis* | (-)-cis-Sabinol | Chỉ nói enzym của cây biến đổi chất này | "oxidations of (+)-borneol to (+)-camphor, and of (+)-cis-sabinol" | [10.1016/0003-9861(87)90346-8](https://doi.org/10.1016/0003-9861%2887%2990346-8) |
| `không rõ` | *Tripterygium wilfordii* | Isoquercitrin | Enzym của cây tạo ra chất này trong vi khuẩn | "heterologous expression in E. coli" | [10.1080/10286020.2019.1642330](https://doi.org/10.1080/10286020.2019.1642330) |
| `không rõ` | *Azadirachta indica* | Esculin | Tám chất từ ba cây, không nói chất nào của cây nào | "isolated from three Nigerian medicinal plants" | [10.1080/15287398409530517](https://doi.org/10.1080/15287398409530517) |
| `không rõ` | *Camellia sinensis* | Xanthine | Chỉ thấy sau khi cho lá cây hấp thụ một chất khác | "converted [8-(14)C]theophylline into" | [10.1016/s0304-4165(97)00045-7](https://doi.org/10.1016/s0304-4165%2897%2900045-7) |
| `không rõ` | *Nicotiana tabacum* | Pterostilbene | Chỉ có ở cây được chuyển gen của cây khác | "in tobacco plants and its effects on the accumulation of pterostilbene" | [10.1007/s00709-011-0335-9](https://doi.org/10.1007/s00709-011-0335-9) |
| `không rõ` | *Humulus lupulus* | Isocohumulone | Có trong sản phẩm đã qua chế biến | "from isomerised extracts of Humulus lupulus" | [10.1002/pca.991](https://doi.org/10.1002/pca.991) |
| `không rõ` | *Mallotus japonicus* | Acetophenone | Tên chất được dùng như tên nhóm chất | "an isolated new acetophenone" | [10.1248/cpb.38.1624](https://doi.org/10.1248/cpb.38.1624) |

## 4. Từ tiếng Anh hay gặp

| Thấy chữ | Thường nghĩa là |
|---|---|
| isolated from, constituents of, identified in, detected in, contains, major component | tìm thấy trong cây: `có` |
| treated with, supplemented with, elicited with, administered, fed, …-induced | thứ được cho vào: `không` |
| equivalents (GAE, TE), scavenging, assay, positive control | phép thử: `không` |
| esters of, derivatives of | chỉ có dẫn xuất: `không` |
| catalyzes, converts, …transferase, biosynthetic pathway, precursor | enzym hoặc chất trung gian: `không rõ` |
| transgenic, overexpressing, expressed in *E. coli* / yeast | gen chuyển sang sinh vật khác: `không rõ` |
| "A and B … X and Y, respectively" | ghép theo thứ tự: X của A, Y của B |

Bảng này chỉ để gợi ý. Cả câu văn mới quyết định nhãn, không phải một từ.

## 5. Làm với file

1. Rút danh sách (chủ dự án chạy một lần):

   ```powershell
   $env:PYTHONPATH='src'
   .\venv\Scripts\python.exe -B -m vietherb_benchmark.text_pairs sample --part trial --id doc-thu --sizes 10 34 6 --seed 7
   ```

   Lệnh tạo hai file trong `.tmp`. `doc-thu-sheet.csv` là bảng để đọc, mỗi người một bản sao. `doc-thu-key.csv` cho biết cặp nào thuộc loại nào: **không ai mở file này** trước khi cả hai làm xong. `--part trial` chỉ lấy các loài gần như chắc không vào pilot, nên làm thử được ngay mà không tốn câu nào của tập test.
2. Mở bảng bằng Excel, chỉ sửa cột `answer` và `note`, lưu lại dạng CSV UTF-8.
3. So hai bảng:

   ```powershell
   .\venv\Scripts\python.exe -B -m vietherb_benchmark.text_pairs agree --sheets .tmp\nguoi-1.csv .tmp\nguoi-2.csv --key .tmp\doc-thu-key.csv
   ```

   Lệnh in ra độ đồng thuận (Cohen's κ), các mục lệch nhau và các mục được giữ. Ghi sai chữ nhãn thì lệnh báo lỗi và chỉ ra mục đó.
4. Với 50 mục làm thử: hai người cùng xem các mục lệch, chỗ nào hướng dẫn chưa rõ thì sửa hướng dẫn. **Không sửa nhãn đã ghi** để κ đẹp hơn.

Bảng có nguyên văn tóm tắt của nhà xuất bản. Chỉ gửi riêng cho người gán nhãn, không đưa lên GitHub.
