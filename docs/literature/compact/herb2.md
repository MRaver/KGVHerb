# herb2 — HERB 2.0: clinical and experimental evidence for traditional Chinese medicine

Gao và cs., Nucleic Acids Research (Database issue 2025), [10.1093/nar/gkae1037](https://doi.org/10.1093/nar/gkae1037) (đọc miễn phí).
Mình đọc: toàn văn, không có phần Supplementary.

**Ba câu:** Cơ sở dữ liệu y học cổ truyền Trung Quốc xếp chứng cứ thành bốn loại theo **tháp chứng cứ y học**: meta-analysis, thử nghiệm lâm sàng, thí nghiệm high-throughput, bài báo đã đọc tay. Mỗi quan hệ trong KG có trọng số 0–1 tính từ loại và số lượng chứng cứ. Bài cho mình mẫu để thiết kế evidence type, và một con số đáng nhớ về LLM lọc dữ liệu.

## Đọc theo bài

| Mục | Ý chính | Đọc kỹ? |
|---|---|---|
| Introduction | Chứng cứ lâm sàng cho thuốc cổ truyền nằm rải rác | Lướt |
| 2.1 Data updates (Table 1) | 5 thành phần: vị thuốc, hoạt chất, bài thuốc, đích gen, bệnh | Xem bảng |
| **2.2 Clinical evidence** | Tìm theo tên → 102.151 thử nghiệm và 54.855 meta-analysis, phần lớn dương tính giả. LLM lọc, rồi người đọc | **Kỹ** |
| 2.3–2.4, 3.3–3.4 | Biểu hiện gen, connectivity mapping | **Bỏ qua**, không liên quan |
| **2.5 Curated references** | Lưu cả **câu làm chứng** cho mỗi quan hệ; chia đích gen thành Grade A/B/C | **Kỹ** |
| **2.7 Knowledge graph** | Bốn luật tính trọng số quan hệ | **Kỹ** |
| **3.2** | LLM lọc đúng 51,3% | **Kỹ** |
| **3.5** | Bao nhiêu quan hệ có từ hai loại chứng cứ trở lên | Đọc |
| Discussion | Nhận xét về LLM trong lĩnh vực này | Đọc |

## Số liệu đáng nhớ

- 6.892 vị thuốc; 44.595 hoạt chất; 6.743 bài thuốc; 15.515 đích; 30.170 bệnh.
- Sau khi lọc còn 8.558 thử nghiệm và 8.032 meta-analysis. Chỉ **1.941 thử nghiệm (22,7%)** và **593 meta-analysis (7,4%)** có bài công bố kèm kết luận rõ.
- Ví dụ "ginseng": 44/115 thử nghiệm tìm theo tên không thật sự nghiên cứu nhân sâm.
- ChatGPT 3.5 và Gemini: accuracy chung **51,3%**. Trong các ca sai, 98,6% là dương tính giả. Vì vậy họ chỉ tin khi **cả hai** mô hình cùng nói "không liên quan", còn lại người đọc.
- Đích gen: Grade A 3,4%, B 2,4%, C 94,2%.
- 99,9% quan hệ (loại không có sẵn) chỉ có **một** loại chứng cứ.

## Trọng số quan hệ (§2.7)

| Loại | Trọng số |
|---|---|
| Có sẵn theo định nghĩa, ví dụ bài thuốc – vị thuốc | 1 |
| Có trong CSDL uy tín | 0,15–0,30 |
| Có chứng cứ lâm sàng hoặc thực nghiệm trong HERB | 0,10–0,15 |
| Suy ra bằng thống kê | 0,05–0,10 |

Ba dòng dưới cộng dồn. Bài **không nêu cách chọn** các con số này.

## Trả lời câu hỏi đọc (nháp)

**Có áp dụng được cho evidence type của tầng 2 không?** Được một phần.
- Nên học: tách *loại nguồn* khỏi *mức tin cậy*; giữ câu làm chứng cho từng quan hệ; tách quan hệ có nguồn khỏi quan hệ suy ra.
- Không nên chép: trọng số gộp thành một con số. Người đọc sẽ không còn thấy vì sao một quan hệ được 0,25. Tầng 2 của mình lưu từng `Evidence` riêng với `evidenceType` và `status`, minh bạch hơn.

## Dùng cho KGVHerb (ý của mình)

- **C1:** bảng đối chiếu nên có cột "provenance ở mức nào". HERB 2.0 có câu làm chứng cho phần bài báo; mình có locator cho mọi assertion.
- **C2:** ví dụ ginseng giống hệt rủi ro của mình: tìm thấy tên không có nghĩa là nguồn nói về đúng loài đó.
- **C2, quy trình:** con số 51,3% là lý do tốt để không giao việc gán nhãn cho LLM mà không có người kiểm. Nhớ ghi kèm: đó là GPT-3.5 và Gemini đời đầu.
- Mình chưa có loại chứng cứ lâm sàng, nên không so về mặt này.

## Khi đọc, tự kiểm

- [ ] §2.7: hai quan hệ cùng 0,25 có thể đến từ những tổ hợp chứng cứ nào? Điều này có gây hiểu lầm không?
- [ ] §3.2: accuracy 51,3% nhưng âm tính giả rất ít. Vì sao cách lọc "cả hai cùng nói không" vẫn dùng được?
- [ ] Table S4 (Supplementary) so với các CSDL khác. Có cột nào mình nên thêm vào bảng so sánh của mình không?
