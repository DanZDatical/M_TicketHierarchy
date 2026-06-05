# 01-tasks-release-ticket-viewer

## Relevant Files

- `app.py` - Main Streamlit application entry point. Contains the UI layout, sidebar, and page orchestration.
- `jira_client.py` - Jira connection and API wrapper. Handles config loading, authentication, and all Jira REST API calls.
- `hierarchy_builder.py` - Hierarchy data retrieval and assembly. Bottom-up traversal logic that builds the Initiative → Parent Epic → Work Epic → Work Ticket tree.
- `version_checker.py` - Target Version mismatch detection. Checks each hierarchy item for the selected Target Version and marks mismatches.
- `ui_components.py` - Reusable Streamlit UI components. Renders the color-coded expandable tree, ticket detail rows, and warning highlights.
- `requirements.txt` - Python package dependencies.
- `.gitignore` - Git ignore rules for sensitive and generated files.
- `config.properties.template` - Template config file (already exists, may need updates).

### Notes

- Unit tests are not included in this task list since the spec does not call for them and the project is greenfield. Testing will be done via proof artifacts (screenshots, CLI verification).
- Use `streamlit run app.py` to launch the application.
- Follow the reference code patterns in `REFERENCE-Prior code/jira_summary.py` for Jira API interactions (REST API v3, basic auth, issue link traversal).
- Custom field IDs are documented in `INT_custom_fields.md` — always reference that file rather than hardcoding field names.

## Tasks

### [x] 1.0 Project Scaffolding and Jira Connection

Set up the project structure, dependencies, .gitignore, config loading, and verify Jira connectivity with a minimal Streamlit app that shows a successful connection message.

#### 1.0 Proof Artifact(s)

- Screenshot: Streamlit app running with a "Connected to Jira successfully" message demonstrates project setup and Jira connectivity work end-to-end
- CLI: `pip install -r requirements.txt` completes without errors demonstrates dependencies are correctly specified
- Diff: `.gitignore` excludes `config.properties` and other sensitive/generated files demonstrates security baseline

#### 1.0 Tasks

- [x] 1.1 Create `.gitignore` with entries for `config.properties`, `__pycache__/`, `*.pyc`, `.streamlit/`, and any other Python/Streamlit generated files
- [x] 1.2 Create `requirements.txt` with dependencies: `streamlit`, `jira>=3.8.0`
- [x] 1.3 Create `jira_client.py` with a `load_config(config_path='config.properties')` function that reads the properties file and returns a dict with `jira.url`, `jira.token`, `jira.email`. Raise clear errors if file is missing or required keys are empty. Follow the pattern from `REFERENCE-Prior code/jira_summary.py`.
- [x] 1.4 In `jira_client.py`, add a `connect_to_jira(config)` function that creates a `JIRA` client using REST API v3 and basic auth (`email`, `token`). Return the connected client. Raise a `ConnectionError` with a descriptive message on failure.
- [x] 1.5 Create `app.py` as the Streamlit entry point. On load, call `load_config()` and `connect_to_jira()`. Display "Connected to Jira successfully" as a `st.success` message, or display the error as `st.error` if connection fails.
- [x] 1.6 Verify the app runs with `streamlit run app.py` and shows the success or error message. Capture proof artifact screenshot.

### [x] 2.0 Project and Target Version Selection UI

Build the sidebar UI with a multi-select dropdown for Jira projects (populated from Jira) and a searchable/typeable Target Version dropdown (populated from selected projects). Display clear error messages for connection or credential failures.

#### 2.0 Proof Artifact(s)

- Screenshot: Streamlit sidebar showing project multi-select populated with Jira projects demonstrates project query works
- Screenshot: Target Version dropdown populated with versions from selected project(s), including versions with whitespace in names, demonstrates version query works
- Screenshot: Error message displayed when credentials are invalid or missing demonstrates error handling

#### 2.0 Tasks

