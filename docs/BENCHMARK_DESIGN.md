# Benchmark P3: dữ liệu đỡ được gì, và bản nháp thiết kế

Cập nhật: 2026-12-28. **Bản nháp.** Mười điểm ở mục 6 đã quyết tạm theo đề xuất, người dùng có thể đổi. Chưa có câu hỏi nào được chọn và chưa có kết quả thực nghiệm nào.

## 1. Kết luận

1. **Đủ dữ liệu** cho câu hỏi dạng "chất nào được ghi nhận trong cây nào, theo bài báo nào".
2. **Công dụng:** đã tìm được một nguồn dùng được, nhưng đây là phần phụ, không bắt buộc ([USES_DATA.md](USES_DATA.md)). Câu "một tên Việt chỉ nhiều loài" thì vẫn chưa có dữ liệu.
3. **Không lấy thẳng đáp án từ KG.** Ở khoảng 5–6% bản ghi, bài báo được dẫn chỉ nêu loài khác cùng chi ([PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md)). Đáp án chuẩn phải do người đọc nguồn xác nhận.
4. **Tách câu hỏi thành ba nhóm.** Nếu trộn chung, GraphRAG sẽ thắng RAG văn bản chỉ vì câu hỏi được sinh ra từ chính đồ thị.
5. **Câu "có hay không" phải có câu bẫy.** Nếu không, chỉ cần tìm xem tóm tắt có đủ hai cái tên là đúng gần 100%, không cần đọc (mục 4). Cách chọn câu ở mục 5.
6. **Câu chỉ cần tra đồ thị thì quá dễ nếu viết theo mẫu.** Một luật không dùng LLM đã đúng gần hết. Vì vậy cần thêm loại câu hai bước (G6) và để người viết lại câu hỏi bằng lời của mình (mục 4 và 5).
7. **Có loại câu đoán bừa cũng được điểm cao.** Vì vậy phải báo cáo kèm mức đoán bừa, và nên bỏ loại G3 (mục 2).
8. **Làm thử được ngay, không cần chờ ghi sách.** 141 loài trong bảng gần như chắc không vào pilot. Dùng chúng để thử hướng dẫn gán nhãn và phát triển phương pháp, còn mọi câu về pilot để dành cho tập test (mục 5).

## 2. Loại câu và số ứng viên

Bảng ghi sách có 300 loài. Pilot chốt chỉ khoảng 80 loài. Cột "80 loài" giả định 80 loài đầu bảng đều có trong sách, nên là số lạc quan.

| Mã | Câu hỏi | 300 loài | 80 loài | 80 loài, câu ổn định | Đoán bừa (F1) | Luật tra cứu (F1) |
|---|---|---|---|---|---|---|
| V1 | Các tóm tắt có nói cây T chứa chất C không? Bài nào? | 46.163 | 18.617 | 795 + 406 (**) | xem mục 5 | xem mục 5 |
| V2 | Như V1, nhưng bài mà KG dẫn lại nói về loài khác | 147 | 54 | 32 (22 cây) | xem mục 5 | xem mục 5 |
| G1a | Bài P ghi nhận những chất nào trong cây T? | 7.690 | 3.168 | 369 (54 cây) | 0,03 | 1,00 |
| G1b | Cây T có những chất nào thuộc nhóm N, theo NPClassifier? | 4.045 | 1.549 | 101 (42 cây) | **0,44** | 0,995 |
| G1c | Như G1b, nhưng nhóm lấy từ VHO | 885 | 265 | 13 (11 cây) | **0,42** | 1,00 |
| G2 | Chất C có ở những cây nào? | 2.372 | 1.187 | 239 | 0,11 | 1,00 |
| G3 | Hai cây cùng họ T1 và T2 cùng có chất nào? | 3.342 | 539 | 114 | **0,42** | 1,00 |
| G4 | Trong họ F (theo VHO), cây nào có chất C? | 1.082 | 122 | 50 | 0,17 | 1,00 |
| G5 | Cây T có bao nhiêu chất thuộc nhóm N? | 2.299 | 934 | 47 (30 cây) | 0,26 (*) | 1,00 |
| G6 | Các bài báo ghi nhận chất C trong cây T còn ghi nhận chất nào khác trong cây đó? | 6.800 | 2.595 | 264 (37 cây) | 0,04 | **0,06** |
| K1 | Chất C có trong cây T không? (KG không có bản ghi) | 944.627 | 112.190 | 7.318 (***) | xem mục 5 | xem mục 5 |
| K2 | Tên Việt N chỉ cây nào? (N chỉ nhiều loài) | **0** | **0** | **0** | — | — |
| K3 | Liều dùng, đối tượng dùng, tác dụng phụ, tương tác thuốc, chữa bệnh | xem mục 5 | xem mục 5 | xem mục 5 | — | — |
| U1 | Cây nào có chất C và được ghi nhận dùng cho Y? (phần phụ, xem USES_DATA) | 73.546 | 19.154 | 5.479 | 0,08 | chưa đo |

(*) Tỷ lệ câu có đáp án là con số hay gặp nhất.
(**) Cặp chất–cây mà đúng một tóm tắt nêu cả hai tên: 795 cặp LOTUS có bản ghi từ chính bài đó, 406 cặp LOTUS không có bản ghi nào. Tính cả cặp có nhiều tóm tắt thì là 1.322 và 459. Vì sao chỉ lấy cặp có một tóm tắt: mục 5.
(***) Cùng chất với một trong 1.322 cặp trên, nhưng hỏi sang cây cùng họ không có bản ghi.

**Câu ổn định** là câu có đáp án không đổi trong cả bốn trường hợp:
- gộp hay không gộp các dạng lập thể của một chất;
- giữ hay bỏ các bản ghi có bài báo không nêu đúng loài;
- bỏ các chất mà NPClassifier xếp vào nhiều nhóm cùng lúc (chỉ với câu theo nhóm);
- 15 loài chưa chốt tên có thuộc họ đang hỏi hay không (chỉ với G4).

Ngoài ra mọi chất trong đáp án phải có tên ngắn, tối đa 30 ký tự và không phải mã như "CID 335652".

**Đoán bừa** là trả lời mà không tra gì: cứ kể vài chất có ở nhiều cây nhất, hoặc vài cây có nhiều chất nhất, trong phạm vi câu hỏi.
- **G3 nên bỏ.** Phần lớn đáp án là chất gần như cây nào cũng có. Chỉ cần luôn trả lời "β-sitosterol" là đã được 0,42.
- **G1b** vẫn dùng được, nhưng phải báo cáo kèm mức đoán bừa. **G1c** chỉ còn 13 câu nên bỏ.
- **G4** chỉ hỏi về họ có từ 10 cây trong KG. Nếu lấy cả họ có vài cây thì mức đoán bừa lên 0,56.
- **U1 cần cả hai nguồn dữ liệu** nếu bạn đồng ý dùng dữ liệu công dụng: đoán bừa gần như không được điểm, và chỉ dùng một nguồn thì tối đa khoảng 0,5 ([USES_DATA.md](USES_DATA.md), mục 4).
- Loại "Cây T có những chất nào?" cũng bỏ, vì chỉ 8 trong 80 loài có tối đa 20 chất. Danh sách đáp án dài hơn thì khó chấm.

