# Changelog

All notable changes to ITOM are listed in this file, newest version first.
The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and version numbers follow
[Semantic Versioning](https://semver.org/), adapted to a model framework:

- **MAJOR**: existing inputs (Excel input format, config keys) or output formats stop working.
- **MINOR**: new, backward compatible features, or a fix that changes model results.
- **PATCH**: fixes and speed-ups that do not change the results of scenarios that worked before.

Changes that alter model results are listed under **Results change** in each version.

## [1.0.0] - 2026-12-17

First numbered release. It contains everything on `main` up to commit 40f08ba plus the changes below.
Existing input files and configs keep working without changes.

### Results change

- **Salvage value with linear depreciation, tinyomo framework** (constraint SV1): for technologies whose
  operational life reaches beyond the model horizon, with `DepreciationMethod` = 2, or method 1 with a
  discount rate of 0, the salvage value was forced to 0, so the residual value of these investments was
  never credited. It is now calculated from the new capacity, as in the Pyomo model. Affected scenarios
  get different results, e.g. the objective of the large petrochemical test scenario changed by -4.5 %;
  the four steel test scenarios are unchanged. The Pyomo framework was already correct.

### Added

- `TotalAnnualMaxNewCapacity(t,y)` and constraint NCC3: maximum new capacity of a technology per year,
  summed over all regions.
- `TotalAnnualEmissionLimit(e,y)` and `TotalModelPeriodEmissionLimit(e)` with constraints E11 and E12:
  emission limits per year and over the modelling period for all regions together.
- `TransportCostInterReg` can be given per product (with a PRODUCT column). The framework detects the
  form from the input data; input data without PRODUCT column keep working as before.
- Shadow prices are also exported undiscounted, with two time frames
  (`undiscounted_shadow_price_short_timeframe`, `undiscounted_shadow_price_log_timeframe`).
- Version number in `src/_version.py`. Each run of `run.py` prints it and appends the version, git commit,
  scope and Python version to `output/<scenario>/run_info.yaml`.
- `tools/lp_equivalence.py` compares two LP files semantically; `tools/compare_builds.sh` builds a
  scenario with two code versions and compares the LP files.
- `tests/test_sparse_enumeration.py` checks that the sparse constraint enumeration of the tinyomo
  model lists every position that has a constraint.
- Option `framework: sparse_enumeration` in the config (default `True`).

### Changed

- **Much faster LP build with tinyomo**, with byte-identical LP files. Measured build times on the server
  (scope `build_lp`) went down from 12,700-23,600 s to 30-160 s for the four test scenarios, and peak
  memory from 85-317 GB to 1-2.5 GB. This comes from the updated `tinyomo.py` (input loading, sparse
  constraint enumeration, faster parameter and variable lookups, faster file writing) and from faster
  constraint rules in the model.
- `tinyomo.py` stops with an error when an input file exists but cannot be read, instead of silently
  using default values. A missing input file still means default values.
- `requirements.txt` lists the minimum tested versions instead of exact pins, and drops packages the
  code does not use (`glpk` Python package, `matplotlib`).
- The unused `version` key was removed from `configs/default_config.yaml`; config files that still have
  it keep working.

### Fixed

- Pyomo framework: every model class accepts `tr_interreg_costs`. Before, Pyomo runs without transport
  hub or with retrofit stopped with a `TypeError`.
- Pyomo framework: `abstract_itom_retrofit_impurities` could not be created (`HighMaxDefault` missing).
- tinyomo framework: `TotalModelPeriodEmissionLimit` was not declared.
- `tr_interreg_costs` is set in every `run.py` scope (before, `build_and_solve_lp` failed with a `KeyError`).

### Documentation

- New parameters and constraints documented (NCC3, E11, E12, `TransportCostInterReg`), with a new
  table of emission parameters and an emissions section.
- Corrected defaults and indices in the parameter tables.
- The constraint descriptions are rendered on Read the Docs (model dependencies are mocked for autodoc).
- Versioned documentation on Read the Docs: `stable` (latest release) and `latest` (`main`).

[1.0.0]: https://github.com/wupperinst/itom/releases/tag/v1.0.0
