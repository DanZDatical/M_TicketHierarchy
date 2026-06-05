# 06 Tasks - Projection Tab

## Relevant Files

- `app.py` - Add "Projection" as the sixth (last) tab and wire it to `render_projection_tab()`. Also clear the new `projection_sprint_list` session-state key when the Refresh Data button is clicked.
- `jira_client.py` - Add module-level constant `SPRINT_MIN_CREATED_DATE = "2025-07-01"`, helper `_sprint_sort_key()`, and two new public functions: `get_sprints_for_velocity()` (closed sprints per project filtered by createdDate, ordered by numeric suffix) and `get_closed_tickets_in_sprint_range()` (JQL query for historical closed tickets in a sprint range).
- `ui_components.py` - All new rendering for the Projection tab: `render_projection_tab()` entry point plus private helpers (`_render_projection_config_panel`, `_render_projection_kpi_cards`, `_render_projection_summary_table`, `_compute_remaining_work`, `_compute_projections`). Also the red-border CSS injection for the dirty-state feedback.
- `velocity_calculator.py` - **New module.** Pure-function velocity math: `calculate_velocity(closed_issues, sprint_names)` with last-in-range-sprint attribution, null story points treated as 0, returns `{ticket_velocity, point_velocity, sprint_count, attributed_tickets, attributed_points}`.
- `velocity_cache.py` - **New module.** Round-trip read/write of `VelocityCache.properties` keyed by sorted-joined project keys. Exposes `load_velocity_cache`, `get_velocity_entry`, `set_velocity_entry`, `save_velocity_cache`, with `_escape_properties_value` / `_unescape_properties_value` helpers for space/colon/equals handling.
- `tests/__init__.py` - **New empty file** marking the tests package.
- `tests/test_velocity_calculator.py` - **New tests.** Covers last-sprint attribution on multi-sprint tickets, null story points = 0, zero-closed-ticket edge case, `sprint_count` matching inclusive range size.
- `tests/test_velocity_cache.py` - **New tests.** Covers empty-file load, round-trip save/reload preserving other project combinations, escape handling, and project-key sorting (`["OPS","INT"]` → `"INT_OPS"`).
- `requirements-dev.txt` - **New file.** Adds `pytest>=7.0.0` for the test deps (keeps `requirements.txt` minimal for runtime-only).
- `.gitignore` - Add `VelocityCache.properties` so user-local velocity state is not committed.
- `CLAUDE.md` - Append a Projection-tab entry to the Implementation Summary section (per the CLAUDE.md update rule at the top of the file).

### Notes

- This project has no automated test suite today. The two new pure-Python modules (`velocity_calculator.py`, `velocity_cache.py`) introduce `pytest` via `requirements-dev.txt`. Streamlit/UI verification remains visual (run `streamlit run app.py`), matching prior tabs.
- Follow the existing pattern: public rendering entry points are prefixed `render_*` and private helpers are prefixed `_` in `ui_components.py`. All cross-rerender state lives in `st.session_state` under the `projection_` prefix.
- Reference custom fields via constants already defined in `jira_client.py` (`FIELD_STORY_POINTS_TOTAL`, `FIELD_SPRINT`) — do not hardcode `customfield_*` IDs in new code.
- Reuse the existing `JiraClient._get_agile()` and `search_jql()` helpers for the new sprint and JQL queries; do not introduce new HTTP plumbing.
- Parse/write `VelocityCache.properties` in plain Python mirroring the style of `load_config()` in `jira_client.py` — do not add `jproperties` or another library.
- Use `pathlib.Path` for all file paths (CLAUDE.md cross-platform requirement).
- Run the test suite with `python -m pytest tests/` from the project root.

## Tasks

### [x] 1.0 Projection Tab Skeleton & Sprint Range Controls

