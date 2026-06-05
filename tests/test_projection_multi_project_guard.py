"""Tests for the Projection tab multi-project guard predicate.

The predicate decides whether to short-circuit the Projection tab render
with a 'not supported' message. The tab is blocked for any selection of
two or more projects.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ui_components import _is_multi_project_blocked


def test_guard_false_for_no_selection():
    assert _is_multi_project_blocked([]) is False


def test_guard_false_for_none():
    assert _is_multi_project_blocked(None) is False


def test_guard_false_for_single_project():
    assert _is_multi_project_blocked(['INT']) is False


def test_guard_true_for_two_projects():
    assert _is_multi_project_blocked(['INT', 'DAT']) is True


def test_guard_true_for_three_projects():
    assert _is_multi_project_blocked(['INT', 'DAT', 'OPS']) is True
