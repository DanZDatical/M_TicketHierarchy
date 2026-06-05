"""
Jira connection and API wrapper.
Handles config loading, authentication, and all Jira REST API v3 calls.

Uses requests directly against current (non-deprecated) Jira Cloud REST API v3 endpoints:
- POST /rest/api/3/search/jql (token-based pagination)
- GET /rest/api/3/project
- GET /rest/api/3/issue/{issueIdOrKey}
"""

import re
from pathlib import Path
import requests
from requests.auth import HTTPBasicAuth


# Field IDs (from INT_custom_fields.md)
# Fix Version is the standard Jira *system* field `fixVersions` (a list of
# version objects). It is present and identically named across every project
# (INT, SECURE, PD, DAT, TECHOPS, NTT, ERQ, ...), so no per-project mapping is
# needed. In JQL it is queried with the singular keyword `fixVersion`.
FIELD_FIX_VERSIONS = 'fixVersions'
FIELD_STORY_POINTS_TOTAL = 'customfield_10004'
FIELD_STORY_POINTS_TEST = 'customfield_11102'   # QA SP
FIELD_STORY_POINTS_DEV = 'customfield_11103'    # Dev SP
FIELD_EPIC_LINK = 'customfield_10200'
FIELD_SPRINT = 'customfield_10007'

# Projection tab: earliest sprint createdDate eligible for the velocity dropdowns.
SPRINT_MIN_CREATED_DATE = '2025-07-01'


def _sprint_sort_key(name):
    """Sort key that groups sprints by their name preamble, then by number.

    Splits the name around its LAST integer run:
        "INT Sprint 42" -> preamble="INT Sprint ", number=42, suffix=""
    Sprints sharing a preamble stay together in the sorted list, ordered by
    their numeric suffix. Names with no digits sort after all numeric sprints
    alphabetically.
    """
    runs = list(re.finditer(r'\d+', name or ''))
    if runs:
        last = runs[-1]
        preamble = (name or '')[:last.start()]
        suffix = (name or '')[last.end():]
        return (0, preamble.lower(), suffix.lower(), int(last.group()), name)
    return (1, (name or '').lower(), '', 0, name or '')


def load_config(config_path='config.properties'):
    """Load configuration from properties file.

    Returns a dict with keys: jira.url, jira.token, jira.email
    Raises FileNotFoundError if config file is missing.
    Raises ValueError if required keys are empty.
    """
    config = {}
    config_file = Path(config_path)

    if not config_file.exists():
        raise FileNotFoundError(
            f"Configuration file not found: {config_path}\n"
            "Please create a config.properties file from config.properties.template."
        )

    with open(config_file, 'r') as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith('#'):
                if '=' in line:
                    key, value = line.split('=', 1)
                    config[key.strip()] = value.strip()

    required_keys = ['jira.url', 'jira.token', 'jira.email']
    missing_keys = [key for key in required_keys if not config.get(key)]

    if missing_keys:
        raise ValueError(
            f"Missing required configuration keys: {', '.join(missing_keys)}\n"
            "Please fill in all required values in config.properties."
        )

    return config


