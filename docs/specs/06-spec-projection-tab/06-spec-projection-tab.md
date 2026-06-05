# 06-spec-projection-tab.md

## Introduction/Overview

The Release Ticket Viewer application currently has five tabs (Overview, Progress, Sprints, Report). This feature adds a sixth "Projection" tab that estimates how many additional sprints are required to finish the remaining Work Tickets for the selected Target Version. The projection is calculated two ways — by closed-ticket velocity and by closed-story-point velocity — over a user-chosen range of prior sprints. The velocity inputs and outputs are persisted between sessions in a new `VelocityCache.properties` file alongside `config.properties`, so users do not need to recompute them every time they open the tool.

## Goals

- Provide a clear, at-a-glance estimate of the number of sprints remaining to complete the selected release.
- Offer two independent projection methods (tickets-per-sprint and points-per-sprint) so users can cross-check estimates.
- Let users control the velocity baseline via an editable start/end sprint range with visible "dirty" feedback.
- Persist velocity state per project-combination in `VelocityCache.properties` so the tab opens pre-populated on subsequent runs.
- Require no changes to existing tabs and no additional load time when switching tabs (projection reuses already-loaded hierarchy data for the "remaining work" side).

## User Stories

- **As a release manager**, I want to see an estimate of how many sprints are left to finish this release so that I can communicate a credible delivery horizon to stakeholders.
- **As a release manager**, I want two independent projection methods (by ticket count and by story points) so that I can spot disagreement and dig deeper before committing to a date.
- **As a release manager**, I want to choose which past sprints feed the velocity calculation so that I can exclude outlier sprints (holidays, re-orgs, big launches) from the baseline.
- **As a release manager**, I want my velocity choices saved between sessions so that I don't have to re-pick sprints every time I open the tool.
- **As a release manager**, I want a clear visual cue when I've edited the sprint range but not yet recalculated so that I don't mistake stale velocity numbers for fresh ones.
- **As a release manager**, I want to see a warning when some remaining tickets have no story-point estimate so that I know the point-based projection is optimistic.

## Demoable Units of Work

### Unit 1: Projection Tab Skeleton & Sprint Range Controls

**Purpose:** Add the "Projection" tab to the application and render the configuration panel with sprint-range dropdowns and read-only velocity displays. Establishes the UI scaffolding without yet computing or persisting velocity.

**Functional Requirements:**
- The system shall add a "Projection" tab as the last tab (after "Report") in `app.py`, wired up to a new `render_projection_tab()` entry point in `ui_components.py`.
- The system shall render the Projection tab contents only when the user has selected at least one project and a Target Version in the left-nav sidebar (consistent with existing tab gating). The left nav shall not change.
- The system shall not trigger any additional data load or Jira query when switching **into** the Projection tab from another tab — all data used by the tab must come from session state (hierarchy data) or from the new `VelocityCache.properties` file. One-time per-refresh sprint list fetches triggered by opening the tab are acceptable and must be cached in session state.
- The system shall add a new helper `get_sprints_for_velocity(client, project_keys)` to `jira_client.py` that fetches sprints from the Jira Agile API (`board/{id}/sprint`) for each selected project, then:
  - Filters to sprints whose Jira `createdDate` is on or after `2025-07-01`.
  - Filters to sprints with `state == "closed"` only (active/future sprints are excluded — only completed sprints are valid velocity inputs).
  - Deduplicates by sprint name (if two boards return the same sprint name, one entry is kept).
  - Sorts ascending by the last integer found in the sprint name (e.g., "INT Sprint 42" → 42). Names containing no integer sort at the end, alphabetically.
  - Returns an ordered list of sprint names.
- The system shall render a **Velocity Configuration panel** at the top of the tab containing:
  - A "Start Sprint" selectbox populated with the ordered sprint list from the helper above.
  - An "End Sprint" selectbox populated with the same list.
  - A read-only "Closed Ticket Velocity" display (label + number, initially blank).
  - A read-only "Closed Point Velocity" display (label + number, initially blank).
  - A "Recalculate Velocity" button (non-functional in this unit — a stub that does nothing is acceptable).
  - A "Reset Values" button (non-functional in this unit).
