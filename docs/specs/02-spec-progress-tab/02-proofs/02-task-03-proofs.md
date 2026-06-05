# 02-task-03-proofs — Story Point Distribution and Aggregation Logic

## Code Changes

### ui_components.py — New Constants and Functions

#### Status-to-Column Mapping
```python
_STATUS_MAP_RAW = {
    'Product': ['backlog', 'discovery'],
    'Sizing': ['ready to size'],
    'Active': ['active'],
    'Development': ['development', 'code review'],
    'QA': ['ready for test', 'test', 'ready to merge'],
    'Done': ['done', 'resolved'],
}
```
- Built into `_STATUS_TO_COLUMN` dict at module load for O(1) case-insensitive lookup
- `_DONE_STATUSES = {'done', 'resolved'}` used for Docs column exclusion logic

#### `_classify_ticket_sp(ticket_info)`
- Takes a work ticket info dict, returns a dict with 7 column keys
- Places story points in the matching status column (0 for all others)
- **Docs column special logic**: If ticket key starts with "PD-" AND status is NOT Done/Resolved, SP goes to Docs column instead of the regular status column
- Handles `None` story points as 0

#### `_aggregate_sp(classified_list)`
- Sums a list of per-ticket classification dicts into one aggregate dict
- Adds a "Total" key that sums all 7 data columns

#### Updated `_build_progress_rows()`
- Uses placeholder-then-fill pattern: inserts `None` at the aggregate row index, fills in after computing child totals
- **Work Ticket rows**: SP shown in correct status column; Total column always blank
- **Work Epic rows**: Aggregated SP from child work tickets; Total shows row sum; light gray background
- **Parent Epic rows**: Aggregated SP from all descendant tickets (across all Work Epics); Total shows sum; medium gray background
- **Initiative rows**: Aggregated SP from all descendant tickets; Total shows sum; blue-tinted background
- Values of 0 display as blank (empty cell) for cleaner appearance

## Verification

### Status-to-Column Mapping (case-insensitive)
| Status | Column |
|--------|--------|
| Backlog, Discovery | Product |
| Ready to Size | Sizing |
| Active | Active |
| Development, Code Review | Development |
| Ready for Test, Test, Ready to Merge | QA |
| Done, Resolved | Done |
| PD-* ticket, NOT Done/Resolved | Docs |

### Docs Column Compound Logic
- A ticket with key "PD-1234" in status "Active" → SP goes to **Docs** (not Active)
- A ticket with key "PD-1234" in status "Done" → SP goes to **Done** (not Docs)
- A ticket with key "PROJ-1234" in status "Active" → SP goes to **Active** (Docs logic doesn't apply)

### Aggregation Direction
- Work Epic Total = sum of (Product + Sizing + Active + Development + QA + Docs + Done) for all child work tickets
- Parent Epic Total = sum across all child Work Epics
- Initiative Total = sum across all child Parent Epics

### Total Column Behavior
- Work Ticket rows: Total is always blank
- Work Epic/Parent Epic/Initiative rows: Total displays the sum of all 7 data columns

## Screenshots
- To be captured by user during manual testing
