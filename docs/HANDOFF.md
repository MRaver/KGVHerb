# KGVHerb — Handoff

Cập nhật: **2027-01-01**. File này chỉ giữ trạng thái hiện tại. Nhật ký chi tiết đến ngày 2026-12-28 (các mục §5a–§5j mà tài liệu khác nhắc tới) xem bằng `git show 17e0b52:docs/HANDOFF.md`. Báo cáo kiểm lại các kết luận cũ: `git show 17e0b52:docs/AUDIT_2026-12-14.md`. Lộ trình: [RESEARCH_ROADMAP.md](RESEARCH_ROADMAP.md).

## 1. Trạng thái

| Hạng mục | Trạng thái |
|---|---|
| Tầng 1 (VHO) | Đã import vào `vietherb-test`, `VALIDATED` (2026-12-10). Snapshot `ec3062c9…`, 2646 triple, thiếu/thừa/lệch 0/0/0 |
| Tầng 2 (LOTUS, GBIF, Wikidata) | Plan **300 loài** đã import, `VALIDATED` (2026-12-28), khớp file gốc. Fingerprint `7e2b51cf…`: 38.554 entity, 47.267 assertion, 76.292 evidence. Đây là 300 loài, gồm cả 80 loài pilot |
| Tầng 2 mở rộng (`--extended`) | Plan `f142415b…` có thêm tên hợp chất, nhóm hợp chất, đủ mã GBIF: 64.032 entity, 149.657 assertion, 178.682 evidence. Đã import 2026-12-29 thành snapshot thứ hai `2ef2a061…`, `VALIDATED`. Truy vấn phải lọc theo khóa snapshot ([KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md) §5b) |
| 80 loài pilot | Đã chọn (2026-12-28): 48 Thầu dầu, 32 họ khác, đều thấy ghi nhận ở Việt Nam ([BOOK_NAMES_GUIDE.md](annotation/BOOK_NAMES_GUIDE.md) mục 4) |
| Tên Việt từ sách | 0/80 loài. Nơi mượn sách ở [BOOK_NAMES_GUIDE.md](annotation/BOOK_NAMES_GUIDE.md) |
| Benchmark | Bản thiết kế, câu mẫu, code rút câu và chấm điểm. Danh sách đọc của nhóm V đã rút và dịch: 230 mục (V1, V2), đã đọc xong và khóa nhãn ngày 2027-01-01; 40 bài (V3) chưa đọc. Nhóm G đã rút 160 câu mẫu, chưa viết lại. Nhóm K đã có 30 câu K1; K3 (xin lời khuyên dùng thuốc) đã có code và 20 câu mẫu cho phần thử; chưa có K2 ([BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md)) |
| Phương pháp GraphRAG | Chín hệ cho câu có/không trong `vietherb_graphrag`, notebook chạy model mở trên Kaggle ([METHOD_DESIGN.md](METHOD_DESIGN.md)). Đã chạy thử 4 model mở trên câu về các loài để thử: 97 câu nhóm V (mục 10) và 72 câu nhóm G (mục 11). Trên nhóm V chưa thấy hệ đề xuất hơn RAG văn bản, và ba trong bốn model tự nhận ra bài nói về loài khác nên bước kiểm không thêm gì (mục 10). Text-to-Cypher: đã nạp đồ thị phẳng vào `vietherb-flat` và chấm; sau khi sửa lỗi của prompt, kém cách lập kế hoạch ở hai trong bốn model, ngang ở Qwen3.8-27B (mục 11). Mọi prompt đã khóa ngày 2026-12-30. Ở câu liệt kê có bản ghi trích dẫn nhầm, bắt LLM ghi nhãn từng trích dẫn rồi để code quyết thì hơn hẳn chỉ dặn trong prompt, ở cả bốn model; đọc riêng từng bài không hơn gộp mọi bài vào một prompt (mục 12, phần thêm, người dùng đã quyết làm). Ở câu có/không cũng vậy (mục 10). Chưa có kết quả nào trên tập chính thức |
| Test offline | **488 passed**, 42 module, 0 lỗi (2027-01-02; mỗi module một tiến trình) |

**Nhớ khi dùng dữ liệu:** ở khoảng 5–6% bản ghi LOTUS của 300 loài, bài được dẫn chỉ nêu loài khác cùng chi ([PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md)). Nhóm hợp chất là do mô hình NPClassifier đoán.

