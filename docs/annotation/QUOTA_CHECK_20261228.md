# Trong sách có đủ 48 loài Thầu dầu không?

Cập nhật: 2026-12-28. **Không còn áp dụng cho việc chọn loài.** Tối 2026-12-28 người dùng quyết chọn 80 loài từ các loài thấy ghi nhận ở Việt Nam, không chờ sách ([BOOK_NAMES_GUIDE.md](BOOK_NAMES_GUIDE.md) mục 4). Số đo ở mục 1 và mục 4 dưới đây vẫn đúng và là căn cứ của cách chọn mới; mục 2 giữ lại để biết các phương án đã xét.

## 1. Kết luận

- **Khó đủ.** Bảng có 150 loài họ Thầu dầu (pool A), nhưng chỉ **53 loài** thấy được ghi nhận ở Việt Nam. Muốn có 48 loài trong sách thì gần như loài nào có ở Việt Nam cũng phải có trong sách.
- **Pool B không lo:** 111 trong 150 loài có ở Việt Nam, cần 32 loài cộng thêm phần pool A thiếu.
- **Bạn bắt đầu ghi được ngay**, từ dòng A-1. Thứ tự các dòng không đổi, chỉ chỗ dừng ở pool B khác trước.

| | Pool A (Thầu dầu) | Pool B (họ khác) |
|---|---|---|
| Số dòng | 150 | 150 |
| Cần có trong sách | 48 | 32, hoặc hơn nếu pool A thiếu |
| Thấy ghi nhận ở Việt Nam | **53** | 111 |
| Không thấy | 91 | 30 |
| Chưa rõ, vì chưa chốt được loài | 6 | 9 |
| Đủ số ở dòng nào, nếu mọi loài có ở Việt Nam đều có trong sách | 137 | 43 |

Lý do: pool A xếp theo số bài báo trên toàn thế giới. Nhiều loài *Euphorbia* và *Croton* đứng đầu bảng mọc ở châu Âu, châu Phi, Trung Á hoặc Brazil.

## 2. Thiếu thì bù thế nào?

| | Cách làm | Được | Mất |
|---|---|---|---|
| **1 (đang dùng)** | Ghi hết 150 dòng pool A, lấy mọi loài có trong sách (tối đa 48). Sau đó ghi tiếp pool B cho đến khi **tổng cộng 80 loài** | Vẫn đủ 80 loài, thứ tự không đổi | Tỷ lệ 60% Thầu dầu giảm. Phải ghi thêm vài chục dòng ở pool B |
| 2 | Giữ nguyên quy tắc: hết pool A thì dừng, pool B dừng ở 32 | Không đổi gì | Pilot dưới 80 loài, có thể dưới nhiều |
| 3 | Nối dài pool A | Giữ được tỷ lệ 60/40 | Cả LOTUS chỉ có 470 loài Thầu dầu. Ngoài 150 dòng này, 41 loài có bản ghi GBIF ở Việt Nam, nhưng mỗi loài chỉ có 1–3 bài báo |

Quy tắc được chọn **trước khi** biết pool A ra bao nhiêu loài. Muốn đổi thì đổi trước khi ghi dòng đầu tiên: đổi sau khi đã thấy kết quả thì khó giải thích trong bài.

Lệnh `check` và `freeze` của `book_sheet` đã theo quy tắc này. Bản khóa ghi cả quy tắc lẫn số loài cần ở mỗi pool.

## 3. Đọc các con số này thế nào

- **"Không thấy" không có nghĩa là không có ở Việt Nam.** Nó chỉ nghĩa là ba loại nguồn ở mục 4 đều không ghi. *Euphorbia trigona* là một dòng như vậy.
- **"Không thấy" cũng không có nghĩa là không có trong sách.** Sách thuốc có thể có dược liệu nhập, ví dụ *Panax ginseng* (B-5) không thấy ở Việt Nam. Vì vậy mình không đề xuất bỏ qua các dòng này: vẫn tra và ghi `n` nếu sách không có.
- **"Có ở Việt Nam" chưa chắc có trong sách.** 53 là mức trần gần đúng, không phải dự đoán.
- Hai trong 6 loài "chưa rõ" của pool A là tên khác của loài đã có trong bảng (A-28 với A-37, A-83 với A-84), nên không thêm được loài nào. Xem [TAXON_REVIEW_20261228.md](TAXON_REVIEW_20261228.md).
- Một chỉ báo độc lập cho cùng hướng: Wikidata chỉ có tên Việt cho 27 loài pool A, và 24 loài trong đó thuộc nhóm "có ở Việt Nam". Mình chỉ đếm, không đọc tên.

## 4. Cách đo

Một loài được tính là "có ở Việt Nam" khi ít nhất một trong ba nguồn ghi nhận, kể cả cây trồng:

| Nguồn | Pool A | Pool B |
|---|---|---|
| Danh lục thực vật của Vườn Kew (WCVP), vùng Việt Nam | 29 | 84 |
| Danh lục khác trong GBIF (Catalogue of Life, danh mục loài ngoại lai của Việt Nam…) | 46 | 88 |
| Bản ghi mẫu vật hoặc quan sát ở Việt Nam trong GBIF | 49 | 95 |

- Từng dòng: `data/derived/vietnam-presence-20261228.tsv`. Mình đã mở bản ghi gốc của 15 dòng để kiểm; nhờ vậy phát hiện bản đầu bỏ sót nhóm danh lục thứ hai, và đã sửa (thêm 11 loài).
- Số của phương án 3 là cận dưới, vì dùng mã GBIF có sẵn trong LOTUS. Trên 150 dòng đã biết đáp án, cách này tìm được 47 trong 49 loài có bản ghi.

```powershell
$env:PYTHONPATH='src'
.\venv\Scripts\python.exe -B -m vietherb_enrichment.vietnam_presence analyze
.\venv\Scripts\python.exe -B tools\vietnam_checks_20261228\whole_pool_a.py analyze
```
