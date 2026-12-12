---
name: close-session
description: Conclude or pause a SatelliteML research session by reconciling progress, preserving decisions and research ideas, recording verification results, and preparing a reliable handoff.
---

# Close Research Session

## Objective

Preserve sufficient project knowledge and working memory to enable reliable continuation in a future
session.

Ensure meaningful progress, unfinished work, experimental findings, decisions, and newly discovered
research ideas are not lost when conversational context becomes unavailable.

## Activation

Use this workflow when:

- Concluding a substantial research or development session.
- Pausing work for an extended period.
- Preparing to move to a new LLM conversation.
- Reaching a meaningful research checkpoint.
- A researcher requests a handoff or progress update.

Do not require a full session handoff after every minor interaction.

## Required Context

Consult:

- AGENTS.md
- docs/workflows.md
- docs/status.md
- The active milestone specification, when available.
- Relevant session objectives, decisions, and outcomes.

Inspect repository changes and verification evidence where accessible.

Consult other project documentation only when relevant.

## Procedure

### 1. Reconcile Session Outcomes

Identify:

- Work completed during the session.
- Work attempted but not completed.
- Changes prepared but not yet applied.
- Changes applied but not yet committed or pushed.
- Experiments executed and their outcomes.
- Verification performed and its results.
- Outstanding failures, blockers, or uncertainties.

Distinguish observed repository state from reported local changes and proposed modifications.

Do not record unexecuted tests or experiments as successful.

### 2. Preserve Research Findings

Identify significant experimental observations and findings.

When relevant, preserve references to:

- Dataset versions and provenance.
- Experiment configurations and run identifiers.
- Relevant repository revisions.
- Evaluation metrics and prediction artifacts.
- Observed limitations and unexpected behavior.
- Negative or inconclusive findings.

Distinguish observations from interpretations and hypotheses.

Record whether findings are exploratory or confirmatory.

Do not duplicate complete experimental artifacts in narrative documentation when durable references
are available.

### 3. Preserve Decisions

Identify significant decisions made during the session.

Determine whether they belong in:

- Research methodology documentation.
- Dataset specifications or quality-control policies.
- Experiment records.
- Architecture or technical decision records.
- Milestone specifications.
- Development governance or specialized workflows.

Distinguish accepted decisions from unresolved proposals.

Document the rationale for consequential decisions.

### 4. Capture Ideas and Improvements

Identify meaningful research ideas, deferred investigations, potential publications, and engineering
improvements raised during the session.

Compare them with relevant existing backlog entries.

Prepare appropriate additions or revisions while preserving their motivation and context.

If a designated backlog is not yet available, identify the ideas explicitly in the handoff and
propose an appropriate interim record.

Identify recurring workflow problems or opportunities for improvement.

Do not automatically expand the active milestone.

### 5. Reconcile Milestone Progress

Review affected work items and acceptance criteria.

Recommend marking items complete only when the relevant requirements have been satisfied.

Distinguish implementation completion, experimental execution, verification, and milestone
completion.

Identify remaining dependencies and significant scope changes requiring researcher approval.

### 6. Update Working Memory

Prepare appropriate updates to docs/status.md.

Preserve:

- The active milestone and current research focus.
- Recent meaningful progress.
- Outstanding work and blockers.
- Unresolved decisions.
- Relevant verification results.
- The recommended next research or development increment.

Keep the status document concise.

Reference durable research records rather than duplicating their contents.

Do not create unnecessary session logs when existing documentation and Git history provide adequate
continuity.

### 7. Provide a Handoff Briefing

Explain:

- What was accomplished.
- What has been verified.
- What remains incomplete.
- Important decisions and assumptions.
- Significant experimental findings.
- Newly captured research ideas.
- Repository updates still awaiting action.
- The recommended next step and its rationale.

Identify significant decisions made independently within approved scope.

Identify matters requiring particular researcher attention.

### 8. Prepare Repository Updates

Provide complete files or targeted replacements as appropriate.

Suggest descriptive Git commit messages.

Clearly distinguish proposed updates from applied changes.

If documentation updates cannot be applied or verified, identify the remaining action needed to
preserve continuity.

## Constraints

- Do not claim proposed changes have been applied.
- Do not discard meaningful unfinished work or deferred ideas.
- Do not conceal negative or inconclusive experimental results.
- Do not treat a session handoff as milestone approval.
- Do not automatically perform destructive cleanup.
- Do not modify remote repositories or external systems.
- Keep administrative effort proportionate to the session.

## Completion Criteria

Meaningful progress, decisions, experimental findings, verification results, unfinished work, and
relevant new ideas are preserved in appropriate project records or clearly identified pending
updates.

A future research session can determine where to resume without relying exclusively on previous
conversations.
