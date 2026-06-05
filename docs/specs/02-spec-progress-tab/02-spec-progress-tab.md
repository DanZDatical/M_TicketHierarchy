# 02-spec-progress-tab.md

## Introduction/Overview

The Release Ticket Viewer currently displays Jira ticket hierarchies in a single expandable tree view. This feature adds a tabbed interface with two tabs — "Overview" (the existing hierarchy view) and "Progress" (a new tabular story-point progress view). The Progress tab provides a flat, spreadsheet-style breakdown of story points by workflow status, giving users a quick visual summary of where work stands across the hierarchy.

## Goals

- Add a tabbed UI with "Overview" and "Progress" tabs, where Overview is the default
- Display story points distributed across 8 status-based columns in a tabular format on the Progress tab
- Show all hierarchy levels (Initiative, Parent Epic, Work Epic, Work Ticket) in the table with color-coded, indented rows
- Aggregate story points upward — Work Epic rows sum their child work tickets; Parent Epic and Initiative rows sum all descendant work tickets
- Reuse already-fetched hierarchy data when switching tabs (no re-querying Jira)

## User Stories

- **As a release manager**, I want to see story points broken down by workflow status so that I can quickly assess how much work is in each phase of delivery.
- **As a project lead**, I want aggregated story points at the Work Epic, Parent Epic, and Initiative levels so that I can understand progress at every level of the hierarchy without manual calculation.
- **As a team member**, I want to switch between the hierarchy view and the progress view without losing my data or waiting for Jira queries so that I can get different perspectives on the same release data quickly.

## Demoable Units of Work

### Unit 1: Tabbed Interface with Existing Overview

**Purpose:** Introduce the tab structure and move the existing hierarchy view into the Overview tab without breaking current functionality.

**Functional Requirements:**
- The system shall display two tabs labeled "Overview" and "Progress" in the main content area
- The system shall show the "Overview" tab as the default when the application opens
- The system shall render the existing hierarchy tree view inside the Overview tab exactly as it works today
- The system shall preserve all fetched data when switching between tabs (no Jira re-query)
- The system shall refresh the currently visible tab when the user changes left sidebar settings (project or Target Version)

**Proof Artifacts:**
- Screenshot: Application showing two tabs with "Overview" selected, displaying the existing hierarchy view
- Screenshot: Switching to "Progress" tab and back to "Overview" confirms data is preserved

### Unit 2: Progress Tab - Tabular Layout with Status Columns

**Purpose:** Render the hierarchy data in a flat table with story points distributed across workflow-status columns.

**Functional Requirements:**
- The system shall display a table with a left "Item" column and 8 data columns: Product, Sizing, Active, Development, QA, Docs, Done, Total
- The system shall render Initiative rows in bold blue text, Parent Epic rows in purple text, Work Epic rows in teal text, and Work Ticket rows in gray text
- The system shall apply moderate indentation to distinguish hierarchy levels (Initiative flush left, Parent Epic indented 1 level, Work Epic 2 levels, Work Ticket 3 levels) in addition to color coding
- The system shall display each ticket key as a clickable Jira hyperlink at all hierarchy levels (Initiative, Parent Epic, Work Epic, Work Ticket)
- The system shall show the ticket key and summary in the Item column for work tickets (e.g., "PROJ-1234 - Fix login bug")
- The system shall enable horizontal scrolling on the table when content exceeds the viewport width

**Proof Artifacts:**
- Screenshot: Progress tab showing the full table with all hierarchy levels, indentation, color coding, and clickable links
- Screenshot: Horizontal scrolling demonstrated with wide content

### Unit 3: Story Point Distribution Logic

**Purpose:** Place each work ticket's story points in the correct status column and aggregate upward through the hierarchy.