class JiraClient:
    """Jira REST API v3 client using current (non-deprecated) endpoints."""

    def __init__(self, config):
        self.base_url = config['jira.url'].rstrip('/')
        self.auth = HTTPBasicAuth(config['jira.email'], config['jira.token'])
        self.headers = {
            'Accept': 'application/json',
            'Content-Type': 'application/json'
        }

    def _get(self, path, params=None):
        """Make a GET request to the Jira REST API v3."""
        url = f"{self.base_url}/rest/api/3/{path}"
        resp = requests.get(url, headers=self.headers, auth=self.auth, params=params)
        resp.raise_for_status()
        return resp.json()

    def _get_agile(self, path, params=None):
        """Make a GET request to the Jira Agile REST API 1.0."""
        url = f"{self.base_url}/rest/agile/1.0/{path}"
        resp = requests.get(url, headers=self.headers, auth=self.auth, params=params)
        resp.raise_for_status()
        return resp.json()

    def _post(self, path, json_body):
        """Make a POST request to the Jira REST API v3."""
        url = f"{self.base_url}/rest/api/3/{path}"
        resp = requests.post(url, headers=self.headers, auth=self.auth, json=json_body)
        resp.raise_for_status()
        return resp.json()

    def search_jql(self, jql, fields=None, max_results=100, expand=None):
        """Search issues using POST /rest/api/3/search/jql with token-based pagination.

        `expand` accepts a single string (e.g. "changelog") — the API
        rejects list values for this field. None skips expansion.

        Returns a list of issue dicts with requested fields.
        """
        all_issues = []
        next_page_token = None

        while True:
            body = {
                'jql': jql,
                'maxResults': max_results,
            }
            if fields:
                body['fields'] = fields
            if expand:
                body['expand'] = expand
            if next_page_token:
                body['nextPageToken'] = next_page_token

            data = self._post('search/jql', body)

            issues = data.get('issues', [])
            all_issues.extend(issues)

            next_page_token = data.get('nextPageToken')
            if not next_page_token or not issues:
                break

        return all_issues

    def get_issue_changelog(self, issue_key, max_results=200):
        """Fetch a single issue's full changelog via the dedicated endpoint.

        Used when the bulk search response truncates a long history.
        """
        return self._get(f'issue/{issue_key}/changelog',
                         params={'maxResults': max_results})

    def get_issue(self, issue_key, fields=None):
        """Fetch a single issue by key using GET /rest/api/3/issue/{key}.

        Returns the issue dict.
        """
        params = {}
        if fields:
            params['fields'] = ','.join(fields)
        return self._get(f'issue/{issue_key}', params=params)

    def get_projects(self):
        """Get all accessible projects using GET /rest/api/3/project.

        Returns a list of project dicts.
        """
        return self._get('project')


class JiraAuthError(ConnectionError):
    """Raised when Jira rejects the credentials (401/403).

    Distinct from generic ConnectionError so the UI can show a targeted
    "token expired / bad credentials" message with a remediation link.
    """


def connect_to_jira(config):
    """Create a JiraClient and verify credentials.

    Uses GET /rest/api/3/myself for the verification call — the project
    list endpoint silently returns [] for unauthenticated/expired tokens,
    which hides the real problem. /myself returns 401 cleanly.

    Returns a JiraClient instance.
    Raises JiraAuthError for 401/403 (bad/expired token, wrong email).
    Raises ConnectionError for network issues and other failures.
    """
    try:
        client = JiraClient(config)
        client._get('myself')
        return client
    except requests.exceptions.HTTPError as e:
        code = e.response.status_code if e.response is not None else 0
        if code in (401, 403):
            raise JiraAuthError(
                f"Jira authentication failed (HTTP {code}). The API token may be "
                f"expired, revoked, or paired with the wrong email. "
                f"Generate a new token at "
                f"https://id.atlassian.com/manage-profile/security/api-tokens "
                f"and update jira.token in config.properties."
            )
        raise ConnectionError(f"Failed to connect to Jira (HTTP {code}): {e}")
    except requests.exceptions.ConnectionError as e:
        raise ConnectionError(f"Failed to connect to Jira: {e}")
    except Exception as e:
        raise ConnectionError(f"Failed to connect to Jira: {e}")


def get_accessible_projects(client):
    """Query Jira for all projects accessible to the authenticated user.

    Returns a list of dicts with 'key' and 'name', sorted by key.
    """
    projects = client.get_projects()
    result = [{'key': p['key'], 'name': p['name']} for p in projects]
    result.sort(key=lambda p: p['key'])
    return result


def get_fix_versions(client, project_keys):
    """Query selected projects for all unique Fix Version values.

    Uses JQL to find issues with a non-empty Fix Version in the given projects.
    Project keys are quoted in the JQL because some keys (e.g. INT) are
    reserved JQL words and would otherwise raise a parse error.
    Returns a sorted, de-duplicated list of version name strings.
    """
    if not project_keys:
        return []

    project_clause = ', '.join(f'"{k}"' for k in project_keys)
    jql = (
        f'project in ({project_clause}) '
        f'AND fixVersion is not EMPTY'
    )

    issues = client.search_jql(jql, fields=[FIELD_FIX_VERSIONS])

    versions = set()
    for issue in issues:
        fv_field = issue.get('fields', {}).get(FIELD_FIX_VERSIONS)
        if fv_field:
            if isinstance(fv_field, list):
                for v in fv_field:
                    if isinstance(v, dict):
                        versions.add(v.get('name', str(v)))
                    else:
                        versions.add(str(v))
            elif isinstance(fv_field, dict):
                versions.add(fv_field.get('name', str(fv_field)))
            else:
                versions.add(str(fv_field))

    return sorted(versions)