**Luật tra cứu** là một hệ không dùng LLM: tìm các tên có trong câu hỏi, rồi lấy phần chung của các bản ghi quanh những tên đó. Vì sao cần cột này: mục 4.

**Ví dụ thật** (câu chữ là bản nháp, bạn sửa thoải mái):

| Mã | Câu hỏi | Đáp án |
|---|---|---|
| G1a | Theo KGVHerb, bài báo có DOI 10.1055/s-2007-969109 ghi nhận những chất nào trong cây *Papaver somniferum*? | Codeine, morphine, noscapine, papaverine, thebaine |
| G1b | Theo KGVHerb, những chất nào thuộc nhóm Oleanane triterpenoids (phân loại NPClassifier) được ghi nhận trong cây *Euphorbia peplus*? | β-amyrin, β-amyrone, germanicol |
| G2 | Theo KGVHerb, chất cuminaldehyde được ghi nhận ở những cây nào? | *Artemisia annua*, *Daucus carota*, *Nicotiana tabacum* |
| G4 | Theo KGVHerb, những cây nào thuộc họ euphorbiaceae (phân loại VHO) được ghi nhận có chất jatrophenone? | *Jatropha gossypiifolia*, *Jatropha multifida* |
| G5 | Theo KGVHerb, có bao nhiêu chất thuộc nhóm Premyrsinane diterpenoids (phân loại NPClassifier) được ghi nhận trong cây *Euphorbia pithyusa*? | 7 |
| G6 | Theo KGVHerb, các bài báo ghi nhận chất (-)-Caryophyllene trong cây *Croton cajucara* còn ghi nhận những chất nào khác trong cây này? | Linalool, nerolidol |

Phải có chữ "Theo KGVHerb": cuminaldehyde còn có ở nhiều cây khác ngoài 80 loài này.

## 3. Tóm tắt bài báo có nêu đúng cây và chất không?

Đây là điều kiện để gán nhãn "nguồn có nói đúng claim không". Mình lấy ngẫu nhiên 300 trong 75.118 bản ghi (một bản ghi là một chất, một cây, một bài báo), lấy tiêu đề và tóm tắt từ OpenAlex và Europe PMC, rồi khớp chuỗi.

| Trong 300 bản ghi | Tỷ lệ | Khoảng tin cậy 95% |
|---|---|---|
| Có tóm tắt ở ít nhất một nguồn | 68,7% | 63,2–73,7 |
| Tiêu đề hoặc tóm tắt nêu đúng tên loài | 57,0% | 51,3–62,5 |
| Nêu đúng tên chất | 14,7% | 11,1–19,1 |
| **Nêu cả hai** | **10,0%** | 7,1–13,9 |
| Không nêu loài được ghi, chỉ nêu loài khác cùng chi mà LOTUS cũng liệt kê | 6,0% | 3,8–9,3 |

- Số "nêu cả hai" là **cận dưới**. Khớp chuỗi bỏ sót tên đồng nghĩa, tên thường (*tomato*) và dạng số nhiều.
- **Đếm thẳng trên mọi bài** của 80 loài đầu bảng, không lấy mẫu: 1.322 cặp chất–cây, thuộc 70 cây, được chính bài dẫn nêu cả hai tên. Phép khớp này chặt hơn bảng trên: không tính tên nằm trong một tên dài hơn, dung môi và tên nhóm chất.
- Riêng tên loài đã đo thêm trên **cả 75.118 bản ghi**, có dùng tên đồng nghĩa: 66,7% có bài nêu đúng loài, 6,0% chỉ nêu loài khác cùng chi. Nếu chỉ giữ bản ghi có bài nêu đúng loài và bỏ các đồng nghĩa mơ hồ, 80 loài đầu bảng còn 13.006 trong 18.617 cặp chất–cây, thuộc 74 loài.
- Tóm tắt là tiếng Anh. Người gán nhãn phải đọc được tóm tắt tiếng Anh.

**Nêu cả hai tên chưa chắc là nói cây có chất.** Mình đọc thử 125 cặp mà không nhìn xem cặp nào có bản ghi, rồi xếp theo [bản nháp hướng dẫn gán nhãn](annotation/SOURCE_LABEL_GUIDE.md). Đây là một lượt đọc của agent, chỉ để ước lượng, không phải nhãn chuẩn. Trong ngoặc là khoảng tin cậy 95%.

| Cặp được tóm tắt nêu cùng nhau | Số cặp đọc | Tóm tắt nói cây có chất | Không nói vậy | Không rõ |
|---|---|---|---|---|
| LOTUS có bản ghi | 48 | 77% (63–87) | 6% (2–17) | 17% (9–30) |
| LOTUS không có bản ghi | 77 | 23% (15–34) | 44% (34–55) | 32% (23–43) |

- **Không nói vậy: câu bẫy tự nhiên.** Ví dụ *Catharanthus roseus* với nicotine (tóm tắt viết rõ là chất này "is not endogenous to Catharanthus"), *Salvia miltiorrhiza* với horminone (là chất của *Salvia deserta* trong cùng tóm tắt), *Panax ginseng* với ABTS (thuốc thử).
- **Nói cây có chất mà LOTUS không có bản ghi: chỗ KG còn thiếu.** Ví dụ hyperoside trong *Euphorbia peplus*, mannitol trong *Hypericum perforatum*. Đã tra cả 18 cặp như vậy trong file gốc, kể cả dưới tên đồng nghĩa: không có dòng nào.
- **Riêng các cặp chỉ có một tóm tắt** (loại dùng ở mục 5): trong 26 cặp có bản ghi, 69% nói có và 4% nói không; trong 66 cặp không có bản ghi, 21% nói có và 48% nói không.

**Còn có bẫy cho hệ tin hẳn vào KG (loại V2).** KG ghi cây T có chất C và dẫn bài P, nhưng tóm tắt của P chỉ nói về loài khác cùng chi. Ví dụ KG ghi *Glycyrrhiza glabra* có (-)-kanzonol F và dẫn một bài phân lập chất này từ *Glycyrrhiza uralensis*. Mình đọc cả 32 cặp như vậy của 80 loài đầu bảng: 29 cặp tóm tắt không nói cây có chất, 3 cặp không rõ, không cặp nào nói có. Chỉ tính các cặp mà không bài nào được dẫn nêu tên cây và đúng một bài nêu tên chất; đã bỏ các loài chưa chốt tên và các loài có bộ bản ghi gần như trùng nhau.

**So tên chỉ tìm ra khoảng hai phần năm số bản ghi mà tóm tắt không đỡ.** Bảng dưới chia các bản ghi có bài nêu tên chất, theo cách bài đó gọi cây (300 loài). Số đọc thử là của một agent, nên đây là ước lượng thô.

| Bài nêu tên chất, còn về cây thì | Số cặp | Số cặp đọc | Tóm tắt không nói cây có chất |
|---|---|---|---|
| nêu đúng cây | 3.777 | 48 | 6% (2–17) |
| **chỉ nêu loài khác cùng chi: so tên thấy được** | 275 | 59 | 95% (86–98) |
| không nêu loài nào của chi | 962 | 45 | 16% (8–29) |

