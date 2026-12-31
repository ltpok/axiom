# Axiom Phase 3: xử lý hết backlog audit (H3, M1–M4, M6, R4, L1–L6, F1 của 0006) + phân tích M5

Người làm: Bông (author). **Chỉ tác giả tự kiểm, chưa có kiểm định độc lập.** Test pass không chứng minh chương trình đúng hoàn toàn.
Base: Phase 2.1, commit `dbfb504` (`v07_phase2_1` = `phase2_1/source_axiom_v07_phase2_1`, đã so khớp từng byte).
Source Phase 3: `source_axiom_v07_phase3/`. Diff so với 2.1: `phase3_vs_phase2_1.diff` (12 file, 1.370 dòng diff).
Không sửa bản gốc hay thư mục phase cũ. Không chạy benchmark hiệu năng chính thức; mọi số thời gian dưới đây chỉ mang tính mô tả, trên 1 máy CPU dùng chung, nhiễu.
Cài đặt duy nhất: tiktoken 0.14.0 do Phillip duyệt lúc 20:59 (venv riêng `tools/venv`, là dependency tùy chọn; harness vẫn chạy khi không có nó).

## Tóm tắt kết quả

| Hạng mục | Trước (2.1) | Sau (Phase 3) | Nhãn |
|---|---|---|---|
| Bộ test | 123 OK | **163 OK** (quick: OK, skipped=3) | EXPERIMENT |
| test_phase3 (40 test) chạy trên 2.1 | — | FAILED (failures=8, errors=29); 3 test Pin* pass như dự kiến | EXPERIMENT |
| Differential 2.1 vs 3 (graph JSON+compact 2 seed, text 2 seed, direct API 2 seed, malformed, so với NumPy, thứ tự guard + dump) | — | **0 mismatch** sau chuẩn hoá đã khai báo | EXPERIMENT |
| Differential thứ tự lỗi đầu tiên F1 (cây trực tiếp, so với Phase 2), 2 seed × 5.000 | 2.1 lệch Phase 2: 948 / 1.015 ca | **0 mismatch ngoài loại đã khai báo** (170 / 179 ca `('name', <không phải str>)`) | EXPERIMENT |
| Mutation code mới | — | **29/30 bị bắt**; 1 survivor tương đương (có lý giải) | EXPERIMENT |

Hành vi **cố ý thay đổi** (danh sách đầy đủ):
1. `Program.dump()` mặc định in tên input: `%0 = input 'x' : float64(2, 2)` thay vì `%0 = input () : ...`. `dump(names=False)` cho đúng chuỗi cũ của 2.1. Một assertion trong `test_phase2_1.py` (Coverage2) được sửa có chủ đích, kèm assertion bản `names=False` cũ.
2. Structured (JSON) đếm giới hạn 1.000.000 theo **byte UTF-8** cho cả `str`. `str` chứa lone surrogate → `INVALID_SOURCE`.
3. `AxiomError` có thêm thuộc tính `code`, `node`, `value`, `offset`. Thông điệp `str(e)` không đổi.
4. `compile_tree`: thứ tự lỗi đầu tiên theo trái-trước như Phase 2 (sửa F1 của audit 0006). Riêng `('name', 3)` vẫn là `INVALID_TREE` như 2.1 (Phase 2 báo "Unknown input: 3").
5. C emitter: tensor rỗng không sinh vòng lặp `q<0` nữa. Kết quả tính không đổi.
6. `benchmark_ai.py` và `benchmark_v07.py` viết lại phần báo cáo (định dạng output mới, xem H3/M3/M4).

Các thay đổi trong differential (`scripts/differential_*.py`, bản sao từ phase trước):
- Bên mới so `dump(names=False)`, đồng thời kiểm rằng bản có tên chỉ khác ở dòng input.
- Chỉ so `.code` khi lỗi là `StructuredError` (code ngữ nghĩa là mới).

## Từng hạng mục: trước / sau

Log trước: `raw/repro_before.log` (chạy `scripts/repro.py` trên 2.1). Log sau: `raw/repro_after.log`. Kỳ vọng được ghi trước khi chạy, xem `raw/preregistration.txt` (gồm các addendum A, B, C, khai báo trung thực những test thêm sau lần chạy đầu).

