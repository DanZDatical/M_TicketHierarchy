# 03 Tasks - Sprints Tab

## Relevant Files

- `jira_client.py` - Jira REST API wrapper. Add `FIELD_SPRINT` constant and include it in the work ticket query fields list.
- `hierarchy_builder.py` - Bottom-up hierarchy assembly. Update `_extract_issue_info` to extract Sprint names into a `sprints` list on each work ticket info dict.
- `ui_components.py` - Reusable Streamlit UI components. Add `render_sprints_table` function and supporting helpers for Sprint column discovery, row building, and cell rendering.
- `app.py` - Main Streamlit application. Expand from 2 tabs to 3, import `render_sprints_table`, and wire it into the new Sprints tab.

### Notes

- Follow the existing HTML-table-in-Streamlit pattern established by `render_progress_table` in `ui_components.py`.
- Custom field IDs are defined as module-level constants in `jira_client.py` (e.g., `FIELD_SPRINT = 'customfield_10007'`).
- Private helper functions use underscore prefix naming (e.g., `_collect_sprint_names`, `_build_sprint_rows`).
- The app uses `st.session_state` for caching; Sprint data rides along with the existing `hierarchy_data` cache — no new cache keys needed.
- Run the app with `streamlit run app.py` and test against a real Jira instance using `config.properties`.

## Tasks

### [x] 1.0 Add Sprint Field to Data Retrieval and Hierarchy

Enhance the Jira data retrieval to include the Sprint field (`customfield_10007`) and propagate Sprint values into the work ticket info dicts within the hierarchy. This ensures Sprint data is fetched once with the initial load and cached in `st.session_state` — no additional API calls when switching tabs.

#### 1.0 Proof Artifact(s)

- Code review: `jira_client.py` defines `FIELD_SPRINT = 'customfield_10007'` and includes it in the `get_work_tickets_by_version` fields list
- Code review: `hierarchy_builder.py` `_extract_issue_info` returns a `sprints` key containing a list of sprint name strings (empty list if none)
- Manual test: After loading data via the sidebar, inspect `st.session_state["hierarchy_data"]` to confirm work ticket info dicts contain `sprints` values
- Manual test: Overview and Progress tabs render identically before and after this change (no regression)

#### 1.0 Tasks

- [x] 1.1 In `jira_client.py`, add a new constant `FIELD_SPRINT = 'customfield_10007'` alongside the existing `FIELD_TARGET_VERSION`, `FIELD_STORY_POINTS_TOTAL`, and `FIELD_EPIC_LINK` constants
- [x] 1.2 In `jira_client.py`, add `FIELD_SPRINT` to the `fields` list inside `get_work_tickets_by_version` so the Sprint field is included in the Jira API response for work tickets
- [x] 1.3 In `hierarchy_builder.py`, add the import of `FIELD_SPRINT` from `jira_client` alongside the existing field constant imports
- [x] 1.4 In `hierarchy_builder.py`, update `_extract_issue_info` to extract Sprint values from the issue's fields using `FIELD_SPRINT`. The Sprint field is a list of simple strings. Store the result as a `sprints` key in the returned dict — a list of sprint name strings, or an empty list if the field is null/missing. Handle the cases: field is `None`, field is a list of strings, field is a single string
- [x] 1.5 Verify no regression: run the app with `streamlit run app.py`, load a Target Version, and confirm the Overview and Progress tabs display identically to before the change

### [x] 2.0 Build Sprints Tab Table Renderer

Create the `render_sprints_table` function in `ui_components.py` that takes the hierarchy data and Jira base URL, discovers all unique Sprint values, and renders an HTML table with dynamic Sprint columns. The table uses the hierarchy traversal order with color-coded rows: bold blue Initiatives, orange Parent Epics, purple Work Epics, and Work Tickets with clickable links and status badges. Sprint cells are green for matches and light gray for non-matches. An "Unassigned" column appears at the end for tickets with no Sprint.

#### 2.0 Proof Artifact(s)

- Code review: `ui_components.py` contains a `render_sprints_table` function following the same pattern as `render_progress_table`
- Code review: Sprint column discovery logic collects unique sprint names and appends "Unassigned" as the final column
- Code review: Hierarchy rows use correct colors — Initiative bold blue (`#1E88E5`), Parent Epic orange, Work Epic purple (`#8E24AA`), Work Ticket with status badge
- Code review: All ticket keys at every hierarchy level are rendered as clickable Jira hyperlinks

#### 2.0 Tasks