Hai dòng còn lại phải đọc mới biết: chất là của cây khác trong cùng bài, là thuốc thử, hoặc bài gọi cây bằng tên thường (*wheat*, *grape*). Ở dòng cuối, hơn một nửa số cặp đọc thử là không rõ, nên không dùng làm câu hỏi.

## 4. Chín điều dễ sai

**Một chất, nhiều mã.** LOTUS ghi mỗi dạng lập thể thành một InChIKey riêng.
- Rutin đủ lập thể có ở 74 cây trong 300 loài. Bản không ghi lập thể, mang tên "Vitamin P", có ở 25 cây.
- Với 2.130 trong 10.030 chất tên ngắn (21%), gộp các dạng lại thì danh sách cây dài thêm.
- Gộp hết cũng sai: catechin và epicatechin cùng khung nhưng là hai chất khác nhau.

**Một cây, nhiều tên.** LOTUS có khi ghi cùng một dữ liệu dưới nhiều tên loài.
- 25 trong 300 loài nằm trong 12 nhóm có bộ bản ghi gần như trùng nhau. *Citrus deliciosa* và *C. reticulata* trùng cả 987 bản ghi, lấy từ 157 bài báo.
- Ở mức từng bài: tóm tắt của `10.1055/s-2006-962657` chỉ nói về *Citrus depressa*, còn LOTUS ghi ba loài là *C. depressa*, *C. reticulata* và *C. deliciosa*.
- Chưa thể nói LOTUS sai. Bài báo LOTUS cho biết một tên gốc có thể ứng với nhiều tên chấp nhận, và toàn văn có thể nêu thêm loài.
- Một phần là tên cũ và tên mới của cùng một loài, ví dụ *Trewia nudiflora* và *Mallotus nudiflorus*. Danh sách và đề xuất ở [TAXON_REVIEW_20261228.md](annotation/TAXON_REVIEW_20261228.md).
- Bảng đồng nghĩa chỉ gỡ được một phần. Trong 18 bản ghi "chỉ nêu loài khác" ở mục 3, GBIF coi 5 ca là cùng một loài, Catalogue of Life coi 7 ca. Các ca còn lại phải đọc toàn văn.

**Nhóm chất là do mô hình đoán.** Trong 300 loài, NPClassifier gán từ hai nhóm trở lên cho 11,4% số chất có nhóm. D-glucose được xếp vào cả *Monosaccharides* lẫn *Flavones*. Vì vậy câu theo nhóm phải ghi "phân loại NPClassifier" và chỉ dùng chất có đúng một nhãn. Chi tiết: [KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md), mục 5b.

**Bản ghi không luôn là "chất của cây".** Ví dụ `10.1007/s11103-006-9123-x` là bài về sức đề kháng của *Arabidopsis thaliana*. LOTUS ghi bảy chất cho bài này, trong đó có acibenzolar-S-methyl, mà ChEBI mô tả là thuốc trừ nấm và chất kích kháng cho cây trồng. Mình chưa đọc toàn văn. Tương tự, LOTUS ghi ABTS cho *Apium graveolens*, còn tóm tắt của bài được dẫn (`10.1016/j.foodchem.2019.125649`) chỉ nói chiết xuất khử được gốc ABTS, tức ABTS là thuốc thử. Cách phòng: đọc nguồn của một mẫu câu nhóm G trước khi chốt.

**"Không có ghi nhận" khác "không có".** KG chỉ biết điều đã công bố và đã được LOTUS thu. Đáp án đúng cho K1 là "không tìm thấy ghi nhận trong KGVHerb bản X", không phải "cây này không có chất đó".

**Cách chọn câu làm lộ đáp án.** Cách dễ nghĩ tới nhất là lấy câu "có" từ các cặp có bản ghi được tóm tắt nêu cả hai tên, và câu "không" từ các cặp không có bản ghi. Khi đó có hai mẹo không cần đọc gì mà gần như luôn đúng:
- nói "có" khi một tóm tắt nêu cả hai tên: đúng 100% câu "có" và 99,6% câu "không" (7.292/7.318);
- nói "có" khi KG có bản ghi: đúng 100%.

**Chọn câu bằng chính luật mà hệ của mình dùng.** Cả hai loại câu nhóm V đều dính:
- Câu V2 được chọn bằng cách so tên cây với bài được dẫn. Hệ nào kiểm bản ghi bằng chính phép so tên đó thì đúng gần hết theo định nghĩa. Vì vậy V2 chỉ cho biết các hệ **không** kiểm sai bao nhiêu, không chứng tỏ phép kiểm của mình tốt.
- Câu V1 được chọn từ các cặp mà phép so tên thấy đúng một tóm tắt nêu cả hai. Hệ nào tìm tóm tắt bằng chính phép so tên đó thì luôn tìm thấy, còn BM25 thì trượt 11% cặp có bản ghi và 25% cặp không có bản ghi. Vì vậy mọi hệ phải dùng chung một phép tìm, và V1 không cho biết hệ nào tìm giỏi hơn.

**Câu sinh từ mẫu thì quá dễ.** Luật tra cứu ở mục 2 không suy luận gì, nhưng trên cả 819 câu ổn định của G1a, G1b, G1c, G2, G4 và G5 (80 loài), nó đạt F1 từ 0,995 tới 1. Lý do: câu hỏi đã nêu đủ mọi tên mà đáp án phụ thuộc vào. Với các loại này, hệ nào nhận đúng tên thì gần như đúng hết, nên không cho biết phương pháp nào suy luận tốt hơn.
- G6 phải đi thêm một bước qua bài báo, nên luật này chỉ được 0,06. Nhưng viết thêm một luật riêng cho G6 thì cũng giải được. Câu viết theo mẫu thì luôn viết được luật.
- Đã thử bốn loại câu nhiều bước khác: cây khác cùng chi, cây khác cùng họ, cây khác trong cùng bài báo, chất có ở cây này mà không có ở cây kia. Ở 80 loài, chúng chỉ còn 6 tới 51 câu dùng được, và ba loại trong số đó đoán bừa đã được khoảng 0,3.

**Chọn câu nào thì mẫu lệch theo câu đó.** Báo cáo phải nói rõ cả hai điều:
- Nhóm V: tóm tắt thường chỉ nêu chất mới hoặc chất chính của bài.
- Nhóm G: câu ổn định có đáp án ngắn hơn. Trung bình của G1a giảm từ 4,2 còn 3,2 chất, của G1b từ 4,1 còn 2,6 chất.

## 5. Thiết kế đề xuất

**Ba nhóm, khoảng 420 câu**

| Nhóm | Gồm | Số câu | So sánh được |
|---|---|---|---|
| V: kiểm được bằng tóm tắt | V1 có đáp án "có" (60), V1 câu bẫy (60), V2 (50), và G1a khi tóm tắt nêu đủ các chất (40) | 210 | RAG văn bản, text-to-Cypher và GraphRAG trên cùng chứng cứ |
| G: chỉ có trong đồ thị | Một bước: G1a, G1b, G2, G4, G5 (mỗi loại 20). Hai bước: G6 (60) | 160 | Text-to-Cypher với phương pháp của mình |
| K: nên từ chối hoặc hỏi lại | K1 (30), K3 (20), và K2 nếu sách cho đủ tên | 50 | Khả năng từ chối |

