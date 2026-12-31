# Axiom General — RFC v0.1 (DRAFT)

Trạng thái: **DRAFT, chờ Phillip duyệt.** Chưa có dòng code ngôn ngữ mới nào được viết.
Tác giả: Bông. Ngày: 2026-12-30.
Nhãn dùng trong tài liệu: **FACT** (đọc từ code, tài liệu hoặc đo được), **INFERENCE** (suy luận từ fact), **HYPOTHESIS** (giả thuyết, phải đo mới biết đúng hay sai).

Nguồn đã đọc: `v07_original/` (DESIGN.md, STRUCTURED_IR.md, COMPACT_ENCODING.md, research/AI_NATIVE_RFC.md), `phase0/AXIOM_PHASE0_AUDIT.md`, `capability_2026-12-30/CAPABILITY_ASSESSMENT.md`, cùng kết quả các Phase 1A → 2.1 đã qua audit.

---

## 0. Bối cảnh và câu hỏi cốt lõi

- **FACT:** Axiom hiện là DSL tensor có 3 phép toán (add, mul, matmul rank-2). Không có hàm, vòng lặp, rẽ nhánh, chuỗi hay I/O. Phase 0 đã kết luận nó không so được với C/Rust/Python trên tác vụ lập trình thật.
- **FACT:** Ngày 2026-12-30, owner chọn mở rộng Axiom thành ngôn ngữ tổng quát.
- **FACT:** Mục tiêu gốc (RFC 001) là *giảm thời gian và chi phí từ đề bài tới chương trình đã được kiểm chứng*, chứ không phải "ngôn ngữ đẹp hơn".
- **INFERENCE, rủi ro lớn nhất:** Một ngôn ngữ mới **không có dữ liệu huấn luyện**. Python thì model đã thấy hàng tỉ dòng. Axiom chỉ thắng nếu sự rõ ràng, chặt chẽ của ngôn ngữ bù được việc model chưa từng thấy nó. Hệ quả thiết kế: **toàn bộ spec phải nhét vừa prompt** để model học tại chỗ. Mục tiêu đề xuất: spec cốt lõi ≤ khoảng 3.000 từ tiếng Anh. Con số này là HYPOTHESIS cần đo.
- **HYPOTHESIS trung tâm (H-AI):** Trên một bộ tác vụ cố định, cùng model và cùng ngân sách, Axiom đạt *tổng thời gian tới kết quả đúng* thấp hơn Python, hoặc *tỉ lệ đúng* cao hơn. Đây là giả thuyết có thể bác bỏ. Nếu đo ra thua, dự án phải dám kết luận như vậy.

---

## 1. "AI-native" nghĩa là gì, cụ thể và đo được

Mỗi tính chất ghi kèm: lý do kỳ vọng nó giúp AI (INFERENCE hoặc HYPOTHESIS) và cách đo.

