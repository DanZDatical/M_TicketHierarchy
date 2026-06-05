# 05-spec-report-tab.md

## Introduction/Overview

The Release Ticket Viewer application currently has four tabs (Overview, Progress, Sprints, Visual) for visualizing Jira ticket hierarchies. This feature adds a fifth "Report" tab that presents a polished, dashboard-style summary of the release status — modeled after the reference HTML report at `./REFERENCE-report_example/Liquibase_5.2_Release_Status.html`. The Report tab provides a single-page executive view with KPI cards, charts, and collapsible hierarchical issue listings, all built from the same data already fetched for the other tabs (with the minor addition of the Priority field).

## Goals

- Provide a high-level executive dashboard view of the release status in a single tab
- Replicate the visual presentation of the reference HTML report as closely as possible within Streamlit, including header, KPI cards, charts, and collapsible issue sections
- Reuse existing hierarchy data without additional Jira API calls (except adding `priority` to the already-fetched fields)
- Show all four hierarchy levels (Initiative, Parent Epic, Work Epic, Work Tickets) in the collapsible issue section — a deliberate enhancement over the reference report's flat Work Epic grouping
- Maintain consistency with the existing application patterns (Altair for charts, HTML rendering for tables, Streamlit components)

## User Stories

- **As a release manager**, I want to see a dashboard-style summary of the release so that I can quickly assess overall progress and share status with stakeholders.
- **As a release manager**, I want to see KPI cards with counts and percentages for each phase (Completed, In Progress, In QA, Not Started) so that I can understand the distribution of work at a glance.
- **As a release manager**, I want to see charts breaking down the release by phase, detailed status, issue type, and priority so that I can identify patterns and areas of concern.
- **As a release manager**, I want to drill into collapsible sections showing the full hierarchy (Initiative > Parent Epic > Work Epic > Work Tickets) so that I can inspect specific areas without leaving the dashboard.
- **As a release manager**, I want a reference listing of all container tickets (Initiatives, Parent Epics, Work Epics) at the bottom of the report so that I can confirm organizational coverage.

## Demoable Units of Work

### Unit 1: Header and KPI Cards

**Purpose:** Deliver the top section of the Report tab — a styled header with progress bar and 5 KPI cards summarizing the release status. This gives the user immediate value and establishes the visual framework.

**Functional Requirements:**
- The system shall add a "Report" tab as the last tab (after Visual) in `app.py`
- The system shall add `priority` to the fields list in `get_work_tickets_by_version()` in `jira_client.py` and extract it in `_extract_issue_info()` in `hierarchy_builder.py`
- The system shall render a dark-background header section containing:
  - Report title in the format "[Target Version] Release Status"
  - Current date
  - Total work item count (work tickets only, excluding Epics & Initiatives)
  - A clickable Jira JQL link that opens the corresponding JQL query in Jira
  - A segmented progress bar showing counts for each phase (Completed, In Progress, In QA, Not Started, Other) with proportional widths and distinct colors
  - A legend below the progress bar identifying each phase segment with its color and count
- The system shall render 5 KPI cards in a horizontal row below the header:
  - Total Work Items (dark text)
  - Completed (green, with count and percentage)
  - In Progress (blue, with count and percentage)
  - In QA (amber, with count and percentage)
  - Not Started (gray, with count and percentage)
- The system shall classify each work ticket's status into one of 5 phases using this mapping:
  - **Completed** (green, `#22c55e`): Done, Resolved
  - **In Progress** (blue, `#3b82f6`): Active, Code Review, Development, Ready to Merge
  - **In QA** (amber, `#f59e0b`): Ready for Test, Test
  - **Not Started** (gray, `#9ca3af`): Backlog, Ready to Size, Conditioning, Discovery
  - **Other** (purple, `#8b5cf6`): Any status not in the above categories
- The system shall reuse existing hierarchy data from session state without making additional Jira API calls (beyond the priority field addition)

**Proof Artifacts:**
- Screenshot: Report tab showing dark header with progress bar, legend, and 5 KPI cards with correct counts and percentages
- Screenshot: Jira JQL link in the header is clickable and opens the correct query in Jira

### Unit 2: Charts Section

**Purpose:** Render four Altair charts that visualize the release data by phase, detailed status, issue type, and priority — matching the reference report's chart section.

**Functional Requirements:**
- The system shall render 4 charts in a 2x2 grid layout below the KPI cards
- The system shall render a "Phase Breakdown" donut chart (top-left) showing the 5 phase categories with:
  - Colors matching the phase mapping (`#22c55e`, `#3b82f6`, `#f59e0b`, `#9ca3af`, `#8b5cf6`)
  - Legend with labels and counts
  - Total count displayed in the center of the donut
- The system shall render a "Status Breakdown" horizontal bar chart (top-right) showing individual Jira statuses with:
  - Bars colored by their parent phase category
  - Sorted by count descending
- The system shall render an "Issue Type" pie/donut chart (bottom-left) showing the distribution of issue types (Story, Bug, Task, Improvement, etc.) with:
  - Distinct colors per type
  - Legend with labels and counts
- The system shall render a "Priority" horizontal bar chart (bottom-right) showing the distribution by priority (P2, P3, P4, P5, etc.) with:
  - Bars colored distinctly per priority level
  - Sorted by priority level
- All charts shall use Altair, consistent with the existing Visual tab

**Proof Artifacts:**
- Screenshot: 2x2 chart grid with Phase donut, Status bar, Issue Type pie, and Priority bar charts populated with correct data
- Screenshot: Chart tooltips display correct counts when hovering

### Unit 3: Collapsible Hierarchical Issue Listing

**Purpose:** Render the expandable issue sections showing the full 4-level hierarchy with per-section progress bars and detail tables.

**Functional Requirements:**
- The system shall render an "Issues by Hierarchy" section below the charts
- The system shall display collapsible sections organized as: Initiative > Parent Epic > Work Epic > Work Tickets (all 4 hierarchy levels)
- Each Initiative section shall display:
  - The initiative key (as a clickable Jira link), summary, total item count badge, and phase summary text (e.g., "Completed: 37 | In Progress: 7 | In QA: 3")
  - A mini segmented progress bar showing the phase distribution for all work tickets under that initiative
  - Nested collapsible Parent Epic sections inside
- Each Parent Epic section shall display:
  - The parent epic key (as a clickable Jira link), summary, item count badge, and phase summary
  - A mini segmented progress bar
  - Nested collapsible Work Epic sections inside
- Each Work Epic section shall display:
  - The work epic key (as a clickable Jira link), summary, item count badge, and phase summary
  - A mini segmented progress bar
  - A table of work tickets with columns: Key (clickable Jira link), Summary, Status (colored badge), Type, Priority, Assignee
- Unlinked items shall use the existing "Unlinked Items" naming convention from the other tabs
- The first few initiative sections shall default to expanded; deeper levels shall default to collapsed
- Status badges in the work ticket table shall use colors matching the phase mapping

**Proof Artifacts:**
- Screenshot: Hierarchical collapsible sections showing Initiative > Parent Epic > Work Epic > Work Tickets with mini progress bars
- Screenshot: Expanded Work Epic section showing the detail table with all 6 columns populated
- Screenshot: Unlinked items section displaying correctly

### Unit 4: Reference Section (Container Tickets)

**Purpose:** Render a collapsible reference section at the bottom listing all container tickets (Initiatives, Parent Epics, Work Epics) from the hierarchy data.

**Functional Requirements:**
- The system shall render a collapsible "Epics & Initiatives" reference section at the bottom of the Report tab
- The section shall be collapsed by default
- The section header shall show the total count of container tickets (e.g., "Epics & Initiatives (container tickets -- 85 total)")
- The section shall contain a table listing all Initiatives, Parent Epics, and Work Epics extracted from the existing hierarchy data
- The table shall have columns: Key (clickable Jira link), Summary, Type (Initiative/Epic), Status (colored badge), Priority
- The system shall NOT make additional Jira API calls for this section — it shall use only data already in the hierarchy
- A brief description line shall appear above the table (e.g., "These are organizational containers targeting [version], listed for reference.")

**Proof Artifacts:**
- Screenshot: Collapsed reference section with correct total count in header
- Screenshot: Expanded reference section showing the container ticket table with all columns

## Non-Goals (Out of Scope)

