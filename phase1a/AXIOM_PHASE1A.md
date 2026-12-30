# AXIOM — Phase 1A: Fix Guard Explosion (H1)

Người thực hiện: Bông · 2026-12-30, 16:49–17:05 ET · Trạng thái: **AUTHOR-VERIFIED** (do tác giả bản sửa tự kiểm, chưa có kiểm định độc lập). Cần ChatGPT/Codex hoặc người khác chạy lại trước khi coi là đã xác minh.

Nhãn bằng chứng: **FACT** (đọc trực tiếp) · **EXPERIMENT** (đã chạy, có log trong `raw/`) · **INFERENCE** (suy luận) · **HYPOTHESIS** (chưa đo).

## 1. Phạm vi

- Đầu vào: `axiom_v07_compact.zip` (SHA-256 `ea3cfdef…c235`, cùng file với Phase 0). Bản gốc `v07_original/` **không bị sửa**: hash từng file khớp `phase0/raw/source_file_sha256.txt` sau khi làm xong (FACT).
- Làm trên bản sao `v07_phase1a/`. Chỉ sửa **`compiler.py`** (class `Solver` và 4 dòng cuối `compile_tree`), cộng thêm file test mới `test_phase1a.py`.
- **Không đụng tới:** `axiom.py` (Graph API), `native.py`, `structured.py`, `compact.py`, benchmark, và cũng không hợp nhất hai compiler. Không cài công cụ, không đặt timeout hay giới hạn tài nguyên nào.
- Môi trường: Python 3.12.3, NumPy 1.26.4, gcc 13.3.0, container dùng chung khoảng 1.5 CPU, nên thời gian đo bị nhiễu.

## 2. Tái lập H1 trước khi sửa (EXPERIMENT, `raw/scaling_before.jsonl`)

Biểu thức chuỗi `i0+i1+…` với n input 1-D symbolic:

| n | guards | unique | compile | 1 lần Runtime.run |
|---|---|---|---|---|
| 2 | 2 | 1 | 0.10 ms | 0.04 ms |
| 8 | 2,729 | 7 | 29 ms | 2.9 ms |
| 10 | 24,598 | 9 | 254 ms | 22.5 ms |
| 12 | 221,427 | 11 | 2.48 s | 0.22 s |
| 14 | 1,992,896 | 13 | 25.7 s | 1.79 s |

Cây cân bằng (balanced) không bùng nổ theo cấp số mũ vì độ sâu chỉ là log n, nhưng vẫn có trùng lặp: n=14 ra 506 guard, chỉ 13 cái khác nhau. Khớp với số đo Phase 0 (27.1 s ở n=14).

## 3. Nguyên nhân gốc

Vòng đời trong code gốc (FACT, `compiler.py` v07):
1. `lower()` gặp phép `+`/`*` thì gọi `solver.broadcast(u, v)` cho từng chiều. Nếu chưa gộp được, hàm tạo term `Broadcast(a, b)` và **append** `Guard('broadcast', a, b)`.
2. `broadcast()` gọi `resolve()` trên cả hai toán hạng. Toán hạng có thể là term `Broadcast` lồng nhau từ instruction trước.
3. `resolve(Broadcast)` (bản sửa F1 ở 0.4.1) gọi lại **`broadcast()`**, mà `broadcast()` lại `resolve()` lần nữa chính các toán hạng vừa được resolve.
4. Cuối `compile_tree`: resolve lại mọi shape instruction, rồi chạy list comprehension `for g in solver.guards`, gọi `resolve()` trên chính danh sách đang được append.

Ba cơ chế, đều **đã xác minh bằng thực nghiệm** (`scripts/rootcause_instrument.py`, chỉ gắn bộ đếm, không đổi logic; log ở `raw/rootcause_before.log`):

