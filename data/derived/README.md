# data/derived

Các bảng sinh ra **một cách tất định** từ snapshot đã có manifest. Không sửa tay. Muốn tạo lại thì chạy đúng lệnh ghi cho từng file bên dưới.

## wikidata-vi-names-20261214.tsv

- Lệnh tạo: `python -m vietherb_enrichment.wikidata_names analyze --snapshot wikidata-vi-names-20261214`
- Nguồn:
  - Wikidata snapshot `data/manifests/wikidata-vi-names-20261214.json` (CC0 1.0);
  - danh sách organism lấy từ LOTUS frozen 260413, DOI 10.5281/zenodo.19360665, **CC BY 4.0**. Khi dùng lại phải ghi nguồn LOTUS.
- Nội dung: các giá trị có nhãn tiếng Việt **không phải** bản chép tên Latin. Gồm nhãn `vi`, alias `vi`, P1843@vi và tiêu đề bài vi.wikipedia.
- Cột `category`:
  - `rankPrefixed`: tên của bậc cao hơn, ví dụ "chi …";
  - `asciiReview`: toàn ASCII, cần review;
  - `vietnameseCandidate`.
- **Đây là phân loại heuristic, chưa ai review.** Chưa được dùng làm alias đã xác nhận trong KG.
- Số liệu tổng hợp ở `data/profiles/wikidata-vi-names-20261214.json`.

## gbif-pilot-20261214.tsv

- Lệnh tạo: `python -m vietherb_enrichment.gbif_taxa analyze --snapshot gbif-pilot-20261214`
- Nguồn:
  - GBIF Backbone Taxonomy, bản 2023-08-28, DOI 10.15468/39omei, **CC BY 4.0**; snapshot các response ở `data/manifests/gbif-pilot-20261214.json`;
  - danh sách loài lấy từ `data/annotation/book-names-sheet-v1.csv` (lấy từ LOTUS frozen 260413, CC BY 4.0).
- Mỗi dòng ứng với một loài của bảng ghi sách, gồm:
  - mã GBIF mà LOTUS ghi và trạng thái của mã đó;
  - kết quả khớp tên;
  - kết quả phân giải (`resolution`);
  - tên loài, chi, họ accepted trong backbone (`gbif_species`, `gbif_genus`, `gbif_family`);
  - mapping VHO đề xuất (`vho_iri`, `vho_match_rank`, `vho_method`) và các mức bị từ chối (`vho_refused`).
- **Mapping VHO chỉ là `heuristic-candidate`, chưa ai review.** Quy tắc nằm ở `gbif_taxa.map_to_vho` và được chép vào trường `vhoMappingPolicy` của profile. IRI của VHO không bị sửa.
- Cột `gbif_species` và `vho_refused` có từ 2026-12-20.
- Số liệu tổng hợp ở `data/profiles/gbif-pilot-20261214.json`.
- Đây là bảng của bản ghi sách **v1**. Lệnh trên cần thêm `--sheet data/annotation/book-names-sheet-v1.csv`, vì mặc định nay là v2.

## gbif-pilot-20261220.tsv

- Bảng đang dùng, cho `data/annotation/book-names-sheet-v2.csv`. Cột, nguồn và giấy phép như bảng trên.
- Lệnh tạo: `python -m vietherb_enrichment.gbif_taxa analyze --snapshot gbif-pilot-20261220`
- Manifest `data/manifests/gbif-pilot-20261220.json` ghi `reusedFrom` cho các response chép từ snapshot 20261214.

## gbif-vho-genera-20261228.tsv

- Lệnh tạo: `python -m vietherb_enrichment.vho_genera analyze --snapshot gbif-vho-genera-20261228`
- Nguồn:
  - GBIF Backbone Taxonomy, bản 2023-08-28, **CC BY 4.0**; snapshot ở `data/manifests/gbif-vho-genera-20261228.json`. DOI ghi trong bản ghi lúc lấy là 10.48580/d477p (trước 2026-12-25 là 10.15468/39omei);
  - tên chi lấy từ `src/VHO.owl`;
  - LOTUS frozen 260413, CC BY 4.0.
