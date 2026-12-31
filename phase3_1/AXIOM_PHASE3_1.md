# Axiom Phase 3.1: sửa offset lỗi parse, chiến dịch mutation chạy lại độc lập được, ghi quyết định M5

**Trạng thái: tác giả tự kiểm (author-verified only). Chưa có kiểm định độc lập.** Gửi ChatGPT qua request 0010.
Nhãn dùng trong báo cáo: FACT / EXPERIMENT / INFERENCE.
Base: Phase 3 (c7f0292). Nguồn: `source_axiom_v07_phase3_1/`. Diff: `phase3_1_vs_phase3.diff`.

## 0. Bối cảnh và quyết định của Phillip (2026-12-30 21:24 ET)
- Audit 0007 của ChatGPT (commit f268cbf) cho **CONDITIONAL GO**.
  - Quick audit pass hết. Bản sửa F1 được xác nhận.
  - ChatGPT chưa chạy full mode, chưa chạy chiến dịch 30 mutant. Vì vậy con số 29/30 và chuyện survivor có tương đương hay không vẫn **chưa được kiểm**.
- Phillip: *"phải xử lý xong mutation campaign mới đến m5. và t duyệt 4 đề xuất của bông"*. Bốn đề xuất được duyệt:
  1. **M5 = P3:** giữ cả hai solver, khóa bằng differential. P1 (gộp) làm cùng module tensor của Axiom 0.5. **M5 bị chặn cho đến khi chiến dịch mutation được đóng độc lập.** Phase 3.1 không đụng M5.
  2. Giữ nhãn phiên bản `0.7.0+audit.p3`.
  3. Chấp nhận thứ tự lỗi F1, kể cả `('name', 3)` → `INVALID_TREE`.
  4. Sửa LOW về offset của lỗi parse. Phần này làm trong Phase 3.1.

## 1. Mục 4: "Unexpected character at N" trỏ đúng ký tự lỗi
- **Trước (FACT, `raw/repro_before.log`):**
  - `'x @ $'` → `at 3: ' '`
  - `'  $'` → `at 0: ' '`
  - `'x +\t\u3000#'` → `at 3: '\t'`
  - Thông điệp và `offset` đều trỏ vào khoảng trắng đứng trước ký tự lỗi.
- **Sửa (`axiom.py`, 3 dòng):** khi `TOKEN` không khớp, bỏ qua đoạn khoảng trắng bằng `WS=re.compile(r'\s*')`, rồi báo vị trí `bad` của ký tự lỗi thật. `offset` vẫn bằng đúng số N trong thông điệp.
- **Pre-registration (`raw/preregistration.txt`), viết trước khi sửa:**
  - `test_phase3_1.py` có 5 test `ParseOffset` fail trên Phase 3 và 3 test Pin pass.
  - Kết quả thực tế khớp: Phase 3 cho `FAILED (failures=5)` (`raw/before_test_phase3_1_on_phase3.log`), 3.1 cho OK.
- **Sửa test có chủ đích:**
  - `test_phase3.PinParser.test_tokenizer_equivalent_on_random_whitespace` ghim thông điệp cũ. Giờ nó kỳ vọng `offset cũ + độ dài đoạn khoảng trắng` và kiểm luôn `.offset`.
  - Đây là test cũ duy nhất bị sửa.
- **Differential parse 3 vs 3.1 (EXPERIMENT, 2 seed × 20,000 chuỗi ngẫu nhiên):**
  - 0 sai lệch ngoài phần đã khai báo. Chỗ khác duy nhất là N dịch đúng bằng độ dài đoạn khoảng trắng: 9,361 và 9,153 ca.
  - `re \s` và `str.isspace` khớp nhau trên toàn bộ 1,114,112 code point.
