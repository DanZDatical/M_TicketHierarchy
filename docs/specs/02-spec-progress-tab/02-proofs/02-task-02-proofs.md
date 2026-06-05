# 02-task-02-proofs — Build Progress Tab Table Layout with Hierarchy Rows

## Code Changes

### ui_components.py — New Functions and Constants

- `PROGRESS_COLUMNS` — List of 8 column names: Product, Sizing, Active, Development, QA, Docs, Done, Total
- `_INDENT` — Dict mapping hierarchy level to pixel indentation (0, 20, 40, 60)
- `_LEVEL_STYLE` — Dict mapping hierarchy level to (color, bold, font_size) tuples
- `_progress_item_cell(info, base_url, level)` — Builds the HTML `<td>` for the Item column with:
  - Color coding per level (Blue/Purple/Teal/Gray matching Overview tab)
  - Bold text for Initiatives
  - Moderate indentation via `padding-left`
  - Clickable Jira links for real tickets, plain text for synthetic buckets
  - Key + summary format (e.g., "PROJ-1234 - Fix login bug")
- `_progress_data_cells(column_values=None)` — Builds 8 `<td>` cells for data columns; empty when no values provided (placeholder for Task 3.0)
- `_build_progress_rows(hierarchy_data, jira_base_url)` — Walks full hierarchy (Initiative → Parent Epic → Work Epic → Work Ticket) and returns list of `<tr>` strings
- `render_progress_table(hierarchy_data, jira_base_url)` — Updated from placeholder to full table rendering with:
  - Sticky header row with light background
  - `overflow-x: auto` wrapper for horizontal scrolling
  - Border-collapse table styling

### app.py
- Already wired from Task 1.0 — no changes needed

## Verification

### Table Structure
- 9 columns rendered: Item + 8 data columns (Product, Sizing, Active, Development, QA, Docs, Done, Total)
- Header row has light gray background and bold text

### Hierarchy Rendering
- Initiative rows: Blue bold text, flush left (0px indent)
- Parent Epic rows: Purple text, 20px indent
- Work Epic rows: Teal text, 40px indent
- Work Ticket rows: Gray text, 60px indent

### Clickable Links
- All real ticket keys rendered as `<a>` tags with `target="_blank"` — opens Jira in new tab
- Synthetic buckets (keys starting with `_`) render as plain text without links

### Horizontal Scrolling
- Table wrapped in `<div style="overflow-x: auto">` — scrolls horizontally when content exceeds viewport

### Data Columns
- All 8 data columns present but empty (placeholder `<td>` cells) — will be populated in Task 3.0

## Screenshots
- To be captured by user during manual testing