| Cơ chế | Bằng chứng (n = 4, 6, 8, 10) |
|---|---|
| **C1. Resolve lặp nhân đôi.** Mỗi tầng lồng nhau resolve lại tầng dưới 2 lần, nên số lời gọi tăng theo 2^độ sâu | Số lần `resolve` trên term Broadcast cho **một** lần resolve shape output: **7, 31, 127, 511 = 2^(n−1)−1** |
| **C2. Resolve có side effect.** Mỗi lời gọi lặp ở C1 lại append một guard | Số guard ngay sau giai đoạn lowering: **7, 31, 127, 511**, bằng đúng số lời gọi ở C1. Phần lớn là trùng lặp |
| **C3. Duyệt danh sách đang bị sửa.** Comprehension cuối duyệt cả những guard được append trong lúc duyệt | Guard sau lowering 511 → khi kết thúc **24,598** ở n=10. Độ dài danh sách cuối bằng đúng độ dài `solver.guards` lúc kết thúc, nghĩa là comprehension đã chạy qua cả phần mới được thêm vào |

Kết luận (EXPERIMENT + đọc code): nguyên nhân gốc là `resolve()` không thuần (C2) cộng với việc nó gọi lại `broadcast()` (C1). C3 khuếch đại thêm. Graph API không bị lỗi này vì solver của nó tách riêng (Phase 0, E6b: 11 constraint ở n=12).

## 4. Thiết kế bản sửa (diff đầy đủ: `axiom_v07_phase1a.diff`)

1. **`resolve()` thành hàm thuần.** Với term `Broadcast`, hàm resolve hai nhánh rồi gộp bằng `_fold(a, b)`, một hàm tĩnh không side effect, áp **đúng luật cũ**: `a==b→a`, `a==1→b`, `b==1→a`, hai số nguyên khác nhau → `AxiomError('Incompatible broadcast')`, còn lại → `Broadcast(a, b)`. Mâu thuẫn tĩnh vẫn bị phát hiện lúc compile, vì `_fold` vẫn raise.
2. **`broadcast()` chỉ ghi guard khi thật sự tạo term mới** (`result == Broadcast(a, b)`). Đây là nơi **duy nhất** tạo term `Broadcast`, nên mọi term `Broadcast` trong shape đều có đúng một guard gốc. Lý do bỏ guard ở resolve là an toàn: guard do resolve tạo ra luôn trùng với guard gốc sau khi resolve (INFERENCE từ code, được differential ở mục 6 xác nhận: tập guard cũ và mới giống hệt nhau).
3. **Cuối `compile_tree`:** duyệt trên snapshot `tuple(solver.guards)`, đồng thời khử trùng các guard giống hệt nhau sau resolve, giữ nguyên thứ tự xuất hiện đầu tiên. Guard là phép kiểm thuần nên bỏ bản lặp không đổi ngữ nghĩa, và thông báo lỗi vẫn đến từ guard đầu tiên thất bại.

Không thay đổi: `equal()`, `Runtime`, định dạng `Guard`/`Program`, API công khai.

**Ghi nhận trung thực:** bản nháp đầu dùng điều kiện `isinstance(result, Broadcast)`, nên khi `a==b` mà `a` là term Broadcast có sẵn, nó vẫn ghi thêm một guard tầm thường kiểu `(P, P)`. Bản gốc không làm vậy. Test đăng ký trước `test_repeated_subexpression` (kỳ vọng ≤ 3 guard) bắt được lỗi này (ra 4 guard). Tao sửa điều kiện, chứ không sửa kỳ vọng.

## 5. Test

`test_phase1a.py` có 10 test, kỳ vọng ghi trước khi chạy (EXPERIMENT):

| Test | Trên v07 gốc | Trên bản sửa |
|---|---|---|
| `test_resolve_is_pure` | **FAIL** | pass |
| `test_chain_guard_count_linear` (n=2…10: không trùng, ≤ n−1) | **FAIL** | pass |
| `test_balanced_tree_no_duplicates` | **FAIL** | pass |
| `test_repeated_subexpression` | **FAIL** | pass |
| `test_symbolic_matmul_equality_guard` | **FAIL** (do assert không trùng guard; phần runtime vẫn đúng) | pass |
| `test_static_shapes_have_no_guards` | pass | pass |
| `test_static_contradiction_compile_time` (3 vs 4 và ca F1) | pass | pass |
| `test_late_equality_folds_to_int` (F1b) | pass | pass |
| `test_dynamic_valid_and_invalid` (5 bộ shape hợp lệ, 1 không hợp lệ) | pass | pass |
| `test_repeated_input_runtime` | pass | pass |

