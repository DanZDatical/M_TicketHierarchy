"""
Reusable Streamlit UI components.
Renders the color-coded expandable tree, ticket detail rows, and warning highlights.
"""

import csv
import datetime
import io
import re
from collections import OrderedDict
from urllib.parse import quote

import json

import altair as alt
import pandas as pd
import streamlit as st

from jira_client import (
    SPRINT_MIN_CREATED_DATE,
    get_sprints_for_velocity,
    get_closed_tickets_in_sprint_range,
    get_fix_version_additions,
)
from velocity_calculator import calculate_velocity
from velocity_cache import (
    DEFAULT_VELOCITY_CACHE_PATH,
    get_velocity_entry,
    load_velocity_cache,
    save_velocity_cache,
    set_velocity_entry,
)
from projection_sprints import (
    get_curated_entry,
    load_projection_sprints,
)

# Color constants for hierarchy levels
COLOR_INITIATIVE = '#1E88E5'    # Blue
COLOR_PARENT_EPIC = '#8E24AA'   # Purple
COLOR_WORK_EPIC = '#00897B'     # Teal
COLOR_WORK_TICKET = '#757575'   # Gray
COLOR_WARNING = '#FF6B6B'       # Red/orange for missing Fix Version

# Sprints tab colors
COLOR_PARENT_EPIC_SPRINT = '#E65100'  # Orange (Parent Epic on Sprints tab)
COLOR_SPRINT_DONE = '#4CAF50'         # Green (Done/Resolved ticket sprint cell)
COLOR_SPRINT_ACTIVE = '#FFD54F'       # Yellow (in-progress ticket sprint cell)
COLOR_SPRINT_NO_MATCH = '#f0f0f0'     # Light gray (non-matching sprint cell)
COLOR_SPRINT_HEADER_ACTIVE = '#BBDEFB' # Light blue (active sprint column header)

# Report tab colors (phase-based)
COLOR_REPORT_COMPLETED = '#22c55e'     # Green
COLOR_REPORT_IN_PROGRESS = '#3b82f6'   # Blue
COLOR_REPORT_IN_QA = '#f59e0b'         # Amber
COLOR_REPORT_NOT_STARTED = '#9ca3af'   # Gray
COLOR_REPORT_OTHER = '#8b5cf6'         # Purple
COLOR_REPORT_HEADER_BG = '#1e293b'     # Dark slate
COLOR_REPORT_HEADER_BG2 = '#334155'    # Medium slate (gradient)

# Status-to-phase mapping for Report tab
PHASE_COLORS = OrderedDict([
    ('Completed', COLOR_REPORT_COMPLETED),
    ('In Progress', COLOR_REPORT_IN_PROGRESS),
    ('In QA', COLOR_REPORT_IN_QA),
    ('Not Started', COLOR_REPORT_NOT_STARTED),
    ('Other', COLOR_REPORT_OTHER),
])

_PHASE_MAP = {}
_PHASE_MAP_RAW = {
    'Completed': ['done', 'resolved'],
    'In Progress': ['active', 'code review', 'development', 'ready to merge'],
    'In QA': ['ready for test', 'test'],
    'Not Started': ['backlog', 'ready to size', 'conditioning', 'discovery'],
}
for _phase, _statuses in _PHASE_MAP_RAW.items():
    for _s in _statuses:
        _PHASE_MAP[_s] = _phase


def _classify_phase(status):
    """Return the phase name for a given Jira status string."""
    return _PHASE_MAP.get((status or '').lower().strip(), 'Other')


def _jira_url(key, base_url):
    """Return the full Jira URL for a ticket key."""
    return f"{base_url.rstrip('/')}/browse/{key}"


def jira_link(key, base_url):
    """Return a Markdown hyperlink to a Jira ticket."""
    return f"[{key}]({_jira_url(key, base_url)})"


def _jira_html_link(key, base_url, color):
    """Return an HTML hyperlink styled with the given color."""
    url = _jira_url(key, base_url)
    return (
        f'<a href="{url}" target="_blank" '
        f'style="color: {color}; font-weight: 700; text-decoration: none;">'
        f'{key}</a>'
    )


def _status_badge(status):
    """Return a styled status badge."""
    status_colors = {
        'Done': '#4CAF50',
        'Resolved': '#4CAF50',
        'In Progress': '#FF9800',
        'To Do': '#9E9E9E',
        'Open': '#2196F3',
    }
    color = status_colors.get(status, '#9E9E9E')
    return f'<span style="background-color: {color}; color: white; padding: 1px 6px; border-radius: 3px; font-size: 0.85em;">{status}</span>'


def _sum_story_points(we_node):
    """Sum story points across all Work Tickets in a Work Epic node."""
    total = 0
    has_any = False
    for ticket in we_node.get('work_tickets', []):
        sp = ticket.get('info', {}).get('story_points')
        if sp is not None:
            total += sp
            has_any = True
    return total if has_any else None


def _render_linked_expander(info, base_url, color, version_missing, content_fn,
                            label_suffix=""):
    """Render a row with a clickable Jira link on the left and an expander on the right.

    Args:
        info: Issue info dict with key, summary, status
        base_url: Jira base URL
        color: Color for this hierarchy level
        version_missing: Whether Fix Version is missing
        content_fn: Callable that renders the expander's inner content
        label_suffix: Optional text appended to the expander label
    """
    key = info['key']
    is_synthetic = key.startswith('_')
    warning_prefix = "⚠️ " if version_missing else ""

    if is_synthetic:
        # Synthetic buckets — no link, just an expander
        label = f"{warning_prefix}{info['summary']}{label_suffix}"
        with st.expander(label, expanded=False):
            if version_missing:
                _render_warning_banner()
            content_fn()
        return

    # Real Jira item — link column + expander column
    link_col, expander_col = st.columns([0.12, 0.88], vertical_alignment="top")

    with link_col:
        link_html = _jira_html_link(key, base_url, color)
        status_html = _status_badge(info['status'])
        st.markdown(
            f'{link_html} {status_html}',
            unsafe_allow_html=True
        )

    with expander_col:
        label = f"{warning_prefix}{info['summary']} [{info['status']}]{label_suffix}"
        with st.expander(label, expanded=False):
            if version_missing:
                _render_warning_banner()
            content_fn()


def _render_warning_banner():
    """Render the missing Fix Version warning banner."""
    st.markdown(
        f'<div style="background-color: {COLOR_WARNING}20; padding: 4px 8px; '
        f'border-left: 3px solid {COLOR_WARNING}; margin-bottom: 8px;">'
        f'Missing Fix Version</div>',
        unsafe_allow_html=True
    )


def _render_ticket_row(info, base_url):
    """Render a single work ticket as a styled row."""
    link = jira_link(info['key'], base_url)
    status = _status_badge(info['status'])
    assignee = info.get('assignee') or 'Unassigned'
    sp = info.get('story_points')
    sp_text = f" | <b>SP: {sp}</b>" if sp is not None else ""

    st.markdown(
        f"&nbsp;&nbsp;&nbsp;&nbsp;"
        f'<span style="color: {COLOR_WORK_TICKET};">'
        f"{link} - {info['summary']} {status} | {assignee}{sp_text}"
        f"</span>",
        unsafe_allow_html=True
    )


def render_hierarchy(hierarchy_data, jira_base_url):
    """Render the full hierarchy as a color-coded expandable tree.

    Each Initiative, Parent Epic, and Work Epic row has a clickable Jira link
    on the left and an expandable section on the right.
    """
    if not hierarchy_data:
        st.info("No hierarchy data to display.")
        return

    for init_key, init_node in hierarchy_data.items():
        init_info = init_node['info']
        init_version_missing = init_info.get('version_missing', False)

        def _render_initiative_content(node=init_node, base_url=jira_base_url):
            parent_epics = node.get('parent_epics', {})
            if not parent_epics:
                st.caption("No Parent Epics found")
                return

            for pe_key, pe_node in parent_epics.items():
                pe_info = pe_node['info']
                pe_version_missing = pe_info.get('version_missing', False)

                def _render_pe_content(pe_n=pe_node, bu=base_url):
                    work_epics = pe_n.get('work_epics', {})
                    if not work_epics:
                        st.caption("No Work Epics found")
                        return

                    for we_key, we_node in work_epics.items():
                        we_info = we_node['info']
                        we_version_missing = we_info.get('version_missing', False)

                        sp_total = _sum_story_points(we_node)
                        sp_suffix = f" | SP: {sp_total}" if sp_total is not None else ""

                        def _render_we_content(we_n=we_node, b=bu):
                            tickets = we_n.get('work_tickets', [])
                            if not tickets:
                                st.caption("No Work Tickets found")
                                return
                            for ticket in tickets:
                                _render_ticket_row(ticket['info'], b)

                        _render_linked_expander(
                            we_info, bu, COLOR_WORK_EPIC,
                            we_version_missing, _render_we_content,
                            label_suffix=sp_suffix
                        )

                _render_linked_expander(
                    pe_info, base_url, COLOR_PARENT_EPIC,
                    pe_version_missing, _render_pe_content
                )

        _render_linked_expander(
            init_info, jira_base_url, COLOR_INITIATIVE,
            init_version_missing, _render_initiative_content
        )


# --- Progress Tab constants and helpers ---

PROGRESS_COLUMNS = ['Product', 'Sizing', 'Active', 'Development', 'QA', 'Docs', 'Done', 'Total']

# Status-to-column mapping (case-insensitive lookup built at module load)
_STATUS_TO_COLUMN = {}
_STATUS_MAP_RAW = {
    'Product': ['backlog', 'discovery'],
    'Sizing': ['ready to size'],
    'Active': ['active'],
    'Development': ['development', 'code review'],
    'QA': ['ready for test', 'test', 'ready to merge'],
    'Done': ['done', 'resolved'],
}
for _col, _statuses in _STATUS_MAP_RAW.items():
    for _s in _statuses:
        _STATUS_TO_COLUMN[_s] = _col

_DONE_STATUSES = {'done', 'resolved'}


def _classify_ticket_sp(ticket_info):
    """Classify a work ticket's story points into the correct status column.

    Returns a dict with keys matching the 7 data columns (excluding Total),
    where the matching column has the ticket's SP and all others are 0.

    Special Docs column logic: if the ticket key starts with 'PD-' and
    its status is NOT Done/Resolved, the SP goes to Docs instead of
    the regular status column.
    """
    sp = ticket_info.get('story_points') or 0
    result = {col: 0 for col in PROGRESS_COLUMNS if col != 'Total'}

    status = (ticket_info.get('status') or '').lower().strip()
    key = ticket_info.get('key', '')

    # Docs column: PD- project tickets that are not Done/Resolved
    if key.upper().startswith('PD-') and status not in _DONE_STATUSES:
        result['Docs'] = sp
        return result

    # Regular status mapping
    col = _STATUS_TO_COLUMN.get(status)
    if col:
        result[col] = sp

    return result


def _aggregate_sp(classified_list):
    """Sum a list of per-ticket classification dicts into one aggregate dict.

    Returns a dict with all 7 data columns plus a 'Total' key.
    """
    agg = {col: 0 for col in PROGRESS_COLUMNS if col != 'Total'}
    for item in classified_list:
        for col, val in item.items():
            agg[col] = agg.get(col, 0) + val
    agg['Total'] = sum(agg.values())
    return agg

# Indentation per hierarchy level (pixels)
_INDENT = {
    'initiative': 0,
    'parent_epic': 20,
    'work_epic': 40,
    'work_ticket': 60,
}

# Style mapping per hierarchy level: (color, bold, font_size)
_LEVEL_STYLE = {
    'initiative':  (COLOR_INITIATIVE,  True,  '1.0em'),
    'parent_epic': (COLOR_PARENT_EPIC, False, '0.95em'),
    'work_epic':   (COLOR_WORK_EPIC,   False, '0.95em'),
    'work_ticket': (COLOR_WORK_TICKET, False, '0.9em'),
}


def _progress_item_cell(info, base_url, level):
    """Build the HTML for the Item column cell at a given hierarchy level."""
    key = info['key']
    is_synthetic = key.startswith('_')
    color, bold, font_size = _LEVEL_STYLE[level]
    indent = _INDENT[level]
    weight = 'font-weight: 700;' if bold else ''

    if is_synthetic:
        label = info['summary']
    else:
        link = (
            f'<a href="{_jira_url(key, base_url)}" target="_blank" '
            f'style="color: {color}; font-weight: 700; text-decoration: none;">'
            f'{key}</a>'
        )
        label = f'{link} - {info["summary"]}'

    return (
        f'<td style="padding: 4px 8px; padding-left: {indent + 8}px; '
        f'color: {color}; {weight} font-size: {font_size}; '
        f'white-space: nowrap;">{label}</td>'
    )


def _progress_data_cells(column_values=None):
    """Build 8 <td> cells for the data columns. Empty if no values provided."""
    cells = []
    for col in PROGRESS_COLUMNS:
        val = ''
        if column_values and column_values.get(col):
            val = column_values[col]
        cells.append(
            f'<td style="padding: 4px 8px; text-align: center; '
            f'font-size: 0.9em;">{val}</td>'
        )
    return ''.join(cells)


def _build_progress_rows(hierarchy_data, jira_base_url):
    """Walk the hierarchy and return (rows, grand_totals).

    Classifies each work ticket's story points into the correct column,
    then aggregates upward through Work Epic, Parent Epic, and Initiative.
    grand_totals sums the initiative-level aggregates across all columns
    plus a Remaining key.
    """
    rows = []
    init_aggs = []  # collect each initiative's aggregate for the grand total

    for init_key, init_node in hierarchy_data.items():
        init_info = init_node['info']
        init_classified = []  # collects all descendant ticket classifications

        # Placeholder for Initiative row — inserted after we know aggregates
        init_row_idx = len(rows)
        rows.append(None)

        for pe_key, pe_node in init_node.get('parent_epics', {}).items():
            pe_info = pe_node['info']
            pe_classified = []  # collects all descendant ticket classifications

            # Placeholder for Parent Epic row
            pe_row_idx = len(rows)
            rows.append(None)

            for we_key, we_node in pe_node.get('work_epics', {}).items():
                we_info = we_node['info']
                we_classified = []

                # Placeholder for Work Epic row
                we_row_idx = len(rows)
                rows.append(None)

                # Work Ticket rows
                for ticket in we_node.get('work_tickets', []):
                    t_info = ticket['info']
                    t_sp = _classify_ticket_sp(t_info)
                    we_classified.append(t_sp)

                    # Work ticket row: show SP in correct column, Total blank
                    ticket_vals = {k: (v if v else '') for k, v in t_sp.items()}
                    ticket_vals['Total'] = ''  # always blank for work tickets
                    item_cell = _progress_item_cell(t_info, jira_base_url, 'work_ticket')
                    data_cells = _progress_data_cells(ticket_vals)
                    remaining_cell = '<td style="padding: 4px 8px; text-align: center; font-size: 0.9em;"></td>'
                    rows.append(f'<tr>{item_cell}{data_cells}{remaining_cell}</tr>')

                # Fill Work Epic row with aggregated values
                we_agg = _aggregate_sp(we_classified)
                we_vals = {k: (v if v else '') for k, v in we_agg.items()}
                item_cell = _progress_item_cell(we_info, jira_base_url, 'work_epic')
                data_cells = _progress_data_cells(we_vals)
                we_remaining = we_agg['Total'] - we_agg['Done']
                remaining_cell = (
                    f'<td style="padding: 4px 8px; text-align: center; '
                    f'font-size: 0.9em;">{we_remaining if we_remaining else ""}</td>'
                )
                rows[we_row_idx] = f'<tr style="background-color: #f9f9f9;">{item_cell}{data_cells}{remaining_cell}</tr>'

                pe_classified.extend(we_classified)

            # Fill Parent Epic row with aggregated values
            pe_agg = _aggregate_sp(pe_classified)
            pe_vals = {k: (v if v else '') for k, v in pe_agg.items()}
            item_cell = _progress_item_cell(pe_info, jira_base_url, 'parent_epic')
            data_cells = _progress_data_cells(pe_vals)
            pe_remaining = pe_agg['Total'] - pe_agg['Done']
            remaining_cell = (
                f'<td style="padding: 4px 8px; text-align: center; '
                f'font-size: 0.9em;">{pe_remaining if pe_remaining else ""}</td>'
            )
            rows[pe_row_idx] = f'<tr style="background-color: #f0f2f6;">{item_cell}{data_cells}{remaining_cell}</tr>'

            init_classified.extend(pe_classified)

        # Fill Initiative row with aggregated values
        init_agg = _aggregate_sp(init_classified)
        init_aggs.append(init_agg)
        init_vals = {k: (v if v else '') for k, v in init_agg.items()}
        item_cell = _progress_item_cell(init_info, jira_base_url, 'initiative')
        data_cells = _progress_data_cells(init_vals)
        init_remaining = init_agg['Total'] - init_agg['Done']
        remaining_cell = (
            f'<td style="padding: 4px 8px; text-align: center; '
            f'font-size: 0.9em;">{init_remaining if init_remaining else ""}</td>'
        )
        rows[init_row_idx] = f'<tr style="background-color: #e8eaf6;">{item_cell}{data_cells}{remaining_cell}</tr>'

    # Sum initiative-level aggregates for grand total
    grand = {col: 0 for col in PROGRESS_COLUMNS}
    for agg in init_aggs:
        for col in PROGRESS_COLUMNS:
            grand[col] += agg.get(col, 0)
    grand['Remaining'] = grand['Total'] - grand['Done']
    return rows, grand