1. **Additional Jira API calls**: The Report tab shall not introduce new Jira queries beyond adding `priority` to the existing work ticket field list. All data comes from the hierarchy already built for other tabs.
2. **Export/download functionality**: The Report tab will not support exporting the report as HTML, PDF, or any other format at this time.
3. **Modifying existing tabs**: No changes to the Overview, Progress, Sprints, or Visual tabs (other than adding `priority` to the shared data retrieval which does not affect their rendering).
4. **Custom status-to-phase configuration**: The phase mapping is hardcoded per the reference report. Making it user-configurable is out of scope.
5. **Story point aggregation in the Report tab**: The Report tab focuses on ticket counts and phases, not story point distribution (which is the Progress tab's responsibility).

## Design Considerations

The Report tab's visual design should closely follow the reference HTML report at `./REFERENCE-report_example/Liquibase_5.2_Release_Status.html`:

- **Header**: Dark gradient background (`#1e293b` to `#334155`), white text, segmented progress bar with colored segments, legend below
- **KPI Cards**: White cards with large bold count numbers, colored by phase, with percentage below. 5 cards in a horizontal row.
- **Charts**: 2x2 grid of Altair charts. Phase colors: green (`#22c55e`), blue (`#3b82f6`), amber (`#f59e0b`), gray (`#9ca3af`), purple (`#8b5cf6`).
- **Issue Sections**: White card-style collapsible sections with mini progress bars, tables with striped rows and hover highlighting
- **Reference Section**: Collapsible section with muted header styling

Since this is rendered within Streamlit, some design elements will use `st.markdown()` with `unsafe_allow_html=True` for the header, progress bars, and KPI cards (consistent with how the Progress and Sprints tabs already render HTML tables). Charts will use native Altair rendering via `st.altair_chart()`.

## Repository Standards

- **Architecture**: New rendering function(s) added to `ui_components.py`, called from `app.py` — consistent with existing tab pattern
- **Data flow**: Hierarchy data passed from `app.py` to rendering function; no direct Jira calls from UI components
- **Field additions**: New fields added to `jira_client.py` field lists and extracted in `hierarchy_builder.py` `_extract_issue_info()`
- **HTML rendering**: Use `st.markdown(html, unsafe_allow_html=True)` for styled components, consistent with Progress and Sprints tabs
- **Color constants**: Define new color constants at the top of `ui_components.py`, consistent with existing `COLOR_*` pattern
- **Commit conventions**: Use conventional commit messages (e.g., `feat: add Report tab with dashboard view`)
- **Cross-platform**: Must work on both Windows and macOS

## Technical Considerations

- **Priority field addition**: Add `'priority'` to the `fields` list in `get_work_tickets_by_version()`. Extract `priority` in `_extract_issue_info()` as a simple string (e.g., "P3"). This is a standard Jira field, not a custom field.
- **Altair charts**: Use `alt.Chart()` with `mark_arc()` for donut/pie charts and `mark_bar()` for bar charts. The existing `altair` and `pandas` imports in `ui_components.py` can be reused.
- **Status-to-phase mapping**: Implement as a dictionary lookup in `ui_components.py`. Statuses not in the mapping fall into "Other."
- **HTML rendering for header/KPIs**: Use inline CSS within `st.markdown()` blocks, similar to how the Sprints tab renders its HTML table. The dark header and KPI cards will be HTML/CSS rendered inline.
- **Streamlit layout**: Use `st.columns()` for KPI card row and chart grid. Use `st.expander()` or custom HTML `<details>` elements for collapsible sections.
- **Performance**: All data is pre-computed from the existing hierarchy. The Report tab only iterates over the hierarchy data structure to compute counts — no API calls, no heavy computation.
- **Tab caching**: Per the feature requirement, switching to the Report tab reuses existing data and does NOT trigger a data refresh.

## Security Considerations

- The Jira JQL link in the header will contain the project keys and target version name in the URL. This is the same information already visible in the sidebar and is not sensitive beyond what the user has already selected.
- No new credentials or tokens are introduced.
- Proof artifact screenshots should not include sensitive ticket content if shared externally.

## Success Metrics

1. **Visual fidelity**: The Report tab's layout and styling closely matches the reference HTML report, accounting for Streamlit rendering constraints
2. **Data accuracy**: KPI counts, chart values, and issue listings match the data shown in the other tabs (Progress, Overview) for the same selection
3. **No new API calls**: The Report tab renders entirely from existing hierarchy data (plus the priority field now included in the standard fetch)
4. **Cross-platform**: Report tab renders correctly on both Windows and macOS
5. **Tab switching**: Navigating to/from the Report tab does not trigger data re-fetching

## Open Questions

1. Should the hierarchical issue sections sort by item count (most items first, like the reference report) or alphabetically by key?
2. For the Phase donut chart center text — Altair has limited support for center text in donut charts. Should we use a workaround (layered text mark) or accept a slightly different visual than the reference?