| # | Tính chất | Vì sao có thể giúp AI | Cách đo (bác bỏ được) |
|---|---|---|---|
| P1 | **Một dạng chuẩn duy nhất** (canonical form): mỗi ý chỉ có một cách viết hợp lệ chính; có formatter tất định | Ít lựa chọn thì model ít sai kiểu "đúng ý, sai cú pháp", và output dễ so sánh, dễ cache | `fmt(fmt(x)) == fmt(x)`; tỉ lệ chương trình model sinh ra đã ở dạng chuẩn; số cấu trúc cú pháp trong spec |
| P2 | **Đồ thị có cấu trúc là nguồn hạng nhất**, song song với text; round-trip text ↔ graph ở mức ngữ nghĩa | Công cụ AI sửa theo node ID thay vì vá text; chống lỗi lệch dòng | Round-trip trên 100% test và fuzz; benchmark so text với graph như format sinh mã (không giả định bên nào thắng) |
| P3 | **Hợp đồng tường minh** ở ranh giới hàm/module: kiểu tham số, kiểu trả về, shape tensor | Lỗi bị bắt tại chỗ, có vị trí rõ ràng; model sửa cục bộ được | Tỉ lệ lỗi được bắt lúc compile so với lúc chạy, trên lỗi cố ý cấy vào |
| P4 | **Diagnostics ổn định:** mã lỗi (`AX-E0123`), node ID/vị trí, giá trị expected/actual, xuất JSON | Vòng sửa của AI cần lỗi máy đọc được; mã ổn định giúp prompt sửa lỗi cũng ổn định | Số vòng sửa trung bình tới khi đúng; % lỗi có mã + vị trí; mã không đổi giữa các phiên bản |
| P5 | **Lõi nhỏ, trực giao:** ít khái niệm, không có hai cơ chế cho cùng một việc | Spec nhét vừa prompt (xem mục 0); ít bẫy | Độ dài spec (từ/token); số khái niệm; điểm kiểm tra hiểu spec của model |
| P6 | **Suy luận cục bộ:** không có trạng thái toàn cục ẩn, không có ép kiểu ngầm, không có biến đổi giá trị ngầm (immutable mặc định), effect tường minh | Model hiểu được một hàm mà không cần đọc cả chương trình | Tỉ lệ bug do tương tác không cục bộ trên bộ tác vụ; trong spec không có tính năng nào bị gắn nhãn "global" |
| P7 | **Kiểm chứng rẻ:** kiểm kiểu nhanh, có chạy thử tất định, test viết sẵn trong ngôn ngữ (`test` block), interpreter khởi động nhanh | Phase 0 cho thấy `cc -O2` (~100 ms) lấn át frontend (~µs). Vòng lặp AI cần kiểm nhanh, không cần chạy nhanh | Thời gian từ source tới "đã kiểm + đã chạy test" (ms), đo riêng cold và warm |
| P8 | **Tất định:** cùng input thì cùng output; thứ tự lặp record/map cố định; không có UB | Kết quả tái lập được, nên audit và cache được | Chạy lặp 2 lần, so output từng byte; fuzz |

**INFERENCE:** P1–P8 phần lớn là "kỹ thuật tốt" mà nhiều ngôn ngữ đã có. Cái mới thật sự của Axiom, nếu có, nằm ở: (a) P2 graph hạng nhất kèm node-ID diagnostics; (b) spec được thiết kế để nhét vừa prompt; (c) đo H-AI một cách trung thực. Không nên tuyên bố gì vượt quá ba điểm đó.

---

## 2. Prior art: nên mượn gì, tránh gì

Chỉ ghi những điều phổ biến, dễ kiểm chứng; mục nào không chắc có ghi chú.

| Ngôn ngữ | Mượn | Tránh / lưu ý |
|---|---|---|
| Python | Cú pháp quen thuộc với model (model đã thấy rất nhiều); REPL; đọc dễ | Kiểu động, ép kiểu ngầm, nhiều cách viết một việc, exception ẩn; mutable mặc định |
| Lua | Lõi rất nhỏ, dễ nhúng, spec ngắn | Kiểu động, `nil` khắp nơi, chỉ số mảng bắt đầu từ 1 (dễ gây lỗi lệch một) |
| Elm | Không có exception lúc chạy với code thuần (nói chung); thông báo lỗi compiler rất tốt; một formatter chuẩn | Hệ sinh thái hẹp; JS interop gò bó |
| Gleam | Kiểu tĩnh có suy luận, không có exception thông thường, dùng `Result`; formatter chuẩn; cú pháp gọn | Gắn với BEAM/JS; Axiom không cần các tính năng đó |
| Roc | Tách app/platform, effect đi qua platform; hướng tới lỗi compiler thân thiện | Ngôn ngữ còn non, đang thay đổi (theo hiểu biết chung, chưa kiểm lại hôm nay) |
| Dhall | Ngôn ngữ cấu hình "total" (luôn dừng); chuẩn hóa về normal form | Total quá chặt cho ngôn ngữ tổng quát |
| Unison | Code định danh bằng hash nội dung của AST, tức cấu trúc là nguồn thật | Đổi hẳn workflow, không dùng file text thông thường, khó cho công cụ phổ biến |
| MoonBit | Tự giới thiệu là thiết kế thân thiện với AI (theo tài liệu của chính họ; **chưa kiểm** họ đo hay chứng minh ra sao) | Không mượn tuyên bố khi chưa có bằng chứng |
| Mojo | Cú pháp giống Python, hướng hiệu năng hệ thống/AI | Độ phức tạp lớn; tình trạng mở nguồn từng thay đổi (**chưa kiểm** hiện trạng) |

