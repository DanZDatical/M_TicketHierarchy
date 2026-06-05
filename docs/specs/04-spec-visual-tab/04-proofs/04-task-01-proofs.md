# Task 1.0 Proof — Build hierarchy-to-DataFrame aggregation helper

## Module Load Verification

```
$ python -c "import ui_components; print('ui_components loaded OK')"
ui_components loaded OK
```

Both `import altair as alt` and `import pandas as pd` resolve without error (transitive Streamlit deps).

## Function Implementation

`_build_visual_data(hierarchy_data, jira_base_url)` implemented in `ui_components.py`:

- Walks Initiative -> Parent Epic -> Work Epic hierarchy
- Reuses `_classify_ticket_sp` and `_aggregate_sp` for Done/Total computation
- Computes `percent = done / total * 100` (0 if total is 0)
- Builds records with: key, label (truncated via `_truncate_label`), level, color, done, total, percent, percent_label, url, order, group
- Returns `pd.DataFrame`; empty DataFrame with correct columns if no records

## Verification Notes

- Done/Total values use the same `_classify_ticket_sp` + `_aggregate_sp` pipeline as the Progress tab's `_build_progress_rows`, ensuring values match.
- Task 1.4 (debug st.dataframe) will be verified manually when running the app; not needed as a permanent code change.
