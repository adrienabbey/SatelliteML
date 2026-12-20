# SatelliteML — Research Roadmap

## Purpose and Status

This roadmap establishes the publication-oriented research progression agreed with Adrien during
R0.4. It is adaptable to research findings, data availability, collaborator review, researcher
capacity, and publication opportunities. It does not approve consequential scientific methodology
or commit either researcher to every candidate investigation.

Use [project status](status.md) for the current checkpoint, [milestone specifications](milestones/)
for implementation objectives and acceptance criteria, and the [research backlog](backlog.md) for
candidate investigations. Follow the [data strategy](data-strategy.md#publication-oriented-dataset-strategy)
and [experimental strategy](experimental-strategy.md).

## Research Progression

| Milestone | Objective | Expected outcome |
| --- | --- | --- |
| [R0](milestones/r0.md) — Research foundation | Governance, continuity, methodology review, and roadmap | Repository-backed research foundation |
| [R1](milestones/r1.md) — Verified and reproducible experimentation | Independent dataset verification, historical reference reproduction, and minimum viable experiment execution | A validated research foundation and reproducible controlled and exploratory experiment capability |
| R2 — Foundational scientific investigations | Forecast horizons, orbital history, trend baselines, BSTAR ablation, weather feature selection and histories, and targeted optimization | Controlled evidence addressing the incremental predictive value of environmental information |
| R3 — Expanded experimentation | Broader budgeted searches, alternative clustering and representations, model objectives, and learned features | Candidate configurations and research hypotheses for subsequent controlled evaluation |
| R4 — Independent scientific evaluation | Freeze selected configurations and evaluate on genuinely unseen data | Evidence of performance, robustness, limitations, and generalization, including negative and inconclusive findings |
| R5 — Manuscript publication | Scientific interpretation, manuscript revision, venue selection, and submission | Jointly reviewed publication materials reflecting the available evidence |
| R6 — Supplementary research | Prospective forecasting, legacy data fusion, and distinct follow-up investigations | Separately justified research or publication opportunities |

R1 combines initial dataset verification and minimum viable experiment infrastructure, rather than
requiring comprehensive data expansion before experiment engineering or a separate infrastructure
milestone before research. R2 and R3 may overlap as capabilities mature, within approved scope.
Detailed objectives and acceptance criteria for later milestones will be developed when they are
selected for implementation.

## Dependencies and Publication Scope

- Verify input provenance, quality, partition integrity, and forecast construction before relying on
  derived experimental evidence.
- Identify and reserve independent temporal evaluation data before extensive exploratory selection.
  Reproduction of the previously inspected 2025 period remains historical rather than confirmatory.
- Prioritize interpretable baselines and controlled comparisons before expanding the search space.
- Retain negative and inconclusive findings and do not make milestone success depend on improved
  predictive performance.
- Freeze appropriate model configurations and evaluation policies before independent confirmatory
  evaluation. Distinguish generalization from computational reproducibility.
- Keep the initial manuscript focused on satellite mean-motion forecasting and incremental
  environmental predictive value. Broader anomaly detection, legacy fusion, additional
  environmental sources, and operational forecasting remain supplementary unless jointly selected.
- Introduce additional infrastructure or model families only where measured needs and scientific
  value justify implementation effort.

The [provisional research priorities](backlog.md#provisional-research-priorities) guide the selection
of individual investigations. Backlog entries are not implementation commitments.

## DCASS and Longer-Term Publication

The 52nd Dayton-Cincinnati Aerospace Sciences Symposium (DCASS) is a potential research
communication opportunity. Participation, submission scope, presentation content, and any AI usage
disclosures require appropriate joint researcher review.

Official deadlines are maintained in [project status](status.md#publication-opportunities-and-constraints).
January 15, 2027 is the preferred abstract submission target; February 5 is the fallback; the
symposium is scheduled for March 9. A completed written manuscript is not required.

| Period | Research priorities | Communication deliverables, if participation is agreed |
| --- | --- | --- |
| Late December–early January | Begin R1, inventory data, verify historical inputs, and develop the reference runner as feasible | Confirm scope, review existing evidence and limitations, and allow for holiday and other commitments |
| By January 15 | Continue R1; include additional results only if verified and relevant | Jointly reviewed priority abstract based on historical findings and an accurate description of ongoing research |
| January 16–February 5 | Continue R1 and initial R2 investigations as justified | Fallback abstract if needed; consider registration requirements |
| February–March 9 | Advance targeted comparisons and independent evaluation where feasible | Freeze presentation evidence sufficiently early for slide preparation, joint review, and rehearsal |
| Beyond the symposium | Continue the research roadmap based on results, capacity, and venue requirements | Develop the longer-term manuscript independently of the symposium deadline |

These are planning windows, not fixed research commitments or verified effort estimates. The
preferred abstract target does not depend on completing R1 or obtaining favorable new results.
A verified preliminary BSTAR ablation would be a useful optional extension, not a submission
prerequisite. Use recorded historical evidence with its limitations clearly stated if new
experiments are not ready.

Prioritize sound research, feasible researcher workload, and accurate communication over
completing every investigation before a particular deadline.

## Review and Adaptation

The researchers retain scientific authority under [AGENTS.md](../AGENTS.md) and the
[AI usage policy](ai-usage.md). Adrien has approved the planning direction; this is not evidence
of Dominic's approval of specific scientific methods or publication participation.

Revisit sequencing when evidence, data availability, researcher availability, or publication
requirements change. Maintain detailed scope and acceptance criteria in the applicable milestone
specification.
