# Axiom 0.5.0 — Spec M0 (ĐÃ DUYỆT, chờ audit độc lập)

Gửi bro. Đây là spec ngôn ngữ tổng quát, viết theo RFC đã duyệt (D1–D10, public + MIT). Ngày 30/12/2026 lúc 20:58 bro đã duyệt cả 16 câu Q1–Q16 theo đề xuất của Bông. Spec viết bằng tiếng Anh vì sẽ dán thẳng vào prompt cho AI đọc.

**Trạng thái:** thiết kế đã được bro duyệt, **sẵn sàng cho audit** (phiếu `AUDIT_REQUEST_0009.md` gửi ChatGPT). Mới chỉ tác giả tự kiểm, **chưa push**.

## Trong thư mục này có gì
- `SPEC.md`: phần lõi bắt buộc. Đây là phần sẽ dán vào prompt.
- `GRAMMAR.ebnf`: ngữ pháp đầy đủ. Dùng `{}`, câu lệnh kết thúc bằng `;`, xuống dòng hay thụt lề đều không có nghĩa. Thêm `Map` không cần đổi ngữ pháp.
- `GRAPH_IR.md`: dạng graph JSON có node ID, luật chuyển qua lại text ↔ graph, luật format chuẩn.
- `DIAGNOSTICS.md`: bảng mã lỗi cố định. Mã mới: `AX-E0212` khi khóa của Map không phải Int/String.
- `EXAMPLES/`: 16 chương trình đúng, mỗi bài có output mong đợi, và 18 chương trình sai, mỗi bài có mã lỗi mong đợi. Mới thêm: `15_word_count` (đếm từ từ stdin, có cả dòng CRLF), `16_map_ops`, `e17` (khóa Float), `e18` (so sánh `==` hai Map).
- `DECISIONS.md` (trước là `OPEN_QUESTIONS.md`): 16 quyết định đã chốt, kèm bảng câu hỏi gốc giữ nguyên để làm lịch sử.
- `checks/`: script tự kiểm và nhật ký kiểm tra.
- `AUDIT_REQUEST_0009.md`: phiếu nhờ ChatGPT audit spec.

## Đã thêm gì sau khi bro duyệt
- **Map (Q1):** `Map[K, V]`, khóa chỉ được là Int hoặc String, bất biến, duyệt theo thứ tự lúc thêm vào. Có 7 hàm: `map_empty`, `map_put`, `map_get` (trả `Option`), `map_remove`, `map_size`, `map_keys`, `map_entries` (trả mảng `Entry` có `.key` và `.value`). Cập nhật giá trị của khóa đã có thì khóa giữ nguyên vị trí. Xóa rồi thêm lại thì khóa chuyển xuống cuối. Map chưa có `==` ở bản 0.5. Lý do chọn đúng bộ này ghi trong `DECISIONS.md`.
- **Q11:** thêm câu "LF và CRLF đều là xuống dòng" cho `read_line` và `read_lines`.
- Các mặc định còn lại (Q2–Q9, Q12–Q14) giờ là quyết định của bản 0.5, tới M3 có dữ liệu thì xem lại. Q10 (tensor) để M3. Q15 (đề trung lập, test stdin→stdout) và Q16 (dời bài kiểm 8/10 về cuối M2) đã ghi vào.

## Độ dài (đo thật bằng tiktoken, bro đã duyệt cài)
| | Số từ | Token o200k (GPT-4o) | Token cl100k (GPT-4) |
|---|---|---|---|
| SPEC.md | 2.351 (mục tiêu ≤ 3.000) | **4.205** | 4.204 |
| SPEC.md + GRAMMAR.ebnf | 3.504 | **5.838** | 5.811 |

Tự khai: bản nháp trước tao ước SPEC khoảng 3.300 token (13.189 byte chia 4). Đo thật trên đúng bản đó ra **3.882**, tức tao ước thiếu khoảng 15%. Spec nhiều ký hiệu và code nên trung bình chỉ khoảng 3,4 byte một token. Token của Claude, Gemini và các model khác: **CHƯA ĐO** vì không có tokenizer của họ.

## Đã kiểm gì
- `python3 checks/run_checks.py` → **ALL CHECKS PASSED**: cả 34 ví dụ parse đúng như ngữ pháp mô tả, 8 chương trình "gần đúng" đều bị từ chối, 4 ca cú pháp hiểm đều được chấp nhận. Output của 2 ví dụ Map được tính lại độc lập bằng Python và khớp.
- **Chưa kiểm:** kiểu dữ liệu và kết quả chạy bằng implementation thật (M1–M2), formatter, round-trip graph, AI viết Axiom từ spec có đúng không (dời về cuối M2).
