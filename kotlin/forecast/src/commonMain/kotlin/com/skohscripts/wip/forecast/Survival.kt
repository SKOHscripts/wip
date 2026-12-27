package com.skohscripts.wip.forecast

/** How long things last, those that have not ended yet included (docs/spec/shared-forecast.md R4). */
object Survival {

    /** Something observed for [days] days: it [ended] at that age, or was last seen still open. Its [weight] beside the others: 0 counts as none. */
    class Life(val days: Int, val ended: Boolean, val weight: Double = 1.0) {
        init {
            require(weight >= 0 && weight.isFinite()) { "a weight of $weight" }
        }
    }

    /** From the age of [days] days to the next step, the share of the lives still [open]. */
    data class Step(val days: Int, val open: Double)

    /** The Kaplan–Meier curve of [lives]: a step at each age where one ended, by ascending age; the share is 1 before the first (R4). */
    fun curve(lives: List<Life>): List<Step> {
        // From the oldest age down, so that the weight at risk is a sum: taken out of a total, fractions would not end at 0.
        val byAge = lives.sortedWith(compareByDescending<Life> { it.days }.thenBy { it.weight }).groupBy { it.days }
        val kept = ArrayList<Step>()
        var atRisk = 0.0
        for ((days, same) in byAge) {
            var ended = 0.0
            for (life in same) {
                atRisk += life.weight
                if (life.ended) ended += life.weight
            }
            if (ended > 0) kept += Step(days, 1.0 - ended / atRisk)
        }
        var open = 1.0
        return kept.asReversed().map { step ->
            open *= step.open
            Step(step.days, open)
        }
    }
}
