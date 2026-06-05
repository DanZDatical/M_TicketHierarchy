#!/usr/bin/env python3
"""
Graphical output functions for Jira Initiative Summary Report

This module contains functions for generating graphical representations
of the Jira hierarchy data using matplotlib.
"""

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
import sys


def generate_graphical_report(data):
    """
    Generate a graphical chart representation of the Jira hierarchy data.

    Creates a visual chart showing:
    - Initiatives (blue boxes)
    - Phase Epics (purple boxes, indented)
    - Work Epics (purple boxes, further indented)
    - Child tickets (gray boxes, furthest indented)

    With completion statistics displayed for each level.

    Args:
        data: List of dictionaries containing the hierarchical report data
    """
    if not data:
        print("No data to display in graphical format", file=sys.stderr)
        return

    # Build hierarchical structure from flat data
    hierarchy = _build_hierarchy(data)

    # Create the figure and axis
    fig, ax = plt.subplots(figsize=(16, 12))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 1)
    ax.axis('off')

    # Draw the hierarchy
    y_position = 0.95
    y_position = _draw_hierarchy(ax, hierarchy, y_position)

    # Add title
    fig.suptitle('Jira Initiative Hierarchy Report', fontsize=16, fontweight='bold')

    # Show the plot
    plt.tight_layout()
    plt.show()


def _build_hierarchy(data):
    """
    Build a hierarchical structure from flat data.

    Returns a dictionary structure organized by initiative -> phase epic -> work epic -> children
    """
    hierarchy = {}

    for row in data:
        init_key = row['initiative_key']
        phase_key = row['phase_epic_key']
        epic_key = row['epic_key']

        # Initialize initiative if not exists
        if init_key not in hierarchy:
            hierarchy[init_key] = {
                'summary': row['initiative_summary'],
                'total_phase_epics': row['initiative_total_phase_epics'],
                'completed_phase_epics': row['initiative_completed_phase_epics'],
                'phase_epics': {}
            }

        # Initialize phase epic if not exists
        if phase_key not in hierarchy[init_key]['phase_epics']:
            hierarchy[init_key]['phase_epics'][phase_key] = {
                'summary': row['phase_epic_summary'],
                'status': row['phase_epic_status'],
                'total_epics': row['phase_epic_total_epics'],
                'completed_epics': row['phase_epic_completed_epics'],
                'work_epics': {}
            }

        # Initialize work epic if not exists
        if epic_key not in hierarchy[init_key]['phase_epics'][phase_key]['work_epics']:
            hierarchy[init_key]['phase_epics'][phase_key]['work_epics'][epic_key] = {
                'summary': row['epic_summary'],
                'status': row['epic_status'],
                'total_children': row['epic_total_children'],
                'completed_children': row['epic_completed_children'],
                'children': []
            }

        # Add child ticket
        hierarchy[init_key]['phase_epics'][phase_key]['work_epics'][epic_key]['children'].append({
            'key': row['child_key'],
            'summary': row['child_summary'],
            'status': row['child_status'],
            'type': row['child_type']
        })

    return hierarchy


def _draw_hierarchy(ax, hierarchy, start_y):
    """
    Draw the hierarchy on the matplotlib axis.

    Returns the final y position after drawing.
    """
    y_pos = start_y
    box_height = 0.035
    y_spacing = 0.015

    # Colors
    initiative_color = '#3498db'  # Blue
    epic_color = '#9b59b6'  # Purple/Magenta
    complete_color = '#27ae60'  # Green
    child_color = '#95a5a6'  # Gray

    for init_key, init_data in hierarchy.items():
        # Draw Initiative
        init_text = f"{init_key} - {init_data['summary'][:100]} ({init_data['completed_phase_epics']}/{init_data['total_phase_epics']} phase epics completed)"
        _draw_box(ax, 0.5, y_pos, 9, box_height, init_text, initiative_color, fontsize=14, fontweight='bold')
        y_pos -= (box_height + y_spacing)

        # Draw Phase Epics
        for phase_key, phase_data in init_data['phase_epics'].items():
            # Green if all work epics completed, otherwise purple
            phase_completed = phase_data['completed_epics']
            phase_total = phase_data['total_epics']
            phase_color = complete_color if phase_completed == phase_total and phase_total > 0 else epic_color

            phase_text = f"{phase_key} - {phase_data['summary'][:85]} [{phase_data['status']}] ({phase_completed}/{phase_total} epics completed)"
            _draw_box(ax, 1.0, y_pos, 8.5, box_height, phase_text, phase_color, fontsize=13)
            y_pos -= (box_height + y_spacing)

            # Draw Work Epics
            for epic_key, epic_data in phase_data['work_epics'].items():
                # Calculate percentage
                completed = epic_data['completed_children']
                total = epic_data['total_children']
                percentage = round((completed / total * 100)) if total > 0 else 0

                # Green if all child tickets completed, otherwise purple
                work_epic_color = complete_color if completed == total and total > 0 else epic_color

                epic_text = f"{epic_key} - {epic_data['summary'][:75]} [{epic_data['status']}] ({completed}/{total} completed) {percentage}%"
                _draw_box(ax, 1.5, y_pos, 8.0, box_height, epic_text, work_epic_color, fontsize=12)
                y_pos -= (box_height + y_spacing)

        # Add spacing between initiatives
        y_pos -= (y_spacing * 5)

    return y_pos


def _draw_box(ax, x, y, width, height, text, color, fontsize=10, fontweight='normal'):
    """Draw a colored box with text."""
    # Draw rectangle
    rect = FancyBboxPatch(
        (x, y - height), width, height,
        boxstyle="round,pad=0.01",
        linewidth=1,
        edgecolor='black',
        facecolor=color,
        alpha=0.7
    )
    ax.add_patch(rect)

    # Add text
    text_color = 'white' if color != child_color else 'black'
    ax.text(x + 0.05, y - height/2, text,
            verticalalignment='center',
            fontsize=fontsize,
            fontweight=fontweight,
            color=text_color)


def _draw_text(ax, x, y, text, fontsize=10, style='normal'):
    """Draw text without a box."""
    ax.text(x, y, text,
            verticalalignment='top',
            fontsize=fontsize,
            style=style,
            color='gray')


# Define child_color for use in _draw_box
child_color = '#95a5a6'
