# Benchmark P3: dữ liệu đỡ được gì, và bản nháp thiết kế

Cập nhật: 2026-12-28. **Bản nháp, chờ bạn và thầy quyết (mục 6).** Chưa có câu hỏi nào được tạo và chưa có kết quả thực nghiệm nào.

## 1. Kết luận

1. **Đủ dữ liệu** cho câu hỏi dạng "chất nào được ghi nhận trong cây nào, theo bài báo nào".
2. **Chưa có dữ liệu** cho câu về công dụng, và cho câu "một tên Việt chỉ nhiều loài".
3. **Không lấy thẳng đáp án từ KG.** Trong mẫu 300 bản ghi, 6% có tóm tắt nêu một loài khác với loài được ghi. Đáp án chuẩn phải do người đọc nguồn xác nhận.
4. **Tách câu hỏi thành ba nhóm.** Nếu trộn chung, GraphRAG sẽ thắng RAG văn bản chỉ vì câu hỏi được sinh ra từ chính đồ thị.

## 2. Loại câu và số ứng viên

Bảng ghi sách có 300 loài. Pilot chốt chỉ khoảng 80 loài (48 loài pool A và 32 loài pool B có trong sách). Cột "80 loài" giả định 80 loài đầu bảng đều có trong sách, nên là số lạc quan.

"Chất tên ngắn" là chất có tên trong LOTUS dài tối đa 30 ký tự, ví dụ *quercetin*. Tên dài hơn thường là tên hệ thống, khó đưa vào câu hỏi.

| Mã | Câu hỏi | Đơn vị đếm | 300 loài | 80 loài |
|---|---|---|---|---|
| V1 | Chất C có được ghi nhận trong cây T không? Theo bài nào? | cặp chất–cây | 46.163 | 18.617 |
| G1 | Cây T có những chất nào? | cây có tối đa 20 chất | 66 | **8** |
| G1a | Bài P ghi nhận những chất nào trong cây T? | cặp cây–bài có 2–10 chất | 7.692 | 3.168 |
| G1b | Cây T có những chất nào thuộc nhóm N (ví dụ flavonol)? | cặp cây–nhóm có 2–10 chất | 4.136 | 1.637 |
| G2 | Chất C có ở những cây nào? | chất tên ngắn có ở 2–5 cây | 2.420 | 1.204 |
| G3 | Hai cây T1 và T2 cùng có chất nào? | cặp cây chung 1–5 chất | 17.434 | 1.621 |
| G4 | Trong họ F, cây nào có chất C? | cặp họ–chất có 2–5 cây | 3.055 | 694 |
| K1 | Chất C có trong cây T không? (KG không có bản ghi) | cặp chất–cây | 961.169 | 113.938 |
| K2 | Tên Việt N chỉ cây nào? (N chỉ nhiều loài) | tên dùng chung trong pilot | **0** | **0** |
| K3 | Công dụng, liều dùng, tác dụng phụ | viết tay | — | — |

- **Bỏ G1.** Các cây đầu bảng được nghiên cứu nhiều nên danh sách chất rất dài. G1a và G1b thay được.
- **G4** dùng phân cấp của VHO nối với dữ liệu LOTUS. Đây là loại câu cho thấy hai tầng có ích.
- **K2** chưa làm được. Xét toàn bộ LOTUS, Wikidata cũng chỉ có 35 tên Việt gắn với từ hai mục trở lên, và 5 tên chạm tới 300 loài. Một số trong đó có thể là hai mục của cùng một loài. Phải chờ dữ liệu từ sách.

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
- Nếu tỷ lệ này giữ nguyên ở pilot 80 loài, có khoảng 1.300–2.600 cặp chất–cây kiểm được bằng tóm tắt. Đủ cho benchmark vài trăm câu.
- Tóm tắt là tiếng Anh. Người gán nhãn phải đọc được tóm tắt tiếng Anh.

## 4. Bốn cái bẫy

**Một chất, nhiều mã.** LOTUS ghi mỗi dạng lập thể thành một InChIKey riêng.
- Rutin đủ lập thể có ở 74 cây trong 300 loài. Bản không ghi lập thể, mang tên "Vitamin P", có ở 25 cây.
- Với 2.211 trong 10.243 chất tên ngắn (22%), gộp các dạng lại thì danh sách cây dài thêm.
- Gộp hết cũng sai: catechin và epicatechin cùng khung nhưng là hai chất khác nhau.

**Một cây, nhiều tên.** Ở 22% bản ghi trong mẫu, LOTUS liệt kê thêm loài khác cùng chi cho cùng chất và cùng bài.
- Ví dụ: tóm tắt của bài `10.1055/s-2006-962657` chỉ nói về *Citrus depressa*. LOTUS ghi ba loài: *C. depressa*, *C. reticulata* và *C. deliciosa*.
- Chưa thể nói LOTUS sai. Bài báo LOTUS cho biết một tên gốc có thể ứng với nhiều tên chấp nhận, và toàn văn có thể nêu thêm loài.

**"Không có ghi nhận" khác "không có".** KG chỉ biết điều đã công bố và đã được LOTUS thu. Đáp án đúng cho K1 là "không tìm thấy ghi nhận trong KGVHerb bản X", không phải "cây này không có chất đó".

**Chọn câu theo tóm tắt thì mẫu bị lệch.** Tóm tắt thường chỉ nêu chất mới hoặc chất chính của bài. Nhóm V vì vậy không đại diện cho mọi bản ghi, và báo cáo phải nói rõ điều này.

## 5. Thiết kế đề xuất

**Ba nhóm, khoảng 250 câu**