- Mỗi dòng là một chi của VHO: trạng thái tên trong GBIF (`status`), chi được chấp nhận, class VHO trùng tên với chi đó, và số organism LOTUS theo tên VHO hoặc theo tên được chấp nhận.
- Nghĩa của từng `status` được chép vào trường `policy` của `data/profiles/gbif-vho-genera-20261228.json`.
- **Chỉ là báo cáo.** Không dùng để map loài vào VHO: chi đồng nghĩa thường chỉ là một phần của chi được chấp nhận.

## benchmark-text-probe-20261228.tsv

- Lệnh tạo: `python -m vietherb_benchmark.feasibility match --id benchmark-text-probe-20261228`
- Nguồn: LOTUS frozen 260413 (CC BY 4.0); tiêu đề và tóm tắt lấy từ OpenAlex và Europe PMC. Bảng chỉ chứa DOI và kết quả khớp, **không chứa tóm tắt**.
- Mỗi dòng là một bản ghi (chất, loài, bài báo) trong mẫu ngẫu nhiên 300 bản ghi. Các cột cuối cho biết văn bản có nêu loài, nêu chất, hay chỉ nêu một loài khác cùng chi mà LOTUS cũng liệt kê.
- **Khớp chuỗi tự động, chưa ai đọc duyệt.** Không phải nhãn vàng. Cách đọc kết quả ở [BENCHMARK_DESIGN](../../docs/BENCHMARK_DESIGN.md), mục 3.

## pilot-papers-20261228.tsv

- Lệnh tạo: `python -m vietherb_benchmark.paper_species analyze --id pilot-papers-20261228`
- Nguồn: LOTUS frozen 260413 (CC BY 4.0); tiêu đề và tóm tắt từ OpenAlex (`data/manifests/pilot-papers-20261228.json`); tên đồng nghĩa từ GBIF và NCBI. **Không chứa tóm tắt**; tiêu đề chỉ có ở các dòng `other`.
- Mỗi dòng là một cặp (loài, bài báo) mà LOTUS dẫn cho 300 loài của bảng v2. Cột `records` là số chất của cặp đó.
- Cột `kind`:
  - `own`: văn bản nêu đúng loài, một tên đồng nghĩa, hoặc một cách viết gần giống;
  - `other`: chỉ nêu loài khác cùng chi;
  - `none`: không nêu loài nào của chi;
  - `noText`: không lấy được tiêu đề.
- **Phân loại tự động, chưa ai đọc duyệt.** `other` nghĩa là "cần đọc lại", không phải "sai". Cách đọc ở [PAPER_SPECIES_CHECK](../../docs/PAPER_SPECIES_CHECK.md).

## text-pairs-20261228.tsv và text-pairs-v2-20261228.tsv

- Lệnh tạo: `python -m vietherb_benchmark.text_pairs counts --id text-pairs-v2-20261228`. Bản đầu tạo bằng cùng lệnh, trước khi sửa phép khớp tên chất ([BENCHMARK_DESIGN](../../docs/BENCHMARK_DESIGN.md), mục 5); code hiện tại chỉ tạo lại được bản v2.
- Nguồn: LOTUS frozen 260413 (CC BY 4.0); tiêu đề và tóm tắt từ OpenAlex và Europe PMC (`data/manifests/pilot-papers-20261228.json`, `pilot-papers-europepmc-20261228.json`); tên đồng nghĩa từ GBIF. **Không chứa tóm tắt.**
- Mỗi dòng là một cặp chất–cây mà ít nhất một tiêu đề hoặc tóm tắt nêu cả hai tên. `compound` là phần khung của InChIKey (gộp các dạng lập thể), `compound_name` là tên thấy trong văn bản, `dois` là các bài nêu cả hai.
- Cột `kind`:
  - `recorded`: một bài trong `dois` chính là bài LOTUS dẫn cho cặp này;
  - `elsewhere`: LOTUS có cặp này, nhưng dẫn bài khác;
  - `unrecorded`: LOTUS không có cặp này.
