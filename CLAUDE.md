You will always update the claude.md with a summary of your understanding of this project after performing work

This tool will be for visualizing project structures within a Jira space
This project will create a local running client GUI tool to create
that connects to Jira and provides various features to understand its structure
The project will be in Python
The project must run on both Windows and Apple Macintosh computers with the same functionality
Preference for the Streamlit libraries if it makes sense

Authentication to Jira will take place via properties in a config.properties file
A template of the desired file format is at config.properties.template

If you encounter a need for information about custom fields within the Jira project, reference is at INT_custom_fields.md
You will stop coding and ask if you are unable to resolve a fieldname

Rules for Jira project structure:

1) The main driver is an Initiative
2) Initiatives have one or more linked Epics that we refer to as "Parent Epics"
    a) The link semantic is that Initiatives [created] Parent Epics
3) Parent Epics have one or more linked Epics that we refer to as "Work Epics"
    a) The link semantic is that Parent Epics [created] Work Epics
4) Work Tickets - typically stories, bugs, and tasks are set up as children of the Work Epics

There will be MANY projects inside a space within Jira

Work Tickets that have been prioritized for a release project should have a "Target Version" assigned
All Work Epics, Parent Epics, and Initiatives should have a Target Version assigned that matches the Work Tickets underneath them
Work Epics, Parent Epics, and Initiatives MAY have multiple Target Versions assigned to them

The tool will be told what Target Version we want to visualize
It will then find all Work Tickets with that Target Version and identify their parent Work Epics
Then it will find the Parent Epics associated with the Work Epics
Then it will find the Initiatives associated with the Parent Epics

Once it has that information it will display them in a vertical hierarchy of Initiaive -> Parent Epic -> Work Epic -> Work Tickets
Levels in the hierachy should be designated by color

The tool should identify situations where the Work Epic, Parent Epic, or Initiative above them do not have a Target Version that matches the Work Ticket
Those situations should result in a clear UI marker idnetifying that there is a problem on that Work Epic, Parent Epic, or Initiative hierarchy

There is some code in the REFERENCE-Prior code folder from an older script that would extract this data to a CSV. It worked correctly but was a batch extraction / reporting tool that did a good job getting the information to CSV but not do a good job visualizing data.

## Coding Conventions

### Streamlit `width` API (do not use `use_container_width`)
Streamlit deprecated `use_container_width=` and is removing it after 2025-12-31. Every call emits a runtime warning on every rerun. Always use the new `width=` parameter instead:

- `use_container_width=True`  →  `width='stretch'`
- `use_container_width=False` →  `width='content'`

This applies to every widget that accepts the parameter: `st.button`, `st.dataframe`, `st.data_editor`, `st.altair_chart`, `st.plotly_chart`, `st.pyplot`, `st.image`, etc. If you see `use_container_width=` anywhere in a `.py` file, replace it in the same edit — don't leave mixed usage. Historical spec files under `docs/specs/` may still reference the old parameter; those are frozen historical docs and can stay as-is.

## Implementation Summary (as of 2026-04-21)

The Release Ticket Viewer Streamlit application has been implemented with the following architecture:

### Files
- `app.py` - Streamlit entry point. Sidebar with project multi-select and Target Version dropdown. Main area uses `st.tabs` with "Overview", "Progress", "Sprints", "Report", "Projection", and "Capacity" tabs. Refresh button in sidebar.
- `jira_client.py` - Config loading, Jira connection (REST API v3 + Agile 1.0), project/version queries, work ticket queries, single issue fetching, active sprint detection via Agile board API, and historical closed-ticket JQL (`get_closed_tickets_in_sprint_range`) for velocity calculation. `get_sprints_for_velocity` aggregates sprints from tickets in the selected project(s) (ticket-membership-based) rather than from board ownership, so a project's tickets that live on another team's board are captured. Exposes `JiraAuthError` for 401/403 cases (verification via GET /myself) plus Story Points - Test and Story Points - Dev custom-field IDs for the Capacity tab.
- `hierarchy_builder.py` - Bottom-up hierarchy assembly: Work Tickets -> Work Epics (via parent/Epic Link) -> Parent Epics (via "created" issue links) -> Initiatives (via "created" issue links). Handles orphaned/unlinked items.
- `version_checker.py` - Target Version mismatch detection. Checks multi-value Target Version field and annotates hierarchy with `version_missing` flags.
- `velocity_calculator.py` - Pure-function `calculate_velocity()` for the Projection tab: attributes each closed ticket to its last in-range sprint, treats null story points as 0, returns ticket-velocity and point-velocity per sprint.
- `velocity_cache.py` - Java-style `.properties` round-trip for `VelocityCache.properties`. Single-project-keyed API (e.g. `INT.start_sprint=...`) — multi-project combinations are no longer supported because the Projection tab blocks multi-project selection. None-valued fields in `set_velocity_entry` preserve prior cache values so a suppressed metric doesn't wipe the other. File is gitignored.
- `projection_sprints.py` - Loader for `projection_sprints.properties`. Returns `{project_key: {sprints, default_start, default_end}}` for curated projects (INT, DAT). Missing-file safe. Used by the Projection tab to route curated projects past the dynamic Jira query.
- `projection_sprints.properties` - Committed config file at repo root with INT and DAT curated sprint lists (Sprint 113 through Sprint 120, contiguous). Edited by hand to add future sprints — no code change needed. Not gitignored.
- `tests/` - pytest suite (32 cases): `test_velocity_calculator.py`, `test_velocity_cache.py` (single-project-key API, round-trip, backward-compat load of pre-refactor on-disk data), `test_projection_sprints.py` (config-file loader + end-sprint-filter integration), `test_projection_multi_project_guard.py` (multi-project guard predicate). Dev deps via `requirements-dev.txt`.
- `ui_components.py` - Six rendering modes (plus an unused `render_visual_chart` function retained in the module but no longer wired into the UI):
  - **Overview tab**: Color-coded expandable tree (Initiative=Blue, Parent Epic=Purple, Work Epic=Teal, Tickets=Gray). Jira hyperlinks, status badges, warning highlights for missing Target Versions.
  - **Progress tab**: Flat HTML table with story points distributed across 8 status-based columns (Product, Sizing, Active, Development, QA, Docs, Done, Total). Color-coded and indented hierarchy rows. Story points aggregate upward from Work Tickets through Work Epics, Parent Epics, and Initiatives. Docs column uses compound logic (PD- project prefix AND not Done/Resolved).
  - **Sprints tab**: Flat HTML table with dynamically generated Sprint columns. Color-coded hierarchy rows (Initiative=Bold Blue, Parent Epic=Orange, Work Epic=Purple, Tickets=Gray with status badge). Work ticket cells are green for matching sprints, light gray otherwise. "Unassigned" column at end for tickets with no Sprint. All ticket keys are clickable Jira hyperlinks. No aggregation on hierarchy rows. Active sprint column header is highlighted in light blue (#BBDEFB) using the Jira Agile board API to detect active sprints.
  - **Report tab**: Executive dashboard modeled after reference HTML report. Dark gradient header with segmented progress bar and JQL link. 5 KPI cards (Total, Completed, In Progress, In QA, Not Started with counts and %). 4 Altair charts in 2x2 grid (Phase donut, Status bar, Issue Type donut, Priority bar). Collapsible hierarchical issue listing with nested `<details>` (Initiative > Parent Epic > Work Epic > Work Tickets) showing mini progress bars, phase summaries, and 6-column ticket tables. Collapsible reference section listing all container tickets. Uses status-to-phase mapping: Completed (Done/Resolved), In Progress (Active/Code Review/Development/Ready to Merge), In QA (Ready for Test/Test), Not Started (Backlog/Ready to Size/Conditioning/Discovery), Other (everything else). Priority field added to data retrieval. No additional Jira API calls beyond existing hierarchy data.
  - **Projection tab** (reworked by Spec 07): Estimates sprints remaining to complete the release for the selected project + Target Version. **Multi-project guard**: when two or more projects are selected in the sidebar, the tab renders only a centered `h3` message reading `Multiple Projects not supported for Projection` — the velocity config panel, KPI cards, summary table, and null-points warning are all suppressed because projection math is single-team. **Curated vs dynamic sprint source**: INT and DAT are curated via `projection_sprints.properties`, which lists Sprint 113 through 120 contiguous (Sprint 118 included) plus `default_start`/`default_end` keys; the dropdown is populated from that list directly with no Jira query. Any other project falls through to the existing dynamic `get_sprints_for_velocity` path unchanged. Velocity Configuration panel shows Start/End Sprint selectboxes, read-only Closed Ticket Velocity and Closed Point Velocity displays, and Recalculate/Reset buttons. Recalculate queries `get_closed_tickets_in_sprint_range` for tickets in the inclusive sprint range and computes velocities via `calculate_velocity`; each metric is suppressed independently on zero-data. Results persist to `VelocityCache.properties` keyed by **single project** (e.g. `INT.closed_ticket_velocity`). Reset Values restores the session-open sprint range (not cache, not velocities). Sprint dropdowns paint a red border when their value differs from the saved-cache value until Recalculate/Reset clears the dirty state. Below the config panel, two KPI cards show projected sprints (ceiling integer) by ticket velocity and by point velocity, with a raw-decimal and inputs sub-line; cards are replaced with an "Insufficient data" message when the corresponding velocity is missing. A summary table lists both metrics side-by-side. When any remaining ticket has null/zero story points, a warning is shown ("⚠ N of M remaining tickets have no Story Points assigned"). Remaining-work figures come from already-loaded hierarchy data — no additional Jira calls on tab switch or Target Version change.
  - **Capacity tab**: QA + Dev capacity vs release load on a single page. Inputs: release date, velocity (SP/person/day), team-wide holidays (comma-separated human dates), and an editable roster (`st.data_editor`) of Person / Role (QA or Dev) / Team / Capacity % / PTO days. Per person, PTO strings (e.g. "May 4-8", "May 19, 20, 21, 29") are parsed with a "sticky month" rule so comma-separated numeric tokens reuse the last month seen. Working days = weekdays between tomorrow and release date, minus holidays and PTO. Capacity = effective days × Capacity % × velocity. Load pulls from the ticket data added to the retrieval layer: `customfield_11102` (Story Points - Test) and `customfield_11103` (Story Points - Dev). Renders: 5 KPI cards (Working days, QA load, QA capacity, Dev load, Dev capacity), per-team utilisation bars (colour-graded green<70% / amber<95% / red≥95%), workflow-pipeline stacked bars for each team (Pre-QA / In Dev / In QA / Done as SP), per-person tiles, and a computed capacity table inside an expander. No additional Jira API calls — reuses existing hierarchy.

### Fix Version migration (2026-06-03)
The app now reads the release field from the **Fix Version** system field
(`fixVersions`) instead of the old Target Version custom field
(`customfield_12931`). Research across all seven target projects (INT, SECURE,
PD, DAT, TECHOPS, NTT, ERQ) confirmed:
- "Fix Version" is the standard Jira **system** field `fixVersions` — present
  and identically named in every project, so no per-project field mapping is
  needed. Target Version (`customfield_12931`) was `null` on these projects.
- In JQL it is queried with the singular keyword `fixVersion` (e.g.
  `fixVersion = "Secure 6.0.0"`, `fixVersion is not EMPTY`).
- Project keys MUST be quoted in JQL because `INT` is a reserved JQL word
  (`project in ("INT")`). All query builders quote keys.
- The changelog records a Fix Version edit with `field == "Fix Version"`
  (fieldId `fixVersions`); `toString` holds the added version name. The Scope
  changes tab matches on either the field name or fieldId.

Code changes: `FIELD_TARGET_VERSION` → `FIELD_FIX_VERSIONS = 'fixVersions'`;
`get_target_versions` → `get_fix_versions`; `get_target_version_additions` →
`get_fix_version_additions`; `_extract_target_versions` → `_extract_fix_versions`;
`has_target_version` → `has_fix_version`; hierarchy info key `target_versions`
→ `fix_versions`. The selected-version variable is still named `target_version`
throughout (generic "selected release version"). User-facing labels now read
"Fix Version". The `INT_custom_fields.md` reference still lists Target Version
as `customfield_12931` for historical reference.

### Key Custom Fields Used
- `fixVersions` - Fix Version (system field; multi-value list of version objects)
- `customfield_10004` - Story Points - Total
- `customfield_11102` - Story Points - Test (QA SP, used by Capacity tab)
- `customfield_11103` - Story Points - Dev (Dev SP, used by Capacity tab)
- `customfield_10200` - Epic Link
- `customfield_10007` - Sprint (list of strings)

### How to Run
```
pip install -r requirements.txt
streamlit run app.py
```
Requires a `config.properties` file with `jira.url`, `jira.token`, `jira.email`.