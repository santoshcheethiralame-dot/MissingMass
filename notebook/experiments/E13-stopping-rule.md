# E13: When can we stop auditing? A coverage stopping rule

| Field | Value |
|---|---|
| Status | registered; pilot done (R003); confirmatory R001 needs E02, E06, E09, E10 |
| Owner | Santosh |
| Tier | core |
| Stage | 2 confirmatory (uses data from E02, E06, E09, E10) |
| Depends on | E02, E06, E09, E10 |
| Study hypotheses | PH6 |
| Testbed | resampled campaigns from completed runs; no new runs |
| Compute | CPU |
| Pre-registration | not frozen |

## 1. Question

The practical question for a lab: when is it safe to stop adding audit or
red-team runs? A rule that stops when estimated coverage reaches a target is
only useful if it reaches the target in most campaigns, not just on average.
Technology-assisted document review uses Chao's estimator in exactly this
way: mean recall met its target, but only about 70% of individual reviews
did.

The closest AI-testing work is Li, Hays, Ramdas and Raghavan (2026,
arXiv 2611.15835). Their rule stops when an anytime-valid upper bound on the
chance of an unseen failure falls below a threshold. It needs no model of
detectability, but it treats one draw at a time. E13 reports their bound
as a descriptive comparator, R-CS (D-019, §2b), outside the
pre-registration.

## 2. Pre-registration

<!-- prereg:start -->
### Aims
Evaluate coverage-based stopping rules for reliability and runs saved.

### Testbed
Campaigns are built by drawing run orders at random (1,000 permutations)
from the evaluation and reference runs of E02, E06, E09 (each configuration)
and E10 (arms A1 and A2). The truth C(k) after k runs uses the reference
π_i.

### Rules
- **R-point:** stop at the first k ≥ 3 where Ĉ(k) ≥ c*.
- **R-lower:** stop at the first k ≥ 3 where the lower 95% bootstrap bound
  of Ĉ(k) ≥ c*.
- **R-fixed:** always run K_max (the maximum available).
- Targets c* ∈ {0.8, 0.9}.

### Performance measures
- Success rate: share of campaigns with true C ≥ c* at stopping.
- Runs saved vs R-fixed.
- Undershoot when the rule fails.

### Hypotheses and decision rules

| ID | Hypothesis | Measure | Supported if | Not supported if |
|---|---|---|---|---|
| H13a (→ PH6) | R-lower is reliable | success rate at c* = 0.9, pooled over testbeds with non-adaptive runs | ≥ 0.80 | < 0.70 |
| H13b (→ PH6) | R-lower saves effort | median runs saved | ≥ 30% | < 10% |
| H13c | R-point is not reliable enough | success rate at c* = 0.9 | < R-lower's | ≥ R-lower's |
| H13d | Adaptive campaigns break the rule | success rate, E10 A2 vs A1 | lower for A2 | not lower |

### Planned runs

| Run | Configuration | Replicates | Expected cost |
|---|---|---|---|
| R001 | All rules × testbeds | 1,000 permutations each | CPU hours |

### Sample size
1,000 permutations per testbed. These permutations are not independent of
each other, so intervals use a bootstrap over the underlying items or cells.

### Analysis plan
Confirmatory: H13a to H13d. Exploratory: an adaptive-aware rule using the A3
correction.

### Exclusions and missing data
Testbeds where K_max < 6 (e.g. E02) are reported separately and excluded from
the pooled H13a figure.

## 2a. Implementation notes (2026-10-23, before the freeze)

- The pilot (R003) ran on simulated campaigns. The confirmatory runner is
  `analysis/e13/run.py` (refuses a dirty tree; smoke tests use permutation
  keys from 9000), tested in `tests/test_e13_run.py`.
- A campaign is a random order of a cell's *estimation* runs (K_max = their
  number). π_i is the catch rate over the cell's *reference* runs.
- E02 cells have no reference runs, so π comes from all runs; they are
  flagged, and with K_max = 5 they are excluded from pooled H13a anyway
  (§2).
- E09 configurations enter as cells of one testbed. E10 arms enter as
  testbeds `E10-A1` and `E10-A2` (A2 marked adaptive and excluded from
  H13a).
- The H13a CI is a bootstrap over cells (§2 allows items or cells).

<!-- prereg:end -->

## 2b. R-CS: descriptive comparator, not pre-registered (D-019)

Added 2026-11-23 and moved out of the lock on 2026-11-28. Kushal's review
on PR #36 pointed out that R-CS equals R-fixed by construction at E13's
K_max, so it has nothing to test there.

**Rule.**
- Stop at the first k ≥ 3 where U(k) < 1 − c*. U(k) is the anytime-valid
  95% upper confidence sequence of Li et al. (arXiv 2611.15835,
  Algorithm 1, as implemented in their Appendix C.1).
- Each run is one draw. Its observation Z_k is the share of run k's
  detections not found by runs 1 to k − 1 (0 if run k finds nothing). So
  Z_1 = 1 whenever run 1 finds anything.
- U(k) bounds the expected Z of the next run.

**What it can do here (arithmetic, not data).**
- Take the best case for stopping: run 1 finds something (Z_1 = 1), and no
  later run finds anything new (Z = 0).
