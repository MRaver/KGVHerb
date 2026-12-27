# Hướng dẫn ghi tên Việt từ sách (P2c-2) — v2.1 (2026-12-28)

**Mục đích:** tạo một bộ tên Việt cho các loài pilot mà chính mình kiểm chứng được, có nguồn và số trang. Bộ này dùng để:
1. đo xem tên Việt trên Wikidata (và ScienceDB) đúng bao nhiêu, thiếu bao nhiêu;
2. làm dữ liệu chuẩn cho bước nối tên Việt với taxon (entity linking).

**File cần điền:** `data/annotation/book-names-sheet-v2.csv` (**không điền vào bản v1**; Excel mở được, giữ nguyên dấu tiếng Việt). Sách khai báo trong `data/annotation/books.csv`.

## 1. Khai báo sách trước khi bắt đầu

Mỗi cuốn sách là một dòng trong `books.csv`:
- `book_id` là mã ngắn tự đặt, ví dụ `dtl2004`;
- `title`, `authors`, `edition`, `year`, `publisher` chép **đúng như trên cuốn bạn đang cầm**, kèm `isbn` nếu có.

Gợi ý sách, ưu tiên cuốn bạn có sẵn hoặc mượn được ở thư viện:
- Đỗ Tất Lợi, *Những cây thuốc và vị thuốc Việt Nam*;
- Võ Văn Chi, *Từ điển cây thuốc Việt Nam*;
- *Danh lục các loài thực vật Việt Nam* (Nguyễn Tiến Bân chủ biên). Đây là danh lục thực vật, cho biết tên Việt và việc loài có ở Việt Nam, nhưng không phải sách cây thuốc.

Một cuốn là đủ. `book_id` chỉ gồm chữ thường không dấu, số và dấu `-`.

Nếu dùng hai cuốn, trên cùng một dòng ghi như sau:

| `vietnamese_names` | `book_id` | `page` |
|---|---|---|
| `Thầu dầu [dtl2004]; Đu đủ tía [vvc2012]` | `dtl2004; vvc2012` | `123; 456` |

Mỗi tên kèm mã sách trong ngoặc vuông. Số trang xếp **cùng thứ tự** với mã sách.

## 2. Cách ghi từng dòng

Có 2 pool:
- **A**: họ Thầu dầu;
- **B**: các họ khác mà VHO có.

Mỗi pool đã được xếp hạng sẵn theo số tài liệu trong LOTUS. **Đi đúng thứ tự `rank`, không nhảy cóc.**

| Cột | Ghi gì |
|---|---|
| `in_book` | `y` nếu sách có loài này; `n` nếu không có; `?` nếu không chắc, ví dụ sách dùng một tên khoa học khác mà bạn nghi là synonym |
| `vietnamese_names` | **Mọi** tên Việt sách ghi cho loài đó, chép nguyên văn có dấu, phân tách bằng `;`. Ví dụ: `Thầu dầu; Đu đủ tía` |
| `book_id` | Mã sách trong `books.csv` |
| `page` | Số trang có mục của loài, ví dụ `123` hoặc `123-124` |
| `annotator_note` | Ví dụ: "sách ghi tên khoa học *Euphorbia pilulifera*", "tên này sách ghi cho cả loài khác", "chỉ thấy trong bảng tra" |

Quy tắc:
- **Ghi mù:** trong lúc ghi, **không tra Wikidata, Wikipedia hay Google** để tìm tên Việt. Chỉ ghi những gì sách in. Nếu xem tên trên mạng trước, bộ dữ liệu sẽ không còn dùng để đánh giá được.
- Tra theo **tên khoa học**: dùng bảng tra tên Latin cuối sách. Thấy sách dùng tên khoa học khác thì ghi vào `annotator_note`.
- **Chỉ ghi tên và số trang.** Không chép đoạn mô tả hay công dụng (bản quyền của sách, và công dụng không thuộc phạm vi pilot).
- Không sửa các cột từ `pool` đến `lotus_structures`. Đó là dữ liệu sinh tự động.

**Nếu dùng Excel, làm hai việc này trước khi gõ:**
1. Chọn cả cột `page`, đổi định dạng sang **Text**. Nếu không, Excel tự đổi `12-13` thành ngày tháng.
2. Khi lưu, chọn **CSV UTF-8 (Comma delimited)**. File có dấu `;` thay cho dấu phẩy vẫn đọc được.

## 3. Kiểm tra trong lúc ghi

Chạy lệnh này bất cứ lúc nào, ví dụ sau mỗi buổi ghi. Lệnh chỉ đọc, không sửa file. Mở PowerShell tại `D:\KGVHerb`:

```powershell
$env:PYTHONPATH='src'
.\venv\Scripts\python.exe -B -m vietherb_enrichment.book_sheet check
```

Lệnh báo:
- **Lỗi** phải sửa: nhảy cóc rank, thiếu sách hoặc số trang, số trang bị Excel đổi thành ngày, cột sinh tự động bị sửa…
- **Cảnh báo** nên xem lại: tên có dấu phẩy, hai tên chỉ khác chỗ đặt dấu…
- Tiến độ từng pool và **dòng cần ghi tiếp**.

## 4. Khi nào dừng

- Pool A: dừng khi đã có **48 dòng `in_book = y`**.
- Pool B: dừng khi đã có **32 dòng `in_book = y`**.
- Tổng pilot khoảng 80 loài (khoảng 60% Thầu dầu, 40% họ khác), đúng phạm vi đã chốt.
- Hết pool mà chưa đủ số thì cứ dừng và báo lại. Đó cũng là một kết quả cần ghi nhận.
- Các dòng phía sau điểm dừng để trống. Quy tắc chọn pilot là "k dòng `y` đầu tiên theo rank", nên tái lập được.

Ghi xong và `check` không còn lỗi thì **khóa dữ liệu** (hoặc nhắn mình làm):

```powershell
.\venv\Scripts\python.exe -B -m vietherb_enrichment.book_sheet freeze --snapshot book-names-YYYYMMDD
```

Lệnh ghi lại SHA-256 của hai file và danh sách loài pilot. Từ đó sửa file là phải khóa lại bằng mã mới. **Chỉ sau khi khóa** mới so với tên Việt trên Wikidata (lệnh `compare`), để việc ghi không bị ảnh hưởng.

## 5. Giới hạn cần ghi trong bài

- Chỉ có một người ghi, chưa có độ đồng thuận giữa nhiều người (IAA).
  - Nếu được, nhờ một bạn thứ hai ghi độc lập khoảng 20% số dòng, chọn ngẫu nhiên có seed. Khi đó có thể tính độ đồng thuận.
- Sách là nguồn thứ cấp, có năm xuất bản. Tên khoa học trong sách có thể đã cũ so với GBIF.

Mọi thay đổi hướng dẫn thì tăng số phiên bản và ghi ngày.

## Lịch sử phiên bản

- **v2.1 (2026-12-28):** quy tắc ghi và quy tắc chọn không đổi. Thêm cách ghi khi dùng hai cuốn sách, hai lưu ý cho Excel, lệnh `check` và `freeze`. Lúc sửa, bảng v2 chưa có dòng nào được ghi.
- **v2 (2026-12-20):** chuyển sang `book-names-sheet-v2.csv`. Pool B của v1 thiếu hẳn họ Cúc (Asteraceae) và họ Đậu (Fabaceae) vì code so tên họ y hệt. Pool A và cách ghi không đổi. Lúc chuyển, v1 chưa có dòng nào được ghi.
- **v1 (2026-12-14):** bản đầu.