def get_work_tickets_by_version(client, project_keys, target_version):
    """Find all Work Tickets with the given Fix Version in selected projects.

    `target_version` is the selected Fix Version name (the parameter keeps its
    historical name as the generic "selected release version" throughout the
    app). Returns a list of issue dicts with relevant fields.
    """
    project_clause = ', '.join(f'"{k}"' for k in project_keys)
    jql = (
        f'project in ({project_clause}) '
        f'AND fixVersion = "{target_version}" '
        f'AND type not in ("Epic", "Initiative")'
    )

    fields = [
        'summary', 'status', 'issuetype', 'assignee', 'parent', 'priority',
        FIELD_STORY_POINTS_TOTAL,
        FIELD_STORY_POINTS_TEST,
        FIELD_STORY_POINTS_DEV,
        FIELD_FIX_VERSIONS,
        FIELD_EPIC_LINK,
        FIELD_SPRINT
    ]

    return client.search_jql(jql, fields=fields)


def _sprint_passes_date_filter(sprint, min_date):
    """Return True if the sprint's earliest known date is on or after min_date.

    Checks createdDate, then startDate, then endDate, then completeDate — some
    sprints (migrated from Server, older Cloud, or certain board configs) only
    populate a subset of these. If ANY populated date is on/after the cutoff
    the sprint is kept. If NO date fields are populated at all, the sprint is
    kept (permissive) rather than silently dropped.
    """
    saw_any_date = False
    for field in ('createdDate', 'startDate', 'endDate', 'completeDate'):
        value = sprint.get(field) or ''
        prefix = value[:10]
        if len(prefix) == 10 and prefix[4] == '-' and prefix[7] == '-':
            saw_any_date = True
            if prefix >= min_date:
                return True
    return not saw_any_date


def get_sprints_for_velocity(client, project_keys, stats=None):
    """Find closed sprints that the selected projects' tickets actually live in.

    Queries tickets in the selected projects that have a Sprint assignment,
    then aggregates the unique sprint objects from those tickets' Sprint field
    values. This is the right source for the Projection tab dropdowns because
    sprint ownership in Jira is board-based, not project-based — a project's
    tickets can be placed into sprints on any other project's board (common
    when teams share scrum boards). A board-based query would miss those.

    The JQL includes `updated >= SPRINT_MIN_CREATED_DATE` as a cost control:
    any ticket in a sprint that started on/after the cutoff has been updated
    on/after that date (the sprint-assignment edit itself counts as an
    update), so this cannot hide any sprint that would have passed the date
    filter anyway, but it keeps the query cheap on large projects like INT.

    Sprints are filtered to:
        - state == 'closed' (or unknown/missing state — treated permissively)
        - earliest known date field is on or after SPRINT_MIN_CREATED_DATE
          (or no date fields at all — treated permissively)

    The approach is project-agnostic: the JQL scopes on the projects the user
    selected in the sidebar. No project name or sprint-naming convention is
    assumed, so it works identically for INT, DEVX, DAT, etc.

    If `stats` (dict) is provided, it's populated with diagnostic counts.
    """
    if not project_keys:
        if stats is not None:
            stats.update({
                'tickets_queried': 0,
                'raw_sprint_count': 0,
                'passed_date_filter': 0,
                'dropped_too_old': 0,
                'dropped_non_closed': 0,
                'dropped_names_sample': [],
            })
        return []

    project_clause = ', '.join(f'"{k}"' for k in project_keys)
    jql = (
        f'project in ({project_clause}) '
        f'AND sprint is not EMPTY '
        f'AND updated >= "{SPRINT_MIN_CREATED_DATE}"'
    )

    issues = client.search_jql(jql, fields=[FIELD_SPRINT])

    # Aggregate unique sprint objects by name, preferring dict metadata (with
    # state + dates) over bare-string appearances.
    sprint_meta = {}
    for issue in issues:
        sprint_field = issue.get('fields', {}).get(FIELD_SPRINT)
        if not sprint_field:
            continue
        if not isinstance(sprint_field, list):
            sprint_field = [sprint_field]
        for entry in sprint_field:
            if isinstance(entry, dict):
                name = entry.get('name')
                if not name:
                    continue
                if name not in sprint_meta or not isinstance(
                        sprint_meta[name], dict) or 'state' not in sprint_meta[name]:
                    sprint_meta[name] = entry
            elif isinstance(entry, str) and entry:
                if entry not in sprint_meta:
                    sprint_meta[entry] = {'name': entry}

    raw_count = len(sprint_meta)
    results = []
    dropped_too_old = 0
    dropped_non_closed = 0
    dropped_names = []

    for name, meta in sprint_meta.items():
        state = ''
        if isinstance(meta, dict):
            state = (meta.get('state') or '').lower()
        if state and state != 'closed':
            dropped_non_closed += 1
            continue

        if not _sprint_passes_date_filter(
                meta if isinstance(meta, dict) else {},
                SPRINT_MIN_CREATED_DATE):
            dropped_too_old += 1
            if len(dropped_names) < 10:
                dropped_names.append(name)
            continue

        results.append(name)

    results.sort(key=_sprint_sort_key)

    if stats is not None:
        stats['tickets_queried'] = len(issues)
        stats['raw_sprint_count'] = raw_count
        stats['passed_date_filter'] = len(results)
        stats['dropped_too_old'] = dropped_too_old
        stats['dropped_non_closed'] = dropped_non_closed
        stats['dropped_names_sample'] = dropped_names

    return results


