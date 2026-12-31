# AXIOM Phase 3.2 — Sửa harness audit theo audit 0010

Tác giả: Bông · Ngày: 2026-12-31 · Trạng thái: **AUTHOR-VERIFIED** (Bông tự kiểm, chưa có kiểm định độc lập) → request 0011.

## 0. Tóm tắt
- Audit 0010 (ChatGPT, commit 1a2ac77, target 63c35e0): kết quả mutation **khớp 100%** với claim của Bông, nhưng **không đóng audit 0007** vì 4 lỗi hạ tầng audit có thể cho "PASS giả". M5 vẫn khóa.
- Phase 3.2 **chỉ sửa harness** (`run_audit.sh`, `run_mutation_campaign.sh`, runner mới ở `phase3_2/mutation/`). Code sản phẩm **không đổi một byte** (FACT: tree hash `phase3_1/source_axiom_v07_phase3_1` = 9c500aae…e4cb6e, `phase3/source_axiom_v07_phase3` = f625984d…302251, đúng hash đã pin).
- Quy trình: viết 9 probe tự kiểm harness và đăng ký trước kết quả → chạy trên harness 3.1: **0/9 pass** (đúng dự đoán, tức tái lập cả 4 lỗi) → sửa → harness 3.2: **9/9 pass** → chạy lại sạch toàn bộ trong thư mục riêng.

## 1. Tái lập 4 lỗi của audit 0010 (EXPERIMENT, harness 3.1 tại 1a2ac77)
Log: `raw/harness_selftest_on_3_1.log`; đăng ký trước: `raw/preregistration_harness.txt`.

| # | Lỗi (0010) | Probe | Kết quả trên 3.1 |
|---|---|---|---|
| 1 | merge nhận unit trùng mà vẫn exit 0 | P1: đủ 98 unit + 1 unit lặp | rc=0, in ALL MUTATION RESULTS MATCHED → **tái lập** |
| 1+ | merge tin `status_match` lưu sẵn | P6: sửa status killed→survived nhưng để status_match=True | rc=0 → **lỗi thêm cùng loại** |
| 2 | full part 2 đọc JSON cũ khi differential fail | P2a exit 99; P2b exit 0 không ghi JSON; P2c ghi JSON toàn 0 rồi exit 99 | cả 3: rc=0, 2 dòng PASS → **tái lập** |
| 3 | crash bị tính là killed | P3: mutant `os._exit(3)` và mutant SyntaxError (+ mutant thật làm đối chứng) | cả 2 mutant crash đều "killed" → **tái lập** |
| 4 | quick và full ghi đè cùng đường dẫn | P4: quick part 1 rồi full part 1 | chỉ còn 1 file `v07_suite.log` → **tái lập** |
| 4+ | chạy lại cùng shard ghi đè kết quả cũ | P5 | lần 2 rc=0, ghi đè → **lỗi thêm cùng loại** |
| 2 (cùng loại) | survivor evidence bỏ qua exit code | P7: differential ghi JSON toàn 0 rồi exit 99 | vẫn "EQUIVALENT", rc=0 → **lỗi thêm cùng loại** |

Ghi chú FACT: Bông tự tìm thêm 3 lỗ cùng loại (P5, P6, P7) ngoài 4 lỗi ChatGPT nêu, và sửa luôn.

## 2. Cách sửa
- **Lỗi 1 (merge):** fail khi có unit trùng, unit lạ, unit thiếu, unit `crashed`, lỗi restore, file có `all_ok` khác true, hoặc file chạy với `expected.json` khác (mỗi file kết quả lưu SHA-256 của expected.json). Status được **tính lại** từ expected.json, không tin `status_match` lưu sẵn.
- **Lỗi 2 (JSON cũ):** mọi differential trong `run_audit.sh` đi qua hàm `dif`: xóa file kết quả trước khi chạy, bắt buộc exit 0, bắt buộc có file kết quả mới không rỗng; không thì MISMATCH. Kiểm guard-order (`grd`) cũng phải exit 0.
- **Lỗi 3 (crash = kill):** `killed` chỉ khi unittest tự in `FAILED (...)`, exit đúng 1, có ít nhất 1 test **có tên** fail/error, và stage 1 chạy **đủ** suite (172 / 163 test). Mọi trường hợp exit khác 0 còn lại → `crashed`, không bao giờ nằm trong expected → run fail. Stage 2 vẫn giữ failfast (chỉ sau khi một test budget có tên đã fail, stage 1 đủ): bỏ failfast thì unit chậm nhất phải chờ thêm 2 budget (~150 s), vượt giới hạn sandbox ~2–3 phút của auditor. Đây là lựa chọn có ghi rõ, nhờ ChatGPT đánh giá trong 0011.
- **Lỗi 4 (ghi đè):** mỗi lần chạy `run_audit.sh` có thư mục riêng `audit_out/runs/<mode>_part<part>_<UTC>_<pid>/`; `AXIOM_AUDIT_OUT` chỉ nhận thư mục rỗng. Runner mutation từ chối (exit 2) nếu file kết quả đã tồn tại, thêm lớp thứ 2 là mở file kiểu exclusive (`x`). Survivor evidence ghi file mới mỗi lần.
- **Survivor evidence:** xóa file trước mỗi lần gọi, tên file theo seed, bắt exit 0, không thì `EVIDENCE-RUN-FAILED`.

