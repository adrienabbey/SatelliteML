# Comprehensive Historical TLE Dataset Audit

## Status and scope

R1.2 historical ingestion and exploratory data characterization were completed
and verified through researcher-executed diagnostics on December 25, 2026.

This record supplements, rather than replaces, the
[2025 TLE Dataset Audit](tle-2025-audit.md). Historical datasets, forecasting
results, and previously evaluated partitions remain unchanged.

The comprehensive canonical dataset was generated and independently verified on
December 28, 2026. Its representative-selection policy is implemented and
engineering-verified but remains provisional for scientific use. Revised
experimental eligibility and evaluation policies require appropriate joint
researcher review.

## Source inventory and ingestion

The acquired Space-Track bulk collection comprises 29 ZIP archives:
eight nominal 2004 parts and annual archives for 2005–2025.

The source exports use v1 versions except 2014, 2017, 2019, and 2025,
which were regenerated as v2 using the expanded historical exporter.
Previously published versions remain preserved.

| Verification item              |         Result |
| ------------------------------ | -------------: |
| Source candidate pairs         |    232,380,555 |
| Explicitly quarantined pairs   |              4 |
| Published source observations  |    232,380,551 |
| Verified Parquet datasets      |             29 |
| Total Parquet bytes            | 30,740,770,389 |
| Distinct satellite-epoch keys  |    214,809,949 |
| Actual epoch years represented |      1959–2025 |
| Reported batch failures        |              0 |

Reproducibility references:

- Repository revision: fd64c05aeae42e271a16447c12afec36592ec99b.
- Exporter SHA-256:
  d98541c0ce731fc53b35f25ea29fcc9da218180736c24b2738c379cf8105fddf.
- Ingestion plan: ingestion-plan-20261225T060237998196Z.json.
- Plan SHA-256:
  8effe6398ce42d25c8057661439129e55f096517f2c23404e326b55dc0411496.
- Ingestion run: 20261225T063346358970Z.
- Six workers completed ingestion and verification in approximately 16 minutes.

The local ingestion plan, run summary, source archives, export manifests,
Parquet files and quarantine artifacts retain detailed source identities,
hashes and accounting evidence. Restricted source data are not included
in the repository.

Reported exporter regression tests and independent artifact verification
passed. Full-collection diagnostics reconciled source row counts, distinct
source-pair identities, epoch-year counts, quality flags and key accounting.
The results were executed and supplied by Adrien, not independently
executed by the assistant.

## Historical source quality

Observed serialization and structural anomalies included trailing backslashes,
additional epoch padding, blank lines inside pairs, unusual separator lines,
unexpected line widths and inconsistent catalog IDs.

Verified normalization was limited to recognized patterns, with expected
counts enforced during export. Original source observations and normalization
provenance remain preserved. In particular:

- 778 extra epoch-padding characters were accounted for.
- 2,283 extraneous separator lines were accounted for in 2018 and 2020.
- 3,219 blank lines inside pairs were accounted for in 2019.
- Four irreconcilable structural anomalies were quarantined: source pairs
  23600 (2008), 6273415 (2017), 9748341 (2020), and 16695605 (2022).

The complete collection contains 48,027 orbital parsing failures and one
basic physical-range warning. First-reported parsing failures comprise
47,262 BSTAR, 725 mean-motion second derivative, 39 revolution-number,
and one argument-of-perigee failure.

Of these parsing failures, 47,872 occur in actual epoch years preceding 2004. Missing checksums and checksum mismatches vary substantially across
source archives and must not be interpreted as equivalent quality conditions.

### Orbital field parsing

The initial investigation of the 2014, 2017 and 2019 archives identified
nine BSTAR parsing failures, all exhibiting a six-digit numerical
mantissa where a sign and five mantissa digits were expected.

Supplementary inspection of the Python SGP4 parser suggested that
these malformed fields may be interpreted with a different decimal
placement from an alternative six-digit fractional interpretation.
The candidate interpretations differ by a factor of ten. Neither
interpretation establishes the intended numerical value. Comparison
with the C++ implementation and matching structured GP-history records
remains outstanding.

