# 03 Questions Round 1 - Sprints Tab

Please answer each question below (select one or more options, or add your own notes). Feel free to add additional context under any question.

## 1. Sprint Field Value Format

The Sprint field (`customfield_10007`) in Jira can return data in different formats. Do you know what format the Sprint values come back as for your Jira instance?

- [x] (A) Simple string values like "Sprint 1", "Sprint 2", etc.
- [ ] (B) Complex objects with name, id, state, startDate, endDate, etc. (common in Jira Cloud)
- [ ] (C) Not sure — please inspect the raw API response and handle whatever comes back
- [ ] (D) Other (describe)

## 2. Multiple Sprints Per Ticket

A work ticket can sometimes be assigned to more than one Sprint (e.g., it was moved from one sprint to a later one). In that case:

- [x] (A) Show ALL Sprint values — the ticket row should be green in every matching Sprint column
- [ ] (B) Show only the MOST RECENT (latest) Sprint value
- [ ] (C) Show only the ACTIVE Sprint value
- [ ] (D) Other (describe)

## 3. Initiative / Parent Epic / Work Epic Rows

The prompt says columns are based on Sprint values and work ticket rows get green cells for matching sprints. What should the Initiative, Parent Epic, and Work Epic rows show in the sprint columns?

- [x] (A) Nothing — leave their sprint columns empty/gray (they are just hierarchy grouping headers)
- [ ] (B) Aggregate — highlight all sprint columns that any child work ticket belongs to
- [ ] (C) Other (describe)

## 4. Cell Content for Work Ticket Sprint Columns

For a work ticket row, in the green-highlighted column(s) matching its Sprint value(s), what should the cell display?

- [x] (A) Just the green background color — no text content in the cell
- [ ] (B) The ticket key (e.g., "INT-1234") in the green cell
- [ ] (C) Story points value in the green cell
- [ ] (D) A checkmark or similar indicator in the green cell
- [ ] (E) Other (describe)

## 5. Work Ticket Row - Left Column Content

For the work ticket rows in the leftmost "Item" column, what information should be displayed?

- [ ] (A) Ticket key + summary (e.g., "INT-1234 - Fix login bug")
- [x] (B) Ticket key + summary + status badge
- [ ] (C) Ticket key + summary + assignee
- [ ] (D) Ticket key + summary + story points
- [ ] (E) Other (describe)

## 6. Sprint Column Header Labels

What should the column headers for the Sprint columns display?

- [x] (A) The full Sprint name as it appears in Jira (e.g., "INT Sprint 47")
- [ ] (B) Just the sprint number portion (e.g., "47")
- [ ] (C) A shortened/formatted version (describe preferred format)
- [ ] (D) Other (describe)

## 7. Tickets With No Sprint Assigned

What should happen to work tickets that have no Sprint value at all?

- [ ] (A) Still show them in the table with no green highlights (all gray cells in sprint columns)
- [x] (B) Group them in a special "Unassigned" column at the end
- [ ] (C) Hide them from the Sprints tab entirely
- [ ] (D) Other (describe)
