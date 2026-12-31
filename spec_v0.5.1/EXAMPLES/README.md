# Examples (Axiom 0.5.0)

Valid programs: `NN_name.ax`, expected standard output `NN_name.out`, standard input `NN_name.in` when present. Expected exit code 0 for all of them. `13_tests_panic.test.out` is the expected output of `axiom test`. `01_hello.axg` is the graph JSON form of `01_hello.ax` with canonical ids.

| File | Constructs covered |
|---|---|
| 01_hello | `main`, `!io`, `print`, string literal |
| 02_arithmetic | Int truncating `/`, `%` sign, Float `/`, `to_float`, `truncate`, unary `-` |
| 03_recursion | top-level functions, `if`/`else`, recursion, tail call |
| 04_records | record type, named construction, field access, `with`, `==` on records, `sqrt` |
| 05_unions_match | union type, positional constructors, nullary variant, `match` on unions and Int literals (incl. negative), `_`, `for … fold` over Float |
| 06_recursive_union | recursive union, `reverse`, fold building a structure |
| 07_result_try | `Result`, `?`, `split`, `trim`, `get`, `unwrap_or`, `parse_int` error text, `++` on strings |
| 08_arrays_hof | `range`, `filter`, `map` (named fn, built-in fn, lambda), `sort`, `slice`, `push`, `++` on arrays, `length`, `get` out of range |
| 09_closures | function types, returning a closure, calling a call result |
| 10_strings | `chars`, `to_lower`, `contains`, `join`, `reverse`, `string_length` with `\u{…}`, `starts_with`, `ends_with`, `!`, `&&` |
| 11_stdin_sum | `main` returning `Result`, `read_lines`, `?` inside a fold body (early return), `Ok(())` |
| 12_read_line_loop | non-main `!io` function, `read_line`, `Option` match, block arm body, tail recursion through a block |
| 13_tests_panic | `test` blocks, `assert`, `panic` as any type, `min`, `max` |
| 14_tensor_provisional | `Tensor[...]` with a dimension variable, `tensor.*` (provisional, §11) |
| 15_word_count | `Map[String, Int]`, `map_empty`, `map_put`, `map_get`, `map_entries`, `map_size`, `Entry` fields, nested `for … fold`, CRLF input |
| 16_map_ops | `Map[Int, String]`, replace keeps position, `map_remove` (present and absent key), re-add goes to end, inputs unchanged, `map_keys` |

Error programs in `errors/`: each `.ax` has the expected diagnostic code in `.code`. Codes `AX-E…` exit 2 (compile time); codes `AX-R…` exit 1 (runtime). 18 files covering parsing, names, types, effects, patterns, records, `?`, maps (`e17` Float key, `e18` map equality), tensor shapes, and runtime overflow/division.