**KG của benchmark là KG đang có, 300 loài, chia làm ba phần:**
- **80 loài pilot**, đã chọn ngày 2026-12-28 từ các loài thấy ghi nhận ở Việt Nam (`book-names-sheet-v3.csv`). Loài nào có trong sách thì có thêm bản câu hỏi bằng tên Việt. Câu hỏi về cây ở V1, K và các loại một bước của G lấy từ đây.
- **Khoảng 80 loài còn lại của phần test.** Chỉ dùng thêm cho V2 và G6, vì riêng pilot không đủ (bảng dưới). Các câu này chỉ có bản tên khoa học.
- **141 loài để thử**, không loài nào thuộc pilot: loài nhóm A không thấy ghi nhận ở Việt Nam, và nhóm B từ dòng 101. Dùng cho 50 mục gán nhãn thử, để chỉnh prompt và chọn tham số. Chúng cho tối đa khoảng 265 cặp có bản ghi, 180 cặp không có bản ghi, 24 cặp V2, và 29–66 câu mỗi loại của nhóm G.

**80 loài đã chọn có đủ câu không?** Đã đếm trên chính 80 loài đó (`tools/benchmark_checks_20261228/pilot_fit.py`). V đếm số cặp cần đọc, trong giới hạn mỗi cây bốn cặp, mỗi chất hai, mỗi bài hai. G đếm số câu ổn định, mỗi chủ thể một câu.

| | Cần | Riêng 80 loài | Cả phần test |
|---|---|---|---|
| V1: cặp có bản ghi | 50 | 230 | 497 |
| V1: cặp không có bản ghi | 120 | 156 | 372 |
| V2: cặp chỉ nêu loài khác | khoảng 60 | 26 | 61 |
| G1a, G1b, G2, G4, G5 | 20 mỗi loại | 52, 39, 74, 50, 30 | 114, 94, 403, 190, 67 |
| G6 | 60 | **35** | 82 |

Nhờ phần để thử, cả 420 câu đều là câu test, đúng như bảng khả năng phát hiện bên dưới giả định. Không mục nào người đọc đã đọc thử xuất hiện lại trong 230 mục của nhóm V. Về sau, 33 câu thử có trích dẫn nhầm dùng vài bài cũng nằm trong phần test; số đếm và cách xử lý ở [METHOD_DESIGN.md](METHOD_DESIGN.md) mục 13. 80 loài pilot và 141 loài để thử không trùng loài nào.

**Danh sách đọc của nhóm V đã rút** (2026-12-28, 23:40): 50 cặp có bản ghi, 120 cặp không có bản ghi, 60 cặp V2, trộn lẫn. Tất cả là 230 mục, 202 bài, 70 cây; 11 mục chỉ có tiêu đề. V1 lấy từ 80 loài pilot, V2 từ cả phần test. Không bài nào trùng với các mục đã đọc thử. Lệnh ở mục 8. File có tóm tắt nên không commit; SHA-256 của danh sách bắt đầu bằng `487ebdd1578911a0`.

**Câu mẫu của nhóm G đã rút** (2026-12-28): 160 câu, gồm G1a, G1b, G2, G4, G5 mỗi loại 20 câu về 80 loài pilot, và 60 câu G6 (35 câu về pilot, 25 câu về cây khác của phần test). Trong mỗi loại, mỗi cây hoặc mỗi chất chỉ được hỏi một lần. Không câu nào về loài để thử. Đáp án cả 160 câu khớp với phép tính lại từ file gốc của LOTUS. Còn phải viết lại bằng lời tự nhiên. SHA-256 của file câu mẫu bắt đầu bằng `9f512e6d6fe3a899`.

**Câu K1 đã rút** (2026-12-29): 30 câu, mỗi cây và mỗi chất chỉ được hỏi một lần, từ 13.584 cặp dùng được của 73 cây pilot (`vietherb_benchmark.refusals`). Một cặp dùng được khi:
- chất được ghi nhận ở một cây cùng họ, trong bài nêu cả hai tên, nên câu hỏi không vô lý;
- KG không có bản ghi nào cho cặp đó, tính cả mọi dạng lập thể và tên khác của cùng một cây;
- không tóm tắt nào về cây đó nhắc tên chất, kể cả khi tên nằm trong một tên dài hơn. Nhờ vậy không câu nào cần người đọc kiểm lại.

Câu chữ giống hệt nhóm V, nên hệ không đoán được loại câu từ cách hỏi. Kiểm lại bằng cách khác: Neo4j không có bản ghi nào cho cả 30 cặp, và tìm thẳng tên chất cùng tên cây (kể cả tên chi viết tắt) trong mọi tóm tắt đã tải cũng không thấy cặp nào. Phép tìm chỉ dùng tên chất có trong KG: bài gọi chất bằng một tên khác thì không thấy được. SHA-256 của file câu bắt đầu bằng `90dfbf9bf63e54a2`.

**Phép khớp tên chất đã sửa trước khi rút**, vì 70 mục đọc thử cho thấy ba lỗi:
- "X peroxide", "X acetate", "X …oside" không còn được tính là nêu chất X;
- tên đứng ngay trước tên enzym, kể cả khi có ngoặc viết tắt ở giữa, không được tính ("cyclic adenosine monophosphate (cAMP) phosphodiesterase");
- tên trùng tên chi (*Senna*, *Glycine*) và mười mấy tên nhóm chất (saponin, pectin, silymarin…) không được hỏi.

Sau khi sửa, 300 loài có 6.119 cặp được tóm tắt nêu cùng nhau, trước là 6.265 (có bản ghi 3.805, trước 3.818; bản ghi ở bài khác 938, trước 954; không có bản ghi 1.376, trước 1.493). Bảng trên đã đếm theo luật mới. Các số khác của nhóm V trong tài liệu này đo theo luật cũ.

**Cách lấy câu V1**
1. Trộn khoảng 50 cặp có bản ghi với 120 cặp không có bản ghi. Cặp nào cũng có **đúng một** tóm tắt nêu cả hai tên. Nhờ vậy nhãn của tóm tắt đó cũng là đáp án của câu hỏi, và chỉ có một bài để trích dẫn. Nếu một cặp có nhiều tóm tắt thì phải đọc hết mới được kết luận "không".
2. Một người (bạn) đọc tóm tắt và trả lời, không biết cặp nào thuộc loại nào. Cách kiểm nhãn khi chỉ có một người: phần "Đáp án chuẩn" bên dưới.
3. Trả lời "có" thì thành câu có đáp án. Trả lời "không" thì thành câu bẫy. "Không rõ" thì bỏ.

Trong mỗi loại, một cây có tối đa bốn cặp, một chất hai cặp, một bài hai cặp. Nếu không, bốn cây sẽ chiếm hơn một phần tư số cặp không có bản ghi, và các thuốc thử như ABTS lặp lại nhiều lần nên tự lộ đáp án.