- The system shall default both sprint selectboxes to empty (no selection) when `VelocityCache.properties` has no matching entry for the current project combination.
- The tab body below the config panel shall show an empty state message such as "Select a sprint range and click Recalculate Velocity to see a projection." when velocity values are not yet available.

**Proof Artifacts:**
- Screenshot: The Release Ticket Viewer with 6 tabs visible, Projection tab selected, showing the config panel with populated Start/End sprint dropdowns and read-only velocity fields.
- Screenshot: The sprint dropdown expanded, showing sprints ordered by their numeric suffix (e.g., "INT Sprint 38", "INT Sprint 39", …) and containing only closed sprints created on or after 2025-07-01.
- Screenshot: Empty state message visible in the projection body when no velocity has been calculated.

### Unit 2: Velocity Calculation, Persistence, and Dirty-State Feedback

**Purpose:** Make the config panel functional. Clicking Recalculate Velocity queries Jira for historical closed tickets, computes both velocities, updates the panel's read-only displays, and persists the result to `VelocityCache.properties`. Reset Values and red-highlight "dirty" feedback also work.

**Functional Requirements:**
- The system shall add a new function `get_closed_tickets_in_sprint_range(client, project_keys, sprint_names)` to `jira_client.py` that issues a JQL query against the selected projects scoped to the inclusive list of sprint names. The query shall fetch fields: `summary`, `status`, `issuetype`, `resolution`, `customfield_10004` (story points), `customfield_10007` (sprint), and return the raw list of issues. The JQL shall include `statusCategory = Done` (or equivalent `status in (Done, Resolved)`) to restrict to closed tickets. Epics and Initiatives are **not** excluded (per user answer — "all tickets in the selected projects closed in those prior sprints").
- The system shall add a new module `velocity_calculator.py` exposing `calculate_velocity(closed_issues, sprint_names)` that returns a dict `{ticket_velocity, point_velocity, sprint_count, attributed_tickets, attributed_points}` where:
  - A closed ticket is **attributed** to exactly one sprint — the **last** name in its Sprint field (`customfield_10007`) that is also in the selected `sprint_names` range.
  - Tickets whose last in-range sprint falls outside the range are dropped (should not occur given the JQL filter, but handled defensively).
  - `ticket_velocity = attributed_tickets / sprint_count` as a float.
  - `point_velocity = attributed_points / sprint_count` as a float, where `attributed_points` is the sum of `customfield_10004` across attributed tickets (nulls treated as 0 for the sum).
  - `sprint_count = number of sprints in the user-selected range` (end_index − start_index + 1, ordered as described in Unit 1).
- The system shall add a new module `velocity_cache.py` exposing:
  - `load_velocity_cache(path) -> dict` — parses a Java-style properties file into a flat dict.
  - `get_velocity_entry(cache, project_keys) -> dict | None` — returns the entry for the project combination, where the cache key is the sorted, underscore-joined project keys (e.g., `INT_OPS` for projects `OPS`, `INT`). Fields stored per entry: `start_sprint`, `end_sprint`, `closed_ticket_velocity`, `closed_point_velocity`.
  - `set_velocity_entry(cache, project_keys, entry)` — updates the in-memory dict.
  - `save_velocity_cache(path, cache)` — writes the dict back to the properties file, preserving existing entries for other project combinations. Values containing characters illegal in `.properties` keys/values (spaces, colons, equals signs) shall be escaped using standard `.properties` escaping (`\ `, `\:`, `\=`).
- The system shall locate `VelocityCache.properties` in the same directory as `config.properties` (the working directory). Creating the file on first save is acceptable; the file shall not be committed (add to `.gitignore`).
- The system shall, on Projection tab render, load `VelocityCache.properties`, look up the entry for the current project combination, and if found:
  - Prefill the Start Sprint and End Sprint selectboxes from the cached values.
  - Prefill the read-only velocity displays from the cached values.
  - Snapshot the loaded start/end sprint values into session state as the "session-open baseline" for the Reset Values button (per Q8-B).