**Đề xuất (INFERENCE):** Cú pháp gần Python/Gleam để tận dụng điều model đã biết. Ngữ nghĩa kiểu Elm/Gleam: kiểu tĩnh có suy luận, immutable, `Result` thay exception, `match` phải phủ hết các trường hợp. Từ Unison mượn ý "graph là nguồn thật" nhưng vẫn giữ file text.

---

## 3. Phạm vi lõi v0.1 đề xuất

### 3.1 Kiểu dữ liệu
- Nguyên thủy: `Int` (64-bit, tràn số là lỗi chứ không wrap ngầm), `Float` (IEEE-754 binary64), `Bool`, `String` (UTF-8, immutable), `Unit`.
- Hợp thành: `Array[T]` (immutable, chỉ số từ 0, truy cập ngoài phạm vi trả về `Option`/lỗi có mã), `Record` có tên trường cố định, **tagged union** (`type Shape = Circle(r: Float) | Rect(w: Float, h: Float)`), `Option[T]`, `Result[T, E]`, hàm `(A, B) -> C`.
- `Tensor[dtype, shape]`: chuyển phần lõi hiện tại thành **module `tensor`** của thư viện chuẩn, dùng lại solver shape đã qua audit (Phase 1A–2.1).
- Không có: `null`, ép kiểu ngầm (`1 + 1.0` là lỗi, phải viết `to_float(1) + 1.0`), kế thừa, macro, overload tùy ý.

### 3.2 Biểu thức và điều khiển
- `let x = e` (immutable). Đề xuất v0.1 **không có biến mutable**. Nếu thiếu thì thêm `var` có phạm vi cục bộ ở milestone sau, quyết định dựa trên dữ liệu.
- `if c then a else b` là biểu thức, luôn phải có `else`.
- `match` phải phủ hết các trường hợp, compiler kiểm.
- Hàm: `fn name(a: Int, b: Int) -> Int { ... }`. Có đệ quy. Có closure. Tham số và kiểu trả về **bắt buộc ghi kiểu** ở hàm top-level (P3); bên trong hàm được suy luận.
- Vòng lặp: đề xuất `for x in xs` dạng biểu thức fold, kèm `range(a, b)`. Thêm `map`/`filter`/`fold` trong thư viện chuẩn. Đệ quy đuôi được tối ưu trong interpreter. *Lựa chọn giữa fold-only và vòng lặp có biến tích lũy là quyết định D7.*

### 3.3 Effect và I/O tối thiểu
- `main` là hàm duy nhất được làm I/O: `print(s: String)`, `read_line() -> Option[String]`, `read_all() -> String`, đi qua một tham số `io` tường minh (kiểu "capability"), để hàm thuần không lén I/O được (P6). Đơn giản hơn: đánh dấu `fn main() -> Unit !io`. Chọn cách nào là quyết định D8.
- Không có file, mạng, thời gian thực hay ngẫu nhiên ở v0.1. Lý do: tất định (P8) và an toàn sandbox.

### 3.4 Kiểu tĩnh có suy luận?
**Đề xuất: CÓ, kiểu tĩnh với suy luận cục bộ (kiểu Hindley–Milner đơn giản, không có kiểu bậc cao), bắt buộc ghi chú kiểu ở ranh giới top-level.**
- INFERENCE: kiểu tĩnh biến một loạt lỗi lúc chạy thành lỗi compile có vị trí, đúng thứ vòng sửa của AI cần (P3, P4).
- INFERENCE, mặt trái: model phải viết đúng kiểu nên tỉ lệ "chạy được lần đầu" có thể giảm so với Python. Đây chính là thứ benchmark phải đo, không đoán.
- Không có generic do người dùng tự định nghĩa ở v0.1, chỉ có generic có sẵn (`Array[T]`, `Option[T]`, `Result[T,E]`). Thêm sau nếu dữ liệu cho thấy cần.

### 3.5 Mô hình lỗi
**Đề xuất: `Result[T, E]` cho lỗi dự liệu được, kèm toán tử `?` để truyền lỗi. Lỗi bất khả kháng (tràn số, hết bộ nhớ, `panic("...")` tường minh) dừng chương trình với mã chẩn đoán ổn định.**
- Không có exception bắt được. Lý do: luồng lỗi hiện ngay trong kiểu (P6).