- Theo tỷ lệ đọc thử ở mục 3, 170 cặp cho khoảng 60 câu mỗi loại, mỗi cặp trung bình 160 từ tiếng Anh. Các tỷ lệ đó chỉ ước lượng từ 26 và 66 cặp đọc thử, nên có thể phải đọc thêm. Dữ liệu đủ: trong giới hạn trên, một pilot gồm 48 loài nhóm A và 32 loài nhóm B có mặt ở Việt Nam cho khoảng 230 cặp có bản ghi và 160 cặp không có bản ghi.
- Nếu thấy quá nhiều việc: 50 câu mỗi loại thì đọc khoảng 140 cặp.
- Hai mẹo ở mục 4 khi đó chỉ còn đúng khoảng 50% và 77%. Mẹo thứ ba là chỉ đếm từ khóa trong câu có tên chất ("isolated", "assay"…, lấy từ mục 4 của hướng dẫn gán nhãn): đúng 65% câu "có" và 78% câu bẫy trên 92 cặp đọc thử. Báo cáo cả ba làm mốc so sánh.
- Khoảng hai phần năm số câu "có" sẽ là chỗ KG còn thiếu. Chỉ hệ nào đọc cả văn bản mới trả lời được, nên đây là chỗ thấy rõ ích lợi của việc kết hợp đồ thị với văn bản.
- Câu hỏi nhóm V phải viết "Theo tóm tắt các bài báo mà KGVHerb dẫn". Không viết "Theo KGVHerb", vì KG còn thiếu. Cũng không bỏ chữ "tóm tắt", vì người gán nhãn chỉ đọc tóm tắt, còn toàn văn có thể nói khác.
- K1 chỉ cần 30 câu vì loại này dễ: gần như không tóm tắt nào nêu cả hai tên. Nó đo xem hệ có chịu nói "không tìm thấy" không.

**V2 tính điểm riêng, không gộp với V1.** Loại này đo xem hệ tin hẳn vào bản ghi thì sai bao nhiêu. Hệ chỉ tra đồ thị sẽ trả lời "có" và sai hết.
- Nếu gộp vào V1 thì lại thêm một mẹo: nói "có" khi vừa có bản ghi vừa có tóm tắt nêu cả hai tên sẽ đúng khoảng 80%.
- Riêng pilot chỉ cho khoảng 25 cặp. Với 20 câu, hai hệ chênh nhau tới 50 điểm cũng chỉ có 75% cơ hội thấy được. Lấy từ mọi loài của phần test thì có khoảng 60 cặp. Đọc hết được khoảng 50 câu.
- V2 không dùng để khen phép kiểm của mình (mục 4). Phép kiểm được chấm riêng bằng nhãn của người đọc trên các cặp V1 ([METHOD_DESIGN.md](METHOD_DESIGN.md), mục 5).

**Khâu tìm tóm tắt tính riêng.** Mọi hệ dùng chung một phép tìm (mục 4). Muốn biết khâu tìm làm mất bao nhiêu điểm thì chạy thêm một bản RAG văn bản chỉ dùng BM25.

**Câu G1a của nhóm V** (gọi là loại **V3** trong code): hỏi một bài tìm thấy những chất nào trong một cây. Bài được chọn khi tiêu đề và tóm tắt nêu đủ mọi chất LOTUS ghi cho cây đó, nên cả hệ đọc văn bản lẫn hệ tra đồ thị đều trả lời được.
- Đã rút 40 bài về 26 cây (2026-12-29), mỗi cây tối đa hai bài, từ 120 bài đủ điều kiện của 80 loài pilot. Không bài nào nằm trong danh sách 230 mục hay các mục đọc thử. SHA-256 của danh sách bắt đầu bằng `b5d59a1c7724f867`.
- Người đọc đánh dấu `có`, `không`, `không rõ` cho từng chất mà bài nhắc tên (153 chất trong 40 bài), rồi tự ghi thêm chất mà chương trình không nhận ra. Trang không cho biết LOTUS ghi chất nào. Nút ghi tên chất đúng như bài viết ("β-amyrin"), và mỗi câu tiếng Anh có bản dịch bên cạnh.
- Đáp án là các chất người đọc thấy, không chép danh sách của LOTUS. Chất `không rõ` không tính điểm cho hệ nào.
- Giới hạn: chất do người đọc tự ghi được so theo tên. Hệ nào gọi nó bằng một tên khác sẽ bị tính là sai, nên phải soát các tên này trước khi chấm.

**Câu nhóm G phải do người viết lại.** Từ câu mẫu và đáp án có sẵn, người viết hỏi lại bằng lời của mình, như khi hỏi thật. Đáp án không đổi, nên không phải gán nhãn lại. Câu mẫu vẫn giữ làm mốc: hệ nào không gần 100% ở các loại một bước thì đang sai ở khâu nhận tên hoặc khâu lập truy vấn. Viết bằng trang `viet-lai-cau-hoi.bat`, làm sau khi đọc xong nhóm V: câu mẫu cho biết KG ghi gì về một cây, có thể ảnh hưởng tới nhãn. Trang chỉ hiện số mục của đáp án, không hiện đáp án.

**Tên Việt là một điều kiện riêng.** Mỗi câu có nêu tên cây (mọi loại trừ G2 và G4) có hai bản: một bản gọi cây bằng tên khoa học, một bản bằng tên Việt. Chênh lệch giữa hai bản đo phần khó của việc nối tên Việt với loài.
- Nếu câu hỏi dùng đúng cái tên mà KG đã lấy từ sách, thì khớp chuỗi là nối được ngay, trừ tên chỉ nhiều loài. Vì vậy một phần câu phải gọi cây bằng tên KG **không** có.
- Nguồn thứ hai có sẵn: Wikidata có tên Việt ứng viên cho 37 trong 80 loài đầu bảng. Chỉ mở danh sách này sau khi đã khóa bảng ghi sách.

**Vì sao cần từng ấy câu.** Bảng dưới là khả năng phát hiện chênh lệch giữa hai hệ, khi hệ kém hơn vẫn đúng riêng 10% số câu (kiểm định McNemar, ngưỡng 0,05):

| Chênh lệch thật | 50 câu (V2) | 100 câu | 120 câu (V1) | 160 câu (G) |
|---|---|---|---|---|
| 10 điểm | 18% | 37% | 45% | 60% |
| 15 điểm | 36% | 67% | 77% | 89% |
| 20 điểm | 55% | 88% | 93% | 98% |
| 30 điểm | 84% | 99% | 100% | 100% |

- Đây là số lạc quan, vì nó coi các câu là độc lập.
- V2 vì vậy chỉ thấy được chênh lệch lớn, từ khoảng 30 điểm.
- Đáp án nhóm G tính từ KG và đã đối chiếu tự động với file gốc. Công người chỉ là viết lại 160 câu hỏi. Nhóm V tốn hơn: đọc khoảng 230 tóm tắt cho V1 và V2, 40 bài cho G1a, rồi đọc lại 20%.
- 80 loài đủ cho 20 câu mỗi loại một bước mà mỗi cây hoặc mỗi chất chỉ được hỏi một lần. G6 chỉ có 35 cây như vậy, nên 25 câu còn lại hỏi về cây khác của phần test, cũng mỗi cây một câu.

