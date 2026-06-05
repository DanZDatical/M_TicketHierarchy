#!/usr/bin/env python3
"""
Jira Initiative and Epic Summary Report Generator

This tool generates a hierarchical report showing:
- Initiatives with their linked Epics
- Each Epic's child tickets and their statuses
"""

import sys
import argparse
import csv
from pathlib import Path
from jira import JIRA
from colorama import init, Fore, Style
import graphical

# Initialize colorama for cross-platform colored output
init(autoreset=True)


def load_config(config_path='config.properties'):
    """Load configuration from properties file."""
    config = {}
    config_file = Path(config_path)

    if not config_file.exists():
        raise FileNotFoundError(f"Configuration file not found: {config_path}")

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
        raise ValueError(f"Missing required configuration keys: {', '.join(missing_keys)}")

    return config


def connect_to_jira(config):
    """Establish connection to Jira instance."""
    try:
        options = {
            'server': config['jira.url'],
            'rest_api_version': '3'
        }
        jira = JIRA(
            options=options,
            basic_auth=(config['jira.email'], config['jira.token'])
        )
        return jira
    except Exception as e:
        raise ConnectionError(f"Failed to connect to Jira: {str(e)}")


def get_linked_phase_epics(jira, initiative_key):
    """Get all Phase Epics (Epic-type issues) linked to an Initiative."""
    issue = jira.issue(initiative_key)
    phase_epics = []

    if hasattr(issue.fields, 'issuelinks'):
        for link in issue.fields.issuelinks:
            linked_issue = None
            if hasattr(link, 'outwardIssue'):
                linked_issue = link.outwardIssue
            elif hasattr(link, 'inwardIssue'):
                linked_issue = link.inwardIssue

            if linked_issue and linked_issue.fields.issuetype.name == 'Epic':
                phase_epics.append(linked_issue.key)

    return phase_epics


def get_linked_work_epics(jira, phase_epic_key):
    """Get all work Epics (Epic-type issues) linked to a Phase Epic."""
    issue = jira.issue(phase_epic_key)
    work_epics = []

    if hasattr(issue.fields, 'issuelinks'):
        for link in issue.fields.issuelinks:
            linked_issue = None
            if hasattr(link, 'outwardIssue'):
                linked_issue = link.outwardIssue
            elif hasattr(link, 'inwardIssue'):
                linked_issue = link.inwardIssue

            if linked_issue and linked_issue.fields.issuetype.name == 'Epic':
                work_epics.append(linked_issue.key)

    return work_epics


def get_epic_children(jira, epic_key):
    """Get all child tickets of an Epic."""
    jql = f'"Epic Link" = "{epic_key}"'

    try:
        issues = jira.search_issues(jql, maxResults=1000)
        return issues
    except:
        jql = f'parent = "{epic_key}"'
        issues = jira.search_issues(jql, maxResults=1000)
        return issues


def get_initiatives_from_project(jira, project_key):
    """Get all Initiative-type issues from a project."""
    jql = f'project = "{project_key}" AND type = "Initiative" ORDER BY key ASC'

    try:
        issues = jira.search_issues(jql, maxResults=1000)
        return [issue.key for issue in issues]
    except Exception as e:
        raise ValueError(f"Failed to fetch initiatives from project {project_key}: {str(e)}")


