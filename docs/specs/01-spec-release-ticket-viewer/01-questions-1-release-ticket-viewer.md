# 01 Questions Round 1 - Release Ticket Viewer

Please answer each question below (select one or more options, or add your own notes). Feel free to add additional context under any question.

## 1. Target Version Input

How should the user specify which Target Version to visualize?

- [ ] (A) Free-text input field where the user types the Target Version name exactly
- [ ] (B) Dropdown populated by querying Jira for all available Target Versions in the space
- [x] (C) Both — a dropdown with a search/filter, plus the ability to type a custom value (must handle spaces / white space characters)
- [ ] (D) Other (describe)

## 2. Jira Space / Project Scope

The tool needs to know which Jira space/project(s) to search. How should this be handled?

- [ ] (A) User enters a single project key in the UI each time (e.g., "INT")
- [ ] (B) Project key is configured in config.properties and the UI uses that
- [x] (C) User can select from multiple projects (multi-project support)
- [ ] (D) Other (describe)

## 3. Hierarchy Display Style

What visual style do you prefer for the hierarchy display in Streamlit?

- [x] (A) Expandable/collapsible tree (using Streamlit expanders) — each level can be opened/closed
- [ ] (B) Flat indented list with color-coded levels — all levels visible at once, scrollable
- [ ] (C) Column-based layout — each hierarchy level in its own column (Initiative | Parent Epic | Work Epic | Tickets)
- [ ] (D) Other (describe)

## 4. Target Version Mismatch Indicator

When a Work Epic, Parent Epic, or Initiative is missing the expected Target Version, how prominent should the warning be?

- [ ] (A) A colored icon/badge next to the item (e.g., red warning triangle)
- [x] (B) The entire row/item is highlighted in a warning color (e.g., red or orange background)
- [ ] (C) Both — icon badge AND background highlight
- [ ] (D) A separate summary section listing all mismatches
- [ ] (E) Other (describe)

## 5. Ticket Detail Level

How much information should be shown for each ticket in the hierarchy?

- [ ] (A) Minimal — just ticket key, summary, and status
- [x] (B) Moderate — key, summary, status, assignee, and story points
- [ ] (C) Detailed — key, summary, status, assignee, story points, sprint, and any other relevant fields
- [ ] (D) Other (describe)

## 6. Clickable Links

Should ticket keys be clickable links that open the ticket in Jira?

- [x] (A) Yes, all ticket keys should be hyperlinks to Jira
- [ ] (B) No, just display the key as text
- [ ] (C) Other (describe)

## 7. Data Refresh

How should the tool handle data freshness?

- [x] (A) Fetch fresh data from Jira every time the page loads or Target Version is selected
- [x] (B) Cache data locally with a manual "Refresh" button to re-fetch
- [ ] (C) Auto-refresh on a timer (e.g., every 5 minutes)
- [ ] (D) Other (describe)

## 8. Proof Artifacts

What would best demonstrate this tool is working correctly?

- [x] (A) Screenshots of the Streamlit UI showing the hierarchy with real or sample data
- [ ] (B) Screenshots plus the ability to run against a known Target Version and verify the hierarchy matches Jira
- [ ] (C) Other (describe)
