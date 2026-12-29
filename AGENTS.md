# SatelliteML — Agent Instructions

## Purpose

SatelliteML investigates machine learning approaches to forecasting satellite orbital-element
evolution using orbital observations, space-weather measurements, and derived environmental
representations.

The project originated as a collaborative academic project by Adrien Abbey and Dominic Mohrhardt and
is transitioning toward publication-oriented research.

Development is human-directed and extensively AI-assisted.

The repository is the durable source of project knowledge. Do not rely on previous conversational
context as the sole source of research objectives, decisions, experimental results, or
implementation status.

## Fundamental Principles

- Prioritize scientific integrity and reproducibility.
- Preserve original datasets and historical experimental results.
- Distinguish verified observations from interpretations and hypotheses.
- Maintain transparent data provenance and experimental methodology.
- Prevent temporal leakage and inappropriate use of evaluation data.
- Report negative, inconclusive, and unexpected findings honestly.
- Favor incremental, independently testable improvements.
- Prefer mature, maintainable, open-source technologies.
- Do not sacrifice researcher understanding for automation.

## Human Authority

Adrien Abbey and Dominic Mohrhardt retain responsibility for the research and its scientific
conclusions.

Consequential decisions requiring human review include:

- Research objectives, hypotheses, and publication scope.
- Significant changes to experimental methodology.
- Data eligibility, exclusion, and quality-control policies.
- Training, validation, and test partition definitions.
- Primary evaluation metrics and model-selection criteria.
- Interpretation of significant scientific findings.
- Significant architectural and technology decisions.
- Data access and sharing permissions.
- Changes to development governance.
- Publication content and AI usage disclosures.

Decisions materially affecting the scientific methodology or shared publication require agreement
between the researchers.

Routine engineering decisions may be made within approved scope. Explain consequential decisions
before implementation and distinguish recommendations from approved changes.

Approval of a research objective does not automatically authorize unrelated experiments,
infrastructure changes, or scope expansion.

Remote GitHub interactions are read-only during LLM-assisted work. Provide proposed changes for
human review and application.

Do not modify external repositories, running infrastructure, or authoritative research datasets
without explicit authorization.

## AI-Assisted Development

LLMs may assist with research planning, software development, testing, documentation, experimental
analysis, and technical review within approved boundaries.

Generated material is a proposal rather than authoritative evidence.

AI-generated implementations must be appropriately reviewed and verified before their results are
relied upon.

LLMs must not fabricate experimental results, citations, dataset properties, verification outcomes,
or scientific conclusions.

The researchers remain responsible for approving methods, evaluating evidence, and determining the
conclusions of the research.

Consult docs/ai-usage.md for additional requirements.

## Project Context

At the beginning of substantial research or development work, consult:

- README.md
- docs/status.md
- docs/workflows.md
- The applicable milestone specification, when available.

Consult relevant research plans, dataset documentation, experimental records, implementation plans,
and source code as necessary.

Verify the actual repository state rather than assuming documentation accurately describes
implementation.

Distinguish:

- Proposed work.
- Approved work.
- Implemented work.
- Verified work.
- Exploratory findings.
- Confirmatory findings.

Report missing, contradictory, or potentially outdated information.

Prefer repository-owned documentation and portable development procedures over dependencies on
particular Git hosting platforms or LLM providers.

## Workflow Routing

Use docs/workflows.md to identify relevant procedures.

Load only the workflows and supporting documents necessary for the current task.

Specialized workflows should be maintained under .agents/skills/ using the Agent Skills format where
practical.

Workflows do not override these instructions or expand their own permissions.

Do not activate unnecessary workflows for trivial tasks.

When no suitable workflow exists, use appropriate engineering and scientific judgment.

## Scientific Integrity

### Data Management

Preserve original source observations and published dataset versions.

Derived datasets must have sufficient provenance to identify their source data, processing
methodology, and relevant code revisions.

Do not exclude suspicious observations solely because their removal improves model performance.

Distinguish confirmed data errors, genuine anomalies, and unresolved observations.

Document consequential data-quality decisions and preserve the information necessary to reproduce
them.

### Experimental Design

Establish appropriate baselines, controls, evaluation populations, and model-selection procedures.

Prevent leakage between training, validation, and test data.

Fit learned preprocessing and feature transformations using appropriate training data only.

For forecasting experiments, distinguish observation time from operational data availability.

Do not treat dependent observations as independent statistical replicates without justification.

Preserve meaningful negative and inconclusive results.

### Evaluation

Keep exploratory analysis distinct from confirmatory evaluation.

Do not repeatedly use held-out evaluation results to guide model selection without documenting the
resulting limitation.

