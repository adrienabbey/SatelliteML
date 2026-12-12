# Research and Development Workflows

## Purpose

SatelliteML uses modular, reusable workflows to support consistent, reproducible, human-directed,
AI-assisted research and engineering.

The workflow methodology is adapted from the Kestrel project and emphasizes progressive disclosure,
repository-backed project knowledge, human review, and incremental development.

## Governance

AGENTS.md defines the project's overarching governance, scientific integrity requirements, and
authority boundaries.

Workflows provide specialized procedures. They do not grant additional permissions or override
project governance.

Research facts, decisions, experimental findings, and project status belong in the appropriate
research documentation rather than being duplicated in workflow instructions.

## Routing Procedure

1. Identify the immediate research or development objective.
2. Identify the active milestone, when applicable.
3. Determine whether a specialized workflow is necessary.
4. Select the smallest appropriate set of workflows.
5. Load relevant workflow instructions and supporting documents.
6. Identify applicable human approval requirements.
7. Follow the selected procedures within approved scope.

For substantial tasks, briefly identify the selected workflows and explain their relevance.

When an appropriate workflow does not exist, proceed using project governance and appropriate
scientific and engineering judgment.

## Available Workflows

| Workflow | Activate when |
| --- | --- |
| resume-session | Beginning or resuming substantial research or development work. |
| close-session | Concluding a session or preserving progress and handoff context. |
| plan-milestone | Planning, evaluating, or revising research and development milestones. |
| maintain-workflows | Creating, changing, consolidating, or retiring development procedures. |

Workflow instructions are located under .agents/skills/.

These foundational workflows are adapted from the Kestrel development methodology, with additional
requirements appropriate to collaborative scientific research.

## Foundational Workflow Development

The four foundational workflows were implemented during R0.2.

| Workflow | Purpose |
| --- | --- |
| resume-session | Reconstruct research context and identify the next appropriate action. |
| close-session | Preserve research progress, decisions, verification, and handoff context. |
| plan-milestone | Establish bounded research objectives, scope, and acceptance criteria. |
| maintain-workflows | Evaluate and improve research and development procedures. |

The resume-session workflow has been exercised successfully in a separate LLM conversation.
Continuity gaps identified during the exercise were addressed through the addition of a milestone
specification and consolidated research backlog.

The remaining foundational workflows should be evaluated through practical use.

Additional workflow development should be driven by demonstrated research and engineering needs
rather than speculative expansion of the methodology.

## Candidate Research Workflows

The following workflows may be developed in response to practical research needs.

- review-dataset
- validate-dataset
- investigate-anomaly
- design-experiment
- implement-experiment
- execute-experiment
- review-results
- reconcile-backlog
- review-project
- review-manuscript
- prepare-publication

These are candidate workflows, not implementation commitments.

## Workflow Storage

Specialized workflows should be stored as:

    .agents/skills/<workflow-name>/SKILL.md

Use the open Agent Skills specification where practical:

<https://agentskills.io/specification>

Each workflow should describe:

- Purpose and activation conditions.
- Required project context and inputs.
- Procedures and applicable constraints.
- Human approval requirements.
- Expected outputs and completion criteria.
- Relevant verification and failure-handling procedures.

## Workflow Composition

Workflows may invoke other workflows when specialized guidance is necessary.

Avoid unnecessary activation, duplication, circular dependencies, and unbounded recursive
invocation.

The initiating workflow remains responsible for its overall objective and approved scope.

## Workflow Improvement

Improve workflows in response to actual research and development experience.

Evaluate proposed changes for:

- Scientific integrity.
- Engineering correctness.
- Reproducibility.
- Context efficiency.
- Maintenance overhead.
- Human understanding.
- Scope control.

Prefer the simplest procedure that reliably accomplishes its objective.
