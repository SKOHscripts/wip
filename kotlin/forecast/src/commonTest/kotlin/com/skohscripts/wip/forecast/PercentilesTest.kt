package com.skohscripts.wip.forecast

import kotlin.test.Test
import kotlin.test.assertEquals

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
}
