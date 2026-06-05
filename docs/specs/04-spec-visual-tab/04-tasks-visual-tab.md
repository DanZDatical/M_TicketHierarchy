# 04-tasks-visual-tab

## Relevant Files

- `ui_components.py` - Add `_build_visual_data` helper and `render_visual_chart` function. Reuses existing `_classify_ticket_sp`, `_aggregate_sp`, `_jira_url`, and color constants.
- `app.py` - Add the fourth "Visual" tab to the `st.tabs` call and wire up `render_visual_chart`.

### Notes

- No new files need to be created; all changes are additions to existing files.
- Altair is a transitive dependency of Streamlit — no changes to `requirements.txt`.
- Use `python` (not `python3`) per system configuration.
- Follow existing patterns in `ui_components.py`: private `_build_*` helper returns data, public `render_*` function renders via `st.markdown` or `st.altair_chart`.

## Tasks

### [x] 1.0 Build hierarchy-to-DataFrame aggregation helper

Extract a reusable function that walks the hierarchy data and produces a flat list of records (one per Initiative, Parent Epic, and Work Epic) with Done, Total, percent-complete, Jira key, summary, hierarchy level, color, Jira URL, and a sort-order index that preserves the grouped layout (Initiative -> its Parent Epics -> their Work Epics). This is the data layer that feeds the Altair chart.

#### 1.0 Proof Artifact(s)

- Manual test: Call the new helper with the app's hierarchy data and print the resulting DataFrame in a Streamlit `st.dataframe` debug block; verify rows match the Done/Total values shown on the Progress tab for the same items

#### 1.0 Tasks

- [x] 1.1 Add `import pandas as pd` and `import altair as alt` to the imports section of `ui_components.py` (both are available as Streamlit transitive dependencies).
- [x] 1.2 Create a private function `_build_visual_data(hierarchy_data, jira_base_url)` in `ui_components.py` that walks the hierarchy top-to-bottom (Initiative -> Parent Epics -> Work Epics) and for each item:
  - Collects all descendant work ticket classifications using `_classify_ticket_sp` and aggregates them with `_aggregate_sp` (same logic as `_build_progress_rows`).
  - Computes `percent = (done / total * 100)` if total > 0, else 0.
  - Builds a record dict with keys: `key`, `label` (Jira key + truncated summary, max ~50 chars with ellipsis), `level` ("Initiative", "Parent Epic", "Work Epic"), `color` (using existing `COLOR_INITIATIVE`, `COLOR_PARENT_EPIC`, `COLOR_WORK_EPIC`), `done`, `total`, `percent`, `percent_label` (formatted as "72% (36/50)"), `url` (via `_jira_url`), `order` (integer, incrementing so the first Initiative is 0, its first Parent Epic is 1, etc.), and `group` (the Initiative key, used for gap spacing).
  - Appends each record to a list.
- [x] 1.3 At the end of `_build_visual_data`, return a `pd.DataFrame` from the list of record dicts. If the list is empty, return an empty DataFrame with the expected columns.
- [x] 1.4 Verify the helper output: temporarily add a `st.dataframe(df)` call in `app.py` to confirm rows, Done/Total values, and ordering match the Progress tab. Remove after verification.

### [x] 2.0 Render the Altair horizontal bar chart with grouped bars, colors, and labels

Build the `render_visual_chart` function in `ui_components.py` that takes the DataFrame from Task 1.0 and renders a horizontal bar chart via `st.altair_chart`. Bars are color-coded by hierarchy level (blue/purple/green), ordered top-to-bottom matching the hierarchy grouping, with a fixed 0-100% x-axis. Each bar has a bold black text label to the right showing "XX% (Done/Total)". Whitespace gaps separate Initiative groups. Zero-total items show at 0% with "0% (0/0)".

#### 2.0 Proof Artifact(s)

- Screenshot: Horizontal bar chart with correctly grouped and color-coded bars demonstrates hierarchy grouping and color scheme
- Screenshot: Bar labels showing "XX% (Done/Total)" in bold black text demonstrates label formatting
- Screenshot: 0% bar visible with "0% (0/0)" label demonstrates zero-handling

#### 2.0 Tasks

- [x] 2.1 Create a public function `render_visual_chart(hierarchy_data, jira_base_url)` in `ui_components.py`. It should call `_build_visual_data(hierarchy_data, jira_base_url)` to get the DataFrame, then handle the empty case with `st.info("No hierarchy data to display.")`.
- [x] 2.2 Build the Altair bar layer using `alt.Chart(df).mark_bar()` with:
  - `x` encoded as `percent:Q` with a scale domain of `[0, 100]` and axis title "% Complete".
  - `y` encoded as `label:N` with sort based on the `order` column (ascending order value = top of chart) and axis title removed.
  - `color` using a `alt.Scale(domain=[...], range=[...])` mapping the three level names to their hex colors, with legend title "Hierarchy Level".
  - `href` encoded as `url:N` to enable click-to-Jira.
- [x] 2.3 Build the Altair text label layer using `alt.Chart(df).mark_text()` with:
  - `text` encoded as `percent_label:N`.
  - `x` encoded as `percent:Q`.
  - `y` encoded as `label:N` with the same sort order.
  - `dx` offset of ~5 pixels to push text right of the bar endpoint.
  - Style: `align="left"`, `fontWeight="bold"`, `color="black"`.
- [x] 2.4 Combine the bar and text layers with `bar + text` and configure the chart:
  - Dynamic height: compute `max(300, len(df) * 28)` pixels to scale with the number of bars.
  - `use_container_width=True` when calling `st.altair_chart`.
- [x] 2.5 Implement Initiative group spacing by adding a computed `y_order` column to the DataFrame before charting. Insert a gap multiplier (e.g., add extra offset after each Initiative group) so that Altair's y-axis sort produces visible whitespace between groups. One approach: multiply `order` by a factor and add a larger increment at each new Initiative boundary.

### [x] 3.0 Wire up the Visual tab in app.py with click-to-Jira interactivity

Add the "Visual" tab as the fourth tab in `app.py`, call the rendering function, and ensure clicking a bar opens the corresponding Jira issue in a new browser tab. The chart should fill the container width and size dynamically based on the number of bars.

#### 3.0 Proof Artifact(s)

- Screenshot: Visual tab visible in the tab bar alongside Overview, Progress, and Sprints demonstrates tab integration
- Manual test: Clicking a bar opens the correct Jira issue URL in a new browser tab demonstrates interactivity
- Manual test: Switching between tabs does not trigger new Jira API calls demonstrates data reuse

#### 3.0 Tasks

- [x] 3.1 In `app.py`, add `render_visual_chart` to the import from `ui_components`.
- [x] 3.2 Change the `st.tabs` call from `["Overview", "Progress", "Sprints"]` to `["Overview", "Progress", "Sprints", "Visual"]` and unpack into four variables: `tab_overview, tab_progress, tab_sprints, tab_visual`.
- [x] 3.3 Add a `with tab_visual:` block that calls `render_visual_chart(hierarchy_data, jira_base_url)`.
- [x] 3.4 Run the app with `streamlit run app.py`, select a project and Target Version, switch between all four tabs, and verify:
  - The Visual tab renders without errors.
  - Bar percentages match the Done/Total values on the Progress tab.
  - Clicking a bar opens the correct Jira issue in a new browser tab.
  - No new Jira API calls are triggered when switching tabs.
