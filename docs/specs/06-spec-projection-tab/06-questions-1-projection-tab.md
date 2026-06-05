# 06 Questions Round 1 - Projection Tab

Please answer each question below (select one or more options, or add your own notes). Feel free to add additional context under any question.

## 1. Sprint Ordering & Selection

The `ProjectionFeature.txt` describes a "start sprint" and "end sprint" for a range of prior sprints. The app currently stores each ticket's Sprint field as a list of free-text names (e.g., `"INT Sprint 42"`). The tool needs a way to know which sprints came before which, and which sprints the user can choose from.

How should the user pick start/end sprints, and how should the tool order them?

- [ ] (A) Dropdowns of all distinct Sprint names seen across the currently-loaded hierarchy data, ordered by Jira Agile sprint `startDate` fetched from the Agile API (most authoritative, requires extra API calls once per refresh — closed sprints have real start/end dates in Jira)
- [ ] (B) Dropdowns of all distinct Sprint names in hierarchy data, ordered alphabetically/naturally (no extra API calls; relies on sprint names being naturally sortable like "INT Sprint 42", "INT Sprint 43")
- [ ] (C) Free-text input fields — user types the exact sprint names; tool does not need to know order, it just queries Jira for tickets closed in those named sprints
- [ ] (D) Dropdowns populated from Agile API (all closed + active sprints for the selected projects), ordered by Jira sprint startDate — independent of hierarchy data so the user can pick sprints even if no tickets in them match the current Target Version
- [x] (E) Other (describe) A dropdown consisting of sprints listed in order (all have numbers in their name that indicate their sequencing) that were created since July 1, 2025

## 2. Scope of Tickets Counted Toward Velocity

When computing "average tickets closed per sprint" and "average story points closed per sprint" over the prior-sprint range, which tickets should be included?

