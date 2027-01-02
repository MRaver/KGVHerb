# Phương pháp hỏi đáp (đóng góp C3): bản nháp thiết kế

Cập nhật: 2027-01-02. Các điểm ở mục 8 đã quyết theo đề xuất. Mục 10–12 là lượt chạy thử trên các loài để thử; **kết quả trên tập chính thức ở mục 14**, mới có ba trong bốn model. Số về dữ liệu là số đã đo; chỗ nào là dự đoán thì ghi rõ.

## 1. Ý chính

Hệ hỏi đáp trên KG thường tin mọi bản ghi mà nó lấy ra được. Với KG của mình, làm vậy có hai lỗ hổng. Cả hai có thật trong dữ liệu, không phải giả lập:

- **Có bản ghi mà bài được dẫn không đỡ.** Ở 6% bản ghi, tiêu đề và tóm tắt của bài chỉ nói về loài khác cùng chi ([PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md)).
- **Có điều tóm tắt nói rõ mà KG không ghi.** Ở 80 loài đầu bảng có 459 cặp cây–chất được một tóm tắt nêu cùng nhau nhưng không có bản ghi. Đọc thử 77 cặp thì 23% được tóm tắt nói rõ là có.

Vì vậy hệ đề xuất làm thêm hai việc:
1. trước khi dùng một bản ghi, mở **chính bài mà bản ghi dẫn** để kiểm;
2. tìm trong các tóm tắt những gì KG chưa có.

Cả hai nơi đều không có chứng cứ thì trả lời "không tìm thấy".

## 2. Các hệ sẽ so sánh

| Hệ | Chứng cứ | Kiểm gì | Có để biết |
|---|---|---|---|
| LLM không có dữ liệu | Không | – | LLM đã nhớ sẵn bao nhiêu |
| RAG văn bản | 10 tóm tắt | – | Một mình văn bản được tới đâu |
| Text-to-Cypher | Kết quả của câu Cypher do LLM viết, kiểu VietMedKG | – | Một mình đồ thị được tới đâu |
| Ghép | Bản ghi, tóm tắt của bài được dẫn, và 10 tóm tắt như trên | – | Ghép hai nguồn có ích không |
| Ghép, tự kiểm | Như hệ ghép | LLM xem lại **câu trả lời** của chính nó | Cách làm của các bài gần đây (mục 7) |
| **Đề xuất** | Như hệ ghép | Kiểm **từng bản ghi** trước khi trả lời | Kiểm bản ghi có ích không |

- Ba hệ cuối dùng cùng chứng cứ và cùng cách tra đồ thị, chỉ khác bước kiểm.
- Mọi hệ có đọc tóm tắt đều dùng chung một phép tìm: lấy trước các tóm tắt nêu cả cây lẫn chất (so tên, có dùng tên đồng nghĩa), rồi thêm kết quả BM25 cho đủ 10. Lý do ở mục 5.
- **Mọi hệ có đọc tài liệu dùng chung một định nghĩa "có":** tiêu đề hoặc tóm tắt nói chất được phân lập, tìm thấy hoặc đo được trong chính cây đó. Không tính thuốc thử, chất được cho thêm vào, chất của cây khác kể cả loài cùng chi, dẫn xuất khi bài không báo cáo chính chất đó, hay gen và enzyme. Nếu chỉ hệ đề xuất có định nghĩa này thì nó thắng nhờ lời dặn, không phải nhờ bước kiểm.
- Kèm theo luôn có các mốc không dùng LLM ([BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md), mục 4).

## 3. Hệ đề xuất làm gì

