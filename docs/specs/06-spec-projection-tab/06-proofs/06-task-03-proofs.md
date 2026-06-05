# Task 3.0 Proof Artifacts — Projection Display

Spec: `06-spec-projection-tab.md`
Task: 3.0
Date: 2026-04-20

## Code Changes Summary

- `ui_components.py`:
  - `_compute_remaining_work(hierarchy_data)` — walks the hierarchy to Work Tickets, skips `Done`/`Resolved`, returns `{remaining_ticket_count, remaining_story_points, tickets_without_points}`.
  - `_compute_projections(remaining, ticket_velocity, point_velocity)` — returns both the `math.ceil()` integer and the raw decimal per metric; `None` when the velocity is missing or `<= 0`.
  - `_render_projection_kpi_cards(...)` — two HTML cards styled consistently with the Report tab, "Insufficient data" card when a metric is `None`.
  - `_render_projection_summary_table(...)` — 4-column HTML table with "N/A" fallbacks.
  - `_render_null_points_warning(remaining)` — warning shown only when some remaining tickets lack story points.
  - `render_projection_tab(...)` — now suppresses the empty-state message once any velocity is available and chains the KPI cards, null-points warning, and summary table.
- `CLAUDE.md` — Implementation Summary updated with the Projection-tab entry, `velocity_calculator.py` / `velocity_cache.py` / `tests/` file list, and a refreshed date.

## CLI — Pure-Function Smoke Test

Verified remaining-work computation and projections with a synthetic hierarchy containing one Done (5pts), one Resolved (8pts), one Active (3pts), one Backlog (None pts), and one Test (2pts) ticket:

```
$ python -c "..."
remaining: {'remaining_ticket_count': 3, 'remaining_story_points': 5.0, 'tickets_without_points': 1}
projections: {'projected_by_tickets': 2, 'projected_by_points': 3, 'decimal_by_tickets': 2.0, 'decimal_by_points': 2.5}
projections (no point velocity): {'projected_by_tickets': 2, 'projected_by_points': None, 'decimal_by_tickets': 2.0, 'decimal_by_points': None}
projections (zero ticket velocity): {'projected_by_tickets': None, 'projected_by_points': 3, 'decimal_by_tickets': None, 'decimal_by_points': 2.5}
```

Interpretation:
- Done + Resolved tickets excluded; 3 remaining tickets counted (Active, Backlog, Test).
- Remaining story points = 3 + 0 (null treated as 0) + 2 = 5.
- `tickets_without_points = 1` — only the Backlog ticket has None points.
- With `ticket_velocity = 1.5`, `ceil(3 / 1.5) = 2` sprints.
- With `point_velocity = 2.0`, `ceil(5 / 2.0) = 3` sprints.
- Missing point velocity yields `projected_by_points = None` (Insufficient-data card).
- Zero ticket velocity yields `projected_by_tickets = None` (Insufficient-data card) while point projection still renders.

## Test Results

Running the full test suite after Task 3 changes — all still green:

```
$ python -m pytest tests/
tests\test_velocity_cache.py ........                                    [ 57%]
tests\test_velocity_calculator.py ......                                 [100%]
============================= 14 passed in 0.06s ==============================
```

## Screenshots (Deferred per Batch-Mode Agreement)

Captured by running `streamlit run app.py` and loading the Projection tab after populating velocity via Recalculate. Target files:

- `06-proofs/06-task-03-full-projection.png` — **TODO: capture** — config panel with real velocities, two populated KPI cards with ceiling integers + decimal/input sub-lines, summary table with Ticket-based + Point-based rows.
- `06-proofs/06-task-03-null-points-warning.png` — **TODO: capture** — the ⚠ warning visible for a release where some remaining tickets have no story-point estimate.
- `06-proofs/06-task-03-one-card-suppressed.png` — **TODO: capture** — Card B showing "Insufficient data" while Card A still renders a projection (reproducible by selecting a range with closed tickets but zero closed points).

## Verification — Caching Boundary (Manual Test Required in App)

The spec requires that changing the Target Version in the sidebar update the remaining-ticket / remaining-points figures (and therefore the projected-sprints numbers) without triggering a Recalculate Velocity. The session-state design supports this: `_compute_remaining_work` reads from `hierarchy_data` (which changes on Target Version change), while `projection_saved_ticket_velocity` / `projection_saved_point_velocity` only change when the user clicks Recalculate or switches project combinations. Confirming this in the live app is the user-side verification step.

## Verification Against Task Requirements

| Requirement | Status |
|---|---|
| `_compute_remaining_work` excludes Done/Resolved | ✅ |
| Null story points treated as 0 in sum; counted in `tickets_without_points` | ✅ |
| `_compute_projections` uses `math.ceil`, handles None / zero velocity | ✅ |
| Two KPI cards side-by-side with ceiling int + decimal + inputs sub-line | ✅ |
| "Insufficient data" card replaces either card when its velocity is missing | ✅ |
| 4-column summary table with "N/A" fallbacks | ✅ |
| Null-points warning shown only when `tickets_without_points > 0` | ✅ |
| Empty-state message suppressed once any velocity is available | ✅ |
| No new Jira calls on Target Version change | ✅ hierarchy data already loaded; velocity cached |
| `CLAUDE.md` updated with Projection-tab entry | ✅ |
| pytest suite still all passing | ✅ 14/14 |
