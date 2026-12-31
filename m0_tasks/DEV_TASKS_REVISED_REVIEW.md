# Duyệt bản sửa 30 bài dev (0013, ChatGPT) — Bông, 2026-12-31

**Nguồn:** `responses/0013-dev-task-revision/` (tasks_dev.json, CHANGELOG.md, reference.py). Bông chép nguyên văn từ zip bro upload (SHA-256 `11539af9…e32e`). **Bông KHÔNG mở `tasks_heldout.json`.**
**Tư cách:** Bông tự kiểm. Bông không sửa đề; đề do ChatGPT viết, bro chốt freeze.

## Đã kiểm bằng máy (FACT / EXPERIMENT)

| Kiểm | Kết quả |
|---|---|
| JSON hợp lệ, schema giữ nguyên (7 field/bài, test có `purpose`/`stdin`/`stdout`) | OK |
| Giữ đủ 30 ID, đúng thứ tự | OK, 30/30 |
| Test cũ còn nguyên (không mất test nào) | OK, 90/90 test cũ vẫn còn |
| Test nào cũng có `purpose` | OK, 131/131 |
| `reference.py` của ChatGPT, chạy trong sandbox không mạng, **CPython 3.12.3** | **131/131 PASS** (ChatGPT chỉ chạy 3.13.5) |
| Lời giải **độc lập** của Bông (viết từ đề, `m0_tasks/indep_oracle.py`) so với expected | **131/131 khớp** |
| Differential lời giải Bông ↔ reference ChatGPT, 3,055 input biên + ngẫu nhiên (E01, E02, E04, E05, S06, n=0…) | **0 khác biệt** |

Lưu ý: 2 lời giải độc lập khớp nhau thì đáng tin hơn 1 lời giải, nhưng vẫn **không chứng minh** đề và oracle đúng hoàn toàn (đúng ý bro: 90/90 hay 131/131 chỉ là qua bộ test hiện có).

## 10 chỗ sửa Bông đề nghị — đã vào chưa

| # | Bài | Kết quả |
|---|---|---|
| 1 | S06 | ✅ Đề rõ (chữ ASCII, đếm 1–999, không số 0 đầu, dòng rỗng hợp lệ); thêm `a03`, `3a`, `ab2`, `a2b0`, `a999` |
| 2 | E01 | ✅ `007`→`14`, `-0`→`0`, rỗng/`-`/`+5`/space/`_`→ERROR, 2 biên 32-bit |
| 3 | E04 | ✅ đủ 4 test đề nghị + `2024-02-29`, `2024-1-01`, `0000-01-01` |
| 4 | E05 | ✅ định nghĩa dòng hợp lệ, test `PEEK` sau output, bỏ cờ generics |
| 5 | D10 | ✅ “Count adjacent pairs whose status values differ.” |
| 6 | A01 | ✅ `0 ≤ n ≤ 1000` |
| 7 | T01/T03/T04/T05 | ✅ `|x| ≤ 10^6`, “tensor module is not required” |
| 8 | D07, D08 | ✅ tên là chữ/số ASCII, không space |
| 9 | A06, A07, A09 | ✅ n=0 thì dòng 2 có mặt và rỗng |
| 10 | Python chỉ stdlib | ⚠️ Mới ghi trong CHANGELOG, chưa nằm trong file đề/template prompt → phải đưa vào harness doc trước khi chạy |
| tùy chọn | D01 giữ làm bài mốc dễ; S08 hạ khó 3→2 | ✅ |

## 7 nguyên tắc của bro

| Nguyên tắc | Đánh giá |
|---|---|
| Giữ cả 30 bài | ✅ |
| Làm rõ đề mơ hồ trước khi freeze | ✅ (còn 1 lỗ nhỏ ở E01, A05 — xem dưới) |
| “007” xử lý ở tầng lexical, không né | ✅ E01, E05 nhận số 0 đầu; spec 0.5.1 `parse_int("007") = 7` |
| Test biên có chủ đích | ✅ phần lớn; ⚠️ E02 có test trùng, nhãn purpose của 90 test cũ là nhãn chung |
| Held-out niêm phong, không dùng | ✅ theo lời ChatGPT; Bông không mở |
| Oracle pass ≠ đề đúng | Bông đã thêm lời giải độc lập + differential (bảng trên) |
| Python chỉ stdlib | ⚠️ xem mục 10 |

**S06 vẫn cấm số 0 đầu** (`a03`→ERROR). ChatGPT giải thích: để mã hóa có một dạng chuẩn duy nhất, không phải để né điểm yếu ngôn ngữ nào. Bông thấy **chấp nhận được**: đây là luật của đề mà hai bên đều phải tự kiểm. Python `int("03")` cũng nhận, nên Python cũng phải tự chặn. Không phải sửa đề để tránh `parse_int`. Bro quyết.

## Còn lại (đều nhỏ)

| Mức | Bài | Vấn đề | Đề nghị |
|---|---|---|---|
| LOW | E02 | Test mới “truncation toward zero” trùng y hệt test chính (`-7 3`→`-2`) → không thêm coverage | Thay bằng `7 -2`→`-3` hoặc `-2147483648 -1`→`2147483648` (kèm 1 câu: output có thể vượt 32-bit) |
| LOW | E01 | “magnitude may exceed 32-bit range” nhưng không giới hạn độ dài dòng; không có test số 20 chữ số | Giới hạn ≤ 20 ký tự + test `99999999999999999999`→ERROR. Đây là bẫy công bằng có chủ đích: Python có bigint, Axiom Int 64-bit trả `Err("Int out of range")` |
| LOW | A05 | Không nói n=0 có được không / dòng 2 thế nào (A06/A07/A09 thì đã ghi) | Ghi `n ≥ 1` hoặc thêm câu “n=0 thì dòng 2 rỗng” + test |
| LOW | (chung) | `purpose` của 90 test cũ là nhãn theo vị trí, có chỗ sai nghĩa (E01 `x` ghi “empty, degenerate…”, E04 `1900-02-29` cũng vậy) | Sửa nhãn cho đúng; không ảnh hưởng chấm điểm |
| LOW | CHANGELOG | A10, E02 ghi “Unchanged” nhưng đều thêm 1 test | Sửa changelog |

## Khuyến nghị của Bông

**Freeze sau một lượt sửa rất nhỏ (0013b) do ChatGPT làm:** E02 thay test trùng, E01 giới hạn độ dài + test 20 chữ số, A05 n=0, sửa nhãn purpose + changelog, đưa “Python chỉ stdlib” vào template. Lượt này không đụng bài nào khác và không cần đổi expected của test cũ.

Phương án khác: bro freeze ngay bây giờ, ghi 5 lỗi LOW trên vào danh sách known issues. Cách này chấp nhận được, vì không lỗi nào làm sai chấm điểm hiện tại. Nhưng E01 thiếu test 20 chữ số là đúng chỗ Axiom và Python khác nhau, nên Bông nghiêng về sửa trước.
