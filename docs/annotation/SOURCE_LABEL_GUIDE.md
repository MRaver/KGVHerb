# Hướng dẫn gán nhãn: tóm tắt có nói cây có chất không?

Bản nháp 2026-12-28, dùng cho nhóm V của benchmark. Hai điểm đã quyết tạm, người dùng có thể đổi: dùng ba nhãn dưới đây, và được dùng tên đồng nghĩa của cây ([BENCHMARK_DESIGN.md](../BENCHMARK_DESIGN.md), mục 6, câu 2 và 3). Đã sửa sau 70 mục làm thử ngày 2026-12-28 và 20 mục ngày 2026-12-29.

**Dành cho người đọc thứ hai** (cần đọc được tiếng Anh, không cần học Dược):
1. Đọc mục 1 và 2 bên dưới, xem qua các ví dụ ở mục 3. Khoảng 15 phút.
2. Bấm đúp `nguoi-2-tap.bat`: 10 mục để tập. Xong thì hỏi người đọc thứ nhất về chỗ nào chưa hiểu trong **quy tắc**.
3. Bấm đúp `nguoi-2-doc.bat`: bảng thật. Từ lúc này không hỏi nhau về mục nào, không xem nhãn của nhau, không hỏi AI. Làm **ít nhất 46 mục**, theo đúng thứ tự trên trang. Các mục đã xáo ngẫu nhiên nên dừng ở đâu cũng được, càng nhiều càng tốt.
4. Báo lại đã làm tới mục nào. Hai người chỉ ngồi so các mục lệch khi cả hai đã xong.

## 1. Việc cần làm

Mỗi dòng trong bảng có một chất (`compound`), một cây (`plant`), tiêu đề và tóm tắt của một bài báo. Với mỗi dòng, trả lời đúng một câu:

> **Tiêu đề hoặc tóm tắt này có nói cây đó chứa chất đó không?**

Ghi vào cột `answer` một trong ba nhãn: `có`, `không`, `không rõ`.

- Chỉ dựa vào tiêu đề và tóm tắt trong dòng đó. Không tìm đọc thêm, không dùng kiến thức riêng, kể cả khi biết chắc cây có chất đó.
- Được dùng từ điển. Nếu tóm tắt gọi cây bằng tên khoa học khác, cột `plant_in_text` ghi sẵn tên đó. Cột này trống mà không thấy tên cây trong bài thì bài nói về cây khác.
- Làm một mình, không hỏi LLM hay xem câu trả lời của LLM cho tới khi xong. Có hai người thì mỗi người làm riêng, không hỏi nhau cho tới khi cả hai xong.
- Phân vân thì ghi `không rõ`. Cặp đó chỉ bị bỏ khỏi bộ câu, không ai bị tính là sai.
- Mỗi mục dài trung bình khoảng 160 từ tiếng Anh.

**Năm lỗi dễ mắc**, rút từ 50 mục làm thử ngày 2026-12-28. Đọc lại trước mỗi buổi:
1. So **cả hai chữ** của tên loài trước, rồi mới tìm chất. *Euphorbia iberica* khác *Euphorbia paralias*: tìm thấy chất trong loài kia vẫn là `không`.
2. Tên dài hơn là chất khác: ergosterol khác ergosterol peroxide. Bài tìm được "seco-tabersonine" hay "tabersonine hydroxyindolenine" thì chưa phải là tìm được tabersonine; "caffeoyl-L-threonic acid" là este, không phải L-threonic acid.
3. Ngay sau tên chất có "inhibitor", "receptor" hay một chữ kết thúc bằng "-ase" thì câu đang nói về thứ khác. Trong cụm tiếng Anh, chữ cuối mới là chữ chính: "cAMP phosphodiesterase inhibitors present in" cây X nghĩa là cây X có **chất ức chế**, không phải có cAMP.
4. "Constituents … determined by GC-MS" nghĩa là máy đo thấy chất đó trong cây: `có`. Chất dùng để đo thì đi với standard, reagent, equivalents.
5. Nhiều cây và nhiều chất mà không nói chất nào của cây nào thì `không rõ`, kể cả khi bài nói cây được hỏi có vài chất trong số đó.

**Bảng V3 (40 bài, `doc-nhom-v3.bat`)** dùng cùng ba nhãn, nhưng hỏi về mọi chất của một bài: đánh dấu từng chất mà bài nhắc tên, rồi ghi thêm chất bài nói tìm thấy trong cây mà bảng chưa có. Chỉ ghi tên của một chất cụ thể, viết đúng như trong bài; bỏ qua tên cả nhóm như flavonoids, tannins.