- The system shall, when the user clicks **Recalculate Velocity**:
  - Validate that both Start Sprint and End Sprint are selected. If not, show an error message inline and abort.
  - If the user selected Start Sprint after End Sprint in the ordered list, swap them internally before proceeding (no error shown).
  - Fetch closed tickets via `get_closed_tickets_in_sprint_range(...)` with the inclusive list of sprint names between (and including) start and end.
  - Compute velocities via `calculate_velocity(...)`.
  - If `attributed_tickets == 0` (no tickets closed in the range), display warning "Insufficient data — no tickets closed in selected range" and do **not** overwrite the displayed ticket velocity or persist.
  - If `attributed_points == 0` (no points closed in the range), display warning "Insufficient data — no story points closed in selected range" and do **not** overwrite the displayed point velocity or persist **that** number. Per Q10-A, each metric is suppressed independently.
  - If at least one metric is valid, update the read-only velocity displays and call `set_velocity_entry(...)` + `save_velocity_cache(...)` for the current project combination. Only the successfully-computed metrics are persisted; a pre-existing value for a suppressed metric is left unchanged in the file.
  - Clear the "dirty" state after a successful save (see next bullet).
- The system shall highlight the Start Sprint and End Sprint selectbox inputs in **red** (e.g., red border via CSS on the `div[data-baseweb="select"]` wrapper, or red-colored helper label) as soon as the user changes either value away from the currently-saved-cache value. The red highlight shall clear when:
  - The user clicks Recalculate Velocity and it succeeds (the cache is then updated to match the inputs), OR
  - The user clicks Reset Values (the inputs snap back to the session-open values).
  - The red highlight applies **only to the sprint input controls** — the velocity number displays do not turn red (per Q9-A).
- The system shall, when the user clicks **Reset Values**, set the Start Sprint and End Sprint selectboxes back to the "session-open baseline" snapshot stored when the tab first rendered (per Q8-B). Reset Values does **not** recompute or overwrite velocity numbers, and does **not** write to `VelocityCache.properties`.

**Proof Artifacts:**
- Screenshot: After clicking Recalculate Velocity with a valid sprint range, the read-only Closed Ticket Velocity and Closed Point Velocity displays show computed numbers.
- Screenshot: `VelocityCache.properties` file contents after save, showing entries like `INT_OPS.start_sprint=INT\ Sprint\ 38`, `INT_OPS.end_sprint=INT\ Sprint\ 42`, `INT_OPS.closed_ticket_velocity=12.4`, `INT_OPS.closed_point_velocity=34.6`.
- Screenshot: The Start Sprint dropdown highlighted with a red border after the user changes its value from the saved-cache value (velocity numbers remain un-red).
- Screenshot: After clicking Reset Values, the sprint dropdowns restore to their session-open values and the red border clears.
- Screenshot: Warning message when a selected range has 0 closed tickets or 0 story points, with the corresponding velocity display suppressed (prior value preserved).
- Test: `velocity_calculator.calculate_velocity()` unit test covering: multi-sprint ticket attributed to its last in-range sprint, null story points treated as 0, 0-closed-ticket edge case returning `ticket_velocity = 0`, sprint_count matching inclusive range size.
- Test: `velocity_cache` round-trip test (load → set → save → reload) preserving both the newly-added project combination and pre-existing entries for other combinations.

### Unit 3: Projection Display

**Purpose:** Render the actual projected-remaining-sprints output using the velocity values (from Unit 2) and the remaining-work data derived from the already-loaded hierarchy. Includes both KPI cards, a summary table, and the null-story-points warning.

**Functional Requirements:**
- The system shall compute **remaining work** from `st.session_state["hierarchy_data"]` (no new Jira calls) as:
  - `remaining_ticket_count` — count of Work Tickets (i.e., leaf nodes under Work Epics) in the current hierarchy whose `status` is NOT in {`Done`, `Resolved`}.
  - `remaining_story_points` — sum of `story_points` across those same tickets (nulls treated as 0).
  - `tickets_without_points` — count of those same remaining tickets whose `story_points` is null/missing.
- The system shall compute projections when both velocity values are available and non-zero:
  - `projected_sprints_by_tickets = ceil(remaining_ticket_count / closed_ticket_velocity)`
  - `projected_sprints_by_points = ceil(remaining_story_points / closed_point_velocity)`