def collect_report_data(jira, initiative_keys, include_closed=False):
    """Collect hierarchical report data for given initiatives."""
    data = []

    for initiative_key in initiative_keys:
        try:
            initiative = jira.issue(initiative_key)

            # Filter out closed initiatives unless include_closed is True
            if not include_closed and initiative.fields.status.name in ['Done', 'Resolved']:
                continue

            linked_phase_epics = get_linked_phase_epics(jira, initiative_key)

            # Calculate phase epic counts for this initiative
            total_phase_epics = len(linked_phase_epics)
            completed_phase_epics = 0

            # First pass: get phase epic statuses to count completed phase epics
            phase_epic_data_list = []
            for phase_epic_key in linked_phase_epics:
                phase_epic = jira.issue(phase_epic_key)
                phase_epic_status = phase_epic.fields.status.name
                if phase_epic_status in ['Done', 'Resolved']:
                    completed_phase_epics += 1
                phase_epic_data_list.append((phase_epic_key, phase_epic, phase_epic_status))

            # Second pass: process linked work epics for each phase epic
            for phase_epic_key, phase_epic, phase_epic_status in phase_epic_data_list:
                linked_work_epic_keys = get_linked_work_epics(jira, phase_epic_key)

                # Calculate linked work epic counts for this phase epic
                total_work_epics = len(linked_work_epic_keys)
                completed_work_epics = 0

                # Get full epic objects and count completed
                work_epic_data_list = []
                for work_epic_key in linked_work_epic_keys:
                    work_epic = jira.issue(work_epic_key)
                    work_epic_status = work_epic.fields.status.name
                    if work_epic_status in ['Done', 'Resolved']:
                        completed_work_epics += 1
                    work_epic_data_list.append((work_epic_key, work_epic, work_epic_status))

                # Third pass: process child tickets for each work epic
                for work_epic_key, work_epic, work_epic_status in work_epic_data_list:
                    children = get_epic_children(jira, work_epic_key)

                    # Calculate child ticket counts
                    total_children = len(children)
                    completed_children = sum(1 for child in children
                                           if child.fields.status.name in ['Done', 'Resolved'])

                    for child in children:
                        child_status = child.fields.status.name
                        data.append({
                            'initiative_key': initiative.key,
                            'initiative_summary': initiative.fields.summary,
                            'initiative_total_phase_epics': total_phase_epics,
                            'initiative_completed_phase_epics': completed_phase_epics,
                            'phase_epic_key': phase_epic.key,
                            'phase_epic_summary': phase_epic.fields.summary,
                            'phase_epic_status': phase_epic_status,
                            'phase_epic_total_epics': total_work_epics,
                            'phase_epic_completed_epics': completed_work_epics,
                            'epic_key': work_epic.key,
                            'epic_summary': work_epic.fields.summary,
                            'epic_status': work_epic_status,
                            'epic_total_children': total_children,
                            'epic_completed_children': completed_children,
                            'child_key': child.key,
                            'child_summary': child.fields.summary,
                            'child_status': child_status,
                            'child_type': child.fields.issuetype.name
                        })

        except Exception as e:
            print(f"Error processing {initiative_key}: {str(e)}", file=sys.stderr)
            continue

    return data


def generate_text_report(data):
    """Generate text-based hierarchical report from collected data with colors."""
    report_lines = []
    current_initiative = None
    current_phase_epic = None
    current_epic = None

    for row in data:
        if current_initiative != row['initiative_key']:
            if current_initiative is not None:
                report_lines.append("")
            current_initiative = row['initiative_key']
            # Blue text for initiatives with phase epic counts
            init_completed = row['initiative_completed_phase_epics']
            init_total = row['initiative_total_phase_epics']
            report_lines.append(f"{Fore.BLUE}{row['initiative_key']} - {row['initiative_summary']} ({init_completed}/{init_total} phase epics completed){Style.RESET_ALL}")
            current_phase_epic = None
            current_epic = None

        if current_phase_epic != row['phase_epic_key']:
            current_phase_epic = row['phase_epic_key']
            # Green text if all work epics are completed, otherwise magenta (purple)
            phase_completed = row['phase_epic_completed_epics']
            phase_total = row['phase_epic_total_epics']
            phase_color = Fore.GREEN if phase_completed == phase_total and phase_total > 0 else Fore.MAGENTA
            report_lines.append(f"    {phase_color}{row['phase_epic_key']} - {row['phase_epic_summary']} [{row['phase_epic_status']}] ({phase_completed}/{phase_total} epics completed){Style.RESET_ALL}")
            current_epic = None

        if current_epic != row['epic_key']:
            current_epic = row['epic_key']
            # Green text if all child tickets are completed, otherwise magenta (purple)
            completed = row['epic_completed_children']
            total = row['epic_total_children']
            epic_color = Fore.GREEN if completed == total and total > 0 else Fore.MAGENTA
            # Calculate percentage
            percentage = round((completed / total * 100)) if total > 0 else 0
            report_lines.append(f"        {epic_color}{row['epic_key']} - {row['epic_summary']} [{row['epic_status']}] ({completed}/{total} completed){Style.RESET_ALL} {Fore.WHITE}{percentage}%{Style.RESET_ALL}")

        # Default color for child tickets
        report_lines.append(f"            {row['child_key']} - {row['child_summary']} [{row['child_status']}]")

    return '\n'.join(report_lines)


