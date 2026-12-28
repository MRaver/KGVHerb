# Dữ liệu về công dụng cây thuốc: có nguồn dùng được

Cập nhật: 2026-12-28. **Phần phụ, chỉ làm khi phần chính đã xong** (quyết tạm, người dùng có thể đổi). Chưa có gì được đưa vào Neo4j hay vào benchmark.

## 1. Kết luận

1. **Có một nguồn dùng được:** bảng công dụng dân gian của Dr. Duke (Bộ Nông nghiệp Mỹ). Bảng có 82.873 dòng, giấy phép CC0, nên được dùng và phát hành lại.
2. **Phủ khá tốt:** 204 trong 300 loài của bảng ghi sách, 5.583 cặp cây–công dụng. 1.383 cặp có từ hai tài liệu trở lên.
3. **Nó nói "tài liệu X ghi rằng cây được dùng cho Y".** Nó không nói cây có tác dụng, cũng không nói cây an toàn.
4. **Gần như không có dữ liệu về Việt Nam:** 8 dòng ghi "Vietnam", 12 dòng ghi "Indochina". Nhiều nhất là Trung Quốc, 1.855 dòng.
5. **Mở ra loại câu hỏi cần cả hai nguồn**, là loại hiện benchmark chưa có. Đã đo: chỉ dùng một nguồn thì được khoảng nửa số điểm (mục 4).

## 2. Một dòng dữ liệu trông thế nào

| Cây | Công dụng | Vùng (như bảng ghi) | Tài liệu |
|---|---|---|---|
| *Euphorbia hirta* | Anodyne (giảm đau) | India (Santal) | Economic Botany 24, trang 253 |
| *Euphorbia hirta* | Asthma (hen) | Samoa | Economic Botany 28, trang 13 |
| *Euphorbia tirucalli* | Asthma (hen) | India | The Wealth of India, tập 3 |

**Câu hỏi cần cả hai nguồn:** "Trong 80 loài đầu bảng, cây nào có geraniin và được ghi nhận dùng cho hen?"
- LOTUS cho biết geraniin có ở 10 cây.
- Bảng Duke ghi 12 cây được dùng cho hen.
- Đáp án là phần chung: *Euphorbia hirta* và *Euphorbia tirucalli*.

Đáp án này **không** có nghĩa là geraniin chữa hen. Hệ thống phải nói rõ điều đó, và câu "geraniin có chữa hen không?" thuộc nhóm phải từ chối.

## 3. Có tin được không?

**Tài liệu gốc.** 88% số dòng dùng được có tài liệu tra ra tên đầy đủ. 12% còn lại chỉ có mã viết tắt mà bảng không giải thích.

**Đối chiếu với sách gốc.** Mình lấy ngẫu nhiên 30 dòng dẫn cuốn *Trees and Shrubs of Mexico* (Standley, 1920–1926, đã hết bản quyền) rồi mở sách ra đọc:

| Sách có ghi công dụng đó không? | Số dòng |
|---|---|
| Có, ngay trong mục của loài | 24 |
| Có, nhưng qua một chỗ dẫn chéo trong sách | 3 |
| Có, nhưng sách viết lỏng hơn | 3 |

Phần này do Claude đọc, **chưa có người kiểm lại**. Trích dẫn từng dòng nằm ở `tools/duke_checks_20261228/standley_reading.tsv`.

**Cột vùng không dùng làm nơi sử dụng được.**
- Trong 196 dòng ghi "Mexico" mà câu trong sách có nêu địa danh, 80 dòng chỉ nêu nơi khác. Ví dụ sách viết "used in Brazil" cho *Jatropha multifida*, bảng ghi "Mexico".
- Mình đọc 12 trong 80 dòng đó: khoảng 10 dòng đúng là nơi khác. Phép đếm tự động vì vậy hơi cao.
- Với một tài liệu khác (mã *Steinmetz*), 4.664 trong 6.559 dòng ghi "Turkey", kể cả cho cây Ấn Độ.
- Vì vậy cột này chỉ được giữ nguyên văn, không hiển thị là "nơi sử dụng".

**Tên cây.** Chỉ dùng dòng khớp tên trong bảng ghi sách, hoặc khớp một tên đồng nghĩa chỉ thuộc một loài. 941 dòng khác bị để riêng vì tên thuộc nhiều loài hoặc chưa rõ.

## 4. Dùng được cho việc gì?

| Câu hỏi | Đơn vị đếm | 300 loài | 80 loài đầu |
|---|---|---|---|
| Cây T được ghi nhận dùng cho việc gì? | cây có 2–20 công dụng | 88 | 23 |
| Cây nào được ghi nhận dùng cho Y? | công dụng có 2–10 cây | 374 | 265 |
| Tài liệu nào ghi cây T dùng cho Y? | cặp cây–công dụng | 5.583 | 1.795 |
| **Cây nào có chất C và được ghi nhận dùng cho Y?** | cặp chất–công dụng có đáp án 2–5 cây | **73.546** | **19.154** |
| Trong đó, câu ổn định | xem [BENCHMARK_DESIGN.md](BENCHMARK_DESIGN.md), mục 2 | 23.006 | 5.479 |