**Bảng trích dẫn nhầm (107 mục, `doc-nhom-s.bat`) và mẫu ngẫu nhiên (97 mục, `doc-mau-r.bat`, thêm ngày 2027-01-02)** chỉ hỏi bài có nghiên cứu cây đó không, không xét chất. Viết ngày 2026-12-29, trước khi đọc mục nào:
- `có`: nghiên cứu làm trên cây đó, ở bất kỳ bộ phận, giống, thứ (var.) hay mô nuôi cấy nào. Bài làm trên nhiều cây mà có cây đó cũng tính. Tên đồng nghĩa và tên thường xét như ở mục 2.
- `không`: bài nói rõ làm trên cây nào, và không có cây được hỏi. Cùng chi mà khác loài vẫn là `không`.
- `không rõ`: bài không nêu cây, chỉ nêu tên chi, hoặc nói "some species" mà không kể đủ tên.

## 2. Ba nhãn

**`có`**: tóm tắt nói rõ đã tìm thấy, phân lập hoặc đo được chất trong cây. Tính cả:
- mọi bộ phận và mọi giống của cây;
- tinh dầu hoặc dịch chiết lấy từ cây. Bài báo cáo tìm thấy một lần là đủ, không cần cây lúc nào cũng có chất đó;
- tế bào, mô hoặc rễ nuôi cấy của chính cây đó;
- cây được gọi bằng tên đồng nghĩa, hoặc bằng tên thường chỉ đúng loài đó (*tomato* là *Solanum lycopersicum*).

**Phần đầu của tên chất.** (+), (-), (+-), (R), (S), (E), (Z), *cis*, *trans*, D-, L- cho biết dạng lập thể. Hai dạng là hai chất khác nhau, nhưng nhiều bài và nhiều bản ghi của KG không ghi dạng nào:
- bài **không ghi** dạng: xét như bình thường, bỏ qua phần này. Bảng hỏi "(+-)-Naringenin", bài viết "naringenin" thì coi là đang nói về chất được hỏi;
- bài **ghi rõ một dạng khác** với bảng (bảng hỏi *cis*, bài chỉ nói *trans*): `không rõ`, và ghi vào `note`;
- **hai cách viết của cùng một dạng** thì coi là giống nhau: d- viết thường là (+), l- viết thường là (-), dl- là (+-). Bảng hỏi "(+)-X", bài viết "d-X" là đúng chất đó. D- và L- viết hoa là cách gọi khác, không đổi sang (+), (-) được;
- không bỏ qua alpha, beta, gamma và các số vị trí: alpha-pinene khác beta-pinene. Phần đuôi cũng phải khớp: X khác X glucoside, X acetate.

**Bài viết sai tên cây.** Chỗ nào trong bài cũng viết sai, thiếu chữ hay dính hai chữ của tên loài: `không rõ`, và ghi vào `note`. Nếu ở chỗ khác bài viết đúng tên, hoặc gọi cây bằng tên thường chỉ đúng loài đó, thì xét như bình thường. Bảng trích dẫn nhầm đã dùng quy tắc này.

(Hai quy tắc về d-, l- và về tên viết sai được thêm ngày 2027-01-01, sau lượt đọc đầu của 230 mục và trước khi mở câu trả lời nào của LLM cho nhóm này. Mọi mục mà hai quy tắc có thể chạm tới được đọc lại, xem mục 5, bước 7.)

**`không`**: tóm tắt nhắc tới chất, nhưng với vai trò khác:
- thuốc thử, thuốc đối chứng, đơn vị quy đổi, hoặc thứ đo được ở người, chuột, tế bào động vật;
- thứ người thí nghiệm cho vào: hormone, chất kích thích, đường trong môi trường nuôi;
- chất của cây khác trong cùng bài, hoặc cả bài chỉ nói về loài khác, kể cả loài cùng chi;
- chất mang ra so sánh;
- cây chỉ có este, glycoside hoặc dẫn xuất của chất, và tóm tắt không nói có chính chất đó. Tính cả khi bài phân lập một saponin rồi nhắc chất được hỏi như phần gốc của saponin đó (aglycone, sapogenin).