The subsequent comprehensive ingestion identified substantially more
historical parsing failures, including malformed exponent fields in
earlier archives. These represent additional patterns and must not
automatically receive the same proposed correction.

CelesTrak's documented conventions permit entirely blank BSTAR and
mean-motion second derivative fields to represent zero. The current
strict exporter does not accommodate this convention.

The exporter currently nullifies the parsed orbital fields when
orbital parsing fails. Consequently, failure to parse one field can
prevent access to other otherwise usable fields, including potentially
valid mean motion. Field-level parsing validity warrants investigation.

Intended values have not been established for ambiguous records.
Do not silently reconstruct them or treat all unusual BSTAR values
as genuine errors.

### Historical checksum conventions

The supplementary source investigation reported that Space-Track
acknowledges historical distribution of element sets without checksums.
Missing checksums therefore cannot automatically be equated with
corrupted orbital content.

The independently inspected 2019 archive contains 1,414 first-line
checksum mismatches accompanied by valid second-line checksums.

Historical differences between NASA and NORAD checksum conventions,
particularly the treatment of positive signs, provide a candidate
explanation for some mismatches. This explanation has not been
verified against the affected records.

Preserve checksum status and original content. Independent validation
with lintle and systematic comparison of historical checksum conventions
remain proposed follow-up investigations.

## Historical coverage and provenance

Actual orbital epochs span 1959–2025, including 48,535,608 source
observations preceding 2004 and 183,844,943 in 2004–2025.

Epoch coverage does not establish completeness, historical operational status,
or publication-time availability. Archive-year labels and physical file
ordering are not verified publication chronology.

Initial ZIP member inspection reported modification timestamps of
December 6, 2018 for the nominal 2014 and 2017 archive members, and
June 17, 2025 for the nominal 2019 archive member. These observations
motivate investigation of archive-generation and revision history,
but do not establish when the archives were created, when individual
TLEs were published, or whether historical orbital estimates were revised.

Archive and observation provenance should remain distinct from verified
publication chronology. Preserve original ZIP member metadata where
available without interpreting it as information availability.

The 2004–2025 period also has independently screened standard hourly OMNI2
source coverage. Earlier orbital observations remain valuable for possible
orbital-only and expanded historical investigations.

Across actual epoch years 2004–2025, 433,744 distinct satellite-epoch keys
occur only in archives with a different nominal year. Restricting records
to their corresponding nominal archive would remove these keys. Retain
cross-archive provenance and distinguish source year from epoch year.

## Repeated satellite-epoch observations

The grouping key is the exact parsed (norad_id, epoch_utc) combination.
The exporter preserves TLE epoch precision using integer arithmetic:
one fractional-day unit equals 864 microseconds, representable exactly
by the Parquet microsecond timestamp.

| Key-accounting result                                  |      Count |
| ------------------------------------------------------ | ---------: |
| Repeated satellite-epoch keys                          | 17,395,095 |
| Source rows beyond one per key                         | 17,570,602 |
| Repeated keys spanning multiple source files           |     77,384 |
| Repeated keys spanning different archive years         |     39,234 |
| Redundant normalized payload copies                    |        715 |
| Keys with identical stored TLE lines                   |        710 |
| Keys with different stored lines but identical payload |          0 |
| Different payload, equivalent compared orbital fields  | 17,030,191 |
| Different parsed orbital fields                        |    364,186 |
| Unresolved parsing among differing payload groups      |          8 |
| Mean-motion disagreement                               |    105,716 |
| Different nonblank international designators           |      3,785 |

Normalized payload comparisons remove only verified serialization artifacts
and omit checksum characters. Stored-line equality is not necessarily
byte-identical source-record equality.

Compared orbital fields include the six orbital elements, BSTAR,
the two mean-motion derivatives and ephemeris type. Element set number,
revolution number and identity metadata were not included in this equivalence
comparison. Numerical field equivalence does not establish identical
publication events or physical trajectories.

Approximately 85.04% of excess observations occur in epoch years 2021–2025.

### Temporal change and fixed-cohort analysis

