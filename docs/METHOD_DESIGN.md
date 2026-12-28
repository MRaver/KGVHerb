# Phương pháp hỏi đáp (đóng góp C3): bản nháp thiết kế

Cập nhật: 2026-12-28. **Bản nháp, chờ bạn và thầy quyết (mục 8).** Chưa chạy LLM nào nên chưa có kết quả nào. Số về dữ liệu là số đã đo; chỗ nào là dự đoán thì ghi rõ.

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
- **LLM không phải đọc nhiều.** Chỉ khoảng 11% số cặp cây–chất trong KG có bài nêu tên chất trong tóm tắt. Các cặp khác chỉ cần so tên.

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

**Chấm riêng bước kiểm.** Khoảng 200 cặp V1 có nhãn "có", "không", "không rõ" của hai người đọc. So nhãn đó với kết luận của bước đọc, dùng cả các cặp "không rõ".

**Mọi hệ dùng chung** LLM, bước nhận tên, kho tóm tắt, phép tìm và mẫu câu trả lời. Trong [một bài KG-RAG y sinh](https://doi.org/10.1093/bioinformatics/btae560), text-to-Cypher tụt từ 75% xuống 0% chỉ vì tên bệnh bị viết thường. Thắng một baseline hỏng như vậy thì không chứng minh được gì. Text-to-Cypher cũng được cho một bản đồ thị phẳng (cây nối thẳng với chất, DOI ghi trên cạnh).

**Tái lập:** nhiệt độ 0, chỉnh prompt chỉ trên các loài để thử, lưu mọi prompt, chứng cứ và câu trả lời thô.

**Bỏ hoặc thay từng phần để xem phần nào có tác dụng:**
- chỉ so tên, không cho LLM đọc tóm tắt;
- thay bước kiểm bằng cách đếm số nguồn nói giống nhau (cách của BioWeave, mục 7);
- không tìm thêm trong tóm tắt;
- không dùng tên đồng nghĩa;
- chỉ đồ thị, không văn bản (so được thẳng với text-to-Cypher);
- RAG văn bản chỉ dùng BM25, để biết khâu tìm làm mất bao nhiêu;
- ở nhóm G, thay tên bằng mã ngẫu nhiên để loại phần LLM nhớ sẵn (ý của BRINK).

## 6. Khối lượng chạy

Ước lượng thô: khoảng 25–30 triệu token đầu vào cho mỗi LLM, chưa kể chạy thử. Cách tính: 420 câu, khoảng 310 câu có thêm bản tên Việt; sáu hệ dùng tổng cộng khoảng 23.000 token cho một câu (mỗi tóm tắt trung bình 980 ký tự); cộng các lượt bỏ từng phần, chỉ với bản tên khoa học.

Máy đang chứa repo chỉ có GPU 4 GB và chưa cài phần mềm chạy LLM. Cần một máy có GPU từ 16 GB, Colab/Kaggle, hoặc API.

## 7. Công trình gần nhất

| Công trình | Giống ở đâu | Khác ở đâu |
|---|---|---|
| [ProVe](https://doi.org/10.3233/SW-233467) (2023) | Kiểm một phát biểu của Wikidata bằng chính trang web mà nó dẫn | Không hỏi đáp. Kiểm cả KG, không phải lúc trả lời |
| [PAGORAG](https://arxiv.org/abs/2612.08561), [A2RAG](https://arxiv.org/abs/2601.21162) (2026) | GraphRAG có kiểm chứng cứ, thiếu thì tìm lại hoặc từ chối | Kiểm **câu trả lời** (PAGORAG kiểm từng ý) với đoạn văn đã lấy. Đồ thị được rút từ chính kho văn bản |
| [GraphRAGProv](https://arxiv.org/abs/2610.37237) (2026) | Mỗi phát biểu nối về đoạn văn gốc, cho thấy lỗi ngay cả khi đáp án đúng | Đồ thị cũng do LLM rút ra. Người dùng tự mở đoạn văn để kiểm |
| [BRINK](https://arxiv.org/abs/2508.08344) (EACL 2026) | Đo GraphRAG khi KG thiếu dữ kiện | Tác giả tự xóa dữ kiện để tạo chỗ thiếu |
| [BioMedHop](https://arxiv.org/abs/2606.16211) (2026) | Hỏi đáp y sinh, ghép KG với văn bản. Hệ BioWeave của họ chấm độ tin của **từng mẩu chứng cứ**, kể cả đường đi trong KG | Độ tin tính từ loại nguồn và số nguồn khác nói giống nhau, không mở bài mà bản ghi dẫn. Đáp án lấy từ mẫu trên KG |
| [MetaboT](https://arxiv.org/abs/2510.01724) (2025) | Hỏi đáp trên KG hóa thực vật | LLM viết SPARQL. Không thấy phần kiểm bài báo được dẫn |
| [VietMedKG](https://doi.org/10.1145/3744740) (2025) | Tiếng Việt, y học cổ truyền | Repo của họ không có nguồn cho từng dữ kiện (mình chưa đọc bản tạp chí) |

**Phần có thể là của mình:**
1. Chỗ sai và chỗ thiếu của KG là có thật, và nhãn do người đọc nguồn gán.
2. Mỗi bản ghi được kiểm với chính bài nó dẫn, ngay trong lúc trả lời.
3. Câu hỏi và tên cây tiếng Việt, chứng cứ tiếng Anh.

**Chưa được viết "đầu tiên".** Mình mới tìm bằng 7 truy vấn web và mở bản arXiv của các bài trên. Đợt đọc L3 phải tìm có hệ thống.

## 8. Cần quyết

| # | Câu hỏi | Mình đề xuất |
|---|---|---|
| 1 | "Kiểm bản ghi với bài được dẫn" có là trọng tâm của C3 không? | Có, với điều kiện thử sớm rủi ro ở mục 4 |
| 2 | Dùng LLM nào? | Một model mở chạy được trên GPU 16 GB và một model trả phí mạnh hơn, để biết kết luận có phụ thuộc model không |
| 3 | Hệ đề xuất dùng kế hoạch gồm các phép cơ bản hay Cypher tự do? | Kế hoạch (mục 3). Text-to-Cypher vẫn có mặt làm baseline |
| 4 | Có thử phép tìm bằng embedding không? | Chỉ khi kịp. Nó chỉ cho biết thêm về khâu tìm |
| 5 | Tiêu chí ở mục 5 đã hợp lý chưa? | Chốt trước khi chạy, không sửa sau khi thấy kết quả |

## 9. Làm được ngay, không cần chờ quyết

- Gói chứng cứ: từ một cặp cây–chất ra bản ghi, bài được dẫn, tóm tắt, và mức kiểm theo luật so tên.
- Các phép tra cơ bản, chạy trên file offline.
- Prompt nháp cho các hệ, ghi ra file để chạy bằng LLM bất kỳ, rồi đọc câu trả lời về để chấm.

Hai việc phải xin phép vì có ghi vào Neo4j: import tên và nhóm hợp chất ([KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md), mục 5b), và tạo bản đồ thị phẳng cho text-to-Cypher.