**Functional Requirements:**
- The system shall place a work ticket's story points in the "Product" column if its status is "Backlog" or "Discovery"
- The system shall place a work ticket's story points in the "Sizing" column if its status is "Ready to Size"
- The system shall place a work ticket's story points in the "Active" column if its status is "Active"
- The system shall place a work ticket's story points in the "Development" column if its status is "Development" or "Code Review"
- The system shall place a work ticket's story points in the "QA" column if its status is "Ready for Test", "Test", or "Ready to Merge"
- The system shall place a work ticket's story points in the "Docs" column if the ticket's project key starts with "PD-" AND its status is NOT "Done" or "Resolved"
- The system shall place a work ticket's story points in the "Done" column if its status is "Done" or "Resolved"
- The system shall leave the "Total" column blank for work ticket rows
- The system shall display the sum of child work ticket story points in each column for Work Epic rows
- The system shall display the sum of all descendant work ticket story points in each column for Parent Epic and Initiative rows
- The system shall display the sum of all column values in the "Total" column for Work Epic, Parent Epic, and Initiative rows

**Proof Artifacts:**
- Screenshot: Work tickets showing story points in the correct status column based on their state
- Screenshot: Work Epic row showing summed story points from its child tickets with a Total
- Screenshot: Parent Epic and Initiative rows showing aggregated totals from all descendants

## Non-Goals (Out of Scope)

1. **Editing or updating tickets**: The Progress tab is read-only; no inline editing of story points or status
2. **Filtering or sorting within the Progress tab**: No column sorting, status filtering, or search within the table (may be added as a future enhancement)
3. **Exporting data**: No CSV/Excel export functionality from the Progress tab (may be added as a future enhancement)
4. **Custom status-to-column mapping**: The mapping is hardcoded per the requirements; no user configuration of which statuses map to which columns

## Design Considerations

- **Color scheme for hierarchy levels (matching Overview tab):**
  - Initiative: Bold blue text (`#1E88E5`)
  - Parent Epic: Purple text (`#8E24AA`)
  - Work Epic: Teal text (`#00897B`)
  - Work Ticket: Gray text (`#757575`)
- **Indentation:** Use CSS padding-left to indent each hierarchy level (e.g., 0px, 20px, 40px, 60px)
- **Table styling:** Use `st.markdown` with HTML table or Streamlit dataframe/`st.container` with horizontal scroll enabled
- **Horizontal scrolling:** Wrap table in a container with `overflow-x: auto`

## Repository Standards

- Follow existing Python module structure (one module per concern)
- Use the same color constants from `ui_components.py` where applicable
- Reuse `_jira_url()` and link-building helpers from `ui_components.py`
- Maintain the pattern of rendering functions in `ui_components.py`
- Use `st.session_state` for data persistence across tab switches (already established)
- Use Jira REST API v3 via `requests` (no `jira` library) — though this feature requires no new API calls
- Follow conventional commit format for git commits

## Technical Considerations

- **No new Jira API calls**: The Progress tab operates entirely on the `hierarchy_data` already fetched and stored in `st.session_state`
- **Streamlit tabs**: Use `st.tabs(["Overview", "Progress"])` to create the tabbed interface; tab state is managed by Streamlit
- **HTML rendering**: The table will likely require `st.markdown(..., unsafe_allow_html=True)` for color-coded, indented, clickable rows — consistent with existing approach in `ui_components.py`
- **Status matching**: Status comparisons should be case-insensitive to handle variations in Jira status names
- **Docs column logic**: Requires checking the ticket key prefix for "PD-" in addition to status; this is a compound condition unlike other columns
- **Story point handling**: Tickets with `None`/null story points should contribute 0 to aggregations and show blank in their row cell

## Security Considerations

No specific security considerations identified. This feature adds a read-only view of already-fetched data. No new credentials, API calls, or sensitive data handling is introduced.

## Success Metrics

1. **Tab switching speed**: Switching between Overview and Progress tabs completes instantly (no Jira re-query)
2. **Data accuracy**: Story points in each column match the ticket's actual Jira status, verified manually against Jira
3. **Aggregation correctness**: Work Epic, Parent Epic, and Initiative totals equal the sum of their descendant work ticket story points
4. **Cross-platform**: Progress tab renders correctly on both Windows and macOS

## Open Questions

No open questions at this time.
