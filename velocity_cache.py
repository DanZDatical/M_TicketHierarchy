"""
VelocityCache.properties round-trip for the Projection tab.

Stores per-project velocity inputs and outputs in a Java-style properties
file alongside config.properties. Keys use a dotted prefix derived from the
single selected project key:

    INT.start_sprint=INT\\ Sprint\\ 113
    INT.end_sprint=INT\\ Sprint\\ 120
    INT.closed_ticket_velocity=16.67
    INT.closed_point_velocity=132.47

Values are escaped on write and unescaped on read. Pre-existing entries for
other projects are preserved on save.

Spec 07 simplified the API from list-of-project-keys to a single project
key string — the Projection tab blocks multi-project selection, so the
cache no longer needs to represent project combinations.
"""

from pathlib import Path


DEFAULT_VELOCITY_CACHE_PATH = Path('VelocityCache.properties')

_ENTRY_FIELDS = (
    'start_sprint',
    'end_sprint',
    'closed_ticket_velocity',
    'closed_point_velocity',
)


def _escape_properties_value(value):
    """Escape a string for safe storage as a .properties value.

    Escapes backslash first, then spaces, colons, equals, '#', and '!'.
    """
    if value is None:
        return ''
    s = str(value)
    s = s.replace('\\', '\\\\')
    s = s.replace(' ', '\\ ')
    s = s.replace(':', '\\:')
    s = s.replace('=', '\\=')
    s = s.replace('#', '\\#')
    s = s.replace('!', '\\!')
    return s


def _unescape_properties_value(value):
    """Inverse of _escape_properties_value."""
    if value is None:
        return ''
    out = []
    i = 0
    while i < len(value):
        ch = value[i]
        if ch == '\\' and i + 1 < len(value):
            nxt = value[i + 1]
            if nxt in (' ', ':', '=', '#', '!', '\\'):
                out.append(nxt)
                i += 2
                continue
        out.append(ch)
        i += 1
    return ''.join(out)


def load_velocity_cache(path=DEFAULT_VELOCITY_CACHE_PATH):
    """Load the properties file into a flat {key: value} dict.

    Returns an empty dict if the file does not exist. Lines starting with '#'
    or '!' are treated as comments. Blank lines are ignored.
    """
    cache = {}
    p = Path(path)
    if not p.exists():
        return cache

    with open(p, 'r', encoding='utf-8') as f:
        for raw_line in f:
            line = raw_line.rstrip('\r\n')
            if not line.strip():
                continue
            if line.lstrip().startswith('#') or line.lstrip().startswith('!'):
                continue

            # Split on the first unescaped '=' or ':'.
            sep_idx = -1
            i = 0
            while i < len(line):
                ch = line[i]
                if ch == '\\' and i + 1 < len(line):
                    i += 2
                    continue
                if ch in ('=', ':'):
                    sep_idx = i
                    break
                i += 1
            if sep_idx == -1:
                continue

            key = line[:sep_idx].strip()
            raw_value = line[sep_idx + 1:].lstrip()
            cache[key] = _unescape_properties_value(raw_value)

    return cache


def get_velocity_entry(cache, project_key):
    """Return the velocity entry dict for a project, or None.

    A None is returned when no field for the project is present. Partial
    entries (e.g., only velocities, no saved range) return a dict with the
    missing fields set to None rather than None for the whole entry.
    """
    prefix = project_key + '.'
    entry = {}
    any_found = False
    for field in _ENTRY_FIELDS:
        key = prefix + field
        if key in cache:
            entry[field] = cache[key]
            any_found = True
        else:
            entry[field] = None
    if not any_found:
        return None

    for numeric_field in ('closed_ticket_velocity', 'closed_point_velocity'):
        raw = entry.get(numeric_field)
        if raw is None or raw == '':
            entry[numeric_field] = None
        else:
            try:
                entry[numeric_field] = float(raw)
            except (TypeError, ValueError):
                entry[numeric_field] = None
    return entry


def set_velocity_entry(cache, project_key, entry):
    """Merge an entry dict into the cache under the project prefix.

    Fields whose value is None are left UNCHANGED in the cache (so a single
    metric can be suppressed without wiping a previously-saved value for the
    other metric). Pass an explicit '' to clear a field.
    """
    prefix = project_key + '.'
    for field in _ENTRY_FIELDS:
        if field not in entry:
            continue
        value = entry[field]
        if value is None:
            continue
        cache[prefix + field] = str(value)


def save_velocity_cache(path, cache):
    """Write the cache dict back to the properties file.

    Entries are written sorted by key. Values are escaped. Existing file is
    overwritten atomically-enough via a simple write (no temp-file-and-rename
    required for this single-user local tool).
    """
    p = Path(path)
    lines = []
    for key in sorted(cache.keys()):
        lines.append(f'{key}={_escape_properties_value(cache[key])}')
    content = '\n'.join(lines)
    if content:
        content += '\n'
    with open(p, 'w', encoding='utf-8') as f:
        f.write(content)
