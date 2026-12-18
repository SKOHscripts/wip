package com.skohscripts.wip.holidays

import kotlinx.datetime.LocalDate

/**
 * National public holidays of the countries of the suite (docs/spec/holidays.md R1-R4), read in [HolidayTable],
 * generated from python-holidays by `tools/make_holidays.py`. Pure, no network. Moved from Kairos.
 */
object PublicHolidays {
    /** Supported ISO 3166-1 alpha-2 codes (the countries of Kairos's six interface languages). */
    val COUNTRIES: List<String> = HolidayTable.DATA.keys.sorted()

    /** The python-holidays version the table comes from. */
    const val SOURCE: String = HolidayTable.SOURCE

    const val FIRST_YEAR: Int = HolidayTable.FIRST_YEAR
    const val LAST_YEAR: Int = HolidayTable.LAST_YEAR

    /** Each country parsed once, at its first request (`lazy`: thread-safe on the JVM). */
    private val parsed: Map<String, Lazy<Map<Int, Set<LocalDate>>>> = HolidayTable.DATA.mapValues { (_, text) -> lazy { parse(text) } }

    fun isSupported(code: String?): Boolean = code != null && code in HolidayTable.DATA

    /** The holidays of [country] in [year]; empty outside the table or for an unknown code. */
    fun dates(country: String, year: Int): Set<LocalDate> {
        if (year < FIRST_YEAR || year > LAST_YEAR) return emptySet()
        return table(country)?.get(year).orEmpty()
    }

    /**
     * Default country of a new installation: the system region ([region], "DE", "be") when it is supported, `""` (none)
     * otherwise. `UK` is read as `GB`.
     */
    fun defaultFor(region: String?): String {
        val code = region?.trim()?.uppercase()?.let { if (it == "UK") "GB" else it }
        return if (isSupported(code)) code!! else ""
    }

    private fun table(country: String): Map<Int, Set<LocalDate>>? = parsed[country]?.value

    private fun parse(text: String): Map<Int, Set<LocalDate>> =
        text.lineSequence().map { it.trim() }.filter { it.isNotEmpty() }.associate { line ->
            val parts = line.split(' ')
            val year = parts[0].toInt()
            year to parts.drop(1).mapTo(HashSet()) { LocalDate(year, it.substring(0, 2).toInt(), it.substring(2, 4).toInt()) }
        }
}