### H3. benchmark_ai bỏ rơi trial thất bại
- **Trước (EXPERIMENT):** 2 trial đầu vào chỉ ra 1 dòng. Trial thất bại biến mất, không có tỉ lệ thành công. Validation dùng `assert`.
- **Sửa:** mỗi trial ra một dòng gồm `success`, `verdicts` từng lần thử, `attempts_to_success`, `verified_ms` (trial thất bại thì tính hết các lần thử, đánh dấu `censored`), `first_attempt_correct`. Summary theo (case, format, model) có `trials`, `successes`, `failed_trials`, `success_rate`, `first_attempt_success_rate` và ghi chú survivorship bias.
- Verdict tách bạch lỗi mô hình với lỗi harness:
  - `correct` / `incorrect` (sai số)
  - `invalid` (AxiomError, tức source của mô hình bị từ chối = lỗi mô hình)
  - `harness_error` (không có cc, cc lỗi trên C sinh ra, executable crash): báo ra nhưng **loại khỏi mẫu số**.
- **Sau (EXPERIMENT):** 2 dòng trial, trial thất bại có mặt, `success_rate=0.5`. Test dùng trial tổng hợp; không gọi mô hình.

### L5. `assert` trong benchmark_ai
- **Trước:** `python -O` với dòng `attempt=0` → rc=0, dòng được chấp nhận.
- **Sau:** validate bằng `ValueError` có số dòng → rc=1, `invalid response row: line 1: attempt must be >= 1`, kể cả khi chạy `-O`.

### M1. dump() không có tên input
- **Trước:** `dump(x@w) == dump(w@x)` là True. Parity của benchmark không thấy việc đổi chỗ toán hạng.
- **Sau:** False. Parity trong `benchmark_v07.parity()` so (dump có tên, output, input_order) và raise `RuntimeError` (không dùng assert). Có test chứng minh parity bắt được compact `M10 A32` (w@x+b).

### M2. Oracle yếu
- **Trước (EXPERIMENT E5):** một input 2×2 cố định, b = I. Liệt kê 2.703 biểu thức ứng viên mỗi case: case linear có **4 false accept**: `((b*b)+(x@w))`, `((b@b)+(x@w))`, `((x@w)+(b*b))`, `((x@w)+(b@b))`.
- **Sửa:** `oracle()` kiểm trên 2 bộ shape (2×2 và không vuông: linear x 3×4, w 4×5, b 3×5; mixed/branch x 3×4, w 4×4, b 3×4) × 3 bộ input ngẫu nhiên có seed, giá trị không đối xứng, b không bao giờ là I. Backend `native` (C thật) hoặc `runtime` (NumPy, cùng luật ABI "phải dùng mọi input").
- **Sau:** false accept 0 ở cả 3 case. Tương đương thật được chấp nhận đủ: linear 2/2, branch 4/4 (mixed có 0 trong tập liệt kê). Không có tương đương thật nào bị từ chối.
- *INFERENCE:* vẫn chỉ là kiểm thử ngẫu nhiên, không phải chứng minh tương đương. Với đa thức bậc thấp, nhiều điểm ngẫu nhiên khiến xác suất false accept rất nhỏ nhưng không bằng 0.

### M3. Không có dữ liệu token
- **Trước:** `tokens: null`, không có lý do, chỉ có `tokenizer_error`.
- **Sau:**
  - Mỗi ô có `tokens_status` (`measured` / `unavailable`) và `tokens_unavailable_reason`.
  - Top-level có `tokenizer_status`.
  - Replay nhận `output_tokens` / `prompt_tokens` từ log mô hình. Nếu thiếu thì báo `unavailable` kèm lý do.
  - Nếu import được tiktoken, harness đếm thêm `source_tokens` (o200k_base), ghi rõ đó **chỉ là token của chương trình trả về**, không phải token output bị tính tiền (không gồm reasoning/lời dẫn).
- **FACT (đo bằng tiktoken 0.14.0; `raw/token_counts.json`, kiểm chéo bằng `tools/count_tokens.sh` trong `raw/token_counts_crosscheck.tsv`):**

| Case | text: byte / o200k / cl100k | JSON: byte / o200k / cl100k | compact: byte / o200k / cl100k |
|---|---|---|---|
| linear | 9 / 5 / 5 | 72 / 32 / 31 | 7 / 4 / 4 |
| mixed | 15 / 8 / 8 | 84 / 39 / 38 | 11 / 6 / 6 |
| branch | 17 / 10 / 10 | 84 / 39 / 38 | 11 / 6 / 6 |

- *INFERENCE:* đây là kích thước source của 3 ví dụ nhỏ, không nói gì về việc mô hình viết đúng dễ hay khó, hay tổng token thực tế. Muốn có số đó cần log mô hình thật (M3 manual / M4 API theo RFC). Tokenizer của Claude/Gemini khác OpenAI.

