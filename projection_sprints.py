"""Curated sprint-list loader for the Projection tab (Spec 07).

Loads `projection_sprints.properties` from the working directory into a dict
keyed by project code. Projects listed in the file use the curated list as
the Start/End Sprint dropdown source on the Projection tab; projects NOT in
the file fall through to the dynamic ticket-membership query.

File format (Java-style properties):

    # Comments start with '#' or '!'
    DAT.sprints=Liquibase Sprint 113,Liquibase Sprint 114,...
    DAT.default_start=Liquibase Sprint 113
    DAT.default_end=Liquibase Sprint 120

Return shape:

    {
        'DAT': {
            'sprints': ['Liquibase Sprint 113', 'Liquibase Sprint 114', ...],
            'default_start': 'Liquibase Sprint 113',
            'default_end': 'Liquibase Sprint 120',
        },
        ...
    }

Missing `default_start` falls back to `sprints[0]`; missing `default_end`
falls back to `sprints[-1]`. A project with no `sprints` line is dropped
from the result (no defaults imply the entry isn't actually curated).
"""

from pathlib import Path


DEFAULT_PROJECTION_SPRINTS_PATH = Path('projection_sprints.properties')

_SUPPORTED_FIELDS = ('sprints', 'default_start', 'default_end')


def load_projection_sprints(path=DEFAULT_PROJECTION_SPRINTS_PATH):
    """Parse `projection_sprints.properties` into the shape described above.

    Returns an empty dict if the file is missing. Unknown field names are
    silently skipped. Whitespace around comma-separated sprint names is
    stripped; empty tokens are dropped.
    """
    raw = {}
    p = Path(path)
    if not p.exists():
        return {}

    with open(p, 'r', encoding='utf-8') as f:
        for line in f:
            stripped = line.strip()
            if not stripped:
                continue
            if stripped.startswith('#') or stripped.startswith('!'):
                continue
            if '=' not in stripped:
                continue

            key, _, value = stripped.partition('=')
            key = key.strip()
            value = value.strip()

            if '.' not in key:
                continue
            project_key, _, field = key.partition('.')
            project_key = project_key.strip()
            field = field.strip()

            if not project_key or field not in _SUPPORTED_FIELDS:
                continue

            raw.setdefault(project_key, {})[field] = value

    result = {}
    for project_key, fields in raw.items():
        sprints_value = fields.get('sprints')
        if not sprints_value:
            continue
        sprints = [token.strip() for token in sprints_value.split(',')]
        sprints = [s for s in sprints if s]
        if not sprints:
            continue

        default_start = fields.get('default_start') or sprints[0]
        default_end = fields.get('default_end') or sprints[-1]

        result[project_key] = {
            'sprints': sprints,
            'default_start': default_start,
            'default_end': default_end,
        }
    return result


def get_curated_entry(curated_config, project_key):
    """Return the curated entry for a project, or None if not curated.

    Small convenience for call sites that want to branch cleanly on
    "curated or not" without chaining `.get()`s.
    """
    if not project_key:
        return None
    return curated_config.get(project_key)