### 3.6 Ngoài phạm vi v0.1
Module/package (để M4), concurrency, FFI, generic người dùng, trait/typeclass, mutable, GPU, tối ưu native.

### 3.7 Ví dụ minh họa (cú pháp DRAFT, chưa chốt; xem D3)
```
type Shape = Circle(r: Float) | Rect(w: Float, h: Float)

fn area(s: Shape) -> Float {
  match s {
    Circle(r) => 3.141592653589793 * r * r
    Rect(w, h) => w * h
  }
}

fn parse_int(s: String) -> Result[Int, String] { ... }   // thư viện chuẩn

fn main() -> Unit !io {
  let total = for line in read_lines() fold 0 { acc =>
    match parse_int(line) {
      Ok(n) => acc + n
      Err(_) => acc
    }
  }
  print(to_string(total))
}

test "area of unit square" { assert area(Rect(1.0, 1.0)) == 1.0 }
```

---

## 4. Kiến trúc

### 4.1 Dùng lại những gì đã qua audit (FACT: qua Phase 1A → 2.1 + audit 0001–0006)
- Lowering theo **node ID** (Phase 2): IR là danh sách node đánh số, tham chiếu lùi, CSE theo `(op, child ids)`. Dùng làm **IR chuẩn** cho ngôn ngữ mới.
- Solver shape có hash-consing và memo (Phase 1A/1B/1B.1), dùng cho module `tensor`.
- Kỷ luật diagnostics: `StructuredError` có mã + node (Phase 2.1). Mở rộng thành hệ mã `AX-Exxxx` cho toàn ngôn ngữ.
- Kỷ luật kiểm định: differential testing, mutation, `run_audit.sh` có chế độ quick, cầu nối repo ↔ ChatGPT.
- **Không dùng lại:** Graph API riêng (`axiom.py`) và solver thứ hai. M5 được giải bằng thiết kế mới: **một compiler, một solver, một IR**. Lõi tensor cũ được đóng băng làm bản tham chiếu để làm differential cho module `tensor`.

