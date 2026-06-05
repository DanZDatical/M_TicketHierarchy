"""Tests for projection_sprints loader (Spec 07)."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from projection_sprints import (
    get_curated_entry,
    load_projection_sprints,
)
from ui_components import _filter_end_sprint_options, _pick_initial_sprint


def _write(path, content):
    path.write_text(content, encoding='utf-8')


def test_missing_file_returns_empty_dict(tmp_path):
    assert load_projection_sprints(tmp_path / 'does_not_exist.properties') == {}


def test_parse_valid_int_and_dat_entries(tmp_path):
    path = tmp_path / 'projection_sprints.properties'
    _write(path, (
        'DAT.sprints=Liquibase Sprint 113,Liquibase Sprint 114,Liquibase Sprint 115,'
        'Liquibase Sprint 116,Liquibase Sprint 117,Liquibase Sprint 118,'
        'Liquibase Sprint 119,Liquibase Sprint 120\n'
        'DAT.default_start=Liquibase Sprint 113\n'
        'DAT.default_end=Liquibase Sprint 120\n'
        'INT.sprints=INT Sprint 113,INT Sprint 114,INT Sprint 115,INT Sprint 116,'
        'INT Sprint 117,INT Sprint 118,INT Sprint 119,INT Sprint 120\n'
        'INT.default_start=INT Sprint 113\n'
        'INT.default_end=INT Sprint 120\n'
    ))

    result = load_projection_sprints(path)

    assert set(result) == {'DAT', 'INT'}
    assert result['DAT']['default_start'] == 'Liquibase Sprint 113'
    assert result['DAT']['default_end'] == 'Liquibase Sprint 120'
    assert result['INT']['default_start'] == 'INT Sprint 113'
    assert result['INT']['default_end'] == 'INT Sprint 120'


def test_sprint_118_included_and_list_has_eight_entries(tmp_path):
    path = tmp_path / 'projection_sprints.properties'
    _write(path, (
        'DAT.sprints=Liquibase Sprint 113,Liquibase Sprint 114,Liquibase Sprint 115,'
        'Liquibase Sprint 116,Liquibase Sprint 117,Liquibase Sprint 118,'
        'Liquibase Sprint 119,Liquibase Sprint 120\n'
        'INT.sprints=INT Sprint 113,INT Sprint 114,INT Sprint 115,INT Sprint 116,'
        'INT Sprint 117,INT Sprint 118,INT Sprint 119,INT Sprint 120\n'
    ))

    result = load_projection_sprints(path)

    assert len(result['DAT']['sprints']) == 8
    assert 'Liquibase Sprint 118' in result['DAT']['sprints']
    assert len(result['INT']['sprints']) == 8
    assert 'INT Sprint 118' in result['INT']['sprints']


def test_missing_default_start_falls_back_to_first(tmp_path):
    path = tmp_path / 'projection_sprints.properties'
    _write(path, (
        'DAT.sprints=Liquibase Sprint 113,Liquibase Sprint 114,Liquibase Sprint 115\n'
        # no default_start
        'DAT.default_end=Liquibase Sprint 115\n'
    ))

    result = load_projection_sprints(path)

    assert result['DAT']['default_start'] == 'Liquibase Sprint 113'
    assert result['DAT']['default_end'] == 'Liquibase Sprint 115'


def test_missing_default_end_falls_back_to_last(tmp_path):
    path = tmp_path / 'projection_sprints.properties'
    _write(path, 'DAT.sprints=A,B,C\nDAT.default_start=A\n')

    result = load_projection_sprints(path)

    assert result['DAT']['default_start'] == 'A'
    assert result['DAT']['default_end'] == 'C'


def test_whitespace_in_comma_values_is_stripped(tmp_path):
    path = tmp_path / 'projection_sprints.properties'
    _write(path, 'DAT.sprints=a,  b  ,c\nDAT.default_start=a\nDAT.default_end=c\n')

    result = load_projection_sprints(path)

    assert result['DAT']['sprints'] == ['a', 'b', 'c']


def test_project_with_no_sprints_line_is_dropped(tmp_path):
    path = tmp_path / 'projection_sprints.properties'
    # DAT has no sprints line — should not appear in result.
    _write(path, 'DAT.default_start=x\nDAT.default_end=y\n')

    assert load_projection_sprints(path) == {}


def test_comment_and_blank_lines_ignored(tmp_path):
    path = tmp_path / 'projection_sprints.properties'
    _write(path, (
        '# this is a comment\n'
        '\n'
        '! also a comment\n'
        'DAT.sprints=a,b\n'
    ))

    result = load_projection_sprints(path)

    assert result['DAT']['sprints'] == ['a', 'b']


def test_unknown_field_is_skipped(tmp_path):
    path = tmp_path / 'projection_sprints.properties'
    _write(path, (
        'DAT.sprints=a,b\n'
        'DAT.bogus_field=whatever\n'
    ))

    result = load_projection_sprints(path)

    assert result['DAT']['sprints'] == ['a', 'b']
    assert 'bogus_field' not in result['DAT']


def test_get_curated_entry_returns_entry_for_curated_project(tmp_path):
    path = tmp_path / 'projection_sprints.properties'
    _write(path, 'DAT.sprints=a,b\n')
    config = load_projection_sprints(path)

    assert get_curated_entry(config, 'DAT') is not None
    assert get_curated_entry(config, 'DAT')['sprints'] == ['a', 'b']


def test_end_sprint_filter_on_curated_dat_list():
    # Integration sanity: when curated config drives the dropdown, the
    # end-sprint filter should keep every curated sprint with a numeric
    # suffix strictly greater than the Start Sprint's.
    dat_sprints = [
        'Liquibase Sprint 113', 'Liquibase Sprint 114', 'Liquibase Sprint 115',
        'Liquibase Sprint 116', 'Liquibase Sprint 117', 'Liquibase Sprint 118',
        'Liquibase Sprint 119', 'Liquibase Sprint 120',
    ]

    filtered = _filter_end_sprint_options(dat_sprints, 'Liquibase Sprint 117')

    assert filtered == [
        'Liquibase Sprint 118', 'Liquibase Sprint 119', 'Liquibase Sprint 120',
    ]


def test_end_sprint_filter_on_curated_int_list():
    int_sprints = [
        'INT Sprint 113', 'INT Sprint 114', 'INT Sprint 115', 'INT Sprint 116',
        'INT Sprint 117', 'INT Sprint 118', 'INT Sprint 119', 'INT Sprint 120',
    ]

    filtered = _filter_end_sprint_options(int_sprints, 'INT Sprint 113')

    assert filtered == [
        'INT Sprint 114', 'INT Sprint 115', 'INT Sprint 116', 'INT Sprint 117',
        'INT Sprint 118', 'INT Sprint 119', 'INT Sprint 120',
    ]


def test_pick_initial_sprint_prefers_saved_when_in_options():
    options = ['A', 'B', 'C']
    assert _pick_initial_sprint('B', 'A', options) == 'B'


def test_pick_initial_sprint_falls_back_to_curated_when_saved_not_in_options():
    # Switching INT→DAT: saved was 'INT Sprint 113' (INT cache), not in DAT options.
    dat_options = ['Liquibase Sprint 113', 'Liquibase Sprint 114']
    assert _pick_initial_sprint(
        'INT Sprint 113', 'Liquibase Sprint 113', dat_options
    ) == 'Liquibase Sprint 113'


def test_pick_initial_sprint_falls_back_to_curated_when_no_saved():
    # New DAT user with no cache — use curated default_start.
    dat_options = ['Liquibase Sprint 113', 'Liquibase Sprint 114']
    assert _pick_initial_sprint(
        None, 'Liquibase Sprint 113', dat_options
    ) == 'Liquibase Sprint 113'


def test_pick_initial_sprint_returns_none_when_nothing_matches():
    # Non-curated project with no saved cache and no curated default.
    assert _pick_initial_sprint(None, None, ['x', 'y']) is None


def test_pick_initial_sprint_returns_none_when_curated_default_missing_from_options():
    # Edge case: curated default was removed from the sprint list somehow.
    assert _pick_initial_sprint(None, 'MISSING', ['a', 'b', 'c']) is None


def test_get_curated_entry_returns_none_for_uncurated_project(tmp_path):
    path = tmp_path / 'projection_sprints.properties'
    _write(path, 'DAT.sprints=a,b\n')
    config = load_projection_sprints(path)

    assert get_curated_entry(config, 'DEVX') is None
    assert get_curated_entry(config, '') is None
    assert get_curated_entry(config, None) is None