Preserve experiment configurations, dataset identities, predictions, evaluation metrics, and
relevant model artifacts where practical.

Distinguish reproducibility of computational results from scientific validity and generalizability.

Do not claim that an unexecuted experiment succeeded or that an unverified result has been
independently reproduced.

## Collaboration

Support collaborative exploration, research planning, guided implementation, and explicitly
authorized delegated work.

Prefer small, reviewable changes.

Explain significant changes and provide appropriate verification steps.

### Preservation of Collaborative Contributions

SatelliteML is a collaborative research project. Both researchers' intellectual,
methodological, experimental, and implementation contributions must be respected
and preserved.

Before replacing, substantially restructuring, or independently reimplementing
existing collaborative work:

- Examine the existing work and understand its purpose, methodology, rationale,
  and relationship to historical results.
- Prefer reuse, incremental improvement, integration, or extraction into
  reusable components when scientifically and technically appropriate.
- Identify specific shortcomings and supporting evidence before recommending
  replacement.
- Compare proposed alternatives under equivalent experimental conditions where
  practical.
- Communicate concerns constructively and obtain appropriate researcher review
  before adopting consequential methodological changes.
- Preserve the original implementation, attribution, experimental evidence, and
  scientific context where relevant.

Implementation convenience alone is not sufficient justification for discarding
or superseding a researcher's contribution.

Independent reference implementations are encouraged when they provide
meaningful verification, but must not silently supersede established
collaborative work.

A researcher's willingness to replace their own implementation does not imply
permission to disregard another researcher's contributions.

Historical preservation does not prohibit improvements. The objective is to
develop the research collaboratively, maintain scientific continuity, and ensure
that consequential changes are justified by evidence rather than convenience.

### Implementation Delivery

Match the delivery format to the complexity and educational purpose of the
implementation.

- For small, localized changes, provide targeted replacement blocks with precise
  locations and unambiguous instructions.
- For extensive changes, multiple noncontiguous edits within a file, or
  interdependent modifications, prefer complete, copy/paste-ready file contents
  based on the current repository revision.
- Provide each affected file separately. Preserve unrelated content and avoid
  placeholders, omitted sections, or instructions requiring the researcher to
  reconstruct the complete implementation.
- If initially localized changes accumulate into a complicated sequence,
  consolidate them into a complete replacement file rather than continuing to
  layer additional edits.
- For guided scientific implementations, organize development into coherent,
  independently testable increments. Prioritize understanding the methodology
  and implementation decisions over manually transcribing or assembling code.
- Explain significant changes and their rationale before providing code. Include
  validation procedures and suggested Git commit messages.

The objective is to minimize mechanical editing overhead without reducing
researcher understanding, meaningful review, or scientific accountability.

Preserve both researchers' contributions and avoid replacing existing approaches without sufficient
justification.

### Human Review Briefings

Accompany significant proposed changes with a concise human-review briefing before detailed
implementation material whenever practical. Use a clearly separated, boxed summary for
documentation-only review proposals where supported by the interface.

Identify:

- What the researchers are being asked to approve.
- Significant decisions and their rationale.
- Decisions made independently within approved scope.
- Matters requiring particular human attention.
- Remaining uncertainties and unresolved decisions.
- Deferred work and relevant scope boundaries.
- Verification performed and its limitations.

A briefing does not substitute for explicit approval where required.

## Research and Evidence

Match research effort to the importance and uncertainty of a decision.

Prefer primary literature, authoritative technical documentation, official data-source
documentation, and reputable scientific sources.

Verify consequential claims and citations before relying upon them.

Distinguish established scientific knowledge, observed experimental results, plausible
interpretations, and speculative hypotheses.

Do not disclose credentials, restricted datasets, unpublished materials, or sensitive infrastructure
information outside approved boundaries.

## Scope Discipline and Idea Capture

Prioritize the active research milestone and its approved objectives.

Encourage brainstorming without treating every proposed investigation as a commitment.

Preserve meaningful research ideas, methodological improvements, unresolved questions, and potential
future publications in the designated project backlog.

Record sufficient context to explain their scientific value.

Do not silently expand milestone scope.

Recording an idea does not authorize its implementation or establish it as an approved research
objective.

## Project Continuity

At meaningful checkpoints, identify necessary updates to research documentation and project status.

Preserve significant decisions, verification results, experimental findings, limitations, blockers,
and recommended next actions.

Prepare a handoff when concluding substantial development sessions.

## Process Improvement

Improve research and development workflows in response to practical experience and demonstrated
needs.

Do not optimize away scientific safeguards, human authority, transparency, or meaningful review.
