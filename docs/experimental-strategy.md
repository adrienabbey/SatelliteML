# SatelliteML — Experimental Research Strategy

## Research Approach

Favor reusable, configuration-driven experimental infrastructure that enables broad scientific
exploration while limiting manual researcher workload.

Support variation in forecast horizons, lookback windows, dataset versions and eligibility
policies, orbital and environmental feature sets, clustering methods and counts, preprocessing,
forecasting models, hyperparameters, and learned environmental representations.

Preserve the original approximately 24-hour forecast as a historical reference. Explore longer
and shorter horizons in stages (24 and 72 hours are initial candidates, not approved limits).
Distinguish forecast horizon from historical lookback window. Document target-matching tolerance,
coverage, and evaluation population for each horizon; compare common eligible origins where useful
to distinguish horizon effects from population differences.

Retain persistence as a reference baseline and investigate interpretable alternatives, including
recent-trend extrapolation using only observations available at the forecast origin.

## Dataset and Methodological Assessment

Adrien supported this direction in December 2026 following the initial R1.1 verification
results. Move beyond reproducing historical code to critically assessing whether data and methods
are fit for the research question.

For existing and proposed datasets, feature representations, baselines, forecasting methods,
and evaluations, consider the following in proportion to their scientific consequences:

- **Correctness and provenance:** Reconstruct consequential transformations independently where
  practical; verify identities, units, timing, eligibility, partition boundaries, and reproducibility.
- **Coverage and representation:** Report denominators and attrition at each important stage.
  Examine variation by satellite, relevant orbital characteristics, time, weather conditions,
  missingness, and sampling cadence rather than relying on aggregate counts alone.
- **Scientific validity:** Explain what each method measures, why its assumptions are appropriate,
  what information is actually available at forecast time, and whether the model, target,
  baselines, and metrics address the intended question.
- **Robustness and usefulness:** Examine meaningful sensitivities, limitations, and alternative
  explanations. Compare methods on common populations where appropriate; characterize changes in
  the eligible population separately from changes in predictive performance.
- **Evidence and scope:** Distinguish implementation checks from scientific validation and
  historical replay from independent confirmation. Preserve unfavorable or inconclusive
  observations. Prioritize checks and comparisons that could materially affect interpretations
  or decisions; comprehensive assessment does not require exhaustive testing of every variant.

Assess known weaknesses before introducing new policies or expanding exploratory searches.
Document consequential assumptions, unresolved limitations, and the rationale for proposed
method changes. Do not tune eligibility, outlier exclusions, or evaluation choices solely to
obtain favorable findings. Obtain joint agreement on consequential scientific decisions before
adopting them.

