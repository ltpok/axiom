# AXIOM — Phase 0: Independent Technical Audit

Auditor: Bông · Ngày: 2026-12-30 (16:38–16:50 ET) · Trạng thái: **AUTHOR-RUN AUDIT** (do một bên kiểm, chưa có bên thứ ba chạy lại).

Nhãn bằng chứng dùng trong báo cáo:
- **FACT**: đọc trực tiếp từ file hoặc output công cụ.
- **EXPERIMENT**: Bông chạy, có raw log trong `raw/`.
- **INFERENCE**: suy ra từ đọc code hoặc từ experiment, chưa chạy riêng.
- **HYPOTHESIS**: giả thuyết cần đo, chưa có dữ liệu.

Ràng buộc đã tuân thủ: không sửa source gốc (kiểm bằng `diff -rq`, không có file nào khác bản gốc), không cài thêm công cụ, không chạy benchmark hiệu năng chính thức, không suy đoán nội dung các phiên bản không được cung cấp.

---

## 1. Phiên bản và phạm vi

| Mục | Giá trị | Nhãn |
|---|---|---|
| File được audit | `axiom_v07_compact.zip`, 23 file, 69,817 byte. SHA-256 `ea3cfdef…c235` (đầy đủ ở `raw/input_sha256.txt`, hash từng file ở `raw/source_file_sha256.txt`) | FACT |
| Nhãn phiên bản trong file | **Không thống nhất:** tên zip là "v07"; `DESIGN.md` ghi "Axiom 0.4.1 — Correctness patch"; `COMPACT_ENCODING.md` và `STRUCTURED_IR.md` ghi "v0.1"; `test_results.txt` chạy từ đường dẫn `/mnt/data/axiom_v041/` (51 test); `test_v07_results.txt` chỉ có phần cuối log (64 test), không có danh sách từng test | FACT |
| Phiên bản khác có thể truy cập | Chỉ có v0.4 (`axiom_v04.zip`, bro gửi lúc 15:47 cùng ngày, đã audit). **Không có v0.5, v0.6** hay repo GitHub nào của Axiom. Báo cáo không giả định gì về nội dung các bản đó | FACT |
| Môi trường audit | Ubuntu 24.04.5, Python 3.12.3, NumPy 1.26.4, gcc 13.3.0. Môi trường của tác giả theo DESIGN.md: Python 3.13.5, NumPy 2.3.5, Debian cc 14.2.0. **Khác phiên bản**, nên kết quả tái lập chỉ chứng minh trên môi trường của Bông | FACT |

Phạm vi: toàn bộ 12 file Python, 4 tài liệu thiết kế, 2 log test, 1 file kết quả benchmark, 1 file prompt. Bốn file test cũ (`test_axiom.py`, `test_compiler.py`, `test_symbolic.py`, `test_v04.py`) **giống byte-for-byte với v0.4** (FACT, kiểm bằng `cmp`).

## 2. Kiến trúc thực tế (FACT, đọc code)

```
Text "x @ w + b" ──parse()──► tree ─┬─► axiom.Graph (Solver A, NumpyBackend, reverse AD)
                                    │
JSON graph ──structured.load_graph──┤
Compact "M01 A32" ──compact.load_compact──► tree
                                    └─► compiler.Compiler.compile_tree (Solver B) ─► Program (IR tuyến tính)
                                                     ├─► compiler.Runtime (NumPy reference)
                                                     └─► native.emit_c / emit_executable ─► C source ─► cc
```

- **Ngôn ngữ hiện có:** biểu thức tensor với đúng 3 phép toán (`+`, `*` elementwise, `@` matmul rank-2), tên input, dấu ngoặc. Không có hàm, biến, vòng lặp, rẽ nhánh, kiểu khác ngoài dtype NumPy, hay I/O. Đây là **DSL biểu thức tensor**, chưa phải ngôn ngữ lập trình tổng quát.
- **Hai đường compile song song** với hai solver khác nhau. Graph có autodiff; Compiler có IR tuyến tính và backend C. DESIGN.md tự nhận điều này.
- **Frontend JSON và compact** không có IR riêng. Cả hai dựng lại *tree lồng nhau bằng tuple* rồi đưa vào `Compiler.compile_tree`. Một DAG có node dùng chung bị mở rộng thành tree (liên quan H2).
- **Backend native:** chỉ hỗ trợ shape tĩnh rank-2 float64, không broadcast, mỗi instruction một buffer. `emit_executable` sinh `main()` đọc float64 thô từ stdin và ghi ra stdout.
- **Benchmark:** `benchmark_frontend.py` (chỉ đo frontend Python), `benchmark_v07.py` (byte, token nếu có tiktoken, frontend, cc, end-to-end), `benchmark_ai.py` (replay phản hồi AI đã ghi sẵn; **không có dữ liệu phản hồi AI nào trong zip**).

