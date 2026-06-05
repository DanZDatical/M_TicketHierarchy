# Task 1.0 Proofs — Multi-project guard

Spec: [`07-spec-projection-rework.md`](../07-spec-projection-rework.md)
Task: [`07-tasks-projection-rework.md`](../07-tasks-projection-rework.md#10-multi-project-guard-for-the-projection-tab)

## Code Changes

### Pure-function guard helper (testable)

Added to `ui_components.py` immediately after the Projection-tab section banner:

```python
def _is_multi_project_blocked(project_keys):
    """Return True if the Projection tab should be blocked for multi-project.

    Projection math assumes a single team's velocity; combining projects
    produces a misleading number. The tab explicitly refuses the multi-project
    case rather than silently averaging across teams. Spec 07.
    """
    if not project_keys:
        return False
    return len(project_keys) > 1
```

### Centered-message renderer

```python
def _render_multi_project_blocked_message():
    """Render the centered 'multiple projects not supported' message.

    Replaces the entire Projection tab body when the multi-project guard
    trips. Uses h3-equivalent size and vertical padding so the message sits
    centered in the tab area. Spec 07.
    """
    st.markdown(
        '<div style="text-align:center; padding-top:4rem;">'
        '<h3>Multiple Projects not supported for Projection</h3>'
        '</div>',
        unsafe_allow_html=True,
    )
```

### Wiring at the top of `render_projection_tab`

Inserted immediately after the empty-`selected_project_keys` guard and before ANY sprint loading or cache access:

```python
if not selected_project_keys:
    st.info("Select one or more projects from the sidebar to begin.")
    return

if _is_multi_project_blocked(selected_project_keys):
    _render_multi_project_blocked_message()
    return

if "projection_sprint_list" not in st.session_state:
    ...
```

Short-circuits BEFORE `get_sprints_for_velocity` is called, before cache is loaded, before any widgets are created. Requirement from Spec 07 Unit 1: "suppress the velocity config panel, KPI cards, summary table, and null-points warning in the multi-project state" is satisfied because all of those render after the early return.

## Test Results

### New test file: `tests/test_projection_multi_project_guard.py`

```python
def test_guard_false_for_no_selection():
    assert _is_multi_project_blocked([]) is False

def test_guard_false_for_none():
    assert _is_multi_project_blocked(None) is False

def test_guard_false_for_single_project():
    assert _is_multi_project_blocked(['INT']) is False

def test_guard_true_for_two_projects():
    assert _is_multi_project_blocked(['INT', 'DAT']) is True

def test_guard_true_for_three_projects():
    assert _is_multi_project_blocked(['INT', 'DAT', 'OPS']) is True
```

### Targeted run

```text
$ python -m pytest tests/test_projection_multi_project_guard.py -v
============================= test session starts =============================
platform win32 -- Python 3.12.7, pytest-8.4.1, pluggy-1.6.0
collected 5 items

tests/test_projection_multi_project_guard.py::test_guard_false_for_no_selection PASSED
tests/test_projection_multi_project_guard.py::test_guard_false_for_none PASSED
tests/test_projection_multi_project_guard.py::test_guard_false_for_single_project PASSED
tests/test_projection_multi_project_guard.py::test_guard_true_for_two_projects PASSED
tests/test_projection_multi_project_guard.py::test_guard_true_for_three_projects PASSED

============================== 5 passed in 9.61s ==============================
```

### Full suite — no regressions

```text
$ python -m pytest tests/
============================= test session starts =============================
collected 19 items

tests\test_projection_multi_project_guard.py .....                       [ 26%]
tests\test_velocity_cache.py ........                                    [ 68%]
tests\test_velocity_calculator.py ......                                 [100%]

============================== 19 passed in 1.95s ==============================
```

## Screenshots

Screenshots require the interactive Streamlit app and must be captured by the user. To reproduce:

1. `streamlit run app.py`
2. In the sidebar, select two projects in the project multi-select.
3. Click the Projection tab.
4. **Expected**: the tab body shows ONLY a centered h3 heading `Multiple Projects not supported for Projection`. No velocity config panel, no KPI cards.
5. Save as `07-proofs/01-multi-project-guard.png`.
6. Reduce the selection to one project.
7. **Expected**: Normal Projection tab rendering returns (config panel, etc.).
8. Save as `07-proofs/01-single-project-normal.png`.

## Verification Checklist

| Requirement (Spec 07 Unit 1) | Evidence |
|---|---|
| Detect multi-project selection BEFORE rendering other Projection content | `_is_multi_project_blocked()` called before `get_sprints_for_velocity`, cache load, or widget creation (see `render_projection_tab` wiring above). |
| Centered message, exactly `Multiple Projects not supported for Projection` | String match in `_render_multi_project_blocked_message`; h3 with `text-align:center` and top padding. |
| Suppress velocity config panel / KPI cards / summary / null-points warning | Early `return` after message render means none of those render paths execute. |
| Return to normal rendering when selection reduced to one project | Guard is re-evaluated on every Streamlit rerun; single-project path falls through to existing code unchanged. |
| Unit test covers branch-selection predicate | 5 cases in `test_projection_multi_project_guard.py` — all pass. |