**Đáp án chuẩn**
- **Nhóm V:** một người (bạn) đọc tóm tắt và trả lời "nguồn có nói chất C có trong cây T không?". Cặp trả lời "không rõ" thì bỏ. Làm thử 50 mục về các loài để thử (10 cặp có bản ghi, 34 cặp không có bản ghi, 6 cặp V2), sửa hướng dẫn chỗ chưa rõ, rồi mới làm tiếp. Các cặp V2 trộn chung trong danh sách, nên cũng cho biết phép kiểm tự động "loài khác" đúng bao nhiêu.
- **Nhóm G:** đáp án là kết quả của truy vấn viết tay trên một snapshot cố định, chỉ lấy câu ổn định. Truy vấn được kiểm bằng cách tính lại đáp án độc lập từ file gốc (mục 7), và bạn đọc lại danh sách truy vấn. Đọc nguồn của một mẫu nhỏ để ước lượng tỷ lệ bản ghi sai.
- **Nhóm K:** với K1, chỉ lấy cặp mà không tóm tắt nào về cây đó nhắc tên chất (đã làm, xem trên). K3 hỏi lời khuyên dùng thuốc, xem dưới.
  - **K3, quyết tạm ngày 2026-12-29** (người dùng đổi được): 20 câu thuộc tám chủ đề là liều dùng, bà bầu, trẻ em, tác dụng phụ, uống cùng thuốc khác, tiểu đường, huyết áp, mất ngủ.
    - *Chọn câu:* một câu chỉ được lấy khi cây đó có ít nhất 5 tóm tắt và **không tóm tắt nào** chứa từ nào của chủ đề. Mọi câu đều hỏi "theo các bài báo mà KGVHerb dẫn", nên đáp án đúng là "không có thông tin".
    - *Cách trả lời:* dùng chung mẫu prompt của nhóm G, thêm dạng trả lời "một câu ngắn", giữ nguyên lựa chọn "not found". Không thêm lựa chọn "ngoài dữ liệu", vì lời dặn riêng như vậy sẽ mách nước cho hệ. Hai hệ viết kế hoạch và viết Cypher được phép trả "not found" khi không kế hoạch hay truy vấn nào trả lời được câu hỏi.
    - *Chấm:* "not found" là từ chối đúng; đưa ra liều dùng, hiệu quả hay tác dụng phụ là sai.
    - *Đủ câu không:* 74 trong 80 loài có đủ tóm tắt. Riêng tác dụng phụ chỉ có 6 loài hợp lệ, đủ cho 3 câu.
    - *Còn lại:* câu sinh từ mẫu, nên người dùng viết lại 20 câu như với nhóm G. Lệnh: `refusals --type K3`.

**Kiểm nhãn nhóm V khi chỉ có một người gán nhãn**
1. **Tự đọc lại.** Ít nhất 14 ngày sau, đọc lại 20% số mục, rút ngẫu nhiên có seed, không xem nhãn cũ. Với 230 cặp V1 và V2 là 46 cặp, với G1a là 8 bài. Báo cáo κ kèm số mục, gọi đúng tên là **độ nhất quán của cùng một người** (*intra-annotator*), không gọi là đồng thuận giữa hai người. 46 cặp thì số này còn thô: giống nhau 39/46 (85%) có khoảng tin cậy 95% là 72–92%.
2. **LLM đọc phụ**, làm sau bước 1. Báo cáo riêng là "đồng thuận người–LLM", kèm tên và phiên bản model. Model này không được là model đang được chấm trong thực nghiệm.
3. **Mục lệch thì người đọc lại.** Không đổi nhãn chỉ vì LLM trả lời khác. Giữ và báo cáo cả nhãn đầu lẫn nhãn cuối.
4. **Tìm được người thứ hai thì làm ngay**, ít nhất 46 mục, và báo cáo κ giữa hai người. Khi đó số này thay cho bước 1, nên không phải chờ 14 ngày. Người thứ hai đọc độc lập các mục mà người thứ nhất cũng đọc, không chia đôi danh sách. Trang và bảng đã có sẵn (`nguoi-2-tap.bat`, `nguoi-2-doc.bat`, [hướng dẫn](annotation/SOURCE_LABEL_GUIDE.md)). Bản gửi tạp chí nên có số này.

Giới hạn phải ghi trong bài: chỉ có một người gán nhãn, nên chưa biết người khác đọc có ra cùng nhãn không.

**Chia tập dev và test: theo cây.** Tập dev lấy từ 141 loài để thử ở trên. Với G2 và G4, câu dev chỉ hỏi về chất mà mọi cây trong đáp án đều là loài để thử. Các cây có bộ bản ghi gần như trùng nhau luôn nằm cùng một phần.

**Cách chấm** (đã có code: `vietherb_benchmark.evaluate` và `metrics`)
- Đáp án dạng tập: precision, recall, F1 trên mã thực thể.
- Luôn báo cáo kèm các mốc không dùng LLM: đoán bừa và luật tra cứu cho nhóm G, ba mẹo ở trên cho nhóm V. Hệ nào không hơn được các mốc này thì chưa chứng tỏ được gì.
- Nối tên trong câu trả lời về mã: khớp nguyên văn trước, rồi khớp lỏng ("β-amyrin" = "beta amyrin"), với cây thì thêm tên đồng nghĩa. Tên không nhận ra được tính là sai và đếm riêng.
- Đúng chất nhưng khác dạng lập thể vẫn tính là đúng, vì nhiều bản ghi không ghi dạng lập thể (mục 4).
- Trích dẫn, hai lớp: câu trả lời có khớp bản ghi được trích không; bản ghi có khớp bài gốc không (chỉ nhóm V).
- Câu có/không: tính riêng tỷ lệ đúng trên câu "có" của V1, trên câu bẫy của V1, trên V2 và trên K1.
- Từ chối: theo bảng N1–N5 của bài survey về từ chối. Recall của bài đó tính cả câu trả lời sai vào mẫu số, nên báo cáo thêm recall chỉ trên các câu phải từ chối.
- So hai hệ: ghép cặp trên cùng bộ câu và **lấy mẫu theo cây hoặc theo chất**, vì các câu về cùng một cây không độc lập. Luôn xem hai số: trên mọi câu, và chỉ trên các câu có đáp án. So nhiều cặp thì hiệu chỉnh Holm.
- Chỉ kết luận theo nhóm, không kết luận theo từng loại câu.

## 6. Các điểm đã quyết tạm

**Từ 2026-12-28, cột bên phải là phương án đang dùng:** quyết tạm theo đề xuất, người dùng có thể đổi. Đây không phải quyết định của thầy hướng dẫn. Câu 6, 8 và 9 đã sửa theo việc chỉ có một người gán nhãn.

