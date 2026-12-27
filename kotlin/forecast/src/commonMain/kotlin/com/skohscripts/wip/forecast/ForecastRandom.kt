package com.skohscripts.wip.forecast

/** What the seeds of the draws are made of, the same on every target (docs/spec/shared-forecast.md R2). */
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
}
