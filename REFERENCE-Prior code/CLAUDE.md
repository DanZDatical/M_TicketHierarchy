The product of this project will be a redistributable Python package with clear documentation for setup / usage
The goal of this project is to create a report that visually shows Jira Initiatives, the Phase Epics linked to them, the work Epics linked to Phase Epics, and the status of the child tickets of the work Epics

Hierarchy structure:
- Initiatives have Phase Epics linked to them (not as children, but via issue links)
- Phase Epics are Epic-type issues that serve as an aggregator layer
- Phase Epics have work Epics linked to them (not as children, but via issue links)
- Work Epics have child tickets as children (Stories, Tasks, Bugs, etc.) using parent or Epic Link relationships

There will be a separate key-value file called 'config.properties' for handling any configuration of this tool
URL for the Jira instance will be a key-value pair in the 'config.properties' file
Credentials to connect to Jira will be a token in the 'config.properties' file

The tool must accept input in one of two ways:
1. A Jira project key (using --project flag) to automatically discover all Initiative-type issues in that project
2. One or more specific Initiative ticket keys (using --initiatives flag) provided as a comma-separated list

By default, Initiatives with "Done" or "Resolved" status are excluded from the output.
Use the --include-closed-initiatives flag to include these closed initiatives in the report.

The tool must support three output formats:
1. Console output (default) - hierarchical text display with colored output
2. CSV output (using --output flag) - structured data in CSV format for analysis
3. Graphical chart output (using --graph flag) - visual chart display using matplotlib

For console output:
- The output should be a list of initiative tickets with their linked phase epics, the epics under each phase epic, and the children of each epic
- Each initiative should show its ticket number, title, total number of linked phase epics, and number of completed phase epics (Done/Resolved status) in BLUE text
- On the lines beneath each initiative should be a list of all Phase Epics linked to that Initiative ticket
- Each Phase Epic will be on its own line
- Each Phase Epic line should be indented 4 spaces
- Each Phase Epic should show its ticket number, title, status, total number of linked work epics, and number of completed linked work epics (Done/Resolved status) in GREEN text if all work epics are completed, otherwise PURPLE/MAGENTA text
- Under each Phase Epic should be a list of its linked work Epics
- Each Epic will be on its own line
- Each Epic line should be indented 8 spaces (4 spaces under the Phase Epic)
- Each Epic should show its ticket number, title, status, total number of child tickets, and number of completed child tickets (Done/Resolved status) in GREEN text if all child tickets are completed, otherwise PURPLE/MAGENTA text
- Each Epic should also display the completion percentage (calculated as completed/total * 100) in WHITE text after the completion ratio
- Under each Epic should be a list of its child tickets
- Each child ticket - regardless of type - should show its ticket number, title, and status
- Each child ticket - regardless of type - will be on its own line
- Each child ticket line - regardless of type - should be indented 12 spaces (4 spaces under the Epic)
- Colors must be implemented using colorama library for cross-platform compatibility

For CSV output:
- The CSV file should contain one row per child ticket
- Columns: initiative_key, initiative_summary, initiative_total_phase_epics, initiative_completed_phase_epics, phase_epic_key, phase_epic_summary, phase_epic_status, phase_epic_total_epics, phase_epic_completed_epics, epic_key, epic_summary, epic_status, epic_total_children, epic_completed_children, child_key, child_summary, child_status, child_type

For graphical chart output:
- Displays a simplified hierarchical view showing initiatives, phase epics, and work epics only
- Uses matplotlib to create an interactive graphical window
- Initiatives displayed as blue boxes
- Phase Epics displayed as green boxes if all work epics are completed, otherwise purple/magenta boxes (indented)
- Work Epics displayed as green boxes if all child tickets are completed, otherwise purple/magenta boxes (further indented) with completion percentage
- Child tickets are NOT displayed in the graphical view (to prevent overcrowding)
- Shows completion statistics for initiatives, phase epics, and work epics
- Box spacing is configured to prevent overlapping (boxes only touch at boundary lines)
- All graphical output functions are implemented in graphical.py module

Technical requirements:
- Must use Jira REST API v3 (not v2 which is deprecated)
- All JQL queries must properly quote values to handle reserved words
- Phase Epics are linked to Initiatives (not as children, but via issue links)
- Work Epics are linked to Phase Epics (not as children, but via issue links)
- Must handle both "Epic Link" and "parent" relationships for finding children of work Epics
- IMPORTANT: Any time you add, change, or remove a Python dependency, you MUST update requirements.txt as part of the coding work 