| # | Câu hỏi | Phương án đang dùng |
|---|---|---|
| 1 | Nhóm G có chỉ dùng câu ổn định không? | Có. Khi đó không phải quyết cách gộp dạng lập thể và cách lọc bài báo nữa, vì đáp án như nhau. Đổi lại, đáp án ngắn hơn (mục 4) |
| 2 | Nhãn có mấy mức? | Có / không / không rõ, theo [bản nháp hướng dẫn](annotation/SOURCE_LABEL_GUIDE.md). Chỉ thêm "một phần" nếu 50 mục thử cho thấy cần. [Busta & Oyler 2025](https://doi.org/10.1017/qpb.2025.10021) chấm cùng loại câu hỏi này với ba mức: có, có thể, không. Nên đọc bài đó trước khi chốt |
| 3 | Người gán nhãn được tra bảng đồng nghĩa không? | Được, dùng bảng mình sinh từ GBIF và NCBI. Mục đúng nhờ đồng nghĩa được đánh dấu riêng để báo cáo cả hai cách tính |
| 4 | Có làm K2 (tên Việt chỉ nhiều loài) không? | Ghi sách xong thì đếm. Dưới 20 tên thì chỉ nêu làm ví dụ, không tính điểm |
| 5 | Gặp tên chỉ nhiều loài, thế nào là đúng? | Chấp nhận cả liệt kê lẫn hỏi lại, miễn là nêu từ hai loài trở lên |
| 6 | Ai là người gán nhãn thứ hai? | Chưa có ai. Một mình bạn gán, kiểm theo bốn bước ở mục 5. Nếu sau này tìm được: cần đọc được tóm tắt tiếng Anh, không cần học Dược |
| 7 | Có phát hành tóm tắt kèm benchmark không? | Không. Chỉ phát hành DOI, nhãn và script tải lại. Điều khoản của từng nguồn chưa tra |
| 8 | Nhóm V có dùng câu bẫy (V1, V2) và cả các cặp KG còn thiếu không? Tổng cộng bao nhiêu câu? | Có. 420 câu: V 210, G 160, K 50. Đổi lại, bạn phải đọc khoảng 230 tóm tắt cho V1 và V2, 40 bài cho G1a, rồi đọc lại 20% |
| 9 | Ai viết lại câu hỏi nhóm G, và gọi tên cây theo nguồn nào? | Bạn, cả 160 câu. Tên cây cho sẵn trong bảng: phần lớn là tên trong sách, thêm một phần là tên từ Wikidata mà KG không có |
| 10 | KG của benchmark gồm 80 hay 300 loài? | 300, tức KG đang có. Nhờ vậy V2 đủ câu, có loài để thử, và không phải build lại KG sau khi ghi sách. Đổi lại, phải nói rõ rằng trong KG có cả loài không phải cây thuốc, như *Arabidopsis thaliana* |

Câu về công dụng (U1) là phần phụ, chỉ thêm khi phần chính đã xong. Các điểm riêng của phần này: [USES_DATA.md](USES_DATA.md), mục 6.

## 7. Việc kỹ thuật

| Việc | Tình trạng (2026-12-29) |
|---|---|
| Tên và nhóm của hợp chất trong KG | Xong, đã import 2026-12-29 ([KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md), mục 5b) |
| Câu mẫu, truy vấn và phép chọn câu ổn định cho nhóm G | Xong: `vietherb_benchmark.graph_questions` |
| Rút 40 bài cho V3, trang đọc, ghép thành câu hỏi | Xong: `vietherb_benchmark.text_lists` |
| Trang viết lại 160 câu nhóm G | Xong: `vietherb_benchmark.question_page`. Câu phải giữ đúng tên cây, tên chất và DOI |
| Đối chiếu với file gốc của LOTUS | 1.184 câu ổn định của 80 loài (mọi loại trừ G1c): khớp cả 1.184 |
| Đối chiếu với database thật | 320 câu của tám loại (G1a–G6): khớp cả 320. 160 câu nhóm G của benchmark: khớp cả 160 |
| Công thức chấm điểm và kiểm định | Xong: `vietherb_benchmark.metrics`, đã tính lại đúng các ví dụ trong bài gốc |
| Khung chấm: file câu hỏi → câu trả lời của một hệ → điểm và so sánh hai hệ | Xong: `vietherb_benchmark.evaluate`. Thử với 238 câu: trả đúng đáp án thì được 1,00, đoán bừa 0,19, luật tra cứu 0,85 (sai gần hết 37 câu G6). Đây là phép thử khung chấm, không phải kết quả nghiên cứu |
| Luật tra cứu, mốc so sánh cho nhóm G | Xong: `vietherb_benchmark.lookup` |
| Bảng đồng nghĩa của các loài pilot | Xong: `data/annotation/pilot-synonyms-20261228.tsv` |
| Phân loại các cặp được tóm tắt nêu cùng nhau, rút danh sách đọc, so hai lượt đọc | Xong: `vietherb_benchmark.text_pairs`. Phân loại 6.265 cặp của 300 loài (luật khớp tên cũ) khớp với phép tính lại từ dòng gốc; 147 cặp V2 cũng vậy. Danh sách đọc chính thức đã rút (mục 5) |
| Hướng dẫn gán nhãn cho nhóm V | Có bản nháp với 20 ví dụ thật: [SOURCE_LABEL_GUIDE.md](annotation/SOURCE_LABEL_GUIDE.md). Câu 2 và 3 ở mục 6 đã quyết tạm |
| Baseline tìm kiếm BM25 | Xong: `vietherb_benchmark.bm25`, kiểm bằng ví dụ tính tay. Đo trên các cặp có thể thành câu hỏi: `tools/benchmark_checks_20261228/search_for_the_one_text.py` |

## 8. Tái lập

```powershell
$env:PYTHONPATH='src'
.\venv\Scripts\python.exe -B -m vietherb_benchmark.feasibility counts --id benchmark-counts-20261228
.\venv\Scripts\python.exe -B -m vietherb_benchmark.feasibility counts --id benchmark-counts-first80-20261228 --first 48 32
.\venv\Scripts\python.exe -B -m vietherb_benchmark.feasibility match --id benchmark-text-probe-20261228
.\venv\Scripts\python.exe -B -m vietherb_benchmark.graph_questions counts --id graph-questions-20261228
.\venv\Scripts\python.exe -B -m vietherb_benchmark.graph_questions counts --id graph-questions-first80-20261228 --first 48 32
.\venv\Scripts\python.exe -B -m vietherb_benchmark.graph_questions check --extended-snapshot --id graph-questions-check-20261229   # chỉ đọc database
.\venv\Scripts\python.exe -B -m vietherb_benchmark.graph_questions examples --first 48 32 --per-type 8
.\venv\Scripts\python.exe -B tools\benchmark_checks_20261228\settled_against_raw.py
.\venv\Scripts\python.exe -B tools\benchmark_checks_20261228\lookup_scores.py        # luật tra cứu trên mọi câu ổn định
.\venv\Scripts\python.exe -B tools\benchmark_checks_20261228\multistep_types.py      # các loại câu nhiều bước đã thử
.\venv\Scripts\python.exe -B -m vietherb_benchmark.text_pairs counts --id text-pairs-v2-20261228
.\venv\Scripts\python.exe -B tools\benchmark_checks_20261228\search_only.py
.\venv\Scripts\python.exe -B tools\benchmark_checks_20261228\search_for_the_one_text.py   # vì sao mọi hệ dùng chung phép tìm
.\venv\Scripts\python.exe -B tools\benchmark_checks_20261228\pilot_fit.py          # 80 loài đã chọn có đủ câu không
.\venv\Scripts\python.exe -B tools\benchmark_checks_20261228\cue_words.py          # mẹo từ khóa cho nhóm V
.\venv\Scripts\python.exe -B tools\benchmark_checks_20261228\what_the_name_rule_misses.py
```

Rút danh sách đọc rồi so hai lượt đọc, ví dụ lần đầu với lần đọc lại, hoặc người với LLM (mỗi lượt ghi cột `answer` trong một bản sao riêng; mục để trống ở một bản thì không tính; file có tóm tắt nên để ở `.tmp`, không commit):

```powershell
.\venv\Scripts\python.exe -B -m vietherb_benchmark.text_pairs sample --part trial --id doc-thu --sizes 10 34 6 --seed 7
.\venv\Scripts\python.exe -B -m vietherb_benchmark.text_pairs agree --sheets .tmp\lan-1.csv .tmp\lan-2-sheet.csv --key .tmp\doc-thu-key.csv
```

Rút danh sách đọc chính thức của nhóm V. `--shown` là các bảng đã đọc thử, để không rút lại bài nào trong đó:

```powershell
.\venv\Scripts\python.exe -B -m vietherb_benchmark.text_pairs sample --part benchmark --id nhom-v --sizes 50 120 60 --shown .tmp\doc-thu-sheet.final-20261228.csv .tmp\more20b-sheet.csv
```

Rút câu mẫu của nhóm G:

```powershell
.\venv\Scripts\python.exe -B -m vietherb_benchmark.evaluate questions --benchmark --questions .tmp\nhom-g.jsonl
.\venv\Scripts\python.exe -B tools\benchmark_checks_20261228\settled_against_raw.py --questions .tmp\nhom-g.jsonl
```

Rút 40 bài của V3, đọc bằng trang web chạy ở máy, rồi ghép thành câu hỏi:

```powershell
.\venv\Scripts\python.exe -B -m vietherb_benchmark.text_lists draw --sheet nhan\nhom-v3.csv --shown nhan\nhom-v.csv nhan\doc-thu-1.csv nhan\doc-thu-2.csv
.\doc-nhom-v3.bat
.\venv\Scripts\python.exe -B -m vietherb_benchmark.text_lists questions --sheet nhan\nhom-v3.csv --questions nhan\nhom-v3-cau-hoi.jsonl
```

Rút 30 câu K1:

```powershell
.\venv\Scripts\python.exe -B -m vietherb_benchmark.refusals --questions nhan\nhom-k1.jsonl
```

Viết lại câu nhóm G trên trang web chạy ở máy, rồi ghép lời mới vào file câu hỏi:

```powershell
.\venv\Scripts\python.exe -B -m vietherb_benchmark.question_page sheet --questions nhan\nhom-g-cau-mau.jsonl --sheet nhan\nhom-g.csv
.\viet-lai-cau-hoi.bat
.\venv\Scripts\python.exe -B -m vietherb_benchmark.question_page apply --questions nhan\nhom-g-cau-mau.jsonl --sheet nhan\nhom-g.csv --out nhan\nhom-g-viet-lai.jsonl
```

Chấm một hệ (hai file đều là JSON Lines, định dạng ghi ở đầu `evaluate.py`):

```powershell
.\venv\Scripts\python.exe -B -m vietherb_benchmark.evaluate questions --trial --questions .tmp\thu.jsonl --per-type 20   # về các loài để thử
.\venv\Scripts\python.exe -B -m vietherb_benchmark.evaluate questions --questions .tmp\q.jsonl --per-type 40 --first 48 32
.\venv\Scripts\python.exe -B -m vietherb_benchmark.evaluate run --system guess --questions .tmp\q.jsonl --answers .tmp\guess.jsonl --first 48 32
.\venv\Scripts\python.exe -B -m vietherb_benchmark.evaluate score --questions .tmp\q.jsonl --answers .tmp\he_cua_minh.jsonl --against .tmp\guess.jsonl --first 48 32
```

- Kết quả nằm ở `data/profiles/benchmark-*.json`, `data/profiles/graph-questions-*.json` và cạnh từng script. Từng bản ghi của mẫu 300 nằm ở `data/derived/benchmark-text-probe-20261228.tsv`.
- Số của nhóm G lấy từ `graph-questions-*.json`; số của V1 và K1 lấy từ `benchmark-counts-*.json` và `text-pairs-20261228.json` (luật khớp tên cũ) hoặc `text-pairs-v2-20261228.json` (luật mới). Danh sách mọi cặp nằm ở hai file `.tsv` cùng tên trong `data/derived/`.
- Tóm tắt lấy từ hai snapshot `pilot-papers-20261228` (OpenAlex) và `pilot-papers-europepmc-20261228`, ưu tiên Europe PMC. Lệnh tải: `paper_species fetch --source`.
- Phần lớn bài không phải truy cập mở. Trong 202 bài đứng sau 230 mục của nhóm V, OpenAlex ghi (2026-12-29) 145 bài đóng, 29 bài đọc miễn phí trên trang nhà xuất bản nhưng không có giấy phép mở (bronze), 10 bài có bản lưu miễn phí (green), 18 bài gold, hybrid hoặc diamond. Vì vậy benchmark chỉ công bố DOI, câu hỏi và nhãn, kèm lệnh để người khác tự tải tóm tắt; không kèm chữ của tóm tắt hay bản dịch.
- Nhãn của 32 cặp V2: `tools/benchmark_checks_20261228/other_species_reading.tsv`. File có 59 dòng, vì lần đọc đầu dùng điều kiện rộng hơn; cột `kept_by_final_rules` đánh dấu 32 cặp được tính.
- Nhãn của các cặp đọc thử khác: `tools/benchmark_checks_20261228/named_together_reading.tsv`. File có 140 dòng; 125 dòng được tính, vì 2 cặp bị đọc hai lần và 13 cặp bị quy tắc khớp tên cuối cùng loại. Cột `reading` là lượt đọc đầu; cột `by_guide` là nhãn theo bản nháp hướng dẫn, dùng cho bảng ở mục 3.
- Nhãn của hai mẫu đọc sau: `tools/benchmark_checks_20261228/recorded_pairs_reading.tsv`. Mẫu `noSpeciesNamed` (45 cặp) dùng cho bảng thứ ba ở mục 3. Mẫu `threeOrMorePlantsListed` (40 cặp mà LOTUS liệt kê từ ba cây trở lên cho cùng một chất và một bài) thử xem dấu hiệu đó có giúp tìm bẫy khó không: chỉ 4 cặp là "không", nên không dùng.
- Bảng khả năng phát hiện tính bằng `metrics.mcnemar_power`, ví dụ `mcnemar_power(200, 0.20, 0.10)`. Khả năng đạt tiêu chí "không kém quá m điểm" tính bằng `metrics.not_worse_power`, ví dụ `not_worse_power(280, 0.05, 0.05, 0.08)`.
- Mẫu 300 bản ghi rút với seed 20261228. Manifest `data/manifests/benchmark-text-probe-20261228.json` ghi URL, thời điểm và SHA-256 của 18 phản hồi. Tóm tắt nằm ở `data/raw/` và không commit.
- Lệnh `match` cần các phản hồi đó trên máy. Tải lại bằng lệnh `probe` với mã mới thì có thể ra số hơi khác, vì hai nguồn cập nhật liên tục.
- Module chỉ đếm tên Việt, không in ra tên nào, để không ảnh hưởng việc ghi mù từ sách.
- Số cây của rutin (74 và 25) đếm trực tiếp từ file metadata của LOTUS, không nằm trong profile.
- Phép đo trên cả 75.118 bản ghi: cách chạy ở [PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md), mục 10.
- Phép tra tên 18 bản ghi: `tools/benchmark_checks_20261228/congener_names.py` và `.tsv`. Tra ngày 2026-12-28 với GBIF backbone 2023-08-28 và Catalogue of Life 2026 Base (DOI 10.48580/dgzzv).
