Status: the proposed tests have been added.
# Test review: how well do the tests guard the stub modules?

Reviewed on 17 December 2026, against `main` at the merge of pull request #6. Covers `tests/test_chunker.py`, `test_embedder.py`, `test_retriever.py`, `test_tools.py` and `test_agent.py`.

## How the review was done

The question: **if your code is wrong, will a test tell you?** A test file that passes against wrong code gives false confidence.

The method is called *mutation testing*. In AS400 terms, it's like feeding a validation program deliberately bad records to check that each one is rejected. In Alteryx terms, it's like putting rows you *know* are wrong into a workflow to check that the Test tool flags them.

1. The repository was copied to a scratch folder **outside** the repository. `chromadb` 1.5.9 and the other libraries were installed in a separate Python 3.12 virtual environment there.
2. For each module, a correct baseline version was written in the scratch folder only, and all of that module's tests were confirmed to pass against it. That code isn't in this repository or this report, and the scratch folder was deleted afterwards.
3. Then **85 deliberately wrong versions** were made, each with one mistake, and the module's test file was run against each one.
4. A wrong version is **caught** if at least one test fails, and **MISSED** if every test still passes.
5. For every MISSED case, an extra test is proposed below. Each proposed test was tried in the scratch folder: it passed against the correct baseline and failed against the wrong version it targets. **No test in the repository was changed.**

## Summary

| Module | Wrong versions tried | Caught | MISSED | Caught only by accident | Verdict |
|---|---|---|---|---|---|
| chunker | 16 | 13 | 3 | 0 | **Strong** |
| embedder | 11 | 7 | 4 | 0 | **Fair**: the default (real model) path is not tested at all |
| retriever | 21 | 15 | 6 | 2 | **Fair**, and **skipped entirely in CI** today |
| tools | 18 | 14 | 4 | 0 | **Good** for answers, **weak on the safety rule** (no `eval()`) |
| agent | 19 | 18 | 1 | 1 | **Strong** |
| **Total** | **85** | **67** | **18** | **3** | |

"Caught only by accident" means a test failed, but not the test written for that rule, or only because of something in this environment. The wrong code would pass with a slightly different test script or setup. Those cases are counted as caught but flagged, because the protection isn't reliable.

---

## Chunker (`tests/test_chunker.py`)

