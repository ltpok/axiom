# AXIOM — Phase 1B: Fix R1 (term representation)

Người thực hiện: Bông · 2026-12-30, 16:56–17:15 ET · Trạng thái: **AUTHOR-VERIFIED** (tự kiểm, chưa có kiểm định độc lập).
Nhãn bằng chứng: **FACT** · **EXPERIMENT** (có log trong `raw/`) · **INFERENCE** · **HYPOTHESIS**.

## 1. Phạm vi và ràng buộc

- Nền: bản Phase 1A (`phase1a/source_axiom_v07_phase1a`). Làm trên bản sao `v07_phase1b/`. Bản gốc v07 **không bị sửa** (hash từng file vẫn khớp, FACT).
- Chỉ sửa `compiler.py`: class `Broadcast`, `Solver`, và hàm `dim` trong `Runtime.run`. Thêm `test_phase1b.py`.
- **Không đụng tới:** Graph API, native, structured, compact, benchmark. Không hợp nhất compiler. **Không khóa kiến trúc H2** (theo lưu ý của bro lúc 16:59). Không cài công cụ, không timeout hay giới hạn.

## 2. Nguyên nhân R1

- **EXPERIMENT** (Phase 1A, `phase1a/raw/profile_after_chain256.log`): chain n=256 gọi `resolve` khoảng 196k lần. Số lời gọi trên 1A: chain 64/128/256 là 12,223 / 49,023 / 196,351, tăng ×4 mỗi khi n gấp đôi, tức bậc hai (`raw/resolve_call_counts.log`).
- **INFERENCE từ code, khớp số đo:** term shape `Broadcast` là cây không chia sẻ node. Mỗi lần resolve phải đi lại cả cây sâu k tầng. Hash của frozen dataclass cũng tính lại đệ quy O(k). `Runtime.dim` đánh giá lại từng guard từ gốc. Ba chỗ cộng lại cho O(n²).

## 3. Thiết kế (diff: `axiom_phase1a_to_1b.diff`, 40 dòng +/− trong `compiler.py`)

1. **Hash tính một lần:** `Broadcast.__post_init__` lưu `hash((left, right))`, đúng bằng giá trị hash dataclass mặc định. `repr` và `==` giữ nguyên (đã test).
2. **Hash-consing:** `Solver._intern(a, b)` trả về **một object duy nhất** cho mỗi cặp `(a, b)`. Term con dùng chung, nên so sánh bằng có đường tắt identity.
3. **Memo resolve, vô hiệu hóa đúng:** `_memo[term]` chỉ lưu cho term đã intern. Mỗi lớp tương đương có cờ "có lá nằm trong term nào đó" (`_in_term`).
   - Khi `equal()` làm thay đổi cách resolve của một lớp (gộp `rb` vào `ra`, hoặc gán hằng cho `ra`): nếu lớp đó có cờ thì xóa memo.
   - Khi gộp lớp, cờ được gộp theo.
   - Lớp không xuất hiện trong term nào (ví dụ chiều trong của matmul) thì không xóa memo. Đây là lý do dạng "mixed" ở mục 5 tuyến tính.
   - Lập luận đúng (INFERENCE): kết quả resolve của một term chỉ phụ thuộc vào resolve của các Dim lá. `equal()` chỉ đổi resolve của các Dim thuộc lớp vừa đổi. Nếu không lá nào thuộc lớp đó, mọi mục memo vẫn đúng. Mutation testing ở mục 4 kiểm chứng từng nhánh.
4. **Memo trong `Runtime.run`:** `dim()` nhớ kết quả theo term trong một lần chạy, nên term con dùng chung chỉ được đánh giá một lần.

Không đổi: luật broadcast, `equal()`, thứ tự và nội dung guard, IR, API, thông báo lỗi.

## 4. Test và mutation testing (EXPERIMENT)

`test_phase1b.py` có 10 test, kỳ vọng ghi trước. Độ phức tạp đo bằng **số lời gọi resolve**, không đo thời gian, nên test xác định được.