**`không rõ`**: tóm tắt gợi ý nhưng không nói thẳng:
- chỉ nói enzym hoặc gen của cây tạo ra hay biến đổi chất, dù ở trong cây, trong ống nghiệm hay trong vi khuẩn;
- có nhiều cây và nhiều chất, không nói chất nào của cây nào;
- chỉ nêu tên chi hoặc tên vị thuốc, không nêu loài;
- chỉ thấy chất sau khi cho cây hấp thụ một chất khác, hoặc chỉ ở cây chuyển gen. Khác với bài đánh dấu phóng xạ: cho cây dùng acetate hay CO2 có carbon-14 rồi thấy một chất **vốn có của cây** (như diệp lục, β-carotene, tinh dầu) mang dấu, thì chất đó là của cây: `có`;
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
| aglycone, sapogenin | phần gốc sau khi bỏ đường. Bài chỉ nói X là aglycone của một saponin: `không`; bài phân lập được chính X: `có` |
| X peroxide, X glucoside, X acetate | tên dài hơn là chất khác X: `không` |
| X inhibitor, X receptor, X …ase | nói về thứ tác động lên X, không phải X trong cây: `không` |
| catalyzes, converts, …transferase, biosynthetic pathway, precursor | enzym hoặc chất trung gian: `không rõ` |
| transgenic, overexpressing, expressed in *E. coli* / yeast | gen chuyển sang sinh vật khác: `không rõ` |
| "A and B … X and Y, respectively" | ghép theo thứ tự: X của A, Y của B |

Bảng này chỉ để gợi ý. Cả câu văn mới quyết định nhãn, không phải một từ.

## 5. Làm với file

1. Rút danh sách (chạy một lần):

   ```powershell
   $env:PYTHONPATH='src'
   .\venv\Scripts\python.exe -B -m vietherb_benchmark.text_pairs sample --part trial --id doc-thu --sizes 10 34 6 --seed 7
   ```

   Lệnh tạo hai file trong `.tmp`. `doc-thu-sheet.csv` là bảng để đọc và ghi nhãn. `doc-thu-key.csv` cho biết cặp nào thuộc loại nào: **không mở file này** trước khi đọc xong. `--part trial` chỉ lấy các loài gần như chắc không vào pilot, nên làm thử được ngay mà không tốn câu nào của tập test.
2. Mở trang đọc:

   ```powershell
   .\venv\Scripts\python.exe -B -m vietherb_benchmark.label_page --sheet .tmp\doc-thu-sheet.csv
   ```

   Trang mở trong trình duyệt, chỉ chạy trên máy này. Mỗi lần hiện một bài; bấm nút hoặc phím 1, 2, 3 là lưu ngay vào cột `answer` của bảng. Nghỉ giữa chừng thì chạy lại lệnh, trang mở đúng mục đang dở. Tên cây tô xanh, tên chất tô vàng khi chữ giống hệt; không có màu chưa chắc là không nhắc tới. Đừng mở file bằng Excel cùng lúc.

   **Bản dịch bên cạnh.** Thêm `--translation .tmp\doc-thu-vi.json` thì mỗi câu tiếng Anh có câu tiếng Việt nằm cạnh. Quy tắc khi dùng:
   - Nhãn là về bản tiếng Anh. Hai bên khác nhau thì theo bản tiếng Anh.
   - Tên cây và tên chất giữ nguyên, không dịch. Tên tiếng Việt của loài phải giữ kín tới khi khóa bảng ghi sách.
   - Cụm danh từ dài phải dịch ra nghĩa, không để nguyên. "cAMP phosphodiesterase inhibitors" dịch là "các chất ức chế enzym phân huỷ cAMP". Bản dịch thử để nguyên cụm này và người đọc đã hiểu nhầm (mục 38).
   - Người dịch chỉ dịch từng câu, không nói nên chọn nhãn nào. LLM dùng để dịch không được là model đang chạy các hệ. Bản dịch của 50 mục thử do Claude Opus 5.6 làm ngày 2026-12-28.
   - Khi báo cáo phải ghi rõ: người gán nhãn đọc bản tiếng Anh kèm bản dịch máy. Đây là một giới hạn, vì lỗi dịch có thể kéo theo lỗi nhãn.
   - Bản dịch cũng là nội dung của tóm tắt, nên chỉ để trong `.tmp`, không đưa lên GitHub.

   Đây là nhãn lần đầu: ghi xong thì giữ nguyên file.