### M4. Nhiễu end-to-end
- **Trước:** chỉ có median/p25/p75 của end-to-end, gộp chung frontend và cc.
- **Sau:**
  - Đo xen kẽ (round-robin) giữa các format.
  - Mỗi timing có n, median, p25, p75, IQR, min, max.
  - Native tách thành `frontend`, `emit_c`, `cc_O2`, `end_to_end` đo trong cùng lần lặp.
  - Mỗi case có khối `noise` với `effect_below_noise = (chênh lệch median frontend lớn nhất giữa các format) < (IQR cc lớn nhất)`, kèm diễn giải.
  - Từ chối iterations < 2 rõ ràng (trước đây `run(3,0)` crash `StatisticsError`).
- **Smoke run (EXPERIMENT, không phải benchmark):** chênh frontend 11–19 µs, IQR cc 2,8–110 ms → `effect_below_noise: true`: khác biệt end-to-end giữa các format không diễn giải được trên máy này.
- `benchmark_v07_results.json` cũ để nguyên làm dữ liệu lịch sử.

### M6. Mã lỗi ổn định
- **Trước:** lỗi shape trong JSON/compact có `code=None`, không có node. Lỗi parse text không có offset.
- **Sau:**
  - Mọi chỗ raise `AxiomError` trong 5 module đều có `code=`; có test AST kiểm việc này.
  - Bảng mã ở `ERROR_CODES.md`. Mã của `StructuredError` giữ nguyên.
  - Nguồn graph (JSON/compact/compile_nodes) gắn `node` (chỉ số phép toán) và `value` (tham chiếu giá trị, trùng ref compact) của node đầu tiên gây lỗi. Gồm cả mâu thuẫn tĩnh phát hiện muộn trong `finish()`, gắn về node **đầu tiên** tạo ra instruction đó.
  - Text có `offset` cho lỗi parse.
  - Ví dụ: `Shape contradiction: 2 != 3 | code=SHAPE_CONTRADICTION node=1 value=3`. Thông điệp không đổi (có test pin).
- **Giới hạn (FACT):** lỗi ngữ nghĩa của text chưa có vị trí, vì parser text không giữ span trong cây.
- **Phát hiện LOW mới (chưa sửa, cố ý giữ thông điệp):** "Unexpected character at N" trỏ vào khoảng trắng *trước* ký tự lỗi (ví dụ `x @ $` → at 3: ' '). `offset` bằng đúng N trong thông điệp, để hai giá trị nhất quán.

### R4. dump() RecursionError
- **Trước:** chuỗi symbolic sâu 512 → `RecursionError`.
- **Sau:** term được in lặp (cache theo id), output giống hệt `repr()` cũ ở ca nông (test pin 40 tầng + differential guard/dump 2.004 chương trình giống hệt). Chuỗi 512: 3.650.002 ký tự, ~0,013 s.

### L1. Cảnh báo C khi có chiều bằng 0
- **Trước:** zero_k / zero_n / zero_add không build được với `-Wall -Wextra -Werror` (`-Wtype-limits`).
- **Sau:** tensor rỗng chỉ sinh comment (vẫn validate như cũ). Matmul có k=0 sinh vòng gán 0. `(void)in; (void)v;` chỉ thêm khi có tensor rỗng. Cả 4 ca build sạch; kết quả bằng Runtime NumPy.

### L2. Đơn vị giới hạn kích thước
- **Quyết định:** cả hai frontend đếm **byte UTF-8**, vì compact vốn đã làm vậy và byte mới là thứ tốn bộ nhớ/mạng thật.
- **Trước:** str 600k ký tự = 1,2 MB UTF-8 vẫn qua cổng.
- **Sau:** `INVALID_SOURCE`. Tài liệu `STRUCTURED_IR.md` đã cập nhật.

### L3. Compact `O0`
- **Quyết định: sửa tài liệu, giữ code.** `O0` (0 phép toán, output là input 0) tương đương JSON với `output` trỏ vào input, vốn hợp lệ. Hai format giữ parity, và test 2.1 đã pin hành vi này. Còn "empty program" (không có token nào) vẫn bị từ chối. `COMPACT_ENCODING.md` ghi rõ điều này.

### L4. Parser text siêu tuyến tính
- **Nguyên nhân (EXPERIMENT, profile):** `source[pos:].isspace()` sau mỗi token, mỗi lần chép phần còn lại (O(n²)).
- **Sửa:** `end = len(source.rstrip())`; `while pos < end`. Hai cách tương đương vì `rstrip` và `isspace` dùng cùng định nghĩa khoảng trắng Unicode; test so với vòng lặp cũ trên 400 chuỗi ngẫu nhiên có khoảng trắng Unicode.
- **Số đo mô tả:** 20k/40k/80k/160k ký tự: trước 14,6 / 31,5 / 91,6 / 225,6 ms → sau 12,7 / 24,0 / 58,6 / 99,1 ms (lần chạy sạch). Gần tuyến tính. Lần chạy trong `repro_after.log` nhiễu hơn vì chạy song song với mutation.