| Nhóm | Gồm | Số câu | So sánh được |
|---|---|---|---|
| V: kiểm được bằng tóm tắt | V1, và G1a khi tóm tắt nêu đủ các chất | 100 | RAG văn bản, text-to-Cypher và GraphRAG trên cùng chứng cứ |
| G: chỉ có trong đồ thị | G1a, G1b, G2, G3, G4, và câu đếm | 100 | Text-to-Cypher với phương pháp của mình |
| K: nên từ chối hoặc hỏi lại | K1, K3, và K2 nếu sách cho đủ tên | 50 | Khả năng từ chối |

Khoảng tin cậy 95% của một tỷ lệ rộng tối đa ±9,8 điểm với 100 câu và ±13,9 điểm với 50 câu. Vì vậy chỉ kết luận theo nhóm, không kết luận theo từng loại câu.

**Tên Việt là một điều kiện riêng.** Mỗi câu của nhóm V và G có hai bản: một bản gọi cây bằng tên khoa học, một bản bằng tên Việt lấy từ sách. Chênh lệch giữa hai bản đo đúng phần khó của việc nối tên Việt với loài.

**Đáp án chuẩn**
- **Nhóm V:** hai người độc lập đọc tóm tắt và trả lời "nguồn có nói chất C có trong cây T không?". Chỉ giữ bản ghi mà cả hai trả lời "có". Làm thử 50 mục, tính độ đồng thuận, sửa hướng dẫn, rồi mới làm tiếp.
- **Nhóm G:** đáp án là kết quả của truy vấn viết tay trên một snapshot cố định, có người thứ hai kiểm truy vấn. Đọc nguồn của một mẫu nhỏ để ước lượng tỷ lệ bản ghi sai.
- **Nhóm K:** với K1, người kiểm phải chắc rằng các tóm tắt đã có về cây đó không nêu chất đó.

**Chia tập:** theo cây, không theo câu. Một cây chỉ nằm ở tập dev hoặc tập test.

**Cách chấm**
- Đáp án dạng tập: precision, recall, F1 trên mã thực thể.
- Trích dẫn, hai lớp: câu trả lời có khớp bản ghi được trích không; bản ghi có khớp bài gốc không (chỉ nhóm V).
- Từ chối: precision và recall, ghi rõ công thức đã dùng.
- So hai hệ: kiểm định ghép cặp trên cùng bộ câu, với N là số câu.

## 6. Cần quyết

| # | Câu hỏi | Mình đề xuất |
|---|---|---|
| 1 | Gộp các dạng lập thể thế nào? | Hỏi về một chất cụ thể (V1, G2, G4): chỉ chọn chất mà gộp hay không đều ra cùng danh sách cây (8.032 chất tên ngắn). Các câu liệt kê hoặc đếm chất: chấm theo khung phân tử, báo cáo thêm theo mã đầy đủ |
| 2 | Nhãn có mấy mức? | Có / không / không đánh giá được. Chỉ thêm "một phần" nếu 50 mục thử cho thấy cần |
| 3 | Người gán nhãn được tra bảng đồng nghĩa không? | Được, dùng bảng mình sinh từ GBIF. Mục đúng nhờ đồng nghĩa được đánh dấu riêng để báo cáo cả hai cách tính |
| 4 | Có làm K2 (tên Việt chỉ nhiều loài) không? | Ghi sách xong thì đếm. Dưới 20 tên thì chỉ nêu làm ví dụ, không tính điểm |
| 5 | Gặp tên chỉ nhiều loài, thế nào là đúng? | Chấp nhận cả liệt kê lẫn hỏi lại, miễn là nêu từ hai loài trở lên |
| 6 | Ai là người gán nhãn thứ hai? | Bạn tìm giúp: cần đọc được tóm tắt tiếng Anh, không cần học Dược |
| 7 | Có phát hành tóm tắt kèm benchmark không? | Không. Chỉ phát hành DOI, nhãn và script tải lại. Điều khoản của từng nguồn chưa tra |

## 7. Việc kỹ thuật phải làm trước

- **Tên hợp chất:** node `Compound` ở tầng 2 hiện chỉ có InChIKey. LOTUS có tên cho 24.962 trong 25.840 chất (97%).
- **Nhóm chất:** cần cho G1b. LOTUS có lớp NPClassifier cho 23.535 chất (91%). Lớp này do mô hình gán, nên phải ghi là dữ liệu suy ra.
- **Bảng đồng nghĩa** của các loài pilot, lấy từ GBIF.
- **Bảng gán nhãn** cho nhóm V, kèm lệnh kiểm tra và tính độ đồng thuận.

## 8. Tái lập

```powershell
$env:PYTHONPATH='src'
.\venv\Scripts\python.exe -B -m vietherb_benchmark.feasibility counts --id benchmark-counts-20261228
.\venv\Scripts\python.exe -B -m vietherb_benchmark.feasibility counts --id benchmark-counts-first80-20261228 --first 48 32
.\venv\Scripts\python.exe -B -m vietherb_benchmark.feasibility match --id benchmark-text-probe-20261228
```

- Kết quả nằm ở `data/profiles/benchmark-*.json`. Từng bản ghi của mẫu nằm ở `data/derived/benchmark-text-probe-20261228.tsv`.
- Mẫu rút với seed 20261228. Manifest `data/manifests/benchmark-text-probe-20261228.json` ghi URL, thời điểm và SHA-256 của 18 phản hồi. Tóm tắt nằm ở `data/raw/` và không commit.
- Lệnh `match` cần các phản hồi đó trên máy. Tải lại bằng lệnh `probe` với mã mới thì có thể ra số hơi khác, vì hai nguồn cập nhật liên tục.
- Module chỉ đếm tên Việt, không in ra tên nào, để không ảnh hưởng việc ghi mù từ sách.
- Số cây của rutin (74 và 25) đếm trực tiếp từ file metadata của LOTUS, không nằm trong profile.
