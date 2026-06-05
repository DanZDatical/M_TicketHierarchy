# 03-spec-sprints-tab

## Introduction/Overview

The Release Ticket Viewer currently has two tabs (Overview and Progress) that display Jira ticket hierarchies for a selected Target Version. This feature adds a third tab called "Sprints" that visualizes which sprints each work ticket belongs to. The tab presents the same Initiative > Parent Epic > Work Epic > Work Ticket hierarchy in a tabular layout where columns represent discovered Sprint values, making it easy to see how work is distributed across sprints at a glance.

## Goals

- Add a "Sprints" tab to the existing tabbed interface without modifying the Overview or Progress tabs
- Enhance data retrieval to include the Sprint field (`customfield_10007`) for work tickets, cached so tab switching incurs no extra load time
- Ensure all three tabs share a single cached dataset — switching between any tabs never requeries Jira; only left nav changes (project/version selection) trigger a fresh data fetch
- Display a table with dynamically generated columns based on the unique Sprint values found in the retrieved work tickets
- Clearly distinguish hierarchy levels using color-coded, styled text in the leftmost column
- Provide clickable Jira hyperlinks for all ticket types at every hierarchy level

## User Stories

- **As a release manager**, I want to see which sprints my release work tickets are assigned to so that I can understand the sprint distribution of work for a given Target Version.
- **As a project lead**, I want to quickly scan the sprint assignments across the full hierarchy so that I can identify work that may be misaligned or unassigned to a sprint.
- **As a team member**, I want to click on any ticket in the Sprints tab to navigate directly to Jira so that I can review or update the ticket details.

## Demoable Units of Work

### Unit 1: Retrieve and Cache Sprint Data

**Purpose:** Enhance the data retrieval layer to include Sprint values for work tickets so the data is available to all tabs without additional API calls when switching tabs.

**Functional Requirements:**
- The system shall include `customfield_10007` (Sprint) in the fields requested when fetching work tickets from Jira
- The system shall extract Sprint name strings from the Sprint field and store them on each work ticket's info dict (e.g., as a `sprints` list)
- The system shall handle tickets with zero, one, or multiple Sprint values
- The Sprint data shall be cached as part of the existing hierarchy data in `st.session_state` so no additional API calls are needed when switching to the Sprints tab
- Switching between any combination of the three tabs (Overview, Progress, Sprints) shall display the already-fetched data without requerying Jira
- When the user changes left nav selections (project or Target Version), the system shall fetch fresh data and refresh whichever tab the user is currently viewing; the user can then switch to other tabs freely using the same refreshed dataset
- The Overview and Progress tabs shall not be affected by this data enhancement

**Proof Artifacts:**
- Code review: `jira_client.py` includes `customfield_10007` in the work ticket query fields list
- Code review: `hierarchy_builder.py` extracts and stores sprint names on each work ticket info dict
- Manual test: Switching between Overview, Progress, and Sprints tabs does not trigger additional Jira API calls
- Manual test: Changing left nav project/version selection refreshes the currently viewed tab, and switching to other tabs then displays the updated data without requerying

### Unit 2: Render Sprints Tab Table

**Purpose:** Build the Sprints tab UI displaying the hierarchy in a table with dynamically generated Sprint columns and color-coded sprint membership indicators.

**Functional Requirements:**
- The system shall add a third tab labeled "Sprints" after the existing "Progress" tab
- The table shall have a leftmost "Item" column containing the hierarchy rows
- Initiative rows shall display in bold blue text with a clickable Jira hyperlink
- Parent Epic rows shall display in orange text with a clickable Jira hyperlink
- Work Epic rows shall display in purple text with a clickable Jira hyperlink
- Work Ticket rows shall display the ticket key (clickable Jira hyperlink), summary, and a status badge
- The system shall generate exactly one column per unique Sprint value found across all retrieved work tickets — no extra columns for gaps in sprint numbering
- Columns shall not be sorted; they shall appear in the order the Sprint values are discovered in the data
- Column headers shall display the full Sprint name as it appears in Jira (e.g., "INT Sprint 47")
- Tickets with no Sprint assigned shall have their sprint membership shown in a special "Unassigned" column placed as the last column
- For each work ticket row, cells in columns matching the ticket's Sprint value(s) shall have a green background with no text content
- For each work ticket row, cells in non-matching Sprint columns shall have a light gray background
- Initiative, Parent Epic, and Work Epic rows shall have empty/gray cells in all Sprint columns (no aggregation)
- Rows shall not be sorted; they shall appear in hierarchy traversal order (same as Overview and Progress tabs)