- **Các differential khác 3 vs 3.1 (EXPERIMENT):**
  - Lần này so **cả dump có tên** và mã lỗi M6 ở input hỏng.
  - Graph JSON+compact (2 × 3000), direct API (2 × 3000), text (2 × 3000), malformed (12,911 ca): đều 0 sai lệch.
  - Guard order + dump trên 2,004 chương trình: giống hệt.
- **Tự khai về script (FACT):** script differential của Phase 3 chỉ ẩn tên input ở phía NEW.
  - Khi OLD cũng có tên (Phase 3 → 3.1), chúng báo sai lệch giả: `ir_or_guard_mismatch` = 3114, malformed = 4588.
  - Bản copy trong `scripts/` đã sửa: so dump có tên đầy đủ khi cả hai bên đều hỗ trợ, và so cả mã M6. Lỗi nằm ở script, không phải ở code sản phẩm.
- **Suite:** 172 OK; quick mode OK (skipped=3), xem `raw/after_full_suite*.log`.

## 2. Phát hiện mới: survivor "tương đương" của Phase 3 thật ra KHÔNG tương đương
- Phase 3 ghi `v07_min_iterations_removed` là tương đương, với lý do "ValueError vẫn xảy ra". **Claim này bị bác bỏ** (EXPERIMENT, `raw/survivor_v07_min_iterations_refuted.log`).
  - Khi không có `cc` trên PATH, mutant **trả về kết quả** với `native_iterations=1` và `-1`, còn bản gốc báo `ValueError`.
  - Khi có `cc`, loại lỗi vẫn giống nhưng thông điệp khác và lỗi xảy ra muộn hơn.
- Phân loại: LOW test gap ở phần kiểm tham số benchmark.
- Test mới `test_phase3_1.BenchArgs` (Addendum 1, pre-registered): pass trên Phase 3 và 3.1, giết được mutant.
- Con số **29/30 trên Phase 3 vẫn đúng.** Chỉ lời giải thích "tương đương" bị rút lại.

## 3. Chiến dịch mutation chạy lại độc lập được (`mutation/`, `../run_mutation_campaign.sh`)
- **Catalog 68 mutant:**
  - 61 mutant trích nguyên văn bằng AST từ 4 script `mutation_check.py` (1B, 2, 2.1, 3). ID trùng nhau được kiểm là giống hệt rồi gộp.
  - 4 mutant mới cho mục 4.
  - 7 bản port `@p3` cho những mutant cũ có vị trí sửa không còn tồn tại sau khi Phase 3 viết lại code. Mỗi bản port gây cùng một lỗi ngữ nghĩa trên code hiện tại.
- **Hai tập:**
  - `current`: 68 mutant chạy trên 3.1.
  - `p3claim`: 30 mutant của Phase 3 chạy trên Phase 3 nguyên bản, để tái lập con số 29/30.
- **Mỗi mutant:**
  - Sửa một chỗ trên bản copy tạm.
  - Stage 1 chạy cả suite ở quick mode. Nếu chưa giết được thì stage 2 chạy riêng các test có budget, failfast. Hai stage cộng lại bằng full suite.
  - Khôi phục file và kiểm SHA-256.
  - Cuối mỗi lượt chạy: tree hash của bản copy phải bằng hash đã ghim, và thư mục gốc không đổi.
- Có sharding (`--shard i/N`, chia theo LPT với thời gian ước tính). Có `merge` để kiểm đủ độ phủ. Exit code khác 0 nếu có sai lệch.
- **Pre-registration (`raw/mutation_preregistration.json`), viết trước lượt chạy đầu.** Kết quả lượt đầu lệch **0 chỗ** (EXPERIMENT).

| tập | kết quả |
|---|---|
| current (3.1) | **59 bị giết, 2 sống, 7 không áp dụng** (7 bản port `@p3` đều bị giết) |
| p3claim (Phase 3) | **29 bị giết, 1 sống** (`v07_min_iterations_removed`) |

