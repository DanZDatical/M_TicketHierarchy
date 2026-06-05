# 01-spec-release-ticket-viewer

## Introduction/Overview

The Release Ticket Viewer is a local-running Streamlit GUI tool that connects to a Jira instance and visualizes the ticket hierarchy for a specific Target Version. Users select a Target Version and the tool finds all Work Tickets assigned to it, then walks up the hierarchy (Work Epic → Parent Epic → Initiative) to display a complete, color-coded, expandable tree. The tool flags any Work Epic, Parent Epic, or Initiative that is missing the selected Target Version, making it easy to spot incomplete version tagging.

## Goals

- Provide a visual, interactive hierarchy view of all tickets associated with a given Target Version
- Clearly identify gaps where parent items (Work Epics, Parent Epics, Initiatives) are missing the expected Target Version assignment
- Support querying across multiple Jira projects in a single view
- Make ticket keys clickable links that open directly in Jira for quick navigation
- Run identically on Windows and macOS with no platform-specific setup

## User Stories

- **As a release manager**, I want to select a Target Version and see all associated Work Tickets organized under their Work Epic → Parent Epic → Initiative hierarchy so that I can understand the full scope of a release.
- **As a release manager**, I want to immediately see which Work Epics, Parent Epics, or Initiatives are missing the Target Version so that I can fix tagging gaps before a release review.
- **As a project lead**, I want to view tickets from multiple Jira projects in one combined hierarchy so that I can see cross-project release scope in a single place.
- **As a team member**, I want to click on any ticket key and be taken directly to that ticket in Jira so that I can quickly review or update details.

## Demoable Units of Work

### Unit 1: Jira Connection and Project/Version Selection UI

**Purpose:** Establish the foundation — connect to Jira, let the user select projects and a Target Version, and confirm connectivity works.

**Functional Requirements:**
- The system shall read Jira credentials (URL, token, email) from a `config.properties` file
- The system shall connect to Jira using REST API v3 with basic authentication
- The system shall query Jira for all accessible projects and present them in a multi-select dropdown
- The system shall query the selected project(s) for all unique Target Version values and present them in a searchable dropdown that also accepts typed custom values
- The system shall handle whitespace characters in Target Version names correctly
- The system shall display a clear error message if the connection to Jira fails or credentials are missing/invalid

**Proof Artifacts:**
- Screenshot: Streamlit UI showing project multi-select populated with Jira projects demonstrates successful Jira connection
- Screenshot: Target Version dropdown populated with versions from selected project(s) demonstrates version query works

### Unit 2: Hierarchy Data Retrieval

**Purpose:** Given a Target Version, retrieve all related tickets and assemble the full hierarchy (bottom-up from Work Tickets to Initiatives).

**Functional Requirements:**
- The system shall find all Work Tickets (stories, bugs, tasks, and other types) that have the selected Target Version assigned (`customfield_12931`)
- The system shall identify the parent Work Epic for each Work Ticket using the parent-child relationship
- The system shall identify the Parent Epic linked to each Work Epic using issue links with the "created" semantic (Parent Epic created Work Epic)
- The system shall identify the Initiative linked to each Parent Epic using issue links with the "created" semantic (Initiative created Parent Epic)
- The system shall de-duplicate hierarchy items when multiple Work Tickets share the same Work Epic, Parent Epic, or Initiative
- The system shall cache retrieved data for the session and provide a "Refresh" button to re-fetch from Jira
- The system shall display a loading/progress indicator while fetching data from Jira

**Proof Artifacts:**
- Screenshot: Streamlit UI showing a loading indicator while data is being fetched demonstrates progress feedback
- Screenshot: Streamlit UI displaying retrieved hierarchy data (even in raw/debug form) demonstrates successful data retrieval and assembly

### Unit 3: Hierarchy Visualization with Color-Coded Tree

**Purpose:** Display the assembled hierarchy as an interactive, expandable tree with color-coded levels and ticket detail.

**Functional Requirements:**
- The system shall display the hierarchy as an expandable/collapsible tree using Streamlit expanders
- The system shall color-code hierarchy levels: Initiatives, Parent Epics, Work Epics, and Work Tickets shall each have a distinct color
- The system shall display the following for each ticket: key (as a clickable hyperlink to Jira), summary, and status
- The system shall additionally display assignee and Story Points - Total (`customfield_10004`) for Work Tickets
- The system shall construct Jira hyperlinks using the base URL from `config.properties` combined with the ticket key (e.g., `https://your-instance.atlassian.net/browse/INT-123`)
- The system shall organize the tree as: Initiative → Parent Epic → Work Epic → Work Tickets
- When multiple projects are selected, the system shall display all Initiatives in one combined tree

**Proof Artifacts:**
- Screenshot: Streamlit UI showing the full expandable hierarchy with color-coded levels demonstrates visualization works
- Screenshot: Expanded tree nodes showing ticket details (key as link, summary, status, assignee, story points) demonstrates detail level is correct

