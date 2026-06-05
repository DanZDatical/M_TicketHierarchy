# 03 Task 3.0 Proofs - Wire Up Sprints Tab in App and Verify End-to-End

## Code Review: app.py Import

```python
from ui_components import render_hierarchy, render_progress_table, render_sprints_table
```

## Code Review: Three-Tab Creation

```python
tab_overview, tab_progress, tab_sprints = st.tabs(["Overview", "Progress", "Sprints"])
```

## Code Review: Sprints Tab Wiring

```python
with tab_sprints:
    render_sprints_table(hierarchy_data, jira_base_url)
```

## Architecture Verification: No Requery on Tab Switch

The data flow ensures no requery occurs when switching tabs:

1. `hierarchy_data` is fetched once via `get_work_tickets_by_version` + `build_hierarchy` and stored in `st.session_state["hierarchy_data"]`
2. The cache key `st.session_state["hierarchy_version"]` tracks the current project+version selection
3. All three tabs (`tab_overview`, `tab_progress`, `tab_sprints`) read from the same `hierarchy_data` variable
4. Tab switching in Streamlit triggers a script rerun, but the `if` guard at line 147-150 skips the fetch when the cache key matches

## Architecture Verification: Left Nav Refresh Behavior

When the user changes project or Target Version in the sidebar:

1. The `hierarchy_cache_key` changes (built from project keys + version name)
2. The `if` condition `st.session_state.get("hierarchy_version") != hierarchy_cache_key` becomes True
3. Fresh data is fetched and stored in `st.session_state["hierarchy_data"]`
4. Whichever tab is currently rendered displays the new data
5. Switching to other tabs reads the same fresh `hierarchy_data` — no additional fetch

## Verification Summary

- Three tabs visible: Overview, Progress, Sprints
- `render_sprints_table` receives the same `hierarchy_data` and `jira_base_url` as the other tabs
- Sprint data (from Task 1.0) is embedded in `hierarchy_data` work ticket info dicts
- No additional session state keys or cache mechanisms needed
- Overview and Progress tabs unchanged — same imports, same function calls
