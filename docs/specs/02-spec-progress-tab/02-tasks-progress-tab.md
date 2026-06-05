# 02-tasks-progress-tab.md

## Relevant Files

- `app.py` - Main Streamlit entry point. Must be modified to wrap the main content area in `st.tabs` and route each tab to its rendering function.
- `ui_components.py` - Contains all rendering logic and color constants. Must be modified to add the Progress tab rendering function and helper functions for the HTML table.
- `hierarchy_builder.py` - Contains the hierarchy data structure. Read-only reference — no modifications expected, but its data structure drives the table rendering.
- `version_checker.py` - Annotates hierarchy with version_missing flags. Read-only reference — no modifications needed.
- `jira_client.py` - Jira API client. Read-only reference — no modifications needed (no new API calls).

### Notes

- Follow the repository's existing code organization: rendering functions live in `ui_components.py`, app orchestration in `app.py`.
- Reuse existing color constants (`COLOR_INITIATIVE`, `COLOR_PARENT_EPIC`, `COLOR_WORK_EPIC`, `COLOR_WORK_TICKET`) and link helpers (`_jira_url`, `_jira_html_link`) from `ui_components.py`.
- Use `st.markdown(..., unsafe_allow_html=True)` for HTML table rendering, consistent with existing patterns in `ui_components.py`.
- No new dependencies or packages are required.
- This project does not have a formal test suite; verification is done via manual testing with the running Streamlit app.

## Tasks

### [x] 1.0 Add Tabbed Interface with Overview Tab

Introduce `st.tabs` to `app.py`, wrapping the existing hierarchy rendering inside the "Overview" tab. The "Progress" tab shows a placeholder. Switching tabs preserves data without re-querying Jira. Changing sidebar settings refreshes the active tab.

#### 1.0 Proof Artifact(s)

- Screenshot: Application showing two tabs ("Overview" and "Progress") with "Overview" selected displaying the existing hierarchy view unchanged
- Screenshot: Clicking "Progress" tab shows placeholder content, then clicking back to "Overview" confirms hierarchy data is still present (no loading spinner)
- Screenshot: Changing sidebar project/version selection refreshes the currently visible tab

#### 1.0 Tasks

- [x] 1.1 In `app.py`, replace the direct call to `render_hierarchy()` and the `st.subheader()` above it with an `st.tabs(["Overview", "Progress"])` block. Place the subheader and `render_hierarchy()` call inside the Overview tab context.
- [x] 1.2 Inside the Progress tab context, add a temporary `st.info("Progress view coming soon.")` placeholder message.
- [x] 1.3 Verify that the hierarchy data in `st.session_state` is not re-fetched when switching tabs — the existing caching logic (keyed by `hierarchy_cache_key`) should handle this naturally. Confirm no spinner appears on tab switch.
- [x] 1.4 Verify that changing sidebar project or Target Version selection triggers a data refresh and updates whichever tab is currently visible.

### [x] 2.0 Build Progress Tab Table Layout with Hierarchy Rows

Render the hierarchy data as a flat HTML table inside the Progress tab. The table has an "Item" column (with color-coded, indented, clickable Jira links + summary) and 8 data column headers (Product, Sizing, Active, Development, QA, Docs, Done, Total). All rows are present with correct styling but data columns are empty — story point logic comes in Task 3.0.

#### 2.0 Proof Artifact(s)

- Screenshot: Progress tab showing the HTML table with all hierarchy levels rendered — Initiatives in bold blue, Parent Epics in purple, Work Epics in teal, Work Tickets in gray — with moderate indentation per level
- Screenshot: All ticket keys are clickable Jira hyperlinks opening in a new tab
- Screenshot: Horizontal scrolling works when the table exceeds viewport width
- Screenshot: 8 column headers visible (Product, Sizing, Active, Development, QA, Docs, Done, Total)

#### 2.0 Tasks

