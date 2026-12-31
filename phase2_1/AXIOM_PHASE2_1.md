# AXIOM — Phase 2.1: vá các phát hiện của audit 0005 + 0004

**Trạng thái: CHỈ TÁC GIẢ TỰ KIỂM (AUTHOR-VERIFIED ONLY).** Bông viết bản sửa này, nên kết quả dưới đây chưa phải kiểm định độc lập. Phiếu yêu cầu kiểm định là `requests/0006-audit-phase2-1/REQUEST.md`.

- Base: Phase 2 = commit `a65b176` (`v07_phase2/`, giống hệt `phase2/source_axiom_v07_phase2/`). Bản làm việc: `v07_phase2_1/`.
- Owner duyệt 2026-12-30 20:03 ET: "Làm Phase 2.1: sửa hết, kể cả lỗi gọi trực tiếp".
- Môi trường: Python 3.12.3, NumPy 1.26.4, giới hạn đệ quy 1000, máy dùng chung khoảng 1.5 CPU.
- `v07_original/` vẫn nguyên vẹn, khớp hash. Không đụng vào các thư mục phase cũ. Không cài thêm gì, không thêm timeout hay giới hạn mới vào code sản phẩm, không gộp 2 compiler.

## 1. Tái lập trước khi sửa (FACT, `raw/repro_before.log`)

| Probe | 1B.1 | Phase 2 |
|---|---|---|
| `load_compact('\ud800')` / `'\udc00'` / `compile_compact('A00\ud800')` | `UnicodeEncodeError` thô | `UnicodeEncodeError` thô |
| `compile_tree` chuỗi sâu 1500 / 20000 | `RecursionError` thô | `RecursionError` thô |
| **`compile_tree` chuỗi sâu 300,000 (chạy ở process con)** | **rc = −11 (segfault)** | **rc = −11 (segfault)** |
| `compile_tree` node sai dạng (`'-'`, list) | `KeyError` / `TypeError` thô | như 1B.1 |
| `compile_nodes(output=-1)` | (hàm chưa tồn tại) | **chấp nhận im lặng**, output=0 |
| `compile_nodes(output=5)` | — | `IndexError` thô |
| `compile_nodes` tham chiếu tới trước / tham chiếu `True` | — | `RecursionError` (vòng lặp vô hạn) |
| `compile_nodes` op sai / node thiếu phần tử | — | `KeyError` / `ValueError` thô |
| `compile_nodes` chuỗi trực tiếp 5000 | — | `RecursionError` thô |
| Chuỗi tuyến tính 512 node JSON/compact, output chỉ là input | OK | OK |

**Phát hiện mới (FACT), cả 2 audit đều chưa nêu:** hash một tuple lồng sâu khoảng 2·10^5 tầng làm tràn stack C của CPython 3.12 và process **segfault**. Ở mức 1·10^5 thì chưa crash (`raw/repro_before.log`, script `scripts/repro_deep_hash.py`). Đường `compile_tree` cũ tra cache bằng tuple, nên gọi thẳng với cây đủ sâu là sập cả process, `try/except` không bắt được. Lỗi này có từ trước Phase 2.

## 2. Các thay đổi (diff: `axiom_phase2_to_2_1.diff`)

Code sản phẩm sửa 3 file `compiler.py`, `compact.py`, `structured.py`, tổng cộng 67 dòng +/− trong `compiler.py`. Không đụng solver, Runtime, Graph API, native hay benchmark.

