package com.skohscripts.wip.forecast

import kotlin.random.Random

/** Random draws that depend only on what they are for, the same on every target (docs/spec/shared-forecast.md R2, R3). */
object ForecastRandom {

    /** The constant of SplitMix64, 0x9E3779B97F4A7C15 (R2). */
    const val GOLDEN: Long = -7046029254386353131L

    /** The mix that ends SplitMix64: neighbouring numbers give unrelated ones (R2). */
    fun mix(x: Long): Long {
        var z = x
        z = (z xor (z ushr 30)) * -4658895280553007687L // 0xBF58476D1CE4E5B9
        z = (z xor (z ushr 27)) * -7723592293110705685L // 0x94D049BB133111EB
        return z xor (z ushr 31)
    }

    /** The seed of [stream] (R3). */
    fun streamSeed(base: Long, domain: Long, key: Long, index: Long): Long = next(next(next(base xor domain) xor key) xor index)

    /**
     * The generator of one identity, whatever was drawn before (R3): [base] for the seed and the trial, **already mixed**;
     * [domain] for what is drawn; [key] for whom or what; [index] for a week or a day.
     */
    fun stream(base: Long, domain: Long, key: Long, index: Long = 0L): Random = Random(streamSeed(base, domain, key, index))

    private fun next(x: Long): Long = mix(x + GOLDEN)
}