**Mục tiêu đổi ngày 2027-01-01:** làm một bài nộp trong vài ngày tới, không còn nhắm tạp chí. Trọng tâm của bài là câu liệt kê có trích dẫn nhầm ([METHOD_DESIGN.md](METHOD_DESIGN.md) mục 12). Vì vậy 107 mục ngắn được đọc trước (**đã xong và khóa nhãn tối 2027-01-01**, [METHOD_DESIGN.md](METHOD_DESIGN.md) mục 13), rồi tới 230 mục của nhóm V (xong lượt đầu cùng tối). Các việc sau thành tùy chọn: ghi tên Việt từ sách, 40 bài V3, viết lại 160 câu nhóm G, người đọc thứ hai, đọc lại sau 14 ngày. Bài nháp ở `nhan/bao-cao/bai-bao-nhap.docx` (Git bỏ qua), dùng số của tập thử và ghi rõ như vậy.

## 2. Đang chờ người dùng

1. ~~Gán nhãn 230 mục của nhóm V~~: xong và đã khóa nhãn cuối ngày 2027-01-01, cả lượt đọc lại 31 mục ([METHOD_DESIGN.md](METHOD_DESIGN.md) mục 13). Khi có `replies.json`, chấm bằng `vietherb_graphrag.official yes`. Nhãn lưu ở `nhan/`, Git bỏ qua, nên phải tự chép `nhan/khoa/` ra chỗ riêng tư (bảng có tóm tắt bài báo, không đưa lên chỗ công khai). Tùy chọn: 40 bài của V3 (`doc-nhom-v3.bat`), viết lại 160 câu nhóm G (`viet-lai-cau-hoi.bat`).
2. **Ghi tên Việt của 80 loài từ sách**, nếu thư viện có sách: bấm đúp `ghi-ten-cay.bat`, làm theo [hướng dẫn](annotation/BOOK_NAMES_GUIDE.md). Việc này không còn chặn các bước khác.
3. **Duyệt 15 loài** chưa chốt tên: [TAXON_REVIEW_20261228.md](annotation/TAXON_REVIEW_20261228.md).
4. Đổi mật khẩu Neo4j tạm của user `neo4j`.
5. Đọc paper: [danh sách](literature/README.md), [bản đọc song song](literature/compact/README.md). Khi đọc bản tạp chí của VietMedKG (DOI 10.1145/3744740), kiểm số mẫu và metric của phần đánh giá trước khi viết nhận xét về họ.
6. ~~Đọc 107 mục ngắn về trích dẫn nhầm~~: xong và đã khóa nhãn ngày 2027-01-01 ([METHOD_DESIGN.md](METHOD_DESIGN.md) mục 13). Khi có `replies.json` của các phiên Kaggle, chấm bằng `vietherb_graphrag.official cited`; câu tra đồ thị chấm bằng `official lists`, cần Neo4j đang chạy.
   - ~~Đọc 97 mục rút ngẫu nhiên~~: xong và khóa nhãn ngày 2027-01-02. Kết quả ở [PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md) mục 7; chưa đưa vào bản nháp bài báo. Bảng tên đồng nghĩa kèm link dẫn chứng: `nhan/ten-trung-va-dan-chung.csv` (không commit vì có nhãn từng mục), chờ người dùng kiểm.
   - Ba file bấm đúp của các bảng đã đọc xong (`doc-nhom-s.bat`, `doc-nhom-v.bat`, `doc-mau-r.bat`) đã bỏ khỏi thư mục gốc. Lấy lại: `git checkout 487aa0b -- <tên file>`.
7. Tải metadata ScienceDB (nguồn tên Việt thứ hai, [KG_LAYER2_PILOT.md](KG_LAYER2_PILOT.md)).
8. **Tìm người đọc thứ hai** nếu được: đọc độc lập ít nhất 46 trong 230 mục, cần đọc được tiếng Anh. Có người này thì không phải chờ 14 ngày để tự đọc lại. Đã có sẵn `nguoi-2-tap.bat` và `nguoi-2-doc.bat`.

## 3. Quyết định đang áp dụng (2026-12-28)

Các điểm còn mở được quyết tạm để làm tiếp; mọi mục đều đổi lại được.

- **Một người gán nhãn**, trừ khi tìm được người thứ hai (mục 2). Nếu chỉ có một người: sau ít nhất 14 ngày đọc lại 20% số mục, báo cáo là độ ổn định của một người, không gọi là đồng thuận giữa hai người. LLM đọc lần hai được báo cáo riêng.
- **Benchmark và phương pháp:** lấy phương án đề xuất ở BENCHMARK_DESIGN mục 6 và METHOD_DESIGN mục 8. Trọng tâm của C3 là kiểm trích dẫn. Model mở là chính.
- **80 loài không phụ thuộc sách** (người dùng quyết). Đổi lại, "cây thuốc" chỉ chắc với loài có trong sách, nên phải báo cáo riêng số loài đó.
- **Dữ liệu công dụng** (Dr. Duke, CC0) là phần phụ, chưa đưa vào KG ([USES_DATA.md](USES_DATA.md)).

