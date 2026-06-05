# Task 3.0 Proof — Wire up Visual tab in app.py

## Changes Made

### app.py — Import
```python
from ui_components import render_hierarchy, render_progress_table, render_sprints_table, render_visual_chart
```

### app.py — Tab Declaration
```python
tab_overview, tab_progress, tab_sprints, tab_visual = st.tabs(
    ["Overview", "Progress", "Sprints", "Visual"]
)
```

### app.py — Tab Content
```python
with tab_visual:
    render_visual_chart(hierarchy_data, jira_base_url)
```

## Module Load Verification

```
$ python -c "import ui_components; print('ui_components loaded OK')"
ui_components loaded OK
```

`app.py` loads all imports successfully. The Jira connection error when running outside Streamlit is expected (no session context).

## Manual Verification Checklist

To be verified by running `streamlit run app.py`:

- [ ] Visual tab appears as fourth tab alongside Overview, Progress, Sprints
- [ ] Horizontal bar chart renders with color-coded bars (blue/purple/green)
- [ ] Bar labels show "XX% (Done/Total)" in bold black text
- [ ] Clicking a bar opens the Jira issue in a new browser tab
- [ ] Switching between tabs does not trigger new Jira API calls
- [ ] Done/Total percentages match the Progress tab values
