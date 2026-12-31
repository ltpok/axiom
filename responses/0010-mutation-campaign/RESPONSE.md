# Response 0010 — independent audit

Target: `63c35e074af8c7e00c1b79938aa60bd61b7e96c0`

**Closure 0007: NO. M5 remains blocked.**

## Actual execution

- Six shards completed: 98 units, 98 distinct IDs, 0 status mismatches, 0 restore errors, 0 killer-list mismatches, 0 preregistration mismatches.
- Merge: 98/98, no missing or duplicate IDs in actual run.
- Current: 59 killed, 2 survived, 7 not applicable. Phase 3: 29 killed, 1 survived.
- Full audit parts 1–9: PASS counts 7/2/2/5/2/7/11/1/12. Quick: 25 PASS.
- Phase 3.1 suite: 172 tests OK; quick 169 executed, 3 skipped. Phase 3 negative control: 5 expected failures.
- Both target hashes independently verified against expected.json.

## Confirmed audit infrastructure defects

1. **Merge accepts duplicate units.** In a separate synthetic output directory I supplied all 98 expected IDs plus a duplicate. Merge printed run_more_than_once but still exited 0 and printed ALL MUTATION RESULTS MATCHED. The success condition omits dup.
2. **Full audit accepts stale differential JSON after failure.** On an isolated repo copy I forced both differential subprocesses in full part 2 to exit 99. The unmodified script nevertheless printed two PASS lines, MATCHED, exit 0, by reading old JSON. Delete outputs before invocation and require successful subprocess exit.
3. **Mutation runner classifies arbitrary suite crashes as kills.** Static weakness: nonzero suite return is enough to mark killed, and killed units are not required to run a complete suite. Actual runs all had named killing tests and expected counts; no actual crash was observed.
4. Quick and full write to the same result paths, overwriting evidence. Preserve distinct run directories.

## Survivors

- current:input_key_not_cached — EQUIVALENT-IN-SAMPLE; 2 seeds × 3000 graph/direct/text cases plus guard order and named dump, 0 mismatches.
- current:flatten_right_first — EQUIVALENT-IN-SAMPLE; same differential coverage, 0 mismatches.
- p3claim:v07_min_iterations_removed — NOT-EQUIVALENT. With C compiler absent, mutant returns results for native_iterations=1/-1; original raises ValueError. Current Phase 3.1 kills it through BenchArgs. This confirms correction of the old equivalence claim.

## Catalog

AST comparison with four mutation_check.py scripts: all 57 unique original IDs and exact patches present. Four new Phase 3.1 mutants and seven ports. Six ports preserve the fault; flatten_op_arity_unchecked@p3 broadens it to unknown operators too.

## Per-mutant observed verdicts

### current — survived
- flatten_right_first
- input_key_not_cached

### current — not applicable
- check_dup_names_allowed
- flatten_op_arity_unchecked
- nodes_memo_removed
- nodes_no_recursion_wrap
- nodes_right_first
- text_path_via_compile_tree
- tree_no_recursion_wrap

### current — killed
- ai_attempt_check_removed
- ai_failed_trials_dropped
- ai_harness_not_excluded
- ai_oracle_b_identity
- ai_oracle_first_shape_only
- ai_runtime_abi_check_removed
- ai_tokens_status_missing
- check_bool_allowed
- check_dup_names_allowed@p3
- check_nodes_skipped
- check_output_no_lower_bound
- check_refs_no_lower_bound
- compact_wrong_op_map
- dump_names_ignored
- error_code_default_ignored
- f1_bad_raises_in_flatten
- f1_unknown_symbol_at_visit
- f1_unknown_symbol_before_operands
- finish_not_located
- flatten_name_type_unchecked
- flatten_no_id_memo
- flatten_op_arity_unchecked@p3
- memo_noninterned
- native_empty_skips_validation
- native_k0_no_zero_fill
- native_no_void_line
- no_flag_merge
- no_flag_on_intern
- no_invalidation
- no_runtime_memo_store
- nodes_memo_removed@p3
- nodes_no_recursion_wrap@p3
- nodes_operands_swapped
- nodes_right_first@p3
- op_key_drops_op
- op_key_drops_right
- origin_overwrite
- p31_message_uses_pos
- p31_offset_attr_uses_pos
- p31_ws_not_skipped
- p31_ws_regex_single
- parse_end_not_rstripped
- parse_offset_includes_ws
- shape_repr_no_single_comma
- structured_count_not_incremented
- structured_counts_chars
- structured_ref_bound_off_by_one
- structured_surrogate_passes
- surrogate_not_caught
- term_repr_left_right_swapped
- text_path_via_compile_tree@p3
- tree_no_recursion_wrap@p3
- v07_cell_tokens_status_missing
- v07_min_iterations_removed
- v07_noise_flag_constant
- v07_parity_ignores_dump
- where_ignores_graph_flag
- where_node_not_offset
- where_overwrites_inner_location

### p3claim — survived
- v07_min_iterations_removed

### p3claim — killed
- ai_attempt_check_removed
- ai_failed_trials_dropped
- ai_harness_not_excluded
- ai_oracle_b_identity
- ai_oracle_first_shape_only
- ai_runtime_abi_check_removed
- ai_tokens_status_missing
- dump_names_ignored
- error_code_default_ignored
- f1_bad_raises_in_flatten
- f1_unknown_symbol_at_visit
- f1_unknown_symbol_before_operands
- finish_not_located
- native_empty_skips_validation
- native_k0_no_zero_fill
- native_no_void_line
- origin_overwrite
- parse_end_not_rstripped
- parse_offset_includes_ws
- shape_repr_no_single_comma
- structured_counts_chars
- structured_surrogate_passes
- term_repr_left_right_swapped
- v07_cell_tokens_status_missing
- v07_noise_flag_constant
- v07_parity_ignores_dump
- where_ignores_graph_flag
- where_node_not_offset
- where_overwrites_inner_location

## Verdict

The observed results match the author's status claims. This does not establish that the audit machinery reliably enforces its own success conditions. Fix the false-positive paths, reject duplicate IDs and crashes, preserve separate outputs, rerun clean, then reconsider closure. M5 stays locked.

Full per-mutant killing-test names and raw logs are retained in the independent evidence bundle.
