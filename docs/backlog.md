# SatelliteML — Research and Development Backlog

## Purpose

Preserve candidate research investigations, methodological improvements, engineering opportunities,
and potential future publication directions.

Backlog entries are not implementation commitments.

Investigations should be prioritized and incorporated into approved milestones based on scientific
value, dependencies, feasibility, researcher agreement, and publication objectives.

## Status

Research backlog reconciled during R0.3 against the historical research documentation, experimental
decision records, dataset audits, repository structure, and publication-oriented research discussions.

The backlog retains candidate investigations rather than approved implementation commitments.
Historical priorities may be reconsidered during milestone planning.

The provisional priorities below inform R0.4 roadmap development without establishing a final
implementation schedule.

## Historical Context

The completed course project is preserved by the course-2026 release.

The existing research found that orbital-only XGBoost substantially outperformed persistence, while
adding raw space-weather measurements increased aggregate mean absolute error.

Environmental clustering partially mitigated the degradation associated with raw weather but did not
outperform the orbital-only reference model in the final historical comparison.

Four-cluster K-means demonstrated a small improvement over the orbital-only model during validation,
but that configuration was not included in the final held-out comparison.

These findings motivate further investigation rather than a commitment to demonstrate that
environmental features improve forecasting.

Negative and inconclusive findings remain scientifically valuable.

Detailed historical findings and limitations are retained in:

- docs/analysis-and-paper-planning-notes.md
- docs/2025-datasets-guide.md
- docs/research-plan.md
- docs/data-strategy.md
- docs/tle-2025-audit.md
- docs/clustering-integration-review.md

Preserve these records during backlog reconciliation.

## 1. Dataset Expansion and Integration

### DATA-01 — Multi-year historical datasets

Expand beyond the existing 2025 historical dataset.

Investigate temporal coverage, changes in satellite populations, variation in environmental
conditions, and cross-year generalization.

Begin with a justified multi-year pilot rather than acquiring every available historical year
without a defined research objective.

R1.1 acquired and screened standard hourly OMNI2 for 2004–2025; the orbital bulk archive
listing covers the same years, but only 2025 was located locally. Propose a bounded pilot
spanning pre-Starlink, early expansion, and recent populations; verify source coverage,
provenance, and researcher exposure before designating any holdout. See
[data strategy](data-strategy.md). Expand only when it answers a research question.

R1.2 subsequently acquired, exported and verified the full available 2004–2025
nominal orbital archive collection, containing actual epoch years 1959–2025. See
the [historical audit](tle-historical-audit.md). Comprehensive canonicalization
and independent verification were completed on December 28, 2026. Experimental
eligibility, chronological evaluation design and confirmatory holdout
reservation remain outstanding. Compare broad multi-year development against
focal-year and training-volume experiments rather than assuming that more
historical data improves results.

### DATA-02 — Existing fused dataset

Investigate and resolve outstanding issues with Dominic's existing fused dataset and the associated
data-fusion methodology.

Evaluate source selection, temporal alignment, repeated orbital solutions, source freshness,
coverage, and provenance.

Compare the original fused dataset with the current independently constructed forecasting dataset
and any jointly validated successor.

Preserve both researchers' contributions.

