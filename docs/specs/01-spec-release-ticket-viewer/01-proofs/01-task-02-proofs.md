# Task 2.0 Proof Artifacts - Project and Target Version Selection UI

## Functions Added to jira_client.py

### get_accessible_projects(jira)
- Queries Jira for all accessible projects
- Returns list of dicts with `key` and `name`, sorted by key

### get_target_versions(jira, project_keys)
- Uses JQL: `project in (...) AND cf[12931] is not EMPTY`
- Paginates through results in batches of 100
- Handles Target Version as list (multi-value), single value, or object with `.name`
- Returns sorted, de-duplicated list of version name strings
- Whitespace in version names preserved correctly

## Custom Field Constants Defined

```python
FIELD_TARGET_VERSION = 'customfield_12931'
FIELD_STORY_POINTS_TOTAL = 'customfield_10004'
FIELD_EPIC_LINK = 'customfield_10200'
```

## Sidebar UI Implementation

- `st.sidebar` with "Filters" header
- `st.multiselect` for project selection, formatted as "KEY - Name"
- Radio toggle between "Select from list" (selectbox) and "Type custom" (text_input) for Target Version
- Spinners shown while loading projects and versions
- Version results cached per project selection combination
- `st.error` displayed and `st.stop()` called if Jira connection fails (sidebar hidden)
- `st.info` prompts guide user through selection flow

## Verification

App displays sidebar with project multi-select and Target Version dropdown.
Error handling shows clear messages for missing config or connection failures.

**Note:** Screenshots to be captured when user verifies with their `config.properties`.
