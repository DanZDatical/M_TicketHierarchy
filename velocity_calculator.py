"""
Velocity math for the Projection tab.

Pure functions that take already-fetched issue dicts plus a sprint-range list
and return velocity metrics (tickets/sprint and story-points/sprint).

Attribution rule (per spec 06, Q3-B):
    A closed ticket is attributed to the LAST sprint in its Sprint field that
    is also in the selected sprint_names range. Tickets whose Sprint field has
    no overlap with the range are dropped (defensive guard — the caller's JQL
    should already exclude them).

Null story points are treated as 0 in the attributed-points sum.
"""

from jira_client import FIELD_STORY_POINTS_TOTAL, FIELD_SPRINT


def _extract_sprint_names(sprint_field):
    """Return a list of sprint name strings from Jira's sprint field value.

    The Jira Sprint field can come back as a list of strings, a list of dicts,
    a single string, or None. Mirrors the extraction in hierarchy_builder.
    """
    if not sprint_field:
        return []
    if isinstance(sprint_field, list):
        names = []
        for s in sprint_field:
            if isinstance(s, str):
                names.append(s)
            elif isinstance(s, dict):
                names.append(s.get('name', str(s)))
            else:
                names.append(str(s))
        return names
    if isinstance(sprint_field, str):
        return [sprint_field]
    return [str(sprint_field)]


def _attribution_sprint(sprint_names_on_ticket, range_names_set):
    """Return the last sprint name on the ticket that is within the range.

    Walks the ticket's sprint list backwards and returns the first hit. Returns
    None when no sprint on the ticket overlaps the range.
    """
    for name in reversed(sprint_names_on_ticket):
        if name in range_names_set:
            return name
    return None


def calculate_velocity(closed_issues, sprint_names):
    """Compute tickets-per-sprint and points-per-sprint velocities.

    Args:
        closed_issues: list of Jira issue dicts (as returned by search_jql).
        sprint_names: inclusive list of sprint names defining the velocity range.

    Returns:
        Dict with keys:
            - ticket_velocity: float tickets/sprint
            - point_velocity: float points/sprint
            - sprint_count: int, len(sprint_names)
            - attributed_tickets: int
            - attributed_points: float
    """
    sprint_count = len(sprint_names)
    range_set = set(sprint_names)

    attributed_tickets = 0
    attributed_points = 0.0

    for issue in closed_issues or []:
        fields = issue.get('fields', {}) if isinstance(issue, dict) else {}
        ticket_sprints = _extract_sprint_names(fields.get(FIELD_SPRINT))
        if _attribution_sprint(ticket_sprints, range_set) is None:
            continue

        attributed_tickets += 1

        sp = fields.get(FIELD_STORY_POINTS_TOTAL)
        if sp is None:
            sp = 0
        try:
            attributed_points += float(sp)
        except (TypeError, ValueError):
            # Malformed story-point value — treat as 0 rather than crash.
            pass

    if sprint_count > 0:
        ticket_velocity = attributed_tickets / sprint_count
        point_velocity = attributed_points / sprint_count
    else:
        ticket_velocity = 0.0
        point_velocity = 0.0

    return {
        'ticket_velocity': ticket_velocity,
        'point_velocity': point_velocity,
        'sprint_count': sprint_count,
        'attributed_tickets': attributed_tickets,
        'attributed_points': attributed_points,
    }
