package com.skohscripts.wip.holidays

import kotlinx.datetime.LocalDate
import kotlin.test.Test
import kotlin.test.assertEquals

/**
 * HERMES's conformance cases for working days, replayed on this module (docs/spec/holidays.md, Interfaces). Each case
 * is copied by hand from `conformance/fixtures/forecast/<function>.json` of SKOHscripts/hermes, branch `parity-oracle` at
 * 1279938 (exported from HERMES's reference `app/workdays.py`), and keeps its id. Adaptations, none of them a change of
 * semantics: `holidays: null` is the empty set; `years` is a range; `france` is the country "FR" or none; the `extra`
 * list is joined with commas, the form of HERMES's configuration (FCS-34).
 */
class HermesFixturesTest {
    private fun check(id: String, expected: Any?, actual: Any?) = assertEquals(expected, actual, id)

    /** holidays R5: `isWorkingDay.json`, every case. */
    @Test
    fun isWorkingDayFixture() {
        check("weekday", true, Workdays.isWorkday(LocalDate.parse("2026-03-18"), emptySet<LocalDate>()))
        check("saturday", false, Workdays.isWorkday(LocalDate.parse("2026-03-21"), emptySet<LocalDate>()))
        check("sunday", false, Workdays.isWorkday(LocalDate.parse("2026-03-22"), emptySet<LocalDate>()))
        check("holiday", false, Workdays.isWorkday(LocalDate.parse("2026-04-06"), setOf(LocalDate.parse("2026-04-06"))))
        check("other-holiday", true, Workdays.isWorkday(LocalDate.parse("2026-04-07"), setOf(LocalDate.parse("2026-04-06"))))
    }

    /** holidays R6: `addWorkingDays.json`, every case. */
    @Test
    fun addWorkingDaysFixture() {
        check("zero", LocalDate.parse("2026-03-21"), Workdays.addBusinessDays(LocalDate.parse("2026-03-21"), 0, emptySet<LocalDate>()))
        check("negative", LocalDate.parse("2026-03-18"), Workdays.addBusinessDays(LocalDate.parse("2026-03-18"), -3, emptySet<LocalDate>()))
        check("friday-plus-one", LocalDate.parse("2026-03-23"), Workdays.addBusinessDays(LocalDate.parse("2026-03-20"), 1, emptySet<LocalDate>()))
        check("one-week", LocalDate.parse("2026-03-25"), Workdays.addBusinessDays(LocalDate.parse("2026-03-18"), 5, emptySet<LocalDate>()))
        check("from-saturday", LocalDate.parse("2026-03-23"), Workdays.addBusinessDays(LocalDate.parse("2026-03-21"), 1, emptySet<LocalDate>()))
        check("skips-holiday", LocalDate.parse("2026-04-07"), Workdays.addBusinessDays(LocalDate.parse("2026-04-03"), 1, setOf(LocalDate.parse("2026-04-06"))))
        check("year-boundary", LocalDate.parse("2026-12-30"), Workdays.addBusinessDays(LocalDate.parse("2026-12-24"), 3, setOf(LocalDate.parse("2026-12-25"), LocalDate.parse("2027-01-01"))))
        check("long", LocalDate.parse("2026-06-15"), Workdays.addBusinessDays(LocalDate.parse("2026-03-18"), 60, setOf(LocalDate.parse("2026-04-06"), LocalDate.parse("2026-05-01"), LocalDate.parse("2026-05-08"))))
    }

    /** holidays R8: `workingDaysBetween.json`, every case. */
    @Test
    fun workingDaysBetweenFixture() {
        check("end-before-start", 0, Workdays.businessDaysBetween(LocalDate.parse("2026-03-18"), LocalDate.parse("2026-03-10"), emptySet<LocalDate>()))
        check("same-day", 0, Workdays.businessDaysBetween(LocalDate.parse("2026-03-18"), LocalDate.parse("2026-03-18"), emptySet<LocalDate>()))
        check("start-excluded-end-included", 4, Workdays.businessDaysBetween(LocalDate.parse("2026-03-16"), LocalDate.parse("2026-03-20"), emptySet<LocalDate>()))
        check("over-weekend", 1, Workdays.businessDaysBetween(LocalDate.parse("2026-03-20"), LocalDate.parse("2026-03-23"), emptySet<LocalDate>()))
        check("end-on-sunday", 4, Workdays.businessDaysBetween(LocalDate.parse("2026-03-16"), LocalDate.parse("2026-03-22"), emptySet<LocalDate>()))
        check("over-holiday", 6, Workdays.businessDaysBetween(LocalDate.parse("2026-04-01"), LocalDate.parse("2026-04-10"), setOf(LocalDate.parse("2026-04-06"))))
    }

