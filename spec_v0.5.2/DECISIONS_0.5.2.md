# DECISIONS 0.5.2: ĐÃ DUYỆT (APPROVED — Phillip, 2026-12-31 15:42 ET)

> Phillip duyệt toàn bộ bảng quyết định bên dưới theo đề xuất của Bông (2026-12-31 15:42 ET, "Cho push + duyệt spec 0.5.2 + làm 0013b rồi chốt đề"). K2 (tương đương thông tin giữa PYTHON_BASELINE_DOC và spec) được giao cho ChatGPT kiểm độc lập trong request 0015.

Bông soạn ngày 2026-12-31, trả lời audit 0012 của ChatGPT (verdict NO-GO cho M1). **Đã duyệt và push cùng request 0015.** Mọi kết quả là AUTHOR-VERIFIED.
0.5.2 **không đổi ngôn ngữ**: grammar, kiểu, prelude và schema graph JSON giữ như 0.5.1. Chỉ sửa luật chẩn đoán (id nào được báo) và viết rõ hai chỗ còn mơ hồ.

## Tái hiện trước khi sửa (đã đăng ký trước)

`python3 checks/conformance_0012.py ../spec_v0.5.1`: **3/9 PASS, 6 FAIL** (FACT). Sáu phép kiểm văn bản K1×3, F7×2, C1 fail đúng như dự đoán, tức là các finding có thật trong 0.5.1. Ba phép kiểm thực nghiệm pass vì chúng chạy bằng công cụ của Bông, không phụ thuộc chữ trong spec.
Trên 0.5.2: **9/9**; toàn bộ `run_checks.py`: ALL CHECKS PASSED (107/107 + 28/28 + 11/11 + 9/9).

## Bảng quyết định (mỗi dòng một lựa chọn Bông đề xuất)

| # | Finding (0012) | Bông chọn | Lý do |
|---|---|---|---|
| 1 | **K1 HIGH**: GRAPH_IR §2 bảo báo id người gửi, DIAGNOSTICS §Order bảo báo id chuẩn → mâu thuẫn (cùng cây, node lỗi id 2 và 99) | **Chuẩn hóa id trước khi kiểm ngữ nghĩa.** Sau bước 4 (kiểm cây) đánh số lại toàn bộ theo pre-order chuẩn. Bước 5 trở đi và mọi phase sau chỉ dùng id chuẩn. Lỗi schema ở bước 1–4 (E0501/E0502/E0503) có `node_id = null`, id người gửi chỉ nằm trong message | Đúng hướng ChatGPT gợi ý. Giữ được điều kiện của bro: text và graph cho **cùng một** chẩn đoán. Không đổi định dạng file. Lỗi schema xảy ra khi chưa có cây chuẩn nên không có id chuẩn hợp lệ; `null` khớp luật sẵn có của phase 1 |
| 2 | **F3 NOT FIXED** (chính là K1) | Đóng cùng quyết định 1 | Cùng một gốc lỗi |
| 3 | **F2 PARTIAL** (mâu thuẫn id) | Đóng cùng quyết định 1; schema graph giữ "0.5.1" | Theo điều kiện "đừng núp sau cái tên": schema không đổi một byte nên không có migration mới. GRAPH_IR ghi rõ điều này |
| 4 | **F7 / C7 PARTIAL**: lambda nhận kiểu tham số kỳ vọng còn chưa biết, ví dụ `map(xs, fn(e) { e.key })` với `xs = []` | **Tham số dùng chung ẩn số đó** (một biến kiểu, use nào tới trước thì cố định nó, không bao giờ đoán). Ví dụ của ChatGPT ra **AX-E0204 tại field access `e.key`** | Không thêm mã lỗi mới, dùng lại đúng luật có sẵn (field access cần kiểu record đã biết → E0204 tại node đó). Kết quả tất định, đúng tinh thần "suy luận theo thứ tự đánh giá, eager" |
| 5 | **C1 PARTIAL**: chưa có chứng minh LL(2) | **Hạ câu LL(2) thành ghi chú tham khảo (informative), không phải luật** | Conformance không phụ thuộc cách parse: luật lỗi cú pháp là "vị trí đầu tiên mà source thôi là tiền tố của một chương trình hợp lệ", độc lập với phương pháp parse. Chứng minh LL(2) cho cả grammar tốn công mà không đổi hành vi nào. Ai muốn cứ dùng dạng left-factored |
| 6 | **F5 PARTIAL**: chưa kiểm toàn bộ vị trí comment | **Thêm thực nghiệm vét cạn theo dòng**: chèn `// probe` trước mỗi dòng và cuối mỗi dòng của mọi ví dụ. Kết quả **552/552**: giữ đúng 1 comment, nghĩa chương trình không đổi, round-trip graph đúng. Xin ChatGPT kiểm độc lập trong 0015 | Đây là bằng chứng mạnh nhất Bông tự làm được. Vẫn là công cụ của tác giả, chưa phủ comment giữa các token trên cùng một dòng (ví dụ giữa `match x` và `{` trên một dòng) |
| 7 | MEDIUM: chưa có round-trip parser/graph độc lập | Giữ nguyên là việc của ChatGPT (0015) | Bông không thể tự làm "độc lập" cho chính mình |
| 8 | K2 PARTIAL (thông tin tương đương giữa tài liệu Python và Axiom) | **Chưa quyết, để bro.** Đề xuất: khi chấm benchmark, tài liệu Axiom gồm SPEC + DIAGNOSTICS §Order, và tài liệu Python tăng tương ứng | Ngoài phạm vi vòng này. Cần bro quyết vì ảnh hưởng tiêu chí thắng đã đăng ký trước |

## Kiểm tra mới (thực nghiệm, AUTHOR-VERIFIED)

- **K1:** 40 AST ví dụ × 5 lần đánh số lại ngẫu nhiên + xáo thứ tự node = 200/200 graph cho ra cùng AST và cùng id chuẩn. Phản ví dụ của 0012: node lỗi gửi với id 2 hay id 99 đều ra AX-E0103 tại id chuẩn 4.
- **F5:** 552/552 như trên.
- Toàn bộ check cũ vẫn pass.

## Đếm (tiktoken 0.14.0, tokenizer OpenAI)

| File | Từ 0.5.2 | o200k 0.5.1 → 0.5.2 |
|---|---|---|
| SPEC.md | 2,909 (≤ 3,000 ✅) | 5,220 → 5,240 |
| GRAPH_IR.md | 2,159 | 3,721 → 3,907 |
| DIAGNOSTICS.md | 1,985 | 3,324 → 3,451 |
| PYTHON_BASELINE_DOC.md | 2,089 | 3,951 (không đổi) |

## Bro cần bấm

Duyệt 1–7 theo lựa chọn của Bông (một chạm), và cho ý kiến dòng 8 (K2). Sau khi duyệt, Bông push spec 0.5.2 và gửi `REQUEST_0015.md` cho ChatGPT.