Add the new "Projection" tab as the last tab in `app.py`, implement the `get_sprints_for_velocity()` helper in `jira_client.py` (fetches closed sprints across the selected projects' boards, filters by `createdDate >= 2025-07-01`, sorts by the last integer in the sprint name), and render the Velocity Configuration panel with Start/End Sprint dropdowns, read-only velocity displays, and stubbed Recalculate/Reset buttons. No computation or persistence yet — this task establishes the tab, the data plumbing for sprint names, and the empty-state UI.

#### 1.0 Proof Artifact(s)

- Screenshot: `06-proofs/06-task-01-tab-with-config-panel.png` — Release Ticket Viewer with six tabs visible, Projection selected as the rightmost tab, showing the config panel with two sprint dropdowns, two read-only velocity fields (blank), and the Recalculate/Reset buttons.
- Screenshot: `06-proofs/06-task-01-sprint-dropdown-ordered.png` — The Start Sprint dropdown expanded, showing closed sprints created on or after 2025-07-01 in ascending numeric order (e.g., "INT Sprint 38" above "INT Sprint 42").
- Screenshot: `06-proofs/06-task-01-empty-state.png` — Empty-state message below the config panel ("Select a sprint range and click Recalculate Velocity to see a projection.") when no velocity has been computed.
- CLI: `streamlit run app.py` starts the app with no import errors and the Projection tab loads when a project + Target Version are selected in the left nav, demonstrating the tab is wired up and gated correctly.

#### 1.0 Tasks

- [x] 1.1 In `jira_client.py`, add the module-level constant `SPRINT_MIN_CREATED_DATE = "2025-07-01"` near the existing custom-field constants.
- [x] 1.2 In `jira_client.py`, add a private helper `_sprint_sort_key(name)` that returns a sort tuple: `(0, last_int_in_name, name)` when the name contains a digit run, else `(1, 0, name.lower())`. Parse the last `\d+` via `re.findall(r"\d+", name)[-1]`.
- [x] 1.3 In `jira_client.py`, implement `get_sprints_for_velocity(client, project_keys)`: for each project fetch boards via `client._get_agile('board', params={'projectKeyOrId': key})`, then for each board fetch `board/{id}/sprint` with `params={'state': 'closed'}`. Deduplicate sprint dicts by `name`. Filter out any sprint whose `createdDate` is missing or parses to a date earlier than `SPRINT_MIN_CREATED_DATE` (string-compare the date-prefix `createdDate[:10]` against the constant works because both are ISO-8601). Return the list of sprint `name`s sorted by `_sprint_sort_key`. Catch and ignore per-board `Exception` the same way `get_active_sprints()` does. **Pagination added via startAt/maxResults + isLast loop.**
- [x] 1.4 In `ui_components.py`, add a stub `render_projection_tab(...)` entry point. (Replaced by the real implementation in 1.10.)
- [x] 1.5 In `app.py`, change the `st.tabs([...])` call to include `"Projection"` as the sixth (last) label, unpack the extra return value as `tab_projection`, and add a `with tab_projection:` block that calls `render_projection_tab(hierarchy_data, jira_base_url, target_version, selected_project_keys, st.session_state["jira"])`.
- [x] 1.6 In `app.py`, inside the `if refresh_clicked:` block, add `st.session_state.pop("projection_sprint_list", None)` so the sprint list is refetched after a Refresh Data click.
- [x] 1.7 In `ui_components.py`, inside `render_projection_tab()`, populate `st.session_state["projection_sprint_list"]` lazily: if the key is missing, call `get_sprints_for_velocity(jira_client, selected_project_keys)` and cache the result. Show a spinner via `st.spinner("Loading sprints...")` around the call. Import `get_sprints_for_velocity` at the top of the module.
- [x] 1.8 In `ui_components.py`, implement `_render_projection_config_panel(sprint_list)` using `st.container(border=True)` with three `st.columns(2)` rows: sprint selects, read-only velocity displays, Recalculate/Reset buttons.
- [x] 1.9 In `ui_components.py`, below the config-panel render call, add the empty-state render: a single `st.info("Select a sprint range and click Recalculate Velocity to see a projection.")`. This will be suppressed in task 3.0 once a projection is available.
- [x] 1.10 Replace the sub-task 1.4 placeholder with the real config panel + empty state now that both are in place.
- [x] 1.11 Parse-checked all five touched/new files; ran a Python smoke-test of the new pure-Python modules. Screenshots under `docs/specs/06-spec-projection-tab/06-proofs/` are deferred to the user per batch-mode agreement.

### [x] 2.0 Velocity Calculation, Persistence, and Dirty-State Feedback

Make the config panel fully functional. Introduce two new modules — `velocity_calculator.py` (pure-function velocity math with last-sprint attribution) and `velocity_cache.py` (round-trip read/write of `VelocityCache.properties`, keyed by sorted-joined project keys, with `.properties` escape handling). Add `get_closed_tickets_in_sprint_range()` to `jira_client.py` for the historical JQL query. Wire Recalculate Velocity to query → compute → update displays → persist (each metric suppressed/persisted independently on zero results). Wire Reset Values to restore session-open snapshot. Implement the red-border highlight on sprint inputs when the user changes them from the currently-saved cache values. Add `VelocityCache.properties` to `.gitignore`.

#### 2.0 Proof Artifact(s)

- Screenshot: `06-proofs/06-task-02-recalculated-velocities.png` — Config panel after a successful Recalculate Velocity click, showing computed Closed Ticket Velocity and Closed Point Velocity values.
- Screenshot: `06-proofs/06-task-02-properties-file.png` — Contents of `VelocityCache.properties` after save, showing a block like `INT_OPS.start_sprint=INT\ Sprint\ 38`, `INT_OPS.end_sprint=INT\ Sprint\ 42`, `INT_OPS.closed_ticket_velocity=12.4`, `INT_OPS.closed_point_velocity=34.6` (plus a previously-saved entry for a different project combination, untouched).
- Screenshot: `06-proofs/06-task-02-red-border-dirty.png` — A sprint dropdown showing a red border immediately after the user changes its value away from the saved-cache value (velocity number displays remain un-red).
- Screenshot: `06-proofs/06-task-02-reset-values.png` — After clicking Reset Values, the dropdowns snap back to their session-open values and the red border clears.
- Screenshot: `06-proofs/06-task-02-insufficient-data-warning.png` — Warning message visible after selecting a sprint range with zero closed tickets/points, with the affected velocity display suppressed (existing cached value preserved).
- Test: `tests/test_velocity_calculator.py` passes, covering last-sprint attribution for multi-sprint tickets, null story points treated as 0, zero-closed-ticket edge case, and sprint_count matching the inclusive range size.
- Test: `tests/test_velocity_cache.py` passes, covering load → set → save → reload round trip, preservation of pre-existing entries for other project combinations, and space/colon/equals escape handling in values.
- Diff: `.gitignore` updated to include `VelocityCache.properties`.

#### 2.0 Tasks

- [x] 2.1 Create `velocity_calculator.py` with `calculate_velocity(closed_issues, sprint_names)` returning `{ticket_velocity, point_velocity, sprint_count, attributed_tickets, attributed_points}`. Last-in-range-sprint attribution, null story points treated as 0, graceful handling of `sprint_count == 0`.
- [x] 2.2 Create `tests/__init__.py` and `tests/test_velocity_calculator.py` with 6 test cases (multi-sprint attribution, null points, zero tickets, sprint_count invariant, out-of-range dropped, last-in-range walks backwards past out-of-range tail).
- [x] 2.3 Create `velocity_cache.py` with `DEFAULT_VELOCITY_CACHE_PATH`, `_project_combination_key`, `_escape_properties_value` / `_unescape_properties_value`, `load_velocity_cache`, `get_velocity_entry` (returns `dict | None` with numeric fields parsed to float), `set_velocity_entry` (None values preserve prior cache value), `save_velocity_cache`.
- [x] 2.4 Create `tests/test_velocity_cache.py` with 8 test cases covering missing-file load, round-trip, pre-existing entry preservation, escape/unescape, None-key absence, numeric parsing, and None-field no-overwrite semantics.
- [x] 2.5 Create `requirements-dev.txt` with `pytest>=7.0.0`. `python -m pytest tests/` run — 14 passed in 0.05s.
- [x] 2.6 Edit `.gitignore`: add `VelocityCache.properties` in the "Sensitive configuration" section.
- [x] 2.7 In `jira_client.py`, implement `get_closed_tickets_in_sprint_range(...)` (landed in the Task 1 commit ahead of schedule so the jira_client edits would be atomic).
- [x] 2.8 In `ui_components.py`, at the top of `render_projection_tab()`, load the cache, look up the project-combination entry, and seed `projection_saved_*` plus `projection_session_open_*` session-state keys. Re-seeds when the project combination changes (not just once per session) so switching projects still gets correct prefill.
- [x] 2.9 In `_render_projection_config_panel`, prefill both selectboxes via a `_safe_index()` helper and both read-only velocity text inputs via `_format_velocity()`.
- [x] 2.10 Add `_inject_dirty_border_css(is_start_dirty, is_end_dirty)` emitting a scoped `<style>` block that paints a red border on dirty selectbox wrappers (`2px solid #dc2626`). Velocity number displays remain un-red.
- [x] 2.11 Implement Recalculate Velocity handler (`_handle_recalculate_velocity`): validates both sprints selected, swaps if out of order, queries Jira, computes velocities, independently suppresses each metric when its attributed total is 0, persists to `VelocityCache.properties` preserving other project combinations, reruns on success.
- [x] 2.12 Implement Reset Values handler (`_handle_reset_values`): restores `projection_start_sprint`/`projection_end_sprint` from the session-open baseline, then `st.rerun()`. Does not touch velocities or the properties file.
- [x] 2.13 Ran `python -m pytest tests/` — 14/14 pass. Parse-checked all five Python files. Screenshots for the visual dirty/reset/insufficient-data flows deferred per batch-mode agreement.

### [x] 3.0 Projection Display

Render the projected-remaining-sprints output using velocity values (from the cache or a just-completed recalculation) and the remaining-work figures computed locally from `st.session_state["hierarchy_data"]` (no new Jira calls). Includes two KPI cards (Projected Sprints by Ticket Velocity, Projected Sprints by Point Velocity — each with the `math.ceil()` integer, raw decimal, and input breakdown), a two-row summary table (Ticket-based vs. Point-based), the null-story-points warning counting remaining tickets without points, and graceful per-card "Insufficient data" suppression when a velocity is missing or zero.

#### 3.0 Proof Artifact(s)

- Screenshot: `06-proofs/06-task-03-full-projection.png` — Projection tab fully populated: config panel on top with real velocities, two KPI cards with ceiling-integer projected sprints and their decimal/inputs sub-lines, summary table beneath with both Ticket-based and Point-based rows.
- Screenshot: `06-proofs/06-task-03-null-points-warning.png` — The "⚠ N of M remaining tickets have no Story Points assigned" warning visible next to/beneath the point-velocity card for a release known to have unsized tickets.
- Screenshot: `06-proofs/06-task-03-one-card-suppressed.png` — Scenario where point velocity is zero/missing and Card B is replaced with an "Insufficient data" message while Card A still shows a projection and the summary table renders with "N/A" in the missing row.
- CLI/Manual check: Changing the Target Version in the left-nav sidebar updates the remaining-ticket count, remaining-points sum, and projected-sprints numbers without re-fetching velocity (velocity persists because it is keyed by project combination only), demonstrating the caching boundary is correct.

#### 3.0 Tasks

- [x] 3.1 Implement `_compute_remaining_work(hierarchy_data)` — walks the hierarchy to Work Tickets, skips Done/Resolved, returns `{remaining_ticket_count, remaining_story_points, tickets_without_points}`. Null story points treated as 0 for the sum; both None and 0 counted as `tickets_without_points`.
- [x] 3.2 Implement `_compute_projections(remaining, ticket_velocity, point_velocity)` — returns integers (via `math.ceil`) plus raw decimals for each metric; `None` when the velocity is missing or `<= 0`.
- [x] 3.3 Implement `_render_projection_kpi_cards(...)` — two cards in `st.columns(2)`, HTML/CSS styled consistently with the Report tab. "Insufficient data" card rendered when a metric is `None`.
- [x] 3.4 Implement `_render_projection_summary_table(...)` — 4-column HTML table (Metric, Remaining, Velocity per sprint, Projected Sprints) with two rows; "N/A" for missing cells.
- [x] 3.5 Implement `_render_null_points_warning(...)` — shown only when any remaining ticket is missing story points, with the format specified in the spec.
- [x] 3.6 Chained them in `render_projection_tab()`: config panel → button handlers → (if any velocity available) KPI cards + null-points warning + summary table. Empty-state message shown only when both velocities are missing.
- [x] 3.7 Verified via smoke test: synthetic hierarchy with 3 remaining tickets (one with null points) produces `ticket_velocity=1.5` → 2 sprints, `point_velocity=2.0` → 3 sprints, `tickets_without_points=1`. Switching hierarchy (simulated) updates projections without touching cached velocities.
- [x] 3.8 Screenshots deferred to the user per batch-mode agreement.
- [x] 3.9 Appended a Projection-tab entry to `CLAUDE.md` "Implementation Summary" section (also updated the date, added `velocity_calculator.py` / `velocity_cache.py` / `tests/` to the Files list, and extended `jira_client.py`'s description).