def render_progress_table(hierarchy_data, jira_base_url):
    """Render the Progress tab with a tabular story-point breakdown.

    Displays the hierarchy as a flat HTML table with story points
    distributed across status-based columns.
    """
    if not hierarchy_data:
        st.info("No hierarchy data to display.")
        return

    # Build header
    header_cells = (
        '<th style="padding: 6px 8px; text-align: left; '
        'background-color: #f0f2f6; font-weight: 700; '
        'position: sticky; top: 0; white-space: nowrap;">Item</th>'
    )
    for col in PROGRESS_COLUMNS + ['Remaining']:
        header_cells += (
            f'<th style="padding: 6px 8px; text-align: center; '
            f'background-color: #f0f2f6; font-weight: 700; '
            f'white-space: nowrap;">{col}</th>'
        )
    header_row = f'<tr>{header_cells}</tr>'

    # Build body rows
    body_rows, grand_totals = _build_progress_rows(hierarchy_data, jira_base_url)

    # Build TOTAL footer row (same style as header)
    total_cells = (
        '<th style="padding: 6px 8px; text-align: left; '
        'background-color: #f0f2f6; font-weight: 700; '
        'white-space: nowrap;">TOTAL</th>'
    )
    for col in PROGRESS_COLUMNS + ['Remaining']:
        val = grand_totals.get(col, 0)
        total_cells += (
            f'<th style="padding: 6px 8px; text-align: center; '
            f'background-color: #f0f2f6; font-weight: 700; '
            f'white-space: nowrap;">{val if val else ""}</th>'
        )
    total_row = f'<tr>{total_cells}</tr>'

    # Assemble table
    table_html = (
        '<div style="overflow-x: auto;">'
        '<table style="border-collapse: collapse; width: 100%; '
        'border: 1px solid #e0e0e0;">'
        f'<thead>{header_row}</thead>'
        f'<tbody>{"".join(body_rows)}</tbody>'
        f'<tfoot>{total_row}</tfoot>'
        '</table>'
        '</div>'
    )

    st.markdown(table_html, unsafe_allow_html=True)


# --- Sprints Tab constants and helpers ---

# Row background color per hierarchy level (must match <tr> backgrounds)
_SPRINT_ROW_BG = {
    'initiative':  '#e8eaf6',
    'parent_epic': '#f0f2f6',
    'work_epic':   '#f9f9f9',
    'work_ticket': '#ffffff',
}

# Indentation per hierarchy level for Sprints tab (pixels)
_SPRINT_INDENT = {
    'initiative': 0,
    'parent_epic': 20,
    'work_epic': 40,
    'work_ticket': 60,
}

# Style mapping per hierarchy level for Sprints tab: (color, bold, font_size)
_SPRINT_LEVEL_STYLE = {
    'initiative':  (COLOR_INITIATIVE,        True,  '1.0em'),
    'parent_epic': (COLOR_PARENT_EPIC_SPRINT, False, '0.95em'),
    'work_epic':   (COLOR_PARENT_EPIC,       False, '0.95em'),   # Purple
    'work_ticket': (COLOR_WORK_TICKET,       False, '0.9em'),
}


def _sprint_sort_key(name):
    """Extract the numeric portion of a sprint name for sorting.

    Scans right-to-left for the last numeric token so that names like
    "INT Sprint 47" sort by 47 regardless of text prefix.
    Falls back to a very large number so non-numeric names sort last.
    """
    numbers = re.findall(r'\d+', name)
    if numbers:
        return int(numbers[-1])
    return float('inf')


def _collect_sprint_names(hierarchy_data):
    """Walk the hierarchy and collect all unique Sprint names from work tickets.

    Returns a list of unique sprint names sorted numerically by the number
    found in the sprint name (lowest to highest, left to right).
    If any work ticket has no sprints, "Unassigned" is appended as the last entry.
    """
    seen = set()
    has_unassigned = False

    for init_key, init_node in hierarchy_data.items():
        for pe_key, pe_node in init_node.get('parent_epics', {}).items():
            for we_key, we_node in pe_node.get('work_epics', {}).items():
                for ticket in we_node.get('work_tickets', []):
                    sprints = ticket.get('info', {}).get('sprints', [])
                    if not sprints:
                        has_unassigned = True
                    for name in sprints:
                        seen.add(name)

    ordered = sorted(seen, key=_sprint_sort_key)

    if has_unassigned:
        ordered.append('Unassigned')

    return ordered


def _sprint_item_cell(info, base_url, level):
    """Build the HTML <td> for the leftmost Item column on the Sprints tab."""
    key = info['key']
    is_synthetic = key.startswith('_')
    color, bold, font_size = _SPRINT_LEVEL_STYLE[level]
    indent = _SPRINT_INDENT[level]
    weight = 'font-weight: 700;' if bold else ''
    bg = _SPRINT_ROW_BG.get(level, '#ffffff')

    if is_synthetic:
        label = info['summary']
    else:
        link = (
            f'<a href="{_jira_url(key, base_url)}" target="_blank" '
            f'style="color: {color}; font-weight: 700; text-decoration: none;">'
            f'{key}</a>'
        )
        if level == 'work_ticket':
            status_html = _status_badge(info['status'])
            label = f'{link} - {info["summary"]} {status_html}'
        else:
            label = f'{link} - {info["summary"]}'

    return (
        f'<td style="padding: 4px 8px; padding-left: {indent + 8}px; '
        f'color: {color}; {weight} font-size: {font_size}; '
        f'white-space: nowrap; position: sticky; left: 0; z-index: 1; '
        f'background-color: {bg}; border-right: 2px solid #d0d0d0;">{label}</td>'
    )


def _sprint_data_cells(sprint_columns, ticket_sprints=None,
                       ticket_status=None, story_points=None):
    """Build <td> cells for the sprint columns.

    Args:
        sprint_columns: Ordered list of sprint column names.
        ticket_sprints: List of sprint names for this ticket, or None for
                        hierarchy rows (Initiative/Parent Epic/Work Epic).
                        An empty list means the ticket is "Unassigned".
        ticket_status: Status string for the work ticket. Used to determine
                       cell color: green for Done/Resolved, yellow otherwise.
        story_points: Story point value for the ticket, displayed in the
                      right-most colored sprint cell.
    """
    # Determine match color based on ticket status
    is_done = (ticket_status or '').lower().strip() in _DONE_STATUSES
    match_color = COLOR_SPRINT_DONE if is_done else COLOR_SPRINT_ACTIVE
    text_color = '#ffffff' if is_done else '#000000'

    # Find the right-most matching column index so we can place story points there
    last_match_idx = -1
    if ticket_sprints is not None and story_points:
        for idx, col in enumerate(sprint_columns):
            if ticket_sprints:
                if col in ticket_sprints:
                    last_match_idx = idx
            else:
                if col == 'Unassigned':
                    last_match_idx = idx

    cells = []
    for idx, col in enumerate(sprint_columns):
        if ticket_sprints is None:
            # Hierarchy row — no cell background so the row background shows through
            cells.append(f'<td style="padding: 4px 8px;">&nbsp;</td>')
        else:
            if ticket_sprints:
                bg = match_color if col in ticket_sprints else COLOR_SPRINT_NO_MATCH
            else:
                bg = match_color if col == 'Unassigned' else COLOR_SPRINT_NO_MATCH

            if idx == last_match_idx:
                sp_display = int(story_points) if story_points == int(story_points) else story_points
                content = (
                    f'<span style="color: {text_color}; font-weight: 700; '
                    f'font-size: 0.85em;">{sp_display}</span>'
                )
            else:
                content = '&nbsp;'

            cells.append(
                f'<td style="padding: 4px 8px; text-align: center; '
                f'background-color: {bg};">{content}</td>'
            )
    return ''.join(cells)


def _build_sprint_rows(hierarchy_data, jira_base_url, sprint_columns):
    """Walk the hierarchy and return a list of HTML <tr> strings for the Sprints tab."""
    rows = []

    for init_key, init_node in hierarchy_data.items():
        init_info = init_node['info']
        item_cell = _sprint_item_cell(init_info, jira_base_url, 'initiative')
        data_cells = _sprint_data_cells(sprint_columns, ticket_sprints=None)
        rows.append(f'<tr style="background-color: #e8eaf6;">{item_cell}{data_cells}</tr>')

        for pe_key, pe_node in init_node.get('parent_epics', {}).items():
            pe_info = pe_node['info']
            item_cell = _sprint_item_cell(pe_info, jira_base_url, 'parent_epic')
            data_cells = _sprint_data_cells(sprint_columns, ticket_sprints=None)
            rows.append(f'<tr style="background-color: #f0f2f6;">{item_cell}{data_cells}</tr>')

            for we_key, we_node in pe_node.get('work_epics', {}).items():
                we_info = we_node['info']
                item_cell = _sprint_item_cell(we_info, jira_base_url, 'work_epic')
                data_cells = _sprint_data_cells(sprint_columns, ticket_sprints=None)
                rows.append(f'<tr style="background-color: #f9f9f9;">{item_cell}{data_cells}</tr>')

                sorted_tickets = sorted(
                    we_node.get('work_tickets', []),
                    key=lambda t: min(
                        (_sprint_sort_key(s) for s in t['info'].get('sprints', [])),
                        default=float('inf'),
                    ),
                )
                for ticket in sorted_tickets:
                    t_info = ticket['info']
                    item_cell = _sprint_item_cell(t_info, jira_base_url, 'work_ticket')
                    data_cells = _sprint_data_cells(
                        sprint_columns,
                        ticket_sprints=t_info.get('sprints', []),
                        ticket_status=t_info.get('status'),
                        story_points=t_info.get('story_points'),
                    )
                    rows.append(f'<tr>{item_cell}{data_cells}</tr>')

    return rows


def render_sprints_table(hierarchy_data, jira_base_url, active_sprints=None):
    """Render the Sprints tab with a tabular sprint-membership display.

    Displays the hierarchy as a flat HTML table with dynamically generated
    sprint columns. Work ticket rows show green cells for matching sprints
    and light gray for non-matching. Active sprint column headers are
    highlighted in light blue.
    """
    if active_sprints is None:
        active_sprints = set()

    if not hierarchy_data:
        st.info("No hierarchy data to display.")
        return

    # Discover sprint columns
    sprint_columns = _collect_sprint_names(hierarchy_data)

    if not sprint_columns:
        st.info("No Sprint values found in work tickets.")
        return

    # Build header
    header_cells = (
        '<th style="padding: 6px 8px; text-align: left; '
        'background-color: #f0f2f6; font-weight: 700; '
        'position: sticky; left: 0; top: 0; z-index: 2; '
        'white-space: nowrap; border-right: 2px solid #d0d0d0;">Item</th>'
    )
    for col in sprint_columns:
        bg = COLOR_SPRINT_HEADER_ACTIVE if col in active_sprints else '#f0f2f6'
        header_cells += (
            f'<th style="padding: 6px 8px; text-align: center; '
            f'background-color: {bg}; font-weight: 700; '
            f'white-space: nowrap;">{col}</th>'
        )
    header_row = f'<tr>{header_cells}</tr>'

    # Build body rows
    body_rows = _build_sprint_rows(hierarchy_data, jira_base_url, sprint_columns)

    # Assemble table
    table_html = (
        '<div style="overflow-x: auto;">'
        '<table style="border-collapse: collapse; '
        'border: 1px solid #e0e0e0;">'
        f'<thead>{header_row}</thead>'
        f'<tbody>{"".join(body_rows)}</tbody>'
        '</table>'
        '</div>'
    )

    st.markdown(table_html, unsafe_allow_html=True)


# --- Visual Tab helpers ---

_VISUAL_LABEL_MAX = 50  # max characters for Y-axis label (key + summary)


def _truncate_label(key, summary, max_len=_VISUAL_LABEL_MAX):
    """Build a Y-axis label like 'INT-100 — Platform Migrat…' truncated to max_len."""
    prefix = f"{key} — "
    remaining = max_len - len(prefix)
    if remaining <= 0:
        return key
    if len(summary) > remaining:
        return f"{prefix}{summary[:remaining - 1]}…"
    return f"{prefix}{summary}"


def _build_visual_data(hierarchy_data, jira_base_url):
    """Walk the hierarchy and return a DataFrame with one row per Initiative,
    Parent Epic, and Work Epic.

    Each row contains: key, label, level, color, done, total, percent,
    percent_label, url, order, group.
    """
    records = []
    order = 0

    for init_key, init_node in hierarchy_data.items():
        init_info = init_node['info']
        init_classified = []

        # Collect all descendant ticket classifications for this Initiative
        for pe_key, pe_node in init_node.get('parent_epics', {}).items():
            for we_key, we_node in pe_node.get('work_epics', {}).items():
                for ticket in we_node.get('work_tickets', []):
                    init_classified.append(_classify_ticket_sp(ticket['info']))

        init_agg = _aggregate_sp(init_classified)
        init_done = init_agg['Done']
        init_total = init_agg['Total']
        init_pct = round(init_done / init_total * 100, 1) if init_total > 0 else 0

        records.append({
            'key': init_info['key'],
            'label': _truncate_label(init_info['key'], init_info['summary']) + f'\u200b{order}',
            'level': 'Initiative',
            'color': COLOR_INITIATIVE,
            'done': init_done,
            'total': init_total,
            'percent': init_pct,
            'percent_label': f"{init_pct:.0f}% ({int(init_done)}/{int(init_total)})",
            'url': _jira_url(init_info['key'], jira_base_url),
            'order': order,
            'group': init_info['key'],
        })
        order += 1

        for pe_key, pe_node in init_node.get('parent_epics', {}).items():
            pe_info = pe_node['info']
            pe_classified = []

            for we_key, we_node in pe_node.get('work_epics', {}).items():
                for ticket in we_node.get('work_tickets', []):
                    pe_classified.append(_classify_ticket_sp(ticket['info']))

            pe_agg = _aggregate_sp(pe_classified)
            pe_done = pe_agg['Done']
            pe_total = pe_agg['Total']
            pe_pct = round(pe_done / pe_total * 100, 1) if pe_total > 0 else 0

            records.append({
                'key': pe_info['key'],
                'label': _truncate_label(pe_info['key'], pe_info['summary']) + f'\u200b{order}',
                'level': 'Parent Epic',
                'color': COLOR_PARENT_EPIC,
                'done': pe_done,
                'total': pe_total,
                'percent': pe_pct,
                'percent_label': f"{pe_pct:.0f}% ({int(pe_done)}/{int(pe_total)})",
                'url': _jira_url(pe_info['key'], jira_base_url),
                'order': order,
                'group': init_info['key'],
            })
            order += 1

            for we_key, we_node in pe_node.get('work_epics', {}).items():
                we_info = we_node['info']
                we_classified = []

                for ticket in we_node.get('work_tickets', []):
                    we_classified.append(_classify_ticket_sp(ticket['info']))

                we_agg = _aggregate_sp(we_classified)
                we_done = we_agg['Done']
                we_total = we_agg['Total']
                we_pct = round(we_done / we_total * 100, 1) if we_total > 0 else 0

                records.append({
                    'key': we_info['key'],
                    'label': _truncate_label(we_info['key'], we_info['summary']) + f'\u200b{order}',
                    'level': 'Work Epic',
                    'color': COLOR_WORK_EPIC,
                    'done': we_done,
                    'total': we_total,
                    'percent': we_pct,
                    'percent_label': f"{we_pct:.0f}% ({int(we_done)}/{int(we_total)})",
                    'url': _jira_url(we_info['key'], jira_base_url),
                    'order': order,
                    'group': init_info['key'],
                })
                order += 1

    if not records:
        return pd.DataFrame(columns=[
            'key', 'label', 'level', 'color', 'done', 'total',
            'percent', 'percent_label', 'url', 'order', 'group',
        ])

    return pd.DataFrame(records)


def render_visual_chart(hierarchy_data, jira_base_url):
    """Render the Visual tab with a horizontal clustered bar chart showing
    percent-complete for each Initiative, Parent Epic, and Work Epic.

    Bars are color-coded by hierarchy level, grouped by Initiative with
    whitespace gaps between groups, and clickable to open Jira issues.
    """
    if not hierarchy_data:
        st.info("No hierarchy data to display.")
        return

    df = _build_visual_data(hierarchy_data, jira_base_url)

    if df.empty:
        st.info("No hierarchy data to display.")
        return

    # Build explicit label order list and add spacer rows for group gaps.
    # Altair nominal axes respect an explicit sort list, so we pass labels
    # in the exact top-to-bottom order we want.
    ordered_labels = df.sort_values('order')['label'].tolist()

    # Insert invisible spacer rows between Initiative groups to create
    # visual whitespace.  Each spacer has a unique blank-ish label that
    # Altair renders as an empty row.
    spaced_labels = []
    spacer_rows = []
    prev_group = None
    spacer_idx = 0
    for _, row in df.sort_values('order').iterrows():
        if prev_group is not None and row['group'] != prev_group:
            # Add a spacer label (Unicode thin space + index for uniqueness)
            spacer_label = f'\u2009{spacer_idx}'
            spacer_idx += 1
            spaced_labels.append(spacer_label)
            spacer_rows.append({
                'key': '',
                'label': spacer_label,
                'level': 'Initiative',
                'color': COLOR_INITIATIVE,
                'done': 0,
                'total': 0,
                'percent': 0,
                'percent_label': '',
                'url': '',
                'order': -1,
                'group': '',
            })
        spaced_labels.append(row['label'])
        prev_group = row['group']

    # Append spacer rows to the DataFrame
    if spacer_rows:
        df = pd.concat([df, pd.DataFrame(spacer_rows)], ignore_index=True)

    # Color scale mapping level names to their hex colors
    color_scale = alt.Scale(
        domain=['Initiative', 'Parent Epic', 'Work Epic'],
        range=[COLOR_INITIATIVE, COLOR_PARENT_EPIC, COLOR_WORK_EPIC],
    )

    # Filter to only real rows (non-spacer) for bars and text
    real_df = df[df['key'] != '']

    # Bar layer
    bars = alt.Chart(real_df).mark_bar().encode(
        x=alt.X('percent:Q',
                 scale=alt.Scale(domain=[0, 100]),
                 axis=alt.Axis(title='% Complete')),
        y=alt.Y('label:N',
                 sort=spaced_labels,
                 axis=alt.Axis(title=None)),
        color=alt.Color('level:N',
                        scale=color_scale,
                        legend=alt.Legend(title='Hierarchy Level')),
        href='url:N',
    )

    # Text label layer — bold black text just right of bar endpoint
    text = alt.Chart(real_df).mark_text(
        align='left',
        fontWeight='bold',
        dx=5,
        color='black',
    ).encode(
        x=alt.X('percent:Q'),
        y=alt.Y('label:N', sort=spaced_labels),
        text='percent_label:N',
    )

    # Invisible spacer marks so Altair reserves space for the gap rows
    spacer_df = df[df['key'] == '']
    spacers = alt.Chart(spacer_df).mark_point(opacity=0).encode(
        x=alt.value(0),
        y=alt.Y('label:N', sort=spaced_labels),
    ) if not spacer_df.empty else None

    layers = [bars, text]
    if spacers is not None:
        layers.append(spacers)

    chart = alt.layer(*layers).properties(
        height=max(300, len(spaced_labels) * 28),
    )

    st.altair_chart(chart, width='stretch')


