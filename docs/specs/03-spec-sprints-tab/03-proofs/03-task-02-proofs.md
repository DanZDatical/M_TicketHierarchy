# 03 Task 2.0 Proofs - Build Sprints Tab Table Renderer

## Code Review: Color Constants

```python
# Sprints tab colors
COLOR_PARENT_EPIC_SPRINT = '#E65100'  # Orange (Parent Epic on Sprints tab)
COLOR_SPRINT_MATCH = '#4CAF50'        # Green (matching sprint cell)
COLOR_SPRINT_NO_MATCH = '#f0f0f0'     # Light gray (non-matching sprint cell)
```

## Code Review: _collect_sprint_names

Walks hierarchy, collects unique sprint names in discovery order, appends "Unassigned" at end if any ticket has no sprints:

```python
def _collect_sprint_names(hierarchy_data):
    seen = set()
    ordered = []
    has_unassigned = False
    for init_key, init_node in hierarchy_data.items():
        for pe_key, pe_node in init_node.get('parent_epics', {}).items():
            for we_key, we_node in pe_node.get('work_epics', {}).items():
                for ticket in we_node.get('work_tickets', []):
                    sprints = ticket.get('info', {}).get('sprints', [])
                    if not sprints:
                        has_unassigned = True
                    for name in sprints:
                        if name not in seen:
                            seen.add(name)
                            ordered.append(name)
    if has_unassigned:
        ordered.append('Unassigned')
    return ordered
```

## Code Review: _sprint_item_cell

Hierarchy level styles with correct colors:
- Initiative: bold blue `#1E88E5`, 0px indent
- Parent Epic: orange `#E65100`, 20px indent
- Work Epic: purple `#8E24AA`, 40px indent
- Work Ticket: gray `#757575`, 60px indent, includes status badge

All non-synthetic keys rendered as clickable `<a>` hyperlinks to Jira.

## Code Review: _sprint_data_cells

- `ticket_sprints=None` (hierarchy rows): all cells light gray
- `ticket_sprints` is a non-empty list: green for matching columns, gray otherwise
- `ticket_sprints` is an empty list: green only for "Unassigned" column
- All cells contain `&nbsp;` (no text content)

## Code Review: render_sprints_table

Public function follows same pattern as `render_progress_table`:
1. Calls `_collect_sprint_names` for column discovery
2. Builds header row with "Item" + sprint column names
3. Calls `_build_sprint_rows` for body rows
4. Assembles HTML table with `overflow-x: auto` wrapper
5. Renders via `st.markdown(..., unsafe_allow_html=True)`
6. Shows info message if hierarchy data is empty or no sprint values found

## Verification

- Function signature matches spec: `render_sprints_table(hierarchy_data, jira_base_url)`
- All hierarchy levels have correct colors per spec
- Clickable Jira hyperlinks at every level for non-synthetic keys
- "Unassigned" column appears at end only when needed
- Green/gray cell logic correctly handles all sprint assignment scenarios
