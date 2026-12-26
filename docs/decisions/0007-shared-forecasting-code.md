# The forecasting code HERMES and Kairos share

Status: accepted on 2026-12-26. Issue: #26.

Settles the row "Shared forecasting and machine-learning code" of
[decision 0001](0001-suite-and-common-repository.md), point 2. Shared code follows
[decision 0006](0006-shared-kotlin-build.md).

## Context

HERMES Phase 8 brings learned forecasts. Its first wave (SKOHscripts/hermes#220) waits for the answer to one question:
which code of Kairos does HERMES take, through wip? Three facts frame it.

- **The rule**: code moves to wip when a second tool needs it, not before (decision 0001).
- **The need of HERMES has changed.** HERMES decision 0008 and SKOHscripts/hermes#30 planned a Monte Carlo by effort "as
  in Kairos" and an estimator by similar items. Since HERMES decision 0018 (2026-12-26), the end of a release is
  learned on past releases, no text is read for a duration, and the trials by work item give no date.
- **HERMES has a reference to match.** The fixtures of its Python reference (`conformance/fixtures/forecast`) pin its
  current forecast. Kairos has its own values written out in its tests, and shows a seed that people can keep. A move
  must change neither.

The code was read on 2026-12-26: Kairos at `c7d4dc26`, HERMES at `65b6241`. The HERMES specification of the forecast
had already named, on 2026-12-19, the percentile rank and the SplitMix64 mix as the first candidates. This decision
agrees with it.

## What was compared

R numbers are those of the HERMES specifications: `forecast.md` (F), `machine-learning.md` (ML), `product.md` (P),
`insights.md` (I). "Types" says whether the Kairos code reads types of its application.

| Candidate | Kairos | HERMES | Comparison | Types | Verdict |
|---|---|---|---|---|---|
| Percentile rank | `Percentiles.rank` | `percentileRank` (F R4) | same, line for line | no | **move with the first of the three below** |
| 64-bit mix | `ForecastRandom.mix`, `GOLDEN` | private `mix`, `GOLDEN` (F R5) | same, line for line | no | **move with the first of the three below** |
| Seed of a trial | `ForecastRandom.drawBase` | inside `monteCarloForecast` (F R5) | close: another derivation | no | stay |
| Generator by identity | `ForecastRandom.streamSeed`, `stream` | to write (ML R70) | same need | no | **move with R70** |
| Weighted percentile | `ModelEstimator.weightedQuantile`, private | to write (ML R21, R27, R64) | same rule | its neighbour only | **move with R64** |
| Interpolated percentile | none | `TeamFlow.percentile` (F R21) | different | no | stay |
| Throughput draws | `ThroughputModel`, `ForecastData` | `monteCarloForecast`, `weeklyThroughputSamples` (F R3 to R6, P R33) | close: weeks, unit, seed, dates | yes | stay |
| Effort draws | `ForecastData.errorFactor`, `EffortModel` | to write (ML R70) | different: a factor on hours, a duration read on a curve | yes | stay |
| Accumulation, cancellation | `DrawBatch`, `ForecastAccumulator`, `MonteCarlo.runBatch` | one sorted array; a run stops with its page or its training | different: HERMES needs no batches and no partial result | yes | stay |
| Histogram | `WeekBucket` | to write (ML R48) | different: trials by week, past misses by week | dates only | stay |
| Duration estimator, features | `EstimatorChain`, `ModelEstimator`, `Similarity`, `RidgePrior` | to write (ML R20, R21, R25) | different: other inputs, unit and model | yes | stay |
| Resemblance of texts | `TextFeatures`, `ModelIndex` | to write (ML R32) | close: 3 characters, or 3 to 5; other weights and scales | partly | stay |
| Survival curve | `Survival.survival`, private | to write (ML R17, R20, R26) | same estimator, weighted in HERMES | no | **move with R20** |
| Lives, windows, thresholds | `Survival.Model`, `lingerDays` | to write (ML R20, R26) | different: days since creation, working days in a state | yes | stay |
| Spread and calibration | `ModelGate.score`, `stretch` | to write (ML R13, R64) | different: a factor on each side, a shift of both ends, a factor by past misses | minutes | stay |
| Gate against a simple count | `ModelGate.evaluate` | to write (ML R11, I R7, P R39) | only the principle is common | yes | stay |
| Replay at past dates | `ModelGate.candidates`, `ModelReview.asOf` | to write (ML R15) | different: order of the tasks or today's data wound back, against recorded events | yes | stay |
| Scenarios | `Scenario.apply`, `SoloForecast.impact` | to write (ML R49, I R5) | different | yes | stay |
| Forecast by task, solo | `SoloForecast.run` | none | no need in HERMES | yes | stay |
| Working days | the shared `holidays` module | the same | already shared | no | done |

### Differences that would change a result

- **Percentile**: `TeamFlow.percentile` interpolates between two values, and a fixture pins it. The nearest rank must
  never replace it.
- **Seed**: Kairos mixes the seed, then the number of the draw. HERMES mixes the seed plus a multiple of the
  constant. Aligning one on the other changes its draws, so the values its tests write out and possibly the dates it
  shows. In Kairos it would also invalidate the results people kept with their seed (`ReproducibilityTest`).
- **Calendar of a week**: Kairos samples whole weeks from Monday to Sunday, prorates the current one and ends on the
  last working day of a week. HERMES samples windows of 7 days that end today, and turns a number of weeks into 5
  working days each.
- **Unit of the throughput**: Kairos counts tasks. HERMES subtracts a remaining effort, which may be a fraction.
- **Thin history**: under 4 active weeks Kairos gives no throughput forecast. HERMES gives one, marked unreliable.
- **Weighted percentile**: Kairos sorts by minutes, then by the order of the tasks, and compares a sum of weights with
  `q × total` in floating point. The shared function keeps that sort, that order of the sums and that comparison, or an
  estimate of Kairos can move.
- **Survival curve**: at equal age, Kairos counts the tasks done before it takes the unfinished ones out of those at
  risk. The shared function keeps this order. With every weight at 1 the sums are whole numbers, so Kairos should get
  the same bits; its tests have to prove it.
- **Rank of a calibration**: Kairos takes rank `⌈p × (n + 1)⌉`, on purpose, for a small sample. It is not the
  percentile rank, and stays apart.

## Decision

1. **Nothing moves before SKOHscripts/hermes#220 starts**, so this question no longer blocks it.
2. **When HERMES writes them, and not before**: the generator by identity (R70), the weighted survival curve (R20) and
   the weighted percentile (R64). The first of the three opens a module `forecast` in `kotlin/`, with its own spec.
   HERMES writes each one in this module instead of its `core`, from the Kairos code, and Kairos takes it afterwards. The
   change that opens the module also moves the percentile rank on whole numbers, and the SplitMix64 mix with its
   constant: both tools have written them already, line for line, so the move changes no result. The key of a generator
   is a number that each tool builds. The text hash (`ForecastRandom.fnv1a64`) follows only if HERMES needs it: in a
   product, a work item is identified by the address and the project of its tracker and by its number, so the number
   alone is not enough.
3. **Everything else stays in each tool**, as the table says.
4. **No result changes.** The shared functions keep the Kairos values written out in its tests. HERMES replays its
   fixtures, and every expected value of `ForecastTest` stays the same. A change of result is a change of the tool,
   decided there.
5. **The row of decision 0001 is narrowed**: estimators, calibration and Monte Carlo engines are not shared. What is
   shared is the small arithmetic under them.

## Issues to create once this is accepted

During SKOHscripts/hermes#220:

- SKOHscripts/wip: "Shared module forecast: generator by identity, weighted survival curve, weighted percentile", spec
  included, one commit for each, when HERMES writes the requirement that needs it. The first one brings the percentile
  rank and the mix, then a release of wip.
- SKOHscripts/hermes: "Take the forecast module of wip". It removes the two copies, and corrects `forecast.md`, which
  still says "decided at Phase 8", and the last lines of the design of `machine-learning.md`.

After, or beside it, without blocking it:

- SKOHscripts/Kairos: "Take the shared forecast module: rank, mix, generators, survival curve, weighted percentile", in
  one pull request once the module holds the five.

## Consequences

- SKOHscripts/hermes#220 can start. The shared code it needs is five small functions, not an engine.
- Step 5 of the [plan](../plan/README.md) asks that each module be used by both tools: the step stays open until Kairos
  takes this one.
- In Kairos, `ForecastRandom`, `Percentiles` and `Survival` keep their names and call the module, as `Workdays` does
  for `holidays`. Its French specs change by a reference only, in place
  ([decision 0004](0004-one-specification-format.md), point 6).
- HERMES compiles the sources of the module in its `core`, as it does for `holidays` (HERMES decision 0011).
- The module needs no library, so the versions of the shared build do not change.

## Rejected

- **Opening the module now, for the rank and the mix alone.** The rule allows it, since both tools have this code. But
  for 8 lines of HERMES it costs a spec the owner approves, a release of wip that the owner starts and a move of the pin
  of HERMES, all before the first wave, then a second release when the first new function comes.
- **Moving the generators of Kairos now**: R70 is specified, not written. Its key is not settled for a product of
  several trackers.
- **One Monte Carlo engine for both**: the weeks, the unit, the seeds and the dates differ, and the HERMES fixtures pin
  its own. A common engine would be options that each tool sets once.
- **Sharing the estimator, the gate or the scenarios**: they read the tasks and settings of Kairos, and HERMES asks
  other questions. An interface over both would serve nobody.
- **Aligning the seeds of the two tools**: figures would move, for no gain.
- **Sharing nothing**: the rank and the mix would stay written twice, and HERMES would write a second generator, a
  second survival curve and a second weighted percentile.

## Deferred

- The resemblance of texts: read again when HERMES writes R32 (SKOHscripts/hermes#222). What may be common then is the
  splitting of a text into words without accents, not the scores.
- The small linear solver inside `RidgePrior`: only if HERMES needs the same one for the regression of R21.