### Unit 4: Target Version Mismatch Detection and Warning Display

**Purpose:** Flag hierarchy items that are missing the expected Target Version, so users can identify and fix tagging gaps.

**Functional Requirements:**
- The system shall check each Work Epic's Target Version field to determine if it includes the selected Target Version
- The system shall check each Parent Epic's Target Version field to determine if it includes the selected Target Version
- The system shall check each Initiative's Target Version field to determine if it includes the selected Target Version
- The system shall account for the fact that Work Epics, Parent Epics, and Initiatives may have multiple Target Versions assigned (the selected version just needs to be one of them)
- The system shall highlight the entire row/item with a warning color (e.g., red or orange background) when the selected Target Version is missing
- The system shall not flag items where the Target Version is present (even if they have additional versions assigned)

**Proof Artifacts:**
- Screenshot: Streamlit UI showing items with and without the Target Version, where missing items are highlighted in warning color demonstrates mismatch detection works
- Screenshot: An item with multiple Target Versions (including the selected one) shown without warning color demonstrates multi-version handling is correct

## Non-Goals (Out of Scope)

1. **Editing or updating Jira tickets** — this tool is read-only; no modifications to Jira data
2. **Exporting to CSV, PDF, or other formats** — visualization only in the Streamlit UI for this spec
3. **User authentication/login UI** — credentials are managed via the config.properties file, not through a login screen
4. **Historical tracking or version comparison** — the tool shows the current state for a single Target Version at a time
5. **Ticket filtering beyond Target Version** — no filtering by status, assignee, sprint, etc. in this spec

## Design Considerations

- The Streamlit UI should use a sidebar for project selection and Target Version selection, with the main area dedicated to the hierarchy tree
- Color coding for hierarchy levels should use visually distinct, accessible colors. Suggested palette:
  - Initiative: Blue
  - Parent Epic: Purple/Magenta
  - Work Epic: Teal/Cyan
  - Work Tickets: Default/Gray
- Warning highlight for missing Target Version should use red or orange background that is clearly distinguishable from the level colors
- The expandable tree should default to collapsed state so users can drill into areas of interest
- A "Refresh" button should be prominently placed near the top of the main area

## Repository Standards

- Python project with dependencies managed via `requirements.txt`
- Configuration via `config.properties` file (not environment variables)
- Custom field references documented in `INT_custom_fields.md`
- Cross-platform compatibility required (Windows and macOS)
- Streamlit as the UI framework (per project preference in CLAUDE.md)

## Technical Considerations

- **Jira REST API v3** must be used (not v2)
- **Target Version** is `customfield_12931` — this is a multi-value field, so queries and checks must handle arrays/lists
- **Issue links** use the "created" semantic for Initiative→Parent Epic and Parent Epic→Work Epic relationships; the code must check both inward and outward link directions
- **Parent-child relationships** are used between Work Epics and Work Tickets (via `parent` field or Epic Link `customfield_10200`)
- **Bottom-up traversal**: The query strategy starts from Work Tickets with the Target Version, then walks up to Work Epics, Parent Epics, and Initiatives — this is more efficient than top-down since not all Initiatives/Epics may be tagged
- **Session caching**: Use Streamlit's `st.session_state` to cache fetched data within a session; the "Refresh" button clears this cache and re-fetches
- **Performance**: Fetching unique Target Versions across projects may be slow for large Jira instances; consider showing a spinner and fetching in batches if needed
- The `jira` Python library (used in reference code) is the recommended client library

## Security Considerations

- **API token** is stored in `config.properties` which must NOT be committed to version control; the `.gitignore` should exclude `config.properties`
- The `config.properties.template` file (without actual credentials) is the only config file that should be committed
- No sensitive data (tokens, emails, Jira URLs) should appear in screenshots used as proof artifacts
- All Jira communication uses HTTPS (enforced by Atlassian Cloud)

## Success Metrics

1. **Hierarchy completeness**: Given a Target Version, the tool displays 100% of the Work Tickets with that version and correctly maps them up through Work Epic → Parent Epic → Initiative
2. **Mismatch detection accuracy**: All Work Epics, Parent Epics, and Initiatives missing the Target Version are flagged with zero false positives or false negatives
3. **Cross-platform parity**: The tool runs identically on Windows and macOS with the same Streamlit UI
4. **Usability**: A user can go from launching the tool to viewing a hierarchy in under 60 seconds (excluding Jira query time)

## Open Questions

1. Should the tool handle cases where a Work Ticket has no parent Work Epic (orphaned tickets)? If so, how should they be displayed?
2. Should the tool handle cases where a Work Epic has no linked Parent Epic, or a Parent Epic has no linked Initiative? Should these appear as "unlinked" items in the tree?
3. For the Target Version dropdown query, is there a practical limit on the number of versions that might exist? If thousands, we may need pagination or a different approach.