| Test | Trên Phase 1A | Trên 1B |
|---|---|---|
| `test_chain_resolve_calls_linear` (tỉ lệ n=128/64 < 2.5) | **FAIL** (4.01) | pass |
| `test_mixed_matmul_resolve_calls_linear` | **FAIL** (3.78) | pass |
| `test_terms_are_shared` | **FAIL** | pass |
| 7 test ngữ nghĩa (repr/hash/eq, vô hiệu hóa memo, mâu thuẫn sau khi đã cache, term ngoài solver, runtime chương trình mixed, cờ gộp lớp) | pass | pass |

**Toàn suite 1B: 84 tests, OK** (64 test gốc + 10 test 1A + 10 test 1B). Log: `raw/after_full_suite.log`, `raw/before_new_tests_on_phase1a.log`.

**Tự khai:**
- Bản đầu của `test_memo_invalidated_by_relevant_equalities` **sai kỳ vọng**: tao giả định `equal(E, A)` gộp A vào E, nhưng code gốc gộp E vào A. Nó fail giống hệt trên cả 1A (bản không có memo), nên lỗi nằm ở test, không phải code. Tao sửa test để ép đúng lớp cần gộp.
- Mutation check (`scripts/mutation_check.py`, `raw/mutants_1b.log`): ban đầu 2/5 mutant sống sót. Tao viết thêm 2 test cho đến khi 4/5 bị diệt:

| Mutant | Kết quả |
|---|---|
| Tắt vô hiệu hóa memo | bị diệt (3 test fail) |
| Không gộp cờ khi gộp lớp | bị diệt (`test_memoized_value_without_term_still_invalidated`) |
| Không đặt cờ khi intern | bị diệt |
| Memo cả term không intern | bị diệt (`test_external_term_folding_to_dim_not_cached_stale`) |
| Bỏ lưu memo trong Runtime | **sống**. Tương đương về ngữ nghĩa, chỉ ảnh hưởng tốc độ; được bảng scaling ở mục 5 bao phủ, không có unit test |

## 5. Correctness và scaling (EXPERIMENT)

**Differential** (`scripts/differential_old_vs_new.py`), 2 seed × 3,000 chương trình, so cả **1A ↔ 1B** và **v07 ↔ 1B**:
- Mỗi cặp, mỗi seed: 2,078 / 2,086 chương trình compile được, 8,312 / 8,344 lượt chạy.
- Sai lệch compile, IR, tập guard, kết quả runtime, giá trị so với NumPy, và lỗi một phía: **đều bằng 0**.
- Thêm (`raw/guard_order_and_dump.log`): 2,004 chương trình có **thứ tự guard và `dump()` giống từng ký tự** giữa 1A và 1B.

**Số lời gọi resolve** (`raw/resolve_call_counts.log`):

| | chain 64 | 128 | 256 | mixed 32 | 64 | 128 |
|---|---|---|---|---|---|---|
| 1A | 12,223 | 49,023 | 196,351 | 4,610 | 17,410 | 67,586 |
| 1B | 505 | 1,017 | 2,041 | 578 | 1,154 | 2,306 |

Ở 1B, tỉ lệ khi gấp đôi n đúng khoảng 2.0, tức tuyến tính.

**Thời gian** (median, container dùng chung 1.5 CPU, chỉ mang tính mô tả; `raw/scaling_1a.jsonl`, `raw/scaling_1b.jsonl`):

| Dạng, n | 1A compile / run | 1B compile / run |
|---|---|---|
| chain 128 | 109 ms / 13 ms | 7.4 ms / 1.6 ms |
| chain 256 | 539 ms / 66 ms | 16 ms / 3.2 ms |
| chain 512 | (không chạy) | 38 ms / 6.5 ms |
| balanced 256 | 26 ms / 4.9 ms | 12 ms / 3.3 ms |
| mixed 256 | 759 ms / 102 ms | 37 ms / 7.2 ms |

Guard = n−1 (chain, balanced) và n (mixed), không trùng ở mọi n. Mixed n=512 dừng ở lỗi parser có sẵn `AxiomError('Expression nesting limit exceeded')`, giống hệt trên 1A (log thô: `raw/scaling_1b_raw.log`).

