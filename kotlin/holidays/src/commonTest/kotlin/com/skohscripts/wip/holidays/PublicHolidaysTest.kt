package com.skohscripts.wip.holidays

import kotlinx.datetime.DatePeriod
import kotlinx.datetime.LocalDate
import kotlinx.datetime.plus
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFalse
import kotlin.test.assertTrue

/**
 * Holidays per country (docs/spec/holidays.md), against python-holidays and the former French rule. Ported from
 * Kairos's PublicHolidaysTest with the same expectations; [onlyTheTableCodesAreSupported] is new.
 */
class PublicHolidaysTest {
    private fun days(year: Int, vararg mmdd: String) = mmdd.mapTo(HashSet()) { LocalDate(year, it.take(2).toInt(), it.drop(2).toInt()) }

    /** holidays R1: the 13 countries of Kairos's six languages, and the source's version. */
    @Test
    fun theThirteenCountriesOfTheSixLanguages() {
        assertEquals(listOf("AT", "BE", "CA", "CH", "DE", "ES", "FR", "GB", "IE", "IT", "LU", "RU", "US"), PublicHolidays.COUNTRIES)
        assertTrue(PublicHolidays.SOURCE.startsWith("python-holidays "))
    }

    /** holidays R1: a code is supported only as the table writes it. */
    @Test
    fun onlyTheTableCodesAreSupported() {
        assertTrue(PublicHolidays.COUNTRIES.all { PublicHolidays.isSupported(it) })
        assertFalse(PublicHolidays.isSupported("fr"))
        assertFalse(PublicHolidays.isSupported("XX"))
        assertFalse(PublicHolidays.isSupported(""))
        assertFalse(PublicHolidays.isSupported(null))
    }

    /** holidays R2: every country gives the 2026 dates of python-holidays (read in 0.109, the same in 0.111). */
    @Test
    fun everyCountryMatchesTheSource2026() {
        val expected = mapOf(
            "AT" to days(2026, "0101", "0106", "0406", "0501", "0514", "0525", "0604", "0815", "1026", "1101", "1208", "1225", "1226"),
            "BE" to days(2026, "0101", "0405", "0406", "0501", "0514", "0524", "0525", "0721", "0815", "1101", "1111", "1225"),
            "CA" to days(2026, "0101", "0403", "0701", "0907", "1225"),
            "CH" to days(2026, "0101", "0514", "0801", "1225"),
            "DE" to days(2026, "0101", "0403", "0406", "0501", "0514", "0525", "1003", "1225", "1226"),
            "ES" to days(2026, "0101", "0106", "0403", "0501", "0815", "1012", "1208", "1225"),
            "FR" to days(2026, "0101", "0406", "0501", "0508", "0514", "0525", "0714", "0815", "1101", "1111", "1225"),
            // Boxing Day (Saturday) moved to Monday the 28th.
            "GB" to days(2026, "0101", "0403", "0504", "0525", "1225", "1226", "1228"),
            "IE" to days(2026, "0101", "0202", "0317", "0406", "0504", "0601", "0803", "1026", "1225", "1226"),
            "IT" to days(2026, "0101", "0106", "0405", "0406", "0425", "0501", "0602", "0815", "1004", "1101", "1208", "1225", "1226"),
            "LU" to days(2026, "0101", "0406", "0501", "0509", "0514", "0525", "0623", "0815", "1101", "1225", "1226"),
            // Decreed bridge days: 9 January and 31 December, moved from 3 and 4 January.
            "RU" to days(2026, "0101", "0102", "0103", "0104", "0105", "0106", "0107", "0108", "0109", "0223", "0308", "0309", "0501", "0509", "0511", "0612", "1104", "1231"),
            // Independence Day (Saturday) observed on Friday 3 July.
            "US" to days(2026, "0101", "0119", "0216", "0525", "0619", "0703", "0704", "0907", "1012", "1111", "1126", "1225"),
        )
        for (code in PublicHolidays.COUNTRIES) assertEquals(expected.getValue(code), PublicHolidays.dates(code, 2026), code)
    }

    /**
     * holidays R2: Kairos's former French rule (8 fixed days, Easter Monday, Ascension, Whit Monday), kept as an oracle.
     * The one difference: Whit Monday from 2005 to 2007, the worked "solidarity day", which python-holidays does not
     * count.
     */
    @Test
    fun franceMatchesTheFormerRule() {
        for (year in PublicHolidays.FIRST_YEAR..PublicHolidays.LAST_YEAR) {
            val easter = Workdays.easterSunday(year)
            val whitMonday = if (year in 2005..2007) emptyList() else listOf(50)
            val former = days(year, "0101", "0501", "0508", "0714", "0815", "1101", "1111", "1225") +
                (listOf(1, 39) + whitMonday).map { easter.plus(DatePeriod(days = it)) }
            assertEquals(former, PublicHolidays.dates("FR", year), "$year")
        }
    }

    /** holidays R3: no holiday outside the table or for an unknown code. */
    @Test
    fun outsideTheTableOrUnknownCountryGivesNothing() {
        assertEquals(emptySet(), PublicHolidays.dates("FR", PublicHolidays.FIRST_YEAR - 1))
        assertEquals(emptySet(), PublicHolidays.dates("FR", PublicHolidays.LAST_YEAR + 1))
        assertEquals(emptySet(), PublicHolidays.dates("XX", 2026))
    }

    /** holidays R4: the default country is a supported system region, `UK` read as `GB`, else none. */
    @Test
    fun theDefaultFollowsASupportedRegion() {
        assertEquals("DE", PublicHolidays.defaultFor("de"))
        assertEquals("GB", PublicHolidays.defaultFor("UK"))
        assertEquals("BE", PublicHolidays.defaultFor(" BE "))
        assertEquals("", PublicHolidays.defaultFor("JP"))
        assertEquals("", PublicHolidays.defaultFor(""))
        assertEquals("", PublicHolidays.defaultFor(null))
    }

    /** holidays R11: the holidays around a day read the country and the extra dates; nothing asked, nothing given. */
    @Test
    fun workdaysReadTheCountryAndTheExtraDates() {
        val holidays = Workdays.holidaysFor(LocalDate(2026, 5, 1), "DE", "2026-12-24")
        assertTrue(LocalDate(2026, 10, 3) in holidays && LocalDate(2026, 12, 24) in holidays)
        assertTrue(LocalDate(2026, 7, 14) !in holidays)
        assertEquals(emptySet(), Workdays.holidaysFor(LocalDate(2026, 5, 1), null, ""))
    }
}