- [x] 2.1 In `ui_components.py`, add a new color constant `COLOR_PARENT_EPIC_SPRINT = '#E65100'` (orange) for Parent Epics on the Sprints tab, and sprint cell color constants `COLOR_SPRINT_MATCH = '#4CAF50'` (green) and `COLOR_SPRINT_NO_MATCH = '#f0f0f0'` (light gray)
- [x] 2.2 Create a helper function `_collect_sprint_names(hierarchy_data)` that walks the entire hierarchy, collects all unique Sprint names from work ticket info dicts' `sprints` lists, and returns an ordered list of unique sprint names in discovery order. If any work ticket has an empty `sprints` list, include `"Unassigned"` as the final entry in the returned list
- [x] 2.3 Create a helper function `_sprint_item_cell(info, base_url, level)` that builds the HTML `<td>` for the leftmost "Item" column at a given hierarchy level. Use the following styles: Initiative — bold blue (`#1E88E5`), no indent; Parent Epic — orange (`COLOR_PARENT_EPIC_SPRINT`), 20px indent; Work Epic — purple (`#8E24AA`), 40px indent; Work Ticket — gray (`#757575`), 60px indent with status badge. All non-synthetic ticket keys must be rendered as clickable `<a>` hyperlinks to Jira
- [x] 2.4 Create a helper function `_sprint_data_cells(sprint_columns, ticket_sprints=None)` that builds the `<td>` cells for the sprint columns. If `ticket_sprints` is `None` (hierarchy rows), render all cells with light gray background. If `ticket_sprints` is provided (work ticket rows), render cells with green background for columns matching a value in `ticket_sprints` and light gray for non-matching columns. For tickets with an empty `sprints` list, treat them as matching the `"Unassigned"` column. All cells have no text content
- [x] 2.5 Create a function `_build_sprint_rows(hierarchy_data, jira_base_url, sprint_columns)` that walks the hierarchy in traversal order (Initiative → Parent Epics → Work Epics → Work Tickets) and returns a list of HTML `<tr>` strings. For each level, call `_sprint_item_cell` for the Item column and `_sprint_data_cells` for the sprint columns, passing `ticket_sprints=None` for Initiative/Parent Epic/Work Epic rows and `ticket_sprints=info['sprints']` for Work Ticket rows
- [x] 2.6 Create the public function `render_sprints_table(hierarchy_data, jira_base_url)` that: (a) calls `_collect_sprint_names` to discover sprint columns, (b) builds the header row with "Item" as the first column and each sprint name as subsequent columns, (c) calls `_build_sprint_rows` to generate body rows, (d) assembles the complete HTML table with `overflow-x: auto` wrapper, and (e) renders it via `st.markdown(..., unsafe_allow_html=True)`. Show an info message if hierarchy data is empty

### [x] 3.0 Wire Up Sprints Tab in App and Verify End-to-End

Integrate the Sprints tab into `app.py` by expanding from two tabs to three, importing and calling `render_sprints_table`, and verifying the complete end-to-end flow: data loads once from the sidebar, all three tabs render from cached data without requerying, and left nav changes refresh the current tab with fresh data available to all tabs.

#### 3.0 Proof Artifact(s)

- Screenshot: All three tabs visible (Overview, Progress, Sprints) with the Sprints tab selected showing the full hierarchy table with green/gray sprint columns
- Screenshot: A work ticket with multiple Sprint values showing green cells in multiple columns
- Screenshot: The "Unassigned" column at the end showing tickets with no Sprint value
- Manual test: Switching between all three tabs does not trigger additional Jira API calls
- Manual test: Changing left nav project/version refreshes the current tab; switching to other tabs shows updated data without requerying

#### 3.0 Tasks

- [x] 3.1 In `app.py`, add `render_sprints_table` to the import statement from `ui_components` (alongside the existing `render_hierarchy` and `render_progress_table` imports)
- [x] 3.2 In `app.py`, change the tab creation from `tab_overview, tab_progress = st.tabs(["Overview", "Progress"])` to `tab_overview, tab_progress, tab_sprints = st.tabs(["Overview", "Progress", "Sprints"])`
- [x] 3.3 In `app.py`, add a `with tab_sprints:` block after the existing `with tab_progress:` block that calls `render_sprints_table(hierarchy_data, jira_base_url)`
- [x] 3.4 Verify end-to-end: run the app, select a project and Target Version, confirm the Sprints tab renders the hierarchy table with correct color-coded rows, clickable Jira links, and green/gray sprint columns
- [x] 3.5 Verify tab switching: switch between Overview, Progress, and Sprints tabs and confirm no additional Jira API calls are made (data stays cached in `st.session_state`)
- [x] 3.6 Verify left nav refresh: change the project or Target Version selection and confirm the currently viewed tab refreshes with new data; then switch to other tabs and confirm they display the updated data without requerying
