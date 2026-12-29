# Hướng dẫn ghi tên Việt từ sách (P2c-2) — v3.1 (2026-12-29)

**Mục đích:** tạo một bộ tên Việt cho các loài pilot mà chính mình kiểm chứng được, có nguồn và số trang. Bộ này dùng để:
1. đo xem tên Việt trên Wikidata (và ScienceDB) đúng bao nhiêu, thiếu bao nhiêu;
2. làm dữ liệu chuẩn cho bước nối tên Việt với taxon (entity linking).

**Cần ghi gì:** 80 loài đã chọn sẵn, không hơn. Loài nào không có trong sách vẫn ở lại trong bộ 80 loài, chỉ ghi là "không có".

**Mở trang ghi:** bấm đúp file `ghi-ten-cay.bat` ở thư mục `D:\KGVHerb`. Trang chạy ngay trên máy, không cần mạng, và lưu sau mỗi ô. Đóng cửa sổ đen thì trang ngừng lưu. Dữ liệu nằm ở `data/annotation/book-names-sheet-v3.csv` và `books.csv`; đừng mở hai file này bằng Excel trong lúc trang đang chạy.

## 1. Khai báo sách trước khi bắt đầu

Mỗi cuốn sách là một dòng trong `books.csv`:
- `book_id` là mã ngắn tự đặt, ví dụ `dtl2004`;
- `title`, `authors`, `edition`, `year`, `publisher` chép **đúng như trên cuốn bạn đang cầm**, kèm `isbn` nếu có.

Gợi ý sách, ưu tiên cuốn bạn có sẵn hoặc mượn được ở thư viện:
- Đỗ Tất Lợi, *Những cây thuốc và vị thuốc Việt Nam*;
- Võ Văn Chi, *Từ điển cây thuốc Việt Nam*;
- *Danh lục các loài thực vật Việt Nam* (Nguyễn Tiến Bân chủ biên). Đây là danh lục thực vật, cho biết tên Việt và việc loài có ở Việt Nam, nhưng không phải sách cây thuốc.

**Dùng một cuốn cho cả bảng.** Đề xuất: Võ Văn Chi, bản 1999. Bản này chỉ có một tập nên tra được mọi loài. `book_id` chỉ gồm chữ thường không dấu, số và dấu `-`, ví dụ `vvc1999`.

### Mượn sách ở đâu