1. **Surrogate (compact.py).** Kiểm kích thước UTF-8 bằng `try: len(source.encode('utf-8'))`. Nếu gặp `UnicodeEncodeError` thì trả `StructuredError('INVALID_SOURCE','Expected bounded UTF-8 text')`, cùng mã và thông điệp đang dùng cho input không phải `str`. Giới hạn vẫn tính theo byte UTF-8 như cũ (có test cho 1,000,001 byte, cho 'é'×500,001 và cho đúng 1,000,000 byte).
2. **`compile_tree` (compiler.py).** Cây được duỗi phẳng bằng vòng lặp (`_flatten_tree`): post-order, dùng `id()` để nhận ra object dùng chung, không đệ quy, không hash tuple. Sau đó cây được lower qua `_compile_nodes`, chung đường với JSON/compact.
   - `RecursionError` khi lowering được đổi thành `AxiomError('Expression nesting limit exceeded')`, cùng thông điệp `compile()` đang dùng.
   - Node sai dạng báo `AxiomError('Invalid expression tree node')`.
   - Không có giới hạn mới. Mốc độ sâu tối đa vẫn là giới hạn đệ quy của Python như trước.
   - Kéo theo (EXPERIMENT): hết segfault, và `compile_tree(load_graph(DAG nhân đôi 512))` chạy trong ms thay vì tăng theo cấp số mũ.
3. **Text path.** `Compiler._compile` gọi thẳng `_compile_nodes(*_flatten_tree(parse(src)))`, không đi qua `compile_tree`, để số frame Python trên mỗi tầng lồng nhau giữ y như Phase 2. Đã đo (EXPERIMENT, `raw/text_nesting_boundary.log`): độ sâu tối đa compile được là chain 988, rparen 496, lparen 988, **giống hệt Phase 2**. Bản nháp đầu đi qua `compile_tree` làm mốc lệch 1 (988 → 987); đã sửa code, không sửa phép đo.
4. **`compile_nodes` công khai giờ tự kiểm tham số** (`_check_nodes`):
   - `names` phải là list/tuple các `str`, không trùng.
   - Mỗi node phải là `(+|*|@, a, b)`, trong đó a, b là `int` (không nhận `bool`) và 0 ≤ a, b < số giá trị đã có.
   - `output` phải là `int` và nằm trong khoảng hợp lệ.
   - Lỗi báo bằng `AxiomError('compile_nodes: …')`; `RecursionError` đổi thành `AxiomError('Expression nesting limit exceeded')`.
   - JSON/compact gọi `_compile_nodes` (chúng đã tự kiểm trước), nên mã lỗi `StructuredError` và nhánh `NESTING_LIMIT` của frontend giữ nguyên.
5. **Tài liệu.** Sửa `COMPACT_ENCODING.md` cho đúng đường lowering hiện tại, có ghi thêm luật surrogate và cách tính byte.
6. **Test.** `test_phase2.py` chỉ thêm `skipIf(AXIOM_AUDIT_QUICK=1)` cho lớp Scale, phục vụ chế độ quick của `run_audit.sh`.

**Các kiểu lỗi được đổi có chủ ý** (chỉ ảnh hưởng người gọi thẳng API, hoặc input trước đây làm văng exception thô):

| Trường hợp | Trước | Sau |
|---|---|---|
| Surrogate trong compact | `UnicodeEncodeError` | `StructuredError INVALID_SOURCE` |
| `compile_tree` quá sâu | `RecursionError` / segfault | `AxiomError` nesting limit |
| `compile_tree` node sai dạng | `KeyError`/`TypeError`/`IndexError` | `AxiomError` Invalid expression tree node |
| `compile_nodes` tham số sai | chấp nhận im lặng (output âm, `bool`, tên trùng) / `IndexError` / `KeyError` / `ValueError` / `RecursionError` | `AxiomError` compile_nodes: … |
| `compile_nodes` quá sâu | `RecursionError` | `AxiomError` nesting limit |

Với các chương trình hợp lệ, cũng như mọi input đi qua JSON, compact hoặc text frontend (trừ surrogate), hành vi được thiết kế để không đổi. Phần differential bên dưới kiểm điều này.

## 3. Test (`test_phase2_1.py`, 23 test, kỳ vọng ghi trước khi chạy)