# --- Report Tab helpers ---


def _phase_counts_for_tickets(ticket_infos):
    """Count work tickets by phase from a flat list of ticket info dicts.

    Returns (OrderedDict of {phase: count}, total_count).
    """
    counts = OrderedDict((phase, 0) for phase in PHASE_COLORS)
    for t in ticket_infos:
        phase = _classify_phase(t.get('status', ''))
        counts[phase] = counts.get(phase, 0) + 1
    total = sum(counts.values())
    return counts, total


def _count_phases(hierarchy_data):
    """Walk the full hierarchy and count every work ticket by phase.

    Returns (OrderedDict of {phase: count}, total_count).
    """
    all_tickets = []
    for init_node in hierarchy_data.values():
        for pe_node in init_node.get('parent_epics', {}).values():
            for we_node in pe_node.get('work_epics', {}).values():
                for ticket in we_node.get('work_tickets', []):
                    all_tickets.append(ticket['info'])
    return _phase_counts_for_tickets(all_tickets)


def _render_report_header(target_version, phase_counts, total_count,
                          jira_base_url, project_keys):
    """Render the dark gradient header with progress bar and legend."""
    # Build JQL link
    project_clause = ', '.join(f'"{k}"' for k in project_keys)
    jql = (
        f'fixVersion = "{target_version}" '
        f'AND project in ({project_clause}) '
        f'ORDER BY created DESC'
    )
    jql_url = f"{jira_base_url.rstrip('/')}/issues?jql={quote(jql)}"

    today = datetime.date.today().isoformat()

    # Progress bar segments
    segments_html = ''
    for phase, count in phase_counts.items():
        if count == 0:
            continue
        pct = count / total_count * 100 if total_count else 0
        color = PHASE_COLORS[phase]
        label = str(count) if pct > 4 else ''
        segments_html += (
            f'<div style="width:{pct:.1f}%;background:{color};height:100%;'
            f'display:flex;align-items:center;justify-content:center;'
            f'font-size:11px;font-weight:600;color:#fff;overflow:hidden;">'
            f'{label}</div>'
        )

    # Legend
    legend_html = ''
    for phase, count in phase_counts.items():
        color = PHASE_COLORS[phase]
        legend_html += (
            f'<div style="display:flex;align-items:center;gap:6px;'
            f'font-size:13px;color:#cbd5e1;">'
            f'<div style="width:12px;height:12px;border-radius:3px;'
            f'background:{color};"></div>{phase} ({count})</div>'
        )

    header_html = f'''
    <div style="background:linear-gradient(135deg,{COLOR_REPORT_HEADER_BG},{COLOR_REPORT_HEADER_BG2});
                color:#fff;padding:32px;border-radius:12px;margin-bottom:24px;">
        <h1 style="font-size:28px;margin-bottom:8px;">{target_version} Release Status</h1>
        <div style="display:flex;gap:24px;color:#94a3b8;font-size:14px;margin-bottom:16px;flex-wrap:wrap;">
            <span>Date: {today}</span>
            <span>Total Work Items: <strong style="color:#fff;">{total_count}</strong></span>
            <a href="{jql_url}" target="_blank"
               style="color:#60a5fa;text-decoration:none;">View in Jira</a>
        </div>
        <div style="background:#475569;border-radius:12px;height:28px;overflow:hidden;">
            <div style="display:flex;height:100%;border-radius:12px;">
                {segments_html}
            </div>
        </div>
        <div style="display:flex;gap:16px;margin:8px 0 0;flex-wrap:wrap;">
            {legend_html}
        </div>
    </div>
    '''
    st.markdown(header_html, unsafe_allow_html=True)


def _render_report_kpi_cards(phase_counts, total_count):
    """Render 5 KPI cards in a horizontal row."""
    # Card definitions: (label, count, color, show_pct)
    cards = [
        ('Total Work Items', total_count, '#1e293b', False),
        ('Completed', phase_counts.get('Completed', 0), COLOR_REPORT_COMPLETED, True),
        ('In Progress', phase_counts.get('In Progress', 0), COLOR_REPORT_IN_PROGRESS, True),
        ('In QA', phase_counts.get('In QA', 0), COLOR_REPORT_IN_QA, True),
        ('Not Started', phase_counts.get('Not Started', 0), COLOR_REPORT_NOT_STARTED, True),
    ]

    cols = st.columns(5)
    for col, (label, count, color, show_pct) in zip(cols, cards):
        pct_html = ''
        if show_pct and total_count > 0:
            pct = count / total_count * 100
            pct_html = f'<div style="font-size:14px;color:#94a3b8;">{pct:.1f}%</div>'

        card_html = f'''
        <div style="background:#fff;border-radius:10px;padding:20px;
                    box-shadow:0 1px 3px rgba(0,0,0,0.1);text-align:center;">
            <div style="font-size:32px;font-weight:700;color:{color};">{count}</div>
            <div style="font-size:13px;color:#64748b;margin-top:4px;">{label}</div>
            {pct_html}
        </div>
        '''
        with col:
            st.markdown(card_html, unsafe_allow_html=True)


def _collect_report_ticket_data(hierarchy_data):
    """Collect a flat list of ticket dicts for charting.

    Each dict has: status, phase, type, priority.
    """
    tickets = []
    for init_node in hierarchy_data.values():
        for pe_node in init_node.get('parent_epics', {}).values():
            for we_node in pe_node.get('work_epics', {}).values():
                for ticket in we_node.get('work_tickets', []):
                    info = ticket['info']
                    tickets.append({
                        'status': info.get('status', 'Unknown'),
                        'phase': _classify_phase(info.get('status', '')),
                        'type': info.get('type', 'Unknown'),
                        'priority': info.get('priority', 'Unset'),
                    })
    return tickets


def _render_phase_donut(ticket_data):
    """Render Phase Breakdown donut chart."""
    df = pd.DataFrame(ticket_data)
    phase_df = df.groupby('phase').size().reset_index(name='count')
    total = phase_df['count'].sum()

    phase_names = list(PHASE_COLORS.keys())
    phase_colors = list(PHASE_COLORS.values())

    arc = alt.Chart(phase_df).mark_arc(innerRadius=50).encode(
        theta=alt.Theta('count:Q'),
        color=alt.Color('phase:N',
                        scale=alt.Scale(domain=phase_names, range=phase_colors),
                        legend=alt.Legend(title='Phase')),
        tooltip=[alt.Tooltip('phase:N', title='Phase'),
                 alt.Tooltip('count:Q', title='Count')],
    )

    center_text = alt.Chart(pd.DataFrame({'text': [str(total)]})).mark_text(
        fontSize=28, fontWeight='bold', color='#1e293b'
    ).encode(text='text:N')

    chart = (arc + center_text).properties(height=280)
    st.altair_chart(chart, width='stretch')


def _render_status_bar(ticket_data):
    """Render Status Breakdown horizontal bar chart."""
    df = pd.DataFrame(ticket_data)
    status_df = df.groupby(['status', 'phase']).size().reset_index(name='count')
    status_df = status_df.sort_values('count', ascending=False)

    phase_names = list(PHASE_COLORS.keys())
    phase_colors = list(PHASE_COLORS.values())

    chart = alt.Chart(status_df).mark_bar(cornerRadius=4).encode(
        x=alt.X('count:Q', axis=alt.Axis(title='Count')),
        y=alt.Y('status:N', sort='-x', axis=alt.Axis(title=None)),
        color=alt.Color('phase:N',
                        scale=alt.Scale(domain=phase_names, range=phase_colors),
                        legend=None),
        tooltip=[alt.Tooltip('status:N', title='Status'),
                 alt.Tooltip('count:Q', title='Count'),
                 alt.Tooltip('phase:N', title='Phase')],
    ).properties(height=280)

    st.altair_chart(chart, width='stretch')


_TYPE_COLORS = {
    'Story': '#3b82f6',
    'Bug': '#ef4444',
    'Task': '#8b5cf6',
    'Improvement': '#10b981',
}


def _render_type_donut(ticket_data):
    """Render Issue Type donut chart."""
    df = pd.DataFrame(ticket_data)
    type_df = df.groupby('type').size().reset_index(name='count')
    type_df = type_df.sort_values('count', ascending=False)

    types = type_df['type'].tolist()
    colors = [_TYPE_COLORS.get(t, '#9ca3af') for t in types]

    chart = alt.Chart(type_df).mark_arc(innerRadius=50).encode(
        theta=alt.Theta('count:Q'),
        color=alt.Color('type:N',
                        scale=alt.Scale(domain=types, range=colors),
                        legend=alt.Legend(title='Type')),
        tooltip=[alt.Tooltip('type:N', title='Type'),
                 alt.Tooltip('count:Q', title='Count')],
    ).properties(height=280)

    st.altair_chart(chart, width='stretch')


_PRIORITY_COLORS = {
    'P1': '#dc2626',
    'P2': '#f97316',
    'P3': '#eab308',
    'P4': '#22c55e',
    'P5': '#6b7280',
}


def _render_priority_bar(ticket_data):
    """Render Priority horizontal bar chart."""
    df = pd.DataFrame(ticket_data)
    prio_df = df.groupby('priority').size().reset_index(name='count')

    # Sort by priority level
    prio_order = ['P1', 'P2', 'P3', 'P4', 'P5']
    known = [p for p in prio_order if p in prio_df['priority'].values]
    unknown = [p for p in prio_df['priority'].values if p not in prio_order]
    sort_order = known + sorted(unknown)

    priorities = prio_df['priority'].tolist()
    colors = [_PRIORITY_COLORS.get(p, '#9ca3af') for p in priorities]

    chart = alt.Chart(prio_df).mark_bar(cornerRadius=4).encode(
        x=alt.X('count:Q', axis=alt.Axis(title='Count')),
        y=alt.Y('priority:N', sort=sort_order, axis=alt.Axis(title=None)),
        color=alt.Color('priority:N',
                        scale=alt.Scale(domain=priorities, range=colors),
                        legend=None),
        tooltip=[alt.Tooltip('priority:N', title='Priority'),
                 alt.Tooltip('count:Q', title='Count')],
    ).properties(height=280)

    st.altair_chart(chart, width='stretch')


def _render_report_charts(hierarchy_data):
    """Render 4 charts in a 2x2 grid."""
    ticket_data = _collect_report_ticket_data(hierarchy_data)
    if not ticket_data:
        st.info("No ticket data for charts.")
        return

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("Phase Breakdown")
        _render_phase_donut(ticket_data)
    with col2:
        st.subheader("Status Breakdown")
        _render_status_bar(ticket_data)

    col3, col4 = st.columns(2)
    with col3:
        st.subheader("Issue Type")
        _render_type_donut(ticket_data)
    with col4:
        st.subheader("Priority")
        _render_priority_bar(ticket_data)


def _collect_all_tickets_under(node, level='initiative'):
    """Recursively collect all work ticket info dicts under a hierarchy node."""
    tickets = []
    if level == 'initiative':
        for pe_node in node.get('parent_epics', {}).values():
            tickets.extend(_collect_all_tickets_under(pe_node, 'parent_epic'))
    elif level == 'parent_epic':
        for we_node in node.get('work_epics', {}).values():
            tickets.extend(_collect_all_tickets_under(we_node, 'work_epic'))
    elif level == 'work_epic':
        for ticket in node.get('work_tickets', []):
            tickets.append(ticket['info'])
    return tickets


def _report_phase_summary_text(phase_counts):
    """Return a string like 'Completed: 37 | In Progress: 7 | In QA: 3'."""
    parts = []
    for phase, count in phase_counts.items():
        if count > 0:
            parts.append(f'{phase}: {count}')
    return ' | '.join(parts)


def _report_mini_progress_bar(phase_counts, total):
    """Return HTML for a thin segmented progress bar."""
    if total == 0:
        return ''
    segments = ''
    for phase, count in phase_counts.items():
        if count == 0:
            continue
        pct = count / total * 100
        color = PHASE_COLORS[phase]
        segments += (
            f'<div style="width:{pct:.1f}%;background:{color};'
            f'height:100%;" title="{phase}: {count}"></div>'
        )
    return (
        f'<div style="display:flex;height:8px;border-radius:4px;'
        f'overflow:hidden;margin:4px 0 12px;">{segments}</div>'
    )


def _report_status_badge(status):
    """Return an HTML badge colored by the status's phase."""
    phase = _classify_phase(status)
    color = PHASE_COLORS.get(phase, COLOR_REPORT_OTHER)
    return (
        f'<span style="background:{color};color:#fff;padding:2px 8px;'
        f'border-radius:10px;font-size:12px;white-space:nowrap;">'
        f'{status}</span>'
    )


def _report_ticket_table(tickets, jira_base_url):
    """Return an HTML table string for a list of work ticket info dicts."""
    rows_html = ''
    for i, t in enumerate(tickets):
        bg = '#f8fafc' if i % 2 == 0 else '#fff'
        key = t.get('key', '')
        url = _jira_url(key, jira_base_url) if not key.startswith('_') else '#'
        link = (
            f'<a href="{url}" target="_blank" '
            f'style="color:#3b82f6;text-decoration:none;font-weight:500;">'
            f'{key}</a>'
        )
        summary = t.get('summary', '')
        status_badge = _report_status_badge(t.get('status', 'Unknown'))
        issue_type = t.get('type', '')
        priority = t.get('priority', 'Unset')
        assignee = t.get('assignee') or 'Unassigned'
        rows_html += (
            f'<tr style="background:{bg};">'
            f'<td style="padding:8px 12px;">{link}</td>'
            f'<td style="padding:8px 12px;">{summary}</td>'
            f'<td style="padding:8px 12px;">{status_badge}</td>'
            f'<td style="padding:8px 12px;">{issue_type}</td>'
            f'<td style="padding:8px 12px;">{priority}</td>'
            f'<td style="padding:8px 12px;">{assignee}</td>'
            f'</tr>'
        )
    return (
        '<table style="width:100%;border-collapse:collapse;font-size:13px;">'
        '<thead><tr>'
        '<th style="background:#f1f5f9;padding:8px 12px;text-align:left;'
        'font-weight:600;color:#475569;border-bottom:2px solid #e2e8f0;">Key</th>'
        '<th style="background:#f1f5f9;padding:8px 12px;text-align:left;'
        'font-weight:600;color:#475569;border-bottom:2px solid #e2e8f0;">Summary</th>'
        '<th style="background:#f1f5f9;padding:8px 12px;text-align:left;'
        'font-weight:600;color:#475569;border-bottom:2px solid #e2e8f0;">Status</th>'
        '<th style="background:#f1f5f9;padding:8px 12px;text-align:left;'
        'font-weight:600;color:#475569;border-bottom:2px solid #e2e8f0;">Type</th>'
        '<th style="background:#f1f5f9;padding:8px 12px;text-align:left;'
        'font-weight:600;color:#475569;border-bottom:2px solid #e2e8f0;">Priority</th>'
        '<th style="background:#f1f5f9;padding:8px 12px;text-align:left;'
        'font-weight:600;color:#475569;border-bottom:2px solid #e2e8f0;">Assignee</th>'
        f'</tr></thead><tbody>{rows_html}</tbody></table>'
    )


def _report_section_summary(info, jira_base_url, ticket_count, phase_counts):
    """Build the <summary> inner HTML for a collapsible hierarchy section."""
    key = info.get('key', '')
    is_synthetic = key.startswith('_')

    if is_synthetic:
        title = f'<strong>{info.get("summary", "Unknown")}</strong>'
    else:
        url = _jira_url(key, jira_base_url)
        title = (
            f'<strong><a href="{url}" target="_blank" '
            f'style="color:#3b82f6;text-decoration:none;">{key}</a>: '
            f'{info.get("summary", "")}</strong>'
        )

    badge = (
        f'<span style="background:#e2e8f0;color:#475569;padding:2px 10px;'
        f'border-radius:10px;font-size:12px;font-weight:600;">'
        f'{ticket_count} items</span>'
    )
    phase_text = _report_phase_summary_text(phase_counts)
    phase_span = (
        f'<span style="font-size:12px;color:#94a3b8;">{phase_text}</span>'
    )

    return f'{title} {badge} {phase_span}'