3. **Với 50 mục làm thử:** chỗ nào phân vân hay thấy hướng dẫn chưa rõ thì ghi vào `note`, rồi sửa hướng dẫn. Không cần chờ 14 ngày.
4. **Với bộ câu thật, đọc lại 20%:** ít nhất 14 ngày sau, rút ngẫu nhiên 20% số mục ra một bảng mới rồi điền bảng đó. Không mở file lần đầu. Ví dụ với file lần đầu là `lan-1.csv`:

   ```powershell
   .\venv\Scripts\python.exe -B -m vietherb_benchmark.text_pairs reread --sheets .tmp\lan-1.csv --id lan-2 --seed 7
   ```

   Lệnh tạo `.tmp\lan-2-sheet.csv`: cột `answer` và `note` để trống, thứ tự đã xáo. Lệnh dừng nếu file lần đầu còn mục chưa có nhãn, hoặc nếu file mới đã có sẵn.
   **Có người đọc thứ hai thì không cần chờ 14 ngày:** số chính khi đó là mức đồng thuận giữa hai người. Đọc lại 20% vẫn nên làm nếu còn thời gian. Bảng của người thứ hai đã tạo sẵn ở `nhan\nguoi-2\` (2026-12-29) bằng lệnh `text_pairs second`, gồm cả 230 mục, thứ tự khác, không có nhãn của người thứ nhất.
5. **Sau đó mới cho LLM đọc phụ** cùng danh sách, theo cùng hướng dẫn này. Dùng model không được chấm trong thực nghiệm.
6. So hai bảng, ví dụ lần đầu với lần đọc lại, hoặc người với LLM. Mục để trống ở một bảng thì không tính. Bảng thứ hai được phép chỉ có một phần số mục, `notInSecond` là số mục nó không có:

   ```powershell
   .\venv\Scripts\python.exe -B -m vietherb_benchmark.text_pairs agree --sheets .tmp\lan-1.csv .tmp\lan-2-sheet.csv --key .tmp\doc-thu-key.csv
   ```

   Lệnh in ra Cohen's κ, các mục lệch nhau và các mục giống nhau. Ghi sai chữ nhãn thì lệnh báo lỗi và chỉ ra mục đó.
7. **Danh sách chính thức** của nhóm V (230 mục, [BENCHMARK_DESIGN.md](../BENCHMARK_DESIGN.md) mục 5) mở bằng cách bấm đúp `doc-nhom-v.bat` ở thư mục gốc. Bảng, bản dịch và file loại cặp nằm ở thư mục `nhan/`, Git bỏ qua. Không mở `nhom-v-key.csv` trước khi đọc xong cả hai lượt. Mỗi lần bấm nhãn, trang ghi thêm một bản không có tóm tắt vào `nhan/chi-nhan/`. Sau mỗi buổi chép thư mục đó ra USB hoặc chỗ riêng tư: commit và push không sao lưu nhãn.

   **Đọc lại sau khi thêm quy tắc (2027-01-01).** 31 mục: 25 mục có d-, l-, dl-, (+), (-) hay (+-) trong tên chất hoặc trong bài, 6 mục mà tên cây trong bài chỉ có cách viết lệch. Máy chọn theo tên và văn bản, không nhìn nhãn. Người đọc thấy bảng mới `nhan/nhom-v-lan2.csv` với cột nhãn trống, không thấy nhãn lần đầu. Nhãn cuối của 31 mục này là nhãn lần hai; 199 mục còn lại giữ nhãn lần đầu. Cả hai lượt đều được giữ.
8. Mục nào lệch thì đọc lại tóm tắt rồi quyết nhãn cuối. **Không sửa nhãn lần đầu** để κ đẹp hơn, và không đổi nhãn chỉ vì LLM trả lời khác. Ghi nhãn cuối vào một file riêng và báo cáo cả hai.
8. Tạo file câu hỏi từ nhãn cuối. Mục `không rõ` bị bỏ; còn mục trống thì lệnh dừng:

   ```powershell
   .\venv\Scripts\python.exe -B -m vietherb_benchmark.text_pairs questions --sheets .tmp\nhan-cuoi.csv --key .tmp\doc-thu-key.csv --questions .tmp\cau-hoi.jsonl
   ```

**Gọi đúng tên các con số:**

| So | Gọi là |
|---|---|
| Lần đầu với lần đọc lại của cùng một người | độ nhất quán của một người (*intra-annotator*) |
| Người với LLM | đồng thuận người–LLM |
| Hai người làm độc lập | đồng thuận giữa hai người (*inter-annotator*). Hiện chưa có |

Tìm được người thứ hai, dù chỉ cho 50 mục thử hoặc 20% số mục, thì nên làm. Người đó cần đọc được tóm tắt tiếng Anh, không cần học Dược.

Bảng có nguyên văn tóm tắt của nhà xuất bản. Chỉ gửi riêng cho người gán nhãn, không đưa lên GitHub.
