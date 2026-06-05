# Task 2.0 Proofs — Curated sprint list for INT and DAT

Spec: [`07-spec-projection-rework.md`](../07-spec-projection-rework.md)
Task: [`07-tasks-projection-rework.md`](../07-tasks-projection-rework.md#20-curated-sprint-list-for-int-and-dat-via-committed-config-file)

## Files Added

### `projection_sprints.properties` (committed to repo root)

```properties
# Curated sprint lists for the Projection tab (Spec 07).
#
# Each curated project gets three keys:
#   <PROJECT>.sprints        — comma-separated sprint names, ordered chronologically
#   <PROJECT>.default_start  — initial Start Sprint when no cache entry exists
#   <PROJECT>.default_end    — initial End Sprint when no cache entry exists
#
# Projects without an entry here fall through to dynamic derivation via
# jira_client.get_sprints_for_velocity(). Lines beginning with '#' or '!' are
# comments. Edit this file to add future sprints — no code change needed.

DAT.sprints=Liquibase Sprint 113,Liquibase Sprint 114,Liquibase Sprint 115,Liquibase Sprint 116,Liquibase Sprint 117,Liquibase Sprint 118,Liquibase Sprint 119,Liquibase Sprint 120
DAT.default_start=Liquibase Sprint 113
DAT.default_end=Liquibase Sprint 120

INT.sprints=INT Sprint 113,INT Sprint 114,INT Sprint 115,INT Sprint 116,INT Sprint 117,INT Sprint 118,INT Sprint 119,INT Sprint 120
INT.default_start=INT Sprint 113
INT.default_end=INT Sprint 120
```

Verification that the file is **not** gitignored:

```text
$ cat .gitignore | head -5
# Sensitive configuration
config.properties
VelocityCache.properties

# Python
```

Only `config.properties` and `VelocityCache.properties` are explicitly gitignored; `projection_sprints.properties` is tracked and committed.

### `projection_sprints.py` (new loader module)

Exposes:
- `load_projection_sprints(path=Path('projection_sprints.properties')) -> dict`
- `get_curated_entry(curated_config, project_key) -> dict | None`

Returns a missing-file-safe, empty-dict-on-missing structure:
```
{'DAT': {'sprints': [...], 'default_start': '...', 'default_end': '...'}, ...}
```

Missing `default_start`/`default_end` fall back to `sprints[0]`/`sprints[-1]`. A project with no `sprints` line is dropped from the result.

## Files Modified

### `ui_components.py` — curated vs dynamic routing

Key additions in `render_projection_tab`:

```python
combo_key = '_'.join(sorted(selected_project_keys))
project_key = selected_project_keys[0]

curated_config = load_projection_sprints()
curated_entry = get_curated_entry(curated_config, project_key)

# Invalidate the session-cached dynamic sprint list when the project
# combination changes — otherwise switching projects keeps stale sprints.
if st.session_state.get('projection_sprint_list_combo') != combo_key:
    st.session_state.pop('projection_sprint_list', None)
    st.session_state.pop('projection_sprint_stats', None)
    st.session_state['projection_sprint_list_combo'] = combo_key

if curated_entry is not None:
    sprint_list = curated_entry['sprints']
    sprint_stats = {}
else:
    # Existing dynamic-query path unchanged.
    if "projection_sprint_list" not in st.session_state:
        with st.spinner("Loading sprints..."):
            ...
```

After the combo-key cache seed, widget defaults for the curated path:

```python
if curated_entry is not None:
    if not entry.get('start_sprint'):
        st.session_state['projection_start_sprint'] = curated_entry['default_start']
    if not entry.get('end_sprint'):
        st.session_state['projection_end_sprint'] = curated_entry['default_end']
```

This seeds the End Sprint widget to `default_end` (e.g. `Liquibase Sprint 120`) before the selectbox renders — without this, Streamlit would default End to the first option (`Liquibase Sprint 113`).

### Drive-by fix

The session cache for the dynamic sprint list (`projection_sprint_list`) is now invalidated on project-combination change — previously, switching projects could keep stale sprints until app restart. Keyed on `combo_key`, which currently matches `project_key` (single project after the multi-project guard), but preserves the pattern for future extensibility.

## Test Results

### New test file: `tests/test_projection_sprints.py`

13 cases covering: missing file, valid INT/DAT parse, Sprint 118 inclusion with 8-entry list, default_start/default_end fallback to first/last, whitespace handling, no-sprints-line project dropped, comment/blank lines ignored, unknown field skipped, `get_curated_entry` hit/miss, and end-sprint filter integration with both curated lists.

### Full suite

```text
$ python -m pytest tests/
============================= test session starts =============================
platform win32 -- Python 3.12.7, pytest-8.4.1, pluggy-1.6.0
rootdir: C:\Users\zentg\Documents\M1_Jira_Utilities\M_ReleaseTicketViewer
collected 32 items

tests\test_projection_multi_project_guard.py .....                       [ 15%]
tests\test_projection_sprints.py .............                           [ 56%]
tests\test_velocity_cache.py ........                                    [ 81%]
tests\test_velocity_calculator.py ......                                 [100%]

============================= 32 passed in 3.68s ==============================
```

### Targeted verification — Sprint 118 included, 8-entry lists

```text
tests/test_projection_sprints.py::test_sprint_118_included_and_list_has_eight_entries PASSED
```

This test parses the actual format used in the committed file and asserts both `DAT` and `INT` lists contain `Liquibase Sprint 118` / `INT Sprint 118` and have exactly 8 entries.

### Targeted verification — end-sprint filter under curated data

```text
tests/test_projection_sprints.py::test_end_sprint_filter_on_curated_dat_list PASSED
tests/test_projection_sprints.py::test_end_sprint_filter_on_curated_int_list PASSED
```

Confirms `_filter_end_sprint_options` keeps the correct subset of a curated list when driven by a Start Sprint selection.

## Screenshots and Cache File Capture

Screenshots and the post-Recalculate `VelocityCache.properties` capture require the running Streamlit app with live Jira credentials. Steps for the user:

1. `streamlit run app.py`
2. **DAT curated**: select only `DAT` in the sidebar project multi-select. Open the Projection tab.
   - **Expected**: Start Sprint dropdown lists Liquibase Sprint 113 through 120 (8 items, Sprint 118 included). Start is preset to 113, End is preset to 120 (from `default_start` / `default_end` in the properties file).
   - Save as `07-proofs/02-dat-curated.png`.
3. Click Recalculate Velocity. After it completes, copy the updated `VelocityCache.properties` into `07-proofs/02-velocity-cache-after-dat-recalc.txt` — expect to see a `DAT.*` block (start, end, ticket velocity, point velocity) alongside the pre-existing `INT.*` block.
4. **INT curated**: swap selection to only `INT`.
   - **Expected**: Start Sprint dropdown lists INT Sprint 113 through 120 (8 items, Sprint 118 included).
   - Save as `07-proofs/02-int-curated.png`.
5. **Non-curated passthrough**: select a project with no `projection_sprints.properties` entry (any project other than INT/DAT).
   - **Expected**: the sprint dropdown is populated by the existing dynamic `get_sprints_for_velocity` query (sprints derived from tickets that live in that project's work).
   - Save as `07-proofs/02-non-curated-passthrough.png`.

## Verification Checklist

| Requirement (Spec 07 Unit 2) | Evidence |
|---|---|
| `projection_sprints.properties` committed at repo root, includes Sprint 118 in both lists | File committed (not in `.gitignore`); 8-entry lists 113–120 for both projects; unit test `test_sprint_118_included_and_list_has_eight_entries` asserts it. |
| Loader returns `{project: {sprints, default_start, default_end}}` dict | `projection_sprints.load_projection_sprints` — verified by `test_parse_valid_int_and_dat_entries`. |
| Missing file returns empty dict | `test_missing_file_returns_empty_dict`. |
| Missing `default_start`/`default_end` fall back to first/last sprint | `test_missing_default_start_falls_back_to_first`, `test_missing_default_end_falls_back_to_last`. |
| Curated projects use curated list; non-curated fall through to dynamic | `render_projection_tab` branches on `get_curated_entry(...)` — curated path sets `sprint_list = curated_entry['sprints']` and skips Jira; else path unchanged. |
| Default start/end seeded as initial dropdown values when no cache entry | Session-state seed block inside the combo-key check writes `projection_start_sprint` / `projection_end_sprint` from `default_start` / `default_end` when `entry` is empty. |
| End Sprint restricted to same naming group and higher number | `_filter_end_sprint_options` unchanged; tested for both INT and DAT curated lists. |
| User can change Start/End within the curated list and hit Recalculate | Widgets remain editable; Recalculate handler unchanged. |
| Dirty-red-border behavior preserved | `_inject_dirty_border_css` compares widget state vs saved cache — unchanged. |