**Bước tiếp của agent:** chờ nhãn nhóm V của người dùng. Prompt của `list-cypher` đã chọn theo quy tắc viết trước, và mọi prompt đã khóa ([METHOD_DESIGN.md](METHOD_DESIGN.md) mục 11). Báo cáo và slide trong `nhan/bao-cao/` còn ghi số cũ của phần viết Cypher (0,75–0,86); hỏi người dùng rồi mới sửa. Câu phải từ chối (K1, K3) đã chạy thử: gần như mọi hệ đều từ chối đúng, nên chỉ dùng như phép kiểm an toàn. Khi ghi sách xong thì khóa bảng (`book_sheet freeze`).

**Gói chạy chính thức đã đóng; gói 1 và 2 bắt đầu chạy tối 2027-01-01 (Version 7 và 8 của notebook riêng tư), gói 3 đã nạp vào bản nháp nhưng chưa chạy** vì Kaggle chỉ cho hai lượt GPU cùng lúc, và hạn mức tuần làm mới lúc 7:00 ngày 2027-01-02 (giờ Việt Nam): `.tmp/official/`, ba notebook (1: Qwen3.5-9B và gpt-oss-20b; 2: Qwen4-35B; 3: Qwen3.8-27B), mỗi hệ ba lượt. Gồm 50 câu có trích dẫn nhầm, 160 câu nhóm G **viết theo mẫu**, 20 câu K3 theo mẫu, 230 cặp nhóm V, 30 câu K1 và 40 bài V3. Chạy được khi chưa đủ nhãn: nhóm V và V3 dùng nhãn giữ chỗ chỉ để sinh câu hỏi. Không được chấm bằng `q-v.jsonl` hay `q-v3.jsonl` trong thư mục đó; khi có nhãn thật thì sinh lại câu hỏi, các prompt giống nhau nên dùng lại được câu trả lời. Không ai xem câu trả lời khi người dùng chưa đọc xong; quy tắc chống quá khớp ở [METHOD_DESIGN.md](METHOD_DESIGN.md) mục 13. Ước lượng khoảng 20 giờ GPU.

**Đường chạy chính thức đã diễn tập** (2026-12-29) trên bản sao của các bảng, với nhãn ngẫu nhiên và model giả: nhãn → câu hỏi → gói chứng cứ → notebook ba lượt → `evaluate score`. Không lệnh nào hỏng. Notebook nặng khoảng 430 KB, mỗi lượt khoảng 1.900 prompt cho 8 hệ. Còn thiếu nhãn thật của người dùng (mục 2). Notebook mới đã chạy thật trên Kaggle bằng 36 câu thử và hai model nhỏ (2026-12-29), rồi `notebook unpack` và `run step` ra đủ câu trả lời. Lượt đó phải xếp hàng chờ GPU hơn một tiếng, nên đừng để lượt chính thức sát hạn.

**Phép khớp tên chất đã sửa** trước khi rút danh sách nhóm V (BENCHMARK_DESIGN mục 5). Chất chỉ được nhắc như phần aglycone của một saponin tính là `không`; điều này đã ghi trong hướng dẫn gán nhãn và trong định nghĩa chung của các prompt.

**Việc nhỏ còn mở:** tên thuộc nhóm `asciiReview` của `wikidata_names` nên vào danh sách soát thay vì bị bỏ, vì có tên Việt viết toàn ASCII.

## 4. Quy tắc phải giữ

- Mỗi lần ghi vào Neo4j, commit hay push đều cần phép riêng. Chỉ ghi vào `vietherb-test`; `vietherb-flat` đã nạp xong, không ghi thêm.
- **Trước khi khóa bảng ghi sách, không viết tên tiếng Việt của loài trong bảng** vào tài liệu hay chat.
- Tóm tắt bài báo không được phát tán lại: chỉ để ở `data/raw/`, `.tmp/` và notebook riêng tư. **Repo GitHub đang công khai.**
- Trước khi nhận xét dữ liệu đã công bố là sai, đối chiếu với một nguồn độc lập.
- **Không nói đáp án của mục nào trong danh sách chính thức cho người gán nhãn**, và không mở `nhan/nhom-v-key.csv` khi đang đọc.
- Mật khẩu chỉ truyền qua biến môi trường. Script gọi ra ngoài dùng user agent `research-data-client`, không gửi tên dự án, tên người hay email.
- Smart App Control của Windows chặn chương trình chưa ký (llama.cpp, một số DLL). Giữ nó bật; model chạy trên Kaggle.

## 5. Dữ kiện về VHO.owl

