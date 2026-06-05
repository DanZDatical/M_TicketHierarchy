# 04 Questions Round 1 - Visual Tab

Please answer each question below (select one or more options, or add your own notes). Feel free to add additional context under any question.

## 1. Charting Library

Which charting library should we use for the horizontal bar chart?

- [x] (A) Altair — Streamlit's native charting engine, declarative syntax, good for grouped bars
- [ ] (B) Plotly — Rich interactivity (hover tooltips, zoom), familiar API
- [ ] (C) Matplotlib — Classic Python charting, rendered as static image via st.pyplot()
- [ ] (D) No preference — pick what works best for the grouped layout
- [ ] (E) Other (describe)

## 2. Bar Label Content

You mentioned a numeric percentage next to each bar's right-hand endpoint. Should the label include additional context?

- [ ] (A) Percentage only (e.g., "72%")
- [x] (B) Percentage plus Done/Total counts (e.g., "72% (36/50)")
- [ ] (C) Percentage plus the ticket key (e.g., "INT-123 — 72%")
- [ ] (D) Other (describe)

## 3. Zero / Empty Handling

How should the chart handle items where Total story points = 0 (no sized tickets)?

- [x] (A) Show the bar at 0% with a label
- [ ] (B) Omit the bar entirely
- [ ] (C) Show the bar with a "No Data" or "N/A" label
- [ ] (D) Other (describe)

## 4. Work Ticket Bars

You specified Initiative (blue), Parent Epic (purple), and Work Epic (green) bars. Should individual Work Tickets also appear as bars?

- [x] (A) No — stop at Work Epic level (the lowest bar)
- [ ] (B) Yes — show Work Tickets as a fourth level of bars beneath their Work Epic
- [ ] (C) Other (describe)

## 5. Y-Axis Labels

What text should appear on the Y-axis label for each bar?

- [ ] (A) Jira key only (e.g., "INT-100")
- [x] (B) Jira key + summary truncated (e.g., "INT-100 — Platform Migrat…")
- [ ] (C) Summary only, truncated
- [ ] (D) Other (describe)

## 6. Interactivity

Should the chart bars be interactive?

- [ ] (A) No interactivity needed — static chart is fine
- [ ] (B) Hover tooltip showing details (key, summary, Done/Total, percentage)
- [x] (C) Clickable bars that link to Jira
- [ ] (D) Both hover tooltips and clickable links
- [ ] (E) Other (describe)

## 7. Visual Separation Between Groups

How should Initiative groups be visually separated from each other (when there are multiple Initiatives)?

- [x] (A) Whitespace / gap between groups
- [ ] (B) A horizontal divider line between groups
- [ ] (C) Alternating background shading
- [ ] (D) No special separation needed — the blue Initiative bar is enough
- [ ] (E) Other (describe)

## 8. Chart Scale

Should all bars share the same 0–100% x-axis scale?

- [x] (A) Yes — fixed 0% to 100% scale so bars are directly comparable
- [ ] (B) No — auto-scale to the maximum value present
- [ ] (C) Other (describe)
