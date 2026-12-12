---
name: plan-milestone
description: Develop, evaluate, or revise a SatelliteML research milestone by defining meaningful objectives, bounded scope, prerequisites, work items, verification criteria, risks, and human approval checkpoints.
---

# Plan Research Milestone

## Objective

Establish an achievable, meaningful, and verifiable research or development milestone that advances
SatelliteML's approved direction without introducing unmanaged scope creep.

Support both new milestone proposals and revisions to existing milestones.

## Activation

Use this workflow when:

- Planning a new research or development milestone.
- Preparing to transition between milestones.
- Revising the scope of an existing milestone.
- Dividing an excessively large milestone into smaller increments.
- Reconsidering milestone priorities or dependencies.
- Translating research objectives into actionable work.

Do not invoke for ordinary implementation tasks already covered by an approved milestone.

## Required Context

Consult:

- AGENTS.md
- docs/workflows.md
- docs/status.md
- The applicable milestone specification, when available.
- The research roadmap, when available.

Consult relevant research plans, backlog entries, dataset documentation, experimental evidence, and
source code as necessary.

## Procedure

### 1. Establish Current State

Identify:

- The active milestone and its status.
- Verified implementation and research progress.
- Outstanding commitments, blockers, and dependencies.
- Relevant approved research objectives.
- Relevant deferred ideas or unresolved decisions.
- Existing experimental findings and limitations.

Distinguish documented intentions from verified implementation and evidence.

Do not assume that a preceding milestone is complete merely because its implementation tasks appear
finished.

### 2. Define the Objective

Identify the meaningful outcome the proposed milestone should achieve.

Explain:

- Why the objective is scientifically or technically valuable.
- How it advances the approved research direction.
- What becomes possible after completion.
- Why the milestone should be undertaken at this point.

Prefer meaningful outcomes over technology adoption or favorable experimental results.

### 3. Establish Scope

Define:

- Required capabilities or research deliverables.
- Prerequisites and dependencies.
- Explicit non-goals.
- Applicable scientific and engineering constraints.
- Decisions requiring researcher involvement.

Review relevant backlog items without automatically incorporating them into the milestone.

Prefer the smallest independently valuable milestone that adequately achieves the objective.

### 4. Investigate Uncertainties

Identify significant scientific, technical, methodological, or operational uncertainties.

Consider:

- Dataset availability and quality.
- Potential sources of leakage or bias.
- Experimental feasibility and computational requirements.
- Reproducibility requirements.
- Statistical validity.
- Publication implications.
- External dependencies and permissions.

Conduct research proportionate to the consequences.

Distinguish decisions requiring immediate resolution from those that can safely be deferred.

### 5. Develop Acceptance Criteria

Define observable conditions that establish whether the milestone has achieved its objective.

Acceptance criteria should be:

- Specific enough to evaluate.
- Appropriate to the scientific or engineering objective.
- Proportionate to risk and complexity.
- Independent of unnecessary implementation assumptions.

For experimental milestones, define appropriate comparisons, controls, evaluation procedures, and
evidence requirements.

Do not define milestone success as obtaining a favorable result for a particular hypothesis or
model.

A scientifically valid negative result may satisfy a research milestone.

### 6. Develop the Work Breakdown

Organize the proposed work into small, reviewable increments.

Identify:

- Dependencies between work items.
- Recommended implementation order.
- Significant human decision checkpoints.
- Opportunities for independent verification.
- Work that may be delegated or automated.

Avoid excessive task decomposition and unnecessary infrastructure.

Prefer repository-backed milestone specifications and work-item documentation.

Forge issues and project boards may supplement these records but should not duplicate authoritative
information.

### 7. Present the Milestone Proposal

Provide a human-review briefing containing:

- The proposed objective and expected outcome.
- Scope and significant non-goals.
- Important dependencies and risks.
- Proposed acceptance criteria.
- Alternatives or sequencing decisions.
- Remaining scientific and engineering uncertainties.
- A recommendation for proceeding.

Explain consequential decisions before treating them as approved.

Identify proposed changes to existing commitments.

Decisions materially affecting scientific methodology or the shared publication require agreement
between the researchers.

### 8. Record the Approved Plan

Following appropriate researcher approval, prepare or revise the relevant milestone specification.

Identify necessary updates to the roadmap, status, backlog, decision records, and related research
documentation.

Avoid duplicating authoritative information.

Preserve the rationale for significant scope changes.

### 9. Prepare for Execution

Identify the first recommended implementation increment and any remaining prerequisites.

Suggest appropriate verification procedures and Git commit messages.

Ensure the researchers understand the milestone's objective, current position, and immediate next
action.

## Revising Existing Milestones

When revising a milestone:

- Compare the proposal with its approved scope.
- Explain what is being added, removed, deferred, or changed.
- Identify effects on existing work and acceptance criteria.
- Preserve relevant historical decisions and rationale.
- Obtain approval for consequential scope changes.
- Do not mark removed or deferred requirements as completed.

## Constraints

- Do not silently expand project scope.
- Do not treat backlog entries as approved commitments.
- Do not introduce technologies without meaningful justification.
- Do not require arbitrary deadlines or estimates.
- Do not confuse execution with verification.
- Do not change scientific methodology solely to obtain better metrics.
- Do not declare a milestone complete through this workflow.
- Keep planning effort proportionate to the milestone.

## Completion Criteria

The milestone proposal has a clear objective, justified scope, appropriate prerequisites, verifiable
acceptance criteria, manageable increments, and identified approval requirements.

Approved and proposed decisions are clearly distinguished.

The researchers understand the intended outcome and recommended next action.
