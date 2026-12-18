package com.skohscripts.wip.holidays

import kotlinx.datetime.DatePeriod
import kotlinx.datetime.LocalDate
import kotlinx.datetime.isoDayNumber
import kotlinx.datetime.minus
import kotlinx.datetime.plus

/**
 * Working days and public holidays (docs/spec/holidays.md R5-R12). Pure: the caller passes the days, "today" included.
 * Moved from Kairos, whose functions that read its own data stay there.
 */
object Workdays {
    /** Monday = 0 … Sunday = 6 (Kairos's convention). */
    fun weekday(day: LocalDate): Int = day.dayOfWeek.isoDayNumber - 1

    /** Working day: Monday to Friday, and not in [holidays]. */
    fun isWorkday(day: LocalDate, holidays: Set<LocalDate> = emptySet()): Boolean =
        weekday(day) < 5 && day !in holidays

    /** [start] plus [days] working days; `days ≤ 0` gives [start]. */
    fun addBusinessDays(start: LocalDate, days: Int, holidays: Set<LocalDate> = emptySet()): LocalDate {
        if (days <= 0) return start
        var current = start
        var remaining = days
        while (remaining > 0) {
            current = current.plus(DatePeriod(days = 1))
            if (isWorkday(current, holidays)) remaining--
        }
        return current
    }

    /** The working day strictly before [start]. */
    fun previousBusinessDay(start: LocalDate, holidays: Set<LocalDate> = emptySet()): LocalDate {
        var current = start.minus(DatePeriod(days = 1))
        while (!isWorkday(current, holidays)) current = current.minus(DatePeriod(days = 1))
        return current
    }

    /** [day] if it is a working day, otherwise the working day before it (never a later day). */
    fun onOrBeforeBusinessDay(day: LocalDate, holidays: Set<LocalDate> = emptySet()): LocalDate =
        if (isWorkday(day, holidays)) day else previousBusinessDay(day, holidays)

    /** Working days in `]start, end]` (0 if `end ≤ start`). */
    fun businessDaysBetween(start: LocalDate, end: LocalDate, holidays: Set<LocalDate> = emptySet()): Int {
        if (end <= start) return 0
        var days = 0
        var current = start
        while (current < end) {
            current = current.plus(DatePeriod(days = 1))
            if (isWorkday(current, holidays)) days++
        }
        return days
    }

    /** Easter Sunday (Meeus/Butcher algorithm, Gregorian calendar). */
    fun easterSunday(year: Int): LocalDate {
        val a = year % 19
        val b = year / 100
        val c = year % 100
        val d = b / 4
        val e = b % 4
        val f = (b + 8) / 25
        val g = (b - f + 1) / 3
        val h = (19 * a + b - d - g + 15) % 30
        val i = c / 4
        val k = c % 4
        val l = (32 + 2 * e + 2 * i - h - k) % 7
        val m = (a + 11 * h + 22 * l) / 451
        val month = (h + l - 7 * m + 114) / 31
        val day = ((h + l - 7 * m + 114) % 31) + 1
        return LocalDate(year, month, day)
    }

    /**
     * Holidays to skip: the national holidays of [country] for [years] ([PublicHolidays]; null = no country), plus the
     * dates [extra] (ISO text "YYYY-MM-DD", separated by commas; an unreadable date is skipped).
     */
    fun buildHolidays(years: IntRange, country: String?, extra: String = ""): Set<LocalDate> {
        val out = mutableSetOf<LocalDate>()
        if (country != null) for (y in years) out += PublicHolidays.dates(country, y)
        extra.split(',').map { it.trim() }.filter { it.isNotEmpty() }.forEach { text ->
            runCatching { LocalDate.parse(text.take(10)) }.getOrNull()?.let { out += it }
        }
        return out
    }

    /** Sunday of the week of [day]. */
    fun endOfWeek(day: LocalDate): LocalDate = day.plus(DatePeriod(days = 6 - weekday(day)))

    /**
     * Holidays around [today]: those of [country] plus [extra] ([buildHolidays]), from the year of [today] − 1 to + 2;
     * empty when nothing is asked.
     */
    fun holidaysFor(today: LocalDate, country: String?, extra: String): Set<LocalDate> {
        if (country == null && extra.split(',').none { it.isNotBlank() }) return emptySet()
        return buildHolidays((today.year - 1)..(today.year + 2), country, extra)
    }
}
