# Data Strategy and Fusion Evaluation

## Background

The [WrightStateSatResearch](https://github.com/adrienabbey/WrightStateSatResearch) project collects
orbital data from CelesTrak and Space-Track, along with space-weather observations from NOAA SWPC.

Its fusion pipeline combines these sources into `canonical_fused_ml_entry`.

Historical NASA OMNI2 files are also available as an independent environmental data source and can
be converted directly to Parquet without passing through MariaDB.

### Existing Fusion Behavior

Static source-code inspection indicates that the pipeline:

- Selects available orbital elements and propagates satellite positions using SGP4.
- Associates recent space-weather observations with each satellite.
- Generates timestamped satellite-state snapshots.
- Records provenance, age, and quality information.

Orbital data and space weather update at different frequencies. Consequently, multiple fused
snapshots may reuse the same underlying orbital elements.

This is not necessarily incorrect, but it affects how records should be interpreted during ML
training.

## Potential ML Concerns

| Concern                             | Implication                                                           |
| ----------------------------------- | --------------------------------------------------------------------- |
| Repeated orbital elements           | May disproportionately weight certain observations during clustering  |
| Different source update frequencies | Can introduce inconsistent temporal relationships                     |
| Stale source measurements           | May reduce feature relevance                                          |
| Correlated snapshots                | Can cause misleading evaluation results with random train/test splits |
| Current-state orbital tables        | May lack historical records preserved by the fused dataset            |

The existing fusion pipeline is useful for monitoring satellite states, but its suitability for each
ML task requires evaluation.

## Proposed Approach

Compare three dataset representations:

| Dataset            | Description                                                                               |
| ------------------ | ----------------------------------------------------------------------------------------- |
| Orbital-only       | Distinct orbital observations and derived orbital features                                |
| Existing fused     | Current canonical fused records                                                           |
| Time-aligned fused | Satellite observations combined with weather features using controlled temporal alignment |

Comparisons should use consistent observation populations and preprocessing wherever possible.

Environmental clustering will operate on unique, time-indexed weather observations rather than
duplicated satellite-weather combinations. Cluster-derived features will be stored separately and
joined to eligible orbital prediction samples.

### Initial Environmental Dataset: NASA OMNI2 (2025)

The first environmental dataset uses the hourly NASA OMNI2 file for 2025.

- **Source:** `omni2_2025.dat`
- **Source archive:** <https://cdaweb.gsfc.nasa.gov/pub/data/omni/low_res_omni/>
- **Source SHA-256:** `0c1cbad73ad812883a4c1ab49fbe30dda842d65efb89f5c0ea9f3447f9f52a5b`
- **Exporter:** `scripts/export_omni2.py`
- **Format:** Apache Parquet, compressed with Zstandard
- **Dataset version:** `omni2_2025_v1`
- **Output:** `/srv/satelliteml/datasets/environmental/omni2_2025_v1/`

The exporter runs in an isolated Docker container. It reads the original NASA file from
`/srv/satelliteml/sources/omni2/`, validates its SHA-256 checksum and hourly continuity, converts
NASA missing-value markers to nulls, and publishes a versioned Parquet dataset with a provenance
manifest.

The validated dataset contains 8,760 hourly observations, of which 8,687 have all eight selected
features present.

| Feature                | Missing Observations |
| ---------------------- | -------------------: |
| `bt_nt`                |                   48 |
| `bz_gsm_nt`            |                   48 |
| `proton_density_cm3`   |                   61 |
| `solar_wind_speed_kms` |                   61 |
| `kp`                   |                    0 |
| `dst_nt`               |                    0 |
| `ap`                   |                    0 |
| `f107_sfu`             |                    0 |

Independent inspection of the Parquet file confirmed its row count, checksum, missing-value counts,
and complete-row count against the exported manifest. These statistics also match the previously
inspected MariaDB import, although source-file checksum equivalence has not yet been confirmed.

To reproduce the export, place the matching source file in the configured source directory and run:

```bash
docker compose -f compose.lab.yaml run --rm --no-deps exporter \
  --year 2025 \
  --version omni2_2025_v1 \
  --expected-sha256 0c1cbad73ad812883a4c1ab49fbe30dda842d65efb89f5c0ea9f3447f9f52a5b
```

The exporter intentionally refuses to overwrite an existing dataset version. Reproduction requires a
fresh output location or an explicitly different version identifier.

The dataset preserves missing measurements without imputation. The `available_at_utc` field is null
because operational availability times are not established for these retrospective records.
Historical observations must not be assumed to have been available at their measurement timestamps.

The 2025 OMNI2 observations overlap the independently exported 2025 Space-Track GP-history dataset,
providing a common historical period for retrospective orbital-weather analysis.

The source orbital dataset (`space_track_tle_2025_v1`) contains 20,779,601 TLE pairs. A derived
canonical dataset (`space_track_tle_2025_canonical_v1`) has been generated with 17,644,640
observations, selecting one representative per exact satellite/epoch key.

The canonical dataset passed internal consistency checks and has been made accessible through the
shared dataset directory. Access from Dominic's JupyterLab container was confirmed for both the
original and canonical TLE datasets.

Independent verification of the canonical output, forecasting sample construction, and chronological
model evaluation remain outstanding.

The initial 24-hour target-matching pilot found a 36.59% match rate after hourly input thinning,
using a +/-1-hour matching tolerance. A preliminary persistence benchmark produced MAE of 0.00078038
rev/day and RMSE of 0.00422713 rev/day. These are exploratory results, not final held-out evaluation
metrics.

See the [2025 Dataset Guide](2025-datasets-guide.md) for collaborator access and examples, and the
[2025 TLE Dataset Audit](tle-2025-audit.md) for detailed data-quality and temporal findings.

Neither orbital epochs nor OMNI2 observation timestamps establish when the corresponding data became
operationally available. The current experiments must therefore be described as retrospective.

Higher-resolution OMNI products may be investigated separately. The hourly dataset remains the
initial clustering baseline.

### Initial Validation

- [x] Measure repeated orbital epochs per satellite in the 2025 Space-Track dataset.
- [ ] Measure repeated fused snapshots per satellite in the existing database.
- [ ] Examine the age and temporal alignment of orbital and weather measurements.
- [ ] Identify missing, invalid, and potentially stale features across the broader datasets.
- [ ] Review orbital source-selection and freshness logic.
- [ ] Determine suitable observation units and sampling intervals.
- [ ] Establish appropriate time-aware or satellite-grouped evaluation splits.
- [x] Validate the initial 2025 OMNI2 Parquet dataset and its missing-value statistics.

## ML Evaluation

Clustering experiments will compare K-Means and Fuzzy C-Means using relevant cluster-validity
measures, feature distributions, interpretability, and stability analysis.

XGBoost predicts the change in satellite mean motion between an eligible input TLE and a later,
distinct target TLE approximately 24 hours afterward.

The primary forecasting population contains 6,843,349 input/target pairs.

Publication and operational availability timestamps remain unknown, so the experiments constitute
retrospective epoch-aligned forecasting.

A persistence baseline and an orbital-only model are compared against models incorporating raw
weather, K-Means assignments, and Fuzzy C-Means memberships.

All subsequent environmental forecasting configurations use the corrected `completed_intervals_v2`
environmental alignment policy and a common forecasting population. The denoising autoencoder will
require a suitable reconstruction or downstream evaluation objective and remains supplementary to
the primary model comparisons.

Feature selection, scaling, imputation, sampling, and validation procedures should be documented for
reproducibility. Preprocessing and clustering models must be fitted using training-period data only,
with chronological separation of training, validation, and test observations.

## Historical Recommendation (November 2026)

Preserve the existing fusion pipeline, original OMNI2 dataset, and historical orbital archives.

For the primary forecasting experiments, use the independently constructed orbital forecasting
population and the corrected cadence-aware environmental representation.

The reference environmental-state dataset is `weather_states_2025_v2`.

This representation addresses nominal timing inconsistencies caused by combining hourly,
three-hourly, and daily environmental measurements in a single hourly source record.

Both contributors have verified access to the corrected environmental dataset.

The controlled raw-weather comparison has been completed. Correcting environmental alignment
improved the weather-enhanced model relative to its historical configuration, but the orbital-only
baseline remains superior on validation MAE.

The next experiment will investigate whether K-Means and Fuzzy C-Means representations provide
useful additional predictive information.

Clustering should be performed on unique environmental states, with training-only fitting and frozen
transformations for subsequent chronological partitions.

The original fused dataset remains available for supplementary investigations but is not the
reference input for the primary M0–M5 forecasting comparison.

See the [2025 Dataset Guide](2025-datasets-guide.md) for implemented dataset locations and the
[Clustering Integration Review](clustering-integration-review.md) for the next integration stage.

**Open question:** Can environmental clustering provide incremental predictive value beyond the
established orbital-only and raw-weather forecasting configurations?

## Publication-Oriented Dataset Strategy

Following completion of the original course project, the historical dataset strategy was
reconsidered during R0.3.

### Historical Data — Primary Research Direction

Prioritize independently constructed historical orbital and environmental datasets for controlled,
reproducible forecasting experiments.

Expand historical coverage where scientifically justified and reserve appropriate unseen evaluation
periods for confirmatory experiments.

Preserve existing dataset versions and experimental results.

#### Historical source availability and OMNI2 screening (December 23, 2026)

R1.1 inspected the Space-Track annual bulk TLE archive listing (nominally 2004–2025, with
2004 split across eight ZIP files and 2005–2025 listed as single annual archives). Only the
2025 orbital archive and derived orbital datasets were confirmed locally. Archive size and
filename are not evidence of epoch coverage, completeness, or observation independence.
Confirm actual epoch ranges, schema, identity, cadence, source quality, and monthly and
population coverage when acquiring additional archives. The unusual 2004 multipart archive
requires separate examination. 2026 was not in the inspected TLE listing.

The standard NASA hourly ASCII product (`omni2_YYYY.dat`) is the existing reference.
Adrien acquired 2004–2024 on December 23, 2026, between 07:19:57 and 07:20:47 UTC,
using sequential requests that stopped on errors; the earlier 2025 reference was retained
unchanged. The annual files were checked against their reported local download fingerprints.
No new derived environmental dataset was published.

Source directory: <https://cdaweb.gsfc.nasa.gov/pub/data/omni/low_res_omni/>.

An independent read-only Python diagnostic checked the standard 327-character fixed-width
records using [NASA's format documentation](https://cdaweb.gsfc.nasa.gov/pub/data/omni/low_res_omni/omni2.text).
All 192,864 expected hours across the 22 years (including six leap years) were present in
chronological order, with finite values in the eight selected fields. Each field was tested
against its documented missing-value marker. The joint completeness rate was approximately
98.86% overall (derived from rounded annual rates); annual values and longest consecutive
incomplete stretches follow. The gap includes any missing selected feature, not necessarily
all features. No hour had all eight missing; Kp, Dst, and ap had no fill values.
Proton density was a recurring missing field. This screening does not establish measurement
accuracy, revision equivalence, operational availability, complete storm coverage, or
compatibility with the existing exporter for all years.

| Year | Hours |   Bt % |   Bz % | Density % | Speed % | F10.7 % | All eight % | Gap (h) |
| ---- | ----: | -----: | -----: | --------: | ------: | ------: | ----------: | ------: |
| 2004 | 8,784 | 100.00 | 100.00 |     97.88 |   99.97 |   98.63 |       96.52 |     120 |
| 2005 | 8,760 | 100.00 | 100.00 |     99.67 |   99.75 |  100.00 |       99.67 |      20 |
| 2006 | 8,760 | 100.00 | 100.00 |     99.44 |  100.00 |  100.00 |       99.44 |      28 |
| 2007 | 8,760 | 100.00 | 100.00 |     99.50 |  100.00 |  100.00 |       99.50 |      20 |
| 2008 | 8,784 | 100.00 | 100.00 |     99.44 |  100.00 |   99.45 |       98.90 |      24 |
| 2009 | 8,760 | 100.00 | 100.00 |     99.04 |  100.00 |  100.00 |       99.04 |      25 |
| 2010 | 8,760 | 100.00 | 100.00 |     98.53 |   99.95 |  100.00 |       98.53 |      37 |
| 2011 | 8,760 | 100.00 | 100.00 |     99.17 |   99.99 |   99.73 |       98.89 |      24 |
| 2012 | 8,784 | 100.00 | 100.00 |     99.04 |   99.95 |   99.73 |       98.77 |      24 |
| 2013 | 8,760 | 100.00 | 100.00 |     99.91 |  100.00 |  100.00 |       99.91 |       2 |
| 2014 | 8,760 | 100.00 | 100.00 |     97.02 |  100.00 |  100.00 |       97.02 |      54 |
| 2015 | 8,760 | 100.00 | 100.00 |     99.66 |  100.00 |   99.73 |       99.38 |      24 |
| 2016 | 8,784 |  99.99 |  99.99 |     99.74 |  100.00 |  100.00 |       99.73 |      12 |
| 2017 | 8,760 |  99.93 |  99.63 |     99.89 |   99.93 |  100.00 |       99.59 |      20 |
| 2018 | 8,760 | 100.00 | 100.00 |     99.98 |  100.00 |  100.00 |       99.98 |       1 |
| 2019 | 8,760 | 100.00 | 100.00 |     99.37 |  100.00 |  100.00 |       99.37 |      23 |
| 2020 | 8,784 | 100.00 | 100.00 |     99.94 |   99.99 |  100.00 |       99.94 |       1 |
| 2021 | 8,760 |  97.52 |  97.52 |     97.32 |   97.58 |   99.73 |       96.70 |      28 |
| 2022 | 8,760 | 100.00 | 100.00 |     99.58 |   99.58 |  100.00 |       99.58 |      14 |
| 2023 | 8,760 |  99.45 |  99.45 |     97.82 |   97.82 |  100.00 |       97.64 |      23 |
| 2024 | 8,784 |  99.64 |  99.64 |     97.69 |   97.69 |  100.00 |       97.56 |      21 |
| 2025 | 8,760 |  99.45 |  99.45 |     99.30 |   99.30 |  100.00 |       99.17 |      10 |

The source screening preserves the historical feature definitions; `bt_nt` is NASA word 10
(magnitude of the averaged field vector), not word 9 (average scalar magnitude). A future
feature comparison may investigate the difference. Independent fixed-width character spans
(zero-based, end exclusive) and fill markers used in the screening were: Bt 36:42 / 999.9;
Bz GSM 78:84 / 999.9; density 123:129 / 999.9; speed 129:135 / 9999;
Kp 218:221 / 99; Dst 225:231 / 99999; ap 294:298 / 999; F10.7 298:304 / 999.9.
The 2025 source completeness (99.17%) is distinct from completeness after cadence-aware
weather construction and attachment.

Annual source SHA-256 fingerprints (local observed bytes, not provider-published hashes):

```text
5538ae44d3476bb84eb963d6892537a085a9707a296cd57d6a1960ea43f89b90  omni2_2004.dat
9b99d08300d8e2a2cbeaeab073b2e0d83e31b5c925c0f465860430602ad07102  omni2_2005.dat
27db7ba84a0889b0438fd4428e26128a2235bcf9e30b2a77bf678fab531bf4ea  omni2_2006.dat
2bdae448301e6de3863e78643178628e3bcd39dee2aea111fe523d1e393217e7  omni2_2007.dat
3115c8f3c1d28eaca6a4ada84ca2f36865d36d2b2db1c4f8a4c4ba667ac1e274  omni2_2008.dat
1b8e29b6fd31b6b187dbad5499367526c8b34744f87dcc5aaaedb47c9e50f651  omni2_2009.dat
5a70010684b553f740b95b31fb56d6ab99b0d545c6f02b11dd84141bbd8b60cb  omni2_2010.dat
9a93c0e8b563a8ca6ae9c76448d2140ad00574ef65abc7a6504fdad1c3a196ce  omni2_2011.dat
342612e8ed98fcc5952e4f33e3de92c657d6682728722716d68930b981f87faf  omni2_2012.dat
46db595b661833960638cb1c44a9c90df55769907bdf1473ad5d9feb68e3d0d9  omni2_2013.dat
8078580877128e53904084bf22cd712b347deb33c8db5133876baa19be2f57c0  omni2_2014.dat
aaa291634e011715066ddcf59028e4db16d92495ebca88e4ac034edd1f0f4b19  omni2_2015.dat
9a2be4f3e975ff307fcfcca5fc1a5d4cb9f04942a0aae47d9c3529303b51c51e  omni2_2016.dat
b53494bc4fa719da1a5e6914c93307d2c9cfa1fa77abb3883e5925bfc9e0b3bc  omni2_2017.dat
2f4b43cc5106d856a4765581eaf277f10506c002d72d927b21eca85776ae0b04  omni2_2018.dat
8f4e57f313687b4fb86865dbb2df06adf414c7e496b99893b86013d91744b48e  omni2_2019.dat
11c2de98f1fd1ebe0156ca36c439fd4063d28c95e3706ec8752e7f59eea41700  omni2_2020.dat
c7a68a97abddd6842f26225b6ac5761cdb2f375aca2b5f53b752f7158ed2f211  omni2_2021.dat
413ac4895d24cab0af4861710c437f12efab44f3cd6c814a614815fa0f2c8d88  omni2_2022.dat
df74e09c22b126841835c0add8c46933b93118c33a1978f7e977f9488cf7d743  omni2_2023.dat
41f3b5891ce3f1220719d5c1ea808f3014f28a1704557d3363eefb5ee7c249b1  omni2_2024.dat
0c1cbad73ad812883a4c1ab49fbe30dda842d65efb89f5c0ea9f3447f9f52a5b  omni2_2025.dat
```

No overlapping year is excluded on this environmental completeness screening alone. A candidate
bounded orbital pilot is 2017 (pre-Starlink), 2019 (early constellation expansion), and 2024
(adjacent to 2025); this is an acquisition/characterization proposal, not a training partition or
holdout selection. Additional years may be useful for solar-cycle, orbital-population, and
tracking-practice comparisons. Consider prior exposure and reserve genuinely unseen evaluation
data before extensive model selection. Data characterization and evaluation-period protection
remain R1.2 work; historical 2025 results remain exploratory/historical.

#### Comprehensive orbital ingestion (December 25, 2026)

All 29 acquired annual/multipart source archives have been exported and
verified, comprising 232,380,551 observations spanning epoch years
1959–2025. See the [comprehensive historical audit](tle-historical-audit.md).

The separately versioned `space_track_tle_historical_canonical_v1` inventory was
generated and independently verified on December 28, 2026. It contains
214,809,949 canonical observations partitioned by actual epoch year across
1959–2025. Previous dataset versions remain preserved.

Archive year remains provenance rather than a substitute for observation epoch
or publication availability. Canonical representative selection,
experiment-specific quality eligibility and chronological holdout policies
remain distinct methodological concerns requiring appropriate review.

Following comprehensive ingestion, Adrien favors investigating focal
years 2014, 2017, 2019 and 2025 alongside broad multi-year experiments.
This updates the earlier bounded-pilot acquisition proposal without
establishing fixed evaluation partitions or restricting the research
population to those years.

Future structured GP acquisitions may provide publication timestamps,
additional provenance and improved field validation. Preserve nullable
availability information and distinguish original acquisition formats
from local conversions. The outstanding provider inquiry is a
non-blocking dependency; continue development with the verified
historical TLE collection.

#### Environmental product choices

Retain annual standard hourly OMNI2 files as the primary source; their independent fingerprints
and selective refresh are preferable to replacing the reference with the mutable all-years file.
Use NASA's [product overview](https://cdaweb.gsfc.nasa.gov/pub/data/omni/00readme.txt) and
[OMNIWeb documentation](https://omniweb.gsfc.nasa.gov/html/about_data.html) when selecting sources.

- OMNI_M is a COHOWeb-compatible subset in different vector coordinates, not a more complete
  hourly replacement. Do not acquire it for the current investigation.
- Extended hourly OMNI2 adds a solar Lyman-alpha index and can change schema; assess separately
  if physically motivated. Do not silently substitute it for the standard reference.
- Daily and 27-day averages discard temporal detail and NASA does not require a minimum number
  of contributing observations. Derive lookback summaries from prior hourly observations with
  explicit completeness criteria instead.
- One- and five-minute HRO (high-resolution OMNI) use different time-shifting and field/index
  definitions; higher resolution is not inherently better. Five-minute histories are a candidate
  controlled comparison with fixed forecast populations. The modified HRO product uses definitive
  Wind plasma inputs with documented accuracy/coverage trade-offs.
- CDAWeb CDF is an alternative scientific data format, not an additional independent source of
  observations. Retain the established ASCII-to-Parquet path unless a reason to change emerges.

Consult [extended format documentation](https://cdaweb.gsfc.nasa.gov/pub/data/omni/low_res_omni/extended/aareadme_extended),
[HRO methodology](https://omniweb.gsfc.nasa.gov/html/HROdocum.html), and
[modified HRO documentation](https://cdaweb.gsfc.nasa.gov/pub/data/omni/high_res_omni/modified/00readme_modified).
The candidate comparisons remain deferred. NASA revises historical products as improved inputs
become available; record retrieval date, source identity, and the status of each index rather
than overwriting pinned versions. Older OMNI records have changing spacecraft coverage and
measurement availability; do not infer scientific suitability from uniform annual file size.

### Live Data — Secondary Research Direction

Investigate recently collected orbital and environmental observations as a supplementary research
direction.

Give particular consideration to availability-aware and prospective forecasting experiments.

Assess collection coverage, timestamps, data quality, population differences, and suitability for
independent evaluation before establishing experimental commitments.

Limited historical coverage should not prevent exploratory investigation, but may restrict the
strength of scientific conclusions.

### Legacy Fused Data — Supplementary Investigation

Preserve and investigate the original fused dataset.

The archive may contain original JSON source observations that could support source-data recovery
and reconstruction using improved processing and fusion methodologies. This possibility remains
unverified.

Known concerns include collection interruptions associated with storage capacity, repeated
observations, source selection, and data freshness.

Characterize these limitations before determining suitable research applications.

Do not assume that the existing fused representation is either suitable or unsuitable for all
research purposes.

### Research Scope

The initial publication remains focused on satellite mean-motion forecasting and the predictive
contribution of environmental information.

Broader satellite anomaly detection remains a candidate research direction. Distinguish anomalous
orbital behavior, erroneous orbital estimates, and spacecraft operational failures.

TLE-derived observations do not independently establish spacecraft operational health or
responsiveness.

### Data Quality and Canonicalization

Prioritize independent dataset verification and proportionate data-quality assessment before
extensive new model experimentation.

Preserve original source observations and existing canonical dataset versions. Evaluate revised
canonicalization and eligibility policies through separately versioned derived datasets.

Favor automated validation across the complete dataset, including:

- Structural integrity and parsing checks.
- Source provenance and checksum validation.
- Temporal and orbital consistency checks.
- Identification of conflicting and near-coincident observations.
- Statistical and physics-informed anomaly detection.
- Verification of representative selection and forecast-pair construction.

Anomaly indicators should support investigation rather than automatically establish that an
observation is erroneous.

Human review should focus on representative samples, consequential anomalies, ambiguous cases, and
the justification of quality-control policies rather than exhaustive inspection of individual
observations.

Include samples of apparently normal observations where appropriate to assess potential weaknesses
in anomaly detection.

Bound manual investigations according to scientific relevance, researcher effort, and publication
deadlines. Preserve unresolved findings when additional investigation is not currently justified.

Define and review exclusion policies independently of their effects on held-out forecasting
performance.

Compare original and quality-filtered experimental populations, documenting exclusions, coverage
changes, potential selection bias, and effects on reported results.

Specific detection methods, thresholds, review budgets, and eligibility policies remain subject to
subsequent experimental design and appropriate researcher approval.

Related backlog entries include QC-01, QC-02, QC-03, QC-04, QC-05, and EVAL-08.

### Decision Status

Historical-first research with supplementary operational forecasting investigations is the preferred
direction identified during R0.3 discussion with Adrien.

Specific dataset acquisition, integration, experimental scope, and consequential methodological
changes remain subject to milestone planning and appropriate joint researcher approval.

Related backlog entries include DATA-01, DATA-02, DATA-03, QC-06, EVAL-04, and INFRA-07.