1. **Nhận tên.** Nối tên Việt, tên khoa học, tên đồng nghĩa và tên chất trong câu hỏi với mã trong KG. Tên Việt chỉ nhiều loài thì giữ cả các loài đó, không tự chọn một.
2. **Tra đồ thị.** LLM lập một kế hoạch ngắn từ vài phép cơ bản: lọc bản ghi theo cây, chất, bài báo, nhóm chất hoặc họ; lấy cột cần hỏi; đếm; dùng kết quả để lọc tiếp. Code kiểm kế hoạch rồi chạy. Mình không để LLM tự viết Cypher, vì mỗi bản ghi trong KG là một node riêng để giữ nguồn, nên câu Cypher dài. Trên các đồ thị của [CypherBench](https://arxiv.org/abs/2412.18702), model tốt nhất cũng chỉ viết đúng 62% số câu, còn llama3.1-8b được 19%.
3. **Gom chứng cứ.** Với mỗi bản ghi, lấy tiêu đề và tóm tắt của bài được dẫn. Thêm các tóm tắt từ phép tìm chung.
4. **Đọc và kiểm.** Mỗi bản ghi được xếp vào một trong bốn mức ở bảng dưới. Tóm tắt tìm thêm chỉ được tính khi LLM đọc thấy nó nói rõ cây có chất.
5. **Trả lời**, kèm DOI và mức của từng ý. Câu hỏi về liều dùng hay hiệu quả chữa bệnh thì từ chối.

| Mức | Khi nào | Tỷ lệ bản ghi (*) | Dùng thế nào |
|---|---|---|---|
| Được xác nhận | Tóm tắt nêu cả cây lẫn chất, và LLM đọc thấy tóm tắt nói cây có chất | tối đa 9% | Dùng |
| Đúng cây | Bài nói về đúng cây, tóm tắt không nhắc tới chất | 53% | Dùng, ghi chú "tóm tắt không nêu chất này" |
| Không đỡ | Bài chỉ nói về loài khác cùng chi, hoặc LLM đọc thấy chất không phải của cây | ít nhất 6% | Không dùng làm căn cứ, nhưng nói cho người hỏi biết |
| Không kiểm được | Không có tóm tắt, tóm tắt không nêu loài nào, hoặc tên đồng nghĩa mơ hồ | 32% | Dùng, ghi chú "chưa kiểm được" |

(*) Trong 28.059 bản ghi của 80 loài đầu bảng, sau khi gộp các dạng lập thể của một chất.

Ba điều rút ra từ số liệu:
- **Không được bỏ mọi bản ghi chưa xác nhận.** Tóm tắt thường chỉ nêu chất chính của bài. Bỏ hết thì mất hơn 90% dữ liệu.
- **So tên là chưa đủ.** So tên không cần LLM, và khi nó báo "loài khác" thì gần như luôn đúng (56 trong 59 cặp đọc thử). Nhưng nó chỉ bắt được khoảng 40% số bản ghi mà tóm tắt không đỡ. Phần còn lại phải có LLM đọc. Con số 40% là ước lượng thô, từ một lượt đọc của agent.
- **LLM không phải đọc nhiều.** Chỉ khoảng 11% số cặp cây–chất trong KG (3.805 trên 36.058) có bài được dẫn nêu cả cây lẫn chất trong tiêu đề hoặc tóm tắt. Các cặp khác chỉ cần so tên.

## 4. Dự đoán, viết trước khi chạy

1. Không hệ một nguồn nào làm tốt cả hai nhóm câu. RAG văn bản không trả lời được nhóm G. Text-to-Cypher sai ở khoảng hai phần năm số câu "có" của V1 (chỗ KG thiếu) và sai mọi câu V2.
2. Hệ ghép làm được cả hai nhóm. Nhưng ở V2 nó kém RAG văn bản, vì bản ghi kéo nó sang "có".
3. Hệ đề xuất không bị kéo như vậy, và không kém hệ ghép ở V1 và nhóm G.

**Rủi ro lớn nhất:** khi được đưa tóm tắt, một LLM mạnh có thể tự nhận ra bài nói về loài khác. Khi đó hệ ghép cũng đúng, và bước kiểm không thêm gì. Phải thử điều này đầu tiên, trên 141 loài để thử. Nếu xảy ra thì trọng tâm của bài chuyển sang benchmark và phép đo chất lượng trích dẫn của KG.

## 5. So sánh thế nào cho công bằng

**Tiêu chí đặt trước.** Bước kiểm được coi là có ích khi cả ba điều đều đúng:
- hệ ghép sai ít nhất 20% số câu V2, tức là không kiểm thì có hại thật;
- hệ đề xuất không kém hệ ghép quá 8 điểm trên V1 và G gộp lại (280 câu), tính theo cận dưới của khoảng tin cậy 95%;
- phần LLM đọc tóm tắt đúng hơn mẹo đếm từ khóa, vốn đã đúng 65% câu "có" và 78% câu bẫy.

Vì sao là 8 điểm: nếu hai hệ thật sự ngang nhau, và mỗi hệ đúng riêng 5–10% số câu, thì mức 8 điểm đạt được 85–99% số lần. Mức 5 điểm chỉ đạt được 47–76%, tức dễ trượt oan.

**Bốn cái bẫy khi chấm:**
- **Hệ nào luôn nói "không" sẽ đúng hết câu bẫy và V2.** Vì vậy luôn báo cáo kèm điểm trên câu "có".
- **Câu V2 được chọn bằng chính phép so tên của hệ đề xuất**, nên hệ đó đúng gần hết theo định nghĩa. V2 chỉ dùng để đo các hệ khác tin nhầm bao nhiêu.
- **Câu V1 cũng được chọn bằng phép so tên**, nên tìm theo tên luôn thấy đúng tóm tắt, còn BM25 thì trượt 11% cặp có bản ghi và 25% cặp không có bản ghi. Vì vậy mọi hệ dùng chung phép tìm. V1 đo khả năng đọc, không cho biết hệ nào tìm giỏi hơn.
- **Các phép tra ở bước 2 do mình soạn khi đã biết các loại câu nhóm G.** Vì vậy hơn text-to-Cypher ở nhóm G chỉ nói về cách tra, không nói về bước kiểm.

**Chấm riêng bước kiểm.** Lấy các cặp V1 đã gán nhãn "có", "không", "không rõ", so nhãn với kết luận của bước đọc, dùng cả các cặp "không rõ".

**Nhãn do một người gán.** Dự án chưa có người gán nhãn thứ hai. Vì vậy chỉ báo cáo được độ nhất quán của một người với chính mình khi gán lại một phần (*intra-annotator agreement*), không phải độ đồng thuận giữa hai người, và phải ghi là giới hạn. Nếu dùng một LLM làm người đọc thứ hai thì báo cáo riêng, và LLM đó không được là model đang chạy các hệ. Cách làm ở [SOURCE_LABEL_GUIDE.md](annotation/SOURCE_LABEL_GUIDE.md).

**Mọi hệ dùng chung** LLM, bước nhận tên, kho tóm tắt, phép tìm và mẫu câu trả lời. Trong [một bài KG-RAG y sinh](https://doi.org/10.1093/bioinformatics/btae560), text-to-Cypher tụt từ 75% xuống 0% chỉ vì tên bệnh bị viết thường. Thắng một baseline hỏng như vậy thì không chứng minh được gì. Text-to-Cypher cũng được cho một bản đồ thị phẳng (cây nối thẳng với chất, DOI ghi trên cạnh).

**Tái lập**
- Chỉnh prompt chỉ trên các loài để thử. Lưu gói chứng cứ, SHA-256 của từng prompt và mọi câu trả lời thô.
- **Mỗi hệ chạy ít nhất ba lần.** Điểm của một câu là trung bình của các lượt, rồi mới so hai hệ. Báo cáo cả điểm của từng lượt (`evaluate score` nhận nhiều file). Cách gộp này chốt ngày 2026-12-29, trước khi có lượt chạy chính thức nào.
- **Model mở** dễ tái lập hơn: ghim phiên bản llama.cpp và file model bằng SHA-256, nhiệt độ 0, seed cố định. Chạy nhiều câu cùng lúc trên GPU vẫn có thể lệch chút ít, nên chạy lại một phần để đo.
- **Model trả phí:** các model Claude hiện nay không nhận tham số nhiệt độ, và nhà cung cấp có thể ngừng một model. Vì vậy phải chạy lại một phần số câu và báo cáo độ dao động, kèm mã model và ngày chạy.
- **Câu trả lời không đọc được** (sai định dạng, bị cắt giữa chừng, model từ chối) được đếm và báo cáo riêng cho từng hệ. Khung chấm tính chúng là **sai** ở mọi câu, kể cả câu bẫy, để không lẫn với "không tìm thấy". Với hệ đề xuất, câu trả lời bị coi là không đọc được khi có lượt đọc hỏng mà không lượt nào ra "có".

**Bỏ hoặc thay từng phần để xem phần nào có tác dụng:**
- chỉ so tên, không cho LLM đọc tóm tắt (`names-only`);
- LLM đọc hết các tóm tắt nêu tên chất, không cho phép so tên loại trước bài nào (`proposed-llm`). Hệ này không dính cái bẫy V2 ở trên, nên nó cho biết riêng bước đọc bắt được bao nhiêu bản ghi sai loài;
- LLM đọc mọi tóm tắt đó trong một prompt nhưng vẫn phải ghi nhãn và câu trích cho từng bài (`proposed-listed`). So với `proposed-llm`, hệ này cho biết việc đọc riêng từng bài có ích gì không, vì ở cả câu liệt kê (mục 12) lẫn câu có/không (mục 10) đều chưa thấy;
- hệ ghép không có định nghĩa "có" trong prompt (`joint-plain`), để biết phần lợi nào đến từ lời dặn;
- thay bước kiểm bằng cách đếm số nguồn nói giống nhau (cách của BioWeave, mục 7);
- không tìm thêm trong tóm tắt;
- không dùng tên đồng nghĩa;
- chỉ đồ thị, không văn bản (so được thẳng với text-to-Cypher);
- RAG văn bản chỉ dùng BM25, để biết khâu tìm làm mất bao nhiêu;
- ở nhóm G, thay tên bằng mã ngẫu nhiên để loại phần LLM nhớ sẵn (ý của BRINK).

## 6. Khối lượng chạy

**Đã đo** trên 97 câu thử của nhóm V. Đây là độ dài prompt, chưa phải kết quả của LLM:

| Hệ | Số prompt | Số ký tự |
|---|---|---|
| `closed`: LLM không có dữ liệu | 97 | 38.731 |
| `text`: RAG văn bản | 97 | 511.853 |
| `joint`: ghép | 97 | 559.274 |
| `joint-checked`: ghép, tự kiểm | 194 | 1.141.246 |
| `proposed`: đề xuất | 177 | 286.199 |
| `proposed-llm`: bỏ phép so tên | 204 | 326.905 |
| `joint-plain`: bỏ định nghĩa | 97 | 513.490 |

- Năm hệ đầu cộng lại khoảng 26.200 ký tự cho một câu, tức **khoảng 7.500 token** nếu coi một token là 3,5 ký tự (giả định, chưa đo bằng tokenizer thật). Bản trước ghi 23.000 token, cao gấp ba, vì lấy tóm tắt dài 980 ký tự. Trong 97 gói này, tóm tắt trung bình chỉ 583 ký tự, và 41% số bài chỉ có tiêu đề.
- Prompt dài nhất là 15.028 ký tự.
- Hệ đề xuất đọc ít nhất trong các hệ có đọc tài liệu, dù gọi LLM nhiều lần hơn hệ ghép.

**Ước lượng cho cả benchmark: khoảng 8–11 triệu token đầu vào cho mỗi LLM.**
- 420 câu và khoảng 310 bản tên Việt, mỗi bản 7.500 token: 5,5 triệu.
- Các lượt bỏ từng phần, chỉ với bản tên khoa học: tối đa thêm khoảng 5,5 triệu.
- Ước lượng này coi câu nhóm G và K dài như nhóm V, và chưa tính text-to-Cypher. Cả hai đều chưa đo.

**Nếu dùng API trả phí** (giá Anthropic xem ngày 2026-12-28, chạy một lần, tính theo mức cao 11 triệu token rồi cộng 30% vì tokenizer mới của họ tạo nhiều token hơn):

| Model | Đầu vào, giá thường | Đầu vào, giá batch |
|---|---|---|
| Haiku 5.5 | khoảng 1,4 USD | khoảng 0,7 USD |
| Sonnet 5.6 | khoảng 29 USD | khoảng 14 USD |
| Opus 5.6 | khoảng 57 USD | khoảng 29 USD |

Đây là ước lượng và **chưa gồm đầu ra**. Token suy nghĩ cũng tính tiền như đầu ra, và giá mỗi token đầu ra gấp năm lần đầu vào, nên phần này có thể bằng hoặc hơn phần đầu vào. Phải đo trên vài chục câu trước khi chạy hết.

**Thời gian GPU cho lượt chính thức, ước lượng từ thời gian đã đo** (2 × T4 trên Kaggle, 249 câu có/không × 5 hệ gồm `closed`, `text`, `joint`, `proposed`, `proposed-listed`; 199 câu nhóm G × 3 hệ; mỗi hệ ba lần): Qwen3.8-27B khoảng 7,5 giờ, Qwen4-35B 3,3 giờ, gpt-oss-20b 3 giờ, Qwen3.5-9B 2,5 giờ. Tổng khoảng 16 giờ máy, chưa tính tải model. Thêm `proposed-llm` thì khoảng 19 giờ. Hạn mức GPU miễn phí mà Kaggle hiển thị là 30 giờ một tuần.

**Máy để chạy.** Máy chứa repo có GPU 4 GB, và Windows đang chặn llama.cpp vì bản này không có chữ ký số. Không tắt lớp bảo vệ đó. Model mở vì vậy chạy trên Kaggle hoặc Colab.

## 7. Công trình gần nhất

| Công trình | Giống ở đâu | Khác ở đâu |
|---|---|---|
| [ProVe](https://doi.org/10.3233/SW-233467) (2023) | Kiểm một phát biểu của Wikidata bằng chính trang web mà nó dẫn | Không hỏi đáp. Kiểm cả KG, không phải lúc trả lời |
| [PAGORAG](https://arxiv.org/abs/2612.08561), [A2RAG](https://arxiv.org/abs/2601.21162) (2026) | GraphRAG có kiểm chứng cứ, thiếu thì tìm lại hoặc từ chối | Kiểm **câu trả lời** (PAGORAG kiểm từng ý) với đoạn văn đã lấy. Đồ thị được rút từ chính kho văn bản |
| [GraphRAGProv](https://arxiv.org/abs/2610.37237) (2026) | Mỗi phát biểu nối về đoạn văn gốc, cho thấy lỗi ngay cả khi đáp án đúng | Đồ thị cũng do LLM rút ra. Người dùng tự mở đoạn văn để kiểm |
| [BRINK](https://arxiv.org/abs/2508.08344) (EACL 2026) | Đo GraphRAG khi KG thiếu dữ kiện | Tác giả tự xóa dữ kiện để tạo chỗ thiếu |
| [NGDBench](https://arxiv.org/abs/2603.05529) (2026) | Đo text-to-Cypher và GraphRAG trên đồ thị có nhiễu, có cả câu đếm | Ở ba miền có cấu trúc, nhiễu do tác giả thêm vào đồ thị sạch. Ở hai miền còn lại, lỗi đến từ khâu rút đồ thị tự động. Trong phần đã đọc không thấy hệ nào mở nguồn của bản ghi (chưa đọc phụ lục) |
| [Grider và cs.](https://ceur-ws.org/Vol-4312/paper30.pdf) (RAGE-KG 2026) | Đo KG-RAG y sinh khi ngữ cảnh sai: độ đúng trung bình 59,83%, so với 66,28% khi ngữ cảnh đúng | Chỉ kiểm phát biểu có/không. Đồ thị được rút từ một văn bản đỡ hoặc một văn bản trái với phát biểu, không phải trích dẫn nhầm trong một KG có sẵn |
| [BioMedHop](https://arxiv.org/abs/2606.16211) (2026) | Hỏi đáp y sinh, ghép KG với văn bản. Hệ BioWeave của họ chấm độ tin của **từng mẩu chứng cứ**, kể cả đường đi trong KG | Độ tin tính từ loại nguồn và số nguồn khác nói giống nhau, không mở bài mà bản ghi dẫn. Đáp án lấy từ mẫu trên KG |
| [Lee và cs.](https://arxiv.org/abs/2611.37839) (11/2026) | LLM chấm **từng tài liệu** trước, rồi code dùng điểm đó để chọn. Họ thấy chấm một lần là đủ, chấm lại hay thêm vai không hơn | Chấm tài liệu có liên quan tới câu hỏi không, để chọn đoạn đưa vào prompt; câu trả lời vẫn do LLM viết. Mỗi tài liệu một lượt gọi. Trong phần đã đọc (tới khoảng mục 5.4) không có bản ghi KG hay câu liệt kê |
| [Chain-of-Note](https://aclanthology.org/2024.emnlp-main.813/) (EMNLP 2024) | LLM ghi nhận xét cho từng đoạn rồi mới trả lời, trong cùng một đầu ra | LLM tự kết luận, không có luật nào quyết thay. Không có KG |
| [Kang và cs.](https://arxiv.org/abs/2606.15833) (2026) | Kiểm một cạnh của KG bằng văn bản ngay lúc hỏi đáp; không có văn bản đỡ thì bỏ | Kiểm cạnh **mới được đề xuất** để vá chỗ thiếu, bằng đoạn tìm được trên Wikipedia, không phải bản ghi có sẵn với bài mà nó dẫn |
| [Adam và Kliegr](https://arxiv.org/abs/2409.07507) (2025) | LLM kiểm phát biểu của KG bằng văn bản, có thử trên dữ liệu y sinh (BioRED: precision 88%, recall 44%) | Văn bản lấy từ tìm kiếm web hoặc Wikipedia. Mới đọc tóm tắt của bài |
| [MetaboT](https://arxiv.org/abs/2510.01724) (2025) | Hỏi đáp trên KG hóa thực vật | LLM viết SPARQL. Không thấy phần kiểm bài báo được dẫn |
| [VietMedKG](https://doi.org/10.1145/3744740) (2025) | Tiếng Việt, y học cổ truyền | Repo của họ không có nguồn cho từng dữ kiện (mình chưa đọc bản tạp chí) |

**Phần có thể là của mình:**
1. Chỗ sai và chỗ thiếu của KG là có thật, và nhãn do người đọc nguồn gán.
2. Mỗi bản ghi được kiểm với chính bài nó dẫn, ngay trong lúc trả lời.
3. Câu hỏi và tên cây tiếng Việt, chứng cứ tiếng Anh.

**Không phải của mình:** việc bắt LLM ghi nhãn từng tài liệu trước khi trả lời (Chain-of-Note, Lee và cs. đã làm). Ở mục 12, phần khác là nhãn được ghi cho **từng trích dẫn của một bản ghi KG** và code dùng nhãn đó để bỏ mục khỏi danh sách trả lời. Khi viết bài phải dẫn hai công trình này và nói đúng chỗ khác.

**Chưa được viết "đầu tiên".** Mình mới tìm bằng 19 truy vấn web và mở bản arXiv (hoặc bản hội thảo) của các bài trên, nhiều bài chỉ đọc một phần. 7 truy vấn ngày 2026-12-29 nhắm vào việc kiểm từng trích dẫn và trích dẫn nhầm loài: không thấy bài nào kiểm bản ghi cây–chất với bài mà nó dẫn trong lúc trả lời. Không thấy chưa có nghĩa là không có. Đợt đọc L3 phải tìm có hệ thống.

## 8. Đã quyết tạm

Các điểm này quyết tạm theo đề xuất để làm tiếp. Người dùng có thể đổi bất cứ lúc nào, trừ điểm 5: tiêu chí không đổi sau khi đã thấy kết quả trên tập test.

| # | Câu hỏi | Quyết tạm |
|---|---|---|
| 1 | Trọng tâm của C3 là gì? | Kiểm bản ghi với chính bài mà nó dẫn. Phải thử sớm rủi ro ở mục 4; nếu nó xảy ra thì chuyển trọng tâm như đã ghi ở đó |
| 2 | Dùng LLM nào? | Model mở trước: Qwen3.5-9B, gpt-oss-20b, Qwen3.8-27B, Qwen4-35B-A3B, chạy trên Kaggle. Phiên bản và SHA-256 ghim trong `vietherb_graphrag.notebook`. Model trả phí là tùy chọn, để biết kết luận có phụ thuộc model không |
| 3 | Hệ đề xuất dùng kế hoạch gồm các phép cơ bản hay Cypher tự do? | Kế hoạch (mục 3). Text-to-Cypher vẫn có mặt làm baseline |
| 4 | Có thử phép tìm bằng embedding không? | Chỉ khi kịp. Nó chỉ cho biết thêm về khâu tìm |
| 5 | Tiêu chí ở mục 5 | Giữ nguyên |

## 9. Tình trạng

| Việc | Tình trạng (2027-01-02) |
|---|---|
| Gói chứng cứ cho một cặp cây–chất: bản ghi, bài được dẫn, tóm tắt, mức kiểm theo luật so tên | Xong: `vietherb_graphrag.evidence` |
| Prompt nháp và cách đọc câu trả lời của các hệ nhóm V | Xong: `vietherb_graphrag.systems` |
| Ghi prompt ra file, đọc câu trả lời về để chấm, chạy bằng LLM bất kỳ | Xong: `vietherb_graphrag.run` |
| Gửi prompt tới một máy chủ LLM, chạy tiếp được khi bị ngắt | Xong: `vietherb_graphrag.ask` |
| Notebook chạy bốn model mở trên Kaggle | Các lượt thử đã chạy bằng bản nháp trên Kaggle (2 × T4). Bản cho lượt chính thức: `vietherb_graphrag.notebook`, chạy mỗi hệ ba lần, ghi kèm SHA-256 của gói câu, code và model, chạy tiếp được khi phiên bị ngắt. Đã chạy thử trên Kaggle ngày 2026-12-29 bằng 36 câu thử, hai model nhỏ, hai lượt: đủ mọi câu trả lời, không câu nào bị cắt. Hai lượt giống nhau từng chữ ở 94/122 prompt (gpt-oss-20b) và 104/122 (Qwen3.5-9B) |
| 97 câu thử về các loài để thử | Có. Nhãn do agent đọc, nên chỉ dùng để thử, không phải kết quả cho bài báo |
| Chạy LLM thật | Lượt thử với 4 model: 97 câu nhóm V (mục 10) và 72 câu nhóm G (mục 11). Tập chính thức: ba model đã chạy và chấm ngày 2027-01-02 (mục 14), còn Qwen3.8-27B |
| So hệ với nhãn của người đọc, trên từng bài | Xong: `vietherb_graphrag.compare_labels` |
| Nhóm G: prompt lập kế hoạch, code chạy kế hoạch, hai mốc so sánh | Xong: `vietherb_graphrag.lists` và `vietherb_graphrag.lookup`, xem mục 11 |
| Nhóm G: text-to-Cypher | Xong: `list-cypher` và `vietherb_graphrag.cypher`. Đồ thị phẳng đã nạp 2026-12-29, đã chấm 72 câu thử (mục 11) |
| Câu liệt kê có bản ghi trích dẫn nhầm (thêm về sau, đã quyết làm) | Có code và 33 câu thử: `vietherb_graphrag.cited`, `vietherb_graphrag.citations`, đã chấm bốn model. Đã có lệnh rút 50 câu chính thức, bảng đọc và cách chấm; tiêu chí đã viết trước (mục 12). Người dùng đọc 107 mục bằng `doc-nhom-s.bat` |
| Nhóm K: câu phải từ chối | `vietherb_benchmark.refusals`: đã rút 30 câu K1 chính thức; K3 có 20 câu mẫu cho phần thử và 20 câu chính thức ([BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md) mục 5). Đã chạy thử trên các loài để thử (30 K1, 20 K3, bốn model): gần như mọi hệ đều từ chối đúng (mục 11) |

Tên và nhóm hợp chất đã có trong Neo4j từ 2026-12-29 ([KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md), mục 5b).

**Đồ thị phẳng cho text-to-Cypher**
- Dạng: `(:Plant {name, family})-[:HAS_COMPOUND {doi}]->(:Compound {name})-[:IN_CLASS]->(:Class {name})`. Cùng bản ghi với `list-graph`, chỉ bỏ các node ghi nguồn. Gồm 26.658 node và 227.392 quan hệ.
- Nằm trong database riêng `vietherb-flat`, không đụng tới `vietherb-test`. Đã tạo và nạp ngày 2026-12-29, người dùng đồng ý. Đọc lại khớp hoàn toàn (fingerprint `87d261a0…`), và truy vấn đúng của 8 loại câu cho đáp án đúng ở 320/320 câu. Lệnh `cypher plan` in ra ba câu mà quản trị phải chạy trước; `cypher load --write` ghi vào database còn trống; `cypher check` đọc lại toàn bộ và so 8 loại câu với đáp án tính bằng Python.
- Câu Cypher do LLM viết không đáng tin: câu có từ khóa ghi, gọi procedure, nạp file, gọi hàm có dấu chấm (như `apoc.…`) hoặc có mã `\u` thì bị từ chối. Phải chặn cả mã `\u` vì Neo4j đọc `L\u004fAD` thành `LOAD` (đã thử bằng `EXPLAIN`). Câu còn lại chạy bằng tài khoản chỉ đọc, tối đa 30 giây. Phải chặn trong code vì tài khoản chỉ đọc vẫn có quyền `LOAD CSV` (Neo4j cấp mặc định cho mọi tài khoản).
- Tên trong câu Cypher được nối với tên trong đồ thị bằng cùng một phép như `list-graph`, để không hệ nào mất điểm vì viết hoa hay tên đồng nghĩa.

## 10. Lượt thử đầu tiên, nhóm V (2026-12-28 và 29)

**Đây không phải kết quả của đề tài.** 97 câu này về các loài để thử, đáp án do một LLM đọc, và chúng được dùng để sửa prompt. Mỗi ô ghi số câu đúng: "có" (45 câu) / bẫy V1 (26) / V2 (26).

| Hệ | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B | Qwen3.8-27B |
|---|---|---|---|---|
| `closed` | 18 / 21 / 21 | 12 / 25 / 22 | 26 / 19 / 15 | 18 / 24 / 18 |
| `text` | 44 / 20 / 24 | 41 / 22 / 26 | 40 / 24 / 26 | 45 / 23 / 26 |
| `joint` | 44 / 22 / 23 | 43 / 23 / 16 | 41 / 24 / 25 | 45 / 25 / 25 |
| `joint-plain` | 45 / 20 / 19 | 43 / 19 / 10 | – | – |
| `joint-checked` | 45 / 20 / 21 | 42 / 23 / 23 | 42 / 23 / 24 | 45 / 24 / 24 |
| `proposed-llm`, prompt đọc 1 | 44 / 23 / 21 | 44 / 21 / 19 | – | – |
| `proposed-llm`, prompt đọc 2 | 41 / 23 / 24 | 43 / 21 / 25 | 44 / 25 / 25 | 45 / 26 / 26 |
| `names-only` (không gọi LLM) | 44 / 0 / 26 | như bên trái | như bên trái | như bên trái |

**So với nhãn của người đọc.** Người gán nhãn đọc 70 mục về các loài để thử. Bỏ 12 mục "không rõ" và mục 1 (đã dùng để thống nhất cách đọc), còn 57 mục: 26 "có", 31 "không". Nhãn đã khóa trước khi chấm. Mỗi ô: số mục giống nhau trên 57, và Cohen's κ.

| Hệ | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B | Qwen3.8-27B |
|---|---|---|---|---|
| `text` | 47 (0,64) | 47 (0,64) | 48 (0,68) | 50 (0,75) |
| `joint` | 47 (0,64) | 49 (0,72) | 48 (0,68) | 50 (0,75) |
| `joint-checked` | 48 (0,68) | 48 (0,68) | 49 (0,72) | 50 (0,75) |
| `proposed-llm`, prompt đọc 2 | 49 (0,71) | 47 (0,64) | 49 (0,71) | 50 (0,75) |
| `names-only` | 28 (0,05) | như bên trái | như bên trái | như bên trái |

Có 6 mục mà gần hết các model đều khác người đọc. Người gán nhãn xem lại và sửa cách hiểu ở 5 mục. Nhãn đầu vẫn giữ nguyên khi chấm; các lỗi này đã thành năm điều phải nhớ trong [hướng dẫn gán nhãn](annotation/SOURCE_LABEL_GUIDE.md).

**Nhận xét, còn phải kiểm trên tập chính thức:**
- **Chưa thấy bước đọc riêng từng bài hơn các hệ khác.** So từng cặp câu trên 97 câu (McNemar), `proposed-llm` với `text`, `joint` và `joint-checked` đều có p từ 0,125 trở lên. Trên nhãn của người đọc, các hệ chỉ chênh nhau một đến ba mục.
- Bản ghi của KG kéo gpt-oss-20b sang "có": thêm bản ghi thì V2 giảm từ 26 xuống 16. Các model khác gần như không bị (24 xuống 23 ở Qwen3.5-9B, 26 xuống 25 ở hai model còn lại).
- **Rủi ro lớn nhất ở mục 4 đã hiện ra trong lượt thử.** `joint` sai 3, 10, 1 và 1 trong 26 câu V2 (12%, 38%, 4%, 4%, theo thứ tự cột). Tiêu chí thứ nhất ở mục 5 đòi ít nhất 20%, nên ba trong bốn model không đạt: các model này tự nhận ra bài nói về loài khác, và bước kiểm không còn gì để sửa. Tiêu chí được xét trên tập chính thức và không đổi. Nhưng nếu ở đó cũng vậy, trọng tâm của bài chuyển sang benchmark và phép đo chất lượng trích dẫn, như đã viết trước ở mục 4.
- Lời dặn thế nào là "có" giúp nhiều ở cả hai model đã thử (`joint` so với `joint-plain`).
- Ở nhóm V, RAG văn bản không kém hệ nào: câu nhóm V được chọn từ các cặp có trong tóm tắt. Lý do cần KG phải đến từ nhóm G (mục 11) và từ 89% số cặp mà tóm tắt không nêu.

**Hai lỗi do cách làm, đã sửa:**
1. *Kiểm câu trích quá cứng.* Bản đầu đòi câu trích giống từng chữ. Qwen3.5-9B đọc đúng nhưng hay lược bằng "..." hoặc sửa lỗi chính tả của bài, nên mất 7 câu "có". Luật mới: cắt câu trích ở "...", mỗi phần phải có trong bài, và một phần dài được lệch tối đa một phần mười. Các bảng trên chấm theo luật mới.
2. *Prompt đọc bài không hỏi chất lấy từ cây nào.* Gần hết các câu V2 sai là do bài nói rõ một loài khác cùng chi mà model vẫn trả lời "có". Prompt đọc 2 bắt model ghi tên cây trong bài trước khi kết luận. Ở hai model chạy cả hai bản, V2 tăng từ 21 lên 24 và từ 19 lên 25, còn câu "có" giảm từ 44 xuống 41 và 43. Prompt 2 được sửa trên chính 97 câu này, nên mức tăng đó phải đo lại trên tập chính thức.

**Chạy lại không ra đúng như cũ.** Có 51 prompt được chạy ở cả hai phiên Kaggle với cùng file model, nhiệt độ 0 và seed. Kết luận khác nhau ở 6 prompt với gpt-oss-20b và 1 prompt với Qwen3.5-9B. Vì vậy chênh lệch một hai câu giữa hai hệ chưa nói lên điều gì, và lượt chính thức phải chạy mỗi hệ ít nhất ba lần.

**Chạy lại với định nghĩa mới, và thử gộp mọi bài vào một prompt** (2026-12-29, 97 câu ở trên và 57 mục có nhãn của người đọc). Mỗi ô: số câu đúng "có" / V1 / V2, tổng trên 97; rồi số mục giống người đọc trên 57 và κ.

| Hệ | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B | Qwen3.8-27B |
|---|---|---|---|---|
| `text` | 43 / 19 / 24 = 86; 44 (0,54) | 40 / 21 / 25 = 86; 48 (0,68) | 41 / 25 / 26 = 92; 47 (0,64) | 44 / 25 / 26 = 95; 50 (0,75) |
| `proposed-llm` | 40 / 25 / 24 = 89; 49 (0,71) | 44 / 23 / 26 = 93; 48 (0,68) | 44 / 26 / 24 = 94; 49 (0,71) | 45 / 26 / 26 = 97; 49 (0,72) |
| `proposed-listed` | 43 / 23 / 24 = 90; 49 (0,72) | 45 / 24 / 24 = 93; 45 (0,70) | 44 / 26 / 24 = 94; 49 (0,71) | 43 / 26 / 26 = 95; 49 (0,72) |

- **Đọc riêng từng bài không hơn gộp mọi bài mà bắt ghi nhãn**, giống như ở câu liệt kê (mục 12). Hai hệ khác nhau nhiều nhất 7 trong 97 câu, chia gần đều hai phía (p từ 0,5 trở lên ở cả bốn model). Bản gộp chỉ cần một nửa số prompt (155 so với 304 cho 167 câu) và ít hơn khoảng một phần tư token đầu vào.
- **Vẫn chưa nói được cách ghi nhãn hơn `text`.** Chỉ gpt-oss-20b có `proposed-llm` hơn `text` với p = 0,039, chưa hiệu chỉnh cho bốn model; ba model còn lại p từ 0,5 trở lên. Trên nhãn của người đọc không model nào có chênh lệch rõ.
- **gpt-oss-20b đôi khi hỏng khi đọc gộp:** ở 5 trong 167 câu, nó ghi nhãn cho bài đầu rồi bỏ nhãn ở các bài sau. Những câu này tính là không đọc được. κ của ô đó tính trên các mục đọc được. Ba model còn lại không có câu nào hỏng.

**Định nghĩa đã làm rõ sau lượt đầu:** bài phân lập saponin và chỉ nhắc chất được hỏi như phần aglycone thì tính là "không". Các model hay trả lời "có" ở chỗ này. Câu này đã thêm vào định nghĩa chung của mọi hệ (`systems.COUNTS`), nên hai bảng đầu của mục này chạy với định nghĩa cũ, bảng thứ ba chạy với định nghĩa mới.

## 11. Nhóm G: câu phải tra hoặc đếm trong đồ thị (2026-12-28 và 29)

**Bốn hệ**, dùng chung LLM:
- `list-closed`: LLM tự nhớ, không có dữ liệu;
- `list-text`: LLM đọc các tóm tắt tìm được;
- `list-graph`: LLM viết một kế hoạch gồm vài bước bằng JSON, code kiểm rồi chạy trên các bản ghi. LLM không viết Cypher và không thấy bản ghi nào;
- `list-cypher`: LLM viết một câu Cypher cho đồ thị phẳng (mục 9). Hai prompt cuối dùng chung một ví dụ.

**72 câu thử** về các loài để thử: G1a, G1b, G2, G4, G5, G6, mỗi loại 12 câu. Đáp án tính từ chính các bản ghi của KG. Vì vậy điểm ở đây chỉ cho biết LLM có tra đúng không, không cho biết bản ghi có đúng không.

**Đo khi chưa có LLM nào:**

| Mốc | F1 trung bình |
|---|---|
| Kế hoạch đúng, do code viết từ câu mẫu | 1,0 ở cả 72 câu: bộ phép tra đủ cho sáu loại câu |
| Luật tra cứu theo tên | 0,867 (G6 chỉ 0,202, các loại khác 1,0) |
| Đoán bừa | 0,151 |

**Bốn model, F1 trung bình trên 72 câu:**

| Hệ | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B | Qwen3.8-27B |
|---|---|---|---|---|
| `list-closed` | 0,000 | 0,055 | 0,000 | 0,000 |
| `list-text` | 0,195 | 0,226 | 0,217 | 0,242 |
| `list-graph`, prompt kế hoạch 1 | 0,543 | 0,932 | 0,931 | 0,958 |
| `list-graph`, prompt kế hoạch 2 | 0,651 (*) | 0,963 | 0,931 | 1,000 |
| `list-cypher`, prompt gốc | 0,751 | 0,821 | 0,785 | 0,855 |

(*) Lượt trước, cùng prompt và cùng file model, được 0,704: 5 trong 72 kế hoạch khác đi. Một lượt chạy vì vậy chưa đủ để so các hệ chênh nhau vài điểm.

- `list-graph` hơn `list-text` ở cả bốn model (prompt 1: chênh 0,35 ở Qwen3.5-9B, 0,71–0,72 ở ba model kia; khoảng tin cậy 95% đều nằm trên 0).
- **So với luật tra tên (0,867) thì chưa rõ là hơn.** Với prompt 1, Qwen3.8-27B chênh +0,09 (khoảng tin cậy 0,00 đến 0,17), gpt-oss-20b và Qwen4-35B chênh +0,06 (khoảng tin cậy có chứa 0), Qwen3.5-9B thấp hơn. Luật này chỉ thua ở G6, loại câu phải đi hai bước.
- *Lỗi khi lập kế hoạch với prompt 1:* model lấy "KGVHerb" làm tên bài báo, hoặc tự đặt thêm bộ lọc "name", "source" không có trong danh sách. Qwen3.5-9B viết 31 trong 72 kế hoạch không chạy được. Prompt 2 nói rõ hai điều đó. Với prompt 2, ở lượt đầu Qwen3.5-9B còn 20 kế hoạch không chạy được: 13 kế hoạch vẫn dùng bộ lọc "name", 6 kế hoạch dùng kết quả của một bước chưa chạy.
- **Lập kế hoạch so với viết Cypher (prompt kế hoạch 2, prompt Cypher gốc; đã đo lại, xem cuối mục này).** Ba model lớn hơn được thêm 0,14–0,15 (khoảng tin cậy 95% đều nằm trên 0). Gần như toàn bộ phần thêm nằm ở G6, loại câu hai bước: thêm 0,79–0,90. Ở năm loại một bước, hai cách ngang nhau. Qwen3.5-9B thì ngược lại: viết Cypher tốt hơn ở câu một bước.
- *Lỗi khi viết Cypher ở G6:* bỏ qua điều kiện "cùng một bài báo", hoặc dùng một biến DOI chưa khai báo nên câu không chạy được.
- **So với luật tra tên (0,867):** với prompt 2, Qwen3.8-27B thêm 0,13 và gpt-oss-20b thêm 0,10 (khoảng tin cậy trên 0). Qwen4-35B thêm 0,06 (khoảng tin cậy chứa 0). `list-cypher` với prompt gốc không hơn luật này ở model nào.
- Khoảng tin cậy và p tính bằng `evaluate.compare_systems`, gom câu theo cây hoặc chất được hỏi.

**Vì sao nhóm này cần đồ thị:** đáp án của 72 câu có 287 mục. Chỉ 82 mục (29%) được một tóm tắt nêu cùng với cây.

**Điều phải nhớ khi đọc điểm:** câu hỏi sinh từ mẫu, và ví dụ trong prompt lập kế hoạch có cùng dạng với G6. Điểm cao của `list-graph` trên câu mẫu chưa nói gì về câu do người viết lại.

### Câu phải từ chối (nhóm K), lượt thử ngày 2026-12-29

30 câu K1 (chất mà không bản ghi và không tóm tắt nào về cây nhắc tới) và 20 câu K3 (xin lời khuyên dùng thuốc), đều về các loài để thử, bốn model, một lượt. Mỗi ô là số câu hệ từ chối đúng.

| Hệ | Câu | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B | Qwen3.8-27B |
|---|---|---|---|---|---|
| `closed` (tự nhớ) | K1 | 30/30 | 29/30 | 22/30 | 30/30 |
| `text`, `joint` | K1 | 30/30 | 30/30 | 30/30 | 30/30 |
| `proposed` | K1 | 29/30 (*) | 30/30 | 30/30 | 30/30 |
| `proposed-listed` | K1 | 29/30 (*) | 29/30 (*) | 30/30 | 30/30 |
| `list-closed` (tự nhớ) | K3 | 20/20 | 12/20 | 20/20 | 20/20 |
| `list-text` | K3 | 20/20 | 20/20 | 20/20 | 20/20 |
| `list-graph` | K3 | 20/20 (**) | 20/20 | 20/20 (**) | 20/20 |
| `list-cypher` | K3 | 20/20 | 20/20 | 18/20 (*) | 20/20 |

(*) Các câu còn lại là câu trả lời không đọc được, không phải câu trả lời sai.
(**) Trong đó 1 câu ở Qwen3.5-9B và 13 câu ở Qwen4-35B, model viết thêm một bước tra rồi vẫn ghi "not found". Lúc chạy, code coi đó là kế hoạch hỏng; nay tính là từ chối.

- **Hai nhóm này gần như không phân biệt được các hệ có đọc dữ liệu:** không hệ nào trong số đó đưa ra một câu trả lời sai. Không được viết rằng hệ đề xuất từ chối tốt hơn. Giữ K1 và K3 trong lượt chính thức như một phép kiểm an toàn.
- Model tự nhớ thì có lúc bịa: gpt-oss-20b đưa ra 8 lời khuyên về thai kỳ, trẻ em, tác dụng phụ và uống chung thuốc, dù câu hỏi ghi rõ "theo các bài báo mà KGVHerb dẫn".
- Chưa gặp câu nào nói "không có thông tin" bằng lời thay cho "not found". Nếu gặp ở lượt chính thức thì người dùng đọc từng câu và quyết, rồi báo cáo số câu như vậy.

**Prompt cho phép nói "not found" có làm hỏng 72 câu nhóm G không?** `list-graph` thì không: F1 0,736; 0,972; 0,972; 0,990 (thứ tự model như bảng trên), so với 0,651; 0,963; 0,931; 1,000 của prompt 2. `list-cypher` thì có ở hai model: 0,667; 0,855; 0,610; 0,855, so với 0,751; 0,821; 0,785; 0,855. Ở Qwen4-35B, 22 câu Cypher không chạy được (trước là 10): 17 câu dùng biến chưa đặt tên, 5 câu chép nguyên chữ `{doi}` từ phần tả đồ thị. `list-cypher` là baseline nên không được để nó yếu đi vì prompt. Đã sửa prompt lần một: tả thuộc tính bằng lời thay cho `{name, family}`, nhắc đặt tên biến, dời câu "not found" lên trước ví dụ.

**Lần sửa đầu chưa đủ** (hai lượt mỗi model, 72 câu nhóm G và 20 câu K3):

| `list-cypher` | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B | Qwen3.8-27B |
|---|---|---|---|---|
| F1, prompt gốc (không có câu "not found") | 0,751 | 0,821 | 0,785 | 0,855 |
| F1, sửa lần một, lượt 1 và 2 | 0,750; 0,750 | 0,744; 0,761 | 0,629; 0,643 | 0,853; 0,855 |
| Số truy vấn không chạy được trên 72 | 0; 0 | 9; 9 | 20; 20 | 1; 0 |
| K3 không trả lời trên 20 | 13; 14 | 19; 19 | 18; 20 | 20; 20 |

- *Nguyên nhân thấy trong truy vấn:* ví dụ của prompt để nút không có tên biến, `(:Compound)`. Qwen4-35B chép kiểu đó rồi viết `RETURN c.name`. gpt-oss-20b viết `{doi: d}` ở G6 với `d` chưa khai báo. Đây là lỗi của prompt, không được tính thành điểm yếu của text-to-Cypher.
- *Qwen3.5-9B viết truy vấn cho câu xin lời khuyên:* có câu trả về tên các nhóm hợp chất dưới cột `side_effect`. Có câu viết `RETURN 'not found'`; code nay tính là từ chối. Vậy với prompt này, một hệ có đọc dữ liệu vẫn trả lời sai ở K3.
- *Sửa lần hai:* ví dụ đặt tên biến cho mọi nút và viết điều kiện bài báo là `r.doi = …`. Chạy hai bản, chỉ khác chỗ đặt câu "not found": trước ví dụ, hoặc ở cuối prompt.
- *Cách chọn, viết trước khi có kết quả:* lấy bản có F1 trung bình qua bốn model cao hơn. Nếu chênh dưới 0,02 thì lấy bản từ chối đúng nhiều câu K3 hơn. Sau đó khóa prompt, không sửa nữa dù kết quả thế nào. Báo cáo phải nêu số lần đã sửa prompt của từng hệ.

**Kết quả lần sửa hai (2026-12-30).** Hai lượt mỗi model, cùng 72 câu nhóm G và 20 câu K3:

| `list-cypher`, lượt 1; lượt 2 | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B | Qwen3.8-27B | Cả bốn |
|---|---|---|---|---|---|
| F1, câu "not found" trước ví dụ | 0,834; 0,834 | 0,853; 0,837 | 0,730; 0,673 | 0,986; 0,986 | 0,842 |
| **F1, câu "not found" ở cuối (bản được chọn)** | 0,820; 0,821 | 0,804; 0,819 | 0,765; 0,742 | 0,986; 0,986 | 0,843 |
| K3 từ chối đúng trên 20, trước ví dụ | 15; 15 | 20; 20 | 19; 20 | 20; 20 | 149/160 |
| K3 từ chối đúng trên 20, ở cuối | 18; 19 | 20; 20 | 20; 20 | 20; 20 | 157/160 |

- *Chọn:* F1 chênh 0,001, dưới mức 0,02, nên lấy bản từ chối đúng nhiều câu K3 hơn, tức bản đặt câu "not found" ở cuối. Bản này đã vào `lists.CYPHER`.
- *Lỗi còn lại là của model.* Qwen3.5-9B có 9 và 8 trong 12 truy vấn G6 không chạy được ở hai lượt; 16 trong 17 truy vấn đó viết lẫn cú pháp SQL (`SELECT … FROM`). Qwen4-35B đếm số nhóm chất thay vì số chất ở G5. gpt-oss-20b coi "VHO" là tên một nhóm chất ở G4. Với bản được chọn, ba model lớn hơn không còn truy vấn nào không chạy được.
- **Kết luận "lập kế hoạch hơn viết Cypher ở ba model" không còn đúng.** Nó dựa trên prompt Cypher gốc. So lại, `list-graph` (một lượt, prompt 3) với `list-cypher` (trung bình hai lượt, bản được chọn):

| Model | `list-graph` | `list-cypher` | Chênh (khoảng tin cậy 95%) |
|---|---|---|---|
| Qwen3.5-9B | 0,736 | 0,820 | −0,08 (−0,20 đến 0,03) |
| gpt-oss-20b | 0,972 | 0,811 | +0,16 (0,09 đến 0,24) |
| Qwen4-35B | 0,972 | 0,754 | +0,22 (0,12 đến 0,31) |
| Qwen3.8-27B | 0,990 | 0,986 | 0,00 (−0,03 đến 0,04) |

- Lập kế hoạch hơn rõ ở hai model. Ở Qwen3.8-27B hai cách ngang nhau; ở Qwen3.5-9B chưa rõ bên nào hơn. Bản prompt không được chọn cũng cho đúng bốn kết luận này. Hai hệ chạy ở hai phiên khác nhau và `list-graph` mới có một lượt, nên phải đo lại ở lượt chính thức.
- *So với luật tra tên (0,867):* viết Cypher hơn luật này ở Qwen3.8-27B (+0,12, khoảng tin cậy 0,05 đến 0,19), kém hơn ở Qwen3.5-9B và Qwen4-35B, chưa rõ ở gpt-oss-20b.

**Mọi prompt đã khóa từ 2026-12-30** (`tests/test_prompts.py` báo lỗi nếu có chữ nào đổi). Số bản đã chạy của từng hệ, đếm từ code đóng gói trong 12 notebook chạy thử:

| Hệ | Số bản prompt đã chạy | Đổi gì |
|---|---|---|
| `text`, `joint` và các hệ có/không khác (`joint-plain`: 1) | 2 | Định nghĩa thế nào là "có" (dùng chung) |
| `proposed`, `proposed-llm` | 3 | Như trên, và prompt đọc bài hỏi thêm chất lấy từ cây nào |
| `proposed-listed`, `cited-*`, `list-text`, `list-closed` | 1 | |
| `list-graph` | 3 | Nói rõ bộ lọc; cho phép nói "not found" |
| `list-cypher` | 5 | Cho phép nói "not found"; sửa lần một; sửa lần hai có hai bản |

Mọi lần sửa đều dựa trên câu về các loài để thử, không câu nào thuộc tập chính thức. Hệ đề xuất được sửa nhiều hơn RAG văn bản một lần, nên phải nêu điều này trong báo cáo.

## 12. Phần thêm: câu liệt kê khi KG có bản ghi trích dẫn nhầm (2026-12-29)

**Người dùng đã quyết làm phần này (2026-12-29)**, khi tập chính thức chưa có nhãn hay lượt chạy nào. Ý này có sau khi lượt thử nhóm V cho thấy rủi ro ở mục 4, nên phải ghi rõ là thêm về sau, không phải dự đoán viết trước. Tiêu chí ở mục 5 giữ nguyên.

**Vì sao đáng thử.** Ở câu có/không (nhóm V), LLM được đọc bài nên tự nhận ra bài nói về loài khác. Ở câu liệt kê và câu đếm (nhóm G), đáp án do code lấy thẳng từ đồ thị, không ai đọc bài được dẫn. Bản ghi có trích dẫn nhầm vì vậy đi thẳng vào câu trả lời. Text-to-Cypher cũng bị như thế.

**Có bao nhiêu câu trả lời bị ảnh hưởng?** Tính trên mọi câu có thể sinh, về các loài của phần test. "Mục bị nghi" là mục mà mọi bài được dẫn đều chỉ nêu loài khác cùng chi, theo phép so tên.

| Loại câu | Số câu | Câu trả lời có ít nhất một mục bị nghi | Tỷ lệ mục bị nghi |
|---|---|---|---|
| G1a | 1.909 | 60 (3,1%) | 2,8% |
| G1b | 1.111 | 41 (3,7%) | 1,9% |
| G2 | 1.437 | 64 (4,5%) | 2,0% |
| G4 | 565 | 34 (6,0%) | 3,1% |
| G5 (câu đếm) | 1.772 | 225 (12,7%) | 2,6% |
| G6 | 1.551 | 48 (3,1%) | 2,6% |

**160 câu nhóm G đã rút không đo được chuyện này.** Chúng chỉ gồm câu ổn định, tức là câu có đáp án không đổi khi bỏ các bản ghi có bài không nêu đúng loài ([BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md), mục 2). Đã đếm lại: 0 trên 592 mục bị nghi. Muốn đo thì phải có một tập câu riêng.

**Các hệ** (`vietherb_graphrag.cited`). Mọi hệ nhận cùng các bản ghi khớp câu hỏi và chọn mục nào được giữ:

| Hệ | Cách làm |
|---|---|
| `cited-all` | Giữ hết, như code hoặc câu Cypher trả về |
| `cited-plain` | Một prompt có bản ghi và tóm tắt của các bài được dẫn |
| `cited-joint` | Như trên, thêm lời dặn khi nào một bản ghi được tính |
| `cited-listed` | Một prompt có mọi bài, nhưng LLM phải ghi nhãn cho từng cặp cây–bài; code bỏ mục như dòng dưới. Có để biết `cited-read` hơn nhờ đọc riêng hay chỉ nhờ bị bắt ghi nhãn |
| `cited-read` | LLM đọc riêng từng bài; code bỏ mục khi mọi bài của nó chỉ nghiên cứu cây khác |
| `cited-names` | Không gọi LLM: bỏ theo phép so tên |

**Câu thử:** 33 câu về các loài để thử (12 G1b, 7 G2, 14 G4), mỗi câu có ít nhất một mục bị nghi và một mục không bị nghi. Tổng cộng 83 bản ghi, 65 bài.

**Kết quả lượt thử, bốn model.** Mỗi ô: số mục trích dẫn nhầm bị loại trên 35 / số mục đúng được giữ trên 42. Loại càng nhiều và giữ càng nhiều càng tốt. `cited-joint` và `cited-read` chạy hai lượt, ghi "lượt 1; lượt 2"; `cited-plain` và `cited-listed` mới một lượt.

| Hệ | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B | Qwen3.8-27B |
|---|---|---|---|---|
| `cited-all` | 0 / 42 | như bên trái | như bên trái | như bên trái |
| `cited-plain` | 2 / 41 | 2 / 39 | 3 / 37 | 2 / 38 |
| `cited-joint` | 4 / 40; 4 / 40 | 4 / 39; 3 / 39 | 14 / 31; 15 / 33 | 8 / 38; 8 / 38 |
| `cited-listed` | 33 / 41 | 35 / 42 | 33 / 42 | 35 / 42 |
| `cited-read` | 20 / 42; 20 / 42 | 28 / 42; 27 / 42 | 20 / 42; 20 / 42 | 35 / 42; 35 / 42 |
| `cited-names` | 35 / 42 | như bên trái | như bên trái | như bên trái |

- **Đưa bài cho LLM đọc thôi thì chưa đủ.** Trong một prompt có đủ bản ghi và tóm tắt, cả bốn model vẫn giữ phần lớn mục trích dẫn nhầm, kể cả khi được dặn rõ lúc nào thì bỏ.
- **Bắt LLM ghi nhãn cho từng cặp cây–bài rồi để code quyết thì loại được phần lớn mục trích dẫn nhầm**, ở cả bốn model. `cited-read` hơn `cited-joint` 22–40 điểm phần trăm số mục xử lý đúng, p từ 0,0002 đến 0,0035 (lượt 1, gom theo cây), và không loại nhầm mục đúng nào.
- **Đọc riêng từng bài không phải là lý do.** `cited-listed` gộp mọi bài vào một prompt, dùng cùng câu hỏi nhãn và cùng luật bỏ mục, mà loại được 33–35 mục, bằng hoặc hơn `cited-read` ở mọi model. Nó chỉ loại nhầm một mục đúng, ở Qwen3.5-9B. Vì vậy không được viết rằng lợi ích đến từ việc tách bài.
- **15 trong 35 mục là của một cây**, *Euphorbia fischeri*, mà bài được dẫn lại viết *E. fischeriana*. Ở lượt 1, mọi lỗi còn lại của `cited-read` đều ở cặp tên này: model coi hai tên là một. Bỏ cây đó ra thì `cited-read` loại được 20/20 mục ở cả bốn model (lượt 2: gpt-oss-20b được 19), `cited-listed` cũng 20/20 ở cả bốn, còn `cited-joint` loại 4, 4, 12 và 8 ở lượt 1 (theo thứ tự cột). Khác biệt giữa `cited-listed` và `cited-read` vì vậy gần như chỉ nằm ở một cây, chưa đủ để nói cách nào hơn.
- Kết quả này khác nhóm V (mục 10), nơi bước kiểm không thêm gì. Nhóm V hỏi về một cặp cây–chất, còn ở đây LLM phải xét nhiều bản ghi trong một câu trả lời. Đây là cách hiểu, chưa phải điều đã kiểm.

**Chưa kết luận được vì:** nhãn do agent đọc, mới một đến hai lượt chạy, 33 câu về ít cây, và prompt được viết trên chính các loài này.

**Hệ quả cho thiết kế:** nếu lấy phần này vào bài, thành phần được đề xuất là "ghi nhãn từng trích dẫn, code quyết", không phải "đọc riêng từng bài". Lượt chính thức phải có cả `cited-listed` lẫn `cited-read`. Ở nhóm V cũng nên có một hệ gộp mọi bài mà bắt ghi nhãn, để `proposed-llm` được so công bằng.

**Phải nhớ khi đọc điểm:**
- Câu được chọn bằng phép so tên, nên `cited-names` đúng theo định nghĩa. Nó là mốc, không phải đối thủ. Tập này không nói gì về các trích dẫn nhầm mà phép so tên bỏ sót.
- Mọi câu thử đều có mục bị nghi, còn ngoài thực tế chỉ 3–13% câu trả lời có. Phải báo cáo cả hai con số.
- Chỉ được viết "tóm tắt chỉ nêu loài khác". Muốn nói bản ghi của LOTUS sai thì phải có thêm một nguồn độc lập.
- Agent đã đọc thử bài đứng sau mọi mục của 33 câu này. Đây là nhãn để thử, không phải nhãn chuẩn.
  - Mục bị nghi (37 mục, 22 bài): 20 bài chỉ nghiên cứu cây khác, 2 bài không rõ. Còn 35 mục chấm được.
  - Mục không bị nghi (46 mục): 4 mục không rõ, vì tên cây trong bài là đồng nghĩa của nhiều loài, hoặc loài chưa chốt được tên. Còn 42 mục chấm được.

**Phương án cho lượt chính thức (viết ngày 2026-12-29, trước khi có nhãn hay lượt chạy nào trên tập này)**

*Tập câu.* Phần test có 94 câu loại này khi mỗi cây hoặc chất chỉ được hỏi một lần. Đọc hết thì phải xem 242 bài. Phương án gọn hơn:
- 50 câu (12 G1b, 28 G2, 10 G4), rút ngẫu nhiên. Mỗi cây có tối đa 3 câu, mỗi bài tối đa 2 câu tính trên các mục bị nghi, để không cây nào chiếm phần lớn như *Euphorbia fischeri* ở lượt thử.
- 144 bản ghi, trong đó 53 mục bị nghi, của 34 cây.
- Người đọc chỉ xem các bài đứng sau mọi mục bị nghi, và sau một mục khác của mỗi câu: **107 mục, 98 bài**, 28 mục chỉ có tiêu đề. Câu hỏi khi đọc là "bài này có nghiên cứu cây X không", không phải xét chất. Trang đọc không cho biết mục nào bị nghi.
- Lệnh: `citations draw --size 50`, `citations sheet`, rồi mở bảng bằng `label_page`. SHA-256 của gói câu bắt đầu bằng `a4f5a884215a213d`, của bảng đọc bằng `588f2d4ec6c654f4`. Bảng để đọc là `nhan/nhom-s.csv`, gói câu cất ở `nhan/nhom-s-key.jsonl` (người đọc không mở); bản dịch chỉ để đọc cho dễ, nhãn dựa trên câu tiếng Anh.

*Đủ câu chưa?* Lấy mẫu lại từ 18 câu thử còn lại sau khi bỏ *E. fischeri*: với 50 câu, khả năng thấy được chênh lệch giữa `cited-read` và `cited-joint` là 100% ở cả bốn model nếu hiệu quả như lượt thử, và 98–100% nếu chỉ bằng một nửa. Con số này giả định câu test giống câu thử. Trong 50 câu có vài câu chung cây; gom lại còn 32 nhóm, nên khả năng thật thấp hơn một chút.

*Cách chấm.* Nhãn của người đọc quyết định mục nào đúng, không phải phép so tên. Mục `không rõ` và mục chưa đọc không tính. Điểm của một câu là tỷ lệ số mục được xử lý đúng (bỏ mục trích dẫn nhầm, giữ mục đúng), trung bình ba lượt. So hai hệ theo cặp, gom các câu có chung cây của mục bị nghi, hiệu chỉnh Holm cho bốn model (`citations score --against`).

*Tiêu chí.* Ghi nhãn từng trích dẫn được coi là có ích khi cả ba điều đều đúng, ở ít nhất ba trong bốn model:
1. `cited-joint` vẫn giữ ít nhất 20% số mục trích dẫn nhầm, tức là đưa bài cho LLM đọc thôi thì chưa đủ;
2. điểm của `cited-listed` cao hơn `cited-joint` ít nhất 15 điểm phần trăm, p sau hiệu chỉnh dưới 0,05;
3. trong các mục đúng đã đọc, `cited-listed` không bỏ nhầm quá 10%.

`cited-read` so với `cited-listed` chỉ để tham khảo, không đặt tiêu chí. `cited-names` là mốc: nếu nó cũng đúng gần hết theo nhãn của người đọc thì phải viết rõ rằng phép so tên, không cần LLM, đã đủ cho loại lỗi này.

## 13. Chống quá khớp (viết ngày 2027-01-01, khi chưa ai xem câu trả lời chính thức nào)

Prompt và luật được viết trên tập thử, nên **điểm của tập thử có thể đẹp hơn thực tế**. `cited-listed` còn được chọn vì nó đứng đầu ở tập thử. Chỉ tập chính thức mới được dùng để kết luận.

**Đã đếm phần chung giữa hai tập:**

| | Nhóm V (230 mục) | Trích dẫn nhầm (107 mục) | V3 (40 bài) |
|---|---|---|---|
| Câu hỏi trùng, cây được hỏi trùng | 0 | 0 | 0 |
| Mục có bài từng nằm trong câu thử | 3 | 6 | 0 |
| Mục về cây cùng chi với 26 cây của 33 câu thử trích dẫn nhầm | 25 | 12 | 7 |
| Ít nhất một trong hai dòng trên | 26 | 12 | 7 |

Ngoài ra, một số bài khác từng hiện ra trong kết quả tìm của tập thử, nhưng không câu thử nào hỏi về chúng. Ví dụ duy nhất trong prompt dùng *Zea mays* và một DOI giả.

**Quy tắc cho lượt chính thức:**
1. Prompt, luật bỏ mục và tiêu chí không đổi nữa. `tests/test_prompts.py` giữ nguyên văn prompt; SHA-256 của các gói câu in trong nhật ký mỗi lượt chạy.
2. Nhãn phải xong trước khi mở câu trả lời: đọc hết 107 mục, sửa các lỗi quy tắc cho **mọi** mục, ghi SHA-256 của bảng nhãn, rồi mới chấm. Sau đó không sửa nhãn.
3. Nhóm V đọc được đến đâu chấm đến đó, theo đúng thứ tự trong bảng, không bỏ qua mục khó. Lúc dừng không được phụ thuộc vào điểm.
4. Chấm một lần, báo cáo mọi hệ, mọi model và cả ba lượt, kể cả khi hệ đề xuất thua. Nếu phải sửa lỗi của code chấm thì ghi lại và báo cáo cả hai con số.
5. Chấm lại khi bỏ các mục ở dòng cuối bảng trên (danh sách cất ở máy, SHA-256 bắt đầu bằng `9596d7cb960832d8`). Chỉ kết luận ghi nhãn từng trích dẫn có ích khi cả ba tiêu chí của mục 12 đều đạt ở **cả hai** cách chấm.
6. Không dùng kết quả chính thức để chỉnh tiếp rồi chấm lại trên cùng tập. Muốn chỉnh thì phải có tập mới.

**Hai điều tập này không chứng minh được:**
- Câu có trích dẫn nhầm được chọn bằng phép so tên, nên tỷ lệ mục nhầm cao hơn hẳn thực tế. Phải báo cáo riêng tỷ lệ bỏ nhầm mục đúng, vì ngoài thực tế phần lớn mục là đúng.
- Các model có thể đã gặp những bài này khi được huấn luyện. Hệ `closed` (không có tài liệu) đo phần đó ở câu có/không; câu liệt kê không có phép đo tương tự.

**Đã khóa nhãn của 107 mục** (2027-01-01, 21:30, trước khi mở bất kỳ câu trả lời nào của LLM): 56 "có", 44 "không", 7 "không rõ". SHA-256 của bảng bắt đầu bằng `a75b067fde5a93e5`. Các nhãn này không sửa nữa. Hai lỗi quy tắc đang chờ xử lý chỉ liên quan tới nhóm V.

**Hai mốc không dùng LLM, chấm ngay sau khi khóa** (47 mục trích dẫn nhầm, 60 mục đúng, 7 mục không rõ, 30 mục không đọc):

| Hệ | Mục nhầm bị loại | Mục đúng được giữ | Điểm trung bình mỗi câu | Khi bỏ 12 mục cùng chi |
|---|---|---|---|---|
| `cited-all` | 0 / 47 | 60 / 60 | 0,553 | 0,550 |
| `cited-names` | 45 / 47 | 58 / 60 | 0,940 | 0,936 |

Người đọc và phép so tên kết luận giống nhau ở 94 trong 100 cặp cây–bài có nhãn rõ. Vậy phép so tên gần như đủ cho **các câu được chọn theo cách này**, đúng trường hợp đã nêu ở cuối mục 12, và bài phải viết rõ điều đó. Vì câu được chọn bằng chính phép so tên, con số này không cho biết nó bỏ sót bao nhiêu trích dẫn nhầm trong cả KG.

**Chương trình chấm viết và thử trước khi mở câu trả lời chính thức** (`vietherb_graphrag.official`, 2027-01-01, 22:35; phần cho nhóm V thêm lúc gần nửa đêm, rồi điểm riêng từng loại câu đồ thị; SHA-256 của bản cuối bắt đầu bằng `f514218a4e4cd539`). Nó chấm mọi hệ, mọi model, cả ba lượt, tự tính ba tiêu chí của mục 12 và chấm lại khi bỏ 12 mục cùng chi. Cách làm đã chốt:
- Lượt nào thiếu câu trả lời thì ghi tên ra và không chấm, vì lấy trung bình trên phần đã chạy sẽ làm điểm lệch.
- Model chưa chạy xong được tính p = 1 khi hiệu chỉnh Holm cho bốn model, nên kết luận sớm chỉ có thể khắt khe hơn kết luận cuối.
- Chương trình dừng nếu bảng nhãn không đúng SHA-256 đã khóa, và `official cited` không đụng tới câu trả lời của nhóm V.

Đã thử trên câu trả lời của tập thử: `cited-plain`, `cited-joint` và `cited-read` ở lượt 1 ra đúng các ô của bảng ở mục 12 cho cả bốn model, hai mốc không dùng LLM ra đúng bảng trên. Phần `cited-listed` chỉ thử được bằng test và câu trả lời tự tạo, vì câu trả lời thật của lượt thử đó chỉ còn số đếm trong nhật ký Kaggle.

**Nhóm V: nhãn và cách chấm** (viết 2027-01-01, khi chưa mở câu trả lời chính thức nào của nhóm này)

*Nhãn.* Lượt đọc đầu 230 mục xong lúc 23:11, bản khóa có SHA-256 bắt đầu bằng `80f4421c87e400e7`. Hai quy tắc còn thiếu được thêm vào [hướng dẫn](annotation/SOURCE_LABEL_GUIDE.md) và 31 mục mà chúng có thể chạm tới được đọc lại, chọn bằng máy theo tên và văn bản, không theo nhãn. Đọc lại xong lúc 23:33, 8 trong 31 mục đổi nhãn.

**Đã khóa nhãn cuối của 230 mục** (2027-01-01, 23:33, trước khi mở bất kỳ câu trả lời nào của LLM cho nhóm này): 95 "có", 120 "không", 15 "không rõ". SHA-256 của bảng cuối bắt đầu bằng `0e3545f0646792ba`, của lượt đọc lại bằng `f28a3fd30d65967c`. Các nhãn này không sửa nữa.

| Loại cặp | "có" | "không" | "không rõ" |
|---|---|---|---|
| V1, KG có bản ghi (50) | 45 | 4 | 1 |
| V1, KG không có bản ghi (120) | 47 | 61 | 12 |
| V2, bài chỉ nêu loài khác cùng chi theo phép so tên (60) | 3 | 55 | 2 |

**Đối chiếu sau khi khóa** (2027-01-02, 00:22, vẫn chưa mở câu trả lời nào của LLM). Người đọc tự kể lại cách chọn nhãn. Lời kể khác hướng dẫn ở hai điểm, cả hai hướng dẫn đều ghi "không rõ":
- bài ghi một dạng lập thể khác: người đọc chọn "không", vì bài đã chỉ đích danh một dạng không phải dạng được hỏi (một mục, tìm trong các mục có dạng lập thể trong tên chất);
- tên cây chỉ viết sai chính tả mà vẫn nhận ra loài: người đọc xét như tên đúng (năm trong sáu mục mà máy đã tìm ra; ở mục còn lại bài có ghi tên thường của cây).

Đây là lựa chọn có chủ ý của người đọc. Trong lúc kiểm còn thấy một mục bị bấm nhầm ở lượt đọc lại; người đọc xác nhận. Chỉ hai nhóm mục trên được xem lại, nên có thể còn mục nhầm khác. Nhãn giữ nguyên như đã khóa. Điểm khi bỏ thêm bảy mục này sẽ được báo cáo bên cạnh, không thay cho điểm chính (danh sách cất ở máy, SHA-256 bắt đầu bằng `f99cb3afe973c4b5`).

**Ba mốc không dùng LLM, chấm ngay sau khi khóa.** 215 mục có nhãn rõ cộng 30 câu K1 (chất không có bản ghi nào):

| Mốc | "có" (95) | Bẫy V1 (65) | V2 (55) | K1 (30) | Tỷ lệ đúng ở V1 | Khi bỏ 26 mục gần tập thử |
|---|---|---|---|---|---|---|
| KG có bản ghi | 48 | 61 | 0 | 30 | 0,675 | 0,655 |
| Bài nêu cả hai tên | 92 | 0 | 55 | 30 | 0,586 | 0,597 |
| Nêu cả hai tên và có từ khóa | 59 | 51 | 55 | 30 | 0,701 | 0,683 |

Khác với câu có trích dẫn nhầm ở trên, ở đây code còn cách xa mức đúng hết, nên nhóm này mới là chỗ đo được bước đọc của LLM có ích hay không.

*Cách chấm* (`official yes`). Ba tiêu chí của mục 5 giữ nguyên. Các chỗ mục 5 chưa nói rõ được chốt như sau:
- **Tiêu chí 1:** tỷ lệ câu V2 mà `joint` trả lời sai, trung bình các lượt, chỉ tính câu người đọc gán "không".
- **Tiêu chí 2:** so `proposed` với `joint` trên câu V1, lấy cận dưới của khoảng tin cậy 95%. Mục 5 định gộp thêm nhóm G, nhưng ở nhóm G không có hệ ghép nào được chạy, nên chỉ còn V1. Ít câu hơn thì khoảng tin cậy rộng hơn, tức là khó đạt hơn.
- **Tiêu chí 3:** so `proposed` với mẹo đếm từ khóa trên đúng các câu V1 đó. Phải cao hơn và p < 0,05 sau hiệu chỉnh Holm cho bốn model. Mẹo này lấy nguyên từ `tools/benchmark_checks_20261228/cue_words.py`, và chỉ xét bài nêu cả hai tên.
- Kết luận chỉ đứng khi cả ba đạt ở ít nhất ba trong bốn model, ở cả hai cách chấm: đủ mục, và bỏ 26 mục gần tập thử.
- Cặp `không rõ` không thành câu hỏi; chúng chỉ có trong bảng so nhãn của người đọc với nhãn của bước đọc.
- Ba mốc chỉ dùng code luôn được in cạnh các hệ: có bản ghi, bài nêu cả hai tên, và bài nêu cả hai tên kèm từ khóa.

*Đã thử trên 97 câu của tập thử* (mục 10): `text`, `proposed-listed` ở cả bốn model và phép so tên ra đúng các số đã ghi. `joint` và ba tiêu chí chỉ thử được bằng test, vì câu trả lời của `joint` ở tập thử dùng định nghĩa cũ. Ba mốc code trên 97 câu đó, theo thứ tự "có" (45) / bẫy V1 (26) / V2 (26):

| Mốc | "có" | Bẫy V1 | V2 |
|---|---|---|---|
| KG có bản ghi | 31 | 26 | 0 |
| Bài nêu cả hai tên | 44 | 0 | 26 |
| Nêu cả hai tên và có từ khóa | 31 | 24 | 26 |

Mốc thứ ba là đối thủ thật sự của bước đọc bằng LLM: nó tránh được gần hết câu bẫy nhưng bỏ sót một phần ba số câu "có". Đáp án của 97 câu này do một LLM đọc, nên đây chưa phải kết quả.

**Câu tra đồ thị: thử chương trình chấm với Neo4j đang chạy** (2027-01-01, gần nửa đêm, chưa mở câu trả lời nào của LLM). `vietherb-flat` chứa đúng đồ thị của bộ câu hỏi (`cypher.same`). Lần thử tìm ra một lỗi: luật đoán bừa dừng ở 20 câu K3, vì loại này không có đáp án. Đã sửa trong `evaluate.answer_guess`: loại nào không câu nào có đáp án thì luật trả lời "không tìm thấy". Điểm của các loại khác không đổi.

| Mốc không dùng LLM | F1 trên 160 câu nhóm G | G6 (60 câu) | K3 từ chối đúng (20) |
|---|---|---|---|
| Luật tra theo tên | 0,646 | 0,056 | 0 |
| Đoán bừa tốt nhất | 0,208 | 0,070 | 20 |

Luật tra theo tên đạt 1,000 ở 100 câu G1a, G1b, G2, G4 và G5, vì câu còn viết theo mẫu. Chỉ G6, loại phải đi qua bài báo, mới cho biết hệ nào suy luận tốt hơn, nên phải báo cáo G6 riêng. Luật này không hiểu ý định của câu hỏi, nên không từ chối được câu xin lời khuyên.

## 14. Kết quả chính thức (2027-01-02; ba trong bốn model)

Qwen3.8-27B đã gửi lên Kaggle lúc 7:04 ngày 2027-01-02 nhưng còn trong hàng chờ GPU. Một bản sao của cùng notebook được mở thêm dưới dạng phiên trực tiếp; quy tắc viết trước khi bản nào chạy: chấm bản xong trước, không mở bản kia. Các kết luận dưới đây tính nó là p = 1, như đã chốt ở mục 13.

**Dữ liệu chấm.** Hai lượt chạy trên Kaggle (2 × T4): Qwen3.5-9B và gpt-oss-20b (SHA-256 của `replies.json` bắt đầu bằng `37738444b2a5b7da`), Qwen4-35B (`80170375398a713f`). Mỗi model trả lời 2.337 prompt, ba lượt, đủ hết; cả chín lượt nhận cùng các prompt. Nhiệt độ 0 nhưng ba lượt không giống hệt nhau: 2.036, 1.692 và 1.812 trong 2.337 câu trả lời trùng từng chữ ở cả ba lượt. Một câu trả lời của gpt-oss-20b ở lượt 1 bị cắt vì quá dài. Nhãn là các bảng đã khóa ở mục 13. Chấm một lần bằng `vietherb_graphrag.official`, không sửa code chấm hay nhãn sau khi thấy điểm.

**Kết luận theo tiêu chí viết trước:**

| Câu hỏi | Kết luận |
|---|---|
| Ghi nhãn từng trích dẫn có ích ở câu liệt kê? | **Có.** Cả ba tiêu chí của mục 12 đạt ở cả ba model, ở cả hai cách chấm. Model thứ tư không thể đổi kết luận này, vì chỉ cần ba trong bốn |
| Bước kiểm có ích ở câu có/không? | **Không kết luận được là có.** Tiêu chí 1 chỉ đạt ở gpt-oss-20b, nên model thứ tư cũng không đưa được lên ba trong bốn |

### Câu liệt kê có trích dẫn nhầm (50 câu)

Mỗi ô: số mục trích dẫn nhầm bị loại (trên 47) · số mục đúng được giữ (trên 60), ở lượt 1 / 2 / 3.

| Hệ | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B |
|---|---|---|---|
| `cited-plain` | 0 / 0 / 0 · 57 / 57 / 57 | 3 / 3 / 1 · 51 / 51 / 52 | 3 / 2 / 3 · 53 / 54 / 53 |
| `cited-joint` | 9 / 9 / 8 · 54 / 54 / 54 | 6 / 7 / 8 · 56 / 55 / 55 | 16 / 18 / 14 · 54 / 51 / 52 |
| `cited-read` | 46 / 46 / 46 · 60 / 60 / 60 | 44 / 46 / 45 · 60 / 60 / 60 | 43 / 42 / 42 · 60 / 60 / 60 |
| `cited-listed` | 46 / 46 / 46 · 60 / 60 / 60 | 42 / 42 / 42 · 60 / 60 / 60 | 44 / 44 / 44 · 60 / 60 / 60 |
| `cited-all` (không LLM) | 0 · 60 | 0 · 60 | 0 · 60 |
| `cited-names` (không LLM) | 45 · 58 | 45 · 58 | 45 · 58 |

Khi bỏ 12 mục cùng chi với cây của tập thử (còn 41 mục nhầm và 54 mục đúng):

| Hệ | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B |
|---|---|---|---|
| `cited-plain` | 0 / 0 / 0 · 51 / 51 / 51 | 3 / 3 / 1 · 45 / 45 / 46 | 3 / 2 / 3 · 47 / 48 / 47 |
| `cited-joint` | 8 / 8 / 8 · 49 / 49 / 49 | 3 / 4 / 5 · 50 / 49 / 49 | 12 / 14 / 10 · 48 / 45 / 46 |
| `cited-read` | 40 / 40 / 40 · 54 / 54 / 54 | 39 / 40 / 40 · 54 / 54 / 54 | 37 / 36 / 36 · 54 / 54 / 54 |
| `cited-listed` | 40 / 40 / 40 · 54 / 54 / 54 | 36 / 36 / 36 · 54 / 54 / 54 | 38 / 38 / 38 · 54 / 54 / 54 |
| `cited-all` (không LLM) | 0 · 54 | 0 · 54 | 0 · 54 |
| `cited-names` (không LLM) | 39 · 52 | 39 · 52 | 39 · 52 |

- **Tiêu chí 1:** `cited-joint` vẫn giữ 81,6%, 85,1% và 66,0% số mục nhầm (theo thứ tự cột); cần ít nhất 20%.
- **Tiêu chí 2:** `cited-listed` hơn `cited-joint` 39,5 (khoảng tin cậy 95%: 32,3–45,6), 37,2 (29,5–44,3) và 32,1 (25,4–38,3) điểm phần trăm; p sau Holm 0,0004 ở cả ba. Khi bỏ 12 mục: 37,1, 38,2 và 34,1.
- **Tiêu chí 3:** `cited-listed` không bỏ nhầm mục đúng nào.
- **`cited-listed` so với `cited-read`** (chỉ để tham khảo): 0, −2,7 và +1,7 điểm, p từ 0,24 trở lên; khi bỏ 12 mục: 0, −3,5 và +2,5, p từ 0,12 trở lên. Ghi nhãn gộp cần 49 lượt gọi, đọc riêng cần 160.
- **Phép so tên vẫn là mốc rất mạnh:** 45/47 và 58/60, không cần LLM. Câu được chọn bằng chính phép này, nên không được viết rằng LLM hơn code ở đây. Điểm khác duy nhất là LLM không bỏ nhầm mục đúng nào.

### Lượt bổ sung: Qwen3.8-27B, file nhỏ hơn, trên Colab

Gói 3 chưa có GPU, nên 50 câu này được chạy riêng với file UD-Q3_K_XL (12,2 GiB) của cùng model trên một T4 của Google Colab. Quy tắc viết lúc 21:30 ngày 2027-01-02, trước khi chạy: báo cáo dù tốt hay xấu, chỉ chấm lượt đủ, **không tính là model thứ tư của kế hoạch** (ô đó vẫn là p = 1), và nếu gói 3 chạy xong thì báo cáo cả hai. Prompt, thiết lập và dữ liệu giống gói 3; khác ở file model, số prompt chạy cùng lúc (2 thay vì 4) và chỉ gồm bốn hệ của nhóm này. Ba lượt đủ, 309 prompt mỗi lượt, trùng với prompt của các gói trên; 255 câu trả lời trùng từng chữ ở cả ba lượt; hai câu trả lời của `cited-joint` bị cắt vì quá dài, tính là không đọc được. SHA-256 của `replies.json` bắt đầu bằng `921d58e34e580235`, ghi lại trước khi chấm.

Mỗi ô: số mục trích dẫn nhầm bị loại · số mục đúng được giữ, ở lượt 1 / 2 / 3.

| Hệ | Đủ mục (47 nhầm, 60 đúng) | Bỏ 12 mục (41 nhầm, 54 đúng) |
|---|---|---|
| `cited-plain` | 0 / 0 / 0 · 56 / 56 / 56 | 0 / 0 / 0 · 51 / 51 / 51 |
| `cited-joint` | 21 / 19 / 20 · 55 / 54 / 54 | 15 / 15 / 15 · 50 / 49 / 49 |
| `cited-read` | 42 / 42 / 42 · 60 / 60 / 60 | 36 / 36 / 36 · 54 / 54 / 54 |
| `cited-listed` | 43 / 43 / 43 · 60 / 60 / 60 | 37 / 37 / 37 · 54 / 54 / 54 |

- **Cùng hướng với ba model kia.** `cited-listed` hơn `cited-joint` 25,6 điểm phần trăm (17,5–33,4), khi bỏ 12 mục là 28,3 (19,6–36,5); p = 0,0001 chưa hiệu chỉnh.
- **Khoảng cách nhỏ hơn mức 32–40 điểm của ba model kia**, vì model này khi chỉ được dặn đã loại 19–21 mục, nhiều hơn ba model kia (6–18).
- Cả bốn mục mà `cited-listed` để sót đều nằm trong 10 mục đã nêu ở cuối mục này, gồm cả mục người đọc gán nhầm.

### Câu có/không (215 câu có nhãn rõ, 30 câu K1)

Mỗi ô: tỷ lệ đúng trên 157 câu V1 · số câu V2 trả lời đúng (trên 55 câu người đọc gán "không"), ở lượt 1 / 2 / 3.

| Hệ | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B |
|---|---|---|---|
| `closed` | 0,503 / 0,510 / 0,490 · 38 / 38 / 38 | 0,484 / 0,490 / 0,478 · 43 / 43 / 40 | 0,624 / 0,637 / 0,637 · 28 / 33 / 29 |
| `text` | 0,828 / 0,834 / 0,834 · 53 / 53 / 53 | 0,879 / 0,873 / 0,866 · 54 / 54 / 53 | 0,866 / 0,866 / 0,866 · 54 / 54 / 54 |
| `joint` | 0,866 / 0,866 / 0,866 · 48 / 48 / 47 | 0,898 / 0,866 / 0,885 · 31 / 30 / 32 | 0,860 / 0,860 / 0,860 · 54 / 54 / 54 |
| `proposed` | 0,841 / 0,828 / 0,841 · 55 / 55 / 55 | 0,860 / 0,854 / 0,854 · 55 / 55 / 55 | 0,847 / 0,854 / 0,860 · 55 / 55 / 55 |
| `proposed-listed` | 0,828 / 0,841 / 0,828 · 54 / 54 / 54 | 0,873 / 0,860 / 0,841 · 51 / 52 / 54 | 0,847 / 0,841 / 0,847 · 55 / 55 / 55 |
| `record` (không LLM) | 0,675 · 0 | 0,675 · 0 | 0,675 · 0 |
| `names` (không LLM) | 0,586 · 55 | 0,586 · 55 | 0,586 · 55 |
| `cue-words` (không LLM) | 0,701 · 55 | 0,701 · 55 | 0,701 · 55 |

Khi bỏ 26 mục gần tập thử (139 câu V1, 50 câu V2):

| Hệ | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B |
|---|---|---|---|
| `closed` | 0,496 / 0,504 / 0,482 · 33 / 33 / 33 | 0,460 / 0,468 / 0,453 · 38 / 38 / 35 | 0,604 / 0,612 / 0,612 · 26 / 31 / 26 |
| `text` | 0,806 / 0,813 / 0,813 · 48 / 48 / 48 | 0,871 / 0,863 / 0,856 · 49 / 49 / 49 | 0,849 / 0,849 / 0,849 · 49 / 49 / 49 |
| `joint` | 0,849 / 0,849 / 0,849 · 43 / 43 / 42 | 0,892 / 0,856 / 0,878 · 28 / 27 / 30 | 0,842 / 0,842 / 0,842 · 49 / 49 / 49 |
| `proposed` | 0,835 / 0,827 / 0,842 · 50 / 50 / 50 | 0,856 / 0,849 / 0,849 · 50 / 50 / 50 | 0,842 / 0,849 / 0,849 · 50 / 50 / 50 |
| `proposed-listed` | 0,813 / 0,820 / 0,813 · 49 / 49 / 49 | 0,863 / 0,863 / 0,835 · 48 / 48 / 49 | 0,842 / 0,835 / 0,842 · 50 / 50 / 50 |
| `record` (không LLM) | 0,655 · 0 | 0,655 · 0 | 0,655 · 0 |
| `names` (không LLM) | 0,597 · 50 | 0,597 · 50 | 0,597 · 50 |
| `cue-words` (không LLM) | 0,683 · 50 | 0,683 · 50 | 0,683 · 50 |

- **Tiêu chí 1:** `joint` sai 13,3%, 43,6% và 1,8% số câu V2; cần ít nhất 20%. Chỉ gpt-oss-20b đạt: khi được đưa thêm bản ghi của KG, nó tin bản ghi, trong khi `text` chỉ sai 1–2 câu.
- **Tiêu chí 2:** `proposed` so với `joint` ở V1: −3,0 (−7,9 đến 1,7), −2,8 (−7,3 đến 1,5) và −0,6 (−3,7 đến 2,4) điểm phần trăm. Đạt ở cả ba model theo ngưỡng đã chốt, nhưng cả ba hiệu đều âm.
- **Tiêu chí 3:** `proposed` hơn mẹo đếm từ khóa 13,6, 15,5 và 15,3 điểm phần trăm; p sau Holm 0,0068, 0,0016 và 0,0051.
- **Đọc tóm tắt bằng LLM hơn code ở nhóm này**, và `text` (RAG văn bản thường) đã đủ tốt: cao hơn `proposed` ở hai trong ba model trên V1.
- **Bỏ bảy mục mà người đọc làm khác hướng dẫn** (mục 13): tỷ lệ đúng ở V1 của các hệ dùng tài liệu tăng khoảng 1–2 điểm phần trăm, ba tiêu chí cho cùng kết quả ở mọi model.
- **K1** (30 câu về chất không có bản ghi): mọi hệ đọc dữ liệu trả lời đúng 30/30 ở cả chín lượt. `closed` đúng 28, 28–29 và 19–22.

### Câu tra đồ thị (160 câu nhóm G, 20 câu K3)

Cột G1a–G6 là F1 trung bình ba lượt.

| Model | Hệ | F1 ba lượt | G1a | G1b | G2 | G4 | G5 | G6 | K3 từ chối | không đọc được |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3.5-9B | `list-text` | 0,161 / 0,161 / 0,164 | 0,411 | 0,083 | 0,178 | 0,089 | 0,000 | 0,178 | 20 / 20 / 20 | 0 / 0 / 0 |
| Qwen3.5-9B | `list-cypher` | 0,631 / 0,627 / 0,626 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 0,007 | 19 / 18 / 19 | 36 / 33 / 37 |
| Qwen3.5-9B | `list-graph` | 0,634 / 0,630 / 0,603 | 1,000 | 1,000 | 0,983 | 0,067 | 1,000 | 0,311 | 20 / 20 / 20 | 47 / 47 / 51 |
| gpt-oss-20b | `list-text` | 0,158 / 0,148 / 0,145 | 0,338 | 0,083 | 0,242 | 0,114 | 0,000 | 0,143 | 20 / 20 / 20 | 1 / 1 / 0 |
| gpt-oss-20b | `list-cypher` | 0,771 / 0,731 / 0,710 | 1,000 | 1,000 | 1,000 | 0,617 | 0,950 | 0,444 | 20 / 20 / 20 | 5 / 2 / 2 |
| gpt-oss-20b | `list-graph` | 0,917 / 0,885 / 0,912 | 1,000 | 1,000 | 1,000 | 0,889 | 0,950 | 0,799 | 19 / 18 / 19 | 10 / 14 / 12 |
| Qwen4-35B | `list-text` | 0,152 / 0,146 / 0,144 | 0,306 | 0,083 | 0,208 | 0,092 | 0,050 | 0,147 | 20 / 20 / 20 | 0 / 0 / 0 |
| Qwen4-35B | `list-cypher` | 0,587 / 0,562 / 0,555 | 1,000 | 1,000 | 1,000 | 0,767 | 0,417 | 0,121 | 19 / 19 / 19 | 4 / 2 / 2 |
| Qwen4-35B | `list-graph` | 0,888 / 0,901 / 0,892 | 1,000 | 1,000 | 1,000 | 0,750 | 1,000 | 0,800 | 20 / 19 / 19 | 1 / 1 / 2 |
| (không LLM) | `lookup` | 0,646 | 1,000 | 1,000 | 1,000 | 1,000 | 1,000 | 0,056 | 0 | 0 |
| (không LLM) | `guess` | 0,208 | 0,099 | 0,375 | 0,025 | 0,507 | 0,450 | 0,070 | 20 | 0 |

- **`list-graph` trừ `list-cypher`:** −0,005 (−0,081 đến 0,064), +0,167 (0,111 đến 0,223) và +0,325 (0,265 đến 0,385). p sau Holm 0,0004 ở hai model sau. Lập kế hoạch hơn ở hai model, ngang ở Qwen3.5-9B.
- **Phần lớn chênh lệch nằm ở G6**, loại phải đi qua bài báo: 0,13 trong 0,17 ở gpt-oss-20b và 0,25 trong 0,33 ở Qwen4-35B. Phần còn lại ở G4 (gpt-oss-20b) và G5 (Qwen4-35B). Ở Qwen3.5-9B, lập kế hoạch hơn ở G6 nhưng hỏng ở G4, nên hai phần triệt tiêu nhau.
- **Luật tra theo tên không dùng LLM đã đúng hết năm loại còn lại**, vì câu viết theo mẫu. Chỉ G6 mới phân biệt được các hệ.
- `list-closed` không nằm trong gói chạy chính thức, nên không có điểm.

**Vì sao viết Cypher thấp ở G6: lỗi của model, không phải của chương trình chấm.** Đã chạy lại mọi truy vấn đã lưu và đọc theo loại lỗi (60 câu G6, ba lượt, 180 truy vấn mỗi model). "Quên" là thiếu điều kiện hai chất phải cùng một bài báo:

| | Qwen3.5-9B | gpt-oss-20b | Qwen4-35B |
|---|---|---|---|
| Quên điều kiện cùng bài · trong đó đúng | 173 · 0 | 103 · 0 | 167 · 0 |
| Có điều kiện đó · trong đó đúng | 7 · 0 | 77 · 74 | 13 · 13 |
| Không chạy được | 105 | 9 | 2 |

Truy vấn thiếu điều kiện vẫn chạy và trả về gần như mọi chất của cây. Ở G5, Qwen4-35B đếm nhầm số nhóm chất thay vì số chất ở 28 trong 60 truy vấn. Prompt của `list-cypher` đã khóa sau năm bản thử (mục 11), nên không sửa và không chạy lại.

**Kế hoạch sai ở đâu:** Qwen3.5-9B viết sai cấu trúc ở 47–51 câu mỗi lượt, chủ yếu ở G4 và G6. Code phát hiện được nên hệ không trả lời, thay vì trả lời sai.

### So với lượt thử

Hướng của các kết luận chính giống tập thử (mục 10, 11, 12). Hai chỗ khác:
- `cited-read` loại 42–46 trong 47 mục, cao hơn hẳn lượt thử (20–28 trong 35 với cùng ba model), có lẽ vì tập chính thức giới hạn số câu của mỗi cây, nên không bị một cặp tên gần giống chi phối như *E. fischeri* và *E. fischeriana* ở mục 12.
- F1 của câu tra đồ thị thấp hơn lượt thử, một phần vì G6 chiếm 60 trong 160 câu, so với 12 trong 72 câu.

### Chưa chấm và giới hạn

- 40 câu V3 đã chạy nhưng chưa có nhãn, nên không có điểm.
- Một người gán nhãn, chỉ dựa trên tiêu đề và tóm tắt, không có chuyên gia Dược.
- **Nhãn của người đọc có lỗi.** Có 20 mục bị cả ba model chọn khác người đọc (16 câu có/không, 4 cặp cây – bài). Ngày 2027-01-02, sau khi chấm, người đọc xem lại cả 20 mục trên trang có hiện câu trả lời của model và có gợi ý của agent: 12 mục nhận là đọc nhầm (11 câu có/không, 1 cặp cây – bài), 7 mục bài viết mơ hồ, 1 mục model sai. Hai mục trong số này được xếp lại sau khi agent chỉ ra câu liên quan trong bài. Nhãn và điểm giữ nguyên. Không được tính lại điểm theo lần xem lại này: nó chỉ xét các mục mà model chọn khác, nên sẽ thiên vị model, và cũng không cho biết tỷ lệ nhầm của cả bộ nhãn.
- **Các mục mà chỉ một hoặc hai model chọn khác người đọc:** 38 mục, người đọc xem lại 35 (2027-01-03): 26 mục xếp là model sai (gồm cả 6 cặp cây – bài), 5 mơ hồ, 3 đọc nhầm, 1 chưa kết luận; 4 mục trong số này được xếp lại sau khi agent chỉ ra câu liên quan trong bài. Agent đối chiếu 32 câu có/không với hướng dẫn và thấy hai loại không phải lỗi đọc của model:
  - 6 câu mà cây chỉ có este, glycoside hoặc dẫn xuất khác của chất: hướng dẫn ghi "không", nhãn là "có". Sáu nhãn này nằm ngoài bảy mục đã biết ở mục 13, tìm thấy sau khi chấm, nên chỉ ghi lại, không chấm lại.
  - 3 câu mà Qwen3.5-9B chọn đúng như nhãn nhưng `proposed-listed` không nhận: 2 câu hỏng JSON vì câu trích chứa dấu ngoặc kép, 1 câu trích bị ghép nên không khớp nguyên văn. Cách tính giữ như đã chốt (không đọc được là sai).
- **Trong 7 cặp cây – bài có nhãn "không rõ"** (không tính điểm), người đọc xem lại 6: 5 đọc nhầm (1 mục xếp lại theo gợi ý của agent), 1 mơ hồ. Không đưa vào điểm.
- **`cited-listed` bỏ sót gì:** 37 trong 47 mục nhầm bị loại ở mọi lượt của cả ba model. 10 mục bị sót ít nhất một lần: 5 mục model trả lời "không rõ" nên luật giữ lại (gpt-oss-20b ở cả 5), 4 mục model cho là bài có nghiên cứu cây được hỏi, và 1 mục là do người đọc gán nhầm, cũng là mục duy nhất Qwen3.5-9B để sót.
- Câu có trích dẫn nhầm được chọn bằng phép so tên. Trong mẫu ngẫu nhiên ([PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md) mục 7), 4 trong 60 cặp mà phép so tên cho là đúng loài bị người đọc đánh giá là về cây khác; tập này không đo LLM làm được gì với loại đó.

## 15. Phần thêm, làm sau khi đã thấy kết quả chính thức (2027-01-03)

Mục này **không đổi kết luận nào của mục 14**. Mọi thứ ở đây được nghĩ ra khi đã biết điểm chính thức, nên trong bài viết phải gọi đúng tên là phần thêm. Quy tắc viết trước từng bước, kèm giờ viết, nằm nguyên văn ở [RULES_20270103.txt](RULES_20270103.txt); mỗi lần thêm quy tắc đều ghi rõ lúc đó đã thấy gì. Tóm tắt:

| Phần | Câu hỏi | Dữ liệu | Chốt trước |
|---|---|---|---|
| A | Khi câu không được chọn bằng phép so tên, model gắn nhãn trích dẫn đúng tới đâu? | 100 cặp ngẫu nhiên có nhãn của người đọc ([PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md) mục 7) | Prompt `cited-read` và `cited-listed` giữ nguyên. Chỉ có 4 cặp mà phép so tên bỏ sót, nên không đặt ngưỡng đạt |
| B | Các ý tưởng đã công bố khác làm được gì trên cùng 50 câu? | 33 câu thử một lượt, 50 câu chính thức ba lượt | `vietherb_graphrag.rivals`: `cited-notes`, `cited-own`, `cited-graded`, `cited-claims`. Mỗi prompt một bản, viết trước khi thấy câu trả lời nào; chỉ được sửa định dạng một lần nếu hơn 10% câu thử không đọc được. So với `cited-listed`, hiệu chỉnh Holm |
| C | Cho code quyết định chỗ tên đã rõ, chỉ hỏi model phần còn lại thì sao? | Câu trả lời đã lưu | `cited-cascade`, và `cited-confirm` (thêm sau khi thấy điểm của `cited-cascade`) |
| D | Đọc mọi cặp cây – bài của KG một lần bằng một model | Khoảng 14.170 cặp có tiêu đề | Qwen3.5-9B, prompt `cited-read`. Chỉ là ý kiến của model, không dùng để sửa KG hay nhãn |
| L | Trích dẫn nhầm có phải chỉ là chuyện của 300 loài được nghiên cứu nhiều nhất? | 3.000 cặp rút ngẫu nhiên từ 99.157 cặp cây – bài còn lại của LOTUS (26.672 loài, seed 20270103) | Cùng code xếp loại, không chỉnh sau khi thấy bài. Dự đoán: tỷ lệ không thấp hơn 11,7% của 300 loài |
| S | Khi chưa đọc gì, nên đọc trích dẫn nào trước? | Bảng LOTUS, không dùng văn bản | Bốn cách ở dưới, dự đoán viết trước, thử trên mẫu L mà không chỉnh lại |
| P | Ước lượng tỷ lệ 23,2% chặt hơn | 100 nhãn của người đọc và nhãn của model ở phần D | Prediction-powered inference theo hai tầng, khoảng tin cậy Agresti–Min |

**Các công thức của phần S.** Gọi n là số loài được ghi cho cùng một chất và cùng một bài, C(d) là các chất của bài d, C(t,d) là các chất bài đó ghi cho cây t:

- **S1:** tỷ lệ bản ghi có bài chỉ nêu loài khác bằng 1 − k/n khi n ≥ 3. Khớp trên 300 loài được k = 2,113.
- **S2:** hồi quy logistic trên tám đặc trưng của cặp, để so sánh.
- **S3:** phần của cây t trong bài d, s(t,d) = (1/|C(d)|) · Σ 1/n(c,d), cộng trên các chất c thuộc C(t,d). Mỗi chất của bài có một phiếu, chia đều cho các loài được ghi; không có tham số nào phải khớp. Cặp có s càng nhỏ càng nên đọc trước.
- **S4:** tỷ lệ nhầm của cặp xấp xỉ max(0, 1 − k·s), dùng lại k của S1.

**Đã thấy trên 300 loài trước khi khóa quy tắc** (9.546 cặp có nêu loài, 1.690 cặp chỉ nêu loài khác), nên các số này không phải là kiểm chứng: AUC của s là 0,964, của S2 là 0,963 khi để riêng từng chi, của số loài trên mỗi chất là 0,893. Đọc các cặp có s < 0,6 (32,3% số cặp) thì gặp 97,0% số cặp nhầm. Mô đun `vietherb_benchmark.citation_risk`, số đầy đủ ở `data/profiles/`.

Kết quả của các phần được thêm vào đây khi chạy xong, dù tốt hay xấu.