def get_closed_tickets_in_sprint_range(client, project_keys, sprint_names):
    """Query Jira for tickets closed (Done/Resolved) in the given sprint range.

    Scopes the query to the selected projects and the inclusive list of sprint
    names. Used by the Projection tab to compute historical velocity.

    Returns the raw list of issue dicts (possibly empty). Returns an empty list
    immediately if either project_keys or sprint_names is empty.
    """
    if not project_keys or not sprint_names:
        return []

    project_clause = ', '.join(f'"{k}"' for k in project_keys)
    sprint_clause = ', '.join(
        '"' + name.replace('"', '\\"') + '"' for name in sprint_names
    )
    jql = (
        f'project in ({project_clause}) '
        f'AND sprint in ({sprint_clause}) '
        f'AND statusCategory = Done'
    )

    fields = [
        'summary', 'status', 'issuetype', 'resolution',
        FIELD_STORY_POINTS_TOTAL,
        FIELD_SPRINT,
    ]

    return client.search_jql(jql, fields=fields)


def get_active_sprints(client, project_keys):
    """Query Jira Agile API for currently active sprint names across the given projects.

    For each project, finds its board(s) and queries for active sprints.
    Returns a set of active sprint name strings.
    """
    active_names = set()

    for key in project_keys:
        try:
            board_data = client._get_agile('board', params={'projectKeyOrId': key})
            boards = board_data.get('values', [])
        except Exception:
            continue

        for board in boards:
            board_id = board.get('id')
            if not board_id:
                continue
            try:
                sprint_data = client._get_agile(
                    f'board/{board_id}/sprint', params={'state': 'active'}
                )
                for sprint in sprint_data.get('values', []):
                    name = sprint.get('name')
                    if name:
                        active_names.add(name)
            except Exception:
                continue

    return active_names


def get_issue_with_links(client, issue_key):
    """Fetch a single issue including its issue links and Fix Version.

    Returns the issue dict with issuelinks and Fix Version fields.
    """
    fields = [
        'summary', 'status', 'issuetype', 'assignee', 'issuelinks',
        FIELD_FIX_VERSIONS,
        FIELD_STORY_POINTS_TOTAL
    ]
    return client.get_issue(issue_key, fields=fields)


def _parse_jira_dt(s):
    """Parse a Jira timestamp into a timezone-aware datetime.

    Jira returns offsets without a colon ("-0500"). Python 3.10's
    datetime.fromisoformat doesn't accept that — insert the colon first.
    """
    import datetime
    if not s:
        return None
    s = re.sub(r'([+-]\d{2})(\d{2})$', r'\1:\2', s.replace('Z', '+00:00'))
    return datetime.datetime.fromisoformat(s)