- Trên Phase 2.1: full **123/123 OK** (`raw/after_full_suite.log`); quick `OK (skipped=3)` (`raw/after_full_suite_quick.log`).
- Chạy riêng trên Phase 2 (`raw/before_test_phase2_1_on_phase2.log`): **FAILED (failures=6, errors=9)**. 15 test đó gồm Surrogate 3, DirectTree 3, DirectNodes 7, SlowDirectTree 1 và TextPath 1. 8 test còn lại pass trên cả 2 bản: Coverage 6, Coverage2 1, RuntimeMemo 1.
- `RuntimeMemo.test_runtime_dim_calls_linear` (lỗ hổng test MEDIUM của 0004): đếm số lần gọi `dim()` bằng `sys.setprofile`, nên kết quả tất định. Trên Phase 2: 89 → 177 (k=8 → 16). Mutant `no_runtime_memo_store` làm test này fail.
- 0005 hỏi về độ phủ: đã có test chuỗi tuyến tính 512 node JSON và compact (symbolic, chạy và so NumPy), `compile_tree` 512 gọi thẳng, output chỉ là input ở cả 2 encoding, và text = tree = nodes cho cùng một chương trình.
- **Tự khai:**
  - Lúc đầu tao xếp `test_size_limit_unchanged` vào nhóm "fail trên Phase 2". Thật ra nó pin hành vi phải pass trên cả 2 bản. Tao chuyển nó sang Coverage **trước khi** chạy trên Phase 2.
  - `TextPath` được thêm sau vòng mutation 1, để bắt con mutant `text_path_via_compile_tree` còn sống. Đây là pin cấu trúc nên cố ý fail trên Phase 2, vì text path của Phase 2 đúng là đi qua `compile_tree`. Fail đó không phải bug hành vi của Phase 2.

## 4. Differential, Phase 2 so với 2.1 (kỳ vọng ghi trước: 0 sai lệch)

| Kiểm tra | Quy mô | Sai lệch |
|---|---|---|
| Graph JSON + compact (outcome, kiểu lỗi, thông điệp, code, dump, thứ tự guard, runtime, JSON↔compact, NumPy) | 2 seed × 3,000 DAG chia sẻ node; so trực tiếp 5,882 + 5,904 trường hợp; 214 trường hợp chỉ so NEW với NumPy; 25,320 lượt chạy | 0 |
| Input lỗi | 12,911 trường hợp | 0 |
| Frontend text (outcome/IR/tập guard/runtime/NumPy) | 2 × 3,000 chương trình; 16,656 lượt chạy | 0 |
| Thứ tự guard + `dump()` của text | 2,004 chương trình | 0 khác biệt |
| **API gọi thẳng (mới, `scripts/differential_direct_api.py`)**: `compile_nodes` và `compile_tree` (cây dùng chung object và cây giống cấu trúc nhưng khác object), so cả tree↔nodes, runtime, NumPy | 2 × 3,000 chương trình hợp lệ; 8,304 lượt chạy | 0 |
| API gọi thẳng, tham số sai (12 loại) | 6,000 | **NEW: 0 trường hợp không phải `AxiomError`**. Phase 2 cũ: 2,201 lỗi Python thô, 1,933 trường hợp chấp nhận im lặng (đổi có chủ ý) |

Đây là tìm phản ví dụ trên mẫu ngẫu nhiên, không phải chứng minh tương đương.

## 5. Mutation (`raw/mutants_phase2_1.log`, `raw/mutants_phase2_1_round2.log`, `raw/mutants_1b_script_on_phase2_1.log`)

- Script Phase 2.1 (9 mutant cũ + 14 mutant mới, chạy full suite): vòng 1 có 20/23 bị bắt. Sau khi thêm test `TextPath`, **21/23 bị bắt**.
  - **`no_runtime_memo_store` giờ đã bị bắt**, bởi `test_runtime_dim_calls_linear`. Lỗ hổng MEDIUM của 0004 đã đóng.
  - Các mutant mới về kiểm tham số, surrogate, bọc `RecursionError`, id-memo khi duỗi cây, kiểm tên và arity đều bị bắt.