## 3. Kết quả test

**EXPERIMENT:** `OPENBLAS_NUM_THREADS=1 python3 -m unittest -v` trong sandbox → **Ran 64 tests, OK**, không có test nào bị skip. `test_native_matmul` và `test_f2_native_abi` chạy thật với gcc 13.3. Raw log: `raw/phase0_raw_unittest.log`.

Thành phần 64 test (FACT): 45 test cũ từ v0.4, 6 test regression (test_f1, f1b, f2, f3, f4, f1_valid_dynamic), 6 structured, 7 compact.

Diễn giải: test pass chỉ chứng minh các ca test đó đúng trên môi trường này. Mục 4 có các lỗi thật mà 64 test không bắt được.

Các lỗi Bông báo ở v0.4 (F1 compiler không gộp mâu thuẫn broadcast, F1b, F2 thứ tự input C, F3 RecursionError, F4 seed/np.matrix) đều có test regression và các test đó pass (EXPERIMENT). **Nhưng cách sửa F1 đã sinh ra lỗi mới H1.**

## 4. Lỗi và rủi ro theo mức độ nghiêm trọng

Script: `scripts/phase0_probes.py` (kỳ vọng ghi trước khi chạy), cộng 3 script bổ sung ghi rõ là post hoc. Raw: `raw/`.

### HIGH

**H1. Số guard của compiler bùng nổ theo cấp số mũ: một biểu thức tổng bình thường mất 27 s để compile.** *(EXPERIMENT, regression do bản sửa F1 gây ra)*
- Vị trí: `compiler.py`, `Solver.resolve`: `if isinstance(d,Broadcast): return self.broadcast(...)`. `broadcast()` **append vào `self.guards` mỗi lần được gọi**. Hàm resolve chạy lại trên mọi shape và mọi guard, kể cả khi `compile_tree` đang duyệt chính danh sách `solver.guards`, nên guard trùng lặp nhân lên.
- Đo trên `a+b+…` với n input 1-D symbolic (`raw/phase0_raw_probe_e6_scaling.log`):

| n input | guards | guard unique | thời gian compile |
|---|---|---|---|
| 8 | 2,729 | 7 | 0.028 s |
| 10 | 24,598 | 9 | 0.26 s |
| 12 | 221,427 | 11 | 2.47 s |
| 14 | 1,992,896 | 13 | 27.1 s |

- Đối chứng (`raw/phase0_raw_probe_e6b_compare.log`): cùng biểu thức n=12, **Graph API ra 11 constraint (1.5 ms)** và **compiler v0.4 ra 11 guard**. Vậy lỗi mới xuất hiện ở 0.4.1. Mỗi lần `Runtime.run` cũng phải kiểm 221k guard (**0.25 s/lần** ở n=12).
- Phạm vi ảnh hưởng: mọi frontend đi qua `Compiler` (text, JSON, compact) khi có dim symbolic. Backend native vốn từ chối shape symbolic, nên không bị ảnh hưởng.
- Đề xuất: khử trùng guard (dùng set hoặc kiểm `in` như Solver của Graph), và resolve trên bản sao chứ không append trong lúc duyệt.

