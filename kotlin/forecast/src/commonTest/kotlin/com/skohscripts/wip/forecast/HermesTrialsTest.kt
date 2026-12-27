package com.skohscripts.wip.forecast

import kotlin.math.abs
import kotlin.random.Random
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertTrue

/** The trials of HERMES 1.0.0, replayed on the mix and the rank of the module: the forecasts it pins must not move. */
class HermesTrialsTest {

    /** The weeks at 50, 85 and 95 %, drawn as its `monteCarloForecast` does; no trial here comes near its horizon of 520 weeks. */
    private fun forecast(samples: List<Int>, remaining: Double, trials: Int = 10_000, seed: Long = 1234): List<Int> {
        val weeks = IntArray(trials) { trial ->
            val random = Random(ForecastRandom.mix(seed + (trial + 1) * ForecastRandom.GOLDEN))
            var covered = 0L
            var drawn = 0
            while (covered < remaining) {
                covered += samples[random.nextInt(samples.size)]
                drawn++
            }
            drawn
        }
        weeks.sort()
        return listOf(50, 85, 95).map { weeks[Percentiles.rank(trials, it) - 1] }
    }

    /** shared-forecast R1, R2: ForecastTest there, givesTheSameForecastForTheSameSeed and convergesToAKnownLaw. */
    @Test
    fun drawsTheForecastsOfHermes() {
        assertEquals(listOf(151, 172, 185), forecast(listOf(0, 0, 0, 1, 0, 2, 0, 0, 1, 0), 60.0, trials = 1_000, seed = 42))
        assertEquals(listOf(2, 5, 8), forecast(listOf(1, 0, 0), 1.0, trials = 20_000))
    }

    /** shared-forecast R1, R2: the cases of conformance/fixtures/forecast/monteCarloForecast.json that draw, by id, with their tolerance. */
    @Test
    fun replaysTheFixturesOfHermes() {
        fun case(id: String, samples: List<Int>, remaining: Double, expected: List<Int>, tolerance: Int = 0) {
            val weeks = forecast(samples, remaining)
            assertTrue(expected.zip(weeks).all { (e, w) -> abs(e - w) <= tolerance }, "$id: $weeks, not $expected")
        }
        case("constant-samples", listOf(2, 2, 2, 2), 5.0, listOf(3, 3, 3))
        case("constant-exact-cover", listOf(3), 6.0, listOf(2, 2, 2))
        case("fractional-remaining", listOf(4, 4), 4.5, listOf(2, 2, 2))
        case("varied-samples", listOf(0, 1, 2, 3, 5, 2, 1, 0, 4, 2), 20.0, listOf(10, 13, 15), tolerance = 1)
        case(
            "half-year-samples", listOf(3, 1, 0, 2, 4, 2, 2, 5, 1, 0, 3, 2, 1, 2, 6, 0, 1, 3, 2, 2, 4, 1, 0, 2, 3, 1),
            40.3, listOf(20, 24, 26), tolerance = 1,
        )
        case("sparse-samples", listOf(0, 0, 0, 1, 0, 2, 0, 0, 1, 0), 6.0, listOf(15, 22, 28), tolerance = 1)
    }
}