Tra mục lục Hệ thống Thư viện ĐHQG-HCM (`opac.vnulib.edu.vn`) ngày 2026-12-29. Tình trạng có thể đổi, nên tra lại trước khi đi. Theo [chính sách chung](https://www.vnulib.edu.vn/index.php/chinh-sach-pv-chung), sinh viên ĐHQG-HCM dùng thẻ sinh viên để đọc tại chỗ ở mọi thư viện trong hệ thống. Sách loại "mượn về" được [mượn 21 ngày, tối đa 5 cuốn](https://www.vnulib.edu.vn/index.php/muon-lien-thu-vien), miễn phí nếu nhận tại nơi giữ sách.

| Sách | Ở đâu | Ký hiệu | Đọc hay mượn |
|---|---|---|---|
| **Võ Văn Chi, *Từ điển cây thuốc Việt Nam*, 1999 (một tập)** | Trường ĐH KHXH&NV, phòng đọc Linh Xuân và phòng đọc Sài Gòn (mỗi nơi một cuốn) | 615 T550Đ 1999 | Đọc tại chỗ, đang sẵn |
| Võ Văn Chi, bộ mới, 2012, tập 1 và 2 | Trường ĐH Khoa học Tự nhiên, cơ sở Nguyễn Văn Cừ | 581.63403 VO- C TK | Đọc tại chỗ |
| Như trên, riêng tập 2 | Trường ĐH KHXH&NV Linh Xuân; Thư viện Trung tâm, kho sách KTX | 615.103 T550Đ T.2-2012; 615.321 V8721C 2012 | KHXH&NV: đọc tại chỗ. Kho KTX: ghi "TL hệ thống", có vẻ là loại mượn về được, hỏi lại thư viện. Tập 1 của bộ này không thấy cuốn nào ngoài loại đọc tại chỗ |
| **Đỗ Tất Lợi, *Những cây thuốc và vị thuốc Việt Nam*, 1981** | Trường ĐH KHXH&NV Linh Xuân, phòng mượn | 615.88 NH556C 1981 | **Mượn về 30 ngày**, đang sẵn |
| Đỗ Tất Lợi, *Những cây thuốc và vị thuốc Việt Nam*, 2009 và 2005 | Trường ĐH Khoa học Tự nhiên, cơ sở Nguyễn Văn Cừ | 581.634 ĐO- L | Đọc tại chỗ |
| Phạm Hoàng Hộ, *Cây cỏ Việt Nam*, tập II và III, 2000 | Như trên | 581.9597 PH- H | Có bản mượn về |
| Phạm Hoàng Hộ, *Cây cỏ Việt Nam*, quyển I, 1999 | Như trên | 581.9597 PH- H TK | Đọc tại chỗ |

**Giờ mở cửa** theo [trang của hệ thống thư viện](https://www.vnulib.edu.vn/index.php/cac-tv-he-thong-tv-qg), xem ngày 2026-12-29. Chủ nhật và ngày lễ nghỉ, trừ chi nhánh KTX chỉ nghỉ ngày lễ.

| Nơi | Thứ Hai – thứ Sáu | Thứ Bảy |
|---|---|---|
| KHXH&NV Linh Xuân (phòng đọc và phòng mượn) | 8:00–20:00 | 8:00–17:00 |
| KHXH&NV Sài Gòn, 10–12 Đinh Tiên Hoàng (phòng đọc) | 8:00–20:00 | 8:00–17:00 |
| Khoa học Tự nhiên, 227 Nguyễn Văn Cừ, tòa I | tầng 9: 7:30–17:00; tầng 10: 7:30–18:00 | tầng 9: 7:30–17:00 |
| Thư viện Trung tâm, chi nhánh KTX B, tòa C1–C2 | 14:00–21:00 | 8:00–16:00 (cả Chủ nhật) |

Không dùng các bản PDF quét đăng trên mạng mà không có phép của nhà xuất bản.

### Nếu buộc phải dùng hai cuốn

Trang ghi chỉ giúp được khi dùng một cuốn. Dòng cần hai cuốn thì đóng trang rồi sửa thẳng trong file CSV:

| `vietnamese_names` | `book_id` | `page` |
|---|---|---|
| `Thầu dầu [dtl2004]; Đu đủ tía [vvc2012]` | `dtl2004; vvc2012` | `123; 456` |

Mỗi tên kèm mã sách trong ngoặc vuông. Số trang xếp **cùng thứ tự** với mã sách.

## 2. Cách ghi

Các loài xếp theo thứ tự chữ cái của tên khoa học, giống bảng tra tên Latin ở cuối sách. Đi hai lượt cho nhanh:

1. **Lượt 1, chỉ dùng bảng tra tên Latin.** Loài có trong bảng tra thì gõ số trang. Không thấy tên chính thì thử các tên khác hiện dưới tên loài, vì sách cũ hay dùng tên cũ. Không thấy tên nào thì bấm **Không**.
2. **Lượt 2, bấm "Xếp theo trang" rồi lật sách từ đầu.** Ở mỗi trang, chép **mọi** tên Việt sách ghi cho loài đó, nguyên văn có dấu, cách nhau bằng `;`. Ví dụ: `Thầu dầu; Đu đủ tía`.

| Ô | Ghi gì |
|---|---|
| Có / Không / ? | **Có** nếu sách có loài này; **Không** nếu không có; **?** nếu không chắc |
| trang | Số trang có mục của loài, ví dụ `123` hoặc `123-124` |
| ghi chú | Ví dụ: "sách ghi tên khoa học *Euphorbia pilulifera*", "tên này sách ghi cho cả loài khác", "chỉ thấy trong bảng tra" |

Quy tắc:
- **Ghi mù:** trong lúc ghi, **không tra Wikidata, Wikipedia hay Google** để tìm tên Việt. Chỉ ghi những gì sách in. Nếu xem tên trên mạng trước, bộ dữ liệu sẽ không còn dùng để đánh giá được.
- **Chỉ ghi tên và số trang.** Không chép đoạn mô tả hay công dụng (bản quyền của sách, và công dụng không thuộc phạm vi pilot).
- Ghi dở thì lần sau mở lại trang, bấm "Chỉ hiện dòng chưa xong".

## 3. Kiểm tra trong lúc ghi

Trang ghi đã báo lỗi ngay dưới từng dòng. Muốn kiểm cả bảng thì chạy lệnh dưới đây. Lệnh chỉ đọc, không sửa file. Mở PowerShell tại `D:\KGVHerb`:

```powershell
$env:PYTHONPATH='src'
.\venv\Scripts\python.exe -B -m vietherb_enrichment.book_sheet check
```

Lệnh báo:
- **Lỗi** phải sửa: thiếu sách hoặc số trang, số trang bị Excel đổi thành ngày, cột sinh tự động bị sửa…
- **Cảnh báo** nên xem lại: tên có dấu phẩy, hai tên chỉ khác chỗ đặt dấu…
- Tiến độ và **loài cần ghi tiếp**.

## 4. 80 loài được chọn thế nào

Chọn ngày 2026-12-28, khi chưa ghi dòng nào từ sách: 48 loài họ Thầu dầu và 32 loài họ khác, lấy theo thứ hạng sẵn có trong danh sách 300 loài (`book-names-sheet-v2.csv`), bỏ các loài không thấy ghi nhận ở Việt Nam. Lệnh: `python -m vietherb_enrichment.vietnam_presence select`.

- Trước đó, 80 loài là các loài đầu danh sách **có trong sách**. Đổi vì chưa chắc mượn được sách, và để không phải tra hơn 150 dòng.
- **Cái giá:** "có ở Việt Nam" không có nghĩa là "cây thuốc". Cột Có/Không của bảng này là thứ duy nhất cho biết loài nào có trong sách cây thuốc. Vì vậy báo cáo phải nói rõ số loài có trong sách, và nên kèm kết quả riêng của các loài đó.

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

- **v3.1 (2026-12-29):** thêm giờ mở cửa và cuốn Đỗ Tất Lợi 1981 mượn về được. Quy tắc ghi không đổi; bảng v3 chưa có dòng nào được ghi.
- **v3 (2026-12-28):** 80 loài chọn trước, không phụ thuộc sách (người dùng quyết). Bảng mới `book-names-sheet-v3.csv`, trang ghi trên trình duyệt, cách ghi hai lượt. Quy tắc ghi mù không đổi. Lúc đổi, bảng v2 chưa có dòng nào được ghi.
- **v2.2 (2026-12-28):** đổi quy tắc dừng sang phương án 1 của QUOTA_CHECK: ghi hết pool A, rồi ghi pool B cho đủ 80 loài. Thêm chỗ mượn sách, đề xuất dùng một cuốn, và cách kiểm khi chỉ có một người ghi. Quy tắc ghi mù và cách ghi từng dòng không đổi. Lúc sửa, bảng v2 chưa có dòng nào được ghi.
- **v2.1 (2026-12-28):** quy tắc ghi và quy tắc chọn không đổi. Thêm cách ghi khi dùng hai cuốn sách, hai lưu ý cho Excel, lệnh `check` và `freeze`. Lúc sửa, bảng v2 chưa có dòng nào được ghi.
- **v2 (2026-12-20):** chuyển sang `book-names-sheet-v2.csv`. Pool B của v1 thiếu hẳn họ Cúc (Asteraceae) và họ Đậu (Fabaceae) vì code so tên họ y hệt. Pool A và cách ghi không đổi. Lúc chuyển, v1 chưa có dòng nào được ghi.
- **v1 (2026-12-14):** bản đầu.