    /** holidays R9: `easterSunday.json`, every case. */
    @Test
    fun easterSundayFixture() {
        check("year-2024", LocalDate.parse("2024-03-31"), Workdays.easterSunday(2024))
        check("year-2025", LocalDate.parse("2025-04-20"), Workdays.easterSunday(2025))
        check("year-2026", LocalDate.parse("2026-04-05"), Workdays.easterSunday(2026))
        check("year-2038", LocalDate.parse("2038-04-25"), Workdays.easterSunday(2038))
        check("year-2285", LocalDate.parse("2285-03-22"), Workdays.easterSunday(2285))
    }

    /** holidays R10: `holidayCalendar.json`, every case (an unordered set in the fixture). */
    @Test
    fun holidayCalendarFixture() {
        check(
            "off",
            emptySet<LocalDate>(),
            Workdays.buildHolidays(2026..2026, null, ""),
        )
        check(
            "france-one-year",
            setOf(LocalDate.parse("2026-01-01"), LocalDate.parse("2026-04-06"), LocalDate.parse("2026-05-01"), LocalDate.parse("2026-05-08"), LocalDate.parse("2026-05-14"), LocalDate.parse("2026-05-25"), LocalDate.parse("2026-07-14"), LocalDate.parse("2026-08-15"), LocalDate.parse("2026-11-01"), LocalDate.parse("2026-11-11"), LocalDate.parse("2026-12-25")),
            Workdays.buildHolidays(2026..2026, "FR", ""),
        )
        check(
            "france-two-years",
            setOf(LocalDate.parse("2027-01-01"), LocalDate.parse("2027-03-29"), LocalDate.parse("2027-05-01"), LocalDate.parse("2027-05-06"), LocalDate.parse("2027-05-08"), LocalDate.parse("2027-05-17"), LocalDate.parse("2027-07-14"), LocalDate.parse("2027-08-15"), LocalDate.parse("2027-11-01"), LocalDate.parse("2027-11-11"), LocalDate.parse("2027-12-25"), LocalDate.parse("2028-01-01"), LocalDate.parse("2028-04-17"), LocalDate.parse("2028-05-01"), LocalDate.parse("2028-05-08"), LocalDate.parse("2028-05-25"), LocalDate.parse("2028-06-05"), LocalDate.parse("2028-07-14"), LocalDate.parse("2028-08-15"), LocalDate.parse("2028-11-01"), LocalDate.parse("2028-11-11"), LocalDate.parse("2028-12-25")),
            Workdays.buildHolidays(2027..2028, "FR", ""),
        )
        check(
            "extra-only",
            setOf(LocalDate.parse("2026-07-15"), LocalDate.parse("2026-08-14"), LocalDate.parse("2031-01-02")),
            Workdays.buildHolidays(2026..2026, null, "2026-08-14, 2031-01-02 ,,not a date,2026-13-01,2026-07-15T10:00:00"),
        )
        check(
            "france-and-extra",
            setOf(LocalDate.parse("2026-01-01"), LocalDate.parse("2026-04-06"), LocalDate.parse("2026-05-01"), LocalDate.parse("2026-05-08"), LocalDate.parse("2026-05-14"), LocalDate.parse("2026-05-15"), LocalDate.parse("2026-05-25"), LocalDate.parse("2026-07-14"), LocalDate.parse("2026-08-15"), LocalDate.parse("2026-11-01"), LocalDate.parse("2026-11-11"), LocalDate.parse("2026-12-25")),
            Workdays.buildHolidays(2026..2026, "FR", "2026-05-15,2026-05-01"),
        )
    }
}