**H2. Frontend JSON và compact compile tốn thời gian theo cấp số mũ với DAG có node dùng chung, ngay trong giới hạn 512 node.** *(EXPERIMENT)*
- Nguyên nhân (INFERENCE từ code, khớp với số đo): `load_graph` và `compile_compact` dựng `trees.append((op, trees[a], trees[b]))`, tức DAG thành tuple lồng nhau. `Compiler.lower` dùng `if t in cache`, và hash của tuple lồng nhau được tính lại đệ quy trên toàn bộ tree mở rộng, có kích thước 2^n.
- Đo với chuỗi nhân đôi `A00 A33 A44 …` (`raw/phase0_raw_probes.log`, E2): 18 node 0.041 s → 22 node 0.62 s → 24 node 2.41 s → **26 node 9.65 s** (×~4 mỗi khi thêm 2 node). Theo đà này, 40 node sẽ mất cỡ ngày (ngoại suy, INFERENCE).
- Ý nghĩa: dùng lại kết quả trung gian là lý do chính để có biểu diễn đồ thị (RFC 001). Frontend đồ thị hiện tại lại xử lý đúng loại chương trình đó tệ nhất. Đây cũng là đường để làm treo compiler bằng input nhỏ (DoS).
- Đề xuất: lower trực tiếp từ danh sách node sang IR theo chỉ số (memo theo node id), không qua tuple tree.

**H3. `benchmark_ai.py` bỏ mất các trial thất bại: thiên lệch sống sót.** *(EXPERIMENT với dữ liệu giả lập ghi rõ là SYNTHETIC, generation_ms=0)*
- Code: `if success is None: continue`. Trial không bao giờ đúng sẽ không xuất hiện trong output, và script không báo tỉ lệ thành công.
- E4: 2 trial (1 đúng, 1 sai cả 2 lần) → output chỉ có **1 dòng**, trial thất bại biến mất.
- Hệ quả: một format sai 90% vẫn có thể trông "nhanh hơn" vì chỉ trung bình trên các lần thành công. Như vậy vi phạm đúng tiêu chí "valid-first-attempt rate" mà RFC 001 đặt ra.

### MEDIUM

**M1. Kiểm "IR parity" trong `benchmark_v07.py` không phát hiện được hoán đổi toán hạng.** *(EXPERIMENT)* `Program.dump()` không in tên input. `x @ w` và `w @ x` (mọi input 2×2) có **dump giống hệt** nhau, trong khi `emit_c` thì khác (E3). Test trong `test_compact.py` có so thêm `emit_c` nên an toàn hơn; còn benchmark chỉ so `dump()`.

**M2. Oracle đúng/sai của `benchmark_ai.py` yếu.** *(EXPERIMENT)* Chỉ dùng một bộ input cố định, toàn ma trận 2×2, với `b` = ma trận đơn vị. Liệt kê 2,703 biểu thức có độ sâu ≤ 2 (E5): ca `linear` có **4 biểu thức sai vẫn được chấm đúng**, ví dụ `(b*b)+(x@w)` và `(b@b)+(x@w)` (vì I·I = I). `mixed`/`branch`: 0 trong không gian này. Toàn 2×2 cũng nghĩa là không kiểm được broadcast hay lỗi shape. Ca `mixed` `(x@w+b)*x` chỉ hợp lệ vì ma trận vuông.

**M3. Chưa có số đo nào về token hay AI.** *(FACT)* `benchmark_v07_results.json` có `"tokens": null` ở cả 9 ô, kèm `tokenizer_error: ModuleNotFoundError: No module named 'tiktoken'`. Zip không có file JSONL phản hồi AI nào. Môi trường của Bông cũng không có tiktoken (chưa cài vì chưa được duyệt).

**M4. Số đo end-to-end trong file kết quả nhiễu hơn hiệu ứng cần đo.** *(FACT từ JSON)* Ca linear/text: `cc_O2_only` có median 117.3 ms, **lớn hơn** `frontend_to_executable_O2` là 97.5 ms, dù cái sau đã bao gồm cái trước. Chênh lệch frontend giữa các format chỉ 3–8 µs, trên tổng ~100 ms. Tài liệu của tác giả cũng nói end-to-end "not established as meaningful". Kết luận này đúng.

**M5. Hai compiler, hai solver, hai chính sách validate input vẫn tồn tại.** *(FACT, tác giả đã thừa nhận)* H1 chứng minh rủi ro thật: sửa một solver làm hai solver lệch nhau (Graph thì tuyến tính, Compiler thì cấp số mũ).

**M6. Lỗi ngữ nghĩa không có mã ổn định hay node id.** *(EXPERIMENT E10)* Lỗi shape trong JSON graph ra `AxiomError: Shape contradiction: 3 != 2`, không có `code`, không biết node nào. Chỉ lỗi schema mới có mã. Mục 6 của RFC (diagnostics máy đọc được) mới nằm trên thiết kế.

