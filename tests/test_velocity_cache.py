"""Tests for velocity_cache round-trip and escaping.

Spec 07 simplified the API from list-of-project-keys to a single project
key string. Tests exercise the single-key contract and include an
explicit round-trip of pre-refactor on-disk data to confirm backward
compatibility.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from velocity_cache import (
    _escape_properties_value,
    _unescape_properties_value,
    get_velocity_entry,
    load_velocity_cache,
    save_velocity_cache,
    set_velocity_entry,
)


def test_load_velocity_cache_on_missing_file_returns_empty_dict(tmp_path):
    missing = tmp_path / 'does_not_exist.properties'
    assert load_velocity_cache(missing) == {}


def test_round_trip_preserves_entry(tmp_path):
    path = tmp_path / 'VC.properties'
    cache = load_velocity_cache(path)
    set_velocity_entry(cache, 'INT', {
        'start_sprint': 'INT Sprint 113',
        'end_sprint': 'INT Sprint 120',
        'closed_ticket_velocity': 16.67,
        'closed_point_velocity': 132.47,
    })
    save_velocity_cache(path, cache)

    reloaded = load_velocity_cache(path)
    entry = get_velocity_entry(reloaded, 'INT')
    assert entry is not None
    assert entry['start_sprint'] == 'INT Sprint 113'
    assert entry['end_sprint'] == 'INT Sprint 120'
    assert entry['closed_ticket_velocity'] == 16.67
    assert entry['closed_point_velocity'] == 132.47


def test_pre_existing_entry_preserved_when_saving_new_project(tmp_path):
    # Writing a velocity for one project should not disturb a previously
    # saved entry for a different project.
    path = tmp_path / 'VC.properties'
    cache = {}
    set_velocity_entry(cache, 'PD', {
        'start_sprint': 'PD Sprint 10',
        'end_sprint': 'PD Sprint 12',
        'closed_ticket_velocity': 5.0,
        'closed_point_velocity': 15.0,
    })
    save_velocity_cache(path, cache)

    cache2 = load_velocity_cache(path)
    set_velocity_entry(cache2, 'INT', {
        'start_sprint': 'INT Sprint 113',
        'end_sprint': 'INT Sprint 120',
        'closed_ticket_velocity': 16.67,
        'closed_point_velocity': 132.47,
    })
    save_velocity_cache(path, cache2)

    reloaded = load_velocity_cache(path)
    pd_entry = get_velocity_entry(reloaded, 'PD')
    int_entry = get_velocity_entry(reloaded, 'INT')

    assert pd_entry is not None
    assert pd_entry['start_sprint'] == 'PD Sprint 10'
    assert pd_entry['closed_ticket_velocity'] == 5.0

    assert int_entry is not None
    assert int_entry['end_sprint'] == 'INT Sprint 120'


def test_escape_unescape_round_trip_handles_special_chars():
    specials = 'INT Sprint 42: extra = foo # bar ! baz'
    escaped = _escape_properties_value(specials)
    # Escaped form must not contain unescaped special chars that would confuse
    # a .properties parser.
    assert '\\ ' in escaped
    assert '\\:' in escaped
    assert '\\=' in escaped
    assert '\\#' in escaped
    assert '\\!' in escaped
    assert _unescape_properties_value(escaped) == specials


def test_get_velocity_entry_returns_none_for_unknown_project():
    cache = {'INT.start_sprint': 'INT Sprint 1'}
    assert get_velocity_entry(cache, 'PD') is None


def test_numeric_field_parsed_as_float_on_load(tmp_path):
    # The file stores velocities as strings; the load layer should parse them
    # back to floats via get_velocity_entry.
    path = tmp_path / 'VC.properties'
    path.write_text(
        'INT.closed_ticket_velocity=7.5\n'
        'INT.closed_point_velocity=21.0\n',
        encoding='utf-8',
    )
    entry = get_velocity_entry(load_velocity_cache(path), 'INT')
    assert entry['closed_ticket_velocity'] == 7.5
    assert entry['closed_point_velocity'] == 21.0


def test_set_velocity_entry_with_none_field_does_not_overwrite_existing(tmp_path):
    # Per spec: when a metric is suppressed (None), the prior cached value is
    # preserved so a single metric can be updated without wiping the other.
    path = tmp_path / 'VC.properties'
    cache = {}
    set_velocity_entry(cache, 'INT', {
        'start_sprint': 'INT Sprint 1',
        'end_sprint': 'INT Sprint 2',
        'closed_ticket_velocity': 10.0,
        'closed_point_velocity': 20.0,
    })
    # Now update with only the ticket-velocity metric present; the point
    # velocity is None (suppressed) and must not overwrite the saved 20.0.
    set_velocity_entry(cache, 'INT', {
        'closed_ticket_velocity': 11.0,
        'closed_point_velocity': None,
    })
    save_velocity_cache(path, cache)
    entry = get_velocity_entry(load_velocity_cache(path), 'INT')
    assert entry['closed_ticket_velocity'] == 11.0
    assert entry['closed_point_velocity'] == 20.0


def test_loads_existing_pre_refactor_int_file(tmp_path):
    # Spec 07 backward-compat: a VelocityCache.properties file written by
    # the pre-refactor code (when the sole selected project was INT) uses
    # keys like INT.start_sprint — identical on-disk shape to the new API.
    # Confirm it loads cleanly and returns the expected typed entry.
    path = tmp_path / 'VC.properties'
    path.write_text(
        'INT.closed_point_velocity=132.46666666666667\n'
        'INT.closed_ticket_velocity=16.666666666666668\n'
        'INT.end_sprint=INT\\ Sprint\\ 120\n'
        'INT.start_sprint=INT\\ Sprint\\ 113\n',
        encoding='utf-8',
    )
    cache = load_velocity_cache(path)
    entry = get_velocity_entry(cache, 'INT')

    assert entry is not None
    assert entry['start_sprint'] == 'INT Sprint 113'
    assert entry['end_sprint'] == 'INT Sprint 120'
    assert entry['closed_ticket_velocity'] == 16.666666666666668
    assert entry['closed_point_velocity'] == 132.46666666666667
