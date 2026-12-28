# Phiếu soát tên loài (2026-12-28)

Có hai việc cần bạn quyết. Trả lời trong chat là đủ, ví dụ "đồng ý hết, trừ B-81".

1. Duyệt đề xuất cho 15 loài chưa chốt được tên (mục 1).
2. Chọn cách đếm khi nhiều dòng là cùng một loài (mục 2).

Đề xuất do Claude soạn từ GBIF, NCBI và Open Tree. Chưa có gì được áp dụng vào code hay KG. Mã dòng `A-6` nghĩa là pool A, rank 6 của `book-names-sheet-v2.csv`. Phiếu này không chứa tên tiếng Việt, nên đọc trước khi ghi sách cũng không sao.

## 1. Mười lăm loài chưa chốt tên

Chương trình không tự chốt khi mã GBIF trong LOTUS và kết quả so tên không khớp nhau, hoặc khi thiếu một trong hai.

**Bằng chứng rõ: đề nghị duyệt**

| Dòng | Tên trong bảng | Đề xuất (mã GBIF) | Căn cứ |
|---|---|---|---|
| A-6 | *Euphorbia esula* | *E. esula* L. (8203538) | Mã NCBI và Open Tree trong LOTUS đều là *E. esula* L. Riêng mã GBIF trỏ vào một tên trùng của tác giả khác (Kotschy) |
| A-28 | *Trewia nudiflora* | *Mallotus nudiflorus* (L.) Kulju & Welzen (5378648) | NCBI và GBIF đều ghi *Trewia nudiflora* L. là tên cũ của loài này |
| A-35 | *Euphorbia virgata* | *E. virgata* Waldst. & Kit. (7402123) | NCBI ghi đúng tác giả này. Mã GBIF trong LOTUS trỏ vào *E. virgata* Desf. |
| B-14 | *Artemisia annua* | *A. annua* L. (8373355) | NCBI và Open Tree là *A. annua* L. Mã GBIF trỏ vào *A. annua* Pall. |
| B-36 | *Citrus grandis* | *Citrus maxima* (Burm.) Merr. (3190160) | NCBI và GBIF đều ghi *C. grandis* (L.) Osbeck là tên cũ của *C. maxima* |
| B-97 | *Datura inoxia* | *D. innoxia* Mill. (2928755) | Cùng tác giả, chỉ khác một chữ n |
| B-109 | *Cullen corylifolia* | *Cullen corylifolium* (L.) Medik. (2948930) | Chỉ khác đuôi từ. Cùng mã Open Tree với B-101 |

**Có điểm chưa thống nhất: đề nghị theo GBIF, vì KG dùng GBIF làm chuẩn**

| Dòng | Tên trong bảng | Đề xuất (mã GBIF) | Điểm chưa thống nhất |
|---|---|---|---|
| A-52 | *Euphorbia jaxartica* | *E. virgata* Waldst. & Kit. (7402123) | GBIF coi là tên khác của *E. virgata*; NCBI để thành loài riêng |
| A-83 | *Mallotus philippinensis* | *M. philippensis* (Lam.) Müll.Arg. (5378605) | NCBI ghi đây là lỗi chính tả của *philippensis*. GBIF lại có một bản ghi *philippinensis* riêng |
| B-81 | *Malus pumila* | *Malus domestica* (Suckow) Borkh. (3001244) | GBIF coi là một; NCBI để riêng |
| B-125 | *Astragalus membranaceus* | *A. mongholicus* Bunge (5345341) | GBIF coi là một; NCBI để riêng |
| B-148 | *Murraya exotica* | *M. paniculata* (L.) Jacq. (8190743) | GBIF coi là một; NCBI để riêng |

**Chưa đủ căn cứ: đề nghị để trống**

| Dòng | Tên trong bảng | Vì sao |
|---|---|---|
| A-105 | *Chrozophora obliqua* | GBIF có ba bản ghi cùng tên, trỏ về hai loài khác nhau (*C. plicata*, *C. tinctoria*). LOTUS không có mã GBIF hay NCBI |
| B-12 | *Citrus deliciosa* | GBIF xếp một phần vào *C. ×aurantium*, một phần vào *C. reticulata* |
| B-66 | *Citrus unshiu* | Như B-12. NCBI để thành loài riêng |

Các dòng để trống vẫn nằm trong KG với tên của LOTUS, chỉ không được nối với GBIF và VHO.

