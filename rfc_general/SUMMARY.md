# Axiom General RFC v0.1: tóm tắt 1 trang (DRAFT)

**Bối cảnh:** Ngày 2026-12-30 bro chọn mở rộng Axiom từ DSL tensor (add/mul/matmul) thành ngôn ngữ tổng quát. RFC này mới là bản thiết kế để bro duyệt; **chưa có dòng code ngôn ngữ nào**.

**Câu hỏi sống còn:** Một ngôn ngữ mới không có dữ liệu huấn luyện, trong khi model đã thấy hàng tỉ dòng Python. Axiom chỉ có ý nghĩa nếu nó giúp AI ra kết quả đúng nhanh hơn, rẻ hơn hoặc đúng hơn Python. Đây là **giả thuyết H-AI**, phải đo và **dám kết luận nếu thua**. Hệ quả thiết kế: spec cốt lõi phải đủ ngắn để nhét vừa prompt (mục tiêu ≤ khoảng 3.000 từ).

**"AI-native" cụ thể (8 tính chất, mỗi cái có cách đo):** một dạng chuẩn duy nhất và formatter; graph JSON là nguồn hạng nhất, round-trip với text; ghi kiểu tường minh ở ranh giới hàm; lỗi có mã ổn định, node ID và bản JSON; lõi nhỏ, trực giao; không có trạng thái ẩn, không ép kiểu ngầm, effect tường minh; kiểm chứng rẻ (interpreter, `test` block); tất định.

**Lõi v0.1:** `Int/Float/Bool/String/Unit`, `Array`, record, tagged union, `Option`, `Result`, hàm có đệ quy và closure, `let` immutable, `if` dạng biểu thức, `match` phải phủ hết các trường hợp, `for … fold`, I/O tối thiểu (`print`, đọc stdin) chỉ trong `main !io`. Lõi tensor cũ chuyển thành module `tensor`. Kiểu tĩnh có suy luận; lỗi dùng `Result` + `?`, không có exception.

**Kiến trúc:** text và graph cùng parse về **một AST có node ID**, đi qua một typechecker và một IR (dùng lại cách lowering theo node ID và solver shape đã qua audit). **Một compiler, một solver**, nên M5 cũ được giải ngay từ thiết kế. Interpreter tham chiếu viết bằng Python trước, C backend để sau.

**Đánh giá:** 40 tác vụ nhỏ (30 dev + 10 held-out, do bên thứ ba viết hoặc duyệt), so Axiom với Python trên cùng model: tỉ lệ đúng lần đầu và sau ≤ 3 vòng sửa, token, thời gian, chi phí. Mọi trial đều được ghi, kể cả trial fail; tiêu chí thắng/thua đăng ký trước. Harness: chạy tay ChatGPT để thử nhanh, OpenAI API (key ở Secure Vault, có trần chi phí) cho bản chính thức. Cả hai cần bro duyệt.

**Milestones** (mỗi cái có cổng ChatGPT audit trên repo): M0 spec + bộ tác vụ → M1 parser/formatter/round-trip → M2 typecheck + interpreter → M3 module tensor + thử AI sơ bộ → M4 đánh giá chính thức H-AI → M5 C backend (chỉ khi M4 cho thấy đáng làm).

**Bro cần chốt trước khi bắt đầu M0 (đề xuất của Bông):**
1. D1 hệ kiểu: **tĩnh + suy luận**
2. D2 interpreter: **Python**
3. D3 cú pháp: **gần Python/Gleam, dùng `{}`, không phụ thuộc thụt lề**
4. D4 miền đầu tiên: **script tổng quát + module tensor**
5. D5 harness: **chạy tay ở M3, API có trần chi phí ở M4**
6. D6 license/visibility (repo đang public, chưa có license): **quyết định kinh doanh của bro**

Thêm D7–D10 (vòng lặp, cách đánh dấu effect, ai viết tác vụ, tên/phiên bản) có thể chốt sau. Chi tiết: `AXIOM_GENERAL_RFC_v0.1.md`.
