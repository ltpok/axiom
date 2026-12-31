# Axiom 0.5 — Spec bản sửa 0.5.1 (BRO ĐÃ DUYỆT 2026-12-31 13:17, KÈM ĐIỀU KIỆN)

Gửi bro. ChatGPT audit spec 0.5 (phiếu 0009) và kết luận **NO-GO cho M1**: có 3 lỗi HIGH, 3 MEDIUM, 1 LOW. Thư mục này là bản sửa 0.5.1. Thư mục gốc `spec_v0.5/` giữ nguyên, không sửa chữ nào.

**Trạng thái:** bro đã duyệt `DECISIONS_0.5.1.md` lúc 2026-12-31 13:17, kèm điều kiện (ghi ở cuối file đó): một chương trình có thể có nhiều lỗi nhưng mỗi lần biên dịch chỉ báo 1 lỗi, chọn theo thứ tự ưu tiên + quy tắc duyệt AST; tài liệu Python phải tương đương về thông tin; graph 0.5.1 phải có quy tắc chuyển đổi từ 0.5.0. Mới chỉ tác giả tự kiểm; phiếu `REQUEST_0012.md` nhờ ChatGPT audit lại.

## Làm gì trước khi sửa
Bông chạy lại từng phản ví dụ của ChatGPT trên bản 0.5 gốc: **17/17 lỗi tái hiện được**, gồm 7 lỗi F1–F7, C1, C7, và 1 lỗi mới Bông tự tìm ra (N1: spec nói pattern Float là lỗi E0403, nhưng ngữ pháp lại báo E0002). Chi tiết ở `checks/REPRODUCTION_0009.md`.

## Sửa những gì (tóm tắt)
- **F1:** viết được số Int nhỏ nhất `-9223372036854775808`. Quy tắc giống Java: chỉ con số 2^63 đứng ngay sau dấu `-` mới được phép.
- **F2:** graph JSON giờ mã hóa được mọi chương trình mà parser chấp nhận, kể cả chương trình sai. Trường nào cũng phải có mặt, giá trị trống ghi rõ `null`. Thêm node `TDimVar` cho chiều tensor dạng biến (`Tensor[N, 3]`).
- **F3:** mỗi lần biên dịch lỗi chỉ báo **đúng 1 lỗi**, theo thứ tự cố định: cú pháp → tên → kiểu → effect → match → shape tensor. Hai implementation khác nhau sẽ báo cùng một mã lỗi.
- **F4:** Float làm tròn theo IEEE. Literal tràn số báo mã mới `AX-E0005`. `sqrt(-1.0)` ra NaN. `parse_float` đọc lại được `inf`/`nan`. `abs` của Int nhỏ nhất báo lỗi tràn số.
- **F5:** chỉ LF và CRLF là xuống dòng; ký tự CR đứng một mình là lỗi. Có thuật toán 4 bước để gắn comment vào cây.
- **F6:** người dùng không tự tạo được `Entry`. Thêm bảng số tham số kiểu và mã lỗi mới `AX-E0213`.
- **F7, C1, C7:** viết rõ luật gọi đuôi (tail call), thứ tự suy luận kiểu, và dạng ngữ pháp LL(2).
- **Từ phần review bộ đề:** `parse_int("007")` ra 7 (chấp nhận số 0 đứng đầu, để đọc được ngày giờ). `split("", ",")` ra `[""]`.

## Đã kiểm gì (chỉ tác giả tự kiểm)
| | 0.5.1 | 0.5 gốc |
|---|---|---|
| `python3 checks/run_checks.py` | **ALL CHECKS PASSED** (exit 0) | — |
| 107 ca kiểm cho phiếu 0009 | **107/107** | 54/107 |
| 28 ca kiểm cho điều kiện của bro (nhiều lỗi trong 1 chương trình, tài liệu Python, ...) | **28/28** | — |
| 11 ca kiểm quy tắc chuyển đổi graph 0.5.0 → 0.5.1 | **11/11** | — |

## Độ dài (đo bằng tiktoken, chỉ tokenizer OpenAI)
| | Số từ | Token o200k |
|---|---|---|
| SPEC.md 0.5 → 0.5.1 | 2.351 → **2.900** (giới hạn khoảng 3.000) | 4.205 → **5.220** |
| PYTHON_BASELINE_DOC.md (bản cho phía Python) | 2.089 | **3.951** |

## Trong thư mục có gì
- `SPEC.md`, `GRAMMAR.ebnf`, `GRAPH_IR.md`, `DIAGNOSTICS.md`: spec 0.5.1.
- `DECISIONS_0.5.1.md`: bảng quyết định (đã duyệt, kèm điều kiện). `CHANGELOG_0.5.1.md`: danh sách thay đổi.
- `DECISIONS.md`, `AUDIT_REQUEST_0009.md`: giữ nguyên để làm lịch sử.
- `EXAMPLES/`: 18 chương trình đúng và 28 chương trình sai. Mới thêm: 17, 18, e19–e28.
- `checks/`: parser tham chiếu mới, bộ kiểm graph, 107 ca kiểm, nhật ký tái hiện lỗi `REPRODUCTION_0009.md`, kết quả `CHECKS.md`.
- `PYTHON_BASELINE_DOC.md` + `BASELINE_PARITY_CHECKLIST.md`: tài liệu cho phía Python và bảng đối chiếu từng mục.
- `REQUEST_0012.md`: phiếu nhờ ChatGPT audit lại (bản trong repo ở `requests/0012-audit-spec-0.5.1/`).
