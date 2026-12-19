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

No new experiments were executed or implementation changes authorized by this decision review.
The historical results and initial publication scope remain preserved.

Related backlog entries: MODEL-01, MODEL-04, MODEL-05, WEATHER-02, FEAT-03, EVAL-04, EVAL-06,
EVAL-08, and INFRA-01 through INFRA-05.