- [x] 2.1 In `jira_client.py`, add a `get_accessible_projects(jira)` function that queries Jira for all projects accessible to the authenticated user. Return a list of dicts with at least `key` and `name` for each project, sorted by key.
- [x] 2.2 In `jira_client.py`, add a `get_target_versions(jira, project_keys)` function that queries the selected project(s) for all unique Target Version (`customfield_12931`) values. Use JQL to search for issues with a non-empty Target Version in the given projects. Return a sorted, de-duplicated list of version name strings. Handle whitespace in version names correctly.
- [x] 2.3 In `app.py`, restructure the layout to use `st.sidebar` for controls. Move the connection logic to run on app startup and store the Jira client in `st.session_state`.
- [x] 2.4 In the sidebar, add a `st.multiselect` for project selection, populated by calling `get_accessible_projects()`. Display projects as "KEY - Name" format.
- [x] 2.5 In the sidebar, when project(s) are selected, fetch Target Versions and present them in a `st.selectbox` (or `st.text_input` with datalist-like behavior) that supports both selection from the list and typed custom values. Show a spinner while fetching versions.
- [x] 2.6 Display `st.error` messages in the main area for connection failures, missing config, or invalid credentials. Ensure the sidebar controls are disabled/hidden when not connected.
- [x] 2.7 Verify the sidebar populates correctly with projects and versions. Capture proof artifact screenshots.

### [x] 3.0 Hierarchy Data Retrieval

Given a selected Target Version, query Jira for all Work Tickets with that version, walk up the hierarchy (Work Ticket → Work Epic → Parent Epic → Initiative) using parent-child and issue link relationships, de-duplicate, and store the assembled hierarchy in session state. Include a loading indicator and a Refresh button to re-fetch.

#### 3.0 Proof Artifact(s)

- Screenshot: Streamlit UI showing a spinner/progress indicator while fetching data demonstrates loading feedback
- Screenshot: Debug/raw output of the assembled hierarchy data structure (e.g., as JSON or expandable dict) showing Initiatives containing Parent Epics containing Work Epics containing Work Tickets demonstrates data retrieval and assembly are correct
- Screenshot: After clicking Refresh, data is re-fetched (visible via spinner reappearing) demonstrates cache-clearing and re-fetch work

#### 3.0 Tasks

- [x] 3.1 In `jira_client.py`, add a `get_work_tickets_by_version(jira, project_keys, target_version)` function. Use JQL to find all issues where `customfield_12931` matches the selected Target Version in the given projects. Fetch fields: key, summary, status, issuetype, assignee, `customfield_10004` (Story Points - Total), `customfield_12931` (Target Version), parent. Return the list of issues.
- [x] 3.2 In `jira_client.py`, add a `get_issue_with_links(jira, issue_key)` function that fetches a single issue including its `issuelinks` and `customfield_12931` (Target Version) fields. This will be used to fetch Work Epics, Parent Epics, and Initiatives.
- [x] 3.3 Create `hierarchy_builder.py` with a `build_hierarchy(jira, work_tickets)` function. For each Work Ticket, identify its parent Work Epic (via the `parent` field or Epic Link `customfield_10200`). Collect unique Work Epic keys and fetch their full issue data using `get_issue_with_links()`.
- [x] 3.4 In `hierarchy_builder.py`, extend `build_hierarchy()` to walk from Work Epics up to Parent Epics. For each Work Epic, inspect its `issuelinks` for the "created" semantic (the inward side — the Parent Epic "created" the Work Epic). Collect unique Parent Epic keys and fetch their full issue data.
- [x] 3.5 In `hierarchy_builder.py`, extend `build_hierarchy()` to walk from Parent Epics up to Initiatives. For each Parent Epic, inspect its `issuelinks` for the "created" semantic (the inward side — the Initiative "created" the Parent Epic). Collect unique Initiative keys and fetch their full issue data.
- [x] 3.6 In `hierarchy_builder.py`, assemble the final hierarchy as a nested dict/dataclass structure: `{initiative_key: {info, parent_epics: {parent_epic_key: {info, work_epics: {work_epic_key: {info, work_tickets: [...]}}}}}}`. De-duplicate at each level.
- [x] 3.7 In `app.py`, when a Target Version is selected, call `get_work_tickets_by_version()` and `build_hierarchy()` inside a `st.spinner("Fetching hierarchy from Jira...")`. Store the result in `st.session_state["hierarchy_data"]`.
- [x] 3.8 In `app.py`, add a "Refresh" button (`st.button`) near the top of the main area. When clicked, clear `st.session_state["hierarchy_data"]` to force a re-fetch on the next rerun.
- [x] 3.9 In `app.py`, temporarily display the hierarchy data as `st.json()` or `st.write()` for debug verification. Capture proof artifact screenshots.

### [x] 4.0 Hierarchy Visualization with Color-Coded Expandable Tree

