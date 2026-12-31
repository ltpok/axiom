# Review 30 dev task M0 (ChatGPT RESPONSE 0008)

**Kết luận: FREEZE SAU KHI SỬA** — sửa ~10 chỗ (phần lớn chỉ là làm rõ đề + thêm vài test biên), không có task nào phải bỏ.

> 🔒 **File held-out (`tasks_heldout.json`) KHÔNG hề được mở, đọc, grep, liệt kê hay hash.** Review này chỉ dùng `input/tasks_dev.json` (sha256 `fbab8a3b…93ba2`), `input/RESPONSE.md` và `spec_v0.5/SPEC.md`.

Nhãn: **FACT** = máy kiểm hoặc đọc thẳng từ file · **INFERENCE** = Bông tự đánh giá.

## Tóm tắt nhanh

- **FACT (máy kiểm):** 30 task, 30 id không trùng, đủ field, mỗi task đúng 3 test, có `stdin`/`stdout`, tất cả kết thúc bằng LF, ASCII hết, không có CR. Category 7/7/8/4/4 (khớp RESPONSE). Độ khó: 1 → 10 task, 2 → 13, 3 → 7. Output toàn số nguyên hoặc chữ, **không có float** → không dính bẫy format float.
- **FACT (máy kiểm):** Bông viết lời giải Python tham chiếu cho **cả 30 task** (`review_tools/ref_dev.py`) → **90/90 test khớp expected output**. Vậy là output của dev set đúng theo cách đọc tự nhiên của đề (cái này ChatGPT nói là chưa làm đủ).
- **Cần generics?** ChatGPT gắn cờ 4 (D04, D06, D08, E05). **INFERENCE của Bông: 0 task thực sự cần generics do user viết** — built-in `reverse/push/slice/get/Map` đã lo hết.
- **Cần Map?** 2 (D06, D08) là tự nhiên nhất; không task nào *bắt buộc* Map.
- **Không làm được trong Axiom 0.5:** **0**. **Làm được nhưng lấn cấn (Y-awkward):** 8 (S06, S07, E01, E04, E05, T01, T03, T05).

## Bảng task

