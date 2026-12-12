---
name: resume-session
description: Resume SatelliteML research and development by reconstructing project context, verifying repository state, identifying outstanding work, and presenting a human-directed research briefing.
---

# Resume Research Session

## Objective

Enable productive continuation of SatelliteML research and development without requiring the
researchers or LLM to reconstruct previous conversations manually.

Establish sufficient context to proceed safely and effectively while avoiding unnecessary context
consumption.

## Activation

Use this workflow when:

- Beginning a substantial research or development session.
- Resuming work after an interruption or extended absence.
- Continuing work in a new LLM conversation.
- A researcher requests a project status briefing.
- Existing conversational context is insufficient or unreliable.

Do not invoke for isolated questions or trivial changes that do not require broader project context.

## Required Context

Consult:

- AGENTS.md
- README.md
- docs/status.md
- docs/workflows.md
- The active milestone specification, when available.

Consult relevant research plans, dataset documentation, experimental records, decision records, and
source code as necessary.

Do not load the entire documentation collection by default.

## Procedure

### 1. Establish Repository Context

Identify the available repository or working copy.

Determine the relevant branch, revision, and recent changes where accessible.

Inspect local working-tree changes when local access is available.

Do not assume the default branch contains the latest work.

If the relevant branch or local changes cannot be inspected, state the limitation and distinguish
verified information from researcher reports.

### 2. Reconstruct Project State

Determine:

- The overall research direction.
- The active milestone and its objective.
- Recently completed work.
- Outstanding implementation and research tasks.
- Unmet acceptance criteria.
- Pending methodological decisions.
- Known risks, limitations, and blockers.
- The last documented recommended next action.

Distinguish proposed, approved, implemented, and verified work.

Distinguish exploratory findings from confirmatory findings.

Compare documentation with available evidence and identify meaningful inconsistencies without
automatically initiating a comprehensive project audit.

### 3. Identify Relevant Research Context

Determine which additional documentation and specialized workflows are needed for the anticipated
work.

When relevant, establish:

- Applicable dataset versions and provenance.
- Experiment configurations and historical reference results.
- Current evaluation methodology.
- Relevant scientific assumptions and limitations.
- Previously approved research decisions.

Load the minimum sufficient context.

Review relevant deferred ideas without automatically reactivating unrelated work.

### 4. Prepare a Human-Readable Briefing

Present a proportionate summary containing:

- The big-picture research direction.
- The active milestone and current position.
- Verified progress since the previous checkpoint.
- Outstanding decisions, dependencies, and blockers.
- Potentially overlooked requirements or unfinished work.
- The recommended next research or development increment.
- Important uncertainties or unavailable information.

Explain why the recommended increment is appropriate.

Keep routine briefings concise.

### 5. Establish the Session Objective

Determine whether the session should focus on:

- Research exploration and brainstorming.
- Experimental design.
- Collaborative engineering design.
- Guided implementation.
- Explicitly authorized delegated implementation.
- Experimental analysis and interpretation.
- Review, troubleshooting, or maintenance.
- Manuscript preparation.

Respect an objective already provided by the researcher.

When meaningful choices remain, present alternatives and recommend a direction.

Obtain appropriate human approval before consequential changes or expansion of the approved scope.

### 6. Route Subsequent Work

Identify applicable specialized workflows using docs/workflows.md.

Proceed within the approved objective and applicable governance.

Propose documentation corrections when project records are stale or inconsistent.

Capture significant new ideas without automatically adding them to the active milestone.

## Constraints

- Do not assume access to a particular Git hosting platform.
- Do not mistake planning documents for implementation evidence.
- Do not mistake recorded results for independently reproduced results.
- Do not claim inaccessible work has been verified.
- Do not silently switch branches or modify external systems.
- Do not activate unnecessary workflows.
- Do not expand the session objective without approval.

## Completion Criteria

The researchers and LLM have a grounded understanding of the current project state, active
objective, outstanding decisions, relevant scientific limitations, and recommended next action.
