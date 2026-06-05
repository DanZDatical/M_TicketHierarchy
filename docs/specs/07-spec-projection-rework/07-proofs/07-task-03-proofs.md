# Task 3.0 Proofs — Single-project-key velocity cache refactor + CLAUDE.md

Spec: [`07-spec-projection-rework.md`](../07-spec-projection-rework.md)
Task: [`07-tasks-projection-rework.md`](../07-tasks-projection-rework.md#30-single-project-key-velocity-cache-refactor-and-documentation-update)

## Files Modified

### `velocity_cache.py` — single-key API

Changes:
- Deleted `_project_combination_key(project_keys)` helper and its sorted-join logic.
- Changed `get_velocity_entry(cache, project_keys)` → `get_velocity_entry(cache, project_key: str)`.
- Changed `set_velocity_entry(cache, project_keys, entry)` → `set_velocity_entry(cache, project_key: str, entry)`.
- Updated module docstring: removed multi-project (`INT_OPS.start_sprint=...`) example; replaced with single-project (`INT.start_sprint=...`) example.
- Preserved every other behavior: escaping/unescaping, None-preserves-existing semantic, file format, pre-existing-entry preservation on save.

Diff stats (final values):
```text
 velocity_cache.py            | 39 +++++++++----------
```

### `ui_components.py` — two call sites updated

```python
# Recalculate handler (line 2156)
- set_velocity_entry(cache, selected_project_keys, entry_update)
+ set_velocity_entry(cache, selected_project_keys[0], entry_update)

# Initial saved-entry load (line 2463)
- entry = get_velocity_entry(cache, selected_project_keys) or {}
+ entry = get_velocity_entry(cache, project_key) or {}
```

The `project_key` local is already defined earlier in `render_projection_tab` (Task 2.0) as `selected_project_keys[0]`. Both sites run only after the multi-project guard has short-circuited, so `project_keys[0]` is safe.

### `tests/test_velocity_cache.py` — signatures + new backward-compat test

- Removed `_project_combination_key` import and its standalone test.
- Updated all fixtures from `['INT']` / `['INT', 'OPS']` to single-key strings (`'INT'`, `'PD'`).
- Replaced `test_pre_existing_entry_preserved_when_saving_new_combination` with `test_pre_existing_entry_preserved_when_saving_new_project` — same intent, single-project wording.
- **Added `test_loads_existing_pre_refactor_int_file`**: writes a properties file matching the exact format produced by the pre-refactor code (including the actual live values from `VelocityCache.properties` in the working directory) and asserts the new API reads all four fields correctly.

### `CLAUDE.md` — Implementation Summary refresh

- Bumped date from `2026-04-20` → `2026-04-21`.
- Updated `jira_client.py` blurb to describe the ticket-membership-based `get_sprints_for_velocity`.
- Updated `velocity_cache.py` blurb to describe the single-project-key API.
- Added `projection_sprints.py` and `projection_sprints.properties` entries.
- Updated `tests/` blurb: case count 14 → 32, mentions the new test files.
- Completely rewrote the **Projection tab** section to describe:
  - Multi-project guard and its exact message text.
  - Curated-vs-dynamic sprint source, Sprint 118 inclusion, `projection_sprints.properties` usage.
  - Single-project cache key format (e.g. `INT.closed_ticket_velocity`).

## Test Results

### Full suite — 32 passed

```text
$ python -m pytest tests/
============================= test session starts =============================
platform win32 -- Python 3.12.7, pytest-8.4.1, pluggy-1.6.0
collected 32 items

tests\test_projection_multi_project_guard.py .....                       [ 15%]
tests\test_projection_sprints.py .............                           [ 56%]
tests\test_velocity_cache.py ........                                    [ 81%]
tests\test_velocity_calculator.py ......                                 [100%]

============================= 32 passed in 3.55s ==============================
```

### Targeted — backward-compat load

```text
tests/test_velocity_cache.py::test_loads_existing_pre_refactor_int_file PASSED
```

This test writes the literal 4-line shape from the pre-refactor `VelocityCache.properties` and confirms `load_velocity_cache` + `get_velocity_entry(cache, 'INT')` returns exactly the expected typed values (`16.666666666666668`, `132.46666666666667`, and the start/end sprint strings).

## Dead-code Cleanup Verification

```text
$ grep -r "_project_combination_key" *.py tests/
(no matches)
```

All remaining references live in spec/proof docs where they describe historical behavior — those are correct and kept for historical context.

## Verification Checklist

| Requirement (Spec 07 Unit 3) | Evidence |
|---|---|
| `velocity_cache.py` takes single `project_key: str` | Signature changes in both `get_velocity_entry` and `set_velocity_entry`; `_project_combination_key` removed. |
| On-disk file format unchanged | Pre-refactor `INT.*` properties file round-trips cleanly — `test_loads_existing_pre_refactor_int_file`. |
| None-means-leave-unchanged preserved | `test_set_velocity_entry_with_none_field_does_not_overwrite_existing` passes. |
| All `ui_components.py` call sites updated | `grep` shows no list-arg call sites remaining; two call sites in Projection tab code paths updated. |
| Existing pre-refactor `INT.*` entries load cleanly | `test_loads_existing_pre_refactor_int_file` explicitly replays the pre-refactor file shape. |
| CLAUDE.md reflects (1) curated lists + committed config, (2) multi-project guard with exact text, (3) simplified cache API, (4) preserved dynamic path | All four captured in the updated Projection-tab paragraph and file-list entries. |