A retrospective fixed cohort of 11,662 catalog IDs was defined by at least
one observation in every calendar month of 2017–2025. This is a descriptive
diagnostic cohort, not an approved training population.

| Epoch year | All repeated keys (%) | Fixed-cohort repeated keys (%) |
| ---------- | --------------------: | -----------------------------: |
| 2017       |                 2.866 |                          2.346 |
| 2018       |                 2.706 |                          2.269 |
| 2019       |                 2.357 |                          2.084 |
| 2020       |                 4.832 |                          4.123 |
| 2021       |                19.428 |                         16.970 |
| 2022       |                21.742 |                         17.832 |
| 2023       |                19.661 |                         17.324 |
| 2024       |                22.955 |                         19.745 |
| 2025       |                17.715 |                         15.937 |

The denominator is distinct satellite-epoch keys in each population.
Between November and December 2020, repeated-key prevalence increased
from 3.408% to 19.105% across all IDs and from 2.913% to 17.059%
within the fixed cohort.

Population growth alone appears insufficient to explain this pattern.
Changes in observation cadence, catalog processing, publication or archival
practices, and population characteristics remain possible explanations.

The observed transition is in epoch time, not a verified provider
infrastructure change date. The analysis is descriptive, not a formal
change-point test.

| Period    | Repeated keys | Differences limited to element set/revolution fields |
| --------- | ------------: | ---------------------------------------------------: |
| 2017–2020 |     1,162,158 |                                     334,231 (28.76%) |
| 2021–2025 |    14,912,451 |                                  12,606,877 (84.54%) |

These comparisons use exact normalized payload content outside the specified
fields. No repeated key in 2017–2025 differed exclusively in the revolution
number field.

These findings motivate canonicalization and dependence-aware evaluation,
not conclusions about the cause of the changes.

## External research and outstanding source investigations

A supplementary literature investigation identified independently documented
historical TLE formatting anomalies, missing checksums, same-epoch
revisions, and limitations of element-set numbering.

Relevant references and investigation leads:

- [Space-Track documentation](https://www.space-track.org/documentation)
- [GP History schema](https://www.space-track.org/basicspacedata/modeldef/class/gp_history/format/html)
- [CelesTrak TLE format FAQ](https://celestrak.org/columns/v04n03/)
- [Kelso, TLE checksum controversy](https://celestrak.org/NORAD/documentation/checksum.php)
- [Vallado et al., Revisiting Spacetrack Report 3](https://celestrak.org/publications/AIAA/2006-6753/)
- [lintle independent validator](https://pypi.org/project/lintle/0.4.0/)
- [Python SGP4 implementation](https://github.com/brandon-rhodes/python-sgp4)
- [Python SGP4 TLE parser](https://github.com/brandon-rhodes/python-sgp4/blob/master/sgp4/io.py)
- [ISSFD 2024 same-epoch revision methodology](https://issfd.org/ISSFD_2024/ISSFD2024_20-37.pdf)
- [Historical spacetrack client changelog](https://spacetrack.readthedocs.io/en/0.16.0/changelog.html)
- [CelesTrak modern GP formats](https://celestrak.org/NORAD/documentation/gp-data-formats.php)
- [Parker et al., data-driven satellite drag modeling](https://doi.org/10.1029/2025SW004729)
- [Lidtke et al., TLE filtering investigation](https://doi.org/10.1016/j.asr.2018.10.018)
- [Picone et al., thermospheric density from spacecraft orbits](https://doi.org/10.1029/2004JA010585)
- [Abay et al., Two-Line Element Estimation Using Machine Learning](https://arxiv.org/abs/1902.04189)
- [TudatPy Space-Track documentation](https://py.api.tudat.space/en/stable/data/spacetrack.html)
- [CelesTrak historical GP archives](https://celestrak.org/NORAD/archives/request.php?FORMAT=xml)
- [CelesTrak historical SupGP archives](https://celestrak.org/NORAD/archives/sup-request.php)
- [USSF Space Fence announcement](https://www.spaceforce.mil/News/Article-Display/Article/2129325/ussf-announces-initial-operational-capability-and-operational-acceptance-of-spa/)
- [NASA identification and tracking systems](https://www.nasa.gov/smallsat-institute/sst-soa/identification-and-tracking-systems/)
- [ESA Space Environment Report 2026](https://www.esa.int/articles/esa-space-environment-report-2026)

The literature investigation also identified potential associations with
provider modernization, expanded surveillance capabilities and constellation
growth. Causation remains unverified. References require independent
researcher verification before manuscript inclusion.

Space-Track structured GP-history formats and CREATION_DATE metadata may
permit improved investigation of publication chronology and ambiguous
numerical fields. No suitable comprehensive structured historical bulk
archive was established. Adrien reported submitting a provider inquiry
on December 24 regarding availability, acquisition methods and research
publication permissions. Response pending; this is non-blocking.

Structured GP data may support improved field-level validation and
availability-aware forecasting. The proposed canonical schema should
accommodate nullable publication timestamps and source acquisition
formats while distinguishing independently acquired structured records
from locally converted TLE representations.

Investigate whether historical structured records preserve upstream
numerical precision or were reconstructed from existing TLE values.
Structured representations must not be assumed to correct historical
orbital estimation errors or underlying source corruption.

CREATION_DATE and GP_ID may help investigate distinct publication
events and revisions, subject to metadata reliability and authorized
provider access. Publication ordering must not be inferred solely
from element set numbers, archive labels or physical file ordering.

CelesTrak historical GP and SupGP observations remain potential
supplementary sources, subject to coverage, provenance and acquisition
constraints.

Future investigations include independent lintle validation, targeted
structured GP-history comparisons, Python/C++ SGP4 interpretation of
malformed fields, field-level parsing validity, historical checksum
conventions, and the source mechanism behind same-epoch and near-epoch
changes.

BSTAR is a fitted model-dependent parameter, not a direct physical
measurement of atmospheric drag. Negative or unusually large BSTAR values
are not automatically errors.

## Comprehensive canonicalization

The separately versioned comprehensive canonical collection contains one
provisional representative per exact satellite-epoch key across all represented
epoch years. Experiment-specific eligibility filtering remains separate from
canonical dataset construction.

Implemented provisional deterministic representative priority:

1. Successfully parsed orbital fields.
2. Passing basic orbital range checks.
3. Valid checksums, followed by missing checksums without mismatch,
   then mismatched checksums.
4. Stable source dataset identity and source-pair number.

These priorities do not establish publication chronology or orbital accuracy.
Representatives of conflicting or unresolved observations remain provisional.

Retain source identity, multiplicity, archive coverage, distinct orbital
variants, mean-motion spread, designator disagreement and relevant quality
indicators. Preserve source records and original dataset versions; source
pair numbers are unique only within their source dataset.

Keep near-coincident distinct epochs separate until a revised policy has
been evaluated. Treat scientific eligibility and quality filtering as
separate experiment policies, with coverage, target matching and selection
bias evaluated explicitly.

Actual publication availability remains unknown. The canonical inventory
is not evidence of prospective information availability.

Proposed evaluation direction: retain the full historical orbital
population, initially investigate broad 2004–2025 development coverage
alongside preferred focal investigation years of 2014, 2017, 2019
and 2025. These are candidate periods for complementary comparisons,
not restrictions on the comprehensive historical development population
or approved evaluation partitions.

Consider the forthcoming 2026 annual archive as a separately reserved
confirmatory candidate. Prevent incoming
archive records for earlier epochs from silently entering the frozen
development snapshot.

No confirmatory holdout, final partition dates, revised eligibility
policy or canonical representative accuracy claim has been jointly approved.

## Canonical dataset publication and verification

On December 28, 2026, Adrien completed researcher-led implementation, production
generation and independent verification of the comprehensive historical
canonical dataset.

The generator was implemented incrementally through guided development,
synthetic regression fixtures, bounded pilots and full-collection execution. The
previous canonicalization implementation and historical dataset versions remain
preserved.

| Verification item                      |         Result |
| -------------------------------------- | -------------: |
| Source datasets                        |             29 |
| Source candidate pairs                 |    232,380,555 |
| Previously quarantined pairs           |              4 |
| Input observations                     |    232,380,551 |
| Canonical observations                 |    214,809,949 |
| Consolidated excess observations       |     17,570,602 |
| Annual epoch partitions                |             67 |
| Output columns                         |             40 |
| Total Parquet bytes                    | 24,161,616,028 |
| Independently verified artifact hashes |            125 |
| Reported passing repository tests      |            177 |

Reproducibility references:

- Dataset version: `space_track_tle_historical_canonical_v1`.
- Generator: `scripts/build_historical_canonical_tle.py`.
- Regression tests: `tests/test_build_historical_canonical_tle.py`.
- Generator SHA-256:
  `eb4ac29869e1a1ca5c80f36119237c20dcf5e1b5833a01f31c6a2f2e29683051`.
- Published manifest SHA-256:
  `9e4ba156b227cdda7c23ad5845531290cf245c5151452f33757e5f5689a879eb`.
- Source ingestion plan: the pinned 29-source plan documented above.
- Partition coverage: 1959-01-01 UTC through 2026-01-01 UTC, exclusive.

Production generation used 16 DuckDB threads, a 64 GiB DuckDB memory limit and
four source-verification workers. The reported production execution time was
approximately seven minutes and 28 seconds.

Independent verification used a separate implementation that did not import the
canonical generator. It validated source and output hashes, schema consistency,
annual partition boundaries, exact-key uniqueness, source provenance,
representative selection, original observation fields, quality indicators and
complete source-observation accounting.

All 67 annual partitions passed verification. The independent verifier completed
in 94.30 seconds, including artifact integrity checks.

The verification was executed locally by Adrien. The generator fingerprint was
subsequently reconciled against the repository implementation. Persistent replay
tooling for the ad hoc independent verification remains a potential
reproducibility improvement.

### Reproduction and operational characteristics

The published dataset contains `manifest.json` and 67 annual Parquet files under
`observations/`, named by UTC epoch year. The manifest records the complete
source inventory, partition boundaries, row counts, artifact fingerprints,
schema, representative policy and software versions.

Reproduction command, using appropriately configured local source and output
directories:

```bash
python -u scripts/build_historical_canonical_tle.py \
    --plan-path "$PLAN_PATH" \
    --datasets-root "$DATASETS_ROOT" \
    --output-root "$REBUILD_ROOT" \
    --version space_track_tle_historical_canonical_v1 \
    --first-year 1959 \
    --last-year 2025 \
    --expected-plan-sha256 8effe6398ce42d25c8057661439129e55f096517f2c23404e326b55dc0411496 \
    --expected-row-count 214809949 \
    --workers 4 \
    --threads 16 \
    --memory-limit 64GiB
```

Use a separate, existing output root for reproduction. Do not overwrite
published artifacts. Physical Parquet serialization and manifest timestamps may
differ between executions; verify logical observations, provenance,
representative selection and quality indicators separately from byte-level
artifact identity.

The canonical schema retains all 28 original source fields, adds the source
dataset version, and includes 11 descriptive quality indicators calculated
across the complete satellite-epoch group. No additional experiment-specific
observations were excluded during canonicalization.

The comprehensive 2025 epoch partition contains 20,779,646 source observations
and 17,644,674 canonical observations. Its source scope differs from the
previous standalone 2025 dataset. The original 2025 dataset and its
corresponding results remain preserved.

Annual partitions are processed sequentially, using DuckDB's internal parallel
execution and concurrent source-file verification. The 2025 annual pilot
completed partition construction in 35.93 seconds, with reported peak process
memory of 28.92 GiB and average utilization of 3.16 CPU cores.

Current performance is sufficient for the research milestone. Parallel execution
of multiple annual partitions and additional performance optimization remain
optional future improvements.

## Remaining R1.2 work

Review experimental eligibility, chronological development and validation
partitions, prior researcher exposure and confirmatory holdout protection.

The canonical inventory preserves distinct near-coincident epochs and unknown
publication availability. Its engineering verification does not establish
orbital accuracy, prospective information availability or scientific
eligibility.

No new forecasting model results or independent confirmatory evaluation have
been produced. R1.2 remains in progress.