Favor guided researcher-led development for core methodological code, with appropriately reviewed
generated supporting verification and engineering utilities, as described in
[AI usage and research accountability](ai-usage.md#researcher-participation-in-implementation).

### Implications of R1.1 evidence

The [2025 dataset guide](2025-datasets-guide.md) and [orbital audit](tle-2025-audit.md)
establish substantial, heterogeneous matching coverage, retrospective population-label
limitations, and a marked late-year change in near-coincident epochs. These motivate
evaluation design rather than automatic removal or repartitioning.

- Retain the original 2025 chronological partitions for historical reproduction. Do not
  shuffle or move boundaries merely to homogenize observed quality distributions.
- Assess a multi-year chronological development strategy and supplementary rolling-origin
  validation, reserving a genuinely unseen final period before extensive selection.
  Fit transformations only on permitted training data; protect label and lookback boundaries.
- Compare coverage and model errors by observation cadence, orbital regime, object/constellation
  category, quality flags, and scientifically justified, prespecified quiet/storm regimes.
  Report sample and object counts, common-population comparisons, and pair-weighted and
  equal-object summaries. Account for temporal and within-object dependence.
- Treat retrospective catalog category and operational status as different variables.
  Investigate time-appropriate status and identity evidence, including historical
  pre-constellation populations. Separate models for plausibly maneuvering and non-maneuvering
  cohorts, possibly with wider horizons/tolerances for sparse non-maneuvering cohorts, are
  hypotheses; compare with a pooled baseline before adopting them. Do not infer maneuver
  activity, or exclusive weather causation, from category or orbit alone.
- Retain quality indicators and compare flagged and unflagged results using prespecified
  sensitivity analyses. An endpoint-derived flag is not necessarily available at the
  forecast origin. Do not use future metadata or labels as predictors.

These are proposed next steps with Adrien's support for more deliberate assessment;
specific policies, cohort definitions, and interpretation require joint review.

## Experiment Execution

Favor staged screening, budgeted search, and targeted follow-up investigations over unrestricted
Cartesian searches. Enable unattended execution, recovery, and reproducible configuration-driven
experiments. Reuse existing research code and initially favor simple structured manifests and
artifact directories over unnecessary infrastructure.

Preserve dataset and feature identities, code revision, configurations, random seeds, model
artifacts where appropriate, per-observation predictions, ground truth, metrics, logs, run status,
and relevant environment information. Record failed and inconclusive runs, not only winners.

Fit preprocessing and models on eligible training data only. Use chronological validation data
for exploratory comparison, early stopping, and configuration selection. Reserve genuinely unseen
evaluation periods for frozen configurations and confirmatory research. Extensive validation
searches can themselves overfit the validation period. The previously inspected November–
December 2025 evaluation population is a historical reference, not an untouched confirmatory test.

Use common evaluation populations and comparable model-selection procedures within each
controlled comparison. Establish appropriate independent verification and bounded quality review
before extensive new model experimentation.

## Experimental Analysis

Use deterministic computational methods to calculate metrics, statistical comparisons, and
reproducible analytical summaries. Use LLM assistance to identify potentially meaningful patterns,
inconsistencies, unexpected findings, and candidate follow-up investigations.

Treat LLM interpretations as hypotheses, not evidence. Verify conclusions using recorded results,
appropriate statistical methods, and human scientific review. Evaluate robustness, practical
importance, and limitations rather than merely selecting a highest-scoring configuration.

Preserve negative and inconclusive findings. Follow [AI usage and research accountability](ai-usage.md),
including data-access and disclosure boundaries.

## Hybrid Experimentation Approach

Support two complementary modes of research experimentation:

- **Controlled comparisons:** Explicitly configured experiments designed to investigate specific
  hypotheses, feature contributions, methodological differences, and model behavior.
- **Exploratory searches:** Budgeted searches over configurable experimental dimensions to identify
  promising configurations, interactions, unexpected findings, and candidate research hypotheses.

Both modes should use common experiment execution, validation, artifact tracking, and analytical
interfaces. Exploratory findings may motivate subsequent controlled comparisons but do not
independently establish confirmatory scientific conclusions.

Initially prioritize the following methodological directions:

- Preserve persistence and historical orbital-only XGBoost as reference baselines.
- Investigate recent-trend extrapolation and orbital history features.
- Evaluate the predictive contribution of weather with and without BSTAR.
- Investigate individual and grouped environmental features, historical windows, and alternative
  environmental representations.
- Retain K-means and fuzzy C-means as established candidate representations while considering PCA
  and denoising autoencoders.
- Distinguish controlled feature comparisons using common model settings from comparisons
  involving separately optimized configurations with comparable search budgets.
- Retain MAE as the proposed primary evaluation metric, supported by complementary error,
  robustness, and population-specific analyses.
- Reserve genuinely unseen temporal evaluation data before extensive exploratory model selection.
- Account for repeated orbital observations, shared forecast targets, overlapping forecast
  intervals, and common environmental events in statistical interpretation.

Develop the experiment infrastructure incrementally, reusing existing research code and dataset
conventions. Initially favor independently executable Python experiments, simple configuration
files, structured manifests, local artifact storage, bounded background execution, and
analysis-oriented notebooks.

Measure resource utilization, runtime, storage requirements, and operational limitations before
introducing additional orchestration or experiment-management technologies.

Unattended execution does not authorize autonomous scientific decision-making. Researchers retain
authority over experimental scope, consequential methodological decisions, confirmatory evaluation,
and interpretation of scientific findings.

## Decision Status

Adrien reviewed and supported the proposed methodological direction and hybrid approach to
controlled and exploratory experimentation during R0.3a. Specific experimental budgets, search
spaces, horizons, objectives, metrics, data eligibility and evaluation policies, architecture,
technology choices, and consequential scientific decisions remain subject to milestone planning
and appropriate joint researcher approval.

The R0.3a decision review did not execute new experiments or authorize implementation changes.
R1.1 subsequently introduced independent dataset verification and exposed coverage limitations.
Adrien's support for deliberate dataset and methodology assessment does not establish joint
approval of specific revised policies. The historical results and initial publication scope remain
preserved.

Related backlog entries: FEAT-03–04, WEATHER-01–04, CLUST-01–05, MODEL-01–05, EVAL-01–08,
and INFRA-01–05.
