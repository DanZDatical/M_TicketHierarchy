# 07-spec-projection-rework.md

## Introduction/Overview

The Projection tab's baseline velocity inputs are currently derived at runtime from a ticket-membership Jira query. That dynamic derivation is expensive, non-deterministic across query windows, and introduces accidental sprints into the dropdowns for the two projects we care most about (INT and DAT). This rework replaces the dynamic sprint discovery with a **curated, config-driven sprint list** for INT and DAT specifically, preserves the existing dynamic discovery for all other projects, and blocks multi-project selection outright (velocity math is not meaningful across combined projects).

The primary goal is to make the Projection tab produce stable, reproducible baseline velocity numbers for INT and DAT with zero dependence on the state of Jira's sprint metadata, while keeping the tab usable for one-off / non-team projects via the existing dynamic path.

## Goals

1. For project **DAT**, show a hard-coded curated sprint list (Liquibase Sprint 113 through 120) in Start/End dropdowns instead of a dynamic Jira query.
2. For project **INT**, show a hard-coded curated sprint list (INT Sprint 113 through 120) in Start/End dropdowns instead of a dynamic Jira query.
3. Move the curated lists and their default start/end into an editable config file (`projection_sprints.properties`) so non-developers can add future sprints without a code change.
4. Preserve the existing ticket-membership-based dynamic sprint derivation for **all other single projects** with no behavioral change.
5. Block multi-project selection: when more than one project is selected in the sidebar, the Projection tab renders only a centered message and no controls.
6. Simplify `velocity_cache.py` to a single-project-key API now that multi-project combinations are unreachable from this tab.

## User Stories

- **As a DAT release manager**, I want the Projection tab to always offer the same curated range of Liquibase Sprints so that my velocity baseline is reproducible between app launches and survives changes to Jira's sprint metadata.
- **As an INT release manager**, I want the same curated behavior for my team's INT Sprints so my velocity baseline isn't accidentally polluted by ad-hoc sprints.
- **As a release manager for a non-INT/non-DAT project** (DEVX, OPS, etc.), I want the Projection tab to continue deriving sprints dynamically so I can still get projections without needing someone to curate a list for my project.
- **As any user**, I want a clear, unambiguous message when I've selected multiple projects so I don't waste time wondering why the tab looks broken.
- **As a team lead**, I want to add new sprints to the curated INT/DAT lists by editing a config file rather than filing a code change.

## Demoable Units of Work

### Unit 1: Multi-project guard

**Purpose:** Block the Projection tab from rendering any velocity UI when more than one project is selected in the sidebar, and replace it with a centered medium-large-font message. Serves users who accidentally select multiple projects and prevents us from shipping incorrect cross-project velocity math.

**Functional Requirements:**
- The system shall detect when the sidebar has more than one selected project before rendering any other Projection-tab content.
- The system shall render a centered message reading "Multiple Projects not supported for Projection" in a medium-large font (Streamlit default `h3` or equivalent) when multi-project is detected.
- The system shall suppress the velocity config panel, KPI cards, summary table, and null-points warning in the multi-project state.
- The system shall return the tab to normal rendering as soon as the selection is reduced back to a single project.

**Proof Artifacts:**
- Unit test: `tests/test_projection_multi_project_guard.py` verifies the guard branch selection given `len(selected_project_keys) > 1`.
- Screenshot saved to `docs/specs/07-spec-projection-rework/06-proofs/` showing two projects selected and the centered message rendered alone.

### Unit 2: Curated sprint list for INT and DAT via config file

**Purpose:** Replace dynamic sprint derivation for INT and DAT with a deterministic, externally-editable curated list so baseline velocity inputs are reproducible and team-controlled.

**Functional Requirements:**
- The system shall load curated sprint lists from a file named `projection_sprints.properties` located in the same working directory as `config.properties`.
- The file format shall be Java-style properties with the following keys per curated project (illustrative):
  - `DAT.sprints=Liquibase Sprint 113,Liquibase Sprint 114,Liquibase Sprint 115,Liquibase Sprint 116,Liquibase Sprint 117,Liquibase Sprint 118,Liquibase Sprint 119,Liquibase Sprint 120`
  - `DAT.default_start=Liquibase Sprint 113`
  - `DAT.default_end=Liquibase Sprint 120`
  - `INT.sprints=INT Sprint 113,INT Sprint 114,INT Sprint 115,INT Sprint 116,INT Sprint 117,INT Sprint 118,INT Sprint 119,INT Sprint 120`
  - `INT.default_start=INT Sprint 113`
  - `INT.default_end=INT Sprint 120`