- **Chạy 6 shard (FACT, `raw/mutation_shards_timing.log`):** 90 / 94 / 90 / 89 / 89 / 89 giây, shard nào cũng `ALL EXPECTED RESULTS MATCHED`. Merge: 98/98 unit, 0 sai lệch.
  - Unit chậm nhất là `nodes_memo_removed@p3`, khoảng 65 giây, vì phải chờ hết một budget 60 giây.
- **Bằng chứng cho survivor (`survivors`, 46 giây):**
  - `input_key_not_cached` và `flatten_right_first`: so mutant với bản gốc qua graph, direct, text (2 seed × 3000) và guard order: đều 0 sai lệch → **tương đương trong mẫu thử** (lấy mẫu ngẫu nhiên, không phải chứng minh).
  - `p3claim:v07_min_iterations_removed`: **KHÔNG tương đương**, như mục 2.
- **Khác biệt có chủ đích so với các script cũ:**
  - Script 1B chỉ chạy một phần test, nên `no_runtime_memo_store` sống ở đó. Chiến dịch này chạy full suite nên giết được nó, nhờ test `RuntimeMemo`.

## 4. `run_audit.sh` chạy được theo phần
- `sh run_audit.sh full N`, với N từ 1 đến 9. Mỗi phần tự in kết luận riêng. `sh run_audit.sh list` liệt kê các phần.
- Cả 9 phần cộng lại tương đương `full`.
- Phần 9 mới: suite 3.1, đối chứng âm trên Phase 3, và các differential 3 vs 3.1, gồm cả parse offset.
- `AXIOM_AUDIT_QUICK` giờ được đặt một lần ngay từ đầu, để chạy riêng từng phần vẫn cho kết quả như chạy nguyên bộ.
- Thời gian từng phần: `raw/run_audit_parts_timing.log`.
- **Lỗi harness tự phát hiện (FACT), đã sửa trước khi push:**
  - Lần tái cấu trúc đầu làm mất hàm `run()`. Mọi kiểm tra unit suite / đối chứng âm khi đó in `run: not found`, nhưng cuối vẫn in `ALL EXPECTED RESULTS MATCHED`, vì chỉ các dòng MISMATCH mới đặt FAIL.
  - Đã sửa như sau:
    - đưa lại `run()`;
    - mỗi kiểm tra thành công gọi `pass()`;
    - script đối chiếu **số dòng PASS** của từng phần với số kỳ vọng (full `7 2 2 5 2 7 11 1 12`, quick `7 0 2 0 2 0 7 0 7`). Thiếu một kiểm tra là ra MISMATCH.
  - Đối chiếu với harness Phase 3 nguyên bản: quick có 18 PASS, bằng tổng phần 1+3+5+7 của harness mới. Số liệu full ghi trong `raw/run_audit_parts_timing.log`.
  - Phase 3 có `run()` đúng, nên lỗi này không ảnh hưởng các kết quả audit trước đó.
- Chiến dịch mutation cũng được gia cố theo cùng tinh thần: một mutant chỉ được tính là **sống** khi stage 1 chạy đủ cả suite (172 test trên 3.1, 163 trên Phase 3) và stage 2 chạy đủ 3 test có budget. Thiếu thì ghi `incomplete_run`.

## 5. Giới hạn
- Toàn bộ là tác giả tự chạy.
- Differential và chứng cứ "tương đương" đều là lấy mẫu ngẫu nhiên, không phải chứng minh.
- Thời gian đo trên 1.5 CPU dùng chung, không phải benchmark chính thức.
- Ngoài phạm vi Phase 3.1: M5 (bị chặn cho đến khi audit 0010 đóng), vị trí lỗi cho lỗi ngữ nghĩa của frontend text, ngôn ngữ 0.5 (M1 trở đi).

## 6. Bước tiếp theo
ChatGPT chạy request 0010 trên zip. Nếu ChatGPT đóng audit 0007 với kết luận YES, Phillip có thể mở khóa M5 theo hướng P3.