Probe Phase 0 trên 1B (`raw/phase0_probes_on_1b.log`): E6 cho 3 guard; C vẫn sạch ASan/UBSan; E11 512 node OK.

## 6. Liên quan tới H2 (theo lưu ý của bro)

- **EXPERIMENT:** E2 trên 1B vẫn theo cấp số mũ: 26 node mất 9.5 s, như cũ. Vậy R1 **không tự sửa H2**.
- **EXPERIMENT** (`raw/h2_profile_on_1b.log`, compact 22 node): chỉ 45 lời gọi `lower` và 134 lời gọi `resolve`, nhưng 0.638 / 0.639 s nằm trong thân `lower`, tức là hash và so sánh tuple lồng nhau ở `if t in cache`. **Solver không còn đóng góp đáng kể.**
- **INFERENCE:** cách bro đề xuất là đúng hướng. Frontend JSON/compact chỉ cần ánh xạ node theo ID (`ins[node_id]`), gọi thẳng `solver.broadcast/equal` trên shape, không dựng tuple tree. Vì shape giờ là term đã intern với hash O(1), lowering theo ID sẽ tuyến tính theo số node. Nếu R1 chưa sửa, lowering theo ID vẫn bị bậc hai trên shape sâu.
- **Tao chưa làm gì ở H2.** Chưa khóa thiết kế nào.

## 7. Còn lại (ngoài phạm vi, chưa sửa)

- **R4 (có từ trước, không phải regression):** `Program.dump()` trên chain symbolic sâu 512 bị `RecursionError` thô từ `repr` đệ quy của dataclass. Ở 1A cũng y hệt, chỉ là 1B compile nhanh nên dễ chạm tới hơn (`raw/dump_depth_check.log`). Kích thước text của `dump` vốn tăng O(n²) vì in cả term lồng nhau. Gợi ý: in term theo ID (`%t17`) thay vì lồng nhau.
- Parser vẫn giới hạn độ sâu biểu thức (F3), và hai solver vẫn tách rời (M5).
- Runtime memo không có unit test, chỉ có dữ liệu scaling.

## 8. Đối chiếu tiêu chí (theo các tiêu chí của Phase 1A)

| Tiêu chí | Kết quả |
|---|---|
| Không đổi ngữ nghĩa | ĐẠT trong vùng lấy mẫu: differential bằng 0 ở 2 cặp; thứ tự guard và `dump` giống từng ký tự |
| Constraint/công việc tăng theo cấu trúc, không bậc hai | ĐẠT: số lời gọi resolve tuyến tính (~8n) |
| Test cũ pass | ĐẠT: 84/84 |
| Regression fail trên bản trước, pass trên bản sửa | ĐẠT: 3 test fail trên 1A |
| Không cache sai | Kiểm bằng 4 mutant bị diệt, có lập luận đúng ở mục 3 |
| Thời gian là dữ liệu thực nghiệm | ĐẠT, không tuyên bố ngưỡng phổ quát |

## 9. Tái lập

```
cd source_axiom_v07_phase1b && OPENBLAS_NUM_THREADS=1 python3 -m unittest -v        # 84 OK
cp test_phase1b.py <bản 1A>/ && (cd <bản 1A> && python3 -m unittest -v test_phase1b)   # 3 FAIL
(cd source_axiom_v07_phase1b && python3 ../scripts/mutation_check.py)               # sửa compiler.py tạm thời rồi khôi phục; nên chạy trên bản sao
python3 scripts/differential_old_vs_new.py <bản 1A hoặc v07> source_axiom_v07_phase1b 3000 20261230
python3 scripts/scaling.py source_axiom_v07_phase1b after 2,8,14,32,64,128,256,512 7
python3 scripts/guard_order_and_dump.py <bản 1A> source_axiom_v07_phase1b
```

**Kết luận:** R1 đã được sửa ở biểu diễn term: intern, hash cache, memo resolve vô hiệu hóa theo lớp, memo trong runtime. Công việc giờ tuyến tính, không thấy sai lệch ngữ nghĩa. Nền đã sẵn sàng cho H2 theo hướng lowering bằng node ID. Trạng thái: **sẵn sàng cho kiểm định độc lập**.
