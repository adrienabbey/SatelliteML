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

## Decision Status

This records Adrien's preferred research direction from R0.3a discussions. Specific experimental
budgets, search spaces, horizons, objectives, metrics, data eligibility and evaluation policies,
architecture, technology choices, and consequential scientific decisions remain subject to
milestone planning and appropriate joint researcher approval.

No new experiments were executed or implementation changes authorized by this decision review.
The historical results and initial publication scope remain preserved.

Related backlog entries: MODEL-01, MODEL-04, MODEL-05, WEATHER-02, FEAT-03, EVAL-04, EVAL-06,
EVAL-08, and INFRA-01 through INFRA-05.