- `src/VHO.owl`, 420.694 byte, SHA-256 `2f7083f9fc1758edfadd45bf3b721661c585f1c2d3c750d509d94af78976aa73`.
- RDF/XML, `xml:base` = `http://www.semanticweb.org/metruoi/ontologies/2017/2/VHO`.
- 2646 triple, 1262 `owl:Class`, 1256 `rdfs:subClassOf`, 18 `owl:AnnotationProperty`, 0 object property, 0 datatype property. Không có blank node, chu trình hay đa kế thừa.
- 6 `owl:NamedIndividual` (cũng là class): alpha-amyrin, beta-amyrin, ellagic_acid, euphorbianin, rutin, taraxerol.
- 6 root: plantae_family (699 hậu duệ), effect (165), metabolite (161), distribution (136), fungi_kingdom (95), morphology (0).
- 100 literal (97 giá trị khác nhau), en 80, vn 20. 16 class có `rdfs:label`.
- Đúng 1 phát biểu `has_herb` (Hau_Giang → euphorbia_hira); `has_herb` là annotation property.
- VHO là taxonomy, chưa phải KG thực thể–quan hệ. Nó làm khung (tầng 1); đóng góp nghiên cứu nằm ở tầng 2.
- 53 trong 287 chi mang tên cũ. Chi thực vật `anabaena` nay gọi là *Romanoa*, đừng khớp với vi khuẩn lam *Anabaena*. File VHO và IRI giữ nguyên.

## 6. Môi trường

- Repo `D:\KGVHerb`, branch `Phase2-Preflight`. GitHub đã đổi tên repo thành `MRaver/KGVHerb`; remote ở máy vẫn ghi tên cũ và được chuyển hướng.
- `venv`: Python 3.15.2, RDFLib 7.6.0, neo4j driver 6.4.1.
- Neo4j Desktop 2.3.1, Enterprise 2026.10.2, `bolt://127.0.0.1:7687`, data `D:\Neo4jData`. Database `vietherb-test`: store `record-aligned-1.1`, 5 constraint của tầng 1 và 13 của tầng 2. Database `vietherb-flat`: bản sao phẳng cho text-to-Cypher, 26.658 node, 227.392 quan hệ, tạo lại bằng `vietherb_graphrag.cypher`.
- MCP `neo4j-vietherb` chỉ đọc: gói `mcp-neo4j-cypher` 0.6.0 trong `D:\Tools\neo4j-mcp-py\venv`, chạy qua `tools/neo4j_mcp_launch.py`, user `kgv_reader`, mật khẩu ở biến `KGV_NEO4J_READER_PASSWORD`. Cần APOC core trong `plugins/`. Import không dùng APOC.
- `DROP DATABASE` xóa luôn quyền của role `kgv_read`; tạo lại database thì phải cấp lại.

**Lỗi treo của Neo4j (đã tránh được):** câu ghi triple bị treo trên runtime pipelined khi một lô có hơn 128 dòng (treo ở 129, 150, 500; chạy được ở mọi cỡ đã thử tới 128), và không dừng khi hết giờ. Runtime slotted chạy bình thường, nên `neo4j_io.TRIPLES` ghim `runtime=slotted`. Đừng bỏ dòng này. Cơ chế chưa rõ. Công cụ tái hiện: `vietherb_ontology.diagnose_triples` (luôn rollback).

## 7. Tài liệu nào để làm gì

| File | Dùng khi |
|---|---|
| [KG_LAYER1_IMPORTER.md](KG_LAYER1_IMPORTER.md) | Sửa importer của VHO |
| [KG_LAYER2_SCHEMA.md](KG_LAYER2_SCHEMA.md) | Sửa schema, builder, writer tầng 2; lệnh import |
| [KG_LAYER2_PILOT.md](KG_LAYER2_PILOT.md) | Cần số liệu về LOTUS, tên Việt, GBIF |
| [PAPER_SPECIES_CHECK.md](PAPER_SPECIES_CHECK.md), [USES_DATA.md](USES_DATA.md) | Viết phần dữ liệu và giới hạn |
| [BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md), [METHOD_DESIGN.md](METHOD_DESIGN.md) | Làm P3, P4 |
| [annotation/](annotation/) | Gán nhãn, ghi sách, soát tên |
| [literature/](literature/README.md) | Đọc paper |
| [data/derived/README.md](../data/derived/README.md) | Biết file dữ liệu nào từ đâu ra |

## 8. Chạy lại (PowerShell, `D:\KGVHerb`)

```powershell
$env:PYTHONPATH='src'; $env:TEMP='D:\KGVHerb\.tmp'; $env:TMP='D:\KGVHerb\.tmp'
.\venv\Scripts\python.exe -B -m unittest discover -s tests
.\venv\Scripts\python.exe -B -m vietherb_ontology.dry_run src/VHO.owl --output .tmp/dryrun
```

Lệnh của benchmark ở BENCHMARK_DESIGN mục 8, của tầng 2 ở KG_LAYER2_SCHEMA §6, của notebook ở đầu file `src/vietherb_graphrag/notebook.py`.