def _render_report_hierarchy(hierarchy_data, jira_base_url):
    """Render the collapsible hierarchical issue listing."""
    # CSS for the report sections
    style = '''
    <style>
    .rpt-section { background:#fff; border-radius:10px; margin-bottom:12px;
                   box-shadow:0 1px 3px rgba(0,0,0,0.1); overflow:hidden; }
    .rpt-section summary { padding:16px 20px; cursor:pointer; display:flex;
                           align-items:center; gap:12px; flex-wrap:wrap;
                           background:#eef4fb; }
    .rpt-section summary:hover { background:#dde9f6; }
    .rpt-inner { background:#fafbfc; border-radius:8px; margin:0 12px 12px;
                 padding:4px; }
    .rpt-inner summary { padding:12px 16px; cursor:pointer; display:flex;
                         align-items:center; gap:10px; flex-wrap:wrap;
                         font-size:14px; background:#f3eef8; }
    .rpt-inner summary:hover { background:#e8ddf2; }
    .rpt-we { margin:0 8px 8px; }
    .rpt-we summary { padding:10px 14px; cursor:pointer; display:flex;
                      align-items:center; gap:10px; flex-wrap:wrap;
                      font-size:13px; background:#eef7ee; }
    .rpt-we summary:hover { background:#ddf0dd; }
    </style>
    '''

    html = style
    html += '<h2 style="font-size:20px;font-weight:700;color:#1e293b;margin:32px 0 16px;">Issues by Hierarchy</h2>'

    init_idx = 0
    for init_key, init_node in hierarchy_data.items():
        init_info = init_node['info']
        init_tickets = _collect_all_tickets_under(init_node, 'initiative')
        init_phase, init_total = _phase_counts_for_tickets(init_tickets)
        init_open = ' open' if init_idx < 3 else ''
        init_idx += 1

        summary_html = _report_section_summary(
            init_info, jira_base_url, init_total, init_phase)
        progress_bar = _report_mini_progress_bar(init_phase, init_total)

        html += f'<details{init_open} class="rpt-section"><summary>{summary_html}</summary>'
        html += progress_bar

        for pe_key, pe_node in init_node.get('parent_epics', {}).items():
            pe_info = pe_node['info']
            pe_tickets = _collect_all_tickets_under(pe_node, 'parent_epic')
            pe_phase, pe_total = _phase_counts_for_tickets(pe_tickets)

            pe_summary = _report_section_summary(
                pe_info, jira_base_url, pe_total, pe_phase)
            pe_progress = _report_mini_progress_bar(pe_phase, pe_total)

            html += f'<details class="rpt-inner"><summary>{pe_summary}</summary>'
            html += pe_progress

            for we_key, we_node in pe_node.get('work_epics', {}).items():
                we_info = we_node['info']
                we_tickets_raw = we_node.get('work_tickets', [])
                we_tickets = [t['info'] for t in we_tickets_raw]
                we_phase, we_total = _phase_counts_for_tickets(we_tickets)

                we_summary = _report_section_summary(
                    we_info, jira_base_url, we_total, we_phase)
                we_progress = _report_mini_progress_bar(we_phase, we_total)

                html += f'<details class="rpt-we"><summary>{we_summary}</summary>'
                html += we_progress
                html += _report_ticket_table(we_tickets, jira_base_url)
                html += '</details>'

            html += '</details>'

        html += '</details>'

    st.markdown(html, unsafe_allow_html=True)