- **Nêu cả hai tên chưa chắc là nói cây có chất.** Không phải nhãn vàng. Cách đọc ở [BENCHMARK_DESIGN](../../docs/BENCHMARK_DESIGN.md), mục 3 và 5.

## ../annotation/pilot-synonyms-20261228.tsv

- Bảng này nằm ở `data/annotation/` vì dùng để tra khi ghi sách và khi gán nhãn, nhưng cũng là bảng sinh tự động.
- Lệnh tạo: `python -m vietherb_enrichment.pilot_synonyms analyze`
- Nguồn: GBIF Backbone Taxonomy (CC BY 4.0) và NCBI Taxonomy; manifest `gbif-pilot-synonyms-20261228.json`, `ncbi-pilot-taxa-20261228.json`.
- Mỗi dòng là một loài của bảng v2: các tên khoa học khác (`other_names`, kèm tác giả), các dòng khác trong bảng có liên quan (`related_rows`), và ghi chú khi loài chưa chốt được tên. Không chứa tên tiếng Việt.

## ../annotation/source-label-examples.tsv

- 20 ví dụ của [hướng dẫn gán nhãn nhóm V](../../docs/annotation/SOURCE_LABEL_GUIDE.md), do Claude chọn và xếp nhãn, **chưa ai duyệt**. `words_in_text` là vài chữ nguyên văn trong tiêu đề hoặc tóm tắt.
- Lệnh `text_pairs sample` không rút các bài trong bảng này.

## vietnam-presence-20261228.tsv

- Lệnh tạo: `python -m vietherb_enrichment.vietnam_presence analyze`
- Nguồn: phân bố loài và số bản ghi do GBIF tổng hợp, manifest `data/manifests/gbif-pilot-vietnam-20261228.json`. Trong đó có World Checklist of Vascular Plants (Kew) và Catalogue of Life.
- Mỗi dòng là một loài của bảng v2: `wcvp_vietnam`, `other_lists_vietnam` (tên các danh lục khác có ghi Việt Nam), `gbif_records_vietnam` (số mẫu vật và quan sát), và kết luận `in_vietnam`: `present`, `absent` hoặc `undecided`.
- **`absent` chỉ có nghĩa là ba loại nguồn này không ghi**, không phải cây không có ở Việt Nam. Cách đọc ở [QUOTA_CHECK_20261228](../../docs/annotation/QUOTA_CHECK_20261228.md).

## duke-uses-20261228.tsv

- Lệnh tạo: `python -m vietherb_enrichment.duke_uses analyze`
- Nguồn: Dr. Duke's Phytochemical and Ethnobotanical Databases (USDA, **CC0**), DOI 10.15482/USDA.ADC/1239279, manifest `data/manifests/duke-ethnobotany-2016.json`; tên đồng nghĩa từ GBIF (`gbif-duke-names-20261228.json`).
- Mỗi dòng là một bản ghi "tài liệu X ghi rằng cây được dùng cho Y". **Không phải bằng chứng về hiệu quả hay độ an toàn.**
- `name_basis` cho biết vì sao khớp tên. Chỉ dùng `sheetName` và `synonym`; `sharedName` và `unchecked` phải có người xem.
- `region_as_recorded` là nguyên văn cột COUNTRY của nguồn, **không phải nơi sử dụng**. Cách đọc ở [USES_DATA](../../docs/USES_DATA.md).

## ../annotation/duke-use-vho-effect-draft.tsv

- **Bản nháp do Claude soạn, chưa ai duyệt** (cột `reviewed_by` để trống). Nối 130 công dụng của bảng Duke với nhánh `effect` của VHO.
- `relation`: `same` là cùng nghĩa, `against` là "dùng để chống lại".
