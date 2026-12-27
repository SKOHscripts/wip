package com.skohscripts.wip.forecast

/** Percentiles that are one of the results given, never a number between two (docs/spec/shared-forecast.md R1). */
object Percentiles {

    /** The nearest rank, from 1, of [percent] % of [n] sorted results: rounded up on whole numbers; 0 without a result (R1). */
    fun rank(n: Int, percent: Int): Int {
        if (n <= 0) return 0
        return ((percent.toLong() * n + 99) / 100).coerceIn(1L, n.toLong()).toInt()
    }
}