| id | Đề hỏi gì | Category | Khó | Generics? | Map? | Axiom 0.5 làm được? |
|---|---|---|---|---|---|---|
| S01 | Đếm nguyên âm (không phân biệt hoa thường) | strings | 1 | N | N | Y (`chars` + `to_lower` + `contains("aeiou",c)`) |
| S02 | Đảo thứ tự từ | strings | 1 | N | N | Y (`split`/`reverse`/`join`) |
| S03 | Palindrome sau khi bỏ space, bỏ hoa thường | strings | 1 | N | N | Y |
| S05 | Gộp chuỗi space thành `-`, bỏ space đầu/cuối | strings | 2 | N | N | Y (`split` + `filter` khác rỗng + `join`) |
| S06 | Giải mã RLE `a3b2`, sai format → ERROR | strings | 2 | N | N | Y-awkward: không có `is_digit`/`is_alpha`, phải dùng `contains("0123…")`; thoát sớm phải dùng fold mang cờ lỗi hoặc đệ quy; **`parse_int("03")` bị Err** (leading zero) |
| S07 | Vị trí đầu tiên của substring, không có → -1 | strings | 2 | N | N | Y-awkward: không có `find`/`index_of`, phải fold qua vị trí + `slice`/`join` so sánh. Python chỉ cần `str.find` |
| S08 | Ngoặc tròn cân bằng không | strings | 3 | N | N | Y (fold với bộ đếm + cờ âm). Khó 3 là hơi cao |
| A01 | Tổng 1..n | arith | 1 | N | N | Y (công thức) |
| A02 | GCD, gcd(0,0)=0 | arith | 1 | N | N | Y (đệ quy) |
| A05 | Số lớn thứ 2 (khác nhau), không có → NONE | arith | 2 | N | N | Y (`sort` + lọc trùng) |
| A06 | Xoay trái list k bước | arith | 2 | N | N | Y (`slice` + `++`, cẩn thận n=0 khi `k % n`) |
| A07 | Độ dài đoạn tăng chặt liên tiếp dài nhất | arith | 2 | N | N | Y (fold mang state) |
| A09 | Đếm cặp i<j có tổng = target | arith | 3 | N | N (có thể dùng) | Y (fold lồng nhau, n≤1000 → ~500k vòng) |
| A10 | Median dưới sau khi sort | arith | 3 | N | N | Y (`sort` + `get`) |
| D01 | Record x,y → in tổng | records | 1 | N | N | Y (trivial, không thật sự cần record) |
| D03 | Cộng n amount | records | 1 | N | N | Y (trivial) |
| D04 | In tên theo thứ tự ngược | records | 2 | N (ChatGPT: Y) | N | Y (`reverse`) |
| D05 | Sự kiện credit/debit → số dư | records | 2 | N | N | Y (union + match — đúng chất category) |
| D06 | Group theo category, cộng value, giữ thứ tự xuất hiện | records | 2 | N (ChatGPT: Y) | **Y** | Y (Map giữ thứ tự chèn = đúng ý đề) |
| D07 | Record điểm cao nhất, hòa lấy cái đầu | records | 2 | N | N | Y |
| D08 | Merge 2 list record theo id | records | 3 | N (ChatGPT: Y) | **Y** | Y (`map_put` giữ vị trí key cũ = đúng ý đề) |
| D10 | Đếm "transition" giữa các status kề nhau | records | 3 | N | N | Y |
| T01 | Cộng 2 ma trận int | tensor | 1 | N | N | Y-awkward: không có `zip`/`xs[i]`, toàn `unwrap_or(get(...),0)` |
| T03 | Nhân ma trận int | tensor | 2 | N | N | Y-awkward (như trên, 3 vòng fold) |
| T04 | Tổng từng hàng | tensor | 2 | N | N | Y |
| T05 | Cửa sổ tổng 2×2, stride 1 | tensor | 3 | N | N | Y-awkward (4 lần `get` lồng) |
| E01 | Parse int, in gấp đôi, lỗi/tràn 32-bit → ERROR | errors | 1 | N | N | Y-awkward **nếu** cho phép leading zero (`parse_int("007")` → Err trong Axiom) |
| E02 | Chia nguyên làm tròn về 0, chia 0 → ERROR | errors | 1 | N | N | Y (Axiom `/` vốn truncate — bẫy cho Python `//`) |
| E04 | Validate ngày YYYY-MM-DD, năm nhuận | errors | 2 | N | N | Y-awkward: **`parse_int("02")`/`"0001"` bị Err** → phải tự bỏ số 0 đầu. Python có `datetime` |
| E05 | Stack PUSH/POP, lỗi → ERROR dừng | errors | 3 | N (ChatGPT: Y) | N | Y-awkward: thoát sớm khỏi fold (cờ dừng hoặc đệ quy) |

## Vấn đề