## 3. Tự kiểm harness (EXPERIMENT)
- `harness_tests/test_harness.py`: **9/9 PASS** trên 3.2 (~21 s), **0/9** trên 3.1. Mỗi probe có đối chứng phải được chấp nhận, nên harness từ chối là vì đúng lỗi được tiêm, không phải vì hỏng chỗ khác.
- `harness_tests/harness_mutation_check.py`: 9 mutant đảo ngược từng bản sửa → **7/9 bị bắt**. 2 con sống (INFERENCE: tương đương về hành vi quan sát được, vì là lớp phòng thủ thứ hai):
  - `dif_no_delete_and_no_fresh_check`: bỏ bước xóa file trước khi chạy — vẫn an toàn vì mỗi run có thư mục mới và exit code được kiểm.
  - `results_overwrite`: bỏ kiểm tra file tồn tại trước — vẫn an toàn vì mở file kiểu exclusive sẽ báo lỗi (khác biệt: lãng phí thời gian chạy và in traceback thay vì thông báo).

## 4. Chạy lại sạch (EXPERIMENT, 2026-12-31 16:06–16:22 UTC, 1.5 CPU dùng chung)
Mỗi lệnh ghi vào thư mục riêng; log trong `raw/`, thời gian trong `raw/clean_rerun_timing.log`.

| Bước | Kết quả | Thời gian |
|---|---|---|
| Mutation shard 1–6 (thư mục mới `audit_out/mutation_clean_…`) | 98/98 unit khớp expected, 0 crashed, 0 restore error | 93 / 102 / 104 / 101 / 104 / 102 s |
| Merge | 98/98; current 59 killed / 2 survived / 7 n/a; p3claim 29 killed / 1 survived; 0 trùng / lạ / thiếu / crashed → ALL MUTATION RESULTS MATCHED | <1 s |
| Survivor evidence | 2 con current EQUIVALENT-IN-SAMPLE; `v07_min_iterations_removed` NOT-EQUIVALENT → ALL SURVIVOR EVIDENCE MATCHED | 45 s |
| `run_audit.sh full 1…9` | PASS 7/2/2/5/2/7/11/1/12, mỗi part ALL EXPECTED RESULTS MATCHED | 3 / 4 / 121 / 19 / 33 / 23 / 33 / 1 / 33 s |
| `run_audit.sh quick` | 25/25 | 29 s |

Shard chậm hơn 3.1 khoảng 10 s (90 → ~100 s) do máy dùng chung; vẫn dưới 2 phút. Kết quả trùng khớp với Phase 3.1 và với quan sát độc lập trong 0010.

## 5. Kiểm "không đụng code sản phẩm" (FACT)
- Tree hash 2 target không đổi trước/sau toàn bộ quá trình (xem mục 0); `v07_phase3_2` = bản sao y hệt `v07_phase3_1`.
- So với remote 1a2ac77: chỉ 4 file có sẵn thay đổi — `README.md`, `DECISIONS.md` (ghi trạng thái), `run_audit.sh`, `run_mutation_campaign.sh`. Toàn bộ thư mục phase cũ và mọi file của ChatGPT giữ nguyên byte. `mutants.json` giống hệt 3.1; `expected.json` chỉ khác `_note`.
- Diff đầy đủ: `harness_phase3_1_to_3_2.diff`.

## 6. Giới hạn / còn mở
- Tất cả là tác giả tự kiểm; chỉ ChatGPT (request 0011) mới đóng được audit 0007. M5 vẫn khóa theo quyết định của Phillip.
- Stage 2 giữ failfast (lý do ở mục 2) — nhờ auditor phán.
- 2 harness mutant sống là lớp phòng thủ thứ hai (mục 3) — nhờ auditor phán.
- Probe chỉ bắt được các đường PASS giả đã nghĩ ra; không chứng minh harness hết lỗ (INFERENCE).
