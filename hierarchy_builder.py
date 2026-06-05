"""
Hierarchy data retrieval and assembly.

Bottom-up traversal logic that builds the Initiative -> Parent Epic -> Work Epic -> Work Ticket tree.
All issue data is plain dicts from the Jira REST API v3 JSON responses.
"""

from jira_client import (
    get_issue_with_links,
    FIELD_FIX_VERSIONS,
    FIELD_STORY_POINTS_TOTAL,
    FIELD_STORY_POINTS_TEST,
    FIELD_STORY_POINTS_DEV,
    FIELD_EPIC_LINK,
    FIELD_SPRINT
)


def _extract_fix_versions(issue):
    """Extract Fix Version values from an issue dict as a list of strings.

    `fixVersions` is the standard Jira system field: a list of version objects
    each carrying a `name`. Handles the list, a lone dict, or a bare string.
    """
    fields = issue.get('fields', {})
    fv_field = fields.get(FIELD_FIX_VERSIONS)
    if not fv_field:
        return []
    if isinstance(fv_field, list):
        result = []
        for v in fv_field:
            if isinstance(v, dict):
                result.append(v.get('name', str(v)))
            else:
                result.append(str(v))
        return result
    if isinstance(fv_field, dict):
        return [fv_field.get('name', str(fv_field))]
    return [str(fv_field)]


def _extract_issue_info(issue):
    """Extract common issue info from a Jira API dict into a plain dict."""
    fields = issue.get('fields', {})

    assignee = None
    assignee_field = fields.get('assignee')
    if assignee_field and isinstance(assignee_field, dict):
        assignee = assignee_field.get('displayName')

    story_points = fields.get(FIELD_STORY_POINTS_TOTAL)
    qa_sp = fields.get(FIELD_STORY_POINTS_TEST)
    dev_sp = fields.get(FIELD_STORY_POINTS_DEV)

    status_obj = fields.get('status', {})
    status_name = status_obj.get('name', 'Unknown') if isinstance(status_obj, dict) else str(status_obj)

    type_obj = fields.get('issuetype', {})
    type_name = type_obj.get('name', 'Unknown') if isinstance(type_obj, dict) else str(type_obj)

    # Extract Priority (e.g. "P3" from "P3 (P3 - Medium)")
    priority_field = fields.get('priority')
    priority = 'Unset'
    if priority_field and isinstance(priority_field, dict):
        pname = priority_field.get('name', '')
        if pname:
            priority = pname.split(' ')[0].split('(')[0].strip() or pname
    elif priority_field and isinstance(priority_field, str):
        priority = priority_field.split(' ')[0].split('(')[0].strip() or priority_field

    # Extract Sprint values (list of simple strings)
    sprint_field = fields.get(FIELD_SPRINT)
    sprints = []
    if sprint_field:
        if isinstance(sprint_field, list):
            for s in sprint_field:
                if isinstance(s, str):
                    sprints.append(s)
                elif isinstance(s, dict):
                    sprints.append(s.get('name', str(s)))
                else:
                    sprints.append(str(s))
        elif isinstance(sprint_field, str):
            sprints.append(sprint_field)
        else:
            sprints.append(str(sprint_field))

    return {
        'key': issue.get('key', 'UNKNOWN'),
        'summary': fields.get('summary', ''),
        'status': status_name,
        'type': type_name,
        'assignee': assignee,
        'story_points': story_points,
        'qa_sp': qa_sp,
        'dev_sp': dev_sp,
        'fix_versions': _extract_fix_versions(issue),
        'sprints': sprints,
        'priority': priority,
    }


def _get_parent_epic_key(work_ticket):
    """Get the parent Work Epic key from a Work Ticket dict.

    Checks the parent field first, then falls back to Epic Link.
    """
    fields = work_ticket.get('fields', {})

    # Check parent field
    parent = fields.get('parent')
    if parent and isinstance(parent, dict):
        return parent.get('key')

    # Fall back to Epic Link
    epic_link = fields.get(FIELD_EPIC_LINK)
    if epic_link:
        if isinstance(epic_link, dict):
            return epic_link.get('key', str(epic_link))
        return str(epic_link)

    return None