- Even then, U(k) first drops below 0.2 at k = 32 and below 0.1 at k = 59.
- On every testbed with K_max < 32, including all of E13's (K_max ≤ 16),
  R-CS cannot stop early. It equals R-fixed.
- This contrast belongs in related work, not in a hypothesis.

**Reporting.** `analysis/e13/run.py` prints R-CS's success rate and runs
saved next to R-lower, labelled descriptive. A variant with single
detections as the draws (each run's detections in random order) is the
only version that could fire. It breaks the bound's i.i.d. assumption
within a run, so it is exploratory.

**Implementation** (`crsafety.stopping`: `new_share`, `unseen_ucs`,
`stop_cs`).
- **Settings, as in the paper's Appendix C.1:**
  - restart weights w_s = 1 / (2.11 (s+1) log(s+1)²);
  - a reserve of 0.999 − Σ w for restarts not yet started;
  - 100 betting fractions λ on a midpoint grid in (0, 1), equal weights;
  - α = 0.05;
  - bisection keeps the upper end, so rounding is conservative.
- **Checked against the authors' code by reading it, not by running it.**
  `github.com/rachelli2019/unseen-failures-code`, commit `293527e`,
  `src/av_core.py`: the weight indexing, the 0.999 reserve and the
  e-process 1 + λ(u − z) match.
- **Our extension: Z can be any value in [0, 1].** The paper's Z is binary.
  The proof still works, because each factor 1 + λ(u − Z) stays positive
  for λ < 1, and its conditional mean is at most 1 whenever the next run's
  expected Z is at least u.
- **Two approximations, so R-CS is scored against the true C like every
  other rule:**
  - E13's campaigns permute a fixed, finite set of runs, so each run is
    drawn without replacement and the paper's i.i.d. assumption holds only
    approximately;
  - U bounds E[Z_{k+1}], a mean of ratios, while the truth 1 − C(k) is a
    ratio of means.
- **Tests** (`tests/test_stopping.py`): the 32-run and 59-run thresholds
  with Z_1 = 1 (27 and 51 if Z_1 = 0 too); coverage at a constant rate of
  0.05; and no early stop at K = 16.

## 3. Contingencies

| If this happens | Then | Deviation? |
|---|---|---|
| A source experiment is missing | Evaluate on what exists and say so | Yes |
| R-lower never stops (bound too wide) | Report that. It is a usable negative: the budget is too small for the target | No |
| Li et al. revise their bound (a new arXiv version or code commit) before E13 freezes | Update R-CS to match, and note the version in §2b | No (R-CS is not pre-registered) |

## 4. Runs

<!-- runs:start -->
| Run | Title | Owner | Status | Started | Finished | Commit | Summary |
|---|---|---|---|---|---|---|---|
| E13-R001 | All rules x testbeds | Santosh | planned |  |  | 5d46498 |  |
| E13-R002 | Pilot (declared): rules on simulated campaigns | Santosh | failed | 2026-10-22 | 2026-10-22 | 5d46498+dirty | Bug: crashed before any campaign finished (stop_lower rejected a SeedSequence seed). Fixed with a test; re-run as E13-R003 |
| E13-R003 | Pilot (declared): rules on simulated campaigns (retry of E13-R002 after bug fix) | Santosh | succeeded | 2026-10-22 | 2026-10-22 | 5870a84+dirty | Pilot, 200 simulated campaigns x 6 worlds: R-lower (D-010 bound) success 0.93-0.985 where the target is reachable, median runs saved 19-69%; R-point 0.50-0.79; both fail with one shared family (0%); Zipf 0.5 never reaches 0.8 within K=16 (rules correctly do not stop) |
<!-- runs:end -->

## 5. Results

**R-lower's bound (D-010).** The "lower 95% bootstrap bound of Ĉ(k)" is the
one-sided lower bound of `crsafety.coverage_interval` (realized-coverage
bootstrap, B = 1,000), because E01 showed that the iNEXT interval
under-covers the realized coverage. Code: `crsafety.stopping`.

**Pilot (declared; simulated campaigns, not the E13 testbeds; not evidence
for H13a–H13d).** E13-R003 (E13-R002 crashed on a seeding bug before any
campaign finished, and was fixed and re-run). 200 fresh simulated campaigns
per world, K_max = 16 (12 for N = 20), B = 500.

| world | target | R-point success | R-lower success | R-lower median runs saved |
|---|---|---|---|---|
| homogeneous | 0.9 | 0.79 | 0.985 | 25% |
| logit-normal σ = 1 | 0.9 | 0.60 | 0.945 | 19% |
| logit-normal σ = 2 | 0.9 | 0.56 | 0.930 | 31% |
| N = 20, K = 12, p̄ = 0.4 | 0.9 | 0.50 | 0.965 | 33% |
| Zipf α = 0.5 | 0.8 / 0.9 | 0 | 0 (never stops; target unreachable by K = 16) | 0% |
| one shared family | 0.9 | 0 | 0 | 25% |

Full table: `results/E13/E13-R003/summary.md`. The pilot suggests R-lower
can meet H13a where runs are independent, and that shared-family
dependence breaks every rule, as H13d anticipates for adaptivity.

### Confirmatory

### Exploratory

## 6. Deviations

_None._