- The system shall include **Sprint 118** in both INT and DAT curated lists (ImproveProjectionFeature.txt's omission treated as a typo per questions Round 1 Q1).
- The system shall, when exactly one project is selected and that project has a curated list in the file, populate the Start Sprint and End Sprint dropdowns exclusively from the curated list (ignoring Jira-derived sprints).
- The system shall, when exactly one project is selected and that project is NOT curated, continue to derive the dropdown contents via the existing `get_sprints_for_velocity` ticket-membership query with no behavior change.
- The system shall select the curated `default_start` and `default_end` as the initial dropdown values when no cache entry exists for the project.
- The system shall restrict End Sprint to the same naming group as Start Sprint with a strictly higher numeric suffix (preserving the existing `_filter_end_sprint_options` rule — which is a no-op for the curated case since all entries share a prefix).
- The system shall allow the user to change the Start/End to any sprint within the curated list and click Recalculate to compute/persist velocity.
- The system shall retain the dirty-red-border behavior: any Start/End value differing from the cache value gets a red border until Recalculate or Reset clears the dirty state.
- The system shall ship a default `projection_sprints.properties` checked into the repo so new installs have INT/DAT curated without manual setup.

**Proof Artifacts:**
- `projection_sprints.properties` committed to repo showing the INT and DAT curated entries including Sprint 118.
- Unit test: `tests/test_projection_sprint_config.py` covering:
  - parsing of `projection_sprints.properties` into a `{project_key: {sprints, default_start, default_end}}` dict;
  - curated-list routing when project is DAT or INT;
  - fall-through to dynamic derivation for a non-curated project key (e.g., `DEVX`);
  - correct default start/end selection when no cache exists.
- `VelocityCache.properties` file content captured after clicking Recalculate for DAT (defaults 113→120) showing a `DAT.start_sprint`, `DAT.end_sprint`, `DAT.closed_ticket_velocity`, `DAT.closed_point_velocity` block. Stored alongside the existing INT.* block.

### Unit 3: Single-project-key velocity cache

**Purpose:** Simplify `velocity_cache.py` to take a single project key (string) rather than a list of project keys now that multi-project combinations can never reach the cache layer. Removes dead code paths and clarifies the contract.

**Functional Requirements:**
- The system shall change the public `velocity_cache` API to accept a single project key (`str`) instead of a list of keys.
- The system shall keep the on-disk `VelocityCache.properties` format unchanged (single-project entries like `INT.closed_ticket_velocity` continue to round-trip correctly).
- The system shall preserve the None-means-leave-unchanged semantic in `set_velocity_entry` so suppressing one metric does not wipe the other.
- All call sites in `ui_components.py` shall be updated to pass a single project key.

**Proof Artifacts:**
- Unit test updates in `tests/test_velocity_cache.py`: existing multi-project-list test cases simplified to single-key signature; new round-trip test demonstrates an existing `INT.*` cache file loads cleanly under the new API.
- Diff review: `velocity_cache.py` shows removal of `_project_combination_key` and sorted-join logic; call sites in `ui_components.py` pass `project_keys[0]` or equivalent.

## Non-Goals (Out of Scope)

1. **Auto-seed of velocity on app launch or first tab render.** The user must still click Recalculate to populate the cache (same trigger model as non-curated projects). No silent background calculations.
2. **Multi-project velocity calculation.** Combined-project velocity is out of scope — the tab explicitly refuses this case.
3. **Changes to the Overview / Progress / Sprints / Report tabs.** No other tab is modified.
4. **Changes to the cross-release velocity semantics.** Velocity still spans releases (team-level throughput metric); only the remaining-work numerator is Target-Version-specific. This rework does not alter that split.
5. **UI to edit `projection_sprints.properties` from within the app.** The file is edited by hand; no admin screen, no validation UI.
6. **Automatic inclusion of newly-discovered Jira sprints into curated lists.** Option 4C (seed-plus-append) was explicitly rejected. Curated lists are fully manual.
7. **Deletion or migration of existing VelocityCache.properties data.** Pre-existing `INT.*` lines remain valid and are preserved.

## Design Considerations

- **Centered multi-project message.** Use a Streamlit container with vertical padding (e.g., `st.markdown` with inline CSS or `st.empty()` + padding) to vertically center the message in the main tab body. Render the text at Streamlit `h3`-equivalent size (≈1.17rem). Text: exactly `Multiple Projects not supported for Projection`.
- **Dropdown visual consistency.** The curated path should produce Start/End dropdowns visually indistinguishable from the dynamic path — same widths, same red-border behavior on dirty state, same read-only velocity displays alongside.
- **Config file discoverability.** `projection_sprints.properties` sits next to `config.properties` so users who already know how to edit config find it immediately. It is committed (unlike `config.properties` which is gitignored) so team defaults ship with the app.

## Repository Standards

- **Python style.** Match existing modules: module-level docstrings, function-level docstrings, light type hints where present elsewhere, `pathlib.Path` for file I/O, `encoding='utf-8'` on file opens.
- **Testing.** Pytest-based, located in `tests/`. Pure-function logic tested directly; Streamlit rendering logic is not unit-tested (follows existing pattern — `velocity_calculator.py` and `velocity_cache.py` have tests; `ui_components.py` does not).
- **Properties file handling.** Reuse the escaping/unescaping conventions from `velocity_cache.py` for the new `projection_sprints.properties` loader (handles spaces in sprint names like `INT Sprint 113`). Either reuse the helpers directly or factor a shared `properties_io.py` module.
- **Commit conventions.** `feat:` / `refactor:` / `test:` prefixes, short imperative subject, matching current `a6d8a80`, `b0d48c1`, `a5fc5eb` style.
- **CLAUDE.md update.** Update the Implementation Summary section in `CLAUDE.md` to reflect the new curated-list behavior, new config file, and simplified cache API (per project instruction requiring summary updates after every work session).

## Technical Considerations

- **New module.** Add `projection_sprints.py` with a public `load_projection_sprints(path=Path('projection_sprints.properties'))` returning `{project_key: {'sprints': [str], 'default_start': str, 'default_end': str}}`. Handle missing file gracefully (return empty dict — all projects fall through to dynamic).
- **Routing predicate.** In the Projection tab render function, after the multi-project guard, look up `curated_config.get(project_keys[0])`:
  - Hit → use curated sprints; seed dropdown defaults from `default_start`/`default_end` if no cache entry exists.
  - Miss → call `get_sprints_for_velocity(client, project_keys)` as today.
- **Recalculate flow under curated config.** `calculate_velocity` receives the list of sprint names between the chosen Start and End inclusive. That list is derived from the curated `sprints` array (sliced by index of Start/End), not from the full Jira-discovered set. This guarantees that sprints the user has curated OUT of their baseline (hypothetical "ignored" sprints) don't sneak back into the velocity math.
- **`get_closed_tickets_in_sprint_range` compatibility.** The existing function accepts a list of sprint names and queries closed tickets assigned to any of them. No change needed — the curated list is simply a different source for that name list.
- **`velocity_cache.py` refactor surface.** Drop `_project_combination_key`, change `get_velocity_entry(cache, project_keys)` → `get_velocity_entry(cache, project_key)`, same for `set_velocity_entry`. Call sites: two in `ui_components.py` (recalc handler, initial load). Tests in `tests/test_velocity_cache.py` update accordingly.
- **Dirty-red-border compatibility.** The existing `_inject_dirty_border_css` and dirty-detection logic compares `session_state['projection_start_sprint']` vs the saved cache value. That comparison works regardless of whether options came from curated or dynamic sources — no change required.
- **Sprint 118 inclusion.** Default `projection_sprints.properties` ships with 113–120 contiguous (typo correction per Round 1 Q1).

## Security Considerations

- `projection_sprints.properties` contains no secrets — only sprint name strings. Safe to commit to the repo.
- No new Jira API calls are introduced on the curated path; if anything, this rework *reduces* Jira load for INT/DAT since we no longer run `get_sprints_for_velocity` for those projects.
- No change to credential handling; `config.properties` is unaffected.

## Success Metrics

1. **Reproducibility:** For INT and DAT, the Start/End dropdown contents are identical across app launches and independent of Jira sprint metadata state (100% deterministic).
2. **Jira load reduction:** Dropdown population for INT/DAT requires zero Jira API calls (down from the current `get_sprints_for_velocity` query).
3. **Zero regression for non-curated projects:** A project with no entry in `projection_sprints.properties` (e.g., DEVX) produces the same dropdown contents as before this rework.
4. **Multi-project guard coverage:** 100% of code paths that render Projection content are short-circuited when `len(selected_project_keys) > 1`.
5. **Test coverage:** New tests for curated-list routing, multi-project guard, and single-project cache API all pass; existing tests remain green.

## Open Questions

No open questions at this time. Resolved in Round 1 review:

- **Config file**: separate file named `projection_sprints.properties` alongside `config.properties`.
- **Git status**: `projection_sprints.properties` is committed to the repo with INT and DAT defaults so every clone has curated lists without manual setup.
- **Multi-project message typography**: Streamlit `h3`-equivalent (≈1.17rem).
