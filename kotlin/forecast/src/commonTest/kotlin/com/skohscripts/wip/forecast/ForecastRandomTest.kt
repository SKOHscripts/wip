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

    /** shared-forecast R3: the seed of the draw 0 of the seed 42, for an error on the key of "uid-1", as Kairos derives it. */
    @Test
    fun derivesTheSeedsOfKairos() {
        assertEquals(7081222375932805331L, ForecastRandom.streamSeed(6332618229526065668L, 1L, -8472660522307775933L, 0L))
    }

    /** shared-forecast R3: the draws of that generator, the same on every target. */
    @Test
    fun drawsTheSameSequenceOnEveryTarget() {
        val random = ForecastRandom.stream(6332618229526065668L, 1L, -8472660522307775933L)
        assertEquals(0.7166763093610753, random.nextDouble())
        assertEquals(0.6124772592049574, random.nextDouble())
        assertEquals(5, random.nextInt(10))
    }

    /**
     * shared-forecast R3: the same four numbers give the same generator, whatever was asked for or drawn before, and
     * another base, domain, key or index gives another seed. A base that is not mixed can take the place of a domain.
     */
    @Test
    fun dependsOnTheIdentityAlone() {
        val first = ForecastRandom.stream(7L, 1L, 11L).nextDouble()
        repeat(3) { ForecastRandom.stream(7L, 1L, 12L).nextDouble() }
        assertEquals(first, ForecastRandom.stream(7L, 1L, 11L, 0L).nextDouble())

        val seeds = listOf(
            ForecastRandom.streamSeed(7L, 1L, 11L, 0L),
            ForecastRandom.streamSeed(8L, 1L, 11L, 0L),
            ForecastRandom.streamSeed(7L, 2L, 11L, 0L),
            ForecastRandom.streamSeed(7L, 1L, 12L, 0L),
            ForecastRandom.streamSeed(7L, 1L, 11L, 1L),
        )
        assertEquals(seeds.size, seeds.toSet().size)

        assertEquals(ForecastRandom.streamSeed(1L, 2L, 11L, 0L), ForecastRandom.streamSeed(2L, 1L, 11L, 0L))
    }
}