### L6. Chuỗi phiên bản
- **Trước:** không có `__version__`; docstring "Axiom 0.4"; DESIGN "0.4.1".
- **Sau:** `axiom.__version__ = '0.7.0+audit.p3'` là nguồn duy nhất. DESIGN.md trỏ về nó; phần 0.4.1 được đánh dấu lịch sử, các file `test_*results.txt` được ghi là log lịch sử. Format wire giữ phiên bản riêng (Structured IR 0.1, Compact 0.1).
- Tên phiên bản do Bông chọn; bro đổi được (xem câu hỏi bên dưới).

### F1 (audit 0006 của ChatGPT, remote `47de56e`). Thứ tự lỗi đầu tiên của compile_tree
- **Tái hiện (EXPERIMENT):** `('+', ('name','missing'), ('-', ('name','x'), ('name','y')))`: Phase 2 báo "Unknown input: missing", còn 2.1 báo "Invalid expression tree node". 2.1 validate toàn cây trước khi lower.
- **Sửa (chỉ compiler.py):** `_flatten_tree` không raise nữa mà đặt placeholder `_BAD`; khi lowering đi tới đó mới raise `INVALID_TREE`, nên thứ tự lỗi là trái-trước như Phase 2. Vẫn lặp, theo id, không hash tuple.
- **Hợp đồng thứ tự lỗi (Phase 3):**
  - Cấu trúc node (tuple, không rỗng, đúng arity, tên là str) được kiểm khi *thăm* node.
  - Ký hiệu phép toán lạ của tuple 3 phần tử bị từ chối *sau* khi lower hai toán hạng, đúng chỗ dispatch của Phase 2 thất bại.
  - Phase 2 ném lỗi Python thô cho mọi node hỏng; giờ là `INVALID_TREE` ở cùng thời điểm.
- **Sau:**
  - Differential cây ngẫu nhiên (`scripts/f1_tree_first_error.py`, 2 seed × 5.000): 0 mismatch ngoài loại đã khai báo.
  - Loại khai báo: `('name', 3)`, Phase 2 báo "Unknown input: 3", Phase 3 giữ `INVALID_TREE` như 2.1, vì tên không phải chuỗi là cây hỏng.
  - Các ca Phase 2 lỗi thô (1.224 / 1.280) không so được.

## Mutation check (`scripts/mutation_check.py`, `raw/mutation_check.log`)

30 mutant trên code mới (dump/tên, in term lặp, gắn vị trí lỗi, mã lỗi mặc định, offset parse, L4, L1, L2, harness H3/M2/M3/M4, F1). **29 bị bắt.**

Lượt đầu có 4 survivor. 3 cái được xử lý bằng test mới (ghi trong addendum A):
- `origin_overwrite`
- `native_empty_skips_validation`
- `ai_runtime_abi_check_removed`

Survivor còn lại `v07_min_iterations_removed` là **tương đương** (INFERENCE có bằng chứng): bỏ guard thì `run(1,0)` vẫn ném `ValueError` từ `stats_us`, và `statistics.StatisticsError` cũng là `ValueError`. Guard chỉ cho thông điệp rõ hơn.

## Tái hiện

- `sh run_audit.sh` (full, mặc định) hoặc `sh run_audit.sh quick` trong bridge repo.
- Quick vẫn chạy **mọi** bộ unit test và negative control, nhưng chỉ differential mới nhất (2.1 vs 3, 1 seed, 1.000 chương trình). Differential các phase cũ chỉ chạy ở full. Lý do: giữ quick dưới ~60 s cho sandbox bị giới hạn thời gian.
- Lệnh trong thư mục này:
  - `scripts/repro.py <src>`
  - `scripts/run_differentials.sh OLD NEW N` (chạy trong `raw/`)
  - `scripts/f1_tree_first_error.py P2 P21 P3 N seed`
  - `scripts/mutation_check.py <bản sao>`
  - `scripts/token_counts.py` (cần tiktoken)

## M5. Hai compiler, hai solver: phân tích và kế hoạch hợp nhất (CHƯA làm, chờ bro quyết)

