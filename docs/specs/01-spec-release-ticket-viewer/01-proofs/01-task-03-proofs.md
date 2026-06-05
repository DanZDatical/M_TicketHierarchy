# Task 3.0 Proof Artifacts - Hierarchy Data Retrieval

## Functions Added to jira_client.py

### get_work_tickets_by_version(jira, project_keys, target_version)
- JQL: `project in (...) AND cf[12931] = "version" AND type not in ("Epic", "Initiative")`
- Fetches: key, summary, status, issuetype, assignee, parent, Story Points Total, Target Version, Epic Link
- Paginates in batches of 100

### get_issue_with_links(jira, issue_key)
- Fetches a single issue with issuelinks, Target Version, and Story Points fields
- Used for fetching Work Epics, Parent Epics, and Initiatives

## hierarchy_builder.py Created

### Key Functions:
- `build_hierarchy(jira, work_tickets)` - Main entry point, bottom-up traversal
- `_get_parent_epic_key(work_ticket)` - Gets parent via `parent` field or Epic Link fallback
- `_find_created_by_links(issue)` - Finds "created" semantic links (both inward and outward)
- `_extract_issue_info(issue)` - Extracts common fields into plain dict
- `_extract_target_versions(issue)` - Extracts Target Version as list of strings

### Hierarchy Structure:
```python
{
    initiative_key: {
        'info': {key, summary, status, type, assignee, story_points, target_versions},
        'parent_epics': {
            parent_epic_key: {
                'info': {...},
                'work_epics': {
                    work_epic_key: {
                        'info': {...},
                        'work_tickets': [{'info': {...}}, ...]
                    }
                }
            }
        }
    }
}
```

### Unlinked Items Handling:
- Orphaned tickets (no parent Work Epic) placed under `_UNLINKED_` bucket
- Work Epics without Parent Epics placed under `_UNLINKED_PE_` bucket
- Parent Epics without Initiatives placed under `_UNLINKED_` initiative bucket

## app.py Updates
- Imports `get_work_tickets_by_version` and `build_hierarchy`
- Fetches hierarchy inside `st.spinner("Fetching hierarchy from Jira...")`
- Caches hierarchy in `st.session_state["hierarchy_data"]` keyed by project+version
- "Refresh Data" button clears cache and triggers re-fetch via `st.rerun()`
- Debug output via `st.json(hierarchy_data)`

## Verification

**Note:** Debug JSON output and spinner to be verified when user runs with their `config.properties`.
