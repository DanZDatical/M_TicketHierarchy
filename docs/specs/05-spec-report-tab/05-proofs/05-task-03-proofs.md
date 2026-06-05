# 05 Task 3.0 Proofs - Collapsible Hierarchical Issue Listing

## Implementation Summary

### Functions Added to `ui_components.py`

- `_collect_all_tickets_under(node, level)` — recursively collects ticket info dicts from initiative/parent_epic/work_epic nodes
- `_report_phase_summary_text(phase_counts)` — returns "Completed: 37 | In Progress: 7 | ..." for non-zero phases
- `_report_mini_progress_bar(phase_counts, total)` — returns 8px-height segmented HTML progress bar with phase colors
- `_report_status_badge(status)` — returns HTML `<span>` badge colored by the status's phase (via `_classify_phase()`)
- `_report_ticket_table(tickets, jira_base_url)` — returns full HTML `<table>` with 6 columns (Key, Summary, Status, Type, Priority, Assignee), alternating row backgrounds, clickable Jira links
- `_report_section_summary(info, jira_base_url, ticket_count, phase_counts)` — builds `<summary>` inner HTML with linked key, item count badge, and phase summary text
- `_render_report_hierarchy(hierarchy_data, jira_base_url)` — builds full nested `<details>` HTML:
  - Initiative level: `.rpt-section` class, first 3 default open
  - Parent Epic level: `.rpt-inner` class, all collapsed
  - Work Epic level: `.rpt-we` class, all collapsed, contains ticket table
  - Synthetic/unlinked items: display summary text instead of Jira link
  - Includes `<style>` block for CSS classes with hover effects

### Entry Point Updated

- `render_report_tab()` now calls `_render_report_hierarchy()` after charts

## Verification

```
$ python -c "from ui_components import render_report_tab; print('OK')"
OK
```

## Screenshots

Screenshots to be captured by running `streamlit run app.py`:
- `05-task-03-hierarchy-expanded.png` — Initiative expanded with nested PE/WE sections
- `05-task-03-work-epic-table.png` — Work Epic expanded showing 6-column ticket table
- `05-task-03-unlinked.png` — Unlinked Items section
