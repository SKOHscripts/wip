# Shared forecasting calculations

_Role: give HERMES and Kairos the five small calculations under their forecasts, from one shared Kotlin Multiplatform
module, `forecast`, with the same bits on every target. Files covered: `kotlin/forecast/build.gradle.kts`,
`kotlin/forecast/src/commonMain/kotlin/com/skohscripts/wip/forecast/Percentiles.kt`,
`kotlin/forecast/src/commonMain/kotlin/com/skohscripts/wip/forecast/ForecastRandom.kt`,
`kotlin/forecast/src/commonMain/kotlin/com/skohscripts/wip/forecast/Survival.kt`. Tests:
`kotlin/forecast/src/commonTest/kotlin/com/skohscripts/wip/forecast/PercentilesTest.kt`,
`kotlin/forecast/src/commonTest/kotlin/com/skohscripts/wip/forecast/ForecastRandomTest.kt`,
`kotlin/forecast/src/commonTest/kotlin/com/skohscripts/wip/forecast/SurvivalTest.kt`,
`kotlin/forecast/src/commonTest/kotlin/com/skohscripts/wip/forecast/HermesTrialsTest.kt`._

Status: implemented on 2026-12-27. Ticket: [#81](https://github.com/SKOHscripts/wip/issues/81).

## 1. Business need

### Problem and goal

HERMES starts its learned forecasts (SKOHscripts/hermes#220). They need three calculations that Kairos already has:
random draws that depend only on what they are for, the share of past work still open after a number of days, and a
percentile in which some cases count more than others. Two smaller ones, the rank of a percentile and a mix of 64-bit
numbers, are written in both tools already, line for line. Written twice, they would drift, and here a difference in
the last bit is enough to move a date. Goal: these five calculations live once, in wip, give the same bits on every
target the tools ship, and change no figure that either tool shows today
([decision 0007](../decisions/0007-shared-forecasting-code.md)).

### Users and roles

- **HERMES and Kairos** call the module from their own code. Kairos takes it from the shared Kotlin build
  (`shared-kotlin.md` R3); HERMES compiles its sources from the `wip` submodule (HERMES decision 0011). They choose the
  seed, the data and the weights.
- **People who kept a forecast with its seed**, which Kairos shows, get the same forecast from it after the move.
- **Contributors of wip** change the module under this spec.

### Requirements

- **R1.** When a tool asks for the rank of a whole percentage P among N sorted results, the module gives the nearest
  rank: P × N / 100 rounded up, computed on whole numbers, at least 1 and at most N. When N is 0 or less, it gives 0.
- **R2.** When a tool gives a 64-bit number, the module gives its SplitMix64 mix, the last step of that public
  generator, which turns neighbouring numbers into unrelated ones. It also gives the constant of SplitMix64,
  0x9E3779B97F4A7C15: the mixes of 1, 2 and 3 times this constant are the first three numbers of the SplitMix64
  sequence of the seed 0.
- **R3.** When a tool gives four 64-bit numbers, the base of a trial, a domain, a key and an index (0 by default), the
  module gives the random generator of that identity, and its seed on request. Both depend on these four numbers alone,
  neither on the generators asked for before nor on what they drew. When one of the four changes, the seed changes.
- **R4.** When a tool gives lives, each with its age in whole days, whether it ended at that age or was last seen still
  open, and its weight (1 by default, 0 or more), the module gives their Kaplan–Meier curve: for each age at which a
  life ended, in ascending order, the share of the lives, from 1 to 0, still open after it. The share is 1 at the
  start. At each of these ages it is multiplied by 1 less the weight that ended there over the weight of every life
  that reached that age, those last seen open at that very age included. The order in which the lives are given changes
  nothing.
- **R5.** When a tool gives samples, each a value and its weight (0 or more), and a share Q from 0 to 1, the module
  gives the weighted percentile: with the samples sorted by value, those of equal value in the order given, the value of
  the first one at which the weights, added in that order, reach Q times their total. The result is one of the values
  given, never a number between two.

### Business rules and data

- **A percentage or a share**: R1 takes a whole percentage (85) and R5 a share (0.85), as the tools write them today.
- **The identity of a generator** (R3): the base stands for the seed of a forecast and the number of a trial, which each
  tool mixes in its own way; the domain for what is drawn (a duration, a capacity); the key for whom or what it is drawn
  for; the index for a week or a day. The key is a number that each tool builds from what identifies its items.
- **A life** (R4) is anything observed from its start: a task since its creation in Kairos, a stay in a workflow state
  in HERMES. One that is still open counts for what it says, "longer than its age". Left out, it would shorten every
  duration.
- **A weight** (R4, R5) says how much a life or a sample counts beside the others: 2 counts as two of them, 0.5 as half
  of one, 0 as none.

What moves to wip, and what stays in each tool:

| Moves to wip (this module) | Stays in Kairos | Stays in HERMES |
|---|---|---|
| The rank of a whole percentage (R1) | The values read at that rank, "at least" included; the rank of its calibration, ⌈p × (n + 1)⌉ | The percentile between two values of its team flow, which a fixture pins |
| The mix and its constant (R2) | The next number of a SplitMix64 sequence, the hash of a text | |
| The generator by identity (R3) | The base (its seed mixed, then the number of the trial), the domains, the keys | The base (its seed plus a multiple of the constant, mixed), the domains, the keys |
| The weighted survival curve (R4) | The lives and their groups, the window of 90 days, the thresholds | The stays and their weights, the cut at an age, the percentiles read on the curve |
| The weighted percentile (R5) | The neighbours and their weights, the outliers, the widening | The misses of the past releases and their weights |

### Errors and edge cases

- **No result to rank**: 0 (R1). A percentage under 0 gives the rank 1, one over 100 the rank N.
- **A very large N**: the largest 32-bit number does not overflow (R1).
- **A base that is not mixed** (R3): the base and the domain are combined before the first mix, so the base 1 with the
  domain 2 and the base 2 with the domain 1 give the same generator. A base is a mixed number, as both tools make it,
  never the bare number of a trial.
- **No life, or none that ended** (R4): no step, the share stays 1 at every age.
- **After the last step** (R4): the share stays what it is. It does not reach 0 while the oldest life is open: a
  duration that the curve does not reach is unknown, and the tool says so.
- **No sample, or only samples that weigh 0** (R5): no percentile. A sample that weighs 0 is never the result.
- **A share of 0 or less, or of 1 or more** (R5): the lowest value, or the highest.
- **A weight under 0, infinite or not a number** (R4, R5): refused with an error when the life or the sample is made.
  Accepted, it would give a wrong figure that looks right.

### Non-functional requirements

- **Pure**: no clock, no file, no network, no setting, and no seed of its own.
- **The same bits on the four targets** (`shared-kotlin.md` R1): fractions go through `+`, `−`, `×` and `÷` alone, which
  every target rounds in the same way, never through a logarithm, an exponential or a power. The draws are those of
  Kotlin's own seeded generator, one algorithm for every target.
- **No library** beyond Kotlin's own: the versions of the shared build do not change.
- **Licence**: AGPL-3.0-or-later, like the rest of wip and both tools.

### Success criteria

- R1: the ranks that Kairos and HERMES write in their tests (`PercentilesTest.kt::ranksLikeKairosAndHermes`); any part
  of a rank rounded up, a percentage out of bounds and the largest count
  (`PercentilesTest.kt::roundsUpWithinTheResults`); the forecasts that HERMES pins
  (`HermesTrialsTest.kt::drawsTheForecastsOfHermes`, `HermesTrialsTest.kt::replaysTheFixturesOfHermes`).
- R2: the reference sequence (`ForecastRandomTest.kt::mixesLikeTheReferenceSequence`); the forecasts that HERMES pins,
  whose trials are seeded with the mix (`HermesTrialsTest.kt::drawsTheForecastsOfHermes`,
  `HermesTrialsTest.kt::replaysTheFixturesOfHermes`).
- R3: the seed and the draws that Kairos pins (`ForecastRandomTest.kt::derivesTheSeedsOfKairos`,
  `ForecastRandomTest.kt::drawsTheSameSequenceOnEveryTarget`); the identity alone counts, and a base that is not mixed
  collides (`ForecastRandomTest.kt::dependsOnTheIdentityAlone`).
- R4: the shares and the ages that Kairos pins (`SurvivalTest.kt::givesTheSharesOfKairos`,
  `SurvivalTest.kt::fallsToOneFifthAtTheAgesOfKairos`); without weights, the bits of Kairos's own function on drawn
  lives (`SurvivalTest.kt::givesTheBitsOfKairosWithoutWeights`); an open life counts up to its age, that age included
  (`SurvivalTest.kt::countsAnOpenLifeUpToItsAge`); the weights (`SurvivalTest.kt::weighsTheLives`); exactly 0 once every
  life ended, whatever the weights (`SurvivalTest.kt::endsAtZeroWhenEveryLifeEnded`); any order of the lives
  (`SurvivalTest.kt::readsTheLivesInAnyOrder`); no step (`SurvivalTest.kt::givesNoStepWhenNothingEnded`); a wrong weight
  (`SurvivalTest.kt::refusesAWrongWeight`).
- R5: the percentiles that Kairos pins, and those of its own function on drawn neighbours
  (`PercentilesTest.kt::weighsLikeKairos`); weights of 1, and where the two rules part
  (`PercentilesTest.kt::weightsOfOneGiveTheNearestRank`); equal values
  (`PercentilesTest.kt::addsEqualValuesInTheOrderGiven`); no weight and the bounds of the share
  (`PercentilesTest.kt::givesNoPercentileWithoutWeight`); a wrong weight (`PercentilesTest.kt::refusesAWrongWeight`).
- Every test above runs on the JVM, the Android host, wasmJs and linuxX64 (`./gradlew build` in `kotlin/`).

### Out of scope / deferred

- **What decision 0007 leaves in each tool**: estimators, calibration, Monte Carlo engines, gates, scenarios and the
  base of a trial.
- **The hash of a text** (Kairos's `fnv1a64`): it joins the module only if HERMES needs it to build the key of a work
  item, which its number alone does not identify in a product (decision 0007, point 2).
- **Reading the curve** (the share at an age, the age at a share): one line in each tool, by its own rule.
- **A percentile between two values**: the team flow of HERMES interpolates and a fixture pins it. The nearest rank must
  never replace it.
- **The confidence interval of the curve**: neither tool asks for it.
- **The tools' adoption** (SKOHscripts/hermes#277, SKOHscripts/Kairos#393): written in "Adoption by the tools" below,
  done by their own pull requests.

## 2. Technical solution

### Design

- `kotlin/forecast/`: a Kotlin Multiplatform module of the shared build (`shared-kotlin.md` R6), package
  `com.skohscripts.wip.forecast`, the four targets, no dependency.
- `Percentiles.kt::Percentiles`: `rank` (R1), Kairos's function, moved; `weighted` (R5), from Kairos's private
  `weightedQuantile`: a stable sort by value, the total added in that order, then the running sum compared with
  `share × total` in floating point.
- `ForecastRandom.kt::ForecastRandom`: `GOLDEN` and `mix` (R2), `streamSeed` and `stream` (R3), Kairos's, moved. The
  seed is `mix(x + GOLDEN)` applied three times: to the base combined with the domain, to that result combined with the
  key, then with the index, each combination an exclusive or. The generator is `kotlin.random.Random` of that seed.
- `Survival.kt::Survival`: `curve` (R4), from Kairos's private `survival`. From the oldest age down, it adds up the
  weight at risk and, at each age, the weight that ended. It then multiplies the shares kept, from the youngest age up.

### Data model and migrations

None: no stored data.

### Interfaces

The public API, in `com.skohscripts.wip.forecast`:

| Declaration | Requirement |
|---|---|
| `Percentiles.rank(n: Int, percent: Int): Int` | R1 |
| `ForecastRandom.GOLDEN: Long`, `ForecastRandom.mix(x: Long): Long` | R2 |
| `ForecastRandom.streamSeed(base: Long, domain: Long, key: Long, index: Long): Long`, `ForecastRandom.stream(base: Long, domain: Long, key: Long, index: Long = 0): Random` | R3 |
| `Survival.Life(days: Int, ended: Boolean, weight: Double = 1.0)`, `Survival.Step(days: Int, open: Double)`, `Survival.curve(lives: List<Life>): List<Step>` | R4 |
| `Percentiles.Sample(value: Double, weight: Double)`, `Percentiles.weighted(samples: List<Sample>, share: Double): Double?` | R5 |

A wrong weight throws `IllegalArgumentException` from `Life` or `Sample`; no other call throws. `weighted` gives `null`
when there is no percentile.

### Where the expected values come from

Kairos is read at `c7d4dc26`, HERMES at `ea66475` (1.0.0).

| Values | Written in | Requirement |
|---|---|---|
| The ranks among 10, 20, 3, 1 and 0 results | Kairos, `PercentilesTest.nearestRankByHand` | R1 |
| The ranks among 10,000, 7, 1, 10 and 0 results | HERMES, `ForecastTest.ranksPercentilesByNearestRank` | R1 |
| 151, 172 and 185 weeks; 2, 5 and 8 weeks | HERMES, `ForecastTest.givesTheSameForecastForTheSameSeed` and `ForecastTest.convergesToAKnownLaw` | R1, R2 |
| The six cases that draw, with their tolerance | HERMES, `conformance/fixtures/forecast/monteCarloForecast.json` | R1, R2 |
| The first three numbers of the sequence of the seed 0, and the mix of 0 | Kairos, `ForecastRandomTest.splitMix64MatchesTheReferenceSequence` | R2 |
| The seed 7081222375932805331; the draws 0.7166763093610753, 0.6124772592049574 and 5 | Kairos, `ForecastRandomTest.derivedSeedsAreFixed` and `ForecastRandomTest.kotlinRandomGivesTheSameSequenceOnEveryTarget` | R3 |
| 0, 6 and 10 tasks in ten done within 90 days, the 6 from one third still open | Kairos, `SurvivalTest.openTasksCountAsNotYetDoneInsteadOfBeingIgnored`, `SurvivalTest.theShareIsTheKaplanMeierRatioOverTheNextNinetyDays` and `SurvivalTest.theLastSessionDatesTheEndRatherThanALaterEdit` | R4 |
| The ages 31, 39 and 30, at which one task in five is still open | Kairos, `LingerDaysTest` | R4 |
| 40, 50 and 65 minutes at the shares 0.1, 0.5 and 0.9 | Kairos, `ModelReproducibilityTest.theWeightedMedianAndItsIntervalAreFixed`, before its widening and its rounding | R5 |

Neither tool pins a curve with weights: those expected values are computed apart, with exact fractions, in Python.

### Adoption by the tools

Each tool does this in its own pull request; nothing here changes them. No figure and no expected value of a test moves.

**HERMES** (SKOHscripts/hermes#277), before the first calculation of SKOHscripts/hermes#220 that needs the module:

1. Move the `wip` pin to the wip release that holds this module.
2. core/build.gradle.kts: add the folder wip/kotlin/forecast/src/commonMain/kotlin to the sources of `commonMain`, next
   to the one of `holidays`. No library to add.
3. Forecast.kt of its `core`: remove `percentileRank`, `mix` and `GOLDEN`. `monteCarloForecast` reads
   `Percentiles.rank`, and seeds a trial with `ForecastRandom.mix(seed + (trial + 1) * ForecastRandom.GOLDEN)`, the seed
   it has today. `ForecastTest` calls `Percentiles.rank` with the same expected values. The percentile of the team flow
   stays.
4. Its specs: `forecast.md` (design, interfaces, "Out of scope", and the two decisions that say that no code is shared
   yet: the chance to be done by the due date, and what is taken from Kairos), `build.md` ("The shared Kotlin modules of
   the suite") and the end of the design of `machine-learning.md`.
5. Then, as it writes them: `Percentiles.weighted` for the misses of the past releases (`machine-learning.md R64`,
   `R65`, `R21`, `R27`), given in an order that does not change from one run to the next; `Survival.curve` for the stays
   (`R17`, `R20`, `R26`); `ForecastRandom.stream` for the trials by work item (`R70`), whose base is the mixed seed of
   step 3. The key stays to choose there: if it takes a hash of text, that hash joins this module.

**Kairos** (SKOHscripts/Kairos#393), in one pull request, the paths under kmp/core:

1. Move the `wip` pin to the wip release that holds this module.
2. build.gradle.kts, `commonMain` dependencies: `implementation("com.skohscripts.wip:forecast")`, next to `holidays`.
3. team/forecast/ForecastRandom.kt: `GOLDEN`, `mix`, `streamSeed` and `stream` call the module; its two multipliers go.
   `splitMix64`, `drawBase`, `fnv1a64` and the domains stay.
4. team/forecast/Percentiles.kt: `rank` calls the module; `nearestRank` and `atLeast` stay.
5. forecast/Survival.kt walks the curve twice, in `survival` and in `lingerDays`. Both read `Survival.curve` instead:
   the share after some days is the one of the last step up to that age, 1 before the first; the learned age is the one
   of the first step whose share is `LINGER_OPEN` or less, and its floor stays.
6. engine/model/ModelEstimator.kt: `weightedQuantile` calls `Percentiles.weighted` with the neighbours **sorted by
   ascending `order` first**. They come in descending order, and equal durations are added in the order given (R5).
7. Its French specs change by a reference, in place (decision 0004, point 6): `equipe-simulation.md` (§ Moteur),
   `previsions-taches.md` (§ Étape E), `taches-qui-trainent.md` (§ Échéance apprise) and `estimateur-modele.md` (§ 3).

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `Percentiles.kt::rank` | `PercentilesTest.kt::ranksLikeKairosAndHermes`, `PercentilesTest.kt::roundsUpWithinTheResults`, `HermesTrialsTest.kt::drawsTheForecastsOfHermes`, `HermesTrialsTest.kt::replaysTheFixturesOfHermes` |
| R2 | `ForecastRandom.kt::GOLDEN`, `ForecastRandom.kt::mix` | `ForecastRandomTest.kt::mixesLikeTheReferenceSequence`, `HermesTrialsTest.kt::drawsTheForecastsOfHermes`, `HermesTrialsTest.kt::replaysTheFixturesOfHermes` |
| R3 | `ForecastRandom.kt::streamSeed`, `ForecastRandom.kt::stream` | `ForecastRandomTest.kt::derivesTheSeedsOfKairos`, `ForecastRandomTest.kt::drawsTheSameSequenceOnEveryTarget`, `ForecastRandomTest.kt::dependsOnTheIdentityAlone` |
| R4 | `Survival.kt::curve`, `Survival.kt::Life`, `Survival.kt::Step` | `SurvivalTest.kt::givesTheSharesOfKairos`, `SurvivalTest.kt::fallsToOneFifthAtTheAgesOfKairos`, `SurvivalTest.kt::givesTheBitsOfKairosWithoutWeights`, `SurvivalTest.kt::countsAnOpenLifeUpToItsAge`, `SurvivalTest.kt::weighsTheLives`, `SurvivalTest.kt::endsAtZeroWhenEveryLifeEnded`, `SurvivalTest.kt::readsTheLivesInAnyOrder`, `SurvivalTest.kt::givesNoStepWhenNothingEnded`, `SurvivalTest.kt::refusesAWrongWeight` |
| R5 | `Percentiles.kt::weighted`, `Percentiles.kt::Sample` | `PercentilesTest.kt::weighsLikeKairos`, `PercentilesTest.kt::weightsOfOneGiveTheNearestRank`, `PercentilesTest.kt::addsEqualValuesInTheOrderGiven`, `PercentilesTest.kt::givesNoPercentileWithoutWeight`, `PercentilesTest.kt::refusesAWrongWeight` |

### Decisions and pitfalls

- **The five functions of decision 0007, and nothing else** (2026-12-27): what surrounds them in each tool reads its own
  data and answers its own questions.
- **The five in one pull request, a commit for each** (2026-12-27): decision 0007 brings each function when HERMES
  writes the requirement that needs it. The three that HERMES lacks belong to one wave, SKOHscripts/hermes#220, which
  starts now: brought together, ahead of the requirements, they cost one spec to approve, one release of wip and one
  move of each pin. The key of a generator is a plain number, so what decision 0007 left open for it stays open.
  Rejected: a pull request and a release for each.
- **Kairos's names and behaviour, in objects** (2026-12-27), as `holidays` did: `Percentiles`, `ForecastRandom` and
  `Survival`. Kairos keeps objects of the same names, which call these, and its callers change no line.
- **The steps of the curve, not the share at one age** (2026-12-27): Kairos walks the same curve in two places, for the
  share at an age and for the age at a share, and HERMES reads both. A list of steps answers each in one line. Rejected:
  Kairos's private function alone, which gives a share at an age and would leave the second walk written twice.
- **The weight at risk is added up from the oldest life down** (2026-12-27): Kairos takes the lives out of a total. With
  whole numbers both ways give the same bits. With fractions, a subtraction leaves a remainder: over 20,000 drawn sets
  in which every life ended, the share went under 0 in 8,412 and did not end at 0 in 16,830. Added up, it is 0 in all of
  them, and never leaves 0 to 1, as the weight that ended is part of the same sum.
- **The order counts for R5, not for R4** (2026-12-27): the last bit of a sum of fractions follows its order. For the
  curve, the lives of one age are added by ascending weight, so a base read in another order gives the same bits. The
  percentile keeps the order given for equal values: it is the order of Kairos's sums (decision 0007), and it can move a
  result. The values 1, 1, 1 and 2 with the weights 0.1, 0.2, 0.5 and 0.8 have 1 for median; with the first three
  weights the other way round, 2.
- **Pitfall: the weighted percentile is not the rank of R1** (2026-12-27): its sums and its product `share × total` are
  rounded, by decision 0007, so a sample that reaches the share exactly can miss it by the last bit, and the next one is
  given. With weights of 1 the two agree at 5, 10, 25, 50, 75, 80, 85, 90 and 95 %, checked up to 200,000 samples, but
  not at 7 %: it gives the 8th of 100 samples, and the rank is 7. With weights of 0.3, the median of six samples is the
  4th, and the rank is 3. Results that all count the same are ranked with R1.
- **A wrong weight is refused where the life or the sample is made** (2026-12-27): the error then names the caller that
  built it. Rejected: skipping it, which hides a defect behind a plausible date.
- **This spec is `shared-forecast.md`** (2026-12-27): HERMES has a `forecast.md` of its own, with other requirements
  under the same numbers. It compiles these sources, whose comments cite this spec, and decision 0007 names that file.
- **Consumer probes** (2026-12-27): the steps of "Adoption by the tools" that touch code, applied to a copy of each tool
  with this module in its `wip` folder; no expected value of a test changed. Kairos at `c7d4dc26`: the 1,052 JVM tests
  of its core pass (`:core:jvmTest`), and its core compiles for Android and the browser (`:core:compileAndroidMain`,
  `:core:compileKotlinWasmJs`). HERMES at `ea66475`: the tests of its core pass, 205 on the JVM and 201 on linuxX64
  (`:core:jvmTest`, `:core:linuxX64Test`), and so does the replay of its fixtures (`:conformance:jvmTest`). Not run:
  Kairos's wasm tests in Chrome, its F-Droid build, the other modules of both tools.
- **Pitfall: Kotlin's seeded generator may change** (2026-12-27): Kotlin documents that a future version may draw
  another sequence from the same seed. `ForecastRandomTest.kt` and `HermesTrialsTest.kt` would then fail: such an
  upgrade moves the figures of both tools and is decided there, before the shared build moves.

### Open questions

None. This spec is new: the owner approves it in the pull request that brings the module.

### Impacts on existing specs

- `shared-kotlin.md`: the shared build holds a second module, `forecast`: the files covered, the goal, the design, the
  modules' own specs and the traceability of R1, R4 and R6 name it.
