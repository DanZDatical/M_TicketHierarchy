# 07 Questions Round 1 - Projection Tab Rework

Please answer each question below (select one or more options, or add your own notes). Feel free to add additional context under any question.

Context recap for this round:

- Baseline: the current uncommitted state of `jira_client.py` and `ui_components.py` (velocity config panel, dirty-red-border, Recalculate/Reset, ticket-membership sprint query in `get_sprints_for_velocity`).
- Goal (from `ImproveProjectionFeature.txt`): simplify baseline velocity for INT and DAT with hard-coded sprint lists, preserve dynamic derivation for other projects, block multi-project.
- Existing `VelocityCache.properties` already has single-project keys (e.g. `INT.closed_ticket_velocity`).

---

## 1. Sprint 118 is missing from both hard-coded lists

Both the DAT and INT hard-coded lists go 113, 114, 115, 116, 117, **119**, 120 — Sprint 118 is absent. How should the app treat this?

- [ ] (A) Intentional — the org skipped Sprint 118 entirely. Hard-coded lists are authoritative. If a Sprint 118 exists in Jira it should NOT appear in the dropdown for INT/DAT.
- [x] (B) Typo — Sprint 118 should be included. Both lists should be 113–120 contiguous.
- [ ] (C) Intentional skip, but velocity calculation should still include any closed tickets that happen to have been assigned to Sprint 118 if the user's range spans it (dropdown hides it; math includes it).
- [ ] (D) Other (describe)

## 2. What triggers the first-run seed for INT / DAT?

The requirement says: *"The velocity for DAT will be calculated and stored in a DAT-specific line in the VelocityCache.properties file on next run of the app using these defaults."* Which interpretation?

- [ ] (A) Auto-seed on first *tab render* per app launch: when the Projection tab is first displayed for project INT (or DAT) and no cached velocity exists yet, compute silently using the default 113→120 range and write to cache. No user click required.
- [ ] (B) Auto-seed on *app startup*: regardless of whether the user opens the Projection tab, at app launch, seed any missing INT/DAT cache entries using the defaults. (More expensive — runs the Jira query even if the tab is never viewed.)
- [x] (C) Manual-only: the user must click Recalculate once to seed. Until then the KPI cards show "Insufficient data."
- [ ] (D) Hybrid: auto-seed on first tab render, but only if the user has never touched the Recalculate button for that project. If cache exists (even partial), don't overwrite.
- [x] (E) Other (describe) This should not be rerun until the user clicks it again. Until then, the app will just used the saved values

## 3. Can the user still Recalculate / change sprint range for INT or DAT?

Once a velocity is seeded for INT/DAT, the text says "use the stored values on subsequent usages of the app without recalculation." Does the user retain the ability to recompute?

- [ ] (A) Yes, fully editable. Recalculate and Reset buttons work for INT/DAT just like for other projects. User can change start/end to any values from the hard-coded list and hit Recalculate; new values overwrite cache.
- [x] (B) Yes, editable but bounded. User can change start/end within the hard-coded list only. Recalculate works.
- [ ] (C) Read-only after seed. Dropdowns and buttons are disabled for INT/DAT; velocity is computed once and locked until cache file is edited manually.
- [ ] (D) Other (describe)

## 4. How should the hard-coded sprint list grow over time?

Sprints 121, 122, … will exist in the future. How should they get added to the INT/DAT dropdowns?

- [ ] (A) Code constant — update `jira_client.py` (or a dedicated module) when new sprints ship. Simple but requires a code change.
- [x] (B) Config-file driven — extract the hard-coded lists to a config file (e.g., `projection_sprints.properties` or a section in `config.properties`) that non-developers can edit.
- [ ] (C) Seed-plus-append — keep the hard-coded list as the "known good" baseline but also append any additional closed sprints discovered via the current ticket-membership query (so new sprints auto-appear).
- [ ] (D) Don't worry about it — I'll update code when needed.
- [ ] (E) Other (describe)

## 5. What exactly happens when multiple projects are selected?

The text says: *"the Projection tab should grey out and have a message in the middle in medium-large font saying 'Multiple Projects not supported for Projection'."*

- [x] (A) Show only the message (centered vertically and horizontally in the tab body). No velocity config panel, no KPI cards, nothing else rendered.
- [ ] (B) Render the velocity config panel and KPI cards but with all controls disabled and a banner overlay/message on top.
- [ ] (C) Show the message at the top, and below it show the velocity config panel in read-only mode (displaying whatever stored single-project values happen to match one of the selections, if any).
- [ ] (D) Other (describe)

## 6. VelocityCache key format now that multi-project is unsupported

Current `velocity_cache.py` builds keys by sorted-underscore-joining project keys (e.g. `INT_OPS.start_sprint=...`). With multi-project blocked, the key will always be a single project code.

- [ ] (A) Keep the joiner logic as-is (harmless — it produces single-project keys for single-project input). No code change; existing `INT.*` lines continue to work.
- [x] (B) Simplify `velocity_cache.py` to take a single project key (string), not a list. Minor refactor; removes dead multi-project code paths.
- [ ] (C) Other (describe)

## 7. Dirty-red-border behavior

Currently when the user changes a sprint dropdown away from the cached value, the dropdown gets a red border until Recalculate or Reset clears it. Does this behavior apply to the hard-coded-list branch too?

- [x] (A) Yes, same behavior for INT/DAT — red border when current selection ≠ cached value, cleared by Recalculate or Reset.
- [ ] (B) No, the red border is only meaningful for dynamically-derived projects. For INT/DAT the hard-coded list is the source of truth and red border is not shown.
- [ ] (C) Other (describe)

## 8. Proof artifacts for demo

What should I plan to demonstrate at the end? (Select all that apply.)

- [ ] (A) Screenshot: DAT project selected, Projection tab shows Liquibase Sprint 113 in Start, Liquibase Sprint 120 in End, both velocities populated from cache.
- [ ] (B) Screenshot: INT project selected, hard-coded INT Sprint list visible in dropdown.
- [ ] (C) Screenshot: a non-INT/DAT project (e.g., DEVX or OPS) showing dynamically-derived sprints in the dropdown (baseline behavior preserved).
- [ ] (D) Screenshot: INT + DAT (or any 2+ projects) selected — "Multiple Projects not supported for Projection" message centered, no other UI.
- [x] (E) VelocityCache.properties: file content after first-run seed showing DAT-prefixed and INT-prefixed entries.
- [x] (F) Unit tests: new tests covering hard-coded list selection, first-run seed, and multi-project guard logic.
- [ ] (G) Other (describe)

## 9. Anything else to capture?

Freeform — any constraints, preferences, or related concerns not covered above?