### 1. Đề mơ hồ / bẫy I/O (INFERENCE, ví dụ có máy chạy)
- **S06:** chưa nói count có được leading zero không. Đọc tự nhiên thì `a03` → `aaa` (ref Python ra vậy), nhưng Axiom `parse_int("03")` trả Err → dễ ra ERROR. Chưa nói dòng rỗng là hợp lệ (in dòng rỗng) hay ERROR. **Không giới hạn độ dài output**: `a999999999` hợp lệ theo đề → output ~1GB.
- **E01:** "decimal digits only" → `007` hợp lệ? Đọc tự nhiên là có → `14`. Axiom `parse_int` từ chối leading zero; ngược lại Python `int()` lại chấp nhận cả `" 12"`, `"+5"`, `"1_0"` → sai nếu test có. Hiện 3 test không đụng mấy ca này. Thiếu test biên: `-1073741824` → `-2147483648` (hợp lệ), `1073741824` → ERROR, dòng rỗng, `-`.
- **E04:** input_spec ngầm nói luôn đúng format → không test được format sai; thiếu tháng `00`, ngày `00`, `2023-02-29`, `2024-04-31`, `0001-01-01`.
- **E05:** "invalid operation" chưa định nghĩa (chữ thường? thiếu số? `PUSH x`? 2 space? số ngoài 32-bit?). Chưa có test ERROR xuất hiện *sau* khi đã in giá trị.
- **D10:** "count transitions" có thể hiểu là đếm cặp khác nhau (test ra 2 cho `a b b a`) hoặc đếm số *loại* chuyển. Nên viết rõ.
- **D07/D08:** chưa nói tên có chứa space không.
- **A01:** n là "signed 32-bit" nhưng câu chung lại nói "counts are at most 1000" → n tối đa bao nhiêu? Nếu n = 2147483647 thì lời giải dùng vòng lặp (`range(1, n+1)`) chết cả 2 ngôn ngữ; công thức vẫn vừa 64-bit (FACT: 2305843008139952128).
- **A06/A07/A09 với n=0:** test có dòng thứ 2 rỗng (`"0 4\n\n"`) nhưng D03/D04 n=0 thì không có dòng → nên ghi rõ trong đề. Thêm: SPEC 0.5 không nói `split("", " ")` trả gì → đây là lỗ của **spec**, không phải của task.

### 2. Thiên vị
- **Có lợi cho Python (sinh thái, chấp nhận được):** S07 (`str.find`), E04 (`datetime`), cả nhóm tensor (list comprehension + index). Đây là lợi thế thật của Python, đúng như RESPONSE nói — không nên xóa.
- **Gây thiệt cho Axiom do stdlib (không phải lỗi task):** `parse_int` không nhận leading zero → đụng S06, E01, E04. Là quyết định ngôn ngữ cho **spec 0.5.1** (vd thêm hàm parse chữ số thô, hoặc cho phép `parse_int("007")`). Dev set là để tune, nên sửa ngôn ngữ dựa vào đây là hợp lệ.
- **Có lợi cho Axiom:** E02 (Axiom `/` vốn truncate, Python `//` floor → bẫy rõ ràng nhưng đề đã nói thẳng, công bằng). D06/D08 khớp đúng ngữ nghĩa Map của Axiom — nhưng `dict` Python cũng giữ thứ tự, nên hòa.
- **Không có bias big-int / float:** FACT — output toàn int/text, mọi giá trị trong 64-bit (trừ input E01 có thể vượt, nhưng cả hai đều ra ERROR đúng).
- **Tensor:** 4 task tensor dùng số nguyên, còn module `tensor` của Axiom là float64 và còn provisional → thực tế không test module tensor, chỉ test mảng 2 chiều. Nếu model Axiom dùng `tensor.matmul` với entry 32-bit lớn → float64 mất chính xác (>2^53) → sai. Python baseline: RESPONSE nói chỉ stdlib → cần ghi rõ **không numpy** trong prompt template.
- **Tốc độ (INFERENCE):** A09 ~500k vòng trong interpreter Axiom viết bằng Python sẽ chậm hơn CPython nhiều → timeout phải đủ rộng, và đo time phải tách generate/check/run như RESPONSE đề nghị.

### 3. Độ phủ test
- 3 test/task là mỏng; hầu hết chỉ có 1 ca chính + 1 ca rỗng + 1 ca nhỏ. Thiếu: số âm (A07, A10, T*), giá trị biên 32-bit, ca lỗi ở giữa luồng (S06, E05). Với held-out thì càng quan trọng (Bông không xem được, nên bro/ChatGPT tự kiểm theo cùng tiêu chí).

### 4. Trùng / quá dễ / cân bằng
- **Trivial:** A01, D01, D03, T04. D01 ≈ D03 ≈ "cộng mấy số" — không thật sự kiểm record/union. Giữ làm mốc dễ cũng được, nhưng category "records/unions" chỉ có D05 thực sự dùng union.
- Nhãn độ khó hơi lệch: S08 (3) dễ hơn S06 (2).
- Cân bằng category OK (7/7/8/4/4). Độ khó 10/13/7 hơi nhẹ, chấp nhận cho pilot.

