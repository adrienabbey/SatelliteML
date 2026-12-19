# SatelliteML — Project Status

## Project Phase

Publication-oriented research and development.

## Active Milestone

R0 — Research foundation.

R0.1 — Research governance and AI usage policy: complete.

R0.2 — Core research and development workflows: complete.

Current increment: R0.3a — Documentation and decision review.

The milestone specification is maintained in [docs/milestones/r0.md](milestones/r0.md).

The initial consolidated research backlog is maintained in [docs/backlog.md](backlog.md).

Current decision records: [dataset strategy](data-strategy.md#publication-oriented-dataset-strategy)
and [experimental research strategy](experimental-strategy.md).

## Research Direction

SatelliteML investigates whether orbital observations, space-weather measurements, and derived
environmental representations can improve forecasts of satellite orbital-element evolution.

The project is expanding beyond its original course requirements toward more comprehensive,
reproducible, publication-quality research.

The initial publication remains focused on satellite mean-motion forecasting and the predictive
contribution of environmental information.

Additional research methods and investigations should be considered where they provide meaningful
scientific value. Research scope should balance scientific opportunity, implementation effort,
researcher attention, and publication deadlines.

Previously established methodological decisions should remain open to critical re-evaluation.
Historical decisions and results must be preserved even when improved methodologies are proposed or
adopted.

## Publication Opportunities and Constraints

The researchers are considering presenting SatelliteML research at the 52nd Dayton-Cincinnati
Aerospace Sciences Symposium (DCASS).

Official event information:

- <https://www.aiaa-daycin.org/DCASS/call.php>
- <https://www.aiaa-daycin.org/DCASS/dates.php>

| Date | Event |
| --- | --- |
| January 15, 2027 | Priority abstract submission deadline |
| February 5, 2027 | Final abstract submission deadline |
| February 5, 2027 | Early registration deadline |
| February 10, 2027 | Author notification |
| February 26, 2027 | Optional Art-in-Science submission deadline |
| March 9, 2027 | Symposium and research presentation |

DCASS does not require a written manuscript and welcomes research that remains in development.

January 15 is the recommended abstract submission target, with February 5 available as a fallback.

The abstract submission deadline should not be treated as a requirement to complete all proposed
research. Existing documented findings provide a foundation for research communication while
additional investigations continue.

The symposium presentation and longer-term manuscript publication are related but potentially
distinct deliverables.

Research planning should account for these dates while avoiding unnecessary scope restrictions or
excessive researcher workload.

Participation, submission scope, and the longer-term publication venue remain subject to researcher
agreement.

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

The development methodology is adapted from the Kestrel project, with appropriate changes for
collaborative scientific research.

Favor reusable research infrastructure that reduces the effort required to conduct, reproduce, and
compare scientifically meaningful experiments.

Use small reviewable increments and concise human-review briefings before significant proposed
changes. Ask targeted questions when feedback is insufficient for consequential decisions; do not
infer scientific approval from routine documentation acceptance. Verify applied changes against
proposals and distinguish static review from executed validation.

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
- Investigating learned environmental representations, including denoising autoencoders.
- Expanding model and hyperparameter exploration.
- Investigating alternative forecasting horizons.
- Establishing independent confirmatory evaluation.

These priorities remain subject to backlog reconciliation, milestone planning, and appropriate
researcher approval.

The consolidated research backlog contains additional candidate investigations and supporting
rationales. Backlog entries do not constitute implementation commitments.

## Outstanding Decisions

- DCASS participation and abstract submission scope.
- Longer-term publication venue.
- Precise LLM-assisted manuscript preparation boundaries.
- Historical periods to acquire and reserve for evaluation.
- Revised data-quality and eligibility policies.
- Experimental infrastructure architecture.
- Final scope of the first publication.
- Prioritization of research investigations in light of publication deadlines and researcher
  availability.

## R0.3a Session Checkpoint — December 19, 2026

R0.2 is complete and merged (PR #18, main revision `31e07ef`). R0.3a is in progress on the
documentation development branch `docs/r0-knowledge-reconciliation` (reviewed through
`acbaecf`). Five verified documentation commits:

- `887dc63`: close R0.2 and begin R0.3a.
- `92368e3`: publication-oriented README and current documentation links.
- `45dfba7`: contextualize the original research plan as historical.
- `59d0b82`: historical-first dataset strategy, live/prospective forecasting as the preferred
  supplementary direction, and legacy fused data as a candidate source-recovery investigation.
- `acbaecf`: proportionate, automated-first quality assessment with bounded human review.

The repository is sufficient to reconstruct the project and the immediate next action. The
resume-session exercise identified missing milestone criteria and a consolidated backlog; both
were subsequently established and reviewed. Other foundational workflows should be evaluated
through practical use rather than expanded speculatively.

The final discussion supported configurable forecast horizons and lookback windows, interpretable
trend baselines, unattended staged experimentation, and LLM-assisted analytical triage with
deterministic metrics and human scientific review. The [experimental strategy](experimental-strategy.md)
preserves this direction; it is not an approved implementation plan.

## Next Action

Resume R0.3a at **experimental methodology and decision review, after the forecasting-horizon
and baseline discussion**.

1. Review orbital and weather feature selection, environmental representations (including K-means,
   fuzzy C-means, alternative cluster counts, PCA and the denoising autoencoder), and model
   objectives/selection against the existing notebooks and decision register. Seek human review of
   consequential scientific choices; preserve candidate investigations rather than committing to
   them prematurely.
2. Review evaluation metrics, chronological partitions, statistical dependence, population and
   temporal generalization, and independent confirmatory evaluation. Reconcile historical findings
   and their limitations against recorded outputs.
3. Review implementation and infrastructure decisions, particularly minimum viable reproducible
   experiment execution, validation, artifact tracking, and research workload. No architecture or
   tool selection is approved yet.
4. Complete R0.3b backlog reconciliation, then R0.3c repository organization assessment. Classify
   active guidance, reference documentation, and superseded historical records; consider a
   dedicated archive for the latter. Preserve Git history and authoritative references; audit
   notebook paths and links before moving files.

The first substantive research work should prioritize independent dataset verification and bounded
quality investigation, alongside narrowly scoped engineering as justified. Reserve unseen
evaluation data before extensive model selection. Continue to preserve the original course release
and experimental artifacts.

R0.4 will define the deadline-aware roadmap and first implementation milestone. Confirm DCASS
participation and priority abstract scope with both researchers; January 15, 2027 is the target
and February 5 the fallback, not a deadline for completing every proposed experiment.

No new scientific experiments or implementation changes were performed during this R0.3a review.
R0.3 remains incomplete. Avoid unnecessary expansion of development methodology or premature
architectural refactoring.

## Verification

The historical repository structure, documentation, relevant source code, notebook outputs, and
uploaded manuscript were reviewed during initial post-semester planning.

The historical experiments have not been independently re-executed as part of the research
foundation effort.

The current state of live collection infrastructure and database contents has not been independently
verified.

R0.1 and R0.2 introduce governance, workflows, and documentation only. They do not modify datasets,
experimental methodology, model implementations, or historical results.

The course-2026 annotated tag and published release were verified against the historical course
project revision.

The manuscript import and R0.1 governance files were reviewed and verified on the main branch.

The manuscript source, bibliography, and referenced figure files were statically checked.
Independent LaTeX compilation and comparison with the historical PDF have not been performed during
repository review.

The four foundational workflows were adapted from Kestrel's existing methodology for collaborative
scientific research.

The resume-session workflow successfully reconstructed the research and development context in a
separate LLM conversation using repository records.

The resulting review identified missing milestone and backlog documentation. These records were
subsequently established, and their adequacy was confirmed through a follow-up repository review
within the same conversation.

The other foundational workflows remain subject to practical evaluation as they are used.

The DCASS deadlines were verified against the official symposium website on December 12, 2026.

Static review of the historical canonicalization and forecast-pair scripts confirmed the documented
representative-selection and 24-hour matching policies. The scripts, datasets, and scientific
results were not independently executed or reproduced. Independent canonical verification,
representative-selection regression tests, remaining anomaly investigations, and applicable
forecast-pair verification remain outstanding. Live collection coverage, legacy source JSON
availability, and collection interruptions still require verification.

The research backlog remains subject to comprehensive reconciliation during R0.3.

The initial knowledge capture does not establish approval for the individual research investigations
it describes.