def _build_report_html(hierarchy_data, jira_base_url, target_version,
                       project_keys):
    """Build a complete standalone HTML document for the Report tab.

    Includes header, KPI cards, Vega-Lite charts, and the hierarchical
    issue listing — all with inline CSS so the file renders correctly
    when opened in any browser.
    """
    phase_counts, total_count = _count_phases(hierarchy_data)

    # --- Header ---
    project_clause = ', '.join(f'"{k}"' for k in project_keys)
    jql = (
        f'fixVersion = "{target_version}" '
        f'AND project in ({project_clause}) '
        f'ORDER BY created DESC'
    )
    jql_url = f"{jira_base_url.rstrip('/')}/issues?jql={quote(jql)}"
    today = datetime.date.today().isoformat()

    segments_html = ''
    for phase, count in phase_counts.items():
        if count == 0:
            continue
        pct = count / total_count * 100 if total_count else 0
        color = PHASE_COLORS[phase]
        label = str(count) if pct > 4 else ''
        segments_html += (
            f'<div style="width:{pct:.1f}%;background:{color};height:100%;'
            f'display:flex;align-items:center;justify-content:center;'
            f'font-size:11px;font-weight:600;color:#fff;overflow:hidden;">'
            f'{label}</div>'
        )

    legend_html = ''
    for phase, count in phase_counts.items():
        color = PHASE_COLORS[phase]
        legend_html += (
            f'<div style="display:flex;align-items:center;gap:6px;'
            f'font-size:13px;color:#cbd5e1;">'
            f'<div style="width:12px;height:12px;border-radius:3px;'
            f'background:{color};"></div>{phase} ({count})</div>'
        )

    header_html = f'''
    <div style="background:linear-gradient(135deg,{COLOR_REPORT_HEADER_BG},{COLOR_REPORT_HEADER_BG2});
                color:#fff;padding:32px;border-radius:12px;margin-bottom:24px;">
        <h1 style="font-size:28px;margin-bottom:8px;">{target_version} Release Status</h1>
        <div style="display:flex;gap:24px;color:#94a3b8;font-size:14px;margin-bottom:16px;flex-wrap:wrap;">
            <span>Date: {today}</span>
            <span>Total Work Items: <strong style="color:#fff;">{total_count}</strong></span>
            <a href="{jql_url}" target="_blank"
               style="color:#60a5fa;text-decoration:none;">View in Jira</a>
        </div>
        <div style="background:#475569;border-radius:12px;height:28px;overflow:hidden;">
            <div style="display:flex;height:100%;border-radius:12px;">
                {segments_html}
            </div>
        </div>
        <div style="display:flex;gap:16px;margin:8px 0 0;flex-wrap:wrap;">
            {legend_html}
        </div>
    </div>
    '''

    # --- KPI cards ---
    cards_data = [
        ('Total Work Items', total_count, '#1e293b', False),
        ('Completed', phase_counts.get('Completed', 0), COLOR_REPORT_COMPLETED, True),
        ('In Progress', phase_counts.get('In Progress', 0), COLOR_REPORT_IN_PROGRESS, True),
        ('In QA', phase_counts.get('In QA', 0), COLOR_REPORT_IN_QA, True),
        ('Not Started', phase_counts.get('Not Started', 0), COLOR_REPORT_NOT_STARTED, True),
    ]

    kpi_cards_html = '<div style="display:flex;gap:16px;margin-bottom:24px;flex-wrap:wrap;">'
    for label, count, color, show_pct in cards_data:
        pct_html = ''
        if show_pct and total_count > 0:
            pct = count / total_count * 100
            pct_html = f'<div style="font-size:14px;color:#94a3b8;">{pct:.1f}%</div>'
        kpi_cards_html += f'''
        <div style="background:#fff;border-radius:10px;padding:20px;flex:1;min-width:140px;
                    box-shadow:0 1px 3px rgba(0,0,0,0.1);text-align:center;">
            <div style="font-size:32px;font-weight:700;color:{color};">{count}</div>
            <div style="font-size:13px;color:#64748b;margin-top:4px;">{label}</div>
            {pct_html}
        </div>
        '''
    kpi_cards_html += '</div>'

    # --- Charts (Vega-Lite JSON specs) ---
    ticket_data = _collect_report_ticket_data(hierarchy_data)
    charts_html = ''
    if ticket_data:
        df = pd.DataFrame(ticket_data)

        # Phase donut
        phase_df = df.groupby('phase').size().reset_index(name='count')
        total_for_center = int(phase_df['count'].sum())
        phase_names = list(PHASE_COLORS.keys())
        phase_color_vals = list(PHASE_COLORS.values())

        arc = alt.Chart(phase_df).mark_arc(innerRadius=50).encode(
            theta=alt.Theta('count:Q'),
            color=alt.Color('phase:N',
                            scale=alt.Scale(domain=phase_names, range=phase_color_vals),
                            legend=alt.Legend(title='Phase')),
            tooltip=[alt.Tooltip('phase:N', title='Phase'),
                     alt.Tooltip('count:Q', title='Count')],
        )
        center_text = alt.Chart(pd.DataFrame({'text': [str(total_for_center)]})).mark_text(
            fontSize=28, fontWeight='bold', color='#1e293b'
        ).encode(text='text:N')
        phase_chart = (arc + center_text).properties(height=280, width=300)
        phase_spec = json.dumps(phase_chart.to_dict(), indent=None)

        # Status bar
        status_df = df.groupby(['status', 'phase']).size().reset_index(name='count')
        status_df = status_df.sort_values('count', ascending=False)
        status_chart = alt.Chart(status_df).mark_bar(cornerRadius=4).encode(
            x=alt.X('count:Q', axis=alt.Axis(title='Count')),
            y=alt.Y('status:N', sort='-x', axis=alt.Axis(title=None)),
            color=alt.Color('phase:N',
                            scale=alt.Scale(domain=phase_names, range=phase_color_vals),
                            legend=None),
            tooltip=[alt.Tooltip('status:N', title='Status'),
                     alt.Tooltip('count:Q', title='Count'),
                     alt.Tooltip('phase:N', title='Phase')],
        ).properties(height=280, width=300)
        status_spec = json.dumps(status_chart.to_dict(), indent=None)

        # Type donut
        type_df = df.groupby('type').size().reset_index(name='count')
        type_df = type_df.sort_values('count', ascending=False)
        types = type_df['type'].tolist()
        type_colors = [_TYPE_COLORS.get(t, '#9ca3af') for t in types]
        type_chart = alt.Chart(type_df).mark_arc(innerRadius=50).encode(
            theta=alt.Theta('count:Q'),
            color=alt.Color('type:N',
                            scale=alt.Scale(domain=types, range=type_colors),
                            legend=alt.Legend(title='Type')),
            tooltip=[alt.Tooltip('type:N', title='Type'),
                     alt.Tooltip('count:Q', title='Count')],
        ).properties(height=280, width=300)
        type_spec = json.dumps(type_chart.to_dict(), indent=None)

        # Priority bar
        prio_df = df.groupby('priority').size().reset_index(name='count')
        prio_order = ['P1', 'P2', 'P3', 'P4', 'P5']
        known = [p for p in prio_order if p in prio_df['priority'].values]
        unknown = [p for p in prio_df['priority'].values if p not in prio_order]
        sort_order = known + sorted(unknown)
        priorities = prio_df['priority'].tolist()
        prio_colors = [_PRIORITY_COLORS.get(p, '#9ca3af') for p in priorities]
        prio_chart = alt.Chart(prio_df).mark_bar(cornerRadius=4).encode(
            x=alt.X('count:Q', axis=alt.Axis(title='Count')),
            y=alt.Y('priority:N', sort=sort_order, axis=alt.Axis(title=None)),
            color=alt.Color('priority:N',
                            scale=alt.Scale(domain=priorities, range=prio_colors),
                            legend=None),
            tooltip=[alt.Tooltip('priority:N', title='Priority'),
                     alt.Tooltip('count:Q', title='Count')],
        ).properties(height=280, width=300)
        prio_spec = json.dumps(prio_chart.to_dict(), indent=None)

        charts_html = f'''
        <div style="display:grid;grid-template-columns:1fr 1fr;gap:24px;margin-bottom:24px;">
            <div>
                <h3 style="font-size:16px;color:#1e293b;margin-bottom:8px;">Phase Breakdown</h3>
                <div id="chart-phase"></div>
            </div>
            <div>
                <h3 style="font-size:16px;color:#1e293b;margin-bottom:8px;">Status Breakdown</h3>
                <div id="chart-status"></div>
            </div>
            <div>
                <h3 style="font-size:16px;color:#1e293b;margin-bottom:8px;">Issue Type</h3>
                <div id="chart-type"></div>
            </div>
            <div>
                <h3 style="font-size:16px;color:#1e293b;margin-bottom:8px;">Priority</h3>
                <div id="chart-priority"></div>
            </div>
        </div>
        <script src="https://cdn.jsdelivr.net/npm/vega@5"></script>
        <script src="https://cdn.jsdelivr.net/npm/vega-lite@5"></script>
        <script src="https://cdn.jsdelivr.net/npm/vega-embed@6"></script>
        <script>
            var opt = {{actions: false, renderer: "svg"}};
            vegaEmbed("#chart-phase", {phase_spec}, opt);
            vegaEmbed("#chart-status", {status_spec}, opt);
            vegaEmbed("#chart-type", {type_spec}, opt);
            vegaEmbed("#chart-priority", {prio_spec}, opt);
        </script>
        '''

    # --- Hierarchy listing ---
    hierarchy_style = '''
    <style>
    .rpt-section { background:#fff; border-radius:10px; margin-bottom:12px;
                   box-shadow:0 1px 3px rgba(0,0,0,0.1); overflow:hidden; }
    .rpt-section > summary { padding:16px 20px; cursor:pointer; display:flex;
                             align-items:center; gap:12px; flex-wrap:wrap;
                             background:#eef4fb; }
    .rpt-section > summary:hover { background:#dde9f6; }
    .rpt-inner { background:#fafbfc; border-radius:8px; margin:0 12px 12px;
                 padding:4px; }
    .rpt-inner > summary { padding:12px 16px; cursor:pointer; display:flex;
                           align-items:center; gap:10px; flex-wrap:wrap;
                           font-size:14px; background:#f3eef8; }
    .rpt-inner > summary:hover { background:#e8ddf2; }
    .rpt-we { margin:0 8px 8px; }
    .rpt-we > summary { padding:10px 14px; cursor:pointer; display:flex;
                        align-items:center; gap:10px; flex-wrap:wrap;
                        font-size:13px; background:#eef7ee; }
    .rpt-we > summary:hover { background:#ddf0dd; }
    </style>
    '''

    hierarchy_html = hierarchy_style
    hierarchy_html += '<h2 style="font-size:20px;font-weight:700;color:#1e293b;margin:32px 0 16px;">Issues by Hierarchy</h2>'

    init_idx = 0
    for init_key, init_node in hierarchy_data.items():
        init_info = init_node['info']
        init_tickets = _collect_all_tickets_under(init_node, 'initiative')
        init_phase, init_total = _phase_counts_for_tickets(init_tickets)
        init_open = ' open' if init_idx < 3 else ''
        init_idx += 1

        summary_html = _report_section_summary(
            init_info, jira_base_url, init_total, init_phase)
        progress_bar = _report_mini_progress_bar(init_phase, init_total)

        hierarchy_html += f'<details{init_open} class="rpt-section"><summary>{summary_html}</summary>'
        hierarchy_html += progress_bar

        for pe_key, pe_node in init_node.get('parent_epics', {}).items():
            pe_info = pe_node['info']
            pe_tickets = _collect_all_tickets_under(pe_node, 'parent_epic')
            pe_phase, pe_total = _phase_counts_for_tickets(pe_tickets)

            pe_summary = _report_section_summary(
                pe_info, jira_base_url, pe_total, pe_phase)
            pe_progress = _report_mini_progress_bar(pe_phase, pe_total)

            hierarchy_html += f'<details class="rpt-inner"><summary>{pe_summary}</summary>'
            hierarchy_html += pe_progress

            for we_key, we_node in pe_node.get('work_epics', {}).items():
                we_info = we_node['info']
                we_tickets_raw = we_node.get('work_tickets', [])
                we_tickets = [t['info'] for t in we_tickets_raw]
                we_phase, we_total = _phase_counts_for_tickets(we_tickets)

                we_summary = _report_section_summary(
                    we_info, jira_base_url, we_total, we_phase)
                we_progress = _report_mini_progress_bar(we_phase, we_total)

                hierarchy_html += f'<details class="rpt-we"><summary>{we_summary}</summary>'
                hierarchy_html += we_progress
                hierarchy_html += _report_ticket_table(we_tickets, jira_base_url)
                hierarchy_html += '</details>'

            hierarchy_html += '</details>'

        hierarchy_html += '</details>'

    # --- Assemble full HTML document ---
    html_doc = f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{target_version} Release Status</title>
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
                         "Helvetica Neue", Arial, sans-serif;
            background: #f1f5f9;
            margin: 0;
            padding: 24px;
            color: #1e293b;
        }}
        .container {{
            max-width: 1200px;
            margin: 0 auto;
        }}
        a {{ color: #3b82f6; text-decoration: none; }}
        a:hover {{ text-decoration: underline; }}
        table {{ border-collapse: collapse; }}
    </style>
</head>
<body>
<div class="container">
    {header_html}
    {kpi_cards_html}
    {charts_html}
    {hierarchy_html}
</div>
</body>
</html>'''

    return html_doc


def render_report_tab(hierarchy_data, jira_base_url, target_version,
                      project_keys):
    """Render the Report tab — executive dashboard view of the release."""
    if not hierarchy_data:
        st.info("No hierarchy data to display.")
        return

    phase_counts, total_count = _count_phases(hierarchy_data)

    # Download button for standalone HTML report
    report_html = _build_report_html(
        hierarchy_data, jira_base_url, target_version, project_keys)
    safe_version = re.sub(r'[^\w\-.]', '_', target_version)
    today = datetime.date.today().isoformat()
    st.download_button(
        label="Download Report (HTML)",
        data=report_html,
        file_name=f"{safe_version}_Release_Status_{today}.html",
        mime="text/html",
    )

    _render_report_header(target_version, phase_counts, total_count,
                          jira_base_url, project_keys)
    _render_report_kpi_cards(phase_counts, total_count)
    _render_report_charts(hierarchy_data)
    _render_report_hierarchy(hierarchy_data, jira_base_url)


# ---------------------------------------------------------------------------
# Projection tab (spec 06, reworked by spec 07)
# ---------------------------------------------------------------------------

def _is_multi_project_blocked(project_keys):
    """Return True if the Projection tab should be blocked for multi-project.

    Projection math assumes a single team's velocity; combining projects
    produces a misleading number. The tab explicitly refuses the multi-project
    case rather than silently averaging across teams. Spec 07.
    """
    if not project_keys:
        return False
    return len(project_keys) > 1


def _render_multi_project_blocked_message():
    """Render the centered 'multiple projects not supported' message.

    Replaces the entire Projection tab body when the multi-project guard
    trips. Uses h3-equivalent size and vertical padding so the message sits
    centered in the tab area. Spec 07.
    """
    st.markdown(
        '<div style="text-align:center; padding-top:4rem;">'
        '<h3>Multiple Projects not supported for Projection</h3>'
        '</div>',
        unsafe_allow_html=True,
    )


def _sprint_group_key(name):
    """Return the (prefix, suffix) identifying a sprint's naming group.

    Splits the name around its LAST integer run. Sprints in the same group
    share a naming pattern and usually belong to the same team/project:

        "Liquibase Sprint 113" -> ("Liquibase Sprint ", "")
        "INT 42 (reopened)"    -> ("INT ", " (reopened)")
        "Plain Sprint"         -> ("Plain Sprint", "")  # no integer
    """
    runs = list(re.finditer(r'\d+', name or ''))
    if not runs:
        return (name or '', '')
    last = runs[-1]
    return (name[:last.start()], name[last.end():])


def _sprint_number(name):
    """Return the last integer in the sprint name, or None if absent."""
    runs = re.findall(r'\d+', name or '')
    if not runs:
        return None
    return int(runs[-1])


def _filter_end_sprint_options(sprint_list, start_name):
    """Given a Start Sprint selection, return the valid End Sprint options.

    Only sprints whose naming group matches the start's and whose numeric
    suffix is strictly higher are included. If no start is selected or the
    start has no numeric suffix, returns the input list unchanged.
    """
    if not start_name:
        return list(sprint_list)

    start_group = _sprint_group_key(start_name)
    start_num = _sprint_number(start_name)
    if start_num is None:
        return list(sprint_list)

    result = []
    for name in sprint_list:
        if _sprint_group_key(name) != start_group:
            continue
        num = _sprint_number(name)
        if num is None or num <= start_num:
            continue
        result.append(name)
    return result


def _format_velocity(value):
    """Format a velocity float for the read-only display inputs."""
    if value is None or value == '':
        return ''
    try:
        return f"{float(value):.2f}"
    except (TypeError, ValueError):
        return ''


def _inject_dirty_border_css(is_start_dirty, is_end_dirty):
    """Inject CSS that paints a red border around the dirty sprint selectboxes.

    Streamlit's selectboxes expose a `data-testid="stSelectbox"` wrapper per
    widget. We scope the CSS to the two wrappers inside the Velocity
    Configuration container via nth-of-type selectors. The selector targets
    the BaseWeb combobox control inside each wrapper.
    """
    if not (is_start_dirty or is_end_dirty):
        return

    rules = []
    for idx, is_dirty in [(1, is_start_dirty), (2, is_end_dirty)]:
        if not is_dirty:
            continue
        rules.append(
            f'div[data-testid="stVerticalBlockBorderWrapper"] '
            f'[data-testid="stSelectbox"]:nth-of-type({idx}) '
            f'div[data-baseweb="select"] > div '
            f'{{ border: 2px solid #dc2626 !important; }}'
        )
    css = '<style>' + '\n'.join(rules) + '</style>'
    st.markdown(css, unsafe_allow_html=True)


def _safe_index(value, options):
    """Return options.index(value), or None if value isn't in options."""
    if value is None or value not in options:
        return None
    return options.index(value)


def _pick_initial_sprint(saved, curated_default, options):
    """Pick the initial value for a Start/End Sprint widget on project swap.

    Priority: saved cache value (if present in options) → curated default
    (if present in options) → fall through to None (caller then decides
    whether to leave the widget unset or default to options[0] via index).
    """
    if saved and saved in options:
        return saved
    if curated_default and curated_default in options:
        return curated_default
    return None


def _render_projection_config_panel(sprint_list, saved_entry):
    """Render the Velocity Configuration panel.

    Two sprint selectboxes and two read-only velocity displays. Start Sprint
    offers the full sprint_list (already scoped to sprints the selected
    projects' tickets live in). End Sprint is filtered to the same naming
    group as the current Start Sprint with a strictly higher numeric suffix.
    When the stored value for either widget falls outside its (newly) filtered
    options, the widget's session-state entry is dropped BEFORE the widget
    renders so Streamlit doesn't try to select a value that isn't present.
    """
    saved_start = saved_entry.get('start_sprint') if saved_entry else None
    saved_end = saved_entry.get('end_sprint') if saved_entry else None
    saved_tv = saved_entry.get('closed_ticket_velocity') if saved_entry else None
    saved_pv = saved_entry.get('closed_point_velocity') if saved_entry else None

    start_options = list(sprint_list)

    cached_start = st.session_state.get('projection_start_sprint')
    if cached_start and cached_start not in start_options:
        del st.session_state['projection_start_sprint']

    effective_start = (
        st.session_state.get('projection_start_sprint')
        or (saved_start if saved_start in start_options else None)
    )

    end_options = _filter_end_sprint_options(start_options, effective_start)

    cached_end = st.session_state.get('projection_end_sprint')
    if cached_end and cached_end not in end_options:
        del st.session_state['projection_end_sprint']

    with st.container(border=True):
        st.subheader("Velocity Configuration")

        col_start, col_end = st.columns(2)
        with col_start:
            st.selectbox(
                "Start Sprint",
                options=start_options,
                index=_safe_index(
                    st.session_state.get('projection_start_sprint', saved_start),
                    start_options,
                ),
                placeholder="Select a sprint...",
                key="projection_start_sprint",
            )
        with col_end:
            st.selectbox(
                "End Sprint",
                options=end_options,
                index=_safe_index(
                    st.session_state.get('projection_end_sprint', saved_end),
                    end_options,
                ),
                placeholder=(
                    "Select Start Sprint first..."
                    if not effective_start else "Select a sprint..."
                ),
                disabled=not end_options,
                key="projection_end_sprint",
            )

        col_tv, col_pv = st.columns(2)
        with col_tv:
            # No `key=` so Streamlit re-reads `value=` on every rerun; with a
            # key it would cache the empty first-render state and ignore
            # `value=` after Recalculate Velocity updates saved_tv.
            st.text_input(
                "Closed Ticket Velocity",
                value=_format_velocity(saved_tv),
                disabled=True,
            )
        with col_pv:
            st.text_input(
                "Closed Point Velocity",
                value=_format_velocity(saved_pv),
                disabled=True,
            )

        col_recalc, col_reset = st.columns(2)
        with col_recalc:
            st.button(
                "Recalculate Velocity",
                type="primary",
                key="projection_recalc_btn",
                width='stretch',
            )
        with col_reset:
            st.button(
                "Reset Values",
                key="projection_reset_btn",
                width='stretch',
            )

    # Dirty-state red border — compare current widget values against saved.
    current_start = st.session_state.get('projection_start_sprint')
    current_end = st.session_state.get('projection_end_sprint')
    is_start_dirty = saved_start is not None and current_start != saved_start
    is_end_dirty = saved_end is not None and current_end != saved_end
    _inject_dirty_border_css(is_start_dirty, is_end_dirty)


def _inclusive_sprint_range(sprint_list, start_name, end_name):
    """Return the inclusive list of sprints in the same naming group as
    start_name whose numeric suffix falls between start_name's and end_name's
    (inclusive).

    Filtering by group is essential because the master sprint_list is sorted
    by numeric suffix across ALL projects — so a raw index slice could pull
    in foreign-prefix sprints interleaved between the user's two endpoints.
    Swaps the endpoints if the user's selection is numerically reversed.
    """
    if not start_name or not end_name:
        return []

    start_group = _sprint_group_key(start_name)
    start_num = _sprint_number(start_name)
    end_num = _sprint_number(end_name)
    if start_num is None or end_num is None:
        return []
    lo, hi = (start_num, end_num) if start_num <= end_num else (end_num, start_num)

    return [
        name for name in sprint_list
        if _sprint_group_key(name) == start_group
        and (_sprint_number(name) or -1) >= lo
        and (_sprint_number(name) or -1) <= hi
    ]


def _handle_recalculate_velocity(sprint_list, selected_project_keys,
                                 jira_client):
    """Recalculate Velocity button handler. Returns True if a rerun is needed."""
    start_name = st.session_state.get('projection_start_sprint')
    end_name = st.session_state.get('projection_end_sprint')
    if not start_name or not end_name:
        st.error("Select both Start Sprint and End Sprint before recalculating.")
        return False

    sprint_names = _inclusive_sprint_range(sprint_list, start_name, end_name)
    if not sprint_names:
        st.error(
            "Start and End sprints must share a naming pattern and have "
            "numeric suffixes."
        )
        return False

    with st.spinner("Querying Jira for closed tickets in the sprint range..."):
        issues = get_closed_tickets_in_sprint_range(
            jira_client, selected_project_keys, sprint_names
        )
    result = calculate_velocity(issues, sprint_names)

    # Persist endpoints in numeric order (swap if user picked them reversed).
    if (_sprint_number(start_name) or 0) <= (_sprint_number(end_name) or 0):
        persist_start, persist_end = start_name, end_name
    else:
        persist_start, persist_end = end_name, start_name

    any_metric_saved = False
    entry_update = {
        'start_sprint': persist_start,
        'end_sprint': persist_end,
    }

    if result['attributed_tickets'] == 0:
        st.warning(
            "Insufficient data — no tickets closed in selected range. "
            "Ticket velocity left unchanged."
        )
    else:
        st.session_state['projection_saved_ticket_velocity'] = result['ticket_velocity']
        entry_update['closed_ticket_velocity'] = result['ticket_velocity']
        any_metric_saved = True

    if result['attributed_points'] == 0:
        st.warning(
            "Insufficient data — no story points closed in selected range. "
            "Point velocity left unchanged."
        )
    else:
        st.session_state['projection_saved_point_velocity'] = result['point_velocity']
        entry_update['closed_point_velocity'] = result['point_velocity']
        any_metric_saved = True

    # Always update the saved range so the dirty-state clears for the user's
    # current selection, even if both metrics came back as zero.
    st.session_state['projection_saved_start'] = persist_start
    st.session_state['projection_saved_end'] = persist_end

    cache = load_velocity_cache(DEFAULT_VELOCITY_CACHE_PATH)
    set_velocity_entry(cache, selected_project_keys[0], entry_update)
    save_velocity_cache(DEFAULT_VELOCITY_CACHE_PATH, cache)

    return any_metric_saved


def _handle_reset_values():
    """Reset Values button handler. Restores session-open snapshot."""
    st.session_state['projection_start_sprint'] = st.session_state.get(
        'projection_session_open_start'
    )
    st.session_state['projection_end_sprint'] = st.session_state.get(
        'projection_session_open_end'
    )


def _compute_remaining_work(hierarchy_data):
    """Walk the hierarchy down to Work Tickets and return remaining-work totals.

    A ticket is "remaining" when its status is NOT in {"Done", "Resolved"}.
    Returns a dict with:
        remaining_ticket_count: int
        remaining_story_points: float (nulls treated as 0)
        tickets_without_points: int (remaining tickets with None/0 story points)
    """
    remaining_ticket_count = 0
    remaining_story_points = 0.0
    tickets_without_points = 0

    for init_node in (hierarchy_data or {}).values():
        for pe_node in init_node.get('parent_epics', {}).values():
            for we_node in pe_node.get('work_epics', {}).values():
                for ticket in we_node.get('work_tickets', []):
                    info = ticket.get('info', {})
                    status = info.get('status') or ''
                    if status in ('Done', 'Resolved'):
                        continue
                    remaining_ticket_count += 1
                    sp = info.get('story_points')
                    if sp is None or sp == 0:
                        tickets_without_points += 1
                    if sp is not None:
                        try:
                            remaining_story_points += float(sp)
                        except (TypeError, ValueError):
                            pass

    return {
        'remaining_ticket_count': remaining_ticket_count,
        'remaining_story_points': remaining_story_points,
        'tickets_without_points': tickets_without_points,
    }


def _compute_projections(remaining, ticket_velocity, point_velocity):
    """Compute fractional-sprint projections for each metric.

    Returns a dict with keys projected_by_tickets and projected_by_points.
    Any metric whose velocity is None or <= 0 returns None.
    """
    def _compute(remaining_value, velocity):
        if velocity is None or velocity <= 0:
            return None
        return remaining_value / velocity

    return {
        'projected_by_tickets': _compute(
            remaining['remaining_ticket_count'], ticket_velocity
        ),
        'projected_by_points': _compute(
            remaining['remaining_story_points'], point_velocity
        ),
    }


def _render_projection_kpi_cards(remaining, ticket_velocity, point_velocity,
                                 projections):
    """Render two KPI cards side-by-side with the decimal projected-sprints."""
    col_a, col_b = st.columns(2)

    # HTML templates are flush-left so the Markdown parser doesn't interpret
    # them as indented code blocks.
    card_template = (
        '<div style="background:#fff;border-radius:10px;padding:20px;'
        'box-shadow:0 1px 3px rgba(0,0,0,0.1);text-align:center;">'
        '<div style="font-size:32px;font-weight:700;color:{color};">{value}</div>'
        '<div style="font-size:13px;color:#64748b;margin-top:4px;">{label}</div>'
        '<div style="font-size:13px;color:#94a3b8;margin-top:6px;">{sub}</div>'
        '</div>'
    )
    insufficient_template = (
        '<div style="background:#fff;border-radius:10px;padding:20px;'
        'box-shadow:0 1px 3px rgba(0,0,0,0.1);text-align:center;">'
        '<div style="font-size:20px;font-weight:600;color:#9ca3af;">Insufficient data</div>'
        '<div style="font-size:13px;color:#64748b;margin-top:4px;">{label}</div>'
        '<div style="font-size:13px;color:#94a3b8;margin-top:6px;">{sub}</div>'
        '</div>'
    )

    with col_a:
        if projections['projected_by_tickets'] is None:
            st.markdown(insufficient_template.format(
                label='Projected Sprints (by Ticket Velocity)',
                sub='No ticket velocity available — click Recalculate.',
            ), unsafe_allow_html=True)
        else:
            st.markdown(card_template.format(
                color='#1e293b',
                value=f"{projections['projected_by_tickets']:.2f} sprints",
                label='Projected Sprints (by Ticket Velocity)',
                sub=(
                    f"{remaining['remaining_ticket_count']} remaining "
                    f"÷ {ticket_velocity:.2f} per sprint"
                ),
            ), unsafe_allow_html=True)

    with col_b:
        if projections['projected_by_points'] is None:
            st.markdown(insufficient_template.format(
                label='Projected Sprints (by Point Velocity)',
                sub='No point velocity available — click Recalculate.',
            ), unsafe_allow_html=True)
        else:
            st.markdown(card_template.format(
                color='#1e293b',
                value=f"{projections['projected_by_points']:.2f} sprints",
                label='Projected Sprints (by Point Velocity)',
                sub=(
                    f"{remaining['remaining_story_points']:.0f} pts remaining "
                    f"÷ {point_velocity:.2f} per sprint"
                ),
            ), unsafe_allow_html=True)


def _render_projection_summary_table(remaining, ticket_velocity, point_velocity,
                                     projections):
    """Render the 4-column summary table below the KPI cards.

    HTML is concatenated flush-left as a single line so the Markdown parser
    does not mistake the indented string for a code block.
    """
    def _cell_or_na(value, formatter=str):
        if value is None:
            return 'N/A'
        try:
            return formatter(value)
        except (TypeError, ValueError):
            return 'N/A'

    first_row = (
        '<tr>'
        '<td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;">Ticket-based</td>'
        f'<td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;text-align:right;">'
        f'{remaining["remaining_ticket_count"]}</td>'
        f'<td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;text-align:right;">'
        f'{_cell_or_na(ticket_velocity, lambda v: f"{v:.2f}")}</td>'
        f'<td style="padding:8px 12px;border-bottom:1px solid #e5e7eb;text-align:right;">'
        f'{_cell_or_na(projections["projected_by_tickets"], lambda v: f"{v:.2f} sprints")}</td>'
        '</tr>'
    )
    second_row = (
        '<tr>'
        '<td style="padding:8px 12px;">Point-based</td>'
        f'<td style="padding:8px 12px;text-align:right;">'
        f'{remaining["remaining_story_points"]:.0f}</td>'
        f'<td style="padding:8px 12px;text-align:right;">'
        f'{_cell_or_na(point_velocity, lambda v: f"{v:.2f}")}</td>'
        f'<td style="padding:8px 12px;text-align:right;">'
        f'{_cell_or_na(projections["projected_by_points"], lambda v: f"{v:.2f} sprints")}</td>'
        '</tr>'
    )

    table_html = (
        '<div style="margin-top:16px;">'
        '<table style="width:100%;border-collapse:collapse;'
        'background:#fff;border-radius:8px;overflow:hidden;'
        'box-shadow:0 1px 3px rgba(0,0,0,0.08);font-size:14px;">'
        '<thead>'
        '<tr style="background:#f1f5f9;color:#475569;">'
        '<th style="padding:10px 12px;text-align:left;">Metric</th>'
        '<th style="padding:10px 12px;text-align:right;">Remaining</th>'
        '<th style="padding:10px 12px;text-align:right;">Velocity (per sprint)</th>'
        '<th style="padding:10px 12px;text-align:right;">Projected Sprints</th>'
        '</tr>'
        '</thead>'
        f'<tbody>{first_row}{second_row}</tbody>'
        '</table>'
        '</div>'
    )

    st.markdown(table_html, unsafe_allow_html=True)


def _render_sprint_diagnostics(sprint_list, sprint_stats):
    """Collapsible panel showing where the Sprint dropdown's contents came from.

    Helps the user diagnose why an expected sprint might be missing — usually
    either the date cutoff or the closed-state filter excluded it.
    """
    if not sprint_stats and not sprint_list:
        return

    label = (
        f"Sprint list diagnostics — "
        f"{len(sprint_list)} sprints in dropdown, "
        f"{sprint_stats.get('tickets_queried', '?')} tickets queried, "
        f"{sprint_stats.get('raw_sprint_count', '?')} unique sprints discovered"
    )

    with st.expander(label, expanded=False):
        tickets = sprint_stats.get('tickets_queried', 0)
        raw = sprint_stats.get('raw_sprint_count', 0)
        after_date = sprint_stats.get('passed_date_filter', len(sprint_list))
        dropped_old = sprint_stats.get('dropped_too_old', 0)
        dropped_state = sprint_stats.get('dropped_non_closed', 0)
        sample = sprint_stats.get('dropped_names_sample', [])

        st.markdown(
            f"**Tickets queried** (`project in (…) AND sprint is not EMPTY "
            f"AND updated >= \"{SPRINT_MIN_CREATED_DATE}\"`): **{tickets}**  \n"
            f"**Unique sprints discovered across those tickets' Sprint fields:** "
            f"**{raw}**  \n"
            f"**Dropped as not closed (state filter):** {dropped_state}  \n"
            f"**Dropped as too old (date filter, >= `{SPRINT_MIN_CREATED_DATE}`):** "
            f"{dropped_old}  \n"
            f"**Final dropdown size:** {after_date}"
        )

        if sample:
            st.markdown(
                "**Sample of sprints dropped by the date filter (up to 10):**"
            )
            st.code('\n'.join(sample))

        if sprint_list:
            st.markdown("**All sprints in the Start dropdown:**")
            st.code('\n'.join(sprint_list))


def _render_null_points_warning(remaining):
    """Warn when any remaining ticket has no story points assigned."""
    if remaining['tickets_without_points'] > 0:
        st.warning(
            f"⚠ {remaining['tickets_without_points']} of "
            f"{remaining['remaining_ticket_count']} remaining tickets have no "
            "Story Points assigned — point projection treats them as 0 and is "
            "likely optimistic."
        )


def render_projection_tab(hierarchy_data, jira_base_url, target_version,
                          selected_project_keys, jira_client):
    """Render the Projection tab — estimates sprints remaining to complete release.

    See docs/specs/06-spec-projection-tab/. Built up across tasks 1.0, 2.0, 3.0.
    """
    if not hierarchy_data:
        st.info("No hierarchy data to display.")
        return

    if not selected_project_keys:
        st.info("Select one or more projects from the sidebar to begin.")
        return

    if _is_multi_project_blocked(selected_project_keys):
        _render_multi_project_blocked_message()
        return

    combo_key = '_'.join(sorted(selected_project_keys))
    project_key = selected_project_keys[0]

    # Curated sprint lists (INT/DAT) short-circuit the Jira ticket-membership
    # query with a deterministic, config-file-driven list. Projects without a
    # curated entry fall through to the dynamic path unchanged. Spec 07.
    curated_config = load_projection_sprints()
    curated_entry = get_curated_entry(curated_config, project_key)

    # Invalidate the session-cached dynamic sprint list when the project
    # combination changes — otherwise switching projects keeps stale sprints.
    if st.session_state.get('projection_sprint_list_combo') != combo_key:
        st.session_state.pop('projection_sprint_list', None)
        st.session_state.pop('projection_sprint_stats', None)
        st.session_state['projection_sprint_list_combo'] = combo_key

    if curated_entry is not None:
        sprint_list = curated_entry['sprints']
        sprint_stats = {}
    else:
        if "projection_sprint_list" not in st.session_state:
            with st.spinner("Loading sprints..."):
                stats = {}
                st.session_state["projection_sprint_list"] = get_sprints_for_velocity(
                    jira_client, selected_project_keys, stats=stats
                )
                st.session_state["projection_sprint_stats"] = stats
        sprint_list = st.session_state["projection_sprint_list"]
        sprint_stats = st.session_state.get("projection_sprint_stats", {})

    if not sprint_list:
        st.warning(
            "No closed sprints found for the selected project(s) after the "
            f"{SPRINT_MIN_CREATED_DATE} cutoff. Cannot compute a projection."
        )
        return

    if st.session_state.get('projection_combo_key') != combo_key:
        cache = load_velocity_cache(DEFAULT_VELOCITY_CACHE_PATH)
        entry = get_velocity_entry(cache, project_key) or {}
        st.session_state['projection_combo_key'] = combo_key
        st.session_state['projection_saved_start'] = entry.get('start_sprint')
        st.session_state['projection_saved_end'] = entry.get('end_sprint')
        st.session_state['projection_saved_ticket_velocity'] = entry.get(
            'closed_ticket_velocity'
        )
        st.session_state['projection_saved_point_velocity'] = entry.get(
            'closed_point_velocity'
        )
        st.session_state['projection_session_open_start'] = entry.get('start_sprint')
        st.session_state['projection_session_open_end'] = entry.get('end_sprint')

        # Explicitly (re)assign the Start/End widget session-state so the
        # dropdowns reflect the NEW project's defaults on every project swap.
        # Priority: cached saved value → curated default → first valid option.
        # Setting session_state[key] before the widget renders is more robust
        # than pop-then-maybe-seed because it leaves no ambiguity for
        # Streamlit's index-vs-session-state resolution path. Spec 07.
        curated_start = (
            curated_entry['default_start'] if curated_entry is not None else None
        )
        curated_end = (
            curated_entry['default_end'] if curated_entry is not None else None
        )

        start_initial = _pick_initial_sprint(
            entry.get('start_sprint'), curated_start, sprint_list
        )
        if start_initial:
            st.session_state['projection_start_sprint'] = start_initial
        else:
            st.session_state.pop('projection_start_sprint', None)

        # End Sprint is filtered to the same naming group as Start with a
        # strictly higher numeric suffix — must resolve against THAT list.
        end_candidates = (
            _filter_end_sprint_options(sprint_list, start_initial)
            if start_initial else []
        )
        end_initial = _pick_initial_sprint(
            entry.get('end_sprint'), curated_end, end_candidates
        )
        if end_initial:
            st.session_state['projection_end_sprint'] = end_initial
        else:
            st.session_state.pop('projection_end_sprint', None)

    saved_entry = {
        'start_sprint': st.session_state.get('projection_saved_start'),
        'end_sprint': st.session_state.get('projection_saved_end'),
        'closed_ticket_velocity': st.session_state.get(
            'projection_saved_ticket_velocity'
        ),
        'closed_point_velocity': st.session_state.get(
            'projection_saved_point_velocity'
        ),
    }

    _render_projection_config_panel(sprint_list, saved_entry)

    _render_sprint_diagnostics(sprint_list, sprint_stats)

    if st.session_state.get('projection_recalc_btn'):
        if _handle_recalculate_velocity(sprint_list, selected_project_keys,
                                        jira_client):
            st.rerun()
    if st.session_state.get('projection_reset_btn'):
        _handle_reset_values()
        st.rerun()

    # Projection display — uses already-loaded hierarchy data (no Jira calls).
    ticket_velocity = st.session_state.get('projection_saved_ticket_velocity')
    point_velocity = st.session_state.get('projection_saved_point_velocity')
    has_any_velocity = (
        (ticket_velocity is not None and ticket_velocity > 0)
        or (point_velocity is not None and point_velocity > 0)
    )

    if not has_any_velocity:
        st.info(
            "Select a sprint range and click Recalculate Velocity to see a "
            "projection."
        )
        return

    remaining = _compute_remaining_work(hierarchy_data)
    projections = _compute_projections(remaining, ticket_velocity, point_velocity)

    st.markdown('<div style="margin-top:16px;"></div>', unsafe_allow_html=True)
    _render_projection_kpi_cards(remaining, ticket_velocity, point_velocity,
                                 projections)
    _render_null_points_warning(remaining)
    _render_projection_summary_table(remaining, ticket_velocity, point_velocity,
                                     projections)


# ---------------- Capacity Tab ----------------

# Status groupings for the Capacity pipeline.
# Unified 4-phase model: a ticket sits in exactly one bucket, visible to
# both QA and Dev. The pipeline bar uses total_sp so the segment sums
# balance (same tickets, same metric). Role-specific "is this done for me"
# logic is applied separately when computing QA load vs Dev load for the
# Capacity KPIs — Dev is "done" once a ticket reaches In QA, QA is "done"
# once a ticket reaches Done.
_PIPELINE_PHASE_MAP_RAW = {
    'Pre-Dev': ['backlog', 'discovery', 'ready to size', 'conditioning', 'active'],
    'In Dev':  ['development', 'code review'],
    'In QA':   ['ready for test', 'test', 'uat'],
    'Done':    ['done', 'resolved', 'ready to merge'],
}
_PIPELINE_PHASE_MAP = {s: p for p, ss in _PIPELINE_PHASE_MAP_RAW.items() for s in ss}
_PIPELINE_PHASE_ORDER = ['Pre-Dev', 'In Dev', 'In QA', 'Done']

# Doc-specific pipeline (used only for the PD project). Docs use a
# simpler Jira workflow than Dev projects — the active-work status is
# literally "In Progress", not "Development" or "Code Review". Keeping
# the bucket names role-agnostic here: Pre-Doc → In Progress → Done.
_DOC_PIPELINE_PHASE_MAP_RAW = {
    'Pre-Doc':     ['backlog', 'discovery', 'ready to size', 'conditioning',
                    'active', 'to do', 'open'],
    'In Progress': ['in progress', 'review', 'in review', 'development',
                    'code review', 'ready for test', 'test', 'uat',
                    'ready to merge'],
    'Done':        ['done', 'resolved', 'closed'],
}
_DOC_PIPELINE_PHASE_MAP = {
    s: p for p, ss in _DOC_PIPELINE_PHASE_MAP_RAW.items() for s in ss
}
_DOC_PIPELINE_PHASE_ORDER = ['Pre-Doc', 'In Progress', 'Done']

_CAPACITY_PHASE_COLOR = {
    'Pre-Dev':     '#9ca3af',
    'In Dev':      '#3b82f6',
    'In QA':       '#f59e0b',
    'Done':        '#22c55e',
    'Pre-Doc':     '#9ca3af',
    'In Progress': '#8b5cf6',
}

# Role-specific "Done" definitions used only for Capacity load totals:
#   Dev completes their part as soon as a ticket reaches In QA or later.
#   QA completes their part only once a ticket reaches Done.
_DEV_DONE_PHASES = {'In QA', 'Done'}
_QA_DONE_PHASES = {'Done'}

# Doc is narrower than QA — a ticket is "Done for Doc" only once its
# status is literally Done or Resolved. "Ready to Merge" still counts
# as in-progress because the doc update may not be finalised until the
# release cuts. Doc load is also scoped to the PD project only.
_DOC_DONE_STATUSES = {'done', 'resolved'}
_DOC_PROJECT = 'PD'

# Default roster seeded into the editable team table on first render.
# Users can add/remove rows inside the tab — this is only the initial state.
_DEFAULT_ROSTER = [
    # QA
    {'Person': 'Pavlo',   'Role': 'QA',  'Capacity %': 100, 'PTO days': 5},
    {'Person': 'Taras',   'Role': 'QA',  'Capacity %': 100, 'PTO days': 5},
    {'Person': 'Ruslan',  'Role': 'QA',  'Capacity %': 100, 'PTO days': 4},
    {'Person': 'Olha',    'Role': 'QA',  'Capacity %': 100, 'PTO days': 1},
    {'Person': 'Oleksii', 'Role': 'QA',  'Capacity %': 50,  'PTO days': 5},
    {'Person': 'Jack',    'Role': 'QA',  'Capacity %': 100, 'PTO days': 1},
    {'Person': 'Tymofii', 'Role': 'QA',  'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Kesley',  'Role': 'QA',  'Capacity %': 100, 'PTO days': 0},
    # Dev
    {'Person': 'Alex',     'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Andrii',   'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Wesley',   'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Victor',   'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Filipe',   'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Eduardo',  'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Yehor',    'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Mykhailo', 'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Daniel',   'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Oleh',     'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Tanner',   'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Taylor',   'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Roman',    'Role': 'Dev', 'Capacity %': 100, 'PTO days': 0},
    # Doc (PD project only)
    {'Person': 'Amber',    'Role': 'Doc', 'Capacity %': 100, 'PTO days': 0},
    {'Person': 'Allissa',  'Role': 'Doc', 'Capacity %': 100, 'PTO days': 0},
]


def _pipeline_phase(status):
    return _PIPELINE_PHASE_MAP.get((status or '').lower().strip(), 'Pre-Dev')


def _capacity_collect_tickets(hierarchy_data):
    """Flatten the hierarchy into ticket-level dicts for capacity analysis."""
    out = []
    for init_node in hierarchy_data.values():
        for pe_node in init_node.get('parent_epics', {}).values():
            for we_node in pe_node.get('work_epics', {}).values():
                for ticket in we_node.get('work_tickets', []):
                    info = ticket['info']
                    key = info.get('key', '')
                    project = key.split('-')[0] if '-' in key else 'OTHER'
                    status = info.get('status', 'Unknown')
                    out.append({
                        'key': key,
                        'project': project,
                        'status': status,
                        'phase': _pipeline_phase(status),
                        'type': info.get('type', 'Unknown'),
                        'qa_sp': info.get('qa_sp') or 0,
                        'dev_sp': info.get('dev_sp') or 0,
                        'total_sp': info.get('story_points') or 0,
                    })
    return out


def _parse_pto_string(pto_str, year):
    """Parse a human PTO string into a set of date objects.

    Accepts comma-separated tokens; each token is either a single date
    ("May 11") or a range ("May 4-8"). Month names are matched
    case-insensitively; the year is inferred from the release date.
    Unrecognised tokens are silently skipped — users can see the result
    via the computed "working days" column.
    """
    if not pto_str:
        return set()
    import calendar
    month_by_name = {m.lower(): i for i, m in enumerate(calendar.month_name) if m}
    month_by_abbr = {m.lower(): i for i, m in enumerate(calendar.month_abbr) if m}

    result = set()
    month = None  # "sticky" — once a month is seen, subsequent numeric tokens reuse it
    for raw in pto_str.split(','):
        tok = raw.strip()
        if not tok:
            continue
        m = re.match(r'^([A-Za-z]+)\s+([\d\-,\s]+)$', tok)
        if m:
            month_str = m.group(1).lower()
            rest = m.group(2)
            month = month_by_name.get(month_str) or month_by_abbr.get(month_str[:3]) or month
        else:
            rest = tok
        if not month:
            continue
        for part in re.split(r'[,\s]+', rest):
            if not part:
                continue
            if '-' in part:
                try:
                    lo, hi = part.split('-', 1)
                    lo_d, hi_d = int(lo), int(hi)
                    for d in range(lo_d, hi_d + 1):
                        try:
                            result.add(datetime.date(year, month, d))
                        except ValueError:
                            pass
                except ValueError:
                    continue
            else:
                try:
                    result.add(datetime.date(year, month, int(part)))
                except ValueError:
                    continue
    return result


def _working_days_between(start, end, excluded):
    """Count weekdays (Mon-Fri) inclusive, excluding a set of dates."""
    days = 0
    d = start
    while d <= end:
        if d.weekday() < 5 and d not in excluded:
            days += 1
        d += datetime.timedelta(days=1)
    return days


def _capacity_kpi_card(label, value, sub=None, color='#fff'):
    sub_html = f'<div style="font-size:12px;color:#64748b;margin-top:2px;">{sub}</div>' if sub else ''
    return (
        f'<div style="background:#fff;border-radius:10px;padding:16px 20px;'
        f'box-shadow:0 1px 3px rgba(0,0,0,0.08);text-align:center;">'
        f'<div style="font-size:28px;font-weight:700;color:{color};line-height:1;">{value}</div>'
        f'<div style="font-size:12px;color:#64748b;margin-top:6px;text-transform:uppercase;letter-spacing:.04em;">{label}</div>'
        f'{sub_html}'
        f'</div>'
    )


def _capacity_util_bar(done, load, capacity, role_label, accent):
    """Horizontal bar focused on capacity vs remaining load.

    Main bar = Capacity; fill = Load (remaining work); empty = Slack.
    Done (completed work so far) is shown as a thin secondary progress
    strip below the main bar — visible but intentionally de-emphasised
    because the primary planning question is "does the remaining load
    fit in remaining capacity?".
    """
    pct_load = (load / capacity * 100) if capacity else 0
    clamp_load = min(100, pct_load)
    free_capacity = max(0, capacity - load)
    over = max(0, load - capacity)
    load_color = '#0284c7' if pct_load < 70 else ('#f59e0b' if pct_load < 95 else '#ef4444')
    committed = done + load
    done_pct_of_committed = (done / committed * 100) if committed else 0

    over_html = (
        f'<div style="position:absolute;top:0;right:0;height:100%;padding:0 8px;'
        f'background:#b91c1c;color:#fff;font-size:11px;font-weight:700;'
        f'display:flex;align-items:center;">+{over} SP over capacity</div>'
        if over else ''
    )

    # Secondary "completed" strip — muted green, thin, below the main bar
    done_strip = (
        f'<div style="display:flex;justify-content:space-between;'
        f'font-size:10.5px;color:#64748b;margin-top:4px;">'
        f'<span>Completed {done} SP ({done_pct_of_committed:.0f}% of {committed} total committed)</span>'
        f'</div>'
        f'<div style="background:#e5e7eb;border-radius:3px;height:4px;overflow:hidden;margin-top:2px;">'
        f'<div style="width:{done_pct_of_committed:.2f}%;height:100%;background:#86efac;"></div>'
        f'</div>'
    ) if committed else ''

    return (
        f'<div style="margin:12px 0;">'
        f'<div style="display:flex;justify-content:space-between;font-size:12px;'
        f'color:#475569;margin-bottom:4px;flex-wrap:wrap;gap:6px;">'
        f'<span><strong style="color:#0f172a;">{role_label}</strong>'
        f' &nbsp; Load {load} SP  /  Capacity {capacity} SP</span>'
        f'<span>{pct_load:.0f}% utilised · free {free_capacity} SP</span>'
        f'</div>'
        f'<div style="background:#e2e8f0;border-radius:6px;height:22px;position:relative;overflow:hidden;">'
        f'<div title="Load {load} SP" style="width:{clamp_load:.2f}%;height:100%;'
        f'background:{load_color};transition:width .3s;border-radius:6px;"></div>'
        f'{over_html}'
        f'</div>'
        f'{done_strip}'
        f'</div>'
    )


def _capacity_phase_bar(phase_counts_sp, role_label, phase_order):
    """Stacked horizontal bar showing role-specific phase split (SP)."""
    total = sum(phase_counts_sp.values())
    if not total:
        return f'<div style="font-size:12px;color:#64748b;">{role_label}: no data</div>'
    segs = ''
    for phase in phase_order:
        v = phase_counts_sp.get(phase, 0)
        if not v:
            continue
        pct = v / total * 100
        color = _CAPACITY_PHASE_COLOR[phase]
        lbl = f'{phase}: {v}' if pct > 10 else f'{v}'
        segs += (
            f'<div title="{phase}: {v} SP" '
            f'style="width:{pct:.2f}%;background:{color};display:flex;'
            f'align-items:center;justify-content:center;color:#fff;'
            f'font-size:11px;font-weight:600;overflow:hidden;">{lbl}</div>'
        )
    return (
        f'<div style="margin:6px 0;">'
        f'<div style="font-size:12px;color:#475569;margin-bottom:3px;">'
        f'<strong style="color:#0f172a;">{role_label}</strong> — {total} SP</div>'
        f'<div style="display:flex;height:20px;border-radius:4px;overflow:hidden;'
        f'border:1px solid #e2e8f0;">{segs}</div>'
        f'</div>'
    )


def _capacity_person_tile(row, working_days, role_is_qa):
    """Small per-person card summarising days and SP capacity."""
    eff_days = working_days * (row.get('Capacity %', 100) / 100)
    velocity = row.get('velocity', 5)
    sp = eff_days * velocity
    cap_pct = row.get('Capacity %', 100)
    pct_badge = (
        f'<span style="background:#4c1d95;color:#c4b5fd;padding:0 6px;'
        f'border-radius:3px;font-size:10px;font-weight:700;margin-left:4px;">'
        f'{cap_pct}%</span>' if cap_pct < 100 else ''
    )
    accent = '#f59e0b' if role_is_qa else '#3b82f6'
    pto_int = row.get('pto_days_int', 0)
    pto_label = f'{pto_int} PTO day' + ('s' if pto_int != 1 else '') if pto_int else 'no PTO'
    return (
        f'<div style="background:#fff;border:1px solid #e2e8f0;border-left:3px solid {accent};'
        f'border-radius:6px;padding:10px 12px;min-width:150px;flex:1;">'
        f'<div style="font-size:13px;font-weight:700;color:#0f172a;">{row["Person"]}{pct_badge}</div>'
        f'<div style="font-size:11px;color:#64748b;margin-top:2px;">'
        f'{row["Role"]} · {pto_label}</div>'
        f'<div style="font-size:11px;color:#64748b;margin-top:2px;">{eff_days:.1f} working days</div>'
        f'<div style="font-size:18px;font-weight:700;color:#0f172a;margin-top:4px;">{sp:.0f} SP</div>'
        f'</div>'
    )


def _wrap_capacity_download_html(target_version, today_iso, release_iso,
                                 velocity, team_working_days, projects,
                                 body_parts):
    """Compose a standalone HTML page for the Capacity download button.

    Reuses the inline-styled HTML chunks already rendered to Streamlit
    (kpi cards, capacity bars, pipeline blocks, person tiles, audit
    table) by collecting them in `body_parts`. Adds a dark gradient
    header similar to the Report tab and a tiny stylesheet for the
    audit table.
    """
    inner = '\n'.join(body_parts)
    header = (
        f'<div style="background:linear-gradient(135deg,{COLOR_REPORT_HEADER_BG},'
        f'{COLOR_REPORT_HEADER_BG2});color:#fff;padding:24px 28px;border-radius:12px;'
        f'margin-bottom:20px;">'
        f'<h1 style="font-size:24px;margin:0 0 6px;">{target_version} — Capacity snapshot</h1>'
        f'<div style="display:flex;gap:18px;color:#94a3b8;font-size:13px;flex-wrap:wrap;">'
        f'<span>Generated: {today_iso}</span>'
        f'<span>Release: {release_iso}</span>'
        f'<span>Working days: <strong style="color:#fff;">{team_working_days}</strong></span>'
        f'<span>Velocity: <strong style="color:#fff;">{velocity} SP/person/day</strong></span>'
        f'<span>Projects: <strong style="color:#fff;">{", ".join(projects) or "—"}</strong></span>'
        f'</div></div>'
    )
    return (
        '<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">'
        f'<title>{target_version} — Capacity snapshot</title>'
        '<style>'
        'body{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;'
        '   background:#f1f5f9;color:#0f172a;margin:0;padding:24px;line-height:1.45;}'
        'h2{font-size:16px;margin:18px 0 8px;color:#0f172a;}'
        '.cap-table{border-collapse:collapse;background:#fff;border-radius:6px;'
        '   overflow:hidden;font-size:13px;width:100%;box-shadow:0 1px 3px rgba(0,0,0,.06);}'
        '.cap-table th,.cap-table td{padding:6px 10px;text-align:left;'
        '   border-bottom:1px solid #e2e8f0;}'
        '.cap-table th{background:#f8fafc;color:#475569;text-transform:uppercase;'
        '   font-size:11px;letter-spacing:.04em;}'
        '.cap-table tr:last-child td{border-bottom:none;}'
        '.footer{color:#64748b;font-size:11px;margin-top:24px;text-align:center;}'
        '</style></head><body>'
        f'{header}{inner}'
        '<div class="footer">Generated by Release Ticket Viewer</div>'
        '</body></html>'
    )


def render_capacity_tab(hierarchy_data, jira_base_url, target_version):
    """QA + Dev capacity vs load for the selected Fix Version."""
    if not hierarchy_data:
        st.info("No hierarchy data to display.")
        return

    tickets = _capacity_collect_tickets(hierarchy_data)
    if not tickets:
        st.info("No work tickets found for capacity analysis.")
        return

    projects = sorted({t['project'] for t in tickets})

    # Reserve a slot at the top for the Download button so it appears
    # before the controls in the layout, but is filled in at the end of
    # the function once all sections have been rendered into _dl_parts.
    download_slot = st.empty()
    _dl_parts = []  # collected HTML chunks for the standalone download

    header_html = (
        f'<div style="background:linear-gradient(135deg,{COLOR_REPORT_HEADER_BG},{COLOR_REPORT_HEADER_BG2});'
        f'color:#fff;padding:20px 24px;border-radius:10px;margin-bottom:16px;">'
        f'<div style="font-size:20px;font-weight:700;">{target_version} — QA + Dev capacity</div>'
        f'<div style="font-size:13px;color:#94a3b8;margin-top:4px;">'
        f'Per-person PTO + local holidays → working days → SP capacity vs committed load. '
        f'Edit the roster below.'
        f'</div></div>'
    )
    st.markdown(header_html, unsafe_allow_html=True)
    _dl_parts.append(header_html)

    c1, c2 = st.columns(2)
    today = datetime.date.today()
    default_release = today + datetime.timedelta(days=37)
    with c1:
        release_date = st.date_input(
            "Release date", value=default_release, key='cap_release_date',
            help="Working days are counted from tomorrow up to (and including) this date."
        )
    with c2:
        velocity = st.number_input(
            "Velocity (SP / person / day)", min_value=1.0, max_value=20.0,
            value=5.0, step=0.5, key='cap_velocity',
            help="Conversion factor from working days to story-point capacity."
        )

    # Working day counting — no team-wide holidays; personal PTO only
    # (team members live in different countries with different calendars;
    # put country-specific holidays into each person's PTO days instead).
    holidays = set()
    start_date = today + datetime.timedelta(days=1)
    team_working_days = _working_days_between(start_date, release_date, holidays)

    # --- Roster editor ---
    # Seed the initial DataFrame ONCE. Do NOT reassign session_state on
    # every rerun with the editor's return value: st.data_editor stores
    # its own edit diffs under `key=` and re-applies them over the input
    # data on every rerun. Feeding the edited output back in as next-run
    # input double-applies the diff, which manifests as "the first field
    # edit reverts, the second one sticks". Fixed 2026-04-22.
    st.markdown("**Roster (edit to match current composition)**")
    if 'cap_roster' not in st.session_state:
        st.session_state['cap_roster'] = pd.DataFrame(_DEFAULT_ROSTER)
    roster_df = st.data_editor(
        st.session_state['cap_roster'],
        num_rows="dynamic",
        width='stretch',
        column_order=['Person', 'Role', 'Capacity %', 'PTO days'],
        column_config={
            'Role': st.column_config.SelectboxColumn(options=['QA', 'Dev', 'Doc'], required=True),
            'Capacity %': st.column_config.NumberColumn(min_value=0, max_value=100, step=25),
            'PTO days': st.column_config.NumberColumn(
                min_value=0, max_value=120, step=1,
                help=('Number of days off (PTO + personal/local holidays) '
                      'this person will take between today and release date.'),
            ),
        },
        key='cap_roster_editor',
    )

    # --- Load (from tickets, excluding completed work per role) ---
    # "Done" is role-specific. Dev is finished once a ticket reaches In QA
    # or Done. QA is finished only once a ticket reaches Done. Doc is
    # scoped to the PD project and uses raw status (Done / Resolved only)
    # because Ready to Merge still leaves doc updates in flight.
    def _is_doc_ticket(t):
        return t['project'] == _DOC_PROJECT

    def _is_doc_done(t):
        return (t['status'] or '').lower().strip() in _DOC_DONE_STATUSES

    total_qa_load   = sum(t['qa_sp']  for t in tickets if t['phase'] not in _QA_DONE_PHASES)
    total_dev_load  = sum(t['dev_sp'] for t in tickets if t['phase'] not in _DEV_DONE_PHASES)
    total_doc_load  = sum(t['total_sp'] for t in tickets if _is_doc_ticket(t) and not _is_doc_done(t))
    total_qa_done   = sum(t['qa_sp']  for t in tickets if t['phase'] in _QA_DONE_PHASES)
    total_dev_done  = sum(t['dev_sp'] for t in tickets if t['phase'] in _DEV_DONE_PHASES)
    total_doc_done  = sum(t['total_sp'] for t in tickets if _is_doc_ticket(t) and _is_doc_done(t))
    qa_active_tix   = [t for t in tickets if t['phase'] not in _QA_DONE_PHASES]
    total_tickets   = len(qa_active_tix)
    total_total_sp  = sum(t['total_sp'] for t in qa_active_tix)
    qa_done_count   = sum(1 for t in tickets if t['phase'] in _QA_DONE_PHASES)
    dev_done_count  = sum(1 for t in tickets if t['phase'] in _DEV_DONE_PHASES)

    # Load grouped by project (remaining and done, per role).
    by_team = {p: {'qa': 0, 'dev': 0, 'doc': 0,
                   'qa_done': 0, 'dev_done': 0, 'doc_done': 0, 'tix': 0}
               for p in projects}
    for t in tickets:
        p = t['project']
        if t['phase'] in _QA_DONE_PHASES:
            by_team[p]['qa_done'] += t['qa_sp']
        else:
            by_team[p]['qa']  += t['qa_sp']
            by_team[p]['tix'] += 1
        if t['phase'] in _DEV_DONE_PHASES:
            by_team[p]['dev_done'] += t['dev_sp']
        else:
            by_team[p]['dev'] += t['dev_sp']
        if _is_doc_ticket(t):
            if _is_doc_done(t):
                by_team[p]['doc_done'] += t['total_sp']
            else:
                by_team[p]['doc'] += t['total_sp']

    # --- Capacity (from roster) ---
    # PTO days is now a plain integer — number of days the person is out
    # between today and the release date. Effective days = (team working
    # days - PTO days) * Capacity%.
    def _pto_int(v):
        try:
            n = int(v)
        except (TypeError, ValueError):
            return 0
        return max(0, n)

    roster_rows = roster_df.to_dict('records') if roster_df is not None else []
    total_capacity_by_role = {'qa': 0.0, 'dev': 0.0, 'doc': 0.0}
    _ROLE_TO_KEY = {'QA': 'qa', 'DEV': 'dev', 'DOC': 'doc'}
    roster_augmented = []
    for row in roster_rows:
        if not row.get('Person') or not row.get('Role'):
            continue
        role = str(row.get('Role', 'QA')).upper()
        role_key = _ROLE_TO_KEY.get(role, 'qa')
        pto_days = _pto_int(row.get('PTO days', 0))
        person_working_days = max(0, team_working_days - pto_days)
        eff = person_working_days * (float(row.get('Capacity %', 100)) / 100)
        sp = eff * velocity
        total_capacity_by_role[role_key] += sp
        roster_augmented.append({
            **row,
            'velocity': velocity,
            'working_days_raw': person_working_days,
            'pto_days_int': pto_days,
            'effective_days': eff,
            'sp_capacity': sp,
        })


    # --- Top KPIs ---
    # Capacity is a single pool — people are no longer tagged to a team,
    # so anyone can theoretically work on any selected project.
    total_qa_cap = total_capacity_by_role['qa']
    total_dev_cap = total_capacity_by_role['dev']
    total_doc_cap = total_capacity_by_role['doc']

    def _util(load, cap):
        return (load / cap * 100) if cap else 0

    qa_load_sub = f"{total_tickets} open · {total_total_sp} total SP"
    if qa_done_count:
        qa_load_sub += f" · {qa_done_count} done"
    dev_load_sub = "excl. tickets past Code Review"
    if dev_done_count:
        dev_load_sub += f" · {dev_done_count} done"

    # Doc KPI shown only when PD work or Doc capacity is in scope —
    # otherwise the row stays at 5 cards.
    doc_in_scope = bool(total_doc_load or total_doc_done or total_doc_cap)
    doc_tix_open = sum(1 for t in tickets
                       if t['project'] == _DOC_PROJECT
                       and (t['status'] or '').lower().strip() not in _DOC_DONE_STATUSES)
    doc_done_count = sum(1 for t in tickets
                         if t['project'] == _DOC_PROJECT
                         and (t['status'] or '').lower().strip() in _DOC_DONE_STATUSES)
    doc_load_sub = f"{doc_tix_open} PD open · total SP"
    if doc_done_count:
        doc_load_sub += f" · {doc_done_count} done"

    kpi_html = [
        _capacity_kpi_card("Working days", f"{team_working_days}",
                           sub=f"→ {release_date.isoformat()}", color="#0f172a"),
        _capacity_kpi_card("QA load", f"{total_qa_load} SP",
                           sub=qa_load_sub, color="#d97706"),
        _capacity_kpi_card("QA capacity", f"{total_qa_cap:.0f} SP",
                           sub=f"{_util(total_qa_load, total_qa_cap):.0f}% utilized", color="#0ea5e9"),
        _capacity_kpi_card("Dev load", f"{total_dev_load} SP",
                           sub=dev_load_sub, color="#3b82f6"),
        _capacity_kpi_card("Dev capacity", f"{total_dev_cap:.0f} SP",
                           sub=f"{_util(total_dev_load, total_dev_cap):.0f}% utilized", color="#6366f1"),
    ]
    if doc_in_scope:
        kpi_html.extend([
            _capacity_kpi_card("Doc load", f"{total_doc_load} SP",
                               sub=doc_load_sub, color="#8b5cf6"),
            _capacity_kpi_card("Doc capacity", f"{total_doc_cap:.0f} SP",
                               sub=f"{_util(total_doc_load, total_doc_cap):.0f}% utilized",
                               color="#a855f7"),
        ])
    kpi_cols = st.columns(len(kpi_html))
    for col, html in zip(kpi_cols, kpi_html):
        with col:
            st.markdown(html, unsafe_allow_html=True)
    # Mirror the KPI row into the download HTML as a flex container.
    _dl_parts.append(
        '<div style="display:flex;gap:14px;flex-wrap:wrap;margin-bottom:18px;">'
        + ''.join(f'<div style="flex:1;min-width:170px;">{c}</div>' for c in kpi_html)
        + '</div>'
    )

    st.markdown("&nbsp;", unsafe_allow_html=True)

    # --- Overall capacity vs load ---
    st.markdown("### Capacity vs load")
    _dl_parts.append('<h2 style="margin:18px 0 8px;color:#0f172a;">Capacity vs load</h2>')
    total_tix = sum(v['tix'] for v in by_team.values())
    total_committed_sp = (total_qa_load + total_qa_done
                          + total_dev_load + total_dev_done)
    doc_row_html = ''
    # Only render the Doc row when there's either Doc work or Doc capacity
    # — otherwise it's just dead visual weight on non-PD releases.
    if total_doc_load or total_doc_done or total_doc_cap:
        doc_row_html = _capacity_util_bar(
            total_doc_done, total_doc_load, round(total_doc_cap),
            "Doc (PD only)", "#8b5cf6")
    capacity_block_html = (
        f'<div style="background:#f8fafc;border-left:4px solid #475569;'
        f'border-radius:6px;padding:12px 16px;margin:10px 0;">'
        f'<div style="font-size:15px;font-weight:700;color:#0f172a;">'
        f'{", ".join(projects) or "—"} '
        f'<span style="color:#64748b;font-weight:400;font-size:12px;">'
        f'· {total_tix} open tickets · {total_committed_sp} SP committed (QA+Dev)</span></div>'
        f'{_capacity_util_bar(total_qa_done,  total_qa_load,  round(total_qa_cap),  "QA",  "#f59e0b")}'
        f'{_capacity_util_bar(total_dev_done, total_dev_load, round(total_dev_cap), "Dev", "#3b82f6")}'
        f'{doc_row_html}'
        f'</div>'
    )
    st.markdown(capacity_block_html, unsafe_allow_html=True)
    _dl_parts.append(capacity_block_html)

    # --- Workflow pipeline (where is work right now) ---
    # Single bar per project using total_sp — same tickets, same metric,
    # totals balance by construction. The PD project uses its own Doc
    # workflow (Pre-Doc / In Doc / Done) since docs don't have a QA gate.
    st.markdown("### Workflow pipeline — where the work sits today")
    _dl_parts.append('<h2 style="margin:18px 0 8px;color:#0f172a;">Workflow pipeline — where the work sits today</h2>')

    def _phases_for_project(project):
        if project == _DOC_PROJECT:
            return _DOC_PIPELINE_PHASE_MAP, _DOC_PIPELINE_PHASE_ORDER
        return _PIPELINE_PHASE_MAP, _PIPELINE_PHASE_ORDER

    phases_seen = []  # ordered union of phases actually rendered, for the legend
    for team in projects:
        phase_map, phase_order = _phases_for_project(team)
        phase_sp = {p: 0 for p in phase_order}
        phase_tix = {p: 0 for p in phase_order}
        for t in tickets:
            if t['project'] != team:
                continue
            status_key = (t['status'] or '').lower().strip()
            phase = phase_map.get(status_key, phase_order[0])
            phase_sp[phase]  += t['total_sp']
            phase_tix[phase] += 1
        total_sp = sum(phase_sp.values())
        if total_sp == 0:
            continue
        total_tix = sum(phase_tix.values())
        for p in phase_order:
            if p not in phases_seen:
                phases_seen.append(p)
        team_block_html = (
            f'<div style="background:#f8fafc;border-radius:6px;'
            f'padding:10px 14px;margin:8px 0;">'
            f'<div style="font-size:13px;font-weight:700;color:#0f172a;margin-bottom:4px;">'
            f'{team} <span style="color:#64748b;font-weight:400;font-size:11px;">'
            f'· {total_tix} tickets · {total_sp} total SP</span></div>'
            f'{_capacity_phase_bar(phase_sp, "By SP", phase_order)}'
            f'</div>'
        )
        st.markdown(team_block_html, unsafe_allow_html=True)
        _dl_parts.append(team_block_html)

    # Phase legend — built from the phases actually rendered so the row
    # stays compact on single-project views.
    legend = ''.join(
        f'<span style="display:inline-flex;align-items:center;gap:6px;margin-right:14px;'
        f'font-size:12px;color:#475569;"><span style="width:12px;height:12px;'
        f'border-radius:3px;background:{_CAPACITY_PHASE_COLOR.get(p, "#64748b")};"></span>{p}</span>'
        for p in phases_seen
    )
    note_parts = []
    if any(p in phases_seen for p in ('Pre-Dev', 'In Dev', 'In QA')):
        note_parts.append('Dev is considered done from <b>In QA</b> onward; QA is done from <b>Done</b> onward.')
    if 'In Progress' in phases_seen:
        note_parts.append('Doc (PD) is done only from <b>Done/Resolved</b>; Ready to Merge still counts as in-progress.')
    legend_block_html = (
        f'<div style="margin-top:6px;">{legend}'
        f'<div style="margin-top:4px;font-size:11px;color:#64748b;">'
        f'{" ".join(note_parts)}'
        f'</div></div>'
    )
    st.markdown(legend_block_html, unsafe_allow_html=True)
    _dl_parts.append(legend_block_html)

    # --- Per-person tiles ---
    if roster_augmented:
        st.markdown("### Per-person capacity")
        _dl_parts.append('<h2 style="margin:18px 0 8px;color:#0f172a;">Per-person capacity</h2>')
        tiles = ''.join(
            _capacity_person_tile(r, r['working_days_raw'], r['Role'].upper() == 'QA')
            for r in roster_augmented
        )
        tiles_block_html = f'<div style="display:flex;flex-wrap:wrap;gap:10px;">{tiles}</div>'
        st.markdown(tiles_block_html, unsafe_allow_html=True)
        _dl_parts.append(tiles_block_html)

    # --- Raw capacity table (audit trail) ---
    cap_df = pd.DataFrame([{
        'Person': r['Person'], 'Role': r['Role'],
        'Cap %': r.get('Capacity %', 100),
        'PTO days': r.get('pto_days_int', 0),
        'Working days': r['working_days_raw'],
        'Effective days': round(r['effective_days'], 1),
        'SP capacity': round(r['sp_capacity']),
    } for r in roster_augmented])
    with st.expander("Show computed capacity table"):
        st.dataframe(cap_df, width='stretch', hide_index=True)
    # Always include the audit table in the downloaded report so the
    # standalone HTML is self-explanatory.
    _dl_parts.append('<h2 style="margin:18px 0 8px;color:#0f172a;">Computed capacity table</h2>')
    _dl_parts.append(
        cap_df.to_html(index=False, classes='cap-table', border=0)
    )

    # --- Build standalone HTML and fill the download slot at the top ---
    today_iso = datetime.date.today().isoformat()
    safe_version = re.sub(r'[^\w\-.]', '_', str(target_version))
    full_html = _wrap_capacity_download_html(
        target_version=target_version,
        today_iso=today_iso,
        release_iso=release_date.isoformat(),
        velocity=velocity,
        team_working_days=team_working_days,
        projects=projects,
        body_parts=_dl_parts,
    )
    download_slot.download_button(
        label="Download Capacity Report (HTML)",
        data=full_html,
        file_name=f"{safe_version}_Capacity_{today_iso}.html",
        mime="text/html",
        key='cap_download_btn',
    )


# ---------------- Scope Changes Tab ----------------

def _scope_status_class(status):
    """Map a status name to a CSS class — mirror the existing report
    badge palette so the tab feels consistent with the others."""
    s = (status or '').lower().strip()
    if s in ('done', 'resolved', 'closed'):
        return 'st-done'
    if s in ('test', 'ready for test', 'uat'):
        return 'st-test'
    if s in ('backlog', 'discovery', 'ready to size', 'conditioning', 'to do', 'open'):
        return 'st-not-started'
    return 'st-in-progress'  # development, code review, ready to merge, in progress, review


_SCOPE_BADGE_CSS = """
<style>
  .scope-badge { display:inline-block; padding:1px 7px; border-radius:999px;
    font-size:.65rem; font-weight:700; text-transform:uppercase; }
  .scope-badge.st-done { background:#15803d; color:#dcfce7; }
  .scope-badge.st-test { background:#a16207; color:#fef3c7; }
  .scope-badge.st-not-started { background:#475569; color:#e2e8f0; }
  .scope-badge.st-in-progress { background:#0369a1; color:#e0f2fe; }
</style>
"""


def _build_scope_changes_html(target_version, since_date_iso, rows,
                              project_keys, jira_base_url):
    """Produce a self-contained HTML report for the download button."""
    today_iso = datetime.date.today().isoformat()

    adders = {}
    for r in rows:
        adders[r['by']] = adders.get(r['by'], 0) + 1
    top_adders = sorted(adders.items(), key=lambda kv: kv[1], reverse=True)
    adder_html = ''.join(
        f'<li><b>{html_escape(name)}</b> — {n}</li>' for name, n in top_adders
    ) or '<li><i>none</i></li>'

    body_rows = ''
    for r in rows:
        body_rows += (
            f'<tr>'
            f'<td><a href="{jira_base_url.rstrip("/")}/browse/{html_escape(r["key"])}" target="_blank">{html_escape(r["key"])}</a></td>'
            f'<td class="num">{html_escape(r["when"].strftime("%Y-%m-%d %H:%M"))}</td>'
            f'<td>{html_escape(r["by"])}</td>'
            f'<td>{html_escape(r["type"])}</td>'
            f'<td><span class="scope-badge {_scope_status_class(r["status"])}">{html_escape(r["status"])}</span></td>'
            f'<td>{html_escape(r["priority"])}</td>'
            f'<td>{html_escape(r["assignee"])}</td>'
            f'<td>{html_escape(r["summary"])}</td>'
            f'</tr>'
        )

    proj_str = ', '.join(project_keys) or '—'
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8">
<title>{html_escape(target_version)} — Scope additions since {since_date_iso}</title>
<style>
  body {{ font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
    background:#0a0e14; color:#e6e6e6; margin:0; padding:1.5rem; line-height:1.45; font-size:14px; }}
  h1 {{ margin:0 0 .25rem; color:#fff; font-size:1.4rem; }}
  .meta {{ color:#64748b; font-size:.85rem; margin-bottom:1rem; }}
  .summary {{ display:grid; grid-template-columns:1fr 2fr; gap:1rem; margin-bottom:1rem; }}
  .card {{ background:#1a212b; border:1px solid #2a3340; border-radius:8px; padding:1rem 1.2rem; }}
  .card h2 {{ font-size:.78rem; color:#94a3b8; text-transform:uppercase; letter-spacing:.06em; margin:0 0 .6rem; }}
  .big {{ font-size:2rem; font-weight:700; color:#fff; line-height:1; }}
  ul {{ margin:0; padding-left:1.1rem; color:#cbd5e1; font-size:.9rem; }}
  table {{ width:100%; border-collapse:collapse; background:#1a212b; border-radius:8px; overflow:hidden; }}
  th, td {{ padding:.5rem .65rem; border-bottom:1px solid #2a3340; text-align:left; font-size:.83rem; vertical-align:top; }}
  th {{ background:#222b38; color:#94a3b8; text-transform:uppercase; font-size:.7rem; letter-spacing:.04em; }}
  td.num {{ font-variant-numeric:tabular-nums; white-space:nowrap; color:#cbd5e1; }}
  a {{ color:#7dd3fc; text-decoration:none; font-weight:600; }}
  a:hover {{ text-decoration:underline; }}
  .scope-badge {{ display:inline-block; padding:1px 7px; border-radius:999px; font-size:.65rem; font-weight:700; text-transform:uppercase; }}
  .scope-badge.st-done {{ background:#15803d; color:#dcfce7; }}
  .scope-badge.st-test {{ background:#a16207; color:#fef3c7; }}
  .scope-badge.st-not-started {{ background:#475569; color:#e2e8f0; }}
  .scope-badge.st-in-progress {{ background:#0369a1; color:#e0f2fe; }}
  .footer {{ color:#475569; font-size:.7rem; margin-top:1.5rem; text-align:center; }}
</style></head>
<body>
<h1>{html_escape(target_version)} — Scope additions since {since_date_iso}</h1>
<div class="meta">
  Generated {today_iso} · Projects: {html_escape(proj_str)} · {len(rows)} tickets ·
  Source: per-ticket changelog (<code>field == "Fix Version"</code>, <code>toString</code> contains the release name)
</div>
<div class="summary">
  <div class="card">
    <h2>Total scope additions</h2>
    <div class="big">{len(rows)}</div>
    <div style="color:#64748b;font-size:.78rem;margin-top:.4rem;">since {since_date_iso}</div>
  </div>
  <div class="card">
    <h2>Top adders</h2>
    <ul>{adder_html}</ul>
  </div>
</div>
<table>
<thead><tr>
  <th>Key</th><th>When (added)</th><th>By</th><th>Type</th><th>Status</th>
  <th>Priority</th><th>Assignee</th><th>Summary</th>
</tr></thead>
<tbody>{body_rows}</tbody></table>
<div class="footer">Generated by Release Ticket Viewer</div>
</body></html>
"""


def html_escape(s):
    """Local html-escape that keeps the import surface small (no `import html`
    elsewhere in this file). None becomes empty string."""
    if s is None:
        return ''
    return (str(s).replace('&', '&amp;').replace('<', '&lt;')
                  .replace('>', '&gt;').replace('"', '&quot;'))


def render_scope_changes_tab(jira_base_url, target_version, project_keys):
    """Show tickets whose Fix Version was changed to include the
    selected version on or after a chosen cutoff date.

    The data comes from per-ticket changelog inspection. Requires a manual
    Run click — fetch is paid: bulk search /jql with `expand=changelog`,
    plus per-ticket changelog fallback for tickets with very long histories.
    """
    if not project_keys or not target_version:
        st.info("Pick a project and Fix Version in the sidebar first.")
        return

    st.markdown(_SCOPE_BADGE_CSS, unsafe_allow_html=True)
    st.markdown(
        f'<div style="background:linear-gradient(135deg,{COLOR_REPORT_HEADER_BG},{COLOR_REPORT_HEADER_BG2});'
        f'color:#fff;padding:20px 24px;border-radius:10px;margin-bottom:16px;">'
        f'<div style="font-size:20px;font-weight:700;">{html_escape(target_version)} — Scope changes</div>'
        f'<div style="font-size:13px;color:#94a3b8;margin-top:4px;">'
        f'Tickets where the Fix Version field was changed to include '
        f'<b>{html_escape(target_version)}</b> on or after the cutoff. '
        f'Computed from per-ticket changelog history.'
        f'</div></div>',
        unsafe_allow_html=True,
    )

    today = datetime.date.today()
    c1, c2, c3 = st.columns([2, 1.5, 1])
    with c1:
        preset = st.radio(
            "Window", ["Last 7 days", "Last 14 days", "Last 30 days", "Custom"],
            index=0, horizontal=True, key='scope_preset',
            label_visibility='collapsed',
        )
    with c2:
        days_default = {'Last 7 days': 7, 'Last 14 days': 14, 'Last 30 days': 30}.get(preset, 7)
        if preset == 'Custom':
            since_date = st.date_input(
                "Since",
                value=today - datetime.timedelta(days=days_default),
                key='scope_since',
            )
        else:
            since_date = today - datetime.timedelta(days=days_default)
            st.markdown(
                f'<div style="padding:.4rem 0;color:#cbd5e1;font-size:.88rem;">'
                f'Since <b>{since_date.isoformat()}</b></div>',
                unsafe_allow_html=True,
            )
    with c3:
        run_clicked = st.button("Run", type='primary', key='scope_run',
                                use_container_width=True)

    cache_key = f'scope_changes::{"_".join(sorted(project_keys))}::{target_version}::{since_date.isoformat()}'

    if run_clicked or cache_key in st.session_state:
        if cache_key not in st.session_state or run_clicked:
            with st.spinner(
                f"Walking changelogs for {len(project_keys)} project(s) — this can take a few seconds…"
            ):
                client = st.session_state.get('jira')
                if client is None:
                    st.error("Jira connection not available.")
                    return
                try:
                    rows = get_fix_version_additions(
                        client, project_keys, target_version, since_date
                    )
                except Exception as e:
                    st.error(f"Query failed: {e}")
                    return
                st.session_state[cache_key] = rows
        rows = st.session_state[cache_key]
    else:
        st.info("Pick a window and click **Run** to fetch scope changes from Jira.")
        return

    if not rows:
        st.success(f"No new scope additions since {since_date.isoformat()}.")
        return

    # --- Summary cards ---
    adders = {}
    for r in rows:
        adders[r['by']] = adders.get(r['by'], 0) + 1
    top_adders = sorted(adders.items(), key=lambda kv: kv[1], reverse=True)[:8]

    k1, k2 = st.columns([1, 2])
    with k1:
        st.markdown(
            f'<div style="background:#fff;border-radius:10px;padding:16px 20px;'
            f'box-shadow:0 1px 3px rgba(0,0,0,0.08);text-align:center;">'
            f'<div style="font-size:32px;font-weight:700;color:#0f172a;line-height:1;">{len(rows)}</div>'
            f'<div style="font-size:12px;color:#64748b;margin-top:6px;text-transform:uppercase;letter-spacing:.04em;">tickets added to scope</div>'
            f'<div style="font-size:11px;color:#94a3b8;margin-top:4px;">since {since_date.isoformat()}</div>'
            f'</div>',
            unsafe_allow_html=True,
        )
    with k2:
        adder_lis = ''.join(
            f'<li><b>{html_escape(n)}</b> — {c}</li>' for n, c in top_adders
        )
        st.markdown(
            f'<div style="background:#fff;border-radius:10px;padding:16px 20px;'
            f'box-shadow:0 1px 3px rgba(0,0,0,0.08);">'
            f'<div style="font-size:12px;color:#64748b;text-transform:uppercase;letter-spacing:.04em;margin-bottom:.4rem;">Top adders</div>'
            f'<ul style="margin:0;padding-left:1.2rem;color:#0f172a;font-size:.9rem;line-height:1.6;">'
            f'{adder_lis or "<li><i>none</i></li>"}'
            f'</ul></div>',
            unsafe_allow_html=True,
        )

    # --- Downloads ---
    today_iso = datetime.date.today().isoformat()
    safe_version = re.sub(r'[^\w\-.]', '_', str(target_version))
    csv_io = io.StringIO()
    writer = csv.writer(csv_io)
    writer.writerow(['Key', 'When', 'By', 'Type', 'Status', 'Priority',
                     'Assignee', 'From', 'To', 'Summary', 'URL'])
    for r in rows:
        writer.writerow([
            r['key'], r['when'].strftime('%Y-%m-%d %H:%M'), r['by'],
            r['type'], r['status'], r['priority'], r['assignee'],
            r['from_str'], r['to_str'], r['summary'],
            f'{jira_base_url.rstrip("/")}/browse/{r["key"]}',
        ])
    html_doc = _build_scope_changes_html(
        target_version, since_date.isoformat(), rows,
        project_keys, jira_base_url,
    )

    d1, d2, _ = st.columns([1, 1, 4])
    with d1:
        st.download_button(
            "Download CSV", data=csv_io.getvalue().encode('utf-8'),
            file_name=f'{safe_version}_Scope_Additions_{today_iso}.csv',
            mime='text/csv', key='scope_dl_csv', use_container_width=True,
        )
    with d2:
        st.download_button(
            "Download HTML", data=html_doc,
            file_name=f'{safe_version}_Scope_Additions_{today_iso}.html',
            mime='text/html', key='scope_dl_html', use_container_width=True,
        )

    # --- Table ---
    table_rows = ''
    for r in rows:
        table_rows += (
            f'<tr>'
            f'<td><a href="{jira_base_url.rstrip("/")}/browse/{html_escape(r["key"])}" target="_blank">{html_escape(r["key"])}</a></td>'
            f'<td>{html_escape(r["when"].strftime("%Y-%m-%d %H:%M"))}</td>'
            f'<td>{html_escape(r["by"])}</td>'
            f'<td>{html_escape(r["type"])}</td>'
            f'<td><span class="scope-badge {_scope_status_class(r["status"])}">{html_escape(r["status"])}</span></td>'
            f'<td>{html_escape(r["priority"])}</td>'
            f'<td>{html_escape(r["assignee"])}</td>'
            f'<td>{html_escape(r["summary"])}</td>'
            f'</tr>'
        )
    st.markdown(
        '<style>'
        '.scope-table{width:100%;border-collapse:collapse;font-size:13px;'
        '   background:#fff;border:1px solid #e2e8f0;border-radius:6px;overflow:hidden;}'
        '.scope-table th,.scope-table td{padding:.4rem .6rem;border-bottom:1px solid #e2e8f0;text-align:left;vertical-align:top;}'
        '.scope-table th{background:#f8fafc;color:#475569;text-transform:uppercase;font-size:11px;letter-spacing:.04em;}'
        '.scope-table tr:last-child td{border-bottom:none;}'
        '.scope-table a{color:#0369a1;font-weight:600;text-decoration:none;}'
        '</style>'
        '<table class="scope-table"><thead><tr>'
        '<th>Key</th><th>Added</th><th>By</th><th>Type</th><th>Status</th>'
        '<th>Priority</th><th>Assignee</th><th>Summary</th>'
        '</tr></thead><tbody>'
        f'{table_rows}'
        '</tbody></table>',
        unsafe_allow_html=True,
    )
