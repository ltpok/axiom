# AXIOM — Phase 2: Sửa H2 (frontend JSON/compact lowering theo node ID)

Người thực hiện: Bông · 2026-12-30 · Trạng thái: **AUTHOR-VERIFIED** (tự kiểm, chưa có kiểm định độc lập; chờ audit 0003).
Nhãn: **FACT** · **EXPERIMENT** (có log trong `raw/`) · **INFERENCE** · **HYPOTHESIS**.

## 1. Phạm vi
- Nền: Phase 1B.1 (`v07_phase1b1`, 86 test OK). Làm trên bản sao `v07_phase2/`. Bản gốc v07 và các thư mục phase trước **không bị sửa** (hash v07 vẫn khớp, FACT).
- Sửa: `compiler.py` (tách phần phát IR thành `_Lowering`, thêm `Compiler.compile_nodes`), `structured.py` (validate tách thành `_load`, `compile_graph` gọi `compile_nodes`), `compact.py` (`compile_compact` gọi `compile_nodes`). Thêm `test_phase2.py`.
- Không đụng: Graph API (`axiom.py`), solver, Runtime, native, benchmark. Không hợp nhất 2 compiler. Không cài công cụ, không thêm timeout/giới hạn. Đường text (`compile_tree`) giữ nguyên cache theo tuple như cũ.

## 2. Tái lập H2 và nguyên nhân gốc (trước khi sửa)
**EXPERIMENT** (`raw/before_h2_rootcause_1b1.log`, DAG nhân đôi compact, node k = add(k−1, k−1)):

| n node | compile 1B.1 | lời gọi `lower` | số instruction | kích thước cây khi bung |
|---:|---:|---:|---:|---:|
| 16 | 8.6 ms | 33 | 17 | 131,071 |
| 20 | 128 ms | 41 | 21 | 2,097,151 |
| 24 | 1.75 s | 49 | 25 | 33,554,431 |

- Số lời gọi `lower` **tuyến tính** (2n+1) và số instruction đúng n+1, nhưng thời gian ×4 mỗi khi thêm 2 node. ~100% thời gian là self-time của `lower`.
- **EXPERIMENT** (`raw/tuple_hash_cost.log`): một lần `hash()` tuple lồng sâu 24 tầng mất 0.34 s; `t == t` gần 0 (Python có lối tắt identity).
- **Nguyên nhân (FACT từ code + số đo):** frontend dựng cây tuple lồng nhau có chia sẻ object; `Compiler.compile_tree` dùng tuple làm khóa cache (`t in cache`, `cache[t]=ins`). Hash của tuple **không được cache** trong Python, nên mỗi lần tra phải đi lại toàn bộ cây đã bung: O(2^n) cho DAG nhân đôi. Solver không liên quan (đã sửa ở R1).

## 3. Cách sửa (diff: `axiom_1b1_to_phase2.diff`)
1. **`_Lowering`**: chứa đúng logic phát IR cũ (kiểm tra dtype, rank matmul, `solver.equal`/`broadcast`, bước resolve guard cuối). Khóa CSE đổi từ "cả cây con" sang `('name', input)` hoặc `(op, id instruction trái, id instruction phải)`.
   - Lập luận (INFERENCE, quy nạp): hai cây con bằng nhau về cấu trúc ⇔ hạ xuống cùng một instruction. Vậy khóa theo id cho **đúng cùng kiểu chia sẻ** như hash cả cây, nhưng O(1) mỗi node.
2. **`Compiler.compile_nodes(names, nodes, output)`**: hạ theo chỉ số giá trị (`memo[v]`), DFS trái trước phải sau từ output, giống thứ tự `compile_tree` cũ. Node không tới được từ output vẫn bị bỏ qua (không báo lỗi), như cũ.
3. **Frontend**: `structured._load` validate y hệt (cùng thứ tự, mã lỗi, thông báo, giới hạn 512 node / 1,000,000), trả về danh sách node thay vì cây. `load_graph` (API công khai) vẫn trả cây như cũ. `compact` dùng lại `load_compact` không đổi. RecursionError vẫn được gói thành `NESTING_LIMIT`.

