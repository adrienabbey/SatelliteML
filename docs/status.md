# SatelliteML — Project Status

## Project Phase

Publication-oriented research and development.

## Active Milestone

R0 — Research foundation.

R0.1 — Research governance and AI usage policy: complete.

Current increment: R0.2 — Core research and development workflows.

The milestone specification is maintained in [docs/milestones/r0.md](milestones/r0.md).

The initial consolidated research backlog is maintained in [docs/backlog.md](backlog.md).

## Research Direction

SatelliteML investigates whether orbital observations, space-weather measurements, and derived
environmental representations can improve forecasts of satellite orbital-element evolution.

The project is expanding beyond its original course requirements toward more comprehensive,
reproducible, publication-quality research.

The initial publication remains focused on satellite mean-motion forecasting and the predictive
contribution of environmental information.

## Historical Reference

The completed semester project is preserved by the [Fall 2026 Machine Learning Course Project
release](https://github.com/adrienabbey/SatelliteML/releases/tag/course-2026).

The annotated tag course-2026 identifies commit:

    15e10aa73f0d1a81ea2d9b66e5abdb728c22c95a

Preserve this reference and its historical experimental findings during subsequent development.

The original manuscript remains available as paper.pdf and as a release asset.

The original LaTeX manuscript source was subsequently imported into manuscript/ to support
version-controlled manuscript development.

## Completed Semester Research

The original research established:

- Versioned historical NASA OMNI2 and Space-Track datasets.
- An independently validated historical TLE export containing 20,779,601 source records.
- A canonical dataset containing 17,644,640 orbital observations.
- A 24-hour forecasting dataset containing 6,843,349 matched pairs.
- Chronological training, validation, and test partitions.
- Cadence-aware space-weather alignment.
- Training-only environmental clustering.
- Persistence and six controlled XGBoost configurations.
- Cluster-count and early-stopping sensitivity analyses.
- Temporal and object-level performance evaluations.
- A completed manuscript.

## Historical Findings

On 1,333,191 November–December 2025 evaluation pairs:

- Orbital-only XGBoost reduced MAE by 57.09% relative to persistence.
- Adding raw weather increased MAE by 4.21% relative to orbital-only XGBoost.
- Adding K-means features to the raw-weather model reduced MAE by 1.10%.
- Adding fuzzy C-means memberships to the raw-weather model reduced MAE by 0.60%.
- Orbital-only XGBoost achieved the lowest aggregate MAE.

These are retrospective findings from a fixed chronological evaluation period with documented prior
exploratory exposure.

They do not establish generalization across other historical periods or operational forecasting
conditions.

Refer to docs/analysis-and-paper-planning-notes.md and the original forecasting notebooks for
supporting results and limitations.

## Development Approach

Both researchers have agreed to pursue LLM-assisted development.

Adrien intends to take primary responsibility for the research software, experimental
infrastructure, repository documentation, and associated implementation work.

Dominic's anticipated involvement includes research direction, methodological review, evaluation of
experimental notebooks, interpretation of results, and collaborative manuscript revision.

Both researchers retain responsibility for scientific methodology and publication conclusions.

The development methodology will be adapted from the Kestrel project, with appropriate changes for
collaborative scientific research.

## Current Research Priorities

Candidate priorities identified during initial post-semester planning include:

- Completing outstanding dataset verification.
- Investigating anomalous orbital observations.
- Revisiting the existing fused dataset and its methodology.
- Expanding historical coverage beyond 2025.
- Evaluating the currently collected live data.
- Automating reproducible background experiments.
- Investigating orbital and satellite metadata features.
- Conducting weather and orbital feature ablation.
- Evaluating alternative clustering configurations.
- Expanding model and hyperparameter exploration.
- Investigating alternative forecasting horizons.
- Establishing independent confirmatory evaluation.

These priorities remain subject to backlog reconciliation, milestone planning, and appropriate
researcher approval.

## Outstanding Decisions

- Initial publication venue.
- Precise LLM-assisted manuscript preparation boundaries.
- Historical periods to acquire and reserve for evaluation.
- Revised data-quality and eligibility policies.
- Experimental infrastructure architecture.
- Final scope of the first publication.

## Next Action

Complete R0.2 by establishing the four foundational research and development workflows:

- resume-session
- close-session
- plan-milestone
- maintain-workflows

The session initialization workflow has been exercised in a separate LLM conversation.

The initial exercise identified missing milestone acceptance criteria and a missing consolidated
research backlog.

Initial records for both have been prepared to address these continuity gaps. Verify the updated
repository-backed context before advancing to R0.3.

R0.3 will reconcile existing research documentation, consolidate research ideas and outstanding
investigations, and assess the current repository organization.

The repository organization review should consider:

- Directory and filename conventions.
- Documentation overlap and outdated course-specific material.
- Separation of exploratory notebooks from reusable research code.
- Manuscript organization.
- Obsolete files and unnecessary dependencies.
- Preservation of historical reproducibility and existing references.

Propose a bounded repository cleanup increment where appropriate. Defer substantial architectural
refactoring until justified by research and implementation requirements.

R0.4 will establish the initial research roadmap and prepare the first substantive implementation
milestone.

## Verification

The historical repository structure, documentation, relevant source code, notebook outputs, and
uploaded manuscript were reviewed during initial post-semester planning.

The historical experiments have not been independently re-executed as part of the research
foundation effort.

The current state of live collection infrastructure and database contents has not been independently
verified.

R0.1 introduces governance and documentation only. It does not modify datasets, experimental
methodology, model implementations, or historical results.

The course-2026 annotated tag and published release were verified against the historical course
project revision.

The manuscript import and R0.1 governance files were reviewed and verified on the main branch.

The manuscript source, bibliography, and referenced figure files were statically checked.
Independent LaTeX compilation and comparison with the historical PDF have not been performed during
repository review.

The four foundational workflows were adapted from Kestrel's existing methodology for collaborative
scientific research. Their effectiveness in SatelliteML remains to be evaluated through practical
use.

The initial independent session reconstruction successfully identified missing project continuity
records.

The R0 milestone specification and initial research backlog were prepared in response to those
findings.

The research backlog remains subject to comprehensive reconciliation during R0.3.

This initial knowledge capture does not establish approval for the individual research
investigations it describes.
