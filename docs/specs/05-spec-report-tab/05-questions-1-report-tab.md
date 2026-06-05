# 05 Questions Round 1 - Report Tab

Please answer each question below (select one or more options, or add your own notes). Feel free to add additional context under any question.

## 1. Status-to-Phase Mapping

The reference report groups all Jira statuses into 5 phases: **Completed**, **In Progress**, **In QA**, **Not Started**, **Other**. The current Progress tab uses 8 different status columns (Product, Sizing, Active, Development, QA, Docs, Done, Total). 

How should statuses be mapped to the 5 report phases? Here is how the reference report maps them (based on the color coding in the HTML):

- **Completed** (green): Done, Resolved

- **In Progress** (blue): Active, Code Review, Development, Ready to Merge

- **In QA** (amber): Ready for Test, Test

- **Not Started** (gray): Backlog, Ready to Size, Conditioning, Discovery

- **Other** (purple): Review, To Do

- [x] (A) Use the mapping shown above from the reference report exactly as-is

- [ ] (B) Use a different mapping (please describe below)

- [ ] (C) Make the mapping configurable (e.g., in config.properties or a separate mapping file)

- [ ] (D) Other (describe)

Notes:

## 2. Priority Field - Data Retrieval Change

The reference report displays Priority for each work ticket (P2, P3, P4, P5) and has a Priority chart. **Priority is NOT currently fetched** from Jira in the data retrieval step. Adding it requires a small change to `jira_client.py` to include `priority` in the fields list.

Do you approve adding `priority` to the Jira query fields?

- [x] (A) Yes, add priority to the fetched fields (this is a minor addition to the existing JQL query, no new API calls needed)
- [ ] (B) No, skip priority-related features in the Report tab (omit the Priority chart and Priority column)
- [ ] (C) Other (describe)

Notes:

## 3. Grouping in the "Issues by Epic/Parent" Section

The reference report groups work tickets by their **Work Epic** (the direct parent epic). Each collapsible section shows the Work Epic key, summary, item count, and phase summary. 

The existing app has the full hierarchy (Initiative -> Parent Epic -> Work Epic -> Work Tickets). How should the Report tab group issues?

- [x] (A) Group by Work Epic only (flat list of Work Epic sections, matching the reference report exactly)
- [ ] (B) Group by Work Epic but nest under Initiative headings (adds visual hierarchy context)
- [ ] (C) Group by Parent Epic (one level up from Work Epic)
- [ ] (D) Other (describe)

Notes:

## 4. Epics & Initiatives Reference Section

The reference report has a collapsible "Epics & Initiatives (container tickets -- 85 total)" section at the bottom listing all Epics and Initiatives that have the Target Version assigned. This data is partially available in the hierarchy but may not include ALL Epics/Initiatives with the Target Version (only those linked to work tickets).

How should we handle this section?

- [x] (A) Show only the Epics & Initiatives that are already in the hierarchy (no additional Jira API calls)
- [ ] (B) Make a separate Jira query to find ALL Epics & Initiatives with the Target Version (adds one additional API call but matches the reference report more closely)
- [ ] (C) Skip this section entirely in the Report tab
- [x] The report should be based on data we have retrieved as we retrieve it in the other tabs. The Epics list at the bottom of the report should be built off of that per existing instructions. Our report tab will differ from the HTML report in that we will have all layers present (initiative, parent epic, work epic, work ticket) in the expandable list

Notes:

## 5. Charts Implementation

The reference report uses Chart.js for 4 interactive charts (Phase doughnut, Status bar, Issue Type pie, Priority bar). The existing Visual tab uses Altair (a Python charting library already in the project). Streamlit also has native chart support.

Which approach for the charts?

- [x] (A) Use Altair (already a dependency, consistent with the Visual tab)
- [ ] (B) Use Streamlit's native charting (st.bar_chart, etc. - simpler but less customizable)
- [ ] (C) Use Plotly (more interactive, closer to Chart.js behavior, but adds a new dependency)
- [ ] (D) Embed Chart.js directly via st.components.v1.html (closest match to reference, but mixes HTML/JS into the Streamlit app)
- [ ] (E) Other (describe)

Notes:

## 6. Header Section - Dynamic Content

The reference report header includes:

- Report title (e.g., "Liquibase 5.2 Release Status")
- Date (current date)
- Total work item count (excludes Epics & Initiatives)
- A direct Jira JQL link to view all items
- A segmented progress bar with counts and legend

Should the Report tab header closely match this layout?

- [x] (A) Yes, replicate the header as closely as possible (dark background, progress bar, legend, JQL link)
- [ ] (B) Simplified header (just title, date, count -- skip the progress bar in the header since KPI cards show the same data)
- [ ] (C) Other (describe)

Notes:

## 7. Tab Placement

Where should the Report tab appear in the tab order?

- [ ] (A) First tab (before Overview) - since it provides a high-level summary
- [x] (B) Last tab (after Visual) - as a comprehensive report view
- [ ] (C) After Overview but before Progress
- [ ] (D) Other (describe)

Notes:

## 8. "No Epic / Parent" Bucket

The reference report has a "No Epic / Parent" section for work tickets that don't have a parent epic. The existing app handles these as "Unlinked Items." Should the Report tab:

- [ ] (A) Show a "No Epic / Parent" section matching the reference report
- [x] (B) Use the existing "Unlinked Items" naming convention from the other tabs
- [ ] (C) Other (describe)

Notes:
