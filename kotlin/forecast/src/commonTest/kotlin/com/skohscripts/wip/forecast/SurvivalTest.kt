package com.skohscripts.wip.forecast

import com.skohscripts.wip.forecast.Survival.Life
import com.skohscripts.wip.forecast.Survival.Step
import kotlin.random.Random
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertTrue

class SurvivalTest {

    private fun ended(count: Int, days: Int) = List(count) { Life(days, ended = true) }
    private fun open(count: Int, days: Int) = List(count) { Life(days, ended = false) }

    /** The share still open after [days] days, read as Kairos reads it: the last step up to that age, 1 before the first. */
    private fun List<Step>.openAfter(days: Int) = lastOrNull { it.days <= days }?.open ?: 1.0

    /** Kairos's private `survival` (forecast/Survival.kt at c7d4dc26), kept as it was: the oracle of the curve without weights. */
    private fun kairosSurvival(lives: List<Life>, days: Int): Double {
        var s = 1.0
        var atRisk = lives.size
        for ((age, group) in lives.groupBy { it.days }.toList().sortedBy { it.first }) {
            if (age > days) break
            val done = group.count { it.ended }
            if (done > 0 && atRisk > 0) s *= 1.0 - done.toDouble() / atRisk
            atRisk -= group.size
        }
        return s
    }

    /** shared-forecast R4: the figures of Kairos's SurvivalTest, how many in ten end within 90 days of an age, and the shares under them. */
    @Test
    fun givesTheSharesOfKairos() {
        fun endedInTen(lives: List<Life>, age: Int): Int {
            val curve = Survival.curve(lives)
            return ((1.0 - curve.openAfter(age + 90) / curve.openAfter(age)) * 10.0).toInt()
        }
        assertEquals(0, endedInTen(ended(20, 5) + open(20, 200) + open(1, 30), 30))
        assertEquals(0, endedInTen(ended(30, 5) + open(15, 200) + open(1, 30), 30))
        assertEquals(10, endedInTen(ended(30, 100) + open(15, 40) + open(1, 30), 30))
        val spread = ended(10, 10) + ended(10, 60) + ended(10, 100) + open(10, 300) + open(1, 20)
        assertEquals(6, endedInTen(spread, 20))
        // 31/41, 62/123 and 31/123: a third of those still open after 20 days are open 90 days later.
        assertEquals(listOf(Step(10, 0.7560975609756098), Step(60, 0.5040650406504066), Step(100, 0.2520325203252033)), Survival.curve(spread))
    }

    /** shared-forecast R4: the ages of Kairos's LingerDaysTest, at which one life in five is still open: 0.2 less two bits, twice. */
    @Test
    fun fallsToOneFifthAtTheAgesOfKairos() {
        fun fallsAt(lives: List<Life>) = Survival.curve(lives).firstOrNull { it.open <= 0.2 }
        val forty = List(40) { Life(it, ended = true) }
        assertEquals(Step(31, 0.19999999999999996), fallsAt(forty))
        assertEquals(Step(39, 0.19999999999999996), fallsAt(forty + open(10, 100)))
        assertEquals(Step(30, 0.0), fallsAt(ended(40, 30)))
        assertEquals(null, fallsAt(ended(20, 1) + open(20, 50)))
    }

    /** shared-forecast R4: without weights, the bits of Kairos's own function, at every age of 500 drawn sets of lives. */
    @Test
    fun givesTheBitsOfKairosWithoutWeights() {
        val random = Random(81)
        repeat(500) {
            val lives = List(random.nextInt(1, 80)) { Life(random.nextInt(60), ended = random.nextInt(3) > 0) }
            val curve = Survival.curve(lives)
            for (age in 0..60) assertEquals(kairosSurvival(lives, age), curve.openAfter(age))
        }
    }

    /** shared-forecast R4: a life last seen open at the age where another ends had reached that age; a day younger, it had not. */
    @Test
    fun countsAnOpenLifeUpToItsAge() {
        assertEquals(listOf(Step(5, 0.6666666666666667), Step(10, 0.0)), Survival.curve(ended(1, 5) + open(1, 5) + ended(1, 10)))
        assertEquals(listOf(Step(5, 0.5), Step(10, 0.0)), Survival.curve(ended(1, 5) + open(1, 4) + ended(1, 10)))
    }

    /** shared-forecast R4: 2 counts as two lives, 0.5 as half of one and 0 as none. */
    @Test
    fun weighsTheLives() {
        // 7/10, 14/25 and 14/75, computed apart with exact fractions.
        val stays = listOf(
            Life(2, true), Life(2, true, 0.5), Life(3, false), Life(5, true, 0.5), Life(5, false, 0.5), Life(8, true), Life(13, false, 0.5),
        )
        assertEquals(listOf(Step(2, 0.7), Step(5, 0.5599999999999999), Step(8, 0.18666666666666668)), Survival.curve(stays))
        assertEquals(Survival.curve(stays), Survival.curve(stays + Life(1, true, 0.0) + Life(40, false, 0.0)))
        assertEquals(
            Survival.curve(ended(2, 4) + open(3, 9) + ended(1, 12)),
            Survival.curve(listOf(Life(4, true, 2.0), Life(9, false, 3.0), Life(12, true, 0.5), Life(12, true, 0.5))),
        )
    }

    /** shared-forecast R4: whatever the weights, the share never rises, never leaves 0 to 1, and is exactly 0 once every life ended. */
    @Test
    fun endsAtZeroWhenEveryLifeEnded() {
        val random = Random(81)
        repeat(500) {
            val shares = Survival.curve(List(random.nextInt(1, 30)) { Life(random.nextInt(12), true, random.nextDouble()) }).map { it.open }
            assertEquals(0.0, shares.last())
            assertEquals(shares.sortedDescending(), shares)
            assertTrue(shares.all { it in 0.0..1.0 }, "$shares")
        }
    }

    /** shared-forecast R4: the same lives in another order give the same bits. */
    @Test
    fun readsTheLivesInAnyOrder() {
        val random = Random(81)
        repeat(200) {
            val lives = List(40) { Life(random.nextInt(8), random.nextBoolean(), random.nextDouble()) }
            assertEquals(Survival.curve(lives), Survival.curve(lives.shuffled(random)))
        }
    }

    /** shared-forecast R4: no life, or none that ended, gives no step. */
    @Test
    fun givesNoStepWhenNothingEnded() {
        assertEquals(emptyList(), Survival.curve(emptyList()))
        assertEquals(emptyList(), Survival.curve(open(3, 10) + Life(20, true, 0.0)))
    }

    /** shared-forecast R4: a weight under 0, infinite or not a number is refused. */
    @Test
    fun refusesAWrongWeight() {
        for (weight in listOf(-0.1, Double.POSITIVE_INFINITY, Double.NaN)) assertFailsWith<IllegalArgumentException> { Life(1, true, weight) }
    }
}