### LOW

- **L1** *(EXPERIMENT)* C sinh ra không sạch warning khi có dim bằng 0 (`-Wextra -Werror` báo lỗi `-Wtype-limits` ở `q<0`). Vẫn biên dịch và chạy đúng.
- **L2** *(EXPERIMENT E7)* Đơn vị giới hạn kích thước không thống nhất: structured đếm **ký tự** (source 1,200,055 byte UTF-8 vẫn qua cổng 1,000,000), compact đếm **byte**.
- **L3** *(EXPERIMENT E9)* Compact `O0` (0 phép toán) được chấp nhận. Tài liệu ghi "empty programs rejected", nên mơ hồ.
- **L4** *(EXPERIMENT E12)* Parser text vẫn siêu tuyến tính: 80k ký tự 0.13 s, 320k ký tự 1.36 s (tác giả ghi F5 chưa xử lý).
- **L5** *(FACT)* `benchmark_ai.py` validate bằng `assert` (mất tác dụng khi chạy `python -O`), và `except Exception: ok=False` tính cả lỗi harness (thiếu cc, lỗi tempfile) thành lỗi của model.
- **L6** *(FACT)* Nhãn phiên bản lẫn lộn (mục 1). `test_results.txt` (51 test, v0.4.1) không khớp với bộ test hiện tại (64).

### Những gì đứng vững (EXPERIMENT)

- C sinh ra cho 6 ca (linear, mixed, branch, k=0, output là input, 3×5 @ 5×4), build với ASan + UBSan (`-fno-sanitize-recover=all`): **chạy rc=0, đúng kết quả, không có báo cáo sanitizer nào**. Thiếu 1 byte stdin thì rc=3, thừa 1 byte thì rc=4, đúng thiết kế (`raw/phase0_raw_probe_e8_rerun2.log`).
  - Ghi chú trung thực: lần chạy E8 đầu **thất bại do harness**, vì LeakSanitizer không đọc được /proc trong sandbox. Log gốc được giữ ở `raw/phase0_raw_probes.log` và `phase0_raw_probe_e8_rerun.log`. Lần chạy lại tắt riêng leak-check qua `scripts/asan_opts.c` (post hoc). stderr còn lại 198–200 byte, chỉ là cảnh báo không đọc được tên executable.
- Chuỗi tuyến tính 512 node (giới hạn) qua JSON compile được (E11).
- Không có dấu hiệu undefined behavior trong C với các ca đã thử. Đây **không phải** chứng minh không có UB: ABI `axiom_run` vẫn không kiểm kích thước buffer do caller cấp (FACT, tác giả có ghi "unchecked").

## 5. Tính năng: chạy thật hay mới trên thiết kế

