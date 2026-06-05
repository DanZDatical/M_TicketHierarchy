# 05 Tasks - Report Tab

## Relevant Files

- `jira_client.py` - Add `priority` to the fields list in `get_work_tickets_by_version()`. No other changes needed.
- `hierarchy_builder.py` - Extract `priority` from Jira API response in `_extract_issue_info()`.
- `ui_components.py` - All new rendering functions for the Report tab: header, KPI cards, charts, hierarchical listing, reference section. Also new color constants and the status-to-phase mapping.
- `app.py` - Add the "Report" tab to `st.tabs()` and wire up the `render_report_tab()` call.

### Notes

- This project has no automated test suite. Verification is done visually by running the Streamlit app (`streamlit run app.py`).
- Follow the existing pattern: rendering functions are prefixed `render_*` for public entry points and `_` for private helpers, all in `ui_components.py`.
- Use `st.markdown(html, unsafe_allow_html=True)` for styled HTML components, consistent with Progress and Sprints tabs.
- Use Altair (`alt.Chart()`) for charts, consistent with the Visual tab.
- All new color constants should follow the `COLOR_*` naming convention at the top of `ui_components.py`.

## Tasks

### [x] 1.0 Data Layer + Tab Scaffold + Header + KPI Cards

Add `priority` to the Jira data retrieval, implement the status-to-phase mapping, scaffold the Report tab in `app.py`, and render the dark header (with progress bar, legend, JQL link) and 5 KPI cards. This is the foundation that all other tasks build upon.

#### 1.0 Proof Artifact(s)

- Screenshot: `05-proofs/05-task-01-header-kpis.png` — Report tab visible as the last tab, showing the dark gradient header with segmented progress bar, phase legend, date, work item count, and clickable JQL link, plus a row of 5 KPI cards (Total, Completed, In Progress, In QA, Not Started) with correct counts and percentages
- Screenshot: `05-proofs/05-task-01-jql-link.png` — Clicking the JQL link in the header opens the correct Jira search in a new browser tab

#### 1.0 Tasks

- [x] 1.1 In `jira_client.py`, add `'priority'` to the `fields` list in `get_work_tickets_by_version()`
- [x] 1.2 In `hierarchy_builder.py` `_extract_issue_info()`, extract the priority field
- [x] 1.3 In `ui_components.py`, add the Report tab color constants
- [x] 1.4 In `ui_components.py`, implement the status-to-phase mapping (`_PHASE_MAP`, `PHASE_COLORS`, `_classify_phase()`)
- [x] 1.5 In `ui_components.py`, implement `_count_phases()` and `_phase_counts_for_tickets()`
- [x] 1.6 In `ui_components.py`, implement `_render_report_header()`
- [x] 1.7 In `ui_components.py`, implement `_render_report_kpi_cards()`
- [x] 1.8 In `ui_components.py`, create `render_report_tab()` entry point
- [x] 1.9 In `app.py`, add the "Report" tab as the last tab and wire up the call
- [x] 1.10 Verify no import/syntax errors

### [x] 2.0 Charts Section (Phase, Status, Issue Type, Priority)

Render 4 Altair charts in a 2x2 grid below the KPI cards: Phase Breakdown donut, Status Breakdown horizontal bar, Issue Type donut, and Priority horizontal bar. All charts derive data from the phase mapping and hierarchy data established in Task 1.0.

#### 2.0 Proof Artifact(s)

- Screenshot: `05-proofs/05-task-02-charts-grid.png` — 2x2 chart grid showing all 4 charts populated with data. Phase donut uses the 5 phase colors and shows total in center. Status bar chart shows individual statuses colored by phase. Issue Type chart shows Story/Bug/Task/etc. Priority chart shows P2-P5.
- Screenshot: `05-proofs/05-task-02-chart-tooltips.png` — Hovering over a chart element shows a tooltip with the correct count and label

#### 2.0 Tasks

- [x] 2.1 Implement `_collect_report_ticket_data()` — flat list of ticket dicts for charting
- [x] 2.2 Implement `_render_phase_donut()` — Altair donut with center total text
- [x] 2.3 Implement `_render_status_bar()` — horizontal bar chart colored by phase
- [x] 2.4 Implement `_render_type_donut()` — Issue Type donut with explicit colors
- [x] 2.5 Implement `_render_priority_bar()` — Priority horizontal bar chart
- [x] 2.6 Implement `_render_report_charts()` — 2x2 grid layout
- [x] 2.7 Update `render_report_tab()` to call `_render_report_charts()`
- [x] 2.8 Verify no import/syntax errors

### [x] 3.0 Collapsible Hierarchical Issue Listing

Render the "Issues by Hierarchy" section with nested collapsible HTML `<details>` sections for all 4 hierarchy levels (Initiative > Parent Epic > Work Epic > Work Tickets). Each level shows a clickable Jira link, item count badge, phase summary text, and mini progress bar. Work Epic sections contain a detail table with columns: Key, Summary, Status, Type, Priority, Assignee.

#### 3.0 Proof Artifact(s)

- Screenshot: `05-proofs/05-task-03-hierarchy-expanded.png` — Multiple hierarchy levels visible with an Initiative expanded, showing nested Parent Epic and Work Epic sections with mini progress bars and phase summary badges
- Screenshot: `05-proofs/05-task-03-work-epic-table.png` — An expanded Work Epic section showing the 6-column work ticket table (Key, Summary, Status, Type, Priority, Assignee) with clickable Jira links and colored status badges
- Screenshot: `05-proofs/05-task-03-unlinked.png` — Unlinked Items section displaying correctly with the existing naming convention

#### 3.0 Tasks

- [x] 3.1 Implement `_phase_counts_for_tickets()` (also refactored `_count_phases()` to use it)
- [x] 3.2 Implement `_report_phase_summary_text()`
- [x] 3.3 Implement `_report_mini_progress_bar()`
- [x] 3.4 Implement `_report_status_badge()` — phase-based coloring
- [x] 3.5 Implement `_report_ticket_table()` — 6-column HTML table
- [x] 3.6 Implement `_collect_all_tickets_under()` — recursive ticket collection
- [x] 3.7 Implement `_render_report_hierarchy()` — nested `<details>` with CSS classes
- [x] 3.8 Update `render_report_tab()` to call `_render_report_hierarchy()`
- [x] 3.9 Verify no import/syntax errors

### [x] 4.0 Reference Section (Container Tickets)

Render a collapsible "Epics & Initiatives" reference section at the bottom of the Report tab, collapsed by default, listing all container tickets (Initiatives, Parent Epics, Work Epics) from the hierarchy data in a table with columns: Key, Summary, Type, Status, Priority.

#### 4.0 Proof Artifact(s)

- Screenshot: `05-proofs/05-task-04-ref-collapsed.png` — Reference section collapsed, showing the header with correct total count of container tickets
- Screenshot: `05-proofs/05-task-04-ref-expanded.png` — Reference section expanded, showing the container ticket table with all 5 columns populated, description line above the table

#### 4.0 Tasks

- [x] 4.1 Implement `_collect_container_tickets()` — skips synthetic entries
- [x] 4.2 Implement `_render_report_reference()` — collapsed `<details>` with table
- [x] 4.3 Update `render_report_tab()` to call `_render_report_reference()`
- [x] 4.4 Verify no import/syntax errors