- [x] 2.1 In `ui_components.py`, create a new public function `render_progress_table(hierarchy_data, jira_base_url)` that will be called from the Progress tab in `app.py`.
- [x] 2.2 Inside `render_progress_table`, build an HTML `<table>` string with a header row containing 9 columns: "Item", "Product", "Sizing", "Active", "Development", "QA", "Docs", "Done", "Total". Style the header with a light background and bold text.
- [x] 2.3 Create a helper function `_build_progress_rows(hierarchy_data, jira_base_url)` that walks the hierarchy and returns a list of HTML `<tr>` strings. For each level:
    - **Initiative**: Bold blue text (`COLOR_INITIATIVE`), no indentation (padding-left: 0px), clickable Jira link + summary
    - **Parent Epic**: Purple text (`COLOR_PARENT_EPIC`), indent 1 level (padding-left: 20px), clickable Jira link + summary
    - **Work Epic**: Teal text (`COLOR_WORK_EPIC`), indent 2 levels (padding-left: 40px), clickable Jira link + summary
    - **Work Ticket**: Gray text (`COLOR_WORK_TICKET`), indent 3 levels (padding-left: 60px), clickable Jira link + summary
- [x] 2.4 For synthetic/unlinked buckets (keys starting with `_`), render the summary text without a Jira link, using the same indentation and color rules.
- [x] 2.5 For each row, add 8 empty `<td>` cells for the data columns (placeholders for Task 3.0).
- [x] 2.6 Wrap the complete `<table>` in a `<div>` with `overflow-x: auto` to enable horizontal scrolling, and render it via `st.markdown(..., unsafe_allow_html=True)`.
- [x] 2.7 In `app.py`, replace the Progress tab placeholder (`st.info`) with a call to `render_progress_table(hierarchy_data, jira_base_url)`.
- [x] 2.8 Apply basic table CSS: border-collapse, cell padding, alternating row backgrounds or borders for readability.

### [x] 3.0 Implement Story Point Distribution and Aggregation Logic

Populate the 8 data columns with story points based on each work ticket's status. Aggregate story points upward — Work Epic rows sum their child tickets, Parent Epic and Initiative rows sum all descendants. Total column shows row sum for Work Epics, Parent Epics, and Initiatives; blank for Work Tickets.

#### 3.0 Proof Artifact(s)

- Screenshot: Work ticket rows showing story points in the correct status column (e.g., a "Development" status ticket has SP in the Development column only)
- Screenshot: Work Epic row showing summed story points from child tickets across all columns, with a Total
- Screenshot: Parent Epic and Initiative rows showing aggregated totals from all descendants
- Screenshot: A PD-prefixed ticket that is NOT Done/Resolved showing its SP in the Docs column
- Screenshot: Work ticket Total column is blank; Work Epic/Parent Epic/Initiative Total column shows sum

#### 3.0 Tasks

- [x] 3.1 In `ui_components.py`, create a constant defining the status-to-column mapping. Use case-insensitive matching. The mapping is:
    - **Product**: "Backlog", "Discovery"
    - **Sizing**: "Ready to Size"
    - **Active**: "Active"
    - **Development**: "Development", "Code Review"
    - **QA**: "Ready for Test", "Test", "Ready to Merge"
    - **Done**: "Done", "Resolved"
    - **Docs**: Special — ticket key starts with "PD-" AND status is NOT "Done" or "Resolved"
- [x] 3.2 Create a helper function `_classify_ticket_sp(ticket_info)` that takes a work ticket info dict and returns a dict with keys matching the 7 data columns (Product, Sizing, Active, Development, QA, Docs, Done), where the matching column contains the ticket's story points value and all others are 0. Handle `None` story points as 0. Implement the Docs column compound logic (PD- prefix AND not Done/Resolved).
- [x] 3.3 Create a helper function `_aggregate_sp(classified_tickets)` that takes a list of per-ticket classification dicts and returns a single dict with summed values per column, plus a "Total" key that sums all columns.
- [x] 3.4 Update `_build_progress_rows` to call `_classify_ticket_sp` for each work ticket and populate the 8 `<td>` cells with the classified values. Display the value only if > 0; otherwise leave the cell blank. Leave the Total cell blank for work ticket rows.
- [x] 3.5 Update `_build_progress_rows` to compute aggregated story points for Work Epic rows by summing all child work ticket classifications. Display the summed values in each column and the Total column.
- [x] 3.6 Update `_build_progress_rows` to compute aggregated story points for Parent Epic rows by summing all descendant work ticket classifications (across all child Work Epics). Display summed values and Total.
- [x] 3.7 Update `_build_progress_rows` to compute aggregated story points for Initiative rows by summing all descendant work ticket classifications (across all child Parent Epics and their Work Epics). Display summed values and Total.
- [x] 3.8 Verify that a ticket matching Docs column criteria (PD- prefix, not Done/Resolved) shows its SP in Docs and NOT in the status column it would otherwise match. Ensure no double-counting.
