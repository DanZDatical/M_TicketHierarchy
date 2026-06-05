# 04-spec-visual-tab

## Introduction/Overview

The Release Ticket Viewer currently has three tabs (Overview, Progress, Sprints) that display Jira hierarchy data in expandable trees and tables. This feature adds a fourth "Visual" tab that presents a horizontal clustered bar chart showing percent-complete for each item in the hierarchy (Initiative, Parent Epic, Work Epic). The chart provides an at-a-glance view of how much work is done across the release, using the same Done/Total story point data already computed for the Progress tab.

## Goals

- Provide a visual, at-a-glance representation of completion percentage across the full hierarchy
- Reuse existing hierarchy data and Progress tab aggregation logic — no additional Jira API calls
- Display grouped horizontal bars organized by Initiative, with Parent Epics and Work Epics nested within each group
- Use color coding consistent with the existing app conventions (blue for Initiatives, purple for Parent Epics, green for Work Epics)
- Allow users to click bars to navigate directly to the corresponding Jira issue

## User Stories

- **As a release manager**, I want to see a bar chart of percent-complete for each Initiative, Parent Epic, and Work Epic so that I can quickly identify which areas are lagging behind without reading through table rows.
- **As a project stakeholder**, I want to visually compare completion rates across Initiatives so that I can assess overall release readiness at a glance.
- **As a team lead**, I want to see the Done/Total counts alongside the percentage so that I understand the magnitude behind each bar (e.g., 50% of 2 points vs. 50% of 200 points).

## Demoable Units of Work

### Unit 1: Visual Tab with Clustered Horizontal Bar Chart

**Purpose:** Deliver the complete Visual tab with a grouped horizontal bar chart that reuses existing hierarchy and aggregation data.

**Functional Requirements:**
- The system shall add a fourth tab labeled "Visual" to the existing tab bar, appearing after the "Sprints" tab.
- The system shall render a horizontal bar chart using the Altair charting library via `st.altair_chart`.
- The system shall compute percent-complete for each hierarchy item by dividing the Done column value by the Total column value from the Progress tab's aggregation logic.
- The system shall display bars grouped by Initiative. Within each Initiative group, bars shall be ordered top-to-bottom as: Initiative (blue, `#1E88E5`), then for each Parent Epic: Parent Epic (purple, `#8E24AA`) followed by its child Work Epics (green, `#00897B`).
- The system shall not display bars for individual Work Tickets — the lowest level shown is Work Epic.
- The Y-axis label for each bar shall show the Jira key plus a truncated summary (e.g., "INT-100 — Platform Migrat...").
- The X-axis shall use a fixed 0% to 100% scale so all bars are directly comparable.
- Each bar shall display a bold black label to the right of its endpoint showing the percentage and Done/Total counts (e.g., "72% (36/50)").
- Items with zero Total story points shall display a bar at 0% with a "0% (0/0)" label.
- The system shall insert whitespace/gap between Initiative groups when multiple Initiatives exist.
- The user shall be able to click a bar to open the corresponding Jira issue in a new browser tab.

**Proof Artifacts:**
- Screenshot: Visual tab visible in the tab bar alongside Overview, Progress, and Sprints demonstrates tab integration
- Screenshot: Horizontal bar chart with grouped, color-coded bars demonstrates correct hierarchy grouping and color scheme
- Screenshot: Bar labels showing "XX% (Done/Total)" in bold black text demonstrates label formatting
- Screenshot: 0% bar with "0% (0/0)" label demonstrates zero-handling behavior
- Manual test: Clicking a bar opens the correct Jira issue URL in a new tab demonstrates interactivity

## Non-Goals (Out of Scope)

1. **Drill-down or filtering within the chart**: No ability to expand/collapse groups or filter to specific Initiatives from within the Visual tab.
2. **Work Ticket-level bars**: Individual work tickets are not shown in the chart; the lowest granularity is Work Epic.
3. **Hover tooltips**: Only click-to-Jira interactivity is required; hover tooltips are not in scope.
4. **Chart export/download**: No PNG/SVG download functionality.
5. **Custom color theming**: Colors are fixed to the existing app color scheme; no user customization.

## Design Considerations

- The chart should fill the available width of the Streamlit main area (`use_container_width=True`).
- Bar height should be sufficient to read the Y-axis labels clearly; the chart should grow vertically as more items are present.
- The Initiative group gap should be visually distinct enough to separate groups without excessive whitespace.
- Y-axis labels should truncate long summaries with an ellipsis to prevent layout overflow, while keeping enough text to be identifiable.
- The bold black percentage label should be positioned just to the right of the bar endpoint, outside the bar fill, so it is always readable regardless of bar length.

## Repository Standards

- Follow existing patterns in `ui_components.py` for new rendering functions (e.g., `render_visual_chart`).
- Reuse the existing `_aggregate_sp` and `_classify_ticket_sp` helper functions for story point computation.
- Reuse the existing color constants (`COLOR_INITIATIVE`, `COLOR_PARENT_EPIC`) rather than defining new ones.
- Add the new tab in `app.py` following the same pattern as the existing three tabs.
- Use `python` (not `python3`) per system configuration.
- Maintain cross-platform compatibility (Windows and macOS).

## Technical Considerations

- **Altair** is the chosen charting library. It is already a transitive dependency of Streamlit, so no new package installation should be required.
- The percent-complete calculation reuses the same `_classify_ticket_sp` and `_aggregate_sp` functions used by `_build_progress_rows`. A shared helper should extract the per-item Done/Total values to avoid duplicating aggregation logic.
- Altair's `mark_bar` with `y`/`x` encoding and `yOffset` or row faceting can achieve the grouped layout. The `href` encoding channel supports click-to-link behavior.
- The chart's vertical size should be dynamically computed based on the number of bars to avoid squished or oversized rendering.
- A green color (`#00897B`, existing `COLOR_WORK_EPIC` teal) is specified for Work Epics on this tab. This differs from the Sprints tab where Work Epics use purple. Confirm this is intentional per the user's request for "green bars" for Work Epics on the Visual tab.

## Security Considerations

- No new credentials or API calls are introduced. All data comes from the existing hierarchy already in session state.
- Jira URLs constructed for click-through use the same `_jira_url` helper already trusted in the app.
- No data is sent to external services; the chart renders entirely client-side via Vega-Lite (Altair's backend).

## Success Metrics

1. **Visual tab renders** without errors for any hierarchy dataset that works on the existing three tabs.
2. **Percent-complete values** on the Visual tab match the Done/Total values shown on the Progress tab for the same items.
3. **Bar colors** match the specified scheme: blue for Initiative, purple for Parent Epic, green for Work Epic.
4. **Click-to-Jira** successfully opens the correct issue in a new browser tab.
5. **No additional Jira API calls** are made when switching to the Visual tab.

## Open Questions

1. The user specified "green" for Work Epic bars on the Visual tab. The existing `COLOR_WORK_EPIC` constant is teal (`#00897B`). Should we use this existing teal, or a different shade of green? (Defaulting to the existing teal constant for now.)
