# SatelliteML — Project Status

## Project Phase

Publication-oriented research and development.

## Active Milestone

R0 — Research foundation: complete (R0.1 through R0.4).

R1 — Verified and reproducible experimentation: in progress.

Current checkpoint: R1.2 — Independent evaluation strategy. Comprehensive
historical ingestion, canonical dataset generation and independent verification
are complete. Experimental eligibility, chronological partitioning and
confirmatory holdout protection require joint review.

The [research roadmap](roadmap.md) defines the overall progression. The active milestone
specification is maintained in [docs/milestones/r1.md](milestones/r1.md). The completed foundation
specification remains available in [docs/milestones/r0.md](milestones/r0.md).

The reconciled research backlog is maintained in [docs/backlog.md](backlog.md).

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

Adrien reports that both researchers intend to participate in the 52nd Dayton-Cincinnati
Aerospace Sciences Symposium (DCASS). Abstract scope and content remain subject to joint review.

Official event information:

- <https://www.aiaa-daycin.org/DCASS/call.php>
- <https://www.aiaa-daycin.org/DCASS/dates.php>

| Date              | Event                                       |
| ----------------- | ------------------------------------------- |
| January 15, 2027  | Priority abstract submission deadline       |
| February 5, 2027  | Final abstract submission deadline          |
| February 5, 2027  | Early registration deadline                 |
| February 10, 2027 | Author notification                         |
| February 26, 2027 | Optional Art-in-Science submission deadline |
| March 9, 2027     | Symposium and research presentation         |

DCASS does not require a written manuscript and welcomes research that remains in development.

January 15 is the recommended abstract submission target, with February 5 available as a fallback.

The abstract submission deadline should not be treated as a requirement to complete all proposed
research. Existing documented findings provide a foundation for research communication while
additional investigations continue.

The symposium presentation and longer-term manuscript publication are related but potentially
distinct deliverables.

Research planning should account for these dates while avoiding unnecessary scope restrictions or
excessive researcher workload.

Submission scope and the longer-term publication venue remain subject to joint researcher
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

The [research roadmap](roadmap.md) and [R1 milestone](milestones/r1.md) prioritize independent
dataset verification, a confirmatory evaluation strategy, minimum viable experiment execution,
historical reference reproduction, and a bounded controlled and exploratory pilot.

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

These candidate priorities were reconciled in R0.3 and provisionally sequenced in the roadmap.
They remain subject to milestone planning and appropriate researcher approval.

The consolidated research backlog contains additional candidate investigations and supporting
rationales. Backlog entries do not constitute implementation commitments.

## Outstanding Decisions

- DCASS abstract submission scope and content.
- Longer-term publication venue.
- Precise LLM-assisted manuscript preparation boundaries.
- Historical periods to acquire and reserve for evaluation.
- Revised data-quality and eligibility policies.
- Experimental infrastructure architecture.
- Final scope of the first publication.
- Prioritization of research investigations in light of publication deadlines and researcher
  availability.

## R0.3a Session Checkpoint — December 19, 2026

At the earlier R0.3a checkpoint, R0.2 was complete and merged (PR #18, main revision
`31e07ef`) and R0.3a was in progress on the documentation development branch
`docs/r0-knowledge-reconciliation` (reviewed through `acbaecf`). Five verified documentation
commits:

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

## R0.3 Reconciliation Checkpoint — December 19, 2026

Adrien reviewed and supported the proposed experimental methodology and hybrid approach to
controlled and exploratory research experimentation (`3ce9a74`).

The research backlog was reconciled and provisionally prioritized. The repository organization
was assessed, including documentation references, notebook imports, dataset utilities, tests, and
development environments.

Historical research documentation remains preserved. No immediate structural refactoring is
required.

No new scientific experiments were executed. Consequential methodological decisions remain subject
to appropriate joint researcher approval.

## R0.4 Planning Checkpoint