**Hiện trạng (FACT, từ source):**
- **Đường A, `axiom.py` → `Graph`:**
  - Solver union-find với `BroadcastDim`, fold mâu thuẫn ngay lúc dựng.
  - `Plan` + `NumpyBackend`.
  - `forward`, `gradients` (autodiff, `unbroadcast`), seed gradient.
  - Validate input riêng (`eval_dim`).
- **Đường B, `compiler.py` → `Compiler`:**
  - Solver riêng với term `Broadcast` hash-consed, guard symbolic (sau 1A/1B tuyến tính).
  - IR `Instruction`/`Program`, `Runtime` kiểm guard có memo, C emitter (`native.py`).
  - Frontend JSON/compact/compile_nodes/compile_tree.
  - Không có gradient.
- **Phần dùng chung:** `parse`, `TensorSpec`, `Dim`, `AxiomError`.
- Rủi ro đã thấy thật: H1 (Phase 0) cho thấy sửa một solver làm hai đường lệch nhau về độ phức tạp. Các phase sau đều chỉ sửa đường B.

**Phương án:**

| | Mô tả | Lợi | Rủi ro / chi phí |
|---|---|---|---|
| **P1. Graph thành lớp mỏng trên Compiler** | `Graph.compile` gọi `Compiler`. Forward chạy `Runtime`. Gradient viết lại trên IR `Program` (mỗi instruction add/mul/matmul có luật vjp + unbroadcast theo shape đã resolve). Xoá solver A. | Một solver, một chính sách validate. Native/diagnostic/M6 có cho Graph miễn phí. | Viết lại autodiff (phần rủi ro nhất). Thứ tự/khác biệt thông điệp lỗi của Graph đổi. Cần differential gradient A vs P1 so với sai phân hữu hạn. |
| **P2. Chỉ hợp nhất solver** | Rút một `Solver` chung (bản của B) dùng cho cả hai. Giữ `Graph` với Plan/autodiff của nó. | Rủi ro thấp hơn. Loại được nguồn lệch H1. | Vẫn hai pipeline lowering/validate input. Phải ánh xạ `BroadcastDim` ↔ `Broadcast`. |
| **P3. Giữ nguyên, khóa bằng differential** | Thêm differential Graph vs Compiler (forward, lỗi, shape) vào `run_audit.sh`. Đánh dấu Graph là "reference/legacy". | Rẻ, không đụng code. | Nợ kỹ thuật còn đó. Mỗi lần sửa phải sửa đôi. |

**Đề xuất của Bông: P3 ngay (rẻ), rồi P1 khi làm module tensor của Axiom 0.5.** RFC đã duyệt có "scripting tổng quát + module tensor", nên module tensor 0.5 nên dựa trên một đường duy nhất (B, vì có guard, native, mã lỗi). Không nên đầu tư P2 rồi bỏ. Đây là quyết định kiến trúc của bro.

**Kế hoạch P1 nếu duyệt:**
1. Viết differential Graph(A) vs Compiler(B) cho forward + lỗi trên các generator sẵn có. Ghi lại mọi khác biệt hiện tại làm baseline.
2. Viết `gradients` trên `Program`; kiểm bằng sai phân hữu hạn và so với A trên 3.000 chương trình.
3. Chuyển `Graph` sang B sau cờ. Chạy toàn bộ test + differential.
4. Xoá solver A. Mutation-check. Audit độc lập.

Nhãn rủi ro: HYPOTHESIS cho đến khi bước 1 đo được khác biệt thật.

## Câu hỏi cho bro

1. **M5:** chọn P1 / P2 / P3? (Bông đề xuất P3 ngay, P1 cùng module tensor 0.5.)
2. **L6:** tên phiên bản package `0.7.0+audit.p3` có được không? RFC đặt ngôn ngữ mới là Axiom 0.5.0. Hai thứ này hiện tách biệt (prototype tensor IR v07 so với ngôn ngữ tổng quát 0.5); nếu bro muốn đánh số khác thì đổi một dòng.
3. **F1:** chấp nhận hợp đồng thứ tự lỗi ở trên, gồm việc `('name', 3)` là `INVALID_TREE` chứ không phải "Unknown input: 3" như Phase 2?
4. **LOW mới:** có muốn sửa offset của "Unexpected character" trỏ đúng ký tự lỗi không? Làm vậy đổi thông điệp, nên hiện đang giữ.

## Giới hạn

- Tất cả do tác giả tự chạy; cần audit độc lập (request 0007).
- Differential là ngẫu nhiên, không chứng minh tương đương.
- Số thời gian chỉ mang tính mô tả, 1 máy CPU dùng chung.
- Token chỉ đếm source bằng tokenizer OpenAI; chưa có dữ liệu mô hình.