def _find_created_by_links(issue):
    """Find issues that 'created' this issue via issue links.

    Returns a list of issue keys that created this issue.
    The semantic is: the linked issue [created] this issue.
    """
    creators = []
    fields = issue.get('fields', {})
    issuelinks = fields.get('issuelinks', [])

    if not issuelinks:
        return creators

    for link in issuelinks:
        link_type = link.get('type', {})
        link_type_name = link_type.get('name', '').lower()
        link_type_inward = link_type.get('inward', '').lower()
        link_type_outward = link_type.get('outward', '').lower()

        # Check inward links: the inward issue "created" this issue
        inward_issue = link.get('inwardIssue')
        if inward_issue and ('creat' in link_type_name or 'creat' in link_type_inward):
            creators.append(inward_issue.get('key'))

        # Also check outward: this issue was "created by" the outward issue
        outward_issue = link.get('outwardIssue')
        if outward_issue and ('creat' in link_type_name or 'creat' in link_type_outward):
            creators.append(outward_issue.get('key'))

    return [c for c in creators if c]


def build_hierarchy(client, work_tickets, progress_callback=None):
    """Build the full hierarchy from Work Tickets up to Initiatives.

    Args:
        client: JiraClient instance
        work_tickets: List of issue dicts (Work Tickets) from search_jql
        progress_callback: Optional callable(message) for progress updates

    Returns:
        dict: Nested hierarchy structure:
        {
            initiative_key: {
                'info': {...},
                'parent_epics': {
                    parent_epic_key: {
                        'info': {...},
                        'work_epics': {
                            work_epic_key: {
                                'info': {...},
                                'work_tickets': [{'info': {...}}, ...]
                            }
                        }
                    }
                }
            }
        }
    """
    if progress_callback:
        progress_callback(f"Processing {len(work_tickets)} work tickets...")

    # Step 1: Group Work Tickets by their parent Work Epic
    work_epic_keys = set()
    ticket_to_epic = {}

    for ticket in work_tickets:
        ticket_key = ticket.get('key')
        epic_key = _get_parent_epic_key(ticket)
        if epic_key:
            work_epic_keys.add(epic_key)
            ticket_to_epic[ticket_key] = epic_key

    # Step 2: Fetch Work Epics and find their Parent Epics
    if progress_callback:
        progress_callback(f"Fetching {len(work_epic_keys)} Work Epics...")

    work_epics = {}
    parent_epic_keys = set()
    epic_to_parent = {}

    for epic_key in work_epic_keys:
        try:
            epic_issue = get_issue_with_links(client, epic_key)
            work_epics[epic_key] = epic_issue
            creators = _find_created_by_links(epic_issue)
            for creator_key in creators:
                parent_epic_keys.add(creator_key)
                epic_to_parent[epic_key] = creator_key
                break  # Take the first creator as the Parent Epic
        except Exception:
            continue

    # Step 3: Fetch Parent Epics and find their Initiatives
    if progress_callback:
        progress_callback(f"Fetching {len(parent_epic_keys)} Parent Epics...")

    parent_epics = {}
    initiative_keys = set()
    parent_to_initiative = {}

    for pe_key in parent_epic_keys:
        try:
            pe_issue = get_issue_with_links(client, pe_key)
            parent_epics[pe_key] = pe_issue
            creators = _find_created_by_links(pe_issue)
            for creator_key in creators:
                initiative_keys.add(creator_key)
                parent_to_initiative[pe_key] = creator_key
                break  # Take the first creator as the Initiative
        except Exception:
            continue

    # Step 4: Fetch Initiatives
    if progress_callback:
        progress_callback(f"Fetching {len(initiative_keys)} Initiatives...")

    initiatives = {}
    for init_key in initiative_keys:
        try:
            init_issue = get_issue_with_links(client, init_key)
            initiatives[init_key] = init_issue
        except Exception:
            continue

    # Step 5: Assemble the hierarchy
    if progress_callback:
        progress_callback("Assembling hierarchy...")

    hierarchy = {}

    for ticket in work_tickets:
        ticket_key = ticket.get('key')
        ticket_info = _extract_issue_info(ticket)
        epic_key = ticket_to_epic.get(ticket_key)

        if not epic_key or epic_key not in work_epics:
            _ensure_unlinked_bucket(hierarchy)
            _ensure_unlinked_parent_epic(hierarchy)
            _ensure_unlinked_work_epic(hierarchy, epic_key or 'NO_EPIC')
            hierarchy['_UNLINKED_']['parent_epics']['_UNLINKED_PE_']['work_epics'].setdefault(
                epic_key or 'NO_EPIC', {
                    'info': {'key': epic_key or 'NO_EPIC', 'summary': 'Unknown Work Epic',
                             'status': 'Unknown', 'type': 'Epic', 'assignee': None,
                             'story_points': None, 'fix_versions': []},
                    'work_tickets': []
                }
            )['work_tickets'].append({'info': ticket_info})
            continue

        pe_key = epic_to_parent.get(epic_key)
        init_key = parent_to_initiative.get(pe_key) if pe_key else None

        # Resolve Initiative
        actual_init_key = init_key if init_key and init_key in initiatives else '_UNLINKED_'
        if actual_init_key == '_UNLINKED_':
            _ensure_unlinked_bucket(hierarchy)
        elif actual_init_key not in hierarchy:
            hierarchy[actual_init_key] = {
                'info': _extract_issue_info(initiatives[actual_init_key]),
                'parent_epics': {}
            }

        # Resolve Parent Epic
        actual_pe_key = pe_key if pe_key and pe_key in parent_epics else '_UNLINKED_PE_'
        init_node = hierarchy[actual_init_key]
        if actual_pe_key == '_UNLINKED_PE_':
            _ensure_unlinked_parent_epic_in(init_node)
        elif actual_pe_key not in init_node['parent_epics']:
            init_node['parent_epics'][actual_pe_key] = {
                'info': _extract_issue_info(parent_epics[actual_pe_key]),
                'work_epics': {}
            }

        # Resolve Work Epic
        pe_node = init_node['parent_epics'][actual_pe_key]
        if epic_key not in pe_node['work_epics']:
            pe_node['work_epics'][epic_key] = {
                'info': _extract_issue_info(work_epics[epic_key]),
                'work_tickets': []
            }

        pe_node['work_epics'][epic_key]['work_tickets'].append({'info': ticket_info})

    return hierarchy


