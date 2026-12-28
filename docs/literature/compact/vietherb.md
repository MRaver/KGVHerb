# vietherb — VIETHERB: A Database for Vietnamese Herbal Species

Nguyen-Vo và cs., J. Chem. Inf. Model. (online 2018), [10.1021/acs.jcim.8b00399](https://doi.org/10.1021/acs.jcim.8b00399).

> **Bài này mình CHƯA đọc được toàn văn.** Bài có thu phí và không có bản mở (tra OpenAlex và Europe PMC ngày 2026-12-28). Phần dưới chỉ dựa trên **abstract**. Bạn thử mạng trường hoặc thư viện UIT/VNU-HCM; nếu không được thì viết mail xin tác giả.

**Ba câu:** Cơ sở dữ liệu cây thuốc Việt Nam, gom từ ghi chép vốn rời rạc. Mỗi loài nối với chất chuyển hóa, bệnh/công dụng, hình thái và nơi phân bố. Tra bằng **tên khoa học**. Đây là gốc của file `VHO.owl` mình đang dùng.

## Số liệu trong abstract, đặt cạnh `VHO.owl`

| | VIETHERB (abstract) | `VHO.owl` của mình (đã đếm) |
|---|---|---|
| Loài | 2.881 | 2 class bậc loài; 287 chi; 410 họ |
| Chất chuyển hóa | 10.887 | 161 class dưới `metabolite` |
| Nơi phân bố | 458 | 136 class dưới `distribution` |
| Công dụng | 8.046 | 165 class dưới `effect` |
| Quan hệ loài – chất | 17.602 | 0 |
| Quan hệ loài – công dụng | 2.718 | 0 |
| Quan hệ loài – hình thái | 11.943 | 0 |
| Quan hệ loài – phân bố | 16.089 | 1 phát biểu `has_herb` |

⇒ Theo các con số này, file OWL chỉ là **khung phân loại**, không phải nội dung cơ sở dữ liệu. Trong bài phải nói rõ điều này để không bị hiểu là mình đã dùng dữ liệu VIETHERB.

## Khi đọc, tìm cho ra

- [ ] Dữ liệu lấy từ sách hoặc tài liệu nào? Từng quan hệ có gắn tài liệu gốc không? Đây là chỗ C1 của mình khác biệt.
- [ ] License của dữ liệu là gì? Có tải hàng loạt được không?
- [ ] Ontology trong bài có đúng là `VHO.owl` không? Bài có nói vì sao chỉ họ Euphorbiaceae được chia tới chi không?
- [ ] Abstract ghi 8.046 công dụng nhưng chỉ 2.718 quan hệ loài – công dụng. Hai số này đếm cái gì?
- [ ] Có tên tiếng Việt của loài không? Abstract chỉ nói tra theo tên khoa học.
- [ ] Bài đánh giá dữ liệu bằng cách nào, có đo sai sót không?

Trang [vietherb.com.vn](https://vietherb.com.vn/) còn mở được (2026-12-28). Trang chạy bằng JavaScript nên mình chưa xem nội dung; bạn mở thử *Euphorbia hirta* xem có ghi nguồn không.
