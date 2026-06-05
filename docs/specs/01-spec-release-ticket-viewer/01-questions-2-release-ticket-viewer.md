# 01 Questions Round 2 - Release Ticket Viewer

Follow-up questions based on your Round 1 answers.

## 1. Multi-Project Support

You selected multi-project support. How should this work?

- [ ] (A) A list of project keys is configured in config.properties (e.g., `jira.projects=INT,PROJ2,PROJ3`), user selects one or more from that list in the UI
- [x] (B) The tool queries Jira for all accessible projects and presents them in a dropdown/multi-select
- [ ] (C) User can type in any project key(s) freely in the UI
- [ ] (D) Other (describe)

## 2. Multi-Project Display

When multiple projects are selected, should the hierarchy view combine them or keep them separate?

- [x] (A) Combined — all Initiatives from all selected projects shown in one unified tree
- [ ] (B) Separated — each project gets its own section/tab in the UI
- [ ] (C) Other (describe)

## 3. Caching Behavior

You selected both "fetch fresh on load" and "cache with refresh button." To clarify the intended behavior:

- [x] (A) Cache data after the first fetch per session; show cached data on subsequent views; provide a "Refresh" button to re-fetch from Jira
- [ ] (B) Always fetch fresh when a new Target Version is selected, but cache within the same Target Version selection until "Refresh" is clicked
- [ ] (C) Other (describe)

## 4. Target Version Dropdown Source

For populating the Target Version dropdown, where should the list come from?

- [x] (A) Query all unique Target Version values from the selected project(s) — this may be a slow query
- [ ] (B) Use Jira's project versions API endpoint (the "Versions" configured in project settings)
- [ ] (C) Other (describe)

## 5. Story Points Field

For the moderate detail level, which story points field should be displayed for Work Tickets?

- [x] (A) Story Points - Total (customfield_10004)
- [ ] (B) Story Points - Dev (customfield_11103) and Story Points - Test (customfield_11102) shown separately
- [ ] (C) All three — Dev, Test, and Total
- [ ] (D) Other (describe)
