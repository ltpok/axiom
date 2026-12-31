# AXIOM M5-P3 — Khóa hai solver bằng differential vĩnh viễn (Bông, 2026-12-31)


**Tư cách:** AUTHOR-VERIFIED. Bông tự làm, tự kiểm. Chưa có kiểm chứng độc lập; xin ChatGPT audit qua request 0014.
**Căn cứ:** Phillip duyệt M5 = P3 (2026-12-30 21:24 ET): giữ cả hai solver, khóa bằng differential, không merge. Audit 0011 (ChatGPT): “Close audit 0007: YES. M5 may start as P3” → điều kiện mở khóa M5 đã đạt.
**Phạm vi:** không đổi code production. `axiom.py`, `compiler.py`, `compact.py`, `structured.py`, `native.py`, `benchmark_*.py` giống byte-for-byte Phase 3.1 (FACT, `cmp`). Chỉ thêm `cross_solver_lock.py` (công cụ test, production không import) và `test_m5p3.py` (7 test). Version giữ `0.7.0+audit.p3`.

## 1. Khóa kiểm cái gì

Mỗi chương trình ngẫu nhiên (cùng họ generator với các differential trước) được compile bằng **cả** `axiom.Graph` (solver A) và `compiler.Compiler` (solver B):

| Lớp | Kiểm |
|---|---|
| L1 | Cùng chấp nhận / cùng từ chối lúc compile. Mã lỗi khác nhau chỉ được phép nếu nằm trong danh sách khai báo D2 |
| L2 | Cùng số node tính toán (cả hai đều CSE theo cấu trúc) |
| L3 | **Vét cạn binding** trong miền nhỏ (mỗi biến chiều 0..3 nếu ≤3 biến, 1..3 nếu 4 biến), chạy cả hai runtime: cùng nhận/từ chối, cùng shape output, mã lỗi khác chỉ được phép theo D1 |
| L4 | Tối đa 2 binding hợp lệ mỗi chương trình: input float ngẫu nhiên, output phải **giống từng bit** |
| crash | Mọi exception không phải `AxiomError` = mismatch |

**Guard được so theo ngữ nghĩa, không so danh sách chữ.** Lý do (FACT, mục 2 S1): solver A suy luận tĩnh ít hơn B, nên danh sách guard và shape tĩnh khác nhau về hình thức. Cái phải giống là tập binding được chấp nhận, và L3 kiểm đúng điều đó (vét cạn trong miền nhỏ, không phải chứng minh cho mọi kích thước).

## 2. Khác biệt có thật giữa hai solver (FACT, tìm thấy khi khám phá)

| Mã | Khác biệt | Có nguy hiểm không | Khóa xử lý |
|---|---|---|---|
| **D1** | Cùng từ chối một binding nhưng mã lỗi khác: B thay các đẳng thức đã biết vào shape input nên báo `INPUT_MISMATCH`/`DIMENSION_BINDING` trước; A giữ shape khai báo, báo `EQUALITY_/BROADCAST_GUARD_FAILED` sau | Không: cùng từ chối | Cho phép đúng 4 cặp mã |
| **D2** | Cùng từ chối chương trình nhưng lỗi đầu tiên khác (B resolve operand broadcast sớm hơn) | Không | Cho phép đúng 2 cặp mã |
| **D3** | A **compile được** một chương trình mà B chứng minh mâu thuẫn tĩnh (ví dụ `broadcast(broadcast(3,A),3) == 1` khi A=3). A không resolve lại đẳng thức có chứa broadcast, nên để lại thành ràng buộc runtime | Không cho ra kết quả sai: runtime A từ chối mọi binding. Nhưng A báo lỗi muộn | Chỉ cho phép khi kiểm từng chương trình thấy A từ chối **toàn bộ** miền vét cạn. Chiều ngược lại (B nhận, A từ chối) không bao giờ được phép |
| **S1** | Shape tĩnh của A còn term broadcast mà B đã gập (ví dụ B ra `(2,2)`, A ra `(broadcast(broadcast(2,D),broadcast(D,2)),2)`). B còn giữ một guard tầm thường `broadcast(2,2)` | Không (L3 thấy ngữ nghĩa trùng) | Không so chữ, so qua L3 |

INFERENCE: D3 là một lý do cụ thể cho P1 về sau (hợp nhất solver khi làm module tensor 0.5).