## 2. Nhiều dòng, một loài

Quy tắc hiện tại lấy 48 dòng `y` đầu của pool A và 32 dòng `y` đầu của pool B. Quy tắc này đếm **dòng**, nên một loài mang hai tên sẽ chiếm hai suất.

**Đề xuất: các dòng cùng một loài chỉ chiếm một suất.** Bạn vẫn ghi sách cho từng dòng như bình thường, vì sách có thể dùng tên nào cũng được. Ảnh hưởng nhỏ: trong 48 + 32 dòng đầu chỉ có hai cặp là A-24/A-44 và A-28/A-37.

| Nhóm dòng | Cùng là loài | Trạng thái |
|---|---|---|
| A-24, A-44 | *Euphorbia jolkinii* | GBIF đã xác nhận |
| A-48, A-49 | *Euphorbia polycaulis* | GBIF đã xác nhận |
| A-54, A-55 | *Croton grewioides* | GBIF đã xác nhận |
| A-66, A-104 | *Croton cascarilloides* | GBIF đã xác nhận |
| A-89, A-101 | *Croton pulegiodorus* | GBIF đã xác nhận |
| B-77, B-78 | *Matricaria chamomilla* | GBIF đã xác nhận |
| A-28, A-37 | *Mallotus nudiflorus* | Khi bạn duyệt A-28 |
| A-35, A-52 | *Euphorbia virgata* | Khi bạn duyệt A-35 và A-52 |
| A-83, A-84 | *Mallotus philippensis* | Khi bạn duyệt A-83 |
| B-35, B-36 | *Citrus maxima* | Khi bạn duyệt B-36 |
| B-50, B-148 | *Murraya paniculata* | Khi bạn duyệt B-148 |
| B-81, B-82 | *Malus domestica* | Khi bạn duyệt B-81 |
| B-90, B-125 | *Astragalus mongholicus* | Khi bạn duyệt B-125 |
| B-101, B-109 | *Cullen corylifolium* | Khi bạn duyệt B-109 |

## 3. Khác loài nhưng dữ liệu trùng nhau (chỉ để biết)

GBIF coi các dòng dưới đây là loài khác nhau, nhưng LOTUS ghi cho chúng gần như cùng một bộ bản ghi. Không gộp trong KG và vẫn tính là hai suất. Khi làm benchmark, chúng phải nằm cùng một tập dev hoặc test.

| Nhóm dòng | Bản ghi chung | Bài báo thật sự nêu tên nào |
|---|---|---|
| B-11 *Citrus reticulata*, B-12 *C. deliciosa* | 987/987 | 1 trong 157 bài nêu *C. deliciosa* |
| B-124 *Astragalus trimestris*, B-125 *A. membranaceus* | 206/206 | 35 trong 54 bài viết *membranaceus*, không bài nào viết *trimestris* |
| A-62 *Euphorbia sulcata*, A-63 *E. retusa* | 55/55 | 2 trong 9 bài viết *retusa*, không bài nào viết *sulcata* |
| A-137 *Euphorbia stricta*, A-138 *E. bifida* | 17/17 | Cả 4 bài chỉ viết *E. serrulata*. GBIF ghi tên này là đồng nghĩa của cả hai loài, và của *E. hyssopifolia* (A-112) |
| A-89 *Croton pulegiodorus*, A-90 *C. tetradenius* | 16/16 | Không bài nào viết *tetradenius* |
| A-60 *Euphorbia lamprocarpa*, A-67 *E. cattimandoo* | 9 trong 9 và 10 | Không bài nào viết một trong hai tên |

Vài nhóm cho thấy một lý do có thể: bài chỉ ghi một tên, và tên đó ứng với nhiều loài. Bài báo LOTUS cũng nói một tên gốc có thể ứng với nhiều tên được chấp nhận.

Các dòng không có bài nào nêu tên thì không nên dùng để đặt câu hỏi. Xem [PAPER_SPECIES_CHECK.md](../PAPER_SPECIES_CHECK.md), mục 6.

## 4. Sau khi bạn duyệt

Mình sẽ ghi quyết định vào một file riêng có ngày và người duyệt, nối các dòng được duyệt với trạng thái `reviewed-accepted`, rồi build lại plan tầng 2. IRI của VHO và dữ liệu LOTUS không đổi.