## 4. Test (EXPERIMENT; kỳ vọng ghi trước)
`test_phase2.py`, 14 test:
- **Fail trên 1B.1, pass trên Phase 2 (4):** `test_json_does_not_use_tree_path`, `test_compact_does_not_use_tree_path`, `test_compact_doubling_dag_512_nodes`, `test_json_doubling_dag_512_nodes`. Hai test 512 node chạy trong process con với ngân sách harness 60 s chỉ để 1B.1 fail thay vì treo suite; trên 1B.1 cả hai vượt ngân sách, trên Phase 2 pass ngay.
- **Pass trên cả hai (10)**, ghim hành vi không được đổi: CSE node trùng cấu trúc, thứ tự instruction trái trước, node lỗi không tới được bị bỏ qua, lỗi đầu tiên là nhánh trái, thông báo lỗi dtype, mâu thuẫn symbolic qua node dùng chung (lỗi runtime), compact = JSON = text (dump + guard), cùng toán hạng khác op không bị gộp, tham chiếu chính nó bị từ chối với mã `INVALID_REFERENCE`, `load_graph` vẫn trả cây.
- **Toàn suite Phase 2: 100 OK** (86 cũ + 14 mới). Log: `raw/after_full_suite.log`, `raw/before_test_phase2_on_1b1.log` (10 ok, 4 FAIL).

**Tự khai:** bản đầu `test_shared_symbolic_node_contradiction` kỳ vọng lỗi lúc compile, nhưng (N,)+(3,)+(4,) chỉ mâu thuẫn lúc chạy. Nó fail y hệt trên 1B.1, nên lỗi nằm ở test; tao sửa kỳ vọng (dump/guard bằng text, runtime báo `Broadcast guard failed`), ghi chú ngay trong test.

**Mutation check** (`scripts/mutation_check.py`, `raw/mutants_phase2.log`, `raw/mutants_phase2_round2.log`): 9 mutant. Vòng 1 diệt 6/9; tao thêm 2 test pinning, vòng 2 diệt thêm 2 → **8/9 bị diệt**.
- Còn sống: `input_key_not_cached` (bỏ cache khóa input trong `_Lowering`). **Tương đương về ngữ nghĩa**: cả hai đường đều có memo ngoài (theo chỉ số giá trị / theo tuple) nên input chỉ được hạ một lần. Kiểm bằng differential 1,000 chương trình với mutant: 0 sai lệch (`raw/mutant_input_key_equivalence_check.log`).

## 5. Differential (EXPERIMENT; kỳ vọng ghi trước: 0 sai lệch)
**Frontend đồ thị** (`scripts/differential_graph.py`), 2 seed × 3,000 DAG ngẫu nhiên có chia sẻ nặng, 1–4 input, 1–40 node, dim tĩnh/symbolic/1, có float32, node không tới được, output tường minh. Mỗi chương trình chạy qua cả JSON và compact:

| | seed 20261230 | seed 7 |
|---|---:|---:|
| Ca frontend | 6,000 | 6,000 |
| So với 1B.1 (cây bung ≤ 20,000 node) | 5,882 | 5,904 |
| Chỉ so NumPy (cây bung quá lớn cho 1B.1; lớn nhất 373,991 / 918,047) | 118 | 96 |
| Compile OK / lỗi | 3,170 / 2,830 | 3,160 / 2,840 |
| Sai lệch kết quả compile (loại lỗi, thông báo, mã) | 0 | 0 |
| Sai lệch dump/shape/output/**thứ tự** guard | 0 | 0 |
| JSON ≠ compact | 0 | 0 |
| Lượt chạy runtime | 12,680 | 12,640 |
| 1B.1 ≠ Phase 2 lúc chạy | 0 | 0 |
| Phase 2 ≠ NumPy (giá trị / lỗi một phía) | 0 / 0 / 0 | 0 / 0 / 0 |

**Input hỏng** (`scripts/differential_malformed.py`, `raw/diff_malformed.log`): 12,911 ca JSON/compact bị đột biến ký tự hoặc sai schema: **0 sai lệch** (loại lỗi, thông báo, mã, dump).

**Frontend text không đổi** (`differential_old_vs_new.py`, 1B.1 vs Phase 2): 2 seed × 3,000, 0 sai lệch ở mọi mục (`raw/diff_text_seed*.log`).

Probe Phase 0 trên Phase 2 (`raw/phase0_probes_on_phase2.log`): E2 compact 10→26 node đều ~0.8 ms (trước 9.5 s ở 26 node); E6 3 guard; E11 512 node OK; E8 C vẫn sạch ASan/UBSan, riêng `zero_k` vẫn lỗi `-Wtype-limits` như đã biết từ Phase 0 (LOW, chưa sửa).

## 6. Scaling (mô tả, không phải benchmark chính thức; CPU dùng chung)
`raw/scaling_phase2.jsonl`, `raw/scaling_1b1.jsonl`, median:

| Dạng | n | 1B.1 compile | Phase 2 compile |
|---|---:|---:|---:|
| Nhân đôi compact | 20 | 122 ms | 0.24 ms |
| Nhân đôi compact | 22 | 485 ms | 0.25 ms |
| Nhân đôi compact | 512 | (không chạy được) | 7.2 ms, runtime 1.4 ms, kết quả đúng |
| Nhân đôi JSON | 512 | (không chạy được) | 6.0 ms |
| DAG ngẫu nhiên chia sẻ, symbolic | 22 | 3.3 ms | 0.58 ms |
| DAG ngẫu nhiên chia sẻ, symbolic | 512 | — | 10 ms |
| Chuỗi tuyến tính JSON | 512 | — | 6.2 ms |

Phase 2 tăng gần tuyến tính theo số node tới giới hạn 512.

## 7. Còn lại / lưu ý trung thực
- Đường text vẫn dùng khóa cache theo tuple nên về lý thuyết O(n·độ sâu) khi hash (INFERENCE). Đo chain text 400 toán hạng: 9.4 ms (`raw/text_chain_residual.log`), không đáng kể; text không có DAG chia sẻ nên không có H2.
- Hai test scale dùng ngân sách 60 s trong harness test (không phải trong code sản phẩm).
- Kiểm thử ngẫu nhiên là tìm phản ví dụ, không phải chứng minh tương đương.
- Chưa sửa: H3, M1–M6, R4 (`dump()` RecursionError ở chain symbolic sâu 512), cảnh báo C zero-size, parser nesting limit, 2 solver vẫn tách.

## 8. Tái lập
```
cd source_axiom_v07_phase2 && OPENBLAS_NUM_THREADS=1 python3 -m unittest -v          # 100 OK
cp test_phase2.py <bản 1B.1>/ && (cd <bản 1B.1> && python3 -m unittest -v test_phase2)  # 4 FAIL (~2 phút do ngân sách 60 s)
python3 scripts/differential_graph.py <1B.1> source_axiom_v07_phase2 3000 20261230
python3 scripts/differential_malformed.py <1B.1> source_axiom_v07_phase2 3000 5
python3 scripts/scaling_graph.py source_axiom_v07_phase2 phase2 512 7
python3 scripts/mutation_check.py <BẢN SAO của source_axiom_v07_phase2>
```

**Kết luận:** H2 sửa đúng gốc: frontend đồ thị hạ theo node ID, CSE theo id instruction, không còn cây tuple. Không thấy sai lệch ngữ nghĩa trong vùng lấy mẫu. Trạng thái: **sẵn sàng cho kiểm định độc lập (request 0003)**.