Following the verified R0.3 merge (PR #20, revision `3f5b3d5`), Adrien agreed with the proposed
research roadmap and initial R1 milestone. R0.4 establishes the research progression, bounded
R1 scope, implementation increments, non-goals, acceptance criteria, and DCASS communication track.

R1 will combine dataset validation and minimum viable experiment infrastructure, including
historical persistence, M0 and cadence-aware M1 reproduction. BSTAR ablation is the preferred first
new controlled scientific comparison, subject to appropriate joint researcher approval. Broad
searches and new model families remain deferred until justified.

Specific unseen evaluation periods, data-quality policies, scientific comparisons, and
publication decisions remain unresolved pending availability assessment and joint review. No new
scientific experiments or implementation changes have been performed.

## R1.1 Dataset Verification Checkpoint — December 22, 2026

On `feat/r1-1-dataset-verification` (through `3676b24`), four read-only verification utilities
are implemented and available. Adrien executed the full 2025 checks against the preserved
research artifacts and reported successful results:

- Reference artifact identities, counts, schemas, manifests, source archives, and the two
  manuscript-referenced clustering runs were checked. The historical weather v1 Parquet was
  readable but has no independently recorded reference fingerprint; it remains historical.
- Independent canonical representative selection reproduced all 17,644,640 canonical rows from
  20,779,601 source records, with no observed representative, multiplicity, spread, or retained
  source-record discrepancies.
- Independent forecast-pair construction reproduced all 6,843,349 historical pairs, with no
  missing, unexpected, or incorrectly matched pairs or changed rows. Only 40.78% of 16,781,145
  eligible hourly origins obtained a valid target under the historical policy.
- Independent weather-state construction reproduced all 8,760 nominal hourly states, and
  independent alignment reproduced all 6,843,349 forecast rows without incorrect attachment or
  nominal future-measurement violations. Of those pairs, 99.08% had all eight weather predictors.
  Actual operational data availability remains unknown.

See the [2025 dataset guide](2025-datasets-guide.md#4-verify-dataset-access) and
[orbital audit](tle-2025-audit.md) for the reproducible checks, population counts, and limitations.
The inventory located the 2025 historical sources, versioned derived datasets, and environmental
clustering artifacts. Saved forecasting models were not located in the inspected model directory;
this does not establish that none exist elsewhere. Historical forecasting results have not yet
been independently reproduced. No source or published derived dataset was regenerated or changed.

Adrien supports a more deliberate, evidence-led approach to data and methodological assessment:
verify construction, characterize coverage and quality, evaluate whether samples and methods
meaningfully address the research question, and explicitly consider limitations before expansion.
See the [experimental strategy](experimental-strategy.md#dataset-and-methodological-assessment).
This direction is not approval of a revised scientific policy. The researcher-led implementation
approach is already recorded in [AI usage](ai-usage.md#researcher-participation-in-implementation).

## R1.1 Closeout Checkpoint — December 23, 2026

R1.1 has established a verified reference foundation for historical replay, not scientific
validation of every observation or an independent confirmatory dataset. Adrien reported
successful full-year coverage, identity, and quality diagnostics after the December 22
construction checks. The authoritative detailed findings are in the
[2025 dataset guide](2025-datasets-guide.md), [orbital audit](tle-2025-audit.md), and
[data strategy](data-strategy.md).

- Of 16,781,145 eligible hourly origins, 6,843,349 matched (40.78%); 30,094 of 31,711 NORAD
  IDs participated at least once. Equal-ID mean coverage was 36.31%. Coverage varies by
  observation cadence, orbit, and retrospectively identified population.
- A later Space-Track catalog snapshot supports retrospective composition diagnostics, not
  historical operational status. Starlink-named payloads contribute about 33.72% of all
  pairs after conservative identity reconciliation. 487 canonical IDs have unresolved
  catalog identity; 6,837,916 matched pairs have agreeing endpoint designators, while
  5,433 have conflict or unusable evidence. Identity agreement is not proof of physical
  identity.
- The recorded near-coincident-epoch shift is visible upstream of canonicalization and
  across orbital-period bands. Near-epoch indicators affect 1.04%, 15.18%, and 26.68% of
  historical train, validation, and test pairs respectively. Late-year median consecutive
  subsecond gaps are 864 microseconds and most such intervals have identical mean motion.
  Physical equivalence and the source mechanism are unresolved; preserve flags and the
  original chronological partitions rather than homogenizing them.
- Locally acquired annual standard hourly NASA OMNI2 files now span 2004–2025; all
  192,864 expected hourly records are present and annual joint availability of the eight
  selected fields ranges from 96.52% to 99.98%. Only the 2025 orbital archive was confirmed
  locally; the 2004–2025 bulk listing provides candidates, not verified usable orbital
  coverage. No additional year is designated an unseen holdout.

No historical artifact or eligibility policy has been changed. Dedicated regression
fixtures, source-level explanation of the near-epoch shift, individual investigation of
large same-epoch disagreements, historically valid operational-status information,
environmental-regime coverage, and forecasting-result reproduction remain open. They
are tracked in the [backlog](backlog.md); they do not prevent evaluation-design work.
Some quality and source-screening analyses were ad hoc read-only diagnostics, not
persistent regression utilities. Reported evidence is from Adrien's runs, not an
independent assistant execution.

Adrien favors methodical, researcher-led development of central scientific methods and
bounded expansion of the dataset. Additional historical data are an opportunity, not a
requirement to include every year. Joint review with Dominic remains necessary before
changing forecast construction, eligibility, partition policies, model selection,
operational-status cohorts, or publication scope. Course feedback encouraged considering
a journal submission and quiet/storm stratification; retain a concise core paper and
place appropriate secondary detail in supporting material.

## R1.2 Historical Ingestion Checkpoint — December 25, 2026

R1.1 closeout is integrated into main. Historical ingestion is implemented on
feat/r1-2-historical-ingestion through fd64c05. Adrien reported successful
batch publication and independent verification of 29 source Parquet datasets
containing 232,380,551 observations and 214,809,949 distinct satellite-epoch
keys spanning actual epoch years 1959–2025.

The [comprehensive historical audit](tle-historical-audit.md) records source
provenance, formatting and parsing exceptions, quarantine accounting,
cross-archive overlap, repeated-record comparisons and the pronounced
December 2020 temporal shift. The original 2025 artifacts remain preserved.

Adrien supports the proposed comprehensive canonicalization direction and
intends to write the generator afresh through guided development. The
candidate representative policy, quality indicators and revised experimental
eligibility remain subject to appropriate joint scientific review.

At the December 25 checkpoint, no new canonical collection, forecasting model
results or independent confirmatory evaluation had been produced.

## R1.2 Historical Canonicalization Checkpoint — December 28, 2026

Adrien completed researcher-led development of the comprehensive historical
canonical generator on `feat/r1-2-historical-canonicalization`.

The published `space_track_tle_historical_canonical_v1` dataset contains
214,809,949 canonical observations derived from 232,380,551 verified source
observations across 29 source datasets and 67 epoch-year partitions.

All annual partitions passed separate implementation-level verification. The
repository test suite reached 177 passing tests. Detailed provenance,
fingerprints, validation results and limitations are recorded in the
[comprehensive historical audit](tle-historical-audit.md).

Historical implementations, source observations and previous dataset versions
remain preserved. Experimental eligibility and evaluation design remain subject
to joint researcher agreement.

## Next Action

1. Review the scientific implications of the verified comprehensive historical
   canonical inventory and establish experimental eligibility policies.
2. Evaluate chronological multi-year development and validation partitions,
   including candidate rolling-origin validation and stratified reporting.
3. Account for prior researcher exposure and protect a genuinely unseen
   confirmatory period before extensive model selection.
4. Obtain joint agreement on the evaluation design. The forthcoming 2026 archive
   remains a candidate resource, not an approved or verified holdout.
5. Proceed to R1.3 experiment-runner development within the agreed scope.

Continue the DCASS abstract planning in parallel. January 15, 2027 remains
the priority submission target, February 5 the fallback, and March 9 the
symposium. Do not promise uncompleted modeling or independent confirmation.

Follow the [R1 milestone specification](milestones/r1.md). R1.2 remains
in progress; preserve historical results and distinguish exploratory evidence
from confirmatory findings.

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

During R0, static review of the historical canonicalization and forecast-pair scripts confirmed the
documented representative-selection and 24-hour matching policies without independent execution.
R1.1 subsequently verified the historical construction as described in the December 22 checkpoint.
Persistent representative-selection and boundary regression fixtures, remaining anomaly
investigations, live collection coverage, legacy source JSON availability, and collection
interruptions still require appropriate review.

R0.3 reconciliation included a static repository-tree and documentation review at revision
`3ce9a74`, including 65 relative Markdown link destinations, notebook imports, and build and test
path dependencies. All detected relative file and directory destinations resolved; Markdown
section anchors were not comprehensively checked. No tests, container builds, or historical
experiments were executed as part of this assessment.

The reconciled backlog and experimental strategy describe proposed investigations, not approved
scientific methodologies.

R0.4 established the research roadmap and R1 planning scope with Adrien's
agreement. No new scientific experiments, dataset verification, container
builds, or implementation work were performed during that planning increment.
R1.1 subsequently established the historical artifact availability, independent
dataset checks, and bounded readiness assessment described above.

Historical canonical dataset generation and independent verification are
complete. The resulting dataset contains 214,809,949 canonical observations
across 67 annual partitions spanning 1959–2025. Confirmatory holdout
reservation, chronological evaluation design, and remaining scientific
methodology decisions are still outstanding.
