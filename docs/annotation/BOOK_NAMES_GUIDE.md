# Hướng dẫn ghi tên Việt từ sách (P2c-2) — v2.2 (2026-12-28)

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

**Dùng một cuốn cho cả bảng.** Đề xuất: Võ Văn Chi, bản 1999. Bản này chỉ có một tập nên tra được cả hai pool. `book_id` chỉ gồm chữ thường không dấu, số và dấu `-`, ví dụ `vvc1999`.

### Mượn sách ở đâu

Tra mục lục Hệ thống Thư viện ĐHQG-HCM (`opac.vnulib.edu.vn`) ngày 2026-12-28. Tình trạng có thể đổi, nên tra lại trước khi đi. Theo [chính sách chung](https://www.vnulib.edu.vn/index.php/chinh-sach-pv-chung), sinh viên ĐHQG-HCM dùng thẻ sinh viên để đọc tại chỗ ở mọi thư viện trong hệ thống. Sách loại "mượn về" được [mượn 21 ngày, tối đa 5 cuốn](https://www.vnulib.edu.vn/index.php/muon-lien-thu-vien), miễn phí nếu nhận tại nơi giữ sách.

| Sách | Ở đâu | Ký hiệu | Đọc hay mượn |
|---|---|---|---|
| **Võ Văn Chi, *Từ điển cây thuốc Việt Nam*, 1999 (một tập)** | Trường ĐH KHXH&NV, phòng đọc Linh Xuân và phòng đọc Sài Gòn | 615 T550Đ 1999 | Đọc tại chỗ, đang sẵn |
| Võ Văn Chi, bộ mới, 2012, tập 1 và 2 | Trường ĐH Khoa học Tự nhiên, cơ sở Nguyễn Văn Cừ | 581.63403 VO- C TK | Đọc tại chỗ |
| Như trên, riêng tập 2 | Trường ĐH KHXH&NV Linh Xuân; Thư viện Trung tâm, kho sách KTX | 615.103 T550Đ T.2-2012; 615.321 V8721C 2012 | KHXH&NV: đọc tại chỗ. Kho KTX: hỏi thư viện |
| Đỗ Tất Lợi, *Những cây thuốc và vị thuốc Việt Nam*, 2009 và 2005 | Trường ĐH Khoa học Tự nhiên, cơ sở Nguyễn Văn Cừ | 581.634 ĐO- L | Đọc tại chỗ |
| Phạm Hoàng Hộ, *Cây cỏ Việt Nam*, tập II và III, 2000 | Như trên | 581.9597 PH- H | Có bản mượn về |
| Phạm Hoàng Hộ, *Cây cỏ Việt Nam*, quyển I, 1999 | Như trên | 581.9597 PH- H TK | Đọc tại chỗ |

Không dùng các bản PDF quét đăng trên mạng mà không có phép của nhà xuất bản.

### Nếu buộc phải dùng hai cuốn

Trên cùng một dòng ghi như sau:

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

Quy tắc này chốt ngày 2026-12-28, khi bảng còn trống. Lý do: pool A khó đủ 48 loài ([QUOTA_CHECK_20261228.md](QUOTA_CHECK_20261228.md), phương án 1).

1. **Pool A:** ghi hết 150 dòng. Chỉ dừng sớm nếu đã có **48 dòng `in_book = y`**.
2. **Pool B:** ghi cho đến khi **cả hai pool cộng lại có 80 dòng `y`**. Pool A có 48 thì B cần 32; pool A chỉ có 30 thì B cần 50.
3. Hết pool B mà chưa đủ 80 thì cứ dừng và báo lại. Đó cũng là một kết quả cần ghi nhận.

- Nên ghi xong pool A trước, vì khi đó mới biết pool B cần bao nhiêu. Lệnh `check` cho biết con số này.
- Các dòng phía sau điểm dừng để trống. Pilot gồm các dòng `y` của pool A (tối đa 48), rồi các dòng `y` đầu tiên của pool B theo rank cho đủ 80, nên tái lập được.
- Tỷ lệ 60% Thầu dầu, 40% họ khác có thể giảm. Báo cáo tỷ lệ thật.

Ghi xong và `check` không còn lỗi thì **khóa dữ liệu** (hoặc nhắn mình làm):

```powershell
.\venv\Scripts\python.exe -B -m vietherb_enrichment.book_sheet freeze --snapshot book-names-YYYYMMDD
```

Lệnh ghi lại SHA-256 của hai file và danh sách loài pilot. Từ đó sửa file là phải khóa lại bằng mã mới. **Chỉ sau khi khóa** mới so với tên Việt trên Wikidata (lệnh `compare`), để việc ghi không bị ảnh hưởng.

## 5. Giới hạn cần ghi trong bài

- Chỉ có một người ghi, chưa có độ đồng thuận giữa nhiều người (IAA).
  - Thay vào đó, bạn tự ghi lại 20% số dòng, chọn ngẫu nhiên có seed, ít nhất 14 ngày sau và không xem bản cũ. Báo cáo là độ nhất quán của **cùng một người** (*intra-annotator*), không gọi là IAA.
  - Sau này có người thứ hai thì nhờ người đó ghi độc lập 20% số dòng. Bản gửi tạp chí nên có số này.
- Sách là nguồn thứ cấp, có năm xuất bản. Tên khoa học trong sách có thể đã cũ so với GBIF.

Mọi thay đổi hướng dẫn thì tăng số phiên bản và ghi ngày.

## Lịch sử phiên bản

- **v2.2 (2026-12-28):** đổi quy tắc dừng sang phương án 1 của QUOTA_CHECK: ghi hết pool A, rồi ghi pool B cho đủ 80 loài. Thêm chỗ mượn sách, đề xuất dùng một cuốn, và cách kiểm khi chỉ có một người ghi. Quy tắc ghi mù và cách ghi từng dòng không đổi. Lúc sửa, bảng v2 chưa có dòng nào được ghi.
- **v2.1 (2026-12-28):** quy tắc ghi và quy tắc chọn không đổi. Thêm cách ghi khi dùng hai cuốn sách, hai lưu ý cho Excel, lệnh `check` và `freeze`. Lúc sửa, bảng v2 chưa có dòng nào được ghi.
- **v2 (2026-12-20):** chuyển sang `book-names-sheet-v2.csv`. Pool B của v1 thiếu hẳn họ Cúc (Asteraceae) và họ Đậu (Fabaceae) vì code so tên họ y hệt. Pool A và cách ghi không đổi. Lúc chuyển, v1 chưa có dòng nào được ghi.
- **v1 (2026-12-14):** bản đầu.
