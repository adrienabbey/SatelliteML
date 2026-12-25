# SatelliteML

Machine learning research investigating satellite orbital-element evolution, space-weather effects,
and predictive environmental representations.

**Researchers:** Adrien Abbey and Dominic Mohrhardt

## Research Overview

SatelliteML originated as a collaborative graduate machine learning course project at Wright State
University and is continuing as publication-oriented research.

The initial research question is whether space-weather observations improve prediction of future
satellite mean motion, and whether derived environmental representations provide additional
predictive value.

The project investigates these questions empirically without assuming that additional features or
more complex models necessarily improve predictions.

Future investigations may include alternative forecasting methods, environmental representations,
orbital features, data-quality methodologies, and forecasting horizons.

## Historical Research

The completed Fall 2026 course project established a controlled comparison of persistence and six
XGBoost configurations incorporating orbital features, raw space-weather measurements, K-Means
assignments, and Fuzzy C-Means memberships.

Orbital-only XGBoost achieved the lowest aggregate test MAE. Environmental clustering modestly
improved the raw-weather configuration but did not outperform the orbital-only reference model.

These findings represent retrospective evaluation of historical 2025 data. They do not establish
generalization across other periods or operational forecasting conditions.

Historical research artifacts are preserved in the [Fall 2026 Course Project
release](https://github.com/adrienabbey/SatelliteML/releases/tag/course-2026).

- [Original manuscript](paper.pdf)
- [Manuscript source](manuscript/)
- [Final forecasting comparison](Notebooks/05_xgboost_clustering_comparison.ipynb)

## Data Sources

SatelliteML primarily uses orbital and environmental data originating from:

- Space-Track historical orbital elements and satellite catalog information.
- NASA OMNI2 historical space-weather measurements.
- NOAA SWPC environmental observations.
- [WrightStateSatResearch](https://github.com/adrienabbey/WrightStateSatResearch), which provides
  data collection, normalization, and fusion infrastructure.

The project preserves original observations and uses versioned derived datasets to support
reproducibility.

See the [2025 Dataset Guide](docs/2025-datasets-guide.md) and [2025 TLE Dataset
Audit](docs/tle-2025-audit.md) for historical dataset details.

## Development Environment

The existing research environment uses:

- AMD Ryzen AI Max+ 395 and 128 GB RAM.
- Ubuntu Server and Docker Compose.
- Python 3.14 and JupyterLab.
- PyArrow, DuckDB, scikit-learn, scikit-fuzzy, and XGBoost.
- MariaDB and versioned Parquet datasets.

Large datasets, local workspaces, and database credentials remain outside Git.

## Project Status and Planning

SatelliteML uses repository-backed project knowledge and human-directed, AI-assisted development.

Current planning and development records:

- [Project Status](docs/status.md)
- [Research Roadmap](docs/roadmap.md)
- [Active Milestone: R1 — Verified and Reproducible Experimentation](docs/milestones/r1.md)
- [Completed Research Foundation Milestone](docs/milestones/r0.md)
- [Research and Development Backlog](docs/backlog.md)
- [Experimental Research Strategy](docs/experimental-strategy.md)
- [Development Workflows](docs/workflows.md)
- [Research Governance](AGENTS.md)
- [AI Usage and Research Accountability](docs/ai-usage.md)

Backlog entries represent candidate investigations rather than approved implementation commitments.

## Research Documentation

### Current research direction

- [Data Strategy](docs/data-strategy.md#publication-oriented-dataset-strategy)
- [Experimental Research Strategy](docs/experimental-strategy.md)

### Research and reproducibility references

- [2025 Dataset Guide](docs/2025-datasets-guide.md)
- [2025 TLE Dataset Audit](docs/tle-2025-audit.md)
- [Comprehensive Historical TLE Audit](docs/tle-historical-audit.md)
- [Analysis and Paper Planning Notes](docs/analysis-and-paper-planning-notes.md)
- [GitHub Development Guide](docs/github-workflow.md)

### Historical course-project planning

- [Research Plan](docs/research-plan.md)
- [Implementation Plan](docs/implementation-plan.md)
- [Clustering Integration Review](docs/clustering-integration-review.md)
- [Clustering Onboarding](docs/clustering-onboarding.md)

Historical planning documents preserve their original objectives, decisions, implementation
proposals, and checklists. They should not be interpreted as the current project roadmap.

Consult the current project status, milestone specifications, and research backlog when identifying
outstanding work. Preserve historical records and their relationships to existing experimental
artifacts.

## Related Project

[WrightStateSatResearch](https://github.com/adrienabbey/WrightStateSatResearch) provides the
underlying research data collection and integration infrastructure.
