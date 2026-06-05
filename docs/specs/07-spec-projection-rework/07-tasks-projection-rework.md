# 07 Tasks - Projection Tab Rework

Source spec: [`07-spec-projection-rework.md`](./07-spec-projection-rework.md)

Three parent tasks, one per demoable unit from the spec. Ordered by risk and dependency: guard first (independent, low risk), then curated config (core feature work), then cache simplification plus documentation updates (cleanup).

## Relevant Files

- `projection_sprints.properties` (NEW) - Committed config file at repo root with curated INT and DAT sprint lists (Sprints 113–120 contiguous, Sprint 118 included) and default start/end keys. Sibling to `config.properties`, but unlike it is committed so team defaults travel with the repo.
- `projection_sprints.py` (NEW) - Loader module. Exposes `load_projection_sprints(path=Path('projection_sprints.properties')) -> dict`. Returns `{project_key: {'sprints': [str], 'default_start': str, 'default_end': str}}`. Missing-file safe (returns `{}`). Treats lines beginning with `#` or `!` as comments.
- `tests/test_projection_sprints.py` (NEW) - Pytest coverage for the loader: parse of a valid file, Sprint 118 inclusion, missing-file returns empty dict, missing `default_start`/`default_end` falls back to first/last curated sprint, comma-value whitespace handling.
- `tests/test_projection_multi_project_guard.py` (NEW) - Pytest coverage for the guard predicate — verifies correct branch selection for 0, 1, 2, and 3+ selected projects.
- `docs/specs/07-spec-projection-rework/06-proofs/` (NEW) - Proof-artifact directory. Hosts screenshots (`01-multi-project-guard.png`, `01-single-project-normal.png`, `02-dat-curated.png`, `02-int-curated.png`, `02-non-curated-passthrough.png`) and captured cache file (`02-velocity-cache-after-dat-recalc.txt`).
- `ui_components.py` (MODIFIED) - Projection tab render function gains (1) multi-project guard at top, (2) curated-vs-dynamic dropdown routing, (3) single-project-key velocity cache call sites, (4) a small pure helper for the guard predicate so it can be unit-tested.
- `velocity_cache.py` (MODIFIED) - Simplified API: `get_velocity_entry` and `set_velocity_entry` take a single `project_key: str` instead of a list. `_project_combination_key` helper is removed. On-disk file format unchanged.
- `tests/test_velocity_cache.py` (MODIFIED) - Signatures updated to single-key; new round-trip test demonstrating existing `INT.*` entries load correctly under the new API.
- `CLAUDE.md` (MODIFIED) - Implementation Summary updated to reflect the reworked Projection tab (curated-list branch, committed config file, multi-project guard, single-project cache API, Sprint 118 inclusion).

### Notes

