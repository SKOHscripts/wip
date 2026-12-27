package com.skohscripts.wip.forecast

import kotlin.test.Test
import kotlin.test.assertEquals

/** The values are those of Kairos's ForecastRandomTest at c7d4dc26, computed there outside Kotlin. */
class ForecastRandomTest {

    /** shared-forecast R2: the first three numbers of the SplitMix64 sequence of the seed 0, from the constant and the mix. */
    @Test
    fun mixesLikeTheReferenceSequence() {
        assertEquals(0x9E3779B97F4A7C15uL.toLong(), ForecastRandom.GOLDEN)
        assertEquals(0xE220A8397B1DCDAFuL.toLong(), ForecastRandom.mix(ForecastRandom.GOLDEN))
        assertEquals(0x6E789E6AA1B965F4uL.toLong(), ForecastRandom.mix(ForecastRandom.GOLDEN * 2))
        assertEquals(0x06C45D188009454FuL.toLong(), ForecastRandom.mix(ForecastRandom.GOLDEN * 3))
        assertEquals(0L, ForecastRandom.mix(0L))
    }
}
