package com.skohscripts.wip.forecast

import com.skohscripts.wip.forecast.Percentiles.Sample
import kotlin.random.Random
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith

class PercentilesTest {

    /** shared-forecast R1: the ranks written in PercentilesTest of Kairos, then in ForecastTest of HERMES. */
    @Test
    fun ranksLikeKairosAndHermes() {
        fun ranks(n: Int, vararg percents: Int) = percents.map { Percentiles.rank(n, it) }
        assertEquals(listOf(1, 5, 9, 10, 10), ranks(10, 0, 50, 85, 95, 100))
        assertEquals(listOf(17, 19), ranks(20, 85, 95))
        assertEquals(listOf(2), ranks(3, 50))
        assertEquals(listOf(1, 1), ranks(1, 50, 99))
        assertEquals(listOf(0), ranks(0, 50))

        assertEquals(listOf(5_000, 8_500, 9_500), ranks(10_000, 50, 85, 95))
        assertEquals(listOf(4, 6, 7), ranks(7, 50, 85, 95)) // 3.5, 5.95 and 6.65, rounded up
        assertEquals(listOf(1, 1, 1), ranks(1, 50, 85, 95))
    }

    /**
     * shared-forecast R1: the least part of a rank counts for a whole one, which the ranks above do not show; a percentage
     * out of bounds gives the first or the last rank, no result gives 0, and the largest count fits.
     */
    @Test
    fun roundsUpWithinTheResults() {
        assertEquals(2, Percentiles.rank(11, 10)) // 1.1
        assertEquals(1, Percentiles.rank(10, -5))
        assertEquals(10, Percentiles.rank(10, 101))
        assertEquals(0, Percentiles.rank(-1, 50))
        assertEquals(Int.MAX_VALUE, Percentiles.rank(Int.MAX_VALUE, 100))
    }

    private class Neighbour(val minutes: Int, val order: Long, val weight: Double)

    /** Kairos's private `weightedQuantile` (engine/model/ModelEstimator.kt at c7d4dc26), kept as it was: the oracle of the test below. */
    private fun kairosQuantile(neighbours: List<Neighbour>, q: Double): Double {
        val sorted = neighbours.sortedWith(compareBy<Neighbour> { it.minutes }.thenBy { it.order })
        var total = 0.0
        for (n in sorted) total += n.weight
        var cumulative = 0.0
        for (n in sorted) {
            cumulative += n.weight
            if (cumulative >= q * total) return n.minutes.toDouble()
        }
        return sorted.last().minutes.toDouble()
    }

    /** shared-forecast R5: the percentiles of Kairos, given its neighbours by ascending order: those it pins, then 2,000 drawn sets. */
    @Test
    fun weighsLikeKairos() {
        fun ofKairos(neighbours: List<Neighbour>, q: Double) =
            Percentiles.weighted(neighbours.sortedBy { it.order }.map { Sample(it.minutes.toDouble(), it.weight) }, q)
        // The four neighbours of ModelReproducibilityTest, most recent first, with the weights that Kairos gives them.
        val pinned = listOf(
            Neighbour(65, 5, 0.45222309236714586), Neighbour(25, 3, 0.12022494047102383),
            Neighbour(40, 2, 0.47666557821466093), Neighbour(50, 1, 0.6750703022210267),
        )
        assertEquals(listOf<Double?>(40.0, 50.0, 65.0), listOf(0.10, 0.5, 0.90).map { ofKairos(pinned, it) })

        val random = Random(81)
        repeat(2_000) {
            // Few durations and few weights: many equal values, and sums that end on the share, where the last bit decides.
            val drawn = List(random.nextInt(1, 13)) { Neighbour(5 * random.nextInt(1, 4), it.toLong(), random.nextInt(1, 10) / 10.0) }.shuffled(random)
            for (q in listOf(0.10, 0.5, 0.90)) assertEquals<Double?>(kairosQuantile(drawn, q), ofKairos(drawn, q))
        }
    }

    /** shared-forecast R5: weights of 1 give the nearest rank at the shares the tools read; the two rules part elsewhere. */
    @Test
    fun weightsOfOneGiveTheNearestRank() {
        fun weighted(n: Int, share: Double, weight: Double = 1.0) = Percentiles.weighted(List(n) { Sample(it + 1.0, weight) }, share)
        for (n in 1..200) {
            for ((percent, share) in listOf(10 to 0.10, 50 to 0.5, 85 to 0.85, 90 to 0.90, 95 to 0.95)) {
                assertEquals(Percentiles.rank(n, percent).toDouble(), weighted(n, share), "$percent % of $n")
            }
        }
        assertEquals(7 to 8.0, Percentiles.rank(100, 7) to weighted(100, 0.07))
        assertEquals(3 to 4.0, Percentiles.rank(6, 50) to weighted(6, 0.5, weight = 0.3))
    }

    /** shared-forecast R5: the weights of equal values are added in the order given, which can move the result. */
    @Test
    fun addsEqualValuesInTheOrderGiven() {
        val last = Sample(2.0, 0.8)
        val ones = listOf(0.1, 0.2, 0.5).map { Sample(1.0, it) }
        assertEquals(1.0, Percentiles.weighted(ones + last, 0.5))
        assertEquals(2.0, Percentiles.weighted(ones.reversed() + last, 0.5))
        assertEquals(1.0, Percentiles.weighted(listOf(last) + ones, 0.5))
    }

    /** shared-forecast R5: nothing that weighs gives no percentile; a share out of bounds gives the lowest or the highest value that weighs. */
    @Test
    fun givesNoPercentileWithoutWeight() {
        assertEquals(null, Percentiles.weighted(emptyList(), 0.5))
        assertEquals(null, Percentiles.weighted(listOf(Sample(1.0, 0.0), Sample(2.0, 0.0)), 0.5))
        val samples = listOf(Sample(9.0, 0.0), Sample(3.0, 0.7), Sample(1.0, 0.0), Sample(2.0, 0.1))
        assertEquals(listOf<Double?>(2.0, 2.0, 3.0, 3.0), listOf(-1.0, 0.0, 1.0, 2.0).map { Percentiles.weighted(samples, it) })
    }

    /** shared-forecast R5: a weight under 0, infinite or not a number is refused. */
    @Test
    fun refusesAWrongWeight() {
        for (weight in listOf(-0.1, Double.POSITIVE_INFINITY, Double.NaN)) assertFailsWith<IllegalArgumentException> { Sample(1.0, weight) }
    }
}