## Đề xuất sửa (tối thiểu, theo thứ tự quan trọng)

| # | Task | Sửa | Bông chọn |
|---|---|---|---|
| 1 | **S06** | Ghi rõ: chữ cái `a–z`/`A–Z`; count từ 1 đến 999, **không leading zero** (`a03` → ERROR); dòng rỗng → in dòng rỗng. Thêm test `a03`→`ERROR`, `3a`→`ERROR`, `ab2`→`ERROR` | Cấm leading zero = chặn output khổng lồ + quy tắc rõ, hai bên đều phải kiểm tay |
| 2 | **E01** | Ghi rõ: leading zero hợp lệ (`007`→`14`), `-0`→`0`; dòng rỗng, `-`, `+5`, có space, `_` → ERROR. Thêm test `-1073741824`→`-2147483648`, `1073741824`→`ERROR`, `007`→`14` | Giữ leading zero = bẫy đối xứng (Axiom phải tự strip, Python phải chặn `int()` dễ dãi) |
| 3 | **E04** | Thêm test `2023-02-29`→ERROR, `2024-04-31`→ERROR, `2024-00-10`→ERROR, `0001-01-01`→VALID | — |
| 4 | **E05** | Định nghĩa: dòng hợp lệ chỉ là `POP` hoặc `PUSH <int>` (1 space, int 32-bit, không `+`); mọi dòng khác là invalid. Thêm test `3\nPUSH 5\nPOP\nPEEK\n` → `5\nERROR\n`. Bỏ cờ needs_generics (hoặc giữ, nhưng report riêng) | — |
| 5 | **D10** | Đổi prompt thành: "Count adjacent pairs whose status values differ." | — |
| 6 | **A01** | Ghi rõ `0 ≤ n ≤ 1000` | Giữ đúng vai mốc dễ, tránh bài "phải biết công thức" |
| 7 | **T01/T03/T04/T05** | Giới hạn entry `|x| ≤ 10^6` (để cách dùng float/tensor vẫn chính xác); ghi rõ không cần module tensor | — |
| 8 | **D07, D08** | Ghi "names are nonempty ASCII letters/digits with no spaces" | — |
| 9 | **A06, A07, A09** | Ghi "if n = 0 the second line is present and empty" | — |
| 10 | Prompt template | Python baseline: chỉ stdlib, không numpy (RESPONSE đã ngụ ý, cần chốt thành chữ) | — |
| tùy chọn | D01 | Đổi thành task dùng union thật (vd shape `square s`/`rect w h` → tổng diện tích int) | Chỉ làm nếu bro muốn category records/unions có thực chất hơn |
| tùy chọn | S08 | Hạ khó 3 → 2 | — |

**Việc của spec (không phải task, ghi cho spec 0.5.1):** `parse_int` với leading zero; `split("", sep)` trả gì. Không cần quyết trước khi freeze task.

## Đã kiểm gì vs tự đánh giá gì
- **FACT (máy):** schema, id duy nhất, đủ field, 3 test/task, LF/ASCII/không CR, đếm category/độ khó/cờ generics, 90/90 expected output khớp lời giải Python tham chiếu, giá trị công thức A01 với n max vừa 64-bit, các ví dụ ca mơ hồ (`a03`→`aaa`, `007`→`14` theo cách đọc tự nhiên).
- **FACT (đọc SPEC):** `parse_int` chỉ nhận literal §1 → không leading zero; Int `/` truncate; không `while`/`xs[i]`/`find`/`is_digit`/`zip`; module tensor là float64.
- **INFERENCE:** cột "doable"/awkward, cần generics/Map, đánh giá bias, độ chậm A09, đề xuất sửa. Bông không viết/chạy thử lời giải Axiom thật — awkward là ước lượng theo spec.
