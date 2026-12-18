package com.skohscripts.wip.holidays

import kotlinx.datetime.LocalDate
import kotlin.test.Test
import kotlin.test.assertEquals

/**
 * Working-day arithmetic (docs/spec/holidays.md). The golden tests replay, with the same expectations, the part of
 * Kairos's `DifferentialTest.calendar_matches_golden` that tests the moved functions ([KairosCalendarGolden]).
 */
class WorkdaysTest {
    private val golden = Workdays.buildHolidays(2025..2028, country = "FR", extra = "2026-08-14")

    private fun lines(text: String) = text.lineSequence().map { it.trim() }.filter { it.isNotEmpty() }

    /** holidays R10: France 2025-2028 plus one extra date gives Kairos's golden holiday set. */
    @Test
    fun holidaysMatchKairosGolden() {
        assertEquals(lines(KairosCalendarGolden.HOLIDAYS).map { LocalDate.parse(it) }.toList(), golden.sorted())
    }

    /** holidays R9: Easter Sunday of 1950 to 2100 is Kairos's golden one. */
    @Test
    fun easterMatchesKairosGolden() {
        val easter = lines(KairosCalendarGolden.EASTER).map { LocalDate.parse(it) }.toList()
        assertEquals(151, easter.size)
        for (date in easter) assertEquals(date, Workdays.easterSunday(date.year), "${date.year}")
    }

    /** holidays R6, R7, R8: Kairos's 300 golden cases of add, on or before, and between, with the golden holidays. */
    @Test
    fun businessDaysMatchKairosGolden() {
        val cases = lines(KairosCalendarGolden.BUSINESS).map { it.split(' ') }.toList()
        assertEquals(300, cases.size)
        for (c in cases) {
            val start = LocalDate.parse(c[0])
            assertEquals(LocalDate.parse(c[3]), Workdays.addBusinessDays(start, c[1].toInt(), golden), "add $c")
            assertEquals(LocalDate.parse(c[4]), Workdays.onOrBeforeBusinessDay(start, golden), "on or before $c")
            assertEquals(c[5].toInt(), Workdays.businessDaysBetween(start, LocalDate.parse(c[2]), golden), "between $c")
        }
    }

    /** holidays R5, R12: Monday is 0 and Sunday 6; the end of a week is its Sunday, a Sunday its own. */
    @Test
    fun weekdayAndEndOfWeek() {
        assertEquals((0..6).toList(), (16..22).map { Workdays.weekday(LocalDate(2026, 3, it)) })
        assertEquals(LocalDate(2026, 3, 22), Workdays.endOfWeek(LocalDate(2026, 3, 16)))
        assertEquals(LocalDate(2026, 3, 22), Workdays.endOfWeek(LocalDate(2026, 3, 22)))
        assertEquals(LocalDate(2027, 1, 3), Workdays.endOfWeek(LocalDate(2026, 12, 31)))
    }

    /** holidays R7: the working day before a day is strictly before it, over weekends and holidays. */
    @Test
    fun previousBusinessDayIsStrictlyBefore() {
        assertEquals(LocalDate(2026, 3, 13), Workdays.previousBusinessDay(LocalDate(2026, 3, 16)))
        assertEquals(LocalDate(2026, 3, 17), Workdays.previousBusinessDay(LocalDate(2026, 3, 18)))
        // Easter Monday 2026 is a holiday: from Tuesday 7 April, back to Thursday 2 April past Good Friday.
        val holidays = setOf(LocalDate(2026, 4, 3), LocalDate(2026, 4, 6))
        assertEquals(LocalDate(2026, 4, 2), Workdays.previousBusinessDay(LocalDate(2026, 4, 7), holidays))
        assertEquals(LocalDate(2026, 4, 2), Workdays.onOrBeforeBusinessDay(LocalDate(2026, 4, 6), holidays))
    }

    /** holidays R11: the window runs from the year before today's to two years after; extra dates of any year stay. */
    @Test
    fun holidaysForCoversThePreviousYearToTwoYearsAfter() {
        val holidays = Workdays.holidaysFor(LocalDate(2026, 6, 1), "FR", "2031-01-02")
        assertEquals(setOf(2025, 2026, 2027, 2028, 2031), holidays.map { it.year }.toSet())
        assertEquals(Workdays.buildHolidays(2025..2028, "FR", "2031-01-02"), holidays)
        assertEquals(setOf(LocalDate(2026, 8, 14)), Workdays.holidaysFor(LocalDate(2026, 6, 1), null, " , 2026-08-14"))
    }
}