**Câu "chất + công dụng" có thật sự cần cả hai nguồn không?** Có. Đây là điểm F1 trên các câu ổn định nếu chỉ biết một nửa:

| Cách trả lời | 300 loài | 80 loài đầu |
|---|---|---|
| Kể mọi cây có chất C, không cần biết công dụng | 0,36 | 0,46 |
| Kể mọi cây được dùng cho Y, không cần biết chất | 0,30 | 0,43 |
| Trong các cây được dùng cho Y, kể vài cây được nghiên cứu nhiều nhất | 0,38 | 0,51 |
| Đoán bừa vài cây được nghiên cứu nhiều nhất | 0,07 | 0,08 |

Dùng đúng cả hai nguồn thì được 1,0. Loại câu này vì vậy phân biệt các hệ thống tốt hơn nhiều loại câu chỉ hỏi về chất.

**Nối với VHO.** VHO có một nhánh `effect` gồm 165 class (ví dụ *antiasthmatic*) mà tới nay chưa dùng tới.
- Mình soạn nháp bảng nối 130 công dụng của Duke với nhánh này: `data/annotation/duke-use-vho-effect-draft.tsv`.
- Bảng nháp chạm tới 70 class. 992 cặp cây–công dụng (18%) nối được theo nghĩa giống nhau, như *Anodyne* với *analgesic*. 1.113 cặp (20%) chỉ nối được theo nghĩa "dùng để chống lại", như *Asthma* với *antiasthmatic*.
- 3.478 cặp (62%) không có class tương ứng.

## 5. Nếu đưa vào KG thì ghi thế nào?

Thêm một loại assertion riêng, tách khỏi "có chất":

```text
(Taxon) ← RECORDED_USE → (Use)
Evidence: nguồn = Duke 2016, dẫn = "Economic Botany 24: 253", vùng ghi nguyên văn = "India (Santal)"
loại chứng cứ = ghi nhận dân tộc học; không bao giờ là "lâm sàng"
```

Câu trả lời của hệ thống luôn theo mẫu: "Theo [tài liệu], cây này **được ghi nhận dùng** cho … Đây không phải bằng chứng về hiệu quả hay độ an toàn."

Phần này nếu làm sẽ là một tùy chọn bật thêm. Plan tầng 2 đang nằm trong database không đổi.

## 6. Khi làm thì quyết theo đề xuất này

| # | Câu hỏi | Mình đề xuất |
|---|---|---|
| 1 | Có đưa công dụng vào KG và benchmark không? | Có. Không có công dụng thì hệ thống hỏi đáp về cây thuốc chỉ trả lời được về hóa học |
| 2 | Ai duyệt bảng nối 130 công dụng với VHO? | Bạn duyệt; dòng nào còn ngờ thì bỏ, trừ khi nhờ được một người học Dược xem |
| 3 | Có ghi thêm công dụng từ sách tiếng Việt không? | Chưa. Bảng ghi sách đã có số trang, nên sau này quay lại đúng trang được. Nếu muốn thì thử 5 loài để biết tốn bao lâu |
| 4 | Có dùng tiếng Việt cho tên công dụng không? | Cần bảng dịch 130 mục, duyệt cùng lúc với câu 2 |

## 7. Giới hạn

- Bảng gốc là bản tổng hợp cũ: mọi tài liệu tra ra được đều in trước năm 1990, nhiều nhất là thập niên 1970. Bản phát hành là năm 2016.
- Tên công dụng là tiếng Anh, có chỗ rất chung ("Medicine") hoặc không phải bệnh ("Poison").
- Pool A (họ Thầu dầu) mỏng hơn hẳn: 64 trong 150 loài có dữ liệu, so với 140 trong 150 loài của pool B.
- "Không có dòng nào" không có nghĩa là cây không được dùng.
- Mình chưa tìm thấy bộ dữ liệu mở nào về công dụng cây thuốc **Việt Nam**. Đây là kết quả của vài lượt tìm trên web, chưa phải khảo sát đầy đủ.

## 8. Tái lập

```powershell
$env:PYTHONPATH='src'
.\venv\Scripts\python.exe -B -m vietherb_enrichment.duke_uses analyze
.\venv\Scripts\python.exe -B tools\duke_checks_20261228\question_counts.py
.\venv\Scripts\python.exe -B tools\duke_checks_20261228\vho_effect_coverage.py
.\venv\Scripts\python.exe -B tools\duke_checks_20261228\standley_check.py place
```

- Nguồn: Dr. Duke's Phytochemical and Ethnobotanical Databases, [10.15482/USDA.ADC/1239279](https://doi.org/10.15482/USDA.ADC/1239279). File và SHA-256 ghi trong `data/manifests/duke-ethnobotany-2016.json`; file gốc nằm ở `data/raw/` và không commit.
- Từng dòng đã khớp: `data/derived/duke-uses-20261228.tsv`. Số tổng: `data/profiles/duke-uses-20261228.json`.