def _ensure_unlinked_bucket(hierarchy):
    """Ensure the _UNLINKED_ initiative bucket exists."""
    if '_UNLINKED_' not in hierarchy:
        hierarchy['_UNLINKED_'] = {
            'info': {
                'key': '_UNLINKED_',
                'summary': 'Unlinked Items (no Initiative found)',
                'status': 'N/A',
                'type': 'Initiative',
                'assignee': None,
                'story_points': None,
                'fix_versions': [],
            },
            'parent_epics': {}
        }


def _ensure_unlinked_parent_epic(hierarchy):
    """Ensure the _UNLINKED_PE_ parent epic bucket exists under _UNLINKED_."""
    _ensure_unlinked_parent_epic_in(hierarchy['_UNLINKED_'])


def _ensure_unlinked_parent_epic_in(init_node):
    """Ensure the _UNLINKED_PE_ parent epic bucket exists under a given initiative node."""
    if '_UNLINKED_PE_' not in init_node['parent_epics']:
        init_node['parent_epics']['_UNLINKED_PE_'] = {
            'info': {
                'key': '_UNLINKED_PE_',
                'summary': 'Unlinked Items (no Parent Epic found)',
                'status': 'N/A',
                'type': 'Epic',
                'assignee': None,
                'story_points': None,
                'fix_versions': [],
            },
            'work_epics': {}
        }


def _ensure_unlinked_work_epic(hierarchy, epic_key):
    """Ensure an unlinked work epic bucket exists."""
    pe_node = hierarchy['_UNLINKED_']['parent_epics']['_UNLINKED_PE_']
    if epic_key not in pe_node['work_epics']:
        pe_node['work_epics'][epic_key] = {
            'info': {
                'key': epic_key,
                'summary': 'Unknown Work Epic',
                'status': 'Unknown',
                'type': 'Epic',
                'assignee': None,
                'story_points': None,
                'fix_versions': [],
            },
            'work_tickets': []
        }