## 3. Trình tự trung thực

1. **Khám phá** (seed 7 × 3000 bằng script nháp, rồi lock v1 với seed 7 và 20261230 × 2000) → tìm ra D1, D2, S1, D3. Danh sách cho phép **lấy từ đây**.
2. **Đăng ký trước** (`raw/preregistration.txt`), rồi chạy kiểm chứng trên **seed mới chưa từng chạy**: 101, 202, 303 × 10,000.
3. Chạy mutation trên chính khóa.

## 4. Kết quả

| Kiểm | Kết quả |
|---|---|
| Seed kiểm chứng 101 / 202 / 303 × 10,000 chương trình | **0 mismatch** cả ba (mỗi seed ~207k lượt chạy runtime, ~13k so giá trị bit-identical, ~15 s). D1 ≈ 24k lượt/seed, D2 3/7/4, D3 5/3/7 chương trình — đều qua kiểm điều kiện |
| Full suite M5-P3 | **179 OK** (172 cũ + 7 mới, gồm test thêm ở Addendum 1); quick: OK (skipped=3) |
| `run_audit.sh` part 10 | full: 4/4 PASS, 50 s; quick: 2/2 PASS, ~9 s; quick toàn bộ: 27/27 PASS, 37 s |
| Harness self-tests Phase 3.2 | vẫn 9/9 |
| Source production | byte-identical Phase 3.1; hash cây source trước/sau mutation giống nhau |

## 5. Mutation trên chính khóa (8 mutant, mỗi bên 4)

| Mutant | Khóa (3000 ct) | test_m5p3 | Suite 172 cũ |
|---|---|---|---|
| g_bcast_one_left (A bỏ luật `1` bên trái) | ✅ 134 | ✅ | ❌ **không bắt** |
| g_equal_no_conflict (A bỏ raise mâu thuẫn giá trị) | ✅ 1 | ✅ (sau addendum) | ❌ **không bắt** |
| g_evaldim_accept | ✅ | ✅ | ✅ |
| g_matmul_wrong_dim | ✅ | ✅ | ✅ |
| c_fold_one_right | ✅ | ✅ | ✅ |
| c_equal_drop_guard | ✅ | ✅ | ✅ |
| c_runtime_accept | ✅ | ✅ | ✅ |
| c_matmul_wrong_dim | ✅ | ✅ | ✅ |

**Khóa bắt 8/8**, test_m5p3 bắt 8/8. Suite cũ bắt 6/8. Như vậy khóa phủ được 2 lỗi bên solver A mà trước giờ không test nào bắt.

**Dự đoán sai, ghi lại (Addendum 1):** lần chạy đầu test_m5p3 chỉ bắt 7/8. `g_equal_no_conflict` lọt vì 600 chương trình trong test không gặp nó; khóa 3000 chương trình chỉ bắt được 1 lần qua một mã lỗi khác. Điều tra: trên `((x@p)+(x@q))`, mutant làm A compile được còn B báo `SHAPE_CONTRADICTION`. Runtime A từ chối hết, tức **luật D3 dung thứ mutant này theo thiết kế** (không ra kết quả sai, chỉ báo lỗi muộn). Bông thêm test ghim hành vi compile-time (viết **sau** lần chạy), chạy lại thì 8/8.

## 6. Giới hạn

- L3 vét cạn trong miền 0..3 / 1..3, không phải chứng minh cho mọi kích thước. Generator chỉ sinh rank 1–2, ≤5 input, độ sâu ≤4.
- Khóa không so gradient (chỉ Graph có gradient), không so dump/IR chữ (hai IR khác loại), không so thông điệp lỗi, chỉ so mã lỗi.
- D3 là chỗ yếu có chủ đích: A được phép báo lỗi muộn. Muốn hết D3 thì phải hợp nhất solver (P1), đúng kế hoạch đã duyệt.
- Mutation check chỉ 8 mutant viết tay; không chứng minh khóa bắt mọi kiểu lệch.

## 7. Cách chạy lại

```
sh run_audit.sh full 10        # suite + 3 seed × 10000 (~50 s)
sh run_audit.sh quick 10       # suite + 1 seed × 2000 (~10 s)
python3 m5_p3/scripts/lock_mutation_check.py m5_p3/source_axiom_v07_m5p3 3000 101   # 8 mutant, vài phút
```