def get_fix_version_additions(client, project_keys, target_version, since_date):
    """Find tickets where Fix Version was changed to include `target_version`
    on or after `since_date`.

    Rather than rely on JQL history operators, fetch every ticket currently in
    scope that was updated since the cutoff, walk its changelog, and keep
    entries where Fix Version was set to the release name within the window.
    In the changelog, a Fix Version change is recorded with
    `field == "Fix Version"` (fieldId `fixVersions`) and `toString` holding the
    added version's name (a removal records `toString == null`).

    Args:
        client: JiraClient instance.
        project_keys: list of project keys to scope the query (e.g. ['DAT','INT']).
        target_version: full version string to match (e.g. 'Liquibase 5.2').
        since_date: a `datetime.date` or ISO-8601 string. Compared against
            each history entry's `created` timestamp; entries strictly
            before this point are ignored.

    Returns:
        List of dicts sorted newest-first, each with keys:
            key, summary, status, type, priority, assignee,
            when (datetime), by, from_str, to_str.
    """
    import datetime as _dt
    if isinstance(since_date, _dt.date) and not isinstance(since_date, _dt.datetime):
        cutoff = _dt.datetime.combine(since_date, _dt.time.min,
                                      tzinfo=_dt.timezone.utc)
    elif isinstance(since_date, _dt.datetime):
        cutoff = since_date if since_date.tzinfo else since_date.replace(
            tzinfo=_dt.timezone.utc)
    else:
        cutoff = _parse_jira_dt(str(since_date)) or _dt.datetime.now(_dt.timezone.utc)

    # Pre-narrow with JQL: only tickets currently in scope AND updated
    # at or after the cutoff. Drops ~90% of irrelevant tickets.
    cutoff_jql_date = cutoff.date().isoformat()
    project_clause = ', '.join(f'"{k}"' for k in project_keys) if project_keys else ''
    jql_parts = [
        f'fixVersion = "{target_version}"',
        f'updated >= "{cutoff_jql_date}"',
    ]
    if project_clause:
        jql_parts.append(f'project in ({project_clause})')
    jql = ' AND '.join(jql_parts) + ' ORDER BY updated DESC'

    candidates = client.search_jql(
        jql,
        fields=['summary', 'status', 'issuetype', 'assignee', 'priority'],
        expand='changelog',
    )

    def _scan_history_entries(entries, fields):
        """Walk a list of changelog history entries newest-first, return
        the matching {field, item} dict or None."""
        for h in entries:
            when = _parse_jira_dt(h.get('created'))
            if when is None or when < cutoff:
                continue
            for item in h.get('items', []):
                if ((item.get('field') == 'Fix Version'
                        or item.get('fieldId') == 'fixVersions')
                        and target_version in (item.get('toString') or '')):
                    return when, h, item
        return None

    def _row(it, when, history, item):
        f = it['fields']
        assignee = f.get('assignee') or {}
        priority = f.get('priority') or {}
        return {
            'key': it['key'],
            'summary': f.get('summary') or '',
            'status': (f.get('status') or {}).get('name', '?'),
            'type':   (f.get('issuetype') or {}).get('name', '?'),
            'priority': priority.get('name', '—') if priority else '—',
            'assignee': (assignee.get('displayName', 'Unassigned')
                         if assignee else 'Unassigned'),
            'when': when,
            'by':   (history.get('author') or {}).get('displayName', '?'),
            'from_str': item.get('fromString') or '',
            'to_str':   item.get('toString') or '',
        }

    rows = []
    truncated = []  # ticket keys whose embedded changelog was trimmed
    for it in candidates:
        cl = it.get('changelog', {})
        hs = cl.get('histories', [])
        if cl.get('total', len(hs)) > len(hs):
            truncated.append(it['key'])
        match = _scan_history_entries(hs, it.get('fields', {}))
        if match:
            when, h, item = match
            rows.append(_row(it, when, h, item))

    # Fallback: tickets with very long histories may have had their
    # Fix Version change pushed off the embedded slice. Fetch the
    # full changelog for those that didn't already match.
    matched_keys = {r['key'] for r in rows}
    for key in truncated:
        if key in matched_keys:
            continue
        try:
            full = client.get_issue_changelog(key)
        except Exception:
            continue
        match = _scan_history_entries(full.get('values', []), {})
        if not match:
            continue
        when, h, item = match
        base_it = next((x for x in candidates if x['key'] == key), None)
        if base_it is None:
            continue
        rows.append(_row(base_it, when, h, item))

    rows.sort(key=lambda r: r['when'], reverse=True)
    return rows
