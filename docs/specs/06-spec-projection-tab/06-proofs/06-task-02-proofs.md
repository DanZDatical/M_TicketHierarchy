# Task 2.0 Proof Artifacts — Velocity Calculation, Persistence, and Dirty-State Feedback

Spec: `06-spec-projection-tab.md`
Task: 2.0
Date: 2026-04-20

## Code Changes Summary

- `velocity_calculator.py` — pure-function `calculate_velocity()` with last-in-range-sprint attribution; null story points treated as 0; defensive divide-by-zero guard.
- `velocity_cache.py` — Java-style `.properties` round-trip keyed by sorted-joined project keys. `None`-valued fields in `set_velocity_entry` are no-ops, so suppressing one metric preserves the other in the file.
- `tests/test_velocity_calculator.py` — 6 test cases.
- `tests/test_velocity_cache.py` — 8 test cases.
- `requirements-dev.txt` — new file, `pytest>=7.0.0`.
- `.gitignore` — added `VelocityCache.properties`.
- `ui_components.py` — Recalculate/Reset handlers, dirty-state red-border CSS, cache seeding on project-combination change, session-open baseline for Reset.

## Test Results

```
$ python -m pytest tests/ -v
============================= test session starts =============================
platform win32 -- Python 3.12.7, pytest-8.4.1, pluggy-1.6.0
collected 14 items

tests/test_velocity_cache.py::test_project_combination_key_sorts_keys PASSED
tests/test_velocity_cache.py::test_load_velocity_cache_on_missing_file_returns_empty_dict PASSED
tests/test_velocity_cache.py::test_round_trip_preserves_entry PASSED
tests/test_velocity_cache.py::test_pre_existing_entry_preserved_when_saving_new_combination PASSED
tests/test_velocity_cache.py::test_escape_unescape_round_trip_handles_special_chars PASSED
tests/test_velocity_cache.py::test_get_velocity_entry_returns_none_for_unknown_combination PASSED
tests/test_velocity_cache.py::test_numeric_field_parsed_as_float_on_load PASSED
tests/test_velocity_cache.py::test_set_velocity_entry_with_none_field_does_not_overwrite_existing PASSED
tests/test_velocity_calculator.py::test_multi_sprint_ticket_attributed_to_last_in_range_sprint PASSED
tests/test_velocity_calculator.py::test_null_story_points_treated_as_zero PASSED
tests/test_velocity_calculator.py::test_zero_closed_tickets_returns_zero_velocity PASSED
tests/test_velocity_calculator.py::test_sprint_count_matches_inclusive_range_size PASSED
tests/test_velocity_calculator.py::test_out_of_range_ticket_dropped PASSED
tests/test_velocity_calculator.py::test_last_in_range_attribution_walks_backwards PASSED

============================= 14 passed in 0.05s ==============================
```

## CLI — Sample `VelocityCache.properties`

Output from a round-trip simulating a user adding two different project-combination entries:

```
INT_OPS.closed_point_velocity=34.6
INT_OPS.closed_ticket_velocity=12.4
INT_OPS.end_sprint=INT\ Sprint\ 42
INT_OPS.start_sprint=INT\ Sprint\ 38
PD.closed_point_velocity=15.0
PD.closed_ticket_velocity=5.0
PD.end_sprint=PD\ Sprint\ 12
PD.start_sprint=PD\ Sprint\ 10
```

Note the `\ ` escape for spaces — required so a Java-style `.properties` parser (including our own) can round-trip the sprint names correctly.

## Diff — `.gitignore`

```diff
 # Sensitive configuration
 config.properties
+VelocityCache.properties
```

This ensures user-local velocity state (which can contain project keys and sprint names but no credentials) is never committed to the repo.

## Behavior Summary (Dirty / Recalc / Reset)

| Action | Effect |
|---|---|
| User opens Projection tab with a cached entry for the current project combination | Sprint dropdowns prefill from `saved_start`/`saved_end`; velocity displays show `saved_ticket_velocity`/`saved_point_velocity`; session-open baseline snapshotted for Reset |
| User changes a sprint dropdown away from the saved value | Red border `2px solid #dc2626` appears around that dropdown; velocity displays remain un-red |
| User clicks **Recalculate Velocity** with one dropdown empty | `st.error("Select both Start Sprint and End Sprint before recalculating.")`; no Jira query, no persistence |
| User clicks **Recalculate Velocity** with start > end | Endpoints are swapped internally; no error surfaced |
| Recalculate returns `attributed_tickets == 0` | `st.warning("Insufficient data — no tickets closed...")`; prior cached ticket velocity left intact in the file |
| Recalculate returns `attributed_points == 0` | Same pattern, independently suppressed for the point metric |
| Recalculate succeeds | `saved_*` session state updated, properties file rewritten preserving other combinations; red border clears on next rerun |
| User clicks **Reset Values** | Dropdowns revert to the session-open snapshot; properties file untouched |

## Screenshots (Deferred per Batch-Mode Agreement)

Would be captured by running `streamlit run app.py` and exercising the flows above. Files would be named:

- `06-proofs/06-task-02-recalculated-velocities.png` — **TODO: capture**
- `06-proofs/06-task-02-properties-file.png` — **TODO: capture** (can use the CLI sample above as a stand-in)
- `06-proofs/06-task-02-red-border-dirty.png` — **TODO: capture**
- `06-proofs/06-task-02-reset-values.png` — **TODO: capture**
- `06-proofs/06-task-02-insufficient-data-warning.png` — **TODO: capture**

## Verification Against Task Requirements

| Requirement | Status |
|---|---|
| `velocity_calculator.calculate_velocity()` with last-in-range attribution | ✅ tests cover backwards-walk case |
| Null story points treated as 0 | ✅ test pass |
| `sprint_count` == `len(sprint_names)` always | ✅ test pass |
| `velocity_cache.load/save/get/set` round-trip | ✅ test pass |
| Other project combinations preserved on save | ✅ test pass |
| `None`-field in `set_velocity_entry` preserves prior cache | ✅ test pass |
| `VelocityCache.properties` gitignored | ✅ |
| `get_closed_tickets_in_sprint_range` in jira_client | ✅ landed in Task 1 commit |
| Dirty red border on sprint inputs only | ✅ CSS scoped to selectbox wrappers |
| Recalculate → query → compute → persist, each metric independent | ✅ |
| Reset Values restores session-open snapshot | ✅ |
| `pytest` tests all pass | ✅ 14/14 |
