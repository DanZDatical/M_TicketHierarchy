# 02 Questions Round 1 - Progress Tab

Please answer each question below (select one or more options, or add your own notes). Feel free to add additional context under any question.

## 1. Work Ticket Row Detail

For each work ticket row in the Progress tab, what identifying information should appear in the left-most column alongside the ticket key?

- [ ] (A) Ticket key only (e.g., "PROJ-1234")
- [x]] (B) Ticket key + summary (e.g., "PROJ-1234 - Fix login bug")
- [ ] (C) Ticket key + summary + assignee
- [ ] (D) Other (describe)

## 2. Docs Column - PD Project Identification

The "Docs" column applies to tickets from the "PD" project. How should we identify PD project tickets?

- [x] (A) Match by project key prefix — the ticket key starts with "PD-" (e.g., PD-1234)
- [ ] (B) A specific project key that you'll provide (describe below)
- [ ] (C) A configurable list of project keys in config.properties
- [ ] (D) Other (describe)

## 3. Initiative and Parent Epic Rows - Column Behavior

Should Initiative and Parent Epic rows also show aggregated story points across their columns (summing all descendant work tickets), or should they only display the name/label with no data columns?

- [ ] (A) Name/label only — no story point columns for Initiatives and Parent Epics
- [x] (B) Show aggregated story points summed from all descendant work tickets (same 8 columns as Work Epics)
- [ ] (C) Other (describe)

## 4. Total Column for Work Tickets

The spec says the Total column for work tickets will be "blank." For Work Epics, it sums the row. Should the Total column for work tickets also show the ticket's story points as a row total, or strictly remain blank?

- [x] (A) Strictly blank for work tickets (as stated in the spec)
- [ ] (B) Show the ticket's story points in the Total column as well
- [ ] (C) Other (describe)

## 5. Visual Hierarchy Indentation

Should work tickets be visually indented under their Work Epic, and Work Epics under Parent Epics, etc., to show the hierarchy in the left column?

- [ ] (A) Yes — indent each level (e.g., Initiative flush left, Parent Epic indented 1 level, Work Epic 2 levels, Work Ticket 3 levels)
- [ ] (B) No indentation — rely solely on text color/style to distinguish levels
- [x] (C) Moderate indentation with color (indent + color coding)
- [ ] (D) Other (describe)

## 6. Clickable Jira Links

Should the ticket keys in the Progress tab left column be clickable Jira links (like in the Overview tab)?

- [x] (A) Yes — all keys (Initiatives, Parent Epics, Work Epics, Work Tickets) should be clickable links to Jira
- [ ] (B) Only Work Ticket keys should be clickable
- [ ] (C) No clickable links — just text
- [ ] (D) Other (describe)

## 7. Version Warning Indicators

Should the Progress tab also show the Target Version mismatch warnings (like the Overview tab does)?

- [ ] (A) Yes — show a warning indicator on rows missing the Target Version
- [x] (B) No — the Progress tab is purely about story point progress, skip version warnings
- [ ] (C) Other (describe)