| Tính năng | Trạng thái | Nhãn |
|---|---|---|
| Text → Graph → NumPy + reverse AD | Chạy | EXPERIMENT (test) |
| Text/JSON/compact → Compiler IR → Runtime NumPy | Chạy, nhưng gặp H1 với dim symbolic và H2 với DAG chia sẻ | EXPERIMENT |
| C emitter + standalone executable (tĩnh, rank-2, float64) | Chạy, sạch sanitizer trên 6 ca | EXPERIMENT |
| Explicit shape/dtype contract trong graph (RFC #2) | **Thiết kế.** Graph JSON không mang shape/dtype; lấy từ spec bên ngoài | FACT |
| Canonicalization trước cache, cache key (RFC #4, #5) | **Thiết kế.** Không có cache; tài liệu ghi "JSON ordering is not canonicalized" | FACT |
| Diagnostics máy đọc được, có node id (RFC #6) | **Một phần:** chỉ lỗi schema | EXPERIMENT E10 |
| Fast/release build mode (RFC #7) | **Thiết kế** | FACT |
| Compile module song song (RFC #8) | **Thiết kế** | FACT |
| Round-trip text ↔ graph (RFC #9) | **Một chiều** (graph → IR); không có printer graph → text | FACT |
| Đo token | **Chưa đo** (tiktoken không có) | FACT |
| Đo thời gian AI sinh mã | **Chưa có dữ liệu**; mới có harness replay | FACT |
| Gradient qua native | Không có (tác giả có ghi) | FACT |

## 6. Tuyên bố chưa có bằng chứng

1. "Compact wins on source bytes and frontend median" (COMPACT_ENCODING.md). **Byte**: đúng (FACT: 7 so với 9 byte ở linear). **Frontend**: chỉ là micro-benchmark Python trên 3 ca tí hon, một máy, một lần chạy. Không có kiểm định thống kê, không có ca lớn. Với H2, compact/JSON còn tệ theo cấp số mũ trên DAG chia sẻ. Kết luận chỉ đúng trong phạm vi hẹp đó.
2. Ý ngầm "compact/structured giúp AI nhanh hơn hoặc chính xác hơn": **HYPOTHESIS** chưa đo. Tác giả cũng ghi "does not establish AI superiority". Tuyên bố này trung thực, nhưng toàn bộ mục tiêu dự án đang dựa trên nó.
3. "Static contradictions fail during compilation; resolved static dimensions become integers" (DESIGN): **đúng** với test, nhưng phải trả bằng H1. Thiếu tuyên bố về độ phức tạp.
4. "All frontends use the same typed IR": đúng ở mức IR cuối (FACT). Nhưng kiểm parity bằng `dump()` không phân biệt được hoán đổi toán hạng (M1).
5. `test_v07_results.txt` "64 tests OK": **đã tái lập** trên môi trường khác (EXPERIMENT). File gốc chỉ có phần cuối log, nên không kiểm được danh sách test gốc.
6. Mọi tuyên bố về hiệu năng native so với C/Rust: **không có**. Tác giả nói rõ "No benchmark against Rust". Tác giả không nói quá, ghi nhận tích cực.

## 7. Kiến trúc hiện tại có hợp với mục tiêu AI-native không

- **INFERENCE:** Câu hỏi của dự án là "AI hoàn thành tác vụ lập trình nhanh hơn, đúng hơn, rẻ hơn". Nhưng Axiom hiện chỉ biểu diễn được biểu thức 3 phép toán trên tensor. Không thể so với C/Rust trên tác vụ lập trình thật (I/O, vòng lặp, cấu trúc dữ liệu, xử lý lỗi), vì đa số tác vụ như vậy không viết được bằng Axiom. Mọi kết quả hiện tại chỉ nói về *định dạng biểu thức*, không nói về *ngôn ngữ*.
- **INFERENCE:** Ý tưởng IR có cấu trúc và diagnostics có mã (RFC 001) là hướng hợp lý về kỹ thuật. Nhưng triển khai hiện tại đi ngược chính nó ở H2: biểu diễn đồ thị bị ép thành tree.
- **HYPOTHESIS (cần đo):** Compact dùng tham chiếu vị trí (`A32`, `{11}`) bắt model tự đếm chỉ số. Cách này có thể *giảm* token nhưng *tăng* lỗi tham chiếu, và tổng thời gian đến kết quả đúng có thể tăng. Chỉ benchmark AI có đếm cả trial thất bại (sửa H3) mới trả lời được.
- **INFERENCE:** Thời gian end-to-end hiện bị chi phối bởi `cc -O2` (~100 ms so với ~30 µs frontend). Nếu mục tiêu là "time to verified executable", tối ưu frontend không đáng kể bằng thời gian biên dịch C, cache, hay một backend nhẹ hơn.
- **INFERENCE:** Hai đường compile song song làm tăng chi phí và rủi ro mỗi lần sửa (H1 là bằng chứng). Cần hợp nhất trước khi mở rộng.

## 8. Vấn đề cần giải quyết, theo thứ tự ưu tiên

1. **H1** khử trùng guard; thêm test độ phức tạp (n=14 phải compile < 50 ms và số guard ≤ n).
2. **H2** lower trực tiếp danh sách node sang IR; test DAG nhân đôi 512 node phải compile < 100 ms.
3. **H3** benchmark_ai báo cáo mọi trial: tỉ lệ thành công, số lần thử, thời gian cho cả trial thất bại (censored).
4. **M1/M2** parity check so `emit_c` hoặc so IR có tên input; oracle dùng ≥ 3 bộ input ngẫu nhiên có seed, ma trận không đối xứng và không vuông khi có thể.
5. **M5** hợp nhất hai compiler (hoặc tuyên bố một đường là reference và đóng băng đường kia), một solver duy nhất.
6. **M6** mã lỗi ổn định và node id cho lỗi ngữ nghĩa.
7. **L1–L6** gọn lại: phiên bản thống nhất, đơn vị giới hạn kích thước, `O0`, warning C, bỏ `assert` khỏi validation.
8. **Phạm vi ngôn ngữ:** quyết định Axiom là DSL tensor hay ngôn ngữ tổng quát *trước khi* thiết kế benchmark so với C/Rust. Đây là quyết định của owner, không phải của auditor.

## 9. Đề xuất Phase 1, tiêu chí nghiệm thu kiểm chứng được

Phase 1 = **sửa nền và dựng thước đo**, chưa thêm tính năng ngôn ngữ.

| # | Hạng mục | Tiêu chí nghiệm thu (đo được) |
|---|---|---|
| P1.1 | Sửa H1 | Script `phase0_probe_e6_scaling.py` cho n=2…14: `len(guards) == len(set(guards))`, guard ≤ n−1, compile n=14 < 50 ms trên máy audit; toàn bộ test cũ vẫn pass |
| P1.2 | Sửa H2 | DAG nhân đôi 26 và 512 node qua JSON/compact compile < 100 ms; IR giống text-frontend khi text biểu diễn được |
| P1.3 | Một compiler, một solver | Graph và Compiler dùng chung solver; differential 1,000 chương trình ngẫu nhiên có seed (text/JSON/compact × Graph/Runtime/native) không lệch so với NumPy; có test cho trường hợp phải báo lỗi |
| P1.4 | Diagnostics | Mọi lỗi từ 3 frontend có `code` ổn định + node id hoặc offset; bảng mã lỗi trong docs; test cho từng mã |
| P1.5 | Harness AI đúng phương pháp | benchmark_ai báo cáo mọi trial; oracle ≥ 3 bộ input ngẫu nhiên có seed; tỉ lệ false accept = 0 trên tập mutant đăng ký trước (ví dụ không gian 2,703 biểu thức của E5); ghi prompt token và output token theo tokenizer có tên |
| P1.6 | Giao thức benchmark đăng ký trước | Tài liệu cố định trước khi chạy: model, phiên bản, nhiệt độ, số trial cân bằng, tập task giữ lại (held-out), chỉ số chính (thời gian đến kết quả đúng có kiểm censoring), ngưỡng hiệu ứng tối thiểu; raw JSONL được công bố |
| P1.7 | Quyết định phạm vi | Owner viết 1 trang: Axiom là DSL tensor hay ngôn ngữ tổng quát, kèm tập task mục tiêu. Benchmark so với C/Rust chỉ bắt đầu sau quyết định này |

Phụ thuộc chưa có (cần phê duyệt hoặc phối hợp): tiktoken hoặc tokenizer của model thật; API model hoặc Codex chạy phần sinh mã cho P1.5–P1.6; Rust toolchain nếu chọn so với Rust.

## 10. Tái lập

```
cd <thư mục axiom_v07_compact>
OPENBLAS_NUM_THREADS=1 python3 -m unittest -v
OPENBLAS_NUM_THREADS=1 python3 phase0_probes.py           # E2–E12, kỳ vọng ghi sẵn
python3 phase0_probe_e6_scaling.py                        # H1 (~35 s)
python3 phase0_probe_e6b_compare.py                       # cần ../v04_original/axiom_v04 (bản v0.4)
python3 phase0_probe_e8_rerun.py                          # cần cc + asan_opts.c cùng thư mục
```
Chép các file trong `scripts/` vào thư mục project trước khi chạy. Seed: E5 dùng `default_rng(2026)`, E8 dùng `default_rng(1)`.

**Kết luận audit:** v0.7 sửa đúng các lỗi của v0.4 theo test regression, tài liệu trung thực về giới hạn, backend C sạch sanitizer trên các ca đã thử. Nhưng có **3 vấn đề HIGH** (H1 do chính bản sửa gây ra, H2, H3). Hiện **chưa có bằng chứng nào** cho mục tiêu AI-native. Khuyến nghị: **không mở rộng compiler** trước khi đóng H1–H3 và M1–M2.