Replace the debug output with an interactive expandable/collapsible tree using Streamlit expanders. Color-code each hierarchy level (Initiative=Blue, Parent Epic=Purple, Work Epic=Teal, Work Tickets=Gray). Display ticket key as a clickable Jira hyperlink, summary, status for all levels, plus assignee and Story Points - Total for Work Tickets. Tree defaults to collapsed.

#### 4.0 Proof Artifact(s)

- Screenshot: Full hierarchy displayed as a color-coded expandable tree with all levels collapsed demonstrates visualization structure
- Screenshot: Expanded tree nodes showing ticket key as clickable link, summary, status, and (for Work Tickets) assignee and story points demonstrates detail level is correct

#### 4.0 Tasks

- [x] 4.1 Create `ui_components.py` with a `render_hierarchy(hierarchy_data, jira_base_url)` function that takes the hierarchy dict and Jira base URL and renders the full tree using Streamlit components.
- [x] 4.2 In `ui_components.py`, implement a helper function `jira_link(key, base_url)` that returns a Markdown hyperlink string: `[KEY](https://base-url/browse/KEY)`.
- [x] 4.3 In `ui_components.py`, define color constants for each hierarchy level: Initiative=Blue (`#1E88E5`), Parent Epic=Purple (`#8E24AA`), Work Epic=Teal (`#00897B`), Work Tickets=Gray (`#757575`). Use these to style headers/labels via Streamlit's `st.markdown()` with inline HTML/CSS.
- [x] 4.4 In `render_hierarchy()`, iterate over Initiatives. For each Initiative, render a `st.expander` (collapsed by default) with a blue-colored label showing: clickable key link, summary, and status.
- [x] 4.5 Inside each Initiative expander, iterate over its Parent Epics. For each, render a nested `st.expander` (collapsed) with a purple-colored label showing: clickable key link, summary, and status.
- [x] 4.6 Inside each Parent Epic expander, iterate over its Work Epics. For each, render a nested `st.expander` (collapsed) with a teal-colored label showing: clickable key link, summary, and status.
- [x] 4.7 Inside each Work Epic expander, iterate over its Work Tickets. For each, render a row (using `st.markdown` or `st.columns`) with gray-colored text showing: clickable key link, summary, status, assignee display name, and Story Points - Total (`customfield_10004`).
- [x] 4.8 In `app.py`, replace the debug `st.json()` output with a call to `render_hierarchy()`, passing the hierarchy data and the Jira base URL from config.
- [x] 4.9 Verify the tree renders correctly with all levels, colors, links, and details. Capture proof artifact screenshots.

### [x] 5.0 Target Version Mismatch Detection and Warning Highlighting

Check each Work Epic, Parent Epic, and Initiative for the selected Target Version in their Target Version field (multi-value). Highlight items missing the version with a red/orange background. Items that have the version (even among multiple versions) should display normally without warning.

#### 5.0 Proof Artifact(s)

- Screenshot: Hierarchy view showing items with missing Target Version highlighted in warning color (red/orange background) alongside items that have the version displayed normally demonstrates mismatch detection works
- Screenshot: An item with multiple Target Versions (including the selected one) shown without warning color demonstrates multi-version handling is correct

#### 5.0 Tasks

- [x] 5.1 Create `version_checker.py` with a `has_target_version(issue_data, target_version)` function that checks whether the given issue's Target Version field (`customfield_12931`) contains the specified version. Handle the field being a list/array (multi-value), a single value, null, or empty. Return `True` if the version is present, `False` otherwise.
- [x] 5.2 In `version_checker.py`, add a `check_hierarchy_versions(hierarchy_data, target_version)` function that walks the hierarchy and annotates each Work Epic, Parent Epic, and Initiative with a `version_missing: True/False` flag by calling `has_target_version()`.
- [x] 5.3 In `app.py`, after building the hierarchy, call `check_hierarchy_versions()` with the selected Target Version before rendering. This annotates the data in-place.
- [x] 5.4 In `ui_components.py`, update `render_hierarchy()` to check the `version_missing` flag on each Initiative, Parent Epic, and Work Epic. When `True`, apply a warning background color (red/orange, e.g., `#FF6B6B` or `#FFA726`) to the expander label using inline CSS in `st.markdown()`.
- [x] 5.5 Ensure that items where the Target Version IS present (including items with multiple Target Versions) display with their normal level color and no warning highlight.
- [x] 5.6 Verify mismatch detection with real data — find items that are known to be missing the Target Version and confirm they are highlighted. Confirm items with the version (including multi-value) are not highlighted. Capture proof artifact screenshots.