**Proof Artifacts:**
- Screenshot: Sprints tab showing the full hierarchy table with color-coded rows, clickable links, and green/gray sprint columns
- Screenshot: A work ticket with multiple sprints showing green cells in multiple columns
- Screenshot: The "Unassigned" column showing tickets with no Sprint value

## Non-Goals (Out of Scope)

1. **Sorting or filtering**: No sorting of columns or rows within the Sprints tab
2. **Sprint metadata display**: No display of sprint start/end dates, sprint state (active/closed), or sprint velocity
3. **Aggregation on hierarchy rows**: Initiative, Parent Epic, and Work Epic rows will not aggregate or summarize sprint data from their children
4. **Modifications to Overview or Progress tabs**: These tabs remain unchanged
5. **Sprint-based grouping or pivoting**: The hierarchy order remains Initiative > Parent Epic > Work Epic > Work Ticket; we do not reorganize by sprint

## Design Considerations

- The Sprints tab table follows the same HTML-table-in-Streamlit pattern established by the Progress tab in `ui_components.py`
- Hierarchy level colors for the leftmost column:
  - Initiative: bold blue (`#1E88E5`) — matches Overview tab
  - Parent Epic: orange (new color for this tab, distinct from Progress tab's purple)
  - Work Epic: purple (`#8E24AA`)
  - Work Ticket: default text with clickable key + summary + status badge
- Sprint column cells use green (`#4CAF50` or similar) for matches and light gray (`#f0f0f0` or similar) for non-matches
- The table should have horizontal scroll (`overflow-x: auto`) to accommodate many sprint columns

## Repository Standards

- Python files follow the existing module pattern: functions and constants at module level, docstrings on all public functions
- Streamlit rendering uses `st.markdown(..., unsafe_allow_html=True)` for custom HTML tables
- Custom field IDs are defined as constants in `jira_client.py` (e.g., `FIELD_SPRINT = 'customfield_10007'`)
- Helper/private functions use underscore prefix naming convention (e.g., `_build_sprint_rows`)
- The app uses `st.session_state` for caching data between reruns
- HTML table styling follows the inline-style approach used in `render_progress_table`

## Technical Considerations

- The Sprint field (`customfield_10007`) returns simple string values in this Jira instance
- The Sprint field is a list — a ticket may have zero, one, or multiple sprint values
- Sprint columns are dynamically generated from the data; the number of columns varies per Target Version selection
- The `get_work_tickets_by_version` function in `jira_client.py` needs `customfield_10007` added to its fields list
- The `hierarchy_builder.py` module needs to extract sprint names and attach them to the work ticket info dicts
- The new `render_sprints_table` function in `ui_components.py` should follow the same structure as `render_progress_table`
- `app.py` tab creation changes from 2 tabs to 3: `st.tabs(["Overview", "Progress", "Sprints"])`
- Tab switching in Streamlit is inherently a rerun of the script, but since all data lives in `st.session_state`, no requery occurs — the existing caching pattern already supports this behavior
- Left nav changes (project/version) already invalidate the cache and trigger a fresh fetch; the new Sprints tab simply renders from the same refreshed `hierarchy_data` in session state

## Security Considerations

No specific security considerations identified. The Sprint field data follows the same Jira API authentication path already in use. No new credentials or sensitive data handling is introduced.

## Success Metrics

1. **Functional completeness**: All work tickets for a selected Target Version are displayed with correct Sprint column highlighting
2. **No regression**: Overview and Progress tabs continue to function identically after the change
3. **Performance**: Switching to the Sprints tab does not trigger additional Jira API calls; Sprint data is loaded with the initial fetch
4. **Cross-platform**: The Sprints tab renders correctly on both Windows and macOS

## Open Questions

No open questions at this time.