- 2 mutant còn sống, kèm bằng chứng:
  - `input_key_not_cached`: tương đương. Bằng chứng giữ nguyên từ 0004.
  - `flatten_right_first` (duỗi cây phải trước): **tương đương có bằng chứng.**
    - Lý do: thứ tự node mà `_flatten_tree` sinh ra chỉ ảnh hưởng cách đánh số. Thứ tự emit do `_compile_nodes` quyết định, và hàm này luôn đi DFS trái trước từ output.
    - EXPERIMENT so mutant với 2.1 (`raw/mutant_flatten_right_first/`): API gọi thẳng 2 × 3,000 cho 0 sai lệch; text 2 × 3,000 cho 0; thứ tự guard + dump 2,004/2,004 giống hệt.
- Script mutation của 1B, chạy trên 2.1: 4/5 bị bắt, giống các lần trước. `no_runtime_memo_store` sống ở đây vì script này chỉ chạy các test của 1B, nhưng bị bắt ở script Phase 2.1. 1A không có script mutation riêng (NOT CHECKED).
- Mọi mutant chỉ chạy trên bản copy trong `/tmp`. Sau khi chạy đã kiểm 3 file sản phẩm khớp từng byte với bản gốc (`raw/mutation_copies_restored.txt`).

## 6. Scaling (chỉ mô tả, CPU dùng chung, `raw/scaling_tree.log`)

| Trường hợp | Phase 2 | Phase 2.1 |
|---|---|---|
| `compile_tree(load_graph(nhân đôi n))` n=12 / 16 / 20 | 1.0 / 8.6 / 124 ms (×4 mỗi 2 node) | 0.31 / 0.30 / 0.29 ms |
| như trên, n=512 | không chạy | 6.8 ms |
| text chain 100 / 400 / 900 | 1.6 / 9.5 / 33.6 ms | 1.5 / 5.7 / 13.4 ms |

INFERENCE: text path cũng hết chi phí hash tuple O(n·depth) mà báo cáo Phase 2 ghi là còn tồn.

## 7. run_audit.sh

- Thêm phần Phase 2.1: suite, đối chứng âm 15 test fail trên Phase 2, differential graph/API gọi thẳng/text cho 2 seed, và differential input lỗi. Mọi kết quả đều được so tự động với kỳ vọng.
- **Thêm `sh run_audit.sh quick`**, nhằm vào exit −9 ở 0003 (nhiều khả năng do giới hạn thời gian của sandbox). Chế độ này bỏ các test đối chứng âm phải chờ hết budget 60 s/30 s, còn mọi differential vẫn chạy. Đo trên máy này: quick **53 s**, 25/25 PASS, exit 0. Full vẫn là mặc định: 25/25 PASS, 203 s, exit 0 (`raw/run_audit_full.log`).

## 8. Còn mở / giới hạn

- Tác giả tự kiểm, không phải độc lập. Differential là lấy mẫu, không phải chứng minh.
- Mốc "nesting limit" phụ thuộc độ sâu stack của nơi gọi, vì đó là giới hạn đệ quy của Python. Hành vi này giữ đúng như các bản trước, không phải giới hạn mới.
- Segfault khi hash tuple sâu là giới hạn của CPython. 2.1 chỉ tránh nó trong đường compile. Bản thân `load_graph` không hash nên vẫn an toàn; người dùng tự hash cây sâu thì vẫn có thể crash (ngoài phạm vi).
- Chưa sửa: H3 (`benchmark_ai` bỏ các lần thử fail), M1–M6, R4 (`dump()` văng `RecursionError` trên chuỗi symbolic sâu 512), cảnh báo `-Wtype-limits` của C zero_k, 2 solver tách riêng.

**Kết luận của tác giả:** đã sửa toàn bộ phát hiện P2/P3 của 0005 và lỗ hổng test runtime-memo của 0004, kèm 1 phát hiện mới (segfault). Hành vi frontend giữ nguyên trong vùng đã lấy mẫu. **Sẵn sàng cho kiểm định độc lập (request 0006); chưa phải "đã kiểm định".**