Các test về ngữ nghĩa pass trên cả hai bản, đúng như dự kiến, vì chúng khẳng định hành vi phải được giữ nguyên. Log: `raw/before_new_tests_on_v07.log` (5 failures), `raw/after_full_suite.log`.

**Toàn bộ suite trên bản sửa: Ran 74 tests, OK** (64 test cũ + 10 test mới). Suite gốc trên v07: 64 OK (`raw/before_full_suite_v07.log`).

Đã kiểm 6 trường hợp yêu cầu: static (không guard, shape đúng), symbolic, broadcast hợp lệ, broadcast mâu thuẫn (lúc compile và lúc runtime), input lặp lại (`x+x`, biểu thức con lặp), shape runtime động (gồm cả chiều bằng 0).

## 6. Correctness: differential cũ / mới / NumPy (EXPERIMENT)

`scripts/differential_old_vs_new.py`, 2 seed × 3,000 chương trình ngẫu nhiên: 1–5 input, rank 1–2, chiều trộn giữa số nguyên {1,2,3} và symbolic {A,B,C,D}, phép `+ * @`, độ sâu ≤ 4. Mỗi chương trình compile được chạy 4 bộ binding ngẫu nhiên, gồm cả chiều 0 và 1.

| Chỉ số | seed 20261230 | seed 7 |
|---|---|---|
| Compile được ở cả 2 bản / cùng lỗi | 2,078 / 922 | 2,086 / 914 |
| Kết quả compile khác nhau (ok/lỗi/thông báo) | **0** | **0** |
| IR khác (dump + shape đã resolve) | **0** | **0** |
| Tập guard (unique) khác | **0** | **0** |
| Chương trình có guard trùng: cũ → mới | 634 → **0** | 624 → **0** |
| Số guard lớn nhất trong 1 chương trình: cũ → mới | 566 → 14 | 388 → 15 |
| Lượt chạy runtime (ok / lỗi) | 8,312 (6,468 / 1,844) | 8,344 (6,420 / 1,924) |
| Kết quả runtime cũ khác mới | **0** | **0** |
| Giá trị mới khác NumPy | **0** | **0** |
| Mới báo lỗi nhưng NumPy chạy được / ngược lại | 0 / 0 | 0 / 0 |

Diễn giải đúng mức: không thấy sai lệch nào trong vùng đã lấy mẫu. Đây là tìm phản ví dụ, **không phải chứng minh** tương đương trên mọi chương trình.

Probe Phase 0 chạy lại trên bản sửa (`raw/phase0_probes_on_fix.log`): E6 đổi từ **48 guard (3 unique)** thành **3 (3 unique)**. Các probe khác cho kết quả như cũ, trong đó H2 (E2) vẫn còn đúng như dự kiến vì nằm ngoài phạm vi. C sinh ra vẫn sạch ASan/UBSan.

## 7. Scaling sau khi sửa (EXPERIMENT, `raw/scaling_after.jsonl`, median 7 lần)

| n | chain: guards / unique | chain compile | chain run | balanced: guards | balanced compile |
|---|---|---|---|---|---|
| 2 | 1 / 1 | 0.07 ms | 0.03 ms | 1 | 0.10 ms |
| 8 | 7 / 7 | 0.52 ms | 0.12 ms | 7 | 0.46 ms |
| 10 | 9 / 9 | 0.69 ms | 0.16 ms | 9 | 0.61 ms |
| 12 | 11 / 11 | 0.95 ms | 0.20 ms | 11 | 0.70 ms |
| 14 | 13 / 13 | 1.34 ms | 0.27 ms | 13 | 0.92 ms |
| 32 | 31 / 31 | 5.5 ms | 0.86 ms | 31 | 2.5 ms |
| 64 | 63 / 63 | 24 ms | 2.7 ms | 63 | 5.6 ms |
| 128 | 127 / 127 | 108 ms | 12.9 ms | 127 | 12.5 ms |
| 256 | 255 / 255 | 561 ms | 66 ms | 255 | 25.8 ms |

- Số guard = **n − 1** ở mọi n và cả hai dạng cây, tức đúng bằng số phép broadcast symbolic trong biểu thức. Không còn bản trùng.
- Ở n=14: compile 25.7 s → 1.34 ms, runtime 1.79 s → 0.27 ms. Đây là số đo trên máy này, không phải ngưỡng phổ quát.