- The system shall render **two KPI-style cards** side-by-side below the config panel:
  - Card A — "Projected Sprints (by Ticket Velocity)": shows the ceiling integer prominently (e.g., `5 sprints`), with a smaller sub-line showing the raw decimal (`4.83`) and the inputs used (`58 remaining ÷ 12.0 per sprint`).
  - Card B — "Projected Sprints (by Point Velocity)": shows the ceiling integer prominently, with a smaller sub-line showing the raw decimal and the inputs used (`174 pts remaining ÷ 34.6 per sprint`).
- The system shall render a **summary table** below the KPI cards with columns: Metric, Remaining, Velocity (per sprint), Projected Sprints. Two rows: one for Ticket-based, one for Point-based.
- The system shall, below the point-velocity card (or as a caption in the summary table's point row), display a warning formatted like "⚠ N of M remaining tickets have no Story Points assigned — point projection treats them as 0 and is likely optimistic." Shown only when `tickets_without_points > 0`. Per Q4-D.
- The system shall suppress a KPI card and show a "Insufficient data" inline message in its place when the corresponding velocity is 0 or the cache does not contain a value for that metric. Per Q10-A. The summary table shall still render, with a dash or "N/A" in the missing rows.
- The system shall show a friendly blank state in the projection area when no velocity values are present at all (first visit, nothing saved yet) — reinforcing the Unit 1 empty-state message.

**Proof Artifacts:**
- Screenshot: Projection tab fully populated — config panel on top, two KPI cards showing ceiling-integer projected sprints with decimal and input sub-lines, summary table beneath.
- Screenshot: The null-points warning visible with a realistic "⚠ 7 of 58 remaining tickets have no Story Points assigned" message.
- Screenshot: Scenario where only ticket velocity is available (point velocity suppressed) — Card A shows a projection, Card B shows "Insufficient data".
- CLI/Manual check: Selecting a different Target Version in the left nav updates `remaining_ticket_count` and `remaining_story_points` (and thus the projection) without re-fetching velocity, because velocity is keyed by project combination only, not Target Version.

## Non-Goals (Out of Scope)

1. **No changes to existing tabs.** Overview, Progress, Sprints, and Report are untouched — including their styling, data flow, and any session-state keys they already use.
2. **No persistence of the raw historical-ticket query results.** Only the computed velocity numbers (plus the sprint range and project-combination key) are persisted. Raw closed-ticket lists are fetched on demand when Recalculate Velocity is clicked.
3. **No auto-refresh of velocity** when the user clicks the sidebar's "Refresh Data" button. Velocity is only refreshed by the Recalculate Velocity button in the Projection tab.
4. **No Agile API call on every tab switch.** The sprint list for the dropdowns is fetched once per session (or once per "Refresh Data") and cached in `st.session_state`.
5. **No historical trending or burndown chart.** This feature produces a single scalar projection, not a time-series visualization.
6. **No per-Target-Version velocity caching.** `VelocityCache.properties` keys by project combination only; different releases share the same saved range and velocities unless the user clicks Recalculate Velocity (per Q6-A).
7. **No confidence intervals or stochastic modeling.** The projection is a simple `remaining ÷ velocity = sprints` division with a ceiling, not a Monte Carlo or range forecast.
8. **No modification of `config.properties`** — the velocity cache lives in its own file.
9. **No automatic sprint-range defaults on first visit.** The user must pick start/end sprints and click Recalculate Velocity before seeing a projection (per Q7-A).
10. **No validation of sprint name sequence gaps.** If the user picks a range that skips sprints (possible when a sprint was created before 2025-07-01 and filtered out), the velocity divisor uses the count of in-range sprints actually shown in the dropdown, not the numeric gap between them.

## Design Considerations

The Projection tab should visually echo the existing tabs — Streamlit's default layout with the sidebar unchanged and the main content stacked vertically inside `st.tab` contents. Specific UI notes:

- **Config panel styling:** Use a bordered container (`st.container(border=True)`) at the top of the tab for the sprint selectors, velocity displays, and two buttons. Layout within the panel is a 2-column-over-buttons arrangement:
  - Row 1: Start Sprint (left) | End Sprint (right)
  - Row 2: Closed Ticket Velocity (left, read-only) | Closed Point Velocity (right, read-only)
  - Row 3: Recalculate Velocity (primary button) | Reset Values (secondary button)
- **Red-highlight:** Implement via a Streamlit CSS injection or by wrapping the selectbox in an `st.markdown` container with a conditional class. The goal is a clearly visible red border (`2px solid #dc2626` or similar) around the input, not a red text color.
- **KPI cards:** Reuse the styling approach from the Report tab's KPI cards for consistency (dark value, lighter sub-line).
- **Summary table:** Plain HTML table with minimal styling, matching the Progress tab's existing `render_progress_table` table style for visual consistency.
- **Warnings:** Use `st.warning` for the null-points warning and for the insufficient-data messages. Use `st.error` only for true user errors (e.g., clicking Recalculate with no sprint selected).

## Repository Standards

- **Python:** Follow the existing module-per-concern pattern used by the repo (`jira_client.py`, `hierarchy_builder.py`, `ui_components.py`, `version_checker.py`). Add `velocity_calculator.py` and `velocity_cache.py` as new sibling modules rather than piling logic into `ui_components.py`.
- **Jira field IDs:** Reference custom fields by the constants already defined in `jira_client.py` (`FIELD_STORY_POINTS_TOTAL`, `FIELD_SPRINT`). Do not hardcode `customfield_10004` or `customfield_10007` in new code — import and reuse.
- **Session state:** All cross-rerender state goes through `st.session_state` keyed with the `projection_` prefix (e.g., `projection_sprint_list`, `projection_saved_start`, `projection_session_open_start`, etc.) to avoid clashing with existing keys used by other tabs.
- **Error handling:** Match the existing pattern in `init_jira_connection()` — catch `ConnectionError`, `ValueError`, and show `st.error` messages; do not let exceptions propagate to the user.
- **No new dependencies:** Implement properties file read/write in plain Python using the existing approach in `jira_client.load_config()` rather than adding `jproperties` or a similar library.
- **Commit message style:** Match the repo's existing conventional-commit style (`feat:`, `fix:`, `docs:`) already in use on `main`.
- **Testing:** Existing repo has no test suite, but the two new pure-Python modules (`velocity_calculator.py`, `velocity_cache.py`) are simple enough to unit-test; add a `tests/` directory with `pytest`-style tests for at least those two modules.
- **Cross-platform:** Per CLAUDE.md the tool must run on Windows and macOS. Use `os.path.join` / `pathlib.Path` for any file paths; never hardcode `/` or `\`.

## Technical Considerations

- **Sprint numeric ordering:** The sprint-name sort key is the **last** `\d+` match in the name. "INT Sprint 42" → 42, "PD Sprint 7 (reopen)" → 7. Sprint names with no digit match are sorted after all numeric sprints, alphabetically by name. This choice avoids relying on Agile API `startDate` (which some sprints lack if not yet scheduled) and handles naming conventions across projects uniformly.
- **Closed-sprint filter:** The Agile API is queried with `state=closed` so that the dropdown only contains completed sprints. Active/future sprints are excluded because a partially-complete sprint's velocity is not final.
- **createdDate filter:** The July 1, 2025 cutoff is hardcoded as a module-level constant (`SPRINT_MIN_CREATED_DATE = "2025-07-01"`). Sprints whose Agile API `createdDate` is before this date are filtered out client-side. If a sprint object lacks `createdDate`, it is excluded (conservative).
- **JQL construction:** `get_closed_tickets_in_sprint_range` must quote sprint names with embedded spaces correctly in JQL: `sprint in ("INT Sprint 40", "INT Sprint 41") AND project in (INT, OPS) AND statusCategory = Done`. Reuse the client's existing `search_jql` helper and pagination.
- **Attribution to last sprint:** For each closed ticket returned by JQL, walk the ticket's Sprint field (a list of sprint names in Jira's stored order) backwards to find the first entry that is in the user's selected `sprint_names` range; that is the sprint it is attributed to. Tickets whose last in-range sprint is not in the range (defensive guard only — JQL should prevent this) are dropped from the count.
- **Story points treated as 0:** `customfield_10004` nulls are treated as 0 in both the numerator (sum of remaining points) and in the attributed-points sum (for velocity). The `tickets_without_points` warning communicates this assumption.
- **Ceiling function:** Use `math.ceil()` for projected-sprints display. Handle `float('nan')` and `float('inf')` defensively — if a velocity is exactly 0, suppress that card entirely rather than dividing.
- **`VelocityCache.properties` format:** Same parsing approach as `config.properties` — `key=value` per line, `#` comments, no sections. Escape spaces in values with `\ ` and colons/equals with `\:`, `\=` on write; unescape on read. Preserve ordering of entries when rewriting the file if feasible (nice-to-have, not required).
- **Project-combination key:** `"_".join(sorted(project_keys))` — e.g., projects `["OPS","INT"]` → key `INT_OPS`. This key is prefixed to every field name, dot-separated: `INT_OPS.start_sprint=...`.
- **Performance expectation:** The new JQL query on Recalculate Velocity is the only expensive operation. For a 3–5 sprint range in a medium project, this should return well under 500 tickets and complete in <5 seconds. No pagination tuning or concurrency needed beyond what `jira_client` already provides.
- **Session vs. file state separation:** The "session-open baseline" (for Reset Values) is kept in `st.session_state` only and is **never** written to the properties file. The properties file always reflects the last Recalculate Velocity success.
- **Refresh Data interaction:** When the user clicks the sidebar's "Refresh Data", the `projection_sprint_list` session key should be cleared alongside the existing cleared keys so the Agile API is re-queried for an updated sprint list. Velocity cache file contents are **not** cleared on Refresh Data — they persist to disk.

## Security Considerations

- **No new credentials** are introduced. `VelocityCache.properties` contains only project keys, sprint names, and numeric velocities — no tokens or secrets.
- **`VelocityCache.properties` must be `.gitignore`d** to avoid inadvertently committing user-specific workspace state. Add the entry to `.gitignore` as part of Unit 2's implementation.
- **No new Jira scopes needed.** The new `get_sprints_for_velocity` and `get_closed_tickets_in_sprint_range` calls use the same authenticated REST/Agile endpoints the app already reaches today.
- **Proof artifacts:** Screenshots for proofs should avoid capturing the Jira URL or email from `config.properties`. If the top status bar of the app shows them, blur or crop before committing to `06-proofs/`.

## Success Metrics

1. **Load time unchanged for other tabs:** Switching between Overview, Progress, Sprints, and Report tabs shall not take measurably longer after the Projection tab is added. Target: no regression above 100 ms.
2. **Velocity persistence works across sessions:** After a user clicks Recalculate Velocity and restarts the Streamlit app, reopening the Projection tab for the same project combination shall immediately display the previously-computed velocity numbers without any Recalculate action.
3. **Dirty-state visibility:** When a user changes a sprint dropdown from its saved value, the red border appears within one Streamlit rerun (<200 ms), and disappears within one rerun after Reset Values or a successful Recalculate.
4. **Insufficient-data gracefully handled:** Selecting a range with 0 closed tickets produces a warning and an intact UI with no stack trace or blank screen.
5. **Projection accuracy:** For a manually-verified release with known closed-ticket counts per sprint, the computed `closed_ticket_velocity` matches a hand-calculated value to within floating-point precision.

## Open Questions

1. Should the red-highlight also fire when the user has cached values but **no** session-open baseline yet (i.e., on literally the first render of the tab this session)? Current spec says the baseline is snapshotted on tab-render, so no false positive — but worth confirming if a Reset before any edit should be a no-op (current spec: yes, no-op).
2. If `VelocityCache.properties` contains a malformed or partially-corrupted entry (e.g., someone hand-edited it and broke the escaping), should the app quietly ignore the entry, show a warning in the tab, or refuse to start? Current spec implies graceful ignore — acceptable or stricter behavior desired?
3. Does the user want the `VelocityCache.properties` file committed to the repo as a sample (with a leading `#` comment explaining it is user-local), or kept fully out of the repo? Current spec: fully out (gitignored).