- [ ] (A) Only tickets with the currently-selected Target Version (velocity reflects the same release's past pace — smaller data set but release-specific)
- [x] (B) All tickets in the selected project(s) closed in those prior sprints, regardless of Target Version (more data, more stable velocity; requires a new Jira query beyond the current hierarchy cache)
- [ ] (C) All tickets in the selected project(s) *excluding* Epics and Initiatives (same as B but restricted to Work Tickets only — stories/bugs/tasks)
- [ ] (D) Other (describe)

## 3. Defining a "Closed" Ticket in a Prior Sprint

Jira tickets can belong to multiple sprints and can be closed at any time. For velocity math, we need to decide what "closed in sprint X" means.

- [ ] (A) Ticket's status is currently Done/Resolved AND the ticket's Sprint field contains sprint X (simple; attributes a ticket to every sprint it ever touched — may over-count multi-sprint tickets)
- [x] (B) Ticket's status is currently Done/Resolved AND sprint X is the **last** sprint in the ticket's Sprint list (attributes each closed ticket to exactly one sprint — the one it completed in)
- [ ] (C) Use Jira resolutiondate — ticket is counted in the sprint whose date range contains its resolutiondate (most accurate; requires sprint start/end dates from Agile API and the `resolutiondate` field on tickets)
- [ ] (D) Other (describe)

## 4. Scope of "Remaining Work" in the Numerator

The projection is "remaining work ÷ velocity = remaining sprints". What counts as "remaining"?

- [x] (A) All tickets with the selected Target Version whose status is NOT Done/Resolved — simple count for the ticket-velocity formula; sum of Story Points for the point-velocity formula (treat missing/null story points as 0)
- [ ] (B) Same as A, but skip tickets with null/missing Story Points in the point formula entirely (do not assume 0), and show a warning count of skipped tickets
- [ ] (C) Same as A, but for tickets with null Story Points, impute the average story-point size from the velocity range
- [x] (D) Other (describe) post a warning on the points velocity output indicating the number of tickets without points

## 5. Presentation of the Projection Result

How should the projected remaining sprints be displayed?

- [ ] (A) Two KPI-style cards side-by-side: "Projected Sprints (by Ticket Velocity)" and "Projected Sprints (by Point Velocity)" — each showing the number (rounded up to whole sprints) plus the raw decimal and the inputs used (remaining count / velocity)
- [ ] (B) A single card showing a range: min/max of the two projections
- [x] (C) Both cards plus a small table listing: remaining ticket count, remaining points, ticket velocity, point velocity, projected sprints by each method
- [ ] (D) Other (describe)

## 6. VelocityCache.properties — File Format & Keying

The file needs to store per-project(set) velocity data: start sprint, end sprint, closed-ticket velocity, closed-point velocity.

- [x] (A) Java-style `.properties` key=value file. Key each entry by a sorted-and-joined project keys string, e.g. `INT_OPS.start_sprint=INT Sprint 40`, `INT_OPS.closed_ticket_velocity=12.5`. One flat file, multiple project combinations coexist.
- [ ] (B) Properties file keyed per single project (not per combination), e.g. `INT.start_sprint=...`. When multiple projects are selected, velocities are summed/averaged from each project's cache.
- [ ] (C) Properties file keyed per (project-combination, target-version) pair, so different releases can have their own saved range: `INT_OPS.v5.2.start_sprint=...`
- [ ] (D) Other (describe)

## 7. Behavior When No Cached Velocity Exists

On first visit to the Projection tab for a new project/target-version, `VelocityCache.properties` has no matching entry.

- [x] (A) Show the config panel with empty start/end sprint fields and no projection until the user picks a range and clicks "Recalculate Velocity"
- [ ] (B) Auto-pick a default range (e.g., the last 3 closed sprints based on ordering from Q1), compute velocity on first load, display projection immediately, but do NOT persist to file until the user clicks "Recalculate Velocity"
- [ ] (C) Auto-pick and auto-persist on first load
- [ ] (D) Other (describe)

## 8. "Reset Values" Button Semantics

The spec says "returns the start and end sprint fields to their prior values". What are "prior values"?

- [ ] (A) The last values saved in `VelocityCache.properties` for the current project/version context (undoes unsaved edits in the input fields)
- [x] (B) The values at the moment the tab was opened this session (undoes all edits made in this session)
- [ ] (C) Other (describe)

## 9. Red-Highlight Behavior

"If either or both of these are modified by the user, then the value should be highlighted red until it is reset."

- [x] (A) The input field background/border turns red as soon as the user changes it from the currently-saved-cache value, and returns to normal after "Recalculate Velocity" (which updates the cache) OR "Reset Values" is clicked. The displayed velocity numbers do NOT turn red — only the sprint inputs.
- [ ] (B) Both the sprint inputs and the displayed velocity numbers turn red when the sprint inputs differ from saved — signaling the shown velocities are out-of-date relative to the inputs
- [ ] (C) Other (describe)

## 10. Divide-by-Zero / Edge Cases

What happens if the selected range has 0 closed tickets or 0 closed story points?

- [x] (A) Show a warning in the projection area: "Insufficient data — no tickets/points closed in selected range" and suppress the projection card(s) for that metric
- [ ] (B) Show "∞" or "N/A" in the projection card
- [ ] (C) Other (describe)

## 11. Data Source for Historical Closed Tickets

Depending on Q2, we may need tickets beyond what's currently in the hierarchy cache (e.g., tickets from a different Target Version but the same project that closed in the range).

- [x] (A) Make an additional Jira JQL query when "Recalculate Velocity" is clicked, scoped to the selected projects and the chosen sprint range; cache the resulting velocity numbers in `VelocityCache.properties` so subsequent tab visits don't re-query
- [ ] (B) Only ever use the already-loaded hierarchy data (restricts answer to option A in Q2) — no new queries ever
- [ ] (C) Other (describe)

## 12. Tab Ordering

Where should the "Projection" tab appear among the existing tabs (Overview, Progress, Sprints, Report)?

- [x] (A) Last — after Report
- [ ] (B) Between Sprints and Report (so all sprint-related tabs sit together)
- [ ] (C) Other (describe)