## 8. Phát hiện còn lại, ngoài phạm vi H1 (báo cáo, chưa sửa)

**R1. Dạng chuỗi vẫn tăng khoảng bậc hai, không còn theo cấp số mũ.** (EXPERIMENT + INFERENCE)
- Chain n=128 → 256: compile ×5.2, runtime ×5.1. Balanced cùng khoảng: ×2.1, gần tuyến tính.
- Profile ở n=256 (`raw/profile_after_chain256.log`): `resolve` được gọi khoảng **196k lần** (cỡ 3n²).
- Nguyên nhân (INFERENCE): shape của instruction thứ k là một term `Broadcast` lồng sâu k tầng, biểu diễn dạng cây, không chia sẻ node. Resolve, hash và so sánh mỗi term tốn O(k), nên tổng là O(n²). `Runtime.dim()` cũng đánh giá đệ quy từng guard.
- Muốn bỏ hẳn cần đổi biểu diễn term: hash-consing hoặc term có ID dạng DAG, hoặc memo hóa resolve gắn với phiên bản của solver. Đây là **thay đổi kiến trúc của solver**, đúng loại mà yêu cầu bảo dừng lại để báo trước. Tao **chưa làm**. Ở kích thước thực tế (n ≤ 64: < 25 ms) R1 không cản trở, nhưng cần owner quyết định.

**R2. Hai solver vẫn tách rời** (M5 của Phase 0). Đúng phạm vi yêu cầu, chưa hợp nhất.

**R3. H2 (frontend JSON/compact theo cấp số mũ với DAG chia sẻ) vẫn còn nguyên.** Không liên quan tới guard.

## 9. Đối chiếu tiêu chí nghiệm thu

| Tiêu chí | Kết quả | Bằng chứng |
|---|---|---|
| Không còn guard trùng trong các trường hợp đã xác định | ĐẠT | Scaling n=2…256 (unique = tổng); differential 0/4,164 chương trình compile được có trùng |
| Số constraint theo cấu trúc biểu thức, không theo cấp số mũ | ĐẠT | guards = n−1, cả chain lẫn balanced |
| 64 test cũ vẫn pass | ĐẠT | 74/74 OK |
| Regression test fail trên bản cũ, pass trên bản sửa | ĐẠT | 5 test fail trên v07, pass trên bản sửa |
| Không sai lệch correctness so với NumPy | ĐẠT trong vùng lấy mẫu | 16,656 lượt chạy, 0 sai lệch |
| Thời gian báo cáo dạng dữ liệu thực nghiệm | ĐẠT | Bảng mục 2, 7 và raw JSONL |
| Resolve không tạo constraint; không sửa list khi đang duyệt | ĐẠT | `test_resolve_is_pure`; duyệt trên snapshot |

## 10. Tái lập

```
# bản sửa: source_axiom_v07_phase1a/   (bản gốc v07 đặt ở <v07_dir>)
cd source_axiom_v07_phase1a && OPENBLAS_NUM_THREADS=1 python3 -m unittest -v          # 74 OK
cp test_phase1a.py <bản sao v07>/ && (cd <bản sao v07> && python3 -m unittest -v test_phase1a)   # 5 FAIL
python3 scripts/rootcause_instrument.py <v07_dir>
python3 scripts/differential_old_vs_new.py <v07_dir> source_axiom_v07_phase1a 3000 20261230
python3 scripts/scaling_before_after.py source_axiom_v07_phase1a after 2,4,6,8,10,12,14,16,20,32,64,128,256 7
python3 scripts/scaling_before_after.py <v07_dir> before 2,4,6,8,10 3     # n=14 mất khoảng 26 s
```

**Kết luận:** H1 đã được sửa ở nguyên nhân gốc với 3 thay đổi nhỏ trong `compiler.py`. Không có thay đổi ngữ nghĩa nào được phát hiện. Còn lại R1 (độ phức tạp bậc hai do biểu diễn term), cần owner quyết định có xử lý ở Phase 1B hay không. Trạng thái: **sẵn sàng cho kiểm định độc lập**, chưa phải đã được xác minh độc lập.