| Wrong behaviour | Caught by |
|---|---|
| C1. Ignores overlap: each chunk starts `chunk_size` characters after the last. | `test_splits_with_overlap`, `test_last_chunk_can_be_shorter`, `test_rules_hold_on_longer_text` |
| C2. Off by one: the step between chunks is one character too long. | `test_splits_with_overlap`, `test_last_chunk_can_be_shorter`, `test_zero_overlap`, `test_rules_hold_on_longer_text` |
| C3. Off by one: the step between chunks is one character too short. | Same four tests as C2 |
| C4. Keeps going after reaching the end, adding a last chunk that only repeats text. | `test_splits_with_overlap`, `test_last_chunk_can_be_shorter`, `test_text_exactly_chunk_size` |
| C5. Drops a final chunk that is shorter than `chunk_size`. | `test_last_chunk_can_be_shorter`, `test_rules_hold_on_longer_text` |
| C6. Returns a list holding one empty string for empty text, instead of an empty list. | `test_empty_text_gives_empty_list` |
| C7. Accepts an overlap equal to `chunk_size` (checks "greater than" instead of "greater than or equal"). | `test_rejects_overlap_not_smaller_than_size` (overlap 4 case) |
| C8. Raises `TypeError` instead of `ValueError` for bad settings. | `test_rejects_bad_chunk_size` (both cases), `test_rejects_overlap_not_smaller_than_size` (both cases) |
| C9. Accepts a negative overlap, so text between chunks is silently skipped. | **MISSED** (the rules don't mention it either) |
| C10. Checks the settings only after the empty-text shortcut, so empty text with `chunk_size` 0 returns an empty list instead of raising. | **MISSED** |
| C11. Strips spaces from the ends of each chunk. | `test_rules_hold_on_longer_text` |
| C12. Removes duplicate chunks, so repeated passages disappear. | `test_rules_hold_on_longer_text` |
| C13. Drops chunks that are only whitespace (reading "no empty chunks" too widely). | **MISSED** |
| C14. Makes every chunk full length by moving the last chunk back so it ends at the end of the text. | `test_last_chunk_can_be_shorter`, `test_rules_hold_on_longer_text` |
| C15. Returns a tuple instead of a list. | `test_splits_with_overlap`, `test_last_chunk_can_be_shorter`, `test_zero_overlap`, `test_short_text_is_one_chunk`, `test_text_exactly_chunk_size` |
| C16. Returns an empty list when the text is shorter than `chunk_size`. | `test_short_text_is_one_chunk` |

**Proposed extra tests for the MISSED cases**

- **C9: `test_rejects_negative_overlap`**: checks that an overlap below zero raises `ValueError`. *This needs a new rule in the `chunk_text` docstring first*: today the rules don't say what a negative overlap should do, so no implementation can be called wrong for accepting it.
- **C10: `test_validates_settings_even_for_empty_text`**: checks that empty text with `chunk_size` 0 still raises `ValueError`, so bad settings are reported whatever the text is.
- **C13: `test_keeps_whitespace_only_chunks`**: checks that a text with a run of spaces in the middle keeps the chunk that is all spaces. Spaces are real characters, and "no empty chunks" only rules out chunks with zero characters.

**Verdict: strong.** Every off-by-one and overlap mistake tried was caught, often by several tests. `test_rules_hold_on_longer_text` carries much of the weight: it checks sizes, the shared overlap and that gluing the chunks back together rebuilds the original text. That one check caught the subtle mistakes (C11, C12, C14). The gaps are all at the edges: the order of the checks, whitespace, and a rule the docstring doesn't yet state.

---

## Embedder (`tests/test_embedder.py`)

| Wrong behaviour | Caught by |
|---|---|
| E1. Turns each vector into a list but keeps whole numbers instead of converting them to floats. | `test_returns_lists_of_floats` |
| E2. Converts to floats but returns tuples, not lists. | `test_one_vector_per_text_in_order`, `test_returns_lists_of_floats` |
| E3. Calls `embed_fn` once per text instead of once for the whole list. | `test_calls_embed_fn_once_with_all_texts` |
| E4. Calls `embed_fn` even when the list is empty. | `test_empty_list_does_not_call_embed_fn` |
| E5. Returns the vectors in reverse order. | `test_one_vector_per_text_in_order` |
| E6. Changes the caller's list in place (strips and lower-cases each text) before embedding. | **MISSED** |
| E7. Imports `sentence_transformers` at the top of the file. | `test_module_imports_without_sentence_transformers`, once `sentence-transformers` is installed. Today, while it isn't installed, the whole test file fails to load instead. That still shows red, but less clearly. |
| E8. The default path (no `embed_fn`) loads the wrong model name. | **MISSED** |
| E9. The default path returns the model's own array type without converting it to plain lists of floats. | **MISSED** |
| E10. Silently drops blank texts, so the vectors no longer line up with the input. | **MISSED** |
| E11. Ignores `embed_fn` when one is given and always uses the real model. | `test_one_vector_per_text_in_order`, `test_returns_lists_of_floats`, `test_calls_embed_fn_once_with_all_texts` |

**Proposed extra tests for the MISSED cases**

- **E6: `test_does_not_change_callers_list`**: checks that the list passed in is exactly the same after the call, including spaces and capital letters.
- **E8 and E9: `test_default_uses_minilm_and_converts`**: puts a small fake `sentence_transformers` module in place for the length of the test, with no download. It checks that the model asked for is `all-MiniLM-L6-v2`, and that what the fake model returns comes back as plain lists of floats. This is the only way to test the default path without downloading the model.
- **E10: `test_blank_text_still_gets_a_vector`**: checks that a list with an empty string in the middle gives back the same number of vectors, in the same positions.

**Verdict: fair.** The `embed_fn` path is well guarded: order, batching, the empty list and the float conversion are all tested. But **the default path, the one that runs for real, has no test at all**, so a wrong model name or a missing conversion would only show up later, as odd search results. No test anywhere checks that the caller's list is left unchanged.

---

## Retriever (`tests/test_retriever.py`)

Run with `chromadb` 1.5.9 installed. Each run used a fresh temporary Chroma folder.

| Wrong behaviour | Caught by |
|---|---|
| R1. Uses Chroma's default distance (straight-line, "L2") instead of cosine. | **MISSED** |
| R2. Doesn't replace an existing index: adds the new chunks on top using the same ids. | `test_rebuild_replaces_old_chunks` |
| R3. Doesn't replace an existing index: updates by id, so old chunks beyond the new count survive. | `test_rebuild_replaces_old_chunks` |
| R4. Doesn't replace an existing index: gives each chunk a random id, so a rebuild stores everything twice. | `test_rebuild_replaces_old_chunks` |
| R5. Passes `k` straight to Chroma without capping it at the number of stored chunks. | **MISSED**, but harmless with Chroma 1.5.9, which caps it itself (see note) |
| R6. Off by one: returns one result more than `k`. | `test_finds_closest_chunk` |
| R7. Returns the results furthest first. | `test_results_are_closest_first`, `test_k_larger_than_chunks_returns_all`, `test_rebuild_replaces_old_chunks` |
| R8. Rejects an empty query but not one that is only spaces. | `test_empty_query_raises_value_error` (spaces case) |
| R9. No check that `k` is at least 1. | `test_k_below_one_raises_value_error` |
| R10. Searching a collection that was never built lets Chroma's own error through. | `test_search_before_build_raises_lookup_error` |
| R11. Raises `LookupError`, but the message doesn't mention `build_index`. | `test_search_before_build_raises_lookup_error` |
| R12. Searching an unbuilt collection quietly creates an empty one and returns no results. | `test_search_before_build_raises_lookup_error` |
| R13. No check for an empty chunks list. | **MISSED**, but harmless with Chroma 1.5.9, which raises its own `ValueError` (see note) |
| R14. Search ignores `collection_name` and always uses "docs". | `test_collections_are_separate` |
| R15. Both functions ignore `collection_name` and always use "docs". | `test_collections_are_separate` |
| R16. Reads `CHROMA_DIR` only once, when the file is loaded, so the tests' temporary folder is ignored and data is written to `data/chroma/` in the project folder. | **MISSED** (the tests passed, and a `data/chroma/` folder appeared in the scratch copy) |
| R17. Changes the caller's chunks list in place (sorts it) while building. | **MISSED** |
| R18. Imports `chromadb` at the top of the file. | **MISSED** |
| R19. Search ignores the `embed_fn` it was given and uses the default embedder. | Caught **only by accident**: 5 tests failed because `sentence-transformers` isn't installed. Once it is, the real model would be downloaded during the tests instead. |
| R20. Gives every chunk the same id. | 7 tests, e.g. `test_finds_closest_chunk`, `test_rebuild_replaces_old_chunks` (Chroma refuses duplicate ids) |
| R21. Stores the chunks without vectors, so Chroma embeds them with its own built-in model. | Caught **only by accident**: 8 tests failed because Chroma's built-in model couldn't load here. Where it can load, it would download a model and the results would depend on it. |

**Notes on R5 and R13.** Both mistakes are covered by Chroma itself: version 1.5.9 returns all stored items when asked for more than it has, and raises a `ValueError` when given an empty list. The existing tests (`test_k_larger_than_chunks_returns_all`, `test_build_with_no_chunks_raises_value_error`) already describe the right behaviour, so they *will* catch the mistake if a future Chroma version behaves differently. No extra test can tell the two apart today, and none is needed. If you want a clearer message than Chroma's, the optional test **`test_empty_chunks_message_mentions_chunks`** would check that the `ValueError` message mentions the word "chunks". That needs a matching sentence in the docstring first.

**Proposed extra tests for the MISSED and accidental cases**

- **R1: `test_uses_cosine_distance`**: builds an index from a short chunk and a longer chunk where the two ways of measuring distance disagree. With the letter-count fake, "a" and "aaaab" work: a query of "aaaa" is closest to "a" by direction (cosine), but closest to "aaaab" by straight-line distance. It checks that the cosine answer comes back.
- **R16: `test_writes_inside_chroma_dir`**: after building, checks that the temporary folder the test set as `CHROMA_DIR` now exists, which proves the store was written there and not in the project folder.
- **R17: `test_build_does_not_change_callers_list`**: checks that the chunks list passed in is unchanged after building.
- **R18: `test_module_imports_without_chromadb`**: the same idea as the embedder's import test. It hides `chromadb` for the length of the test and reloads the module. Put it in a test file that is **not** skipped when `chromadb` is missing, so it also runs in CI.
- **R19: `test_uses_given_embed_fn_for_build_and_search`**: passes a fake `embed_fn` that records its calls, and checks it was called once with the chunks when building and once with the query when searching.
- **R21: `test_never_uses_chromas_own_model`**: for the length of the test, makes Chroma's built-in embedding model raise an error if anything calls it. It then checks that building and searching still work. That proves your vectors were handed to Chroma, rather than Chroma working them out itself.

**Verdict: fair.** The rules spelled out in the docstring (replacing an index, `k`, the query checks, `LookupError`, collection names) are well tested, and all the "not replacing an existing index" mistakes were caught. The weak spots are in *how* the work is done, which the results alone don't show: the distance setting, where files are written, which model makes the vectors, and the import rule. Two of those were caught only because of this environment. **Most important: `tests/test_retriever.py` is skipped completely in CI today**, because `chromadb` is still commented out in `requirements.txt`. Until you uncomment it, the GitHub check gives the retriever no protection at all.

---

## Tools (`tests/test_tools.py`)

| Wrong behaviour | Caught by |
|---|---|
| T1. Calculator checks the characters, then uses `eval()` anyway. | **MISSED** |
| T2. Calculator allows `**` (power). | `test_calculator_rejects_bad_input` ("2 ** 3" case) |
| T3. Calculator uses whole-number division, so 7 / 2 gives 3. | `test_calculator_answers` ("7 / 2" case) |
| T4. Calculator drops ".0" from whole results, so 1.5 * 2 gives "3". | `test_calculator_answers` ("1.5 * 2" case) |
| T5. Calculator lets the division-by-zero error through instead of raising `ValueError`. | `test_calculator_rejects_bad_input` ("1 / 0" case) |
| T6. Calculator lets Python's syntax error through for a badly formed expression. | `test_calculator_rejects_bad_input` ("2 +" case) |
| T7. Calculator doesn't support a minus sign in front of a number. | `test_calculator_answers` ("-3 + 5" case) |
| T8. Calculator works right to left along a chain of + and -, so 8 - 2 - 1 gives 7 instead of 5. | **MISSED** |
| T9. Calculator removes all spaces first, so "2 3" is read as 23. | **MISSED** |
| T10. Calculator returns a number, not a string. | `test_calculator_answers` (5 of the 6 cases) |
| T11. Calculator ignores the order of operations and works strictly left to right. | `test_calculator_answers` ("2 + 3 * 4" case) |
| T12. Calculator rejects decimal points. | `test_calculator_answers` ("1.5 * 2" case) |
| T13. `search_documents` numbers passages from 0. | `test_search_documents_numbers_results` |
| T14. `search_documents` separates passages with one newline, not a blank line. | `test_search_documents_numbers_results` |
| T15. `search_documents` returns an empty string when nothing is found. | `test_search_documents_no_results` |
| T16. `search_documents` calls `search_fn` twice. | `test_search_documents_calls_search_fn_once` |
| T17. `search_documents` lower-cases and trims the query before searching. | **MISSED** |
| T18. `search_documents` adds a newline after the last passage. | `test_search_documents_numbers_results` |

**Proposed extra tests for the MISSED cases**

- **T1: `test_calculator_does_not_use_eval`**: for the length of the test, replaces Python's built-in `eval` with one that fails, then checks the calculator still answers "2 + 3" correctly. This turns the docstring's main safety rule into something a test checks.
- **T8: `test_calculator_works_left_to_right`**: checks "8 - 2 - 1" gives "5" and "8 / 4 / 2" gives "1.0", because subtraction and division depend on working left to right.
- **T9: `test_calculator_rejects_numbers_separated_by_space`**: checks that "2 3" raises `ValueError` instead of being read as 23.
- **T17: `test_search_documents_passes_query_unchanged`**: checks that a query with capitals and extra spaces reaches `search_fn` exactly as given.

**Verdict: good for answers, weak on safety.** Wrong answers, wrong formatting and bad input were all caught. But **the rule that matters most, "never use `eval()`", isn't tested**: a calculator that checks the characters and then calls `eval()` passes every test. The character check makes that version fairly safe in practice, but the docstring says it must not be done, and only T1's proposed test enforces it. The arithmetic tests also have no chain of subtraction or division, which is the classic place a hand-written calculator goes wrong.

---

## Agent (`tests/test_agent.py`)

| Wrong behaviour | Caught by |
|---|---|
| A1. No system message; the history starts with the question. | `test_answers_directly` |
| A2. The system message doesn't name the tools. | `test_answers_directly` |
| A3. Off by one: allows one call to the model more than `max_steps`. | `test_stops_after_max_steps`, `test_default_max_steps_is_five` |
| A4. Off by one: allows one call to the model fewer than `max_steps`. | `test_stops_after_max_steps`, `test_default_max_steps_is_five` |
| A5. An unknown tool name crashes the agent. | `test_unknown_tool_is_reported_to_model` |
| A6. The unknown-tool message doesn't name the tool. | `test_unknown_tool_is_reported_to_model` |
| A7. Tool errors aren't caught, so the agent crashes. | `test_tool_error_is_reported_to_model` |
| A8. The tool-error message leaves out the error's own text. | `test_tool_error_is_reported_to_model` |
| A9. Appends the tool's result but not the model's request. | `test_uses_calculator_once_then_answers` |
| A10. Gives the model a fresh copy of the history each step instead of the same growing list. | `test_stops_after_max_steps` |
| A11. Changes the model's reply in place (removes its "action" field) before storing it. | Caught **only by accident**: `test_stops_after_max_steps` and `test_default_max_steps_is_five` failed because they happen to reuse the same reply object. `test_uses_calculator_once_then_answers`, the test written for this, **passed**, because it compares the history with the very same object that was changed. |
| A12. The step-limit message doesn't start with "Stopped:". | `test_stops_after_max_steps`, `test_default_max_steps_is_five` |
| A13. The step-limit message says "Stopped:" but not how many steps were allowed. | **MISSED** |
| A14. Passes the whole reply to the tool instead of only its "input". | `test_uses_calculator_once_then_answers` |
| A15. Runs the tool twice. | `test_uses_calculator_once_then_answers`, `test_stops_after_max_steps` |
| A16. The question and the system message are in the wrong order. | `test_answers_directly` |
| A17. The tool message has no "name" field. | `test_uses_calculator_once_then_answers` |
| A18. Stops at the first tool error and returns it as the final answer. | `test_tool_error_is_reported_to_model` |
| A19. Changes the question (trims it and capitalises each word) before putting it in the history. | `test_answers_directly` |

**Proposed extra tests for the MISSED and accidental cases**

- **A11: `test_assistant_message_matches_reply_exactly`**: checks the stored request against a freshly written copy of the expected reply, not against the same object the fake model handed over, so a change made in place shows up.
- **A13: `test_stop_message_mentions_step_limit`**: checks that, with `max_steps` set to 3, the step-limit message contains "3". The docstring asks for the message to say that the limit was reached.

**Verdict: strong.** The scripted fake model works well: the history layout, the step limit (both off-by-one directions), unknown tools, tool errors and the "same growing list" rule were all caught. The one weakness is subtle. One test compares the history with the very object the fake model handed out, so if that object is changed, the comparison changes with it.

---

## Findings that affect more than one module

1. **The retriever tests don't run in CI yet.** With `chromadb` commented out in `requirements.txt`, the whole file is skipped on GitHub, which reports this as "1 skipped". Uncomment `chromadb` when you start `retriever.py` (the guide already says to), and the retriever's tests will start counting.
2. **No test anywhere checks that inputs are left unchanged.** Changing the caller's list was missed in both the embedder (E6) and the retriever (R17). In RPG terms, it's like a subprocedure quietly changing a parameter that was passed by reference: the caller's data is different afterwards and nothing reports it.
3. **The "how" rules are less protected than the "what" rules.** Results and errors are tested well. Rules about *how* to do the work are mostly not: no `eval()`, cosine distance, imports inside functions, write to `CHROMA_DIR`, and use the given model. They're exactly the ones a working-looking implementation can break.
4. **Some protection comes from the environment, not the tests.** R5, R13, R19 and R21 were caught, or made harmless, by Chroma's behaviour or by a library not being installed. That can change when you install `sentence-transformers` or upgrade Chroma.
5. **Small point:** `test_collections_are_separate` only checks collection "one". It doesn't search collection "two", so a mistake that affected only the second collection would get through.

## Suggested order for adding the extra tests

Add each one when you reach that module, before writing its code:

1. Retriever: `test_module_imports_without_chromadb` (in a file that isn't skipped), `test_uses_given_embed_fn_for_build_and_search`, `test_never_uses_chromas_own_model`, `test_uses_cosine_distance`, `test_writes_inside_chroma_dir`. These close the largest gaps.
2. Tools: `test_calculator_does_not_use_eval`, then `test_calculator_works_left_to_right`.
3. Embedder: `test_default_uses_minilm_and_converts`, `test_blank_text_still_gets_a_vector`.
4. The "inputs are unchanged" tests for the embedder and the retriever.
5. The rest: the chunker edge cases, the agent's exact-copy and step-count tests, and the optional message test.