Investigate whether archived source JSON can be recovered independently of the fused representation.
Characterize reported collection gaps before reuse. See [data strategy](data-strategy.md#publication-oriented-dataset-strategy).

### DATA-03 — Live collected data

Investigate using orbital elements, satellite catalog metadata, and NOAA SWPC observations being
collected by WrightStateSatResearch.

Assess availability timestamps, source coverage, missing observations, version history, and
differences between historical and live populations.

The live GP collection is LEO-oriented and should not automatically be treated as equivalent to the
historical forecasting population.

### DATA-04 — Additional environmental sources

Investigate whether additional environmental measurements, historical weather products, or
higher-resolution observations provide meaningful predictive information.

Consider data availability and integration complexity.

### DATA-05 — Dataset provenance and reproducibility

Extend existing versioned dataset and manifest conventions.

Preserve source identities, hashes, processing policies, code revisions, coverage, feature
definitions, and validation results.

Ensure new datasets do not overwrite historical research artifacts.

## 2. Data Quality and Anomaly Validation

### QC-01 — Independent dataset verification

Independent verification of historical canonical representative selection, forecast-pair
construction, and nominal weather alignment passed in R1.1. Retain these checks and add
focused regression fixtures for representative selection, edge cases, and quality flags.

Investigate same-epoch disagreements, near-coincident observations, target reuse, deterministic
matching, and selection bias.

Refer to the existing data-quality and forecast-pair findings in
docs/analysis-and-paper-planning-notes.md.

The [orbital audit](tle-2025-audit.md) and [2025 dataset guide](2025-datasets-guide.md)
record completed R1.1 coverage, endpoint identity, and temporal-quality diagnostics. Source
mechanism, persistent fixtures, target reuse assessment and revised eligibility remain open.

R1.2 independently verified the comprehensive historical canonical dataset,
including representative selection, source provenance, observation accounting,
annual partition boundaries and quality indicators. Persistent canonical
generator regression fixtures are implemented.

Remaining opportunities include reusable independent verification and historical
diagnostic replay utilities, additional forecast-pair regression coverage, and
verification of scientifically approved eligibility policies. See the
[comprehensive historical audit](tle-historical-audit.md).

### QC-02 — Orbital anomaly investigation

Investigate physically implausible orbital observations.

A motivating example is an isolated observation in which mean motion changes from approximately one
revolution per day to approximately 15 revolutions per day before returning to its previous level.

The historical research register documents a major discontinuity involving NORAD object 66549 and
source pair 19317992.

Investigate possible source-record errors, catalog association issues, initial orbit-estimate
revisions, or other explanations.

Do not assume the cause without supporting evidence.

Prioritize the 94 larger same-epoch disagreements and the broad late-2025 subsecond epoch
shift documented in the orbital audit. Compare raw TLE fields, timestamp quantization,
identity and provider provenance; avoid assuming duplicate physical states or maneuvers.

### QC-03 — Physics-informed and statistical quality controls

Investigate physically meaningful validity constraints, temporal consistency, rates of change,
related orbital parameters, and consistency between source observations.

Candidate statistical approaches include rolling medians, median absolute deviation, Hampel
filtering, and multivariate anomaly detection.

Candidate additional approaches include isolation forests, local outlier factor, autoencoder
reconstruction error, and propagation-based consistency checks where scientifically appropriate.

Anomaly detection alone does not establish grounds for exclusion.

### QC-04 — Auditable cleaning policy

Distinguish confirmed data errors, genuine anomalous behavior, and unresolved suspicious
observations.

Preserve immutable source observations and maintain quality flags, exclusion rationales, and
separately versioned derived datasets.

Compare performance on original and quality-filtered datasets.

Propagate relevant quality flags into derived features and forecasting targets.

Do not define cleaning rules solely from improvement in test metrics.

No revised exclusion policy was adopted in R1.1. Compare flagged and unflagged pairs and
common populations; flags computed from later endpoints are retrospective diagnostics and
must not be treated as origin-available predictors.

### QC-05 — Environmental data quality

Extend quality validation to environmental measurements, missing values, source revisions, cadence,
and availability.

Preserve the distinction between retrospective measurement alignment and operational availability at
forecast time.

Annual hourly OMNI2 source screening indicates 96.52–99.98% joint eight-field completeness
across 2004–2025. Check missingness and matching coverage conditional on weather regime,
source revision and completed intervals. Higher-resolution products are a separate, deferred
controlled comparison, not an automatic replacement.

### QC-06 — Source and population comparison

Investigate differences in data quality and coverage among historical, legacy fused, revised fused,
and live datasets.

## 3. Orbital and Satellite Feature Engineering

### FEAT-01 — Satellite and constellation metadata

Investigate whether satellite metadata improves forecasting.

Candidate features include:

- Constellation membership.
- Operator and mission type.
- Satellite generation or design family.
- Launch date and satellite age.
- Object classification and operational status.
- Physical spacecraft characteristics, where reliable data exists.

Use metadata available at the forecast origin where operational forecasting claims are made.

Evaluate whether models learn generalizable relationships rather than memorizing individual
satellites or constellations.

Consider constellation-specific analysis and held-out constellation evaluation.

The December 2026 SATCAT snapshot is a retrospective identity and population diagnostic,
not a 2025 operating-status series. Seek time-appropriate historical metadata, retain uncertain
analyst-range/designator identities, distinguish payload from active/maneuvering status, and
consider cohort-specific models only with scientific justification and suitable evidence.
Investigate historical catalog access through approved provider channels before acquisition.

### FEAT-02 — Orbital context and derived features

Investigate additional orbital elements and derived representations.

Consider orbital regime, altitude-related quantities, eccentricity, inclination, and physically
meaningful transformations of available parameters.

Evaluate whether different orbital populations respond differently to environmental conditions.

### FEAT-03 — Orbital history features

Investigate features derived from satellite observations preceding the forecast origin.

Examples include recent mean-motion changes, rolling trends, rates of change, variability,
observation cadence, and historical behavior.

Compare against simpler recent-trend forecasting baselines.

### FEAT-04 — BSTAR and weather redundancy

Investigate whether the fitted BSTAR parameter reduces the incremental predictive value of
environmental features.

Compare four configurations:

1. Reference orbital features including BSTAR.
2. Reference orbital features including BSTAR plus weather.
3. Orbital features excluding BSTAR.
4. Orbital features excluding BSTAR plus weather.

Use common evaluation populations and comparable model-selection procedures.

This investigation is motivated by both researcher discussion and student feedback.

BSTAR is a fitted drag-related parameter, not an independent direct measurement of atmospheric drag
or density.

Results may establish evidence of predictive redundancy, but should not automatically be interpreted
as demonstrating causation.

## 4. Weather Feature Engineering and Ablation

### WEATHER-01 — Individual and grouped feature ablation

Compare all available environmental features with configurations excluding individual features or
groups of related features.

Investigate individual weather categories in isolation and compare against the orbital-only
baseline.

Evaluate highly correlated or redundant variables.

### WEATHER-02 — Historical environmental windows

Investigate delayed and cumulative effects of environmental conditions.

Candidate features include:

- Lagged observations.
- Rolling means and maxima.
- Variability.
- Rates of change.
- Disturbance duration.
- Cumulative environmental exposure.

Consider historical windows ranging from hours to multiple days.

Construct features using only appropriate information preceding the forecast origin.

### WEATHER-03 — Weather representations

Compare raw environmental measurements, cluster-derived features, continuous membership features,
and learned representations.

Evaluate representations individually and in combination.

### WEATHER-04 — Environment-dependent performance

Investigate whether environmental features provide greater value during disturbed space-weather
conditions or for particular orbital regimes and satellite populations.

Distinguish genuine environmental influence from data-quality effects, selection bias, and
confounding factors.

### WEATHER-05 — Available space-weather forecasts

Investigate whether actual space-weather forecast products improve orbital forecasting.

Distinguish weather forecasts available at the prediction origin from subsequently observed weather.

Do not provide future observed environmental measurements as model inputs when evaluating genuine
forecasts.

## 5. Environmental Clustering

### CLUST-01 — Comprehensive cluster-count sensitivity

Expand the existing K-means and fuzzy C-means cluster-count sensitivity experiments.

In particular, investigate four-cluster K-means, which improved validation MAE relative to both
three-cluster K-means and the orbital-only reference configuration.

The existing 2025 test partition has prior exploratory exposure. Any further evaluation on that
period must be characterized appropriately.

Evaluate selected configurations on a genuinely unseen temporal partition.

### CLUST-02 — Clustering methodology sensitivity

Investigate alternative:

- Preprocessing and scaling methods.
- Missing-value handling.
- Initialization methods and random seeds.
- Cluster counts.
- FCM fuzzifier values.
- Distance metrics where appropriate.
- Environmental feature subsets.

Compare Dominic's original exploratory methodology and the corrected training-only methodology under
controlled conditions.

### CLUST-03 — Cluster evaluation and stability

Evaluate intrinsic clustering quality, stability, physical interpretability, temporal distributions,
transitions, and downstream forecasting value.

Preserve the distinction between good cluster separation and useful predictive representations.

Investigate whether cluster configurations remain meaningful across different historical periods.

Fit preprocessing and clustering models only on eligible training data for forecasting experiments.

### CLUST-04 — Alternative clustering and dimensionality reduction

Consider supplementary methods where they address justified research objectives.

Possible approaches include alternative clustering algorithms, principal component analysis, and
learned representations.

Do not expand the model family merely to increase experiment count.

### CLUST-05 — Denoising autoencoder

Revisit the originally proposed supplementary denoising autoencoder.

Investigate its potential for noise reduction, feature extraction, and environmental representation
learning.

Define suitable reconstruction and downstream forecasting evaluations.

## 6. Forecasting Models and Optimization

### MODEL-01 — Comprehensive hyperparameter exploration

Expand XGBoost configuration exploration beyond the original controlled comparisons.

Candidate parameters include:

- Learning rate.
- Maximum tree depth.
- Minimum child weight.
- Subsampling.
- Column sampling.
- Regularization.
- Number of boosting rounds.
- Early-stopping patience.

Use staged screening and optimization rather than indiscriminately evaluating the complete Cartesian
product of all parameters.

### MODEL-02 — Regression objectives

Compare squared-error, absolute-error, and Pseudo-Huber training objectives where appropriate.

Evaluate all configurations using common metrics and explicitly specified model-selection
procedures.

Investigate robustness to extreme observations and potentially erroneous labels.

### MODEL-03 — Multiple evaluation metrics during training

Record complementary metrics, including MAE and RMSE, during model training.

Explicitly configure the metric controlling early stopping.

Investigate whether selecting models using different primary metrics produces meaningful differences
in prediction error distributions.

### MODEL-04 — Alternative forecasting horizons

Expand beyond the approximately 24-hour forecasting horizon.

Candidate horizons include 6, 12, 24, 48, 72, and 168 hours.

Investigate whether environmental effects become more predictive over longer horizons.

Evaluate matching coverage, target availability, and comparable forecasting populations separately
for each horizon.

Historical environmental windows and forecast horizons should be treated as distinct experimental
dimensions.

### MODEL-05 — Alternative forecasting baselines

Preserve persistence and orbital-only XGBoost as historical references.

Investigate additional interpretable baselines, including recent-trend extrapolation.

Consider additional model families only when scientifically justified.

### MODEL-06 — Hybrid persistence and ML forecasting

Investigate whether the circumstances under which persistence outperforms XGBoost can be identified
using information available at forecast time.

Consider hybrid approaches combining persistence and learned predictions.

Do not use actual future orbital changes to select which model would have issued an operational
prediction.

### MODEL-07 — Prediction uncertainty

Investigate uncertainty estimation, prediction intervals, and conditional quantile forecasting.

Evaluate calibration and usefulness rather than interval width alone.

## 7. Scientific Evaluation and Interpretation

### EVAL-01 — Standardized regression metrics

Standardize the existing and proposed evaluation metrics.

Consider:

- MAE and RMSE.
- Median absolute error.
- High-percentile absolute errors.
- Maximum absolute error.
- Signed prediction bias.
- Forecast skill relative to persistence.
- R-squared where appropriate.

Investigate additional metrics only when they provide meaningful information.

### EVAL-02 — Error distribution analysis

Investigate why the original orbital-only model substantially reduced aggregate MAE while beating
persistence on fewer than half of individual forecasting pairs.

Evaluate performance across different magnitudes of observed orbital change.

Distinguish frequent small errors from infrequent large errors.

Do not assume the model reliably predicts extreme orbital changes without supporting evidence.

### EVAL-03 — Population-specific evaluation

Compare performance across:

- Individual satellites.
- Constellations.
- Orbital regimes.
- Satellite classifications.
- Environmental regimes.
- Forecast horizons.
- Historical periods.
- Data-quality categories.

Retain both pair-weighted and equal-object evaluation where appropriate.

R1.1 identified strong coverage differences by cadence, orbital period/eccentricity and
retrospective catalog category. Quantify quiet versus disturbed conditions using a prespecified
physical definition, and flagged versus unflagged populations; preserve sample counts and
uncertainty. Avoid equating repeated pairs with independent observations.

### EVAL-04 — Temporal generalization

Investigate rolling temporal validation and cross-year performance.

Reserve a genuinely unseen evaluation period before conducting extensive model selection.

Do not repeatedly tune against the final evaluation partition.

Do not homogenize historical chronological partitions to conceal the observed near-epoch
shift. R1.2 should compare chronological multi-year designs and possible rolling-origin
validation within development data, with the untouched final period protected from selection.

### EVAL-05 — Population generalization

Investigate performance on previously unseen satellites and constellations.

Distinguish temporal generalization for familiar objects from generalization to new objects.

### EVAL-06 — Statistical uncertainty

Investigate dependence-aware confidence intervals and paired model comparisons.

Account for repeated observations, shared forecast targets, satellite-level dependence, and common
environmental events.

Do not treat millions of forecasting pairs as millions of independent statistical replicates.

Evaluate variation across multiple seeds and temporal folds where appropriate.

### EVAL-07 — Feature importance and interpretability

Investigate XGBoost feature importance, held-out permutation importance, and SHAP-based analysis.

Compare feature importance across orbital populations and environmental conditions.

Assess whether observed relationships are consistent with established physical understanding.

Avoid interpreting feature importance as causal evidence.

### EVAL-08 — Confirmatory evaluation

Establish prespecified primary metrics, comparisons, data policies, and model-selection procedures.

Freeze selected configurations before independent final evaluation.

Preserve and report negative or inconclusive results.

## 8. Research Engineering and Experiment Infrastructure

### INFRA-01 — Configuration-driven experiment runner

Move computationally expensive research execution out of interactive Jupyter notebooks.

Develop independently executable, reproducible experiments driven by explicit configuration files.

Support data preparation, clustering, model training, evaluation, and artifact persistence.

Reuse existing research code where appropriate.

### INFRA-02 — Background experiment execution

Leverage available computing resources for unattended experiments.

Investigate parallel execution, resource budgeting, job recovery, checkpointing, and resumability.

The Framework Desktop provides substantial CPU and memory resources. Additional infrastructure
should be considered only after measuring actual bottlenecks.

### INFRA-03 — Experiment tracking and artifacts

Preserve:

- Unique experiment identifiers.
- Dataset and feature versions.
- Source-code revisions.
- Configurations and random seeds.
- Model artifacts.
- Per-observation predictions and ground truth.
- Evaluation metrics.
- Run logs and execution status.
- Relevant software environment information.

Retaining individual predictions should enable additional evaluation metrics to be calculated
without retraining models.

Begin with simple structured manifests and artifact directories.

Consider dedicated tools such as Optuna or MLflow when their benefits justify their adoption.

Support deterministic summaries suitable for LLM-assisted triage of candidate patterns and
follow-up investigations. Keep evidence, interpretations, and human-approved conclusions distinct.
See [experimental strategy](experimental-strategy.md).

### INFRA-04 — Analysis-oriented notebooks

Transition notebooks toward loading, validating, interpreting, visualizing, and comparing completed
experimental results.

Avoid requiring lengthy model training each time an analytical notebook is executed.

Preserve historical notebooks and their relationships to previously published or reported results.

Prefer preserving existing course-project notebooks at their established
locations while developing new analysis-oriented notebooks for publication-era
research. Extract reusable scientific and engineering implementations
incrementally, preserving attribution, behavior, historical reproducibility, and
appropriate researcher involvement.

Review existing collaborative implementations before creating replacements.
Follow the collaborative contribution preservation requirements in AGENTS.md.

### INFRA-05 — Automated verification

Expand automated tests and scientific verification checks.

Cover dataset construction, temporal alignment, feature generation, split integrity, model
configuration, prediction artifacts, evaluation metrics, and reproducibility.

Use small synthetic fixtures and independent reference calculations where appropriate.

### INFRA-06 — Repository cleanup and organization

Assess opportunities to improve the organization of existing code, notebooks, documentation, and
manuscript sources.

Candidate improvements include:

- Consistent filename and directory conventions.
- Renaming the existing Notebooks directory.
- Consolidation of overlapping documentation.
- Separation of active guidance, reference documentation, and superseded historical records;
  consider an archive for historical course documentation and avoid loading it by default.
- A reusable Python package structure.
- Separation of exploratory notebooks from experiment execution.
- Identification of obsolete files and dependencies.
- More consistent figure and manuscript organization.

Preserve existing Git history and historical reproducibility.

Review path dependencies before renaming or moving files.

Distinguish simple housekeeping from substantive architectural refactoring.

### INFRA-07 — Operational forecasting pipeline

Consider timestamped prospective predictions based on observations actually available at the
forecast origin.

Persist predictions before subsequent observations become available.

Match outcomes to previously issued predictions and evaluate operational performance.

This may constitute a separate research milestone or follow-up publication.

## 9. Publication and Research Communication

### PUB-01 — Historical result reproducibility

Reproduce the completed course experiments through the future experiment infrastructure.

Preserve the historical findings and explain any discrepancies.

### PUB-02 — Literature and citation review

Expand and verify the literature review.

Evaluate the research contribution relative to existing orbital forecasting, space-weather modeling,
environmental clustering, and satellite data-quality research.

Independently verify cited sources and bibliographic metadata.

### PUB-03 — Manuscript consistency and maintenance

Review the imported LaTeX manuscript for consistency between its methodology, experimental
configurations, figures, tables, and documented results.

Known candidates include clarification of exploratory versus forecasting-specific cluster
configurations, inconsistent cluster labels, and bibliography key capitalization.

Preserve the original imported manuscript source through Git history.

### PUB-04 — Publication scope and venue

Identify an appropriate publication venue and its requirements.

Define a bounded initial manuscript contribution rather than attempting to incorporate every
proposed research investigation.

Resolve the agreed boundaries for manuscript-related LLM assistance and applicable disclosure
requirements.

Course feedback praised the rigor of the analysis and suggested considering IEEE Transactions
on Aerospace and Electronic Systems (TAES), along with quiet/storm stratification. Adrien
prefers a concise primary manuscript narrative supported by appendices or supplementary
reproducible analysis. These are suggestions, not a venue decision or acceptance. DCASS scope
and longer-term publication strategy remain subject to both researchers' agreement.

### PUB-05 — Potential follow-up publications

Consider whether distinct contributions justify separate papers.

Candidate directions include:

- Multi-year environmental feature and mean-motion forecasting evaluation.
- Satellite data quality, anomaly validation, and multi-source fusion.
- Prospective forecasting using continuously collected orbital and environmental observations.
- Broader satellite anomaly detection, distinguishing suspicious orbital estimates, unusual orbital
  behavior, and operational health; the latter requires evidence beyond TLEs.

These are opportunities, not commitments to multiple publications.

## 10. Research Feedback

Feedback from other students reinforced several existing research directions.

### BSTAR and Weather

A student suggested that the fitted BSTAR parameter may already capture information associated with
environmental effects, reducing the predictive contribution of separately supplied weather features.

Related investigation: FEAT-04.

### Persistence and Error Magnitude

A student observed that orbital-only XGBoost improved aggregate MAE substantially despite winning
fewer than half of individual forecasting comparisons.

Related investigations: EVAL-02 and MODEL-06.

### Four-Cluster K-Means

A student recommended evaluating the four-cluster K-means configuration beyond the original
validation experiment.

Related investigation: CLUST-01.

### Longer Forecast Horizons

A student suggested that environmental effects may be more useful when predicting several days ahead
rather than approximately 24 hours ahead.

Related investigations: MODEL-04 and WEATHER-02.

### Weather Feature Selection

A student suggested evaluating selected environmental features rather than treating the complete
raw-weather feature set as necessarily beneficial.

Related investigation: WEATHER-01.

### Additional Historical Years

A student questioned whether the original findings would remain consistent outside 2025.

Related investigations: DATA-01 and EVAL-04.

Student feedback is treated as motivation and candidate hypotheses, not independent scientific
validation.

## Provisional Research Priorities

The following priorities reflect the R0.3 reconciliation and the experimental research strategy.
Individual investigations may span multiple milestones.

| Workstream                                  | Related investigations                                                     |
| ------------------------------------------- | -------------------------------------------------------------------------- |
| Initial data and experimentation foundation | DATA-01, DATA-05, QC-01–05, EVAL-01, EVAL-04, EVAL-08, INFRA-01–05, PUB-01 |
| Initial scientific comparisons              | FEAT-03–04, WEATHER-01–04, CLUST-01, MODEL-04–05, EVAL-02–03, EVAL-06      |
| Expanded experimentation                    | FEAT-01–02, CLUST-02–05, MODEL-01–03, MODEL-06–07, EVAL-05, EVAL-07        |
| Publication and symposium preparation       | PUB-02–04                                                                  |
| Supplementary and deferred investigations   | DATA-02–04, QC-06, WEATHER-05, INFRA-06–07, PUB-05                         |

DATA-01 initially concerns historical dataset availability and reservation of independent evaluation
data, not unrestricted historical acquisition.

Data validation and minimum viable experiment infrastructure should develop incrementally together.
Publication preparation may proceed in parallel using verified historical evidence while additional
experiments remain underway.

Preserve more detailed historical investigation requirements, including:

- Historical TLE formatting, independent parser validation, malformed BSTAR,
  checksum conventions, structured GP history and publication timestamps
  (DATA-01, DATA-05, QC-01–05).
- Source-generation explanations for the December 2020 repetition shift and
  2025 near-epoch shift, including population-stratified diagnostics.
- Near-epoch normalization sensitivity; reverse-chronological partitions
  may be supplementary diagnostics, never prospective or confirmatory
  evaluation (QC-01–05, EVAL-04).
- Time-appropriate object classification ablation, orbital-regime-dependent
  environmental effects, solar-cycle descriptors and solar activity feature
  ablation (FEAT-01, WEATHER-01–04, EVAL-03).
- A separate, critical literature review of complementary orbital forecasting,
  drag modeling and historical data-quality research (PUB-02).
- Deadline-aware research scope and progress reassessment before DCASS
  submission (PUB-04).

- Regression testing of valid orbital angular endpoints (QC-01, INFRA-05).
- Forecast performance sensitivity to nominal versus actual matching intervals (MODEL-04, EVAL-03).
- Chronologically valid cluster transitions, training-referenced diagnostic transformations, and
  appropriate interpretation of fuzzy memberships (CLUST-03).
- Manuscript consistency, figure provenance, and historical result limitations (PUB-01–03).

The January 15, 2027 DCASS priority abstract deadline does not require completion of every research
investigation. Participation and submission scope remain subject to joint researcher agreement.

## 11. Provisional Research Sequencing

The following progression was discussed during initial research planning. It is retained as
historical context and superseded for current planning by the [research roadmap](roadmap.md),
which combines initial data validation and minimum viable experiment infrastructure in R1.

It is not the current implementation roadmap.

| Milestone | Candidate Objective                                              |
| --------- | ---------------------------------------------------------------- |
| R0        | Research foundation and knowledge reconciliation                 |
| R1        | Data validation, historical expansion, and dataset integration   |
| R2        | Reproducible configuration-driven experimentation infrastructure |
| R3        | Expanded feature engineering and model experimentation           |
| R4        | Independent scientific validation                                |
| R5        | Publication preparation                                          |
| R6        | Potential operational forecasting extension                      |

Dependencies may justify subdividing, reordering, or overlapping future milestones.

In particular, data validation and minimum viable experiment infrastructure may need to develop
incrementally together.

R0.4 revised this progression; consult the [R1 milestone](milestones/r1.md) for approved planning
scope and acceptance criteria. Individual scientific investigations remain subject to appropriate
joint researcher approval.
