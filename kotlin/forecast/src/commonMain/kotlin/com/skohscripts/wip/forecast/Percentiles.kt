package com.skohscripts.wip.forecast

/** Percentiles that are one of the results given, never a number between two (docs/spec/shared-forecast.md R1, R5). */
object Percentiles {

    /** The nearest rank, from 1, of [percent] % of [n] sorted results: rounded up on whole numbers; 0 without a result (R1). */
    fun rank(n: Int, percent: Int): Int {
        if (n <= 0) return 0
        return ((percent.toLong() * n + 99) / 100).coerceIn(1L, n.toLong()).toInt()
    }

    /** A [value] that counts as much as its [weight] beside the others: 0 counts as none (R5). */
    class Sample(val value: Double, val weight: Double) {
        init {
            require(weight >= 0 && weight.isFinite()) { "a weight of $weight" }
        }
    }

    /**
     * The value at which the weights of [samples], added by ascending value, reach [share] (from 0 to 1) of their total;
     * `null` when nothing weighs (R5). Equal values are added in the order given, and that order can move the result.
     */
    fun weighted(samples: List<Sample>, share: Double): Double? {
        val sorted = samples.filter { it.weight > 0 }.sortedBy { it.value }
        val total = sorted.sumOf { it.weight }
        var reached = 0.0
        for (sample in sorted) {
            reached += sample.weight
            if (reached >= share * total) return sample.value
        }
        return sorted.lastOrNull()?.value
    }
}