- Tests run with `pytest tests/` (or target a specific file, e.g., `pytest tests/test_projection_sprints.py`). Use `python` as the interpreter alias per the repo convention, not `python3`.
- Streamlit rendering logic is not unit-tested (matches the existing `ui_components.py` pattern). To keep logic testable, factor pure helpers into small standalone functions, keep `ui_components.py` responsible only for Streamlit glue.
- Sprint 118 inclusion is a deliberate typo correction from the original `ImproveProjectionFeature.txt` (per Round 1 Q1). All curated lists ship 113–120 contiguous.
- `projection_sprints.properties` is committed to the repo. It must NOT be added to `.gitignore`.
- Properties-file escaping for this new loader is simple (sprint names don't contain `=`, `:`, or `\`). Comma-separated values with `.split(',')` then `.strip()` per token is sufficient — no need to reuse the heavier escape logic from `velocity_cache.py`.

## Tasks

### [x] 1.0 Multi-project guard for the Projection tab

Short-circuit the Projection tab render when more than one project is selected in the sidebar. Replace the entire tab body with a single centered message at Streamlit `h3`-equivalent size reading `Multiple Projects not supported for Projection`. Suppress the velocity config panel, KPI cards, summary table, and null-points warning in this state. Return to normal rendering the moment the selection is reduced to a single project.

#### 1.0 Proof Artifact(s)

- Screenshot: `docs/specs/07-spec-projection-rework/06-proofs/01-multi-project-guard.png` showing two projects selected in the sidebar with ONLY the centered `Multiple Projects not supported for Projection` message visible in the Projection tab body (no config panel, no KPI cards).
- Screenshot: `docs/specs/07-spec-projection-rework/06-proofs/01-single-project-normal.png` showing that reducing the selection to one project restores the normal Projection tab rendering.
- Test: `tests/test_projection_multi_project_guard.py` passes, verifying the branch-selection predicate short-circuits on `len(selected_project_keys) > 1` before any other Projection UI is constructed.

#### 1.0 Tasks

- [x] 1.1 In `ui_components.py`, locate the Projection tab render entry point (confirmed at line 2375; signature `render_projection_tab(hierarchy_data, jira_base_url, target_version, selected_project_keys, jira_client)`).
- [x] 1.2 Added `_is_multi_project_blocked(project_keys)` pure helper after the Projection-tab section banner. Treats `None` / empty as non-blocking.
- [x] 1.3 Call added at top of `render_projection_tab`, after the empty-`selected_project_keys` guard and before `get_sprints_for_velocity` / cache load / widget construction.
- [x] 1.4 `_render_multi_project_blocked_message()` renders `<h3>Multiple Projects not supported for Projection</h3>` with `text-align:center` and `padding-top:4rem` via `st.markdown(..., unsafe_allow_html=True)`.
- [x] 1.5 `tests/test_projection_multi_project_guard.py` created with 5 cases (empty, None, single, two, three).
- [x] 1.6 `pytest tests/test_projection_multi_project_guard.py` — 5 passed; full suite `pytest tests/` — 19 passed.
- [ ] 1.7 Screenshot capture pending user action in running Streamlit app (steps documented in `07-task-01-proofs.md` Screenshots section).

### [x] 2.0 Curated sprint list for INT and DAT via committed config file

Introduce a new repo-committed `projection_sprints.properties` file with INT and DAT curated entries (Sprints 113 through 120 contiguous, 118 included), a new `projection_sprints.py` loader module, and routing logic in the Projection tab render: when exactly one project is selected AND that project has a curated entry, the Start/End dropdowns are populated from the curated list (defaults seeded from `default_start` / `default_end` when no cache entry exists). Non-curated projects fall through to the existing `get_sprints_for_velocity` dynamic query with zero behavior change. The existing Recalculate / Reset flow, dirty-red-border behavior, and End-Sprint naming-group filter continue to work unchanged.

#### 2.0 Proof Artifact(s)

- File: `projection_sprints.properties` committed at repo root with INT and DAT sections. The file shall include Sprint 118 in both lists (113 through 120 contiguous) and list `default_start`/`default_end` as 113 and 120 respectively for each project.
- Screenshot: `docs/specs/07-spec-projection-rework/06-proofs/02-dat-curated.png` showing DAT selected in the sidebar, Projection tab Start dropdown open with Liquibase Sprint 113 through 120, and Start/End initialized to 113/120.
- Screenshot: `docs/specs/07-spec-projection-rework/06-proofs/02-int-curated.png` showing INT selected with INT Sprint 113 through 120 in the Start dropdown.
- Screenshot: `docs/specs/07-spec-projection-rework/06-proofs/02-non-curated-passthrough.png` showing a non-curated single project (e.g., DEVX or any other project without a `projection_sprints.properties` entry) rendering the dropdowns populated via the existing dynamic `get_sprints_for_velocity` path.
- File capture: `docs/specs/07-spec-projection-rework/06-proofs/02-velocity-cache-after-dat-recalc.txt` containing `VelocityCache.properties` contents AFTER clicking Recalculate on DAT with defaults, showing a `DAT.start_sprint`, `DAT.end_sprint`, `DAT.closed_ticket_velocity`, `DAT.closed_point_velocity` block stored alongside any pre-existing `INT.*` block.
- Test: `tests/test_projection_sprints.py` passes, covering: properties-file parse into a `{project_key: {sprints, default_start, default_end}}` dict; curated-routing predicate for INT and DAT; fall-through for a non-curated project key; default-start/default-end selection when no cache entry exists; missing-file handling (returns empty dict, nothing crashes).

#### 2.0 Tasks

- [x] 2.1 Created `projection_sprints.properties` at repo root with INT and DAT curated lists (113–120 contiguous, Sprint 118 included) and default_start/default_end keys. Confirmed not gitignored. Original contents:
  - `DAT.sprints=Liquibase Sprint 113,Liquibase Sprint 114,Liquibase Sprint 115,Liquibase Sprint 116,Liquibase Sprint 117,Liquibase Sprint 118,Liquibase Sprint 119,Liquibase Sprint 120`
  - `DAT.default_start=Liquibase Sprint 113`
  - `DAT.default_end=Liquibase Sprint 120`
  - `INT.sprints=INT Sprint 113,INT Sprint 114,INT Sprint 115,INT Sprint 116,INT Sprint 117,INT Sprint 118,INT Sprint 119,INT Sprint 120`
  - `INT.default_start=INT Sprint 113`
  - `INT.default_end=INT Sprint 120`
  - Optional: a short `#`-prefixed header comment explaining the file's purpose.
  - Confirm the file is NOT listed in `.gitignore` so it is committed.
- [x] 2.2 Created `projection_sprints.py` with `load_projection_sprints(...)` returning the described dict shape. Added `get_curated_entry(config, project_key)` convenience. Missing file → `{}`. Missing `default_start`/`default_end` → fall back to `sprints[0]`/`sprints[-1]`. Projects without a `sprints` line are dropped. Original spec:
  - Return `{}` when the file does not exist.
  - Ignore blank lines and lines whose first non-whitespace character is `#` or `!`.
  - Split each remaining line on the first `=` into `(key, raw_value)`. Strip both.
  - Parse `key` as `<project_key>.<field>`. Supported fields: `sprints`, `default_start`, `default_end`. Skip lines whose field is not one of these.
  - For `sprints`: split `raw_value` on `,` and strip each token. Drop empty tokens.
  - After parsing, for each project: if `default_start` is missing, fall back to `sprints[0]`; if `default_end` is missing, fall back to `sprints[-1]`. If `sprints` is missing entirely, drop the project from the result.
  - Return shape: `{project_key: {'sprints': [str], 'default_start': str, 'default_end': str}}`.
  - Include a module docstring describing the format and semantics.
- [x] 2.3 Created `tests/test_projection_sprints.py` with 13 cases — all of the listed checks plus `get_curated_entry` hit/miss and end-sprint-filter integration with curated INT/DAT lists. All pass.
- [x] 2.4 Integrated into `ui_components.py` `render_projection_tab`:
  - Call `load_projection_sprints()` once per render. Cache via `st.session_state` if a repeat-load cost is observed, otherwise let it reload per render (file is tiny).
  - Determine branch: `curated_entry = curated_config.get(project_keys[0])` when `len(project_keys) == 1`.
  - Curated branch: set `sprint_list = curated_entry['sprints']`. When `saved_entry` (from cache) is `None` or has no `start_sprint`/`end_sprint`, seed `st.session_state['projection_start_sprint']` = `curated_entry['default_start']` and `projection_end_sprint` = `curated_entry['default_end']` BEFORE the selectboxes render, so Streamlit picks up the defaults without a rerun.
  - Dynamic branch (no curated entry): unchanged — call `get_sprints_for_velocity(client, project_keys)` as today.
  - Pass `sprint_list` into `_render_projection_config_panel` as it does currently.
- [x] 2.5 Added two integration tests to `test_projection_sprints.py` (`test_end_sprint_filter_on_curated_dat_list`, `test_end_sprint_filter_on_curated_int_list`) confirming `_filter_end_sprint_options` produces correct subsets for both curated lists. Both pass.
- [x] 2.6 Full suite: `pytest tests/` → 32 passed.
- [ ] 2.7 Manual verification in running Streamlit app pending user action (steps documented in `07-task-02-proofs.md`).
- [ ] 2.8 Screenshot / cache-file captures pending user action (steps documented in `07-task-02-proofs.md`).

### [x] 3.0 Single-project-key velocity cache refactor and documentation update

Simplify `velocity_cache.py` to accept a single project key string instead of a list of keys. Remove the now-dead `_project_combination_key` and sorted-join logic. Update the call sites in `ui_components.py` (the Recalculate handler and the initial saved-entry load). Preserve the on-disk `VelocityCache.properties` format unchanged so existing `INT.*` entries round-trip correctly. Update `CLAUDE.md` Implementation Summary to reflect the reworked Projection tab (curated-list branch, committed config file, multi-project guard, single-project cache API).

#### 3.0 Proof Artifact(s)

- Diff: `velocity_cache.py` shows removal of `_project_combination_key` function and the sorted-join logic; `get_velocity_entry` and `set_velocity_entry` signatures take a single `project_key: str` parameter.
- Diff: `ui_components.py` shows both Projection-tab call sites updated to pass a single project-key string rather than a list.
- Test: updated `tests/test_velocity_cache.py` passes under the new single-key signature. Includes a round-trip test that loads an `INT.*` properties file produced by the pre-refactor code and confirms the new API reads it unchanged.
- Diff: `CLAUDE.md` Implementation Summary section describes: (1) curated sprint lists for INT/DAT sourced from the new `projection_sprints.properties`, (2) multi-project guard and its message text, (3) simplified single-project-key velocity cache API, (4) preserved dynamic-derivation path for other projects.

#### 3.0 Tasks

- [x] 3.1 `velocity_cache.py` refactored: `_project_combination_key` deleted; `get_velocity_entry` and `set_velocity_entry` take `project_key: str`; module docstring updated to the single-project example.
- [x] 3.2 `ui_components.py` updated — both Projection call sites (Recalculate handler at line 2156, initial saved-entry load at line 2463) now pass a single project key string.
- [x] 3.3 `tests/test_velocity_cache.py` signatures updated to single-key; removed the `_project_combination_key` test; added `test_loads_existing_pre_refactor_int_file` that writes and reads the exact 4-line pre-refactor `INT.*` shape.
- [x] 3.4 `pytest tests/` → 32 passed.
- [x] 3.5 `CLAUDE.md` Implementation Summary updated — date bumped, file entries added for `projection_sprints.py` and `projection_sprints.properties`, Projection tab paragraph rewritten with multi-project guard, curated-vs-dynamic, single-project cache key format.
- [x] 3.6 `git diff --stat` captured in `07-task-03-proofs.md`.