### 4.2 Đường ống (pipeline)
```
text (.ax) ──parse──┐
                    ├──> AST có node ID ──resolve names──> typecheck/infer ──> Core IR (node list)
graph (.axg JSON) ──┘                                                            │
                                                                      ┌──────────┴──────────┐
                                                               reference interpreter   (sau) C backend
                                                                   (Python)
printer: Core IR/AST ──> text chuẩn (formatter) ; AST <──> graph JSON (round-trip ngữ nghĩa)
```
- **Một nguồn sự thật:** text và graph đều parse về cùng AST có node ID ổn định. Formatter in AST ra text chuẩn (P1). Graph JSON là serialization trực tiếp của AST/Core IR (P2).
- **Interpreter tham chiếu bằng Python** chạy trước. FACT: máy này có Python 3.12, NumPy và toolchain test đã quen; khởi động nhanh hơn compile C (P7). Ngữ nghĩa được định nghĩa bởi spec cộng interpreter tham chiếu.
- **C backend để sau (M5)**, chỉ khi interpreter và spec đã ổn định; differential C so với interpreter.
- **Diagnostics:** mọi lỗi đi qua một kênh duy nhất, xuất được text cho người đọc và JSON cho máy: `{code, node_id, span, expected, actual, hint?}`; `hint` chỉ có khi chắc chắn đúng (theo RFC 001 #6).

### 4.3 Bất biến kiểm được (để audit)
1. `fmt` là idempotent; `parse(fmt(ast)) ≅ ast`.
2. `from_graph(to_graph(ast)) ≅ ast`.
3. Chạy tất định: 2 lần chạy cho output giống nhau từng byte.
4. Typecheck pass thì không có lỗi kiểu lúc chạy (soundness, chỉ kiểm bằng fuzz, **không tuyên bố đã chứng minh**).
5. Mã lỗi không bị đổi nghĩa giữa các phiên bản (có test snapshot).

---

## 5. Kế hoạch đánh giá: chứng minh hoặc bác bỏ H-AI

### 5.1 Thiết kế thí nghiệm (đăng ký trước)
- **Bộ tác vụ:** 40 tác vụ nhỏ, viết bằng tiếng Anh trung tính, chia nhóm: chuỗi/parse (10), số học/thuật toán (10), dữ liệu có cấu trúc bằng record/union (10), tensor (5), xử lý lỗi/input xấu (5). Mỗi tác vụ có bộ test ẩn gồm ca thường, ca biên và input lỗi. **Chia 30 tác vụ dev và 10 tác vụ held-out**; held-out chỉ mở một lần cho kết quả chính thức.
- **Ngôn ngữ so sánh:** Axiom vs Python, cả hai cùng có spec hoặc tài liệu trong prompt (Python nhận một đoạn hướng dẫn ngắn có độ dài tương đương). Tùy chọn thêm: Axiom-graph JSON vs Axiom-text.
- **Model:** cố định tên, phiên bản, nhiệt độ và ngân sách token; ghi đủ vào log.
- **Quy trình mỗi trial:** prompt → sinh mã → kiểm (parse/typecheck/test) → nếu fail thì đưa diagnostics vào vòng sửa, tối đa K = 3 vòng → ghi kết quả. **Mọi trial đều được ghi, kể cả trial fail** (bài học từ H3).
- **Chỉ số:** (1) tỉ lệ đúng ở lần đầu; (2) tỉ lệ đúng sau ≤ K vòng; (3) số vòng sửa; (4) token prompt và token output (dùng tokenizer của chính model hoặc số đếm usage do API trả về); (5) thời gian sinh mã; (6) thời gian kiểm; (7) tổng thời gian tới khi đúng, có xử lý dữ liệu bị cắt cụt (trial không bao giờ đúng); (8) chi phí.
- **Lặp lại:** ≥ 5 trial mỗi cặp (tác vụ, ngôn ngữ), thứ tự ngẫu nhiên có seed.
- **Thống kê:** so sánh theo cặp từng tác vụ; bootstrap khoảng tin cậy 95%; báo đủ phân phối, không chỉ trung bình.

### 5.2 Tiêu chí thành công đăng ký trước (đề xuất, owner chốt)
- **H-AI được ủng hộ** nếu trên held-out: tỉ lệ đúng sau ≤ 3 vòng của Axiom **≥ Python** (khoảng tin cậy không cho thấy Axiom thua quá 5 điểm phần trăm) **và** tổng thời gian hoặc token tới khi đúng **thấp hơn ≥ 15%**, với khoảng tin cậy không chứa 0.
- **H-AI bị bác bỏ** nếu Axiom thua rõ ở tỉ lệ đúng (khoảng tin cậy hoàn toàn dưới −5 điểm) hoặc không có lợi thế nào về thời gian/token.
- Mọi kết quả nằm giữa hai mức trên: **chưa kết luận**, ghi rõ như vậy.
- Kết quả trên 40 tác vụ nhỏ **không** chứng minh được ưu thế tổng quát. Báo cáo phải ghi rõ giới hạn này.

### 5.3 Harness LLM: các lựa chọn (cần owner duyệt)
| Lựa chọn | Tự động | Ưu | Nhược / cần duyệt |
|---|---|---|---|
| A. OpenAI API qua custom connector, key lưu ở Secure Vault | Hoàn toàn | Kiểm soát model và nhiệt độ; có số đếm token chính xác từ API; chạy được hàng trăm trial | **Tốn tiền theo token** (tách khỏi gói ChatGPT Plus); cần đặt giới hạn chi tiêu; Bông không bao giờ thấy key |
| B. Codex chạy phía bro, gửi log thô lên repo | Bán tự động | Không tốn thêm API | Khó cố định nhiệt độ/phiên bản; log phải đủ trường |
| C. Chạy tay trong ChatGPT, dán kết quả | Thủ công | Miễn phí | Chậm, ít trial, không có số đếm token, dễ lệch; chỉ đủ cho thử nghiệm sơ bộ |
| D. Tokenizer cục bộ (cài `tiktoken`) | Chỉ đếm token | Rẻ | **Cần duyệt cài đặt**; chỉ là đại diện, không đo được thời gian sinh mã |

**Đề xuất:** A cho bản đánh giá chính thức, đặt trần chi phí do bro quyết; C để thử nhanh trước ở M3. Không cài gì khi chưa được duyệt.

### 5.4 Hiểm họa với tính hợp lệ
- Bông vừa thiết kế ngôn ngữ vừa viết tác vụ. **Bộ tác vụ nên do ChatGPT hoặc bro viết hoặc duyệt** trước khi Axiom có interpreter, để tránh chọn tác vụ có lợi cho Axiom.
- Model có thể đã thấy lời giải Python. Ghi nhận như một lợi thế có thật của Python, không loại bỏ.
- Prompt Axiom dài hơn vì có spec. Token prompt **được tính vào** chi phí.

---

## 6. Milestones (mỗi milestone có cổng kiểm định độc lập)

Mỗi milestone kết thúc bằng: báo cáo, `run_audit.sh` (có quick mode), request `NNNN` trên repo, và **ChatGPT audit → GO thì mới qua milestone kế**. Trước khi bắt đầu một milestone, owner duyệt.

| M | Nội dung | Tiêu chí nghiệm thu (kiểm được) |
|---|---|---|
| **M0** | Spec v0.1 (ngữ pháp EBNF, hệ kiểu, ngữ nghĩa từng cấu trúc, danh mục mã lỗi) + 40 tác vụ (do bên thứ ba duyệt) | Spec ≤ ~3.000 từ cho phần lõi; mỗi cấu trúc có ≥ 1 ví dụ đúng và ≥ 1 ví dụ sai kèm mã lỗi; ChatGPT đọc spec rồi viết đúng ≥ 8/10 ví dụ kiểm tra (thử nghiệm sơ bộ, không phải benchmark) |
| **M1** | Lexer + parser + AST có node ID + formatter + graph JSON round-trip | Bất biến 4.3 #1, #2 đúng trên toàn bộ test và ≥ 10.000 chương trình fuzz; lỗi cú pháp có mã và vị trí; độ phức tạp parse tuyến tính (đo thang n) |
| **M2** | Resolve tên + typecheck/suy luận + interpreter tham chiếu + `test` block + I/O tối thiểu | ≥ 95% số cấu trúc trong spec có test; soundness fuzz: 0 lỗi kiểu lúc chạy trên chương trình đã typecheck; tất định 100%; mutation ≥ 85% bị test bắt |
| **M3** | Module `tensor` dùng solver cũ + thư viện chuẩn tối thiểu + diagnostics JSON + thử AI sơ bộ (lựa chọn C) | Differential `tensor` so với lõi v07 đã qua audit: 0 sai lệch; 30 tác vụ dev viết được bằng Axiom; báo cáo thử AI sơ bộ, chỉ mang tính mô tả |
| **M4** | Harness đánh giá chính thức (lựa chọn A/B) + chạy held-out + module/import cơ bản | Chạy đúng giao thức mục 5, đủ raw log; kết luận H-AI theo tiêu chí 5.2, kể cả khi kết luận là thua |
| **M5** | C backend cho tập con (Int/Float/Array/record/hàm) + cache build | Differential C so với interpreter: 0 sai lệch trên test và fuzz; ASan/UBSan sạch; đo cold/warm tách riêng; chỉ làm nếu M4 cho thấy đáng làm |

**Thứ tự ưu tiên (INFERENCE):** M4 là thứ trả lời câu hỏi của dự án. Nếu M3 sơ bộ cho thấy Axiom thua nặng, nên dừng hoặc đổi thiết kế trước khi đổ công vào M5.

---

## 7. QUYẾT ĐỊNH CẦN PHILLIP CHỐT

Bông chỉ đề xuất; Phillip quyết. Chưa chốt các mục **D1–D6** thì không bắt đầu M0.

| # | Quyết định | Lựa chọn | Đề xuất của Bông |
|---|---|---|---|
| **D1** | Hệ kiểu | (a) Tĩnh + suy luận, ghi kiểu ở top-level · (b) Động như Python · (c) Kiểu tùy chọn (gradual) | **(a)**: khớp với P3/P4 và với vòng sửa có diagnostics; benchmark sẽ đo cái giá phải trả |
| **D2** | Host của interpreter tham chiếu | (a) Python · (b) C · (c) Rust (phải cài, cần duyệt) | **(a) Python**: nhanh làm, máy có sẵn, toolchain audit đã quen; C backend để M5 |
| **D3** | Phong cách cú pháp | (a) Gần Python/Gleam: dấu `{}`, `fn`, `match`, không phụ thuộc thụt lề · (b) Thụt lề như Python · (c) S-expression/Lisp | **(a)**: quen với model nhưng không phụ thuộc thụt lề (thụt lề dễ vỡ khi AI vá text) |
| **D4** | Miền ưu tiên đầu tiên | (a) Script tổng quát (chuỗi, dữ liệu, thuật toán) có module tensor · (b) Nặng về dữ liệu/tensor · (c) Một miền hẹp cụ thể (vd. logic của salon/POS) | **(a)**: mới so công bằng với Python; tensor giữ làm module. (c) hấp dẫn về sản phẩm, nhưng nên làm sau khi ngôn ngữ đã chứng minh được giá trị |
| **D5** | Đường harness đánh giá | (a) OpenAI API + Secure Vault, có trần chi phí · (b) Codex gửi log · (c) Chạy tay ChatGPT | **(c) ở M3 để thử nhanh, (a) ở M4 cho kết quả chính thức**; bro chốt trần chi phí |
| **D6** | License và visibility (FACT: repo `ltpok/axiom` đang public, chưa có license, nghĩa là người khác xem được nhưng mặc định không có quyền dùng lại) | (a) Giữ public, chưa có license · (b) Public + MIT/Apache-2.0 · (c) Chuyển private trong lúc thiết kế | Đây là lựa chọn kinh doanh của bro. Nếu có ý định thương mại hóa thì **(c)** hoặc **(a)**; nếu muốn cộng đồng thì **(b)** |
| D7 | Vòng lặp | (a) Chỉ fold/`for … fold` + đệ quy · (b) Thêm `var` cục bộ + `while` | **(a) ở v0.1**, rồi đo xem model có vấp không; thêm (b) nếu dữ liệu cho thấy cần |
| D8 | Cách đánh dấu effect | (a) Nhãn `!io` trên hàm · (b) Tham số capability `io` · (c) Không đánh dấu | **(a)**: đơn giản, model dễ viết đúng; (b) chặt hơn nhưng dài dòng hơn |
| D9 | Ai viết bộ 40 tác vụ | (a) ChatGPT viết, Bông chỉ kiểm định dạng · (b) Bro viết hoặc duyệt · (c) Bông viết | **(a) có bro duyệt nhanh**, để tránh Bông thiên vị ngôn ngữ của chính mình |
| D10 | Tên và phiên bản | Giữ tên "Axiom", bắt đầu từ `0.5.0-general` hay `1.0-draft`? | Giữ **Axiom**, đánh số **0.5.0** (lõi tensor cũ là 0.4.x) |

---

## 8. Điều RFC này KHÔNG tuyên bố
- Không tuyên bố Axiom sẽ giúp AI nhanh hơn. Đó là H-AI, chỉ M4 trả lời được.
- Không tuyên bố hệ kiểu sound một cách hình thức; chỉ kiểm bằng fuzz.
- Không cam kết thời gian hoàn thành bất kỳ milestone nào.
- Không cài thêm công cụ, không chạy benchmark chính thức, không push RFC lên GitHub khi chưa có duyệt của owner.

---

## Quyết định đã chốt (Phillip, 2026-12-30 20:47 ET)

Phillip duyệt toàn bộ đề xuất của Bông, D6 = public + MIT:
- D1 static + suy luận kiểu, hàm top-level bắt buộc ghi kiểu · D2 interpreter Python · D3 cú pháp `{}`, không dựa vào thụt dòng · D4 scripting tổng quát + module tensor · D5 thử nhanh M3 làm tay, M4 dùng API có trần chi phí do Phillip đặt · **D6 repo public + giấy phép MIT** · D7 v0.1 chỉ fold + đệ quy · D8 hiệu ứng đánh dấu `!io` · D9 ChatGPT viết 40 bài, Phillip duyệt nhanh · D10 tên Axiom, phiên bản 0.5.0.

Trạng thái RFC: DRAFT → APPROVED FOR M0.
