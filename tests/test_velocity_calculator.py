"""Tests for velocity_calculator.calculate_velocity."""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from jira_client import FIELD_STORY_POINTS_TOTAL, FIELD_SPRINT
from velocity_calculator import calculate_velocity


def _make_issue(sprints, story_points):
    """Build a minimal Jira issue dict with the Sprint + story-points fields."""
    return {
        'fields': {
            FIELD_SPRINT: sprints,
            FIELD_STORY_POINTS_TOTAL: story_points,
        }
    }


def test_multi_sprint_ticket_attributed_to_last_in_range_sprint():
    # Ticket touched S1, S2, S3; range is [S2, S3] so it attributes to S3.
    # (The attribution itself is internal, but its side effect is the ticket
    #  counts once in attributed_tickets and its points count once.)
    issues = [_make_issue(['S1', 'S2', 'S3'], 8)]
    result = calculate_velocity(issues, ['S2', 'S3'])
    assert result['attributed_tickets'] == 1
    assert result['attributed_points'] == 8.0
    assert result['sprint_count'] == 2
    assert result['ticket_velocity'] == 0.5
    assert result['point_velocity'] == 4.0


def test_null_story_points_treated_as_zero():
    issues = [
        _make_issue(['S1'], None),
        _make_issue(['S1'], 5),
    ]
    result = calculate_velocity(issues, ['S1'])
    assert result['attributed_tickets'] == 2
    assert result['attributed_points'] == 5.0
    assert result['point_velocity'] == 5.0


def test_zero_closed_tickets_returns_zero_velocity():
    result = calculate_velocity([], ['S1', 'S2'])
    assert result['attributed_tickets'] == 0
    assert result['attributed_points'] == 0.0
    assert result['ticket_velocity'] == 0.0
    assert result['point_velocity'] == 0.0
    assert result['sprint_count'] == 2


def test_sprint_count_matches_inclusive_range_size():
    # sprint_count is exactly len(sprint_names), regardless of attribution.
    issues = [_make_issue(['S1'], 3)]
    result = calculate_velocity(issues, ['S1', 'S2', 'S3', 'S4'])
    assert result['sprint_count'] == 4
    assert result['attributed_tickets'] == 1
    assert result['ticket_velocity'] == 0.25


def test_out_of_range_ticket_dropped():
    # A ticket whose only sprint is outside the range must NOT be attributed.
    issues = [_make_issue(['S9'], 5)]
    result = calculate_velocity(issues, ['S1', 'S2'])
    assert result['attributed_tickets'] == 0
    assert result['attributed_points'] == 0.0


def test_last_in_range_attribution_walks_backwards():
    # Ticket is in S1, S2 (in range), then S3 (out of range). The "last
    # in-range" is S2 — the function should still attribute it (it is
    # in-range) rather than dropping it because its literal last sprint (S3)
    # is out of range.
    issues = [_make_issue(['S1', 'S2', 'S3'], 2)]
    result = calculate_velocity(issues, ['S1', 'S2'])
    assert result['attributed_tickets'] == 1
    assert result['attributed_points'] == 2.0
