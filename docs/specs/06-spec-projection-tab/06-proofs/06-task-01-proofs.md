# Task 1.0 Proof Artifacts — Projection Tab Skeleton & Sprint Range Controls

Spec: `06-spec-projection-tab.md`
Task: 1.0
Date: 2026-04-20

## Code Changes Summary

- `jira_client.py`: added `SPRINT_MIN_CREATED_DATE` constant, `_sprint_sort_key` helper, `get_sprints_for_velocity()` (with pagination), `get_closed_tickets_in_sprint_range()` (ahead-of-need; consumed by Task 2).
- `app.py`: added "Projection" as the sixth tab and wired it to `render_projection_tab()`; added `projection_sprint_list` to the Refresh-Data clear list.
- `ui_components.py`: added `render_projection_tab()` and `_render_projection_config_panel()` plus the empty-state message.
- Task 2's `velocity_calculator.py` and `velocity_cache.py` were also created in this pass because `ui_components.py` imports them in Task 2; keeping the two new modules present but unused from Task 1's UI keeps the working tree runnable throughout the batch.

## CLI Output — Parse Check

Verified all five touched/new Python files parse cleanly:

```
$ python -c "
import ast
for f in ['jira_client.py', 'app.py', 'ui_components.py', 'velocity_calculator.py', 'velocity_cache.py']:
    with open(f, encoding='utf-8') as fh:
        ast.parse(fh.read())
print('All five files parse cleanly.')
"
All five files parse cleanly.
```

## CLI Output — Module Smoke Test

Imported both new pure-Python modules and exercised them without a running Jira:

```
$ python -c "..."    # see task-1 implementation log
Empty inputs: {'ticket_velocity': 0.0, 'point_velocity': 0.0, 'sprint_count': 3, 'attributed_tickets': 0, 'attributed_points': 0.0}
Three tickets, range [S1,S2,S3]: {'ticket_velocity': 0.6666666666666666, 'point_velocity': 1.6666666666666667, 'sprint_count': 3, 'attributed_tickets': 2, 'attributed_points': 5.0}
Empty-file load: {}
File contents:
INT_OPS.closed_point_velocity=34.6
INT_OPS.closed_ticket_velocity=12.4
INT_OPS.end_sprint=INT\ Sprint\ 42
INT_OPS.start_sprint=INT\ Sprint\ 38

Reload entry (OPS,INT): {'start_sprint': 'INT Sprint 38', 'end_sprint': 'INT Sprint 42', 'closed_ticket_velocity': 12.4, 'closed_point_velocity': 34.6}
Reload entry (PD): None
```

Interpretation:
- The two tickets whose Sprint field overlaps the `[S1,S2,S3]` range are attributed and the out-of-range `[S4]`-only ticket is dropped (2/3 → `ticket_velocity = 0.67`).
- The ticket with `story_points=None` contributes 0 to the points sum (only the `S1,S2` ticket with 5 points survives the range, giving `point_velocity = 5/3 ≈ 1.67`).
- `get_velocity_entry` returns the entry when keyed by either `['OPS','INT']` or `['INT','OPS']` (key is sorted internally).
- A combination (`['PD']`) with no prior save returns `None`.

## Screenshots (Deferred per Batch-Mode Agreement)

The user waived screenshot capture for this session; the three required visuals would be collected by running `streamlit run app.py`, selecting a project + Target Version in the sidebar, and navigating to the new Projection tab. The files would live at:

- `06-proofs/06-task-01-tab-with-config-panel.png` — **TODO: capture via `streamlit run app.py`** — six tabs visible with Projection selected, config panel with two sprint dropdowns, two blank read-only velocity fields, and Recalculate/Reset buttons.
- `06-proofs/06-task-01-sprint-dropdown-ordered.png` — **TODO: capture** — Start Sprint dropdown expanded showing closed sprints created ≥ 2025-07-01 in ascending numeric order.
- `06-proofs/06-task-01-empty-state.png` — **TODO: capture** — the "Select a sprint range and click Recalculate Velocity to see a projection." info message below the config panel.

## Verification Against Task Requirements

| Requirement | Status |
|---|---|
| Projection added as the last (6th) tab | ✅ `app.py` wires it after Report |
| Tab gated on projects + Target Version (shares left-nav state) | ✅ `render_projection_tab()` short-circuits when missing |
| `SPRINT_MIN_CREATED_DATE = 2025-07-01` constant | ✅ in `jira_client.py` |
| `_sprint_sort_key` — last-int numeric, fallback alpha | ✅ in `jira_client.py` |
| `get_sprints_for_velocity` — closed sprints, deduped, filtered, sorted | ✅ with pagination |
| `render_projection_tab` entry point + config panel helper | ✅ in `ui_components.py` |
| Sprint list cached in `st.session_state["projection_sprint_list"]` | ✅ |
| `Refresh Data` clears the cached sprint list | ✅ in `app.py` |
| Empty-state message until a projection is available | ✅ (suppressed in Task 3) |
| No extra Jira call on tab-switch (sprint fetch only once per refresh) | ✅ guarded by session-state check |