def generate_csv_report(data, output_file):
    """Generate CSV report from collected data."""
    if not data:
        print("No data to write to CSV", file=sys.stderr)
        return

    fieldnames = [
        'initiative_key', 'initiative_summary',
        'initiative_total_phase_epics', 'initiative_completed_phase_epics',
        'phase_epic_key', 'phase_epic_summary', 'phase_epic_status',
        'phase_epic_total_epics', 'phase_epic_completed_epics',
        'epic_key', 'epic_summary', 'epic_status',
        'epic_total_children', 'epic_completed_children',
        'child_key', 'child_summary', 'child_status', 'child_type'
    ]

    with open(output_file, 'w', newline='', encoding='utf-8') as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(data)

    print(f"CSV report written to: {output_file}", file=sys.stderr)


def main():
    """Main entry point for the Jira summary report tool."""
    parser = argparse.ArgumentParser(
        description='Generate a hierarchical report of Jira Initiatives, their linked Epics, and all child tickets.',
        formatter_class=argparse.RawDescriptionHelpFormatter
    )

    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        '--project',
        type=str,
        help='Jira project key to fetch all Initiatives from (e.g., MYPROJ)'
    )
    group.add_argument(
        '--initiatives',
        type=str,
        help='Comma-separated list of Initiative ticket keys (e.g., INIT-123,INIT-456,INIT-789)'
    )

    parser.add_argument(
        '--output',
        type=str,
        help='Output CSV file path (e.g., report.csv). If not specified, prints to console.'
    )

    parser.add_argument(
        '--include-closed-initiatives',
        action='store_true',
        help='Include Initiatives with Done or Resolved status (excluded by default)'
    )

    parser.add_argument(
        '--graph',
        action='store_true',
        help='Generate a graphical chart output instead of text console output'
    )

    args = parser.parse_args()

    try:
        config = load_config()
        jira = connect_to_jira(config)

        if args.project:
            print(f"Fetching all Initiatives from project: {args.project}", file=sys.stderr)
            initiative_keys = get_initiatives_from_project(jira, args.project)
            if not initiative_keys:
                print(f"No Initiatives found in project {args.project}", file=sys.stderr)
                sys.exit(0)
            print(f"Found {len(initiative_keys)} Initiative(s): {', '.join(initiative_keys)}\n", file=sys.stderr)
        elif args.initiatives:
            initiative_keys = [key.strip() for key in args.initiatives.split(',') if key.strip()]
            if not initiative_keys:
                print("Error: No valid Initiative keys provided", file=sys.stderr)
                sys.exit(1)
        else:
            parser.print_help()
            sys.exit(1)

        data = collect_report_data(jira, initiative_keys, include_closed=args.include_closed_initiatives)

        if args.output:
            generate_csv_report(data, args.output)
        elif args.graph:
            graphical.generate_graphical_report(data)
        else:
            text_report = generate_text_report(data)
            print(text_report)

    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        print("\nPlease create a config.properties file with your Jira credentials.", file=sys.stderr)
        sys.exit(1)
    except ValueError as e:
        print(f"Configuration Error: {e}", file=sys.stderr)
        sys.exit(1)
    except ConnectionError as e:
        print(f"Connection Error: {e}", file=sys.stderr)
        sys.exit(1)
    except Exception as e:
        print(f"Unexpected Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
