---
name: maintain-workflows
description: Create, revise, simplify, consolidate, or retire SatelliteML research and development workflows when recurring problems, missing guidance, excessive complexity, or opportunities for meaningful improvement are identified.
---

# Maintain Research Workflows

## Objective

Improve SatelliteML's research and AI-assisted development procedures while preserving scientific
integrity, human authority, reproducibility, context efficiency, portability, and engineering
effectiveness.

## Activation

Use this workflow when:

- A recurring activity lacks appropriate guidance.
- Existing instructions repeatedly cause poor results.
- Workflows duplicate or contradict one another.
- A procedure has become unnecessarily complex.
- A researcher requests a workflow improvement.
- Changes to research or project requirements invalidate existing procedures.

Do not activate solely because further optimization is theoretically possible.

## Required Context

Consult:

- AGENTS.md
- docs/workflows.md
- The workflow being created or modified.
- Relevant examples of the problem or desired improvement.

Consult additional research documentation only as necessary.

## Procedure

### 1. Identify the Need

Describe:

- The observed problem or improvement opportunity.
- Its frequency, impact, and supporting evidence.
- The desired behavior.
- Any implications for scientific validity or reproducibility.
- Whether the issue belongs in governance, routing, research documentation, or a specialized
  workflow.

### 2. Consider Alternatives

Evaluate whether to:

- Leave the current process unchanged.
- Clarify existing instructions.
- Create a specialized workflow.
- Split or combine existing workflows.
- Remove obsolete or unnecessary instructions.
- Introduce supporting examples, templates, or scripts.

Prefer the smallest change that addresses the need.

### 3. Prepare the Proposal

Explain the proposed change, rationale, trade-offs, affected files, and expected improvement.

Distinguish evidence from assumptions.

Identify changes affecting:

- Project governance and permissions.
- Research methodology or scientific safeguards.
- Data handling and security.
- Researcher involvement and approval requirements.
- Reproducibility and verification.

Do not treat the proposed change as approved.

### 4. Obtain Human Review

Present consequential changes before adoption.

Researchers retain authority over governance, scientific methodology, security, approval boundaries,
and collaboration preferences.

Obtain appropriate joint approval when changes materially affect the shared research methodology or
publication.

### 5. Prepare the Revision

Produce a focused, reviewable revision.

For specialized skills, follow the Agent Skills specification where practical.

Include clear activation conditions, required context, expected outputs, constraints, and completion
criteria.

Update workflow discovery information when necessary.

Avoid duplicated research facts and unnecessary references.

### 6. Evaluate

Use representative scenarios when appropriate.

Consider:

- Scientific and engineering correctness.
- Appropriate workflow activation.
- Reproducibility.
- Context efficiency.
- Human understanding and control.
- Maintenance effort.
- Safety and scope discipline.

Distinguish tested results from expected improvements.

### 7. Record and Conclude

Identify documentation updates and suggest a Git commit message.

Record unresolved issues or future evaluation needs.

Stop once the original improvement objective has been adequately addressed.

## Constraints

- Do not recursively invoke this workflow.
- Do not modify project governance without explicit approval.
- Do not remove scientific safeguards or human-review requirements merely to improve speed or reduce
  context usage.
- Do not create workflows for every isolated activity.
- Do not claim an improvement has been validated without evidence.
- Do not allow process improvement to indefinitely delay useful research and development.

## Completion Criteria

The proposed workflow change is understandable, scoped, reviewable, proportionate to the identified
need, and consistent with SatelliteML's governing principles.
