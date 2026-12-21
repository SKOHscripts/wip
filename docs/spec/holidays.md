# Public holidays and working days

_Role: give HERMES and Kairos the national public holidays of 13 countries and the working-day arithmetic built on
them, from one shared Kotlin Multiplatform module and one generated table. Files covered:
`kotlin/holidays/build.gradle.kts`,
`kotlin/holidays/src/commonMain/kotlin/com/skohscripts/wip/holidays/PublicHolidays.kt`,
`kotlin/holidays/src/commonMain/kotlin/com/skohscripts/wip/holidays/HolidayTable.kt` (generated),
`kotlin/holidays/src/commonMain/kotlin/com/skohscripts/wip/holidays/Workdays.kt`, `tools/make_holidays.py`. Tests:
`kotlin/holidays/src/commonTest/kotlin/com/skohscripts/wip/holidays/PublicHolidaysTest.kt`,
`kotlin/holidays/src/commonTest/kotlin/com/skohscripts/wip/holidays/WorkdaysTest.kt`,
`kotlin/holidays/src/commonTest/kotlin/com/skohscripts/wip/holidays/KairosCalendarGolden.kt` (its data),
`kotlin/holidays/src/commonTest/kotlin/com/skohscripts/wip/holidays/HermesFixturesTest.kt`,
`tools/test_make_holidays.py`._

Status: implemented on 2026-12-18. Ticket: [#24](https://github.com/SKOHscripts/wip/issues/24).

## 1. Business need

### Problem and goal

Kairos knows the national public holidays of 13 countries, from a table generated from python-holidays and refreshed at
each of its releases, and skips them, with weekends, in its working-day arithmetic (Kairos `docs/spec/jours-feries.md`,
SKOHscripts/Kairos#264). HERMES needs the same working days for its forecasts and work queues (HERMES inventory
FCS-04, FCS-33, FCS-34): weekends, the public holidays of one country that can be switched off, extra team holidays,
and the arithmetic on them. Kept in each tool, the two copies would drift: a date fixed in one would stay wrong in the
other. Goal: the country rules, the generated table, its generator and the working-day arithmetic live once, in wip;
each tool keeps its settings, its screens and its own sources of extra holidays, and gets the same results as Kairos
does today.

### Users and roles

- **HERMES and Kairos**: depend on the module through the shared Kotlin build (`shared-kotlin.md` R3) and call it from
  their own code. They pass the dates; the module never reads a clock, a setting or a file.
- **Owner**: regenerates the table in wip when python-holidays changes, and releases wip.
- **Contributors of wip**: change the module and its generator, under this spec.

### Requirements

- **R1.** The module lists the countries it knows: the 13 ISO 3166-1 alpha-2 codes `AT`, `BE`, `CA`, `CH`, `DE`, `ES`,
  `FR`, `GB`, `IE`, `IT`, `LU`, `RU`, `US`, sorted, and names the python-holidays version the table comes from
  (`"python-holidays <version>"`). A code is supported when it is one of them, written exactly so (upper case).
- **R2.** When a tool asks for the public holidays of a supported country in a year from 2000 to 2050, the module gives
  that country's national holidays of that year as python-holidays computes them without a subdivision: substitute
  days included ("observed" days in the United States, the United Kingdom, Canada; bridge days already decreed in
  Russia), holidays that fall on a weekend kept.
- **R3.** When the year is before 2000 or after 2050, or the code is not supported, the module gives no holiday, never
  an error.
- **R4.** When a tool asks for the default country of a system region (`"DE"`, `"be"`, `" BE "`), the module gives
  that region in upper case, without spaces, when it is supported, with `UK` read as `GB`; otherwise, and for no
  region, `""` (none).
- **R5.** When a tool asks whether a day is a working day, given a set of holidays (empty by default), the module
  answers yes from Monday to Friday when the day is not in the set, and no on Saturday, Sunday and the days of the
  set. It also gives a day's weekday number, Monday = 0 to Sunday = 6.
- **R6.** When a tool adds N working days to a day, the module counts from the day after it, whatever that day is, and
  gives the N-th working day; for N ≤ 0 it gives the day itself.
- **R7.** When a tool asks for the working day before a day, the module gives the last working day strictly before
  it; when it asks for the working day "on or before" a day, it gives the day itself if it is a working day, otherwise
  the working day before it, never a later day.
- **R8.** When a tool counts the working days between two days, the module counts those after the start up to and
  including the end, `]start, end]`; 0 when the end is on or before the start.
- **R9.** When a tool asks for Easter Sunday of a year, the module gives it in the Gregorian calendar (Meeus/Butcher
  algorithm), for any year from 1583.
- **R10.** When a tool builds a holiday set for a range of years, a country code (or none) and extra dates, the module
  gives the country's holidays of each year of the range (R2, R3) plus every extra date. Extra dates are ISO dates
  `YYYY-MM-DD` separated by commas; each is trimmed, only its first 10 characters are read (`2026-07-15T10:00:00` is
  `2026-07-15`), an unreadable or empty one is skipped without error, and an extra date of any year is kept, inside the
  range or not.
- **R11.** When a tool asks for the holidays around a day, the module builds the set of R10 for the year before that
  day's year up to two years after it (2025 to 2028 for a day of 2026); with no country and no extra date it gives the
  empty set.
- **R12.** When a tool asks for the end of a day's week, the module gives the Sunday of that week, the day itself on a
  Sunday.
- **R13.** When the owner runs `python3 tools/make_holidays.py` with python-holidays installed, the generator writes
  the table of the 13 countries from 2000 to 2050, with the python-holidays version in its header; with `--check`, it
  writes nothing, exits with 0 when the committed table has the same dates and 1 otherwise, the python-holidays version
  being ignored. A country outside the 13 is refused.

### Business rules and data

**What moves to wip, and what stays in each tool**

| Moves to wip (this module, this generator) | Stays in Kairos | Stays in HERMES |
|---|---|---|
| The 13 countries, the table of their national holidays 2000–2050, its generator and its check (R1–R4, R13) | The country setting, its migration from "French holidays", its sync and export, its form field and the country picker, the default from the system region read on each platform | The France on/off setting and the extra team holidays in its configuration |
| The working-day arithmetic: weekday numbers, working day, add, previous, on or before, between, Easter, end of week (R5–R9, R12) | The calendars "counted as holidays" (imported calendars, Kairos track B) and the two snapshot functions that read them | The conversion of a weekly throughput with 5 working days per week (`WORKDAYS_PER_WEEK`, FCS-33): a forecasting constant, not date arithmetic |
| Building a holiday set from a country and extra dates, and the window around a day (R10, R11) | The holiday names shown on screen, the strings of the 13 country names | Its screens |

**The table**

- Source: [python-holidays](https://github.com/vacanza/holidays), version 0.111 today, MIT License, Copyright (c)
  Vacanza Team and individual contributors, dr-prodigy (2017-2023) and ryanss (2014-2017). Public holidays are facts;
  the table holds dates only, no names. python-holidays is read when the table is generated, never by a tool at build
  or run time: no network, no dependency added to the tools.
- Content: one line per country and year, `YYYY MMDD MMDD …`, sorted, without duplicates, 2000 to 2050 (`FIRST_YEAR`,
  `LAST_YEAR`). A year with no holiday is the year alone.
- **Refresh.** The owner regenerates the table in wip (`pip install --upgrade holidays`, then
  `python3 tools/make_holidays.py`), pushes it to `main`, and releases wip. A refresh that only changes dates is a
  **patch** of wip (decision 0005: a fix, no tool must change anything); a country added is a **minor**; a country or
  years removed are a **major**. A tool gets the new table by moving its `wip` pin to that release; its release gate
  already demands the latest wip release of its major (decision 0005, point 2), so a tool's next release carries it.
- **When.** Before each release of a tool, its release workflow runs `python3 wip/tools/make_holidays.py --check` with
  the latest python-holidays, from its submodule, and refuses the release when the table is stale, naming the steps
  above. This keeps Kairos's rule "the table is recalculated at each version" (owner's decision of 2026-11-21 in
  Kairos) now that the table lives in wip.

**Dates and time zone**

- Every date is a `kotlinx.datetime.LocalDate`: a calendar day, no time, no time zone. The module reads no clock and
  no time zone; a tool passes "today" as a `LocalDate` computed in its own time zone (Kairos: the system's; HERMES:
  its own choice).
- The library is kotlinx-datetime 0.8.0, the version Kairos uses, under Kairos's catalog keys (decision 0006, point
  2.1).

### Errors and edge cases

- **Unknown or lower-case code** (`"XX"`, `"fr"`): not supported (R1), no holiday (R3); R4 is the place where a
  region is normalised.
- **Year outside 2000–2050**: no country holiday (R3); extra dates still count (R10).
- **Holiday on a weekend**: stays in the table and the set; it changes nothing, since the day is not a working day
  anyway.
- **Unreadable extra date** (`"not a date"`, `"2026-13-01"`, empty between two commas): skipped, never an error.
- **N ≤ 0 working days to add**: the start itself (R6), even when it is not a working day.
- **End before the start**: 0 working days between them (R8).
- **Large N**: the arithmetic walks one day at a time, so its cost is linear in the days walked; no bound.
- **A set of holidays that covers every weekday for ever**: R6 and R7 never end; callers pass finite sets, and a set
  built by R10 or R11 is finite.
- **Concurrent first use**: each country's lines are read once, at its first request, by a thread-safe lazy value.
- **python-holidays missing**: the generator's tests run without it; generating or checking fails with Python's
  `ModuleNotFoundError: No module named 'holidays'`.

### Non-functional requirements

- **Pure**: no network, no file, no clock, no time zone at run time; the same input gives the same output on the four
  targets (`shared-kotlin.md` R1).
- **Reproducible**: the table is committed; a build from a commit (F-Droid) compiles that file and generates nothing.
- **Licence**: the module is AGPL-3.0-or-later like the rest of wip; the table is derived from MIT-licensed
  python-holidays, credited in the generated file's header and above.

### Success criteria

- R1: `PublicHolidaysTest.kt::theThirteenCountriesOfTheSixLanguages`, `PublicHolidaysTest.kt::onlyTheTableCodesAreSupported`.
- R2: `PublicHolidaysTest.kt::everyCountryMatchesTheSource2026` (the 2026 dates of each country, read in
  python-holidays 0.109 and unchanged in 0.111), `PublicHolidaysTest.kt::franceMatchesTheFormerRule` (France 2000–2050 against the former
  French rule of Kairos, Whit Monday 2005–2007 excepted).
- R3: `PublicHolidaysTest.kt::outsideTheTableOrUnknownCountryGivesNothing`.
- R4: `PublicHolidaysTest.kt::theDefaultFollowsASupportedRegion`.
- R5: `HermesFixturesTest.kt::isWorkingDayFixture`, `WorkdaysTest.kt::weekdayAndEndOfWeek`.
- R6: `WorkdaysTest.kt::businessDaysMatchKairosGolden`, `HermesFixturesTest.kt::addWorkingDaysFixture`.
- R7: `WorkdaysTest.kt::businessDaysMatchKairosGolden`, `WorkdaysTest.kt::previousBusinessDayIsStrictlyBefore`.
- R8: `WorkdaysTest.kt::businessDaysMatchKairosGolden`, `HermesFixturesTest.kt::workingDaysBetweenFixture`.
- R9: `WorkdaysTest.kt::easterMatchesKairosGolden`, `HermesFixturesTest.kt::easterSundayFixture`.
- R10: `WorkdaysTest.kt::holidaysMatchKairosGolden`, `HermesFixturesTest.kt::holidayCalendarFixture`.
- R11: `PublicHolidaysTest.kt::workdaysReadTheCountryAndTheExtraDates`,
  `WorkdaysTest.kt::holidaysForCoversThePreviousYearToTwoYearsAfter`.
- R12: `WorkdaysTest.kt::weekdayAndEndOfWeek`.
- R13: `tools/test_make_holidays.py::MakeHolidaysTest.test_a_year_line_is_sorted_unique_and_of_that_year`,
  `tools/test_make_holidays.py::MakeHolidaysTest.test_render_lists_every_country_in_order`,
  `tools/test_make_holidays.py::MakeHolidaysTest.test_an_unknown_country_is_refused`,
  `tools/test_make_holidays.py::MakeHolidaysTest.test_check_ignores_the_source_version_only`,
  `tools/test_make_holidays.py::MakeHolidaysTest.test_the_committed_table_has_every_country_and_year`.
- Every Kotlin test above runs on the JVM, the Android host, wasmJs and linuxX64 (`./gradlew build` in `kotlin/`).

### Out of scope / deferred

- **Regional holidays** (Alsace-Moselle, Länder, Spanish communities, Swiss cantons, American states) and one country
  per team member: Kairos covers a region with an imported calendar; HERMES has no such row.
- **Working Saturdays** (Russia's moved working days): neither tool has a working weekend.
- **Holiday names**: only dates count, as in Kairos.
- **Countries beyond the 13**: the countries of Kairos's six languages. A tool that needs another one asks for it, and
  adding it is a minor of wip.
- **HERMES's French rule for any year**: the table stops at 2050 and follows python-holidays (see "Decisions and
  pitfalls").
- **The tools' adoption** (SKOHscripts/Kairos#317, SKOHscripts/hermes#38): written in "Adoption by the tools" below,
  done by their own pull requests.
- **Checking the table in wip's own CI**: the check needs the latest python-holidays from the network; it runs at the
  tools' releases (Business rules).

## 2. Technical solution

### Design

- `kotlin/holidays/`: a Kotlin Multiplatform module of the shared build (`shared-kotlin.md` R6), package
  `com.skohscripts.wip.holidays`, the four targets, `api(libs.kotlinx.datetime)` in `commonMain` since its functions
  take and return `LocalDate`.
- `PublicHolidays.kt::PublicHolidays`: Kairos's object, moved: `COUNTRIES`, `SOURCE`, `FIRST_YEAR`, `LAST_YEAR`,
  `isSupported`, `dates`, `defaultFor`. Each country's text is parsed once, at its first request (`lazy`).
- `HolidayTable.kt::HolidayTable`: generated, `internal`: `SOURCE`, `FIRST_YEAR`, `LAST_YEAR` and `DATA`, one
  multi-line string per country.
- `Workdays.kt::Workdays`: every function of Kairos's `Workdays` that does not read Kairos's snapshot, moved:
  `weekday`, `isWorkday`, `addBusinessDays`, `previousBusinessDay`, `onOrBeforeBusinessDay`, `businessDaysBetween`,
  `easterSunday`, `buildHolidays(years, country, extra)`, `endOfWeek`, `holidaysFor(today, country, extra)`.
- `tools/make_holidays.py`: Kairos's generator, moved, in English, writing
  `kotlin/holidays/src/commonMain/kotlin/com/skohscripts/wip/holidays/HolidayTable.kt`. `year_line`, `render`,
  `dates_only`, `build` (imports python-holidays, only there) and `main`.

### Data model and migrations

None: no stored data. The table's format is in "Business rules and data".

### Interfaces

The public API, in `com.skohscripts.wip.holidays` (every `LocalDate` is `kotlinx.datetime.LocalDate`):

| Declaration | Requirement |
|---|---|
| `PublicHolidays.COUNTRIES: List<String>`, `PublicHolidays.SOURCE: String`, `PublicHolidays.isSupported(code: String?): Boolean` | R1 |
| `PublicHolidays.FIRST_YEAR = 2000`, `PublicHolidays.LAST_YEAR = 2050`, `PublicHolidays.dates(country: String, year: Int): Set<LocalDate>` | R2, R3 |
| `PublicHolidays.defaultFor(region: String?): String` | R4 |
| `Workdays.weekday(day): Int`, `Workdays.isWorkday(day, holidays = emptySet()): Boolean` | R5 |
| `Workdays.addBusinessDays(start, days: Int, holidays = emptySet()): LocalDate` | R6 |
| `Workdays.previousBusinessDay(start, holidays = emptySet())`, `Workdays.onOrBeforeBusinessDay(day, holidays = emptySet())` | R7 |
| `Workdays.businessDaysBetween(start, end, holidays = emptySet()): Int` | R8 |
| `Workdays.easterSunday(year: Int): LocalDate` | R9 |
| `Workdays.buildHolidays(years: IntRange, country: String?, extra: String = ""): Set<LocalDate>` | R10 |
| `Workdays.holidaysFor(today, country: String?, extra: String): Set<LocalDate>` | R11 |
| `Workdays.endOfWeek(day): LocalDate` | R12 |

The generator: `python3 tools/make_holidays.py [--check]`, exit code 0, or 1 for a stale table under `--check`.

**HERMES's conformance functions.** HERMES's reference exports language-neutral cases
(`conformance/fixtures/forecast/*.json` of SKOHscripts/hermes, branch `parity-oracle` at `1279938`, format in its
`docs/spec/conformance.md`). They map to this API without changing either side:

| HERMES function (fixture) | wip | Input adaptation |
|---|---|---|
| `isWorkingDay` | `Workdays.isWorkday` | `holidays: null` is the empty set |
| `addWorkingDays` | `Workdays.addBusinessDays` | same |
| `workingDaysBetween` | `Workdays.businessDaysBetween` | same |
| `easterSunday` | `Workdays.easterSunday` | none |
| `holidayCalendar` | `Workdays.buildHolidays` | `years` list → its range; `france` → `"FR"` or no country; `extra` list → joined with `,` |

Every case of the five files replays with the same expected output (`HermesFixturesTest.kt`). The two sides differ
outside the cases, and neither is bent:

- **France by rule or by table.** HERMES computes France with a rule: 8 fixed days, Easter Monday, Ascension, Whit
  Monday, for any year. The table follows python-holidays: Whit Monday of 2005, 2006 and 2007 is not a holiday (the
  "solidarity day" worked by law), no holiday before 2000 or after 2050, and any later change of French law follows the
  source. Over FCS-34's window (the year before today to two years after), the two agree whenever today is in a year
  from 2009 to 2048. HERMES calls `holidaysFor(today, if (france) "FR" else null, extra)`, and its own tests record the difference
  it accepts.
- **Extra dates as a list or as text.** HERMES's fixture passes a list; its configuration, like Kairos's settings,
  stores one comma-separated text (FCS-34). A list is joined with `,` first; an item holding a comma would be read as
  two dates.

### Adoption by the tools

Each tool does this in its own pull request; nothing here changes them.

**Kairos** (SKOHscripts/Kairos#317; the release freeze makes it a later pull request, by the owner's decision):

1. Move the `wip` pin to the wip release that holds this module.
2. kmp/settings.gradle.kts: stop with "run git submodule update --init" when ../wip/kotlin/settings.gradle.kts is
   missing, then `includeBuild("../wip/kotlin")` (decision 0006, points 1 and 5).
3. kmp/core/build.gradle.kts, `commonMain` dependencies: `implementation("com.skohscripts.wip:holidays")`.
4. Under kmp/core/src/commonMain/kotlin/com/skohscripts/kairos/: delete core/engine/PublicHolidays.kt and
   core/engine/HolidayTable.kt; core/model/Settings.kt and
   core/settings/SettingsForm.kt import `com.skohscripts.wip.holidays.PublicHolidays` instead of Kairos's.
5. core/engine/Workdays.kt becomes a thin wrapper: each function of the shared `Workdays` delegates to it
   (`import com.skohscripts.wip.holidays.Workdays as Shared`), and the two functions that read `KairosSnapshot`
   (`holidaysFor(today, snapshot)`, `buildHolidays(years, snapshot)`) stay as they are. No caller changes.
6. Tests: `PublicHolidaysTest` is deleted (it lives here now); `ImportedHolidaysTest`, `HolidayCountrySettingsTest`,
   `CalendarHolidaysTest` and `DifferentialTest` stay and now run against the shared code.
7. Delete kmp/tools/make_holidays.py and kmp/tools/test_make_holidays.py (`metadata.yml` runs the tests of
   `kmp/tools/` by discovery: nothing to change there).
8. `.github/workflows/kmp-tag.yml`, step "Fériés à jour": `python wip/tools/make_holidays.py --check` after installing
   the latest python-holidays; a stale table fails the tag with the refresh steps of this spec, and the step no longer
   opens a pull request.
9. `NOTICE`: the table's path becomes wip/kotlin/holidays/src/commonMain/kotlin/com/skohscripts/wip/holidays/HolidayTable.kt.
10. `docs/spec/jours-feries.md` is updated in place, in French, pointing to this spec for what moved, and
    `docs/spec/ordonnancement.md` § "Jours ouvrés et fériés" points to it too: references and tooling, nothing for
    the user (decision 0004, point 6; corrected on 2026-12-21, this line first asked for a whole rewrite).
11. The rest of decision 0006, point 5: `submodules: true` in every checkout that builds Kotlin and in the F-Droid
    recipe, the F-Droid check with the submodule, and the check that Kairos's catalog and wip's agree
    (`python3 wip/tools/versions.py shared-build --gradle kmp`, [shared build](shared-kotlin.md) R7).

**HERMES** (SKOHscripts/hermes#38), once its Kotlin build exists (SKOHscripts/hermes#27):

1. `includeBuild("wip/kotlin")` in its settings, with the missing-submodule stop, then
   `implementation("com.skohscripts.wip:holidays")` in the module of its forecasting core.
2. FCS-04 and FCS-34: the holiday set is `Workdays.holidaysFor(today, if (france) "FR" else null, extra)`; FCS-33:
   `isWorkday`, `addBusinessDays`, `businessDaysBetween`; `WORKDAYS_PER_WEEK` stays in its forecasting code.
3. Its replay of `isWorkingDay`, `addWorkingDays`, `workingDaysBetween`, `easterSunday` and `holidayCalendar` calls the
   functions of the table above, with the same adaptations.
4. Its release workflow runs the table check of "Business rules and data", as Kairos's does.

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `PublicHolidays.kt::PublicHolidays`, `HolidayTable.kt::HolidayTable` | `PublicHolidaysTest.kt::theThirteenCountriesOfTheSixLanguages`, `PublicHolidaysTest.kt::onlyTheTableCodesAreSupported` |
| R2 | `PublicHolidays.kt::PublicHolidays`, `HolidayTable.kt::HolidayTable` | `PublicHolidaysTest.kt::everyCountryMatchesTheSource2026`, `PublicHolidaysTest.kt::franceMatchesTheFormerRule` |
| R3 | `PublicHolidays.kt::PublicHolidays` | `PublicHolidaysTest.kt::outsideTheTableOrUnknownCountryGivesNothing` |
| R4 | `PublicHolidays.kt::PublicHolidays` | `PublicHolidaysTest.kt::theDefaultFollowsASupportedRegion` |
| R5 | `Workdays.kt::Workdays` | `HermesFixturesTest.kt::isWorkingDayFixture`, `WorkdaysTest.kt::weekdayAndEndOfWeek` |
| R6 | `Workdays.kt::Workdays` | `WorkdaysTest.kt::businessDaysMatchKairosGolden`, `HermesFixturesTest.kt::addWorkingDaysFixture` |
| R7 | `Workdays.kt::Workdays` | `WorkdaysTest.kt::businessDaysMatchKairosGolden`, `WorkdaysTest.kt::previousBusinessDayIsStrictlyBefore` |
| R8 | `Workdays.kt::Workdays` | `WorkdaysTest.kt::businessDaysMatchKairosGolden`, `HermesFixturesTest.kt::workingDaysBetweenFixture` |
| R9 | `Workdays.kt::Workdays` | `WorkdaysTest.kt::easterMatchesKairosGolden`, `HermesFixturesTest.kt::easterSundayFixture` |
| R10 | `Workdays.kt::Workdays` | `WorkdaysTest.kt::holidaysMatchKairosGolden`, `HermesFixturesTest.kt::holidayCalendarFixture` |
| R11 | `Workdays.kt::Workdays` | `PublicHolidaysTest.kt::workdaysReadTheCountryAndTheExtraDates`, `WorkdaysTest.kt::holidaysForCoversThePreviousYearToTwoYearsAfter` |
| R12 | `Workdays.kt::Workdays` | `WorkdaysTest.kt::weekdayAndEndOfWeek` |
| R13 | `tools/make_holidays.py::year_line`, `tools/make_holidays.py::render`, `tools/make_holidays.py::dates_only`, `tools/make_holidays.py::build`, `tools/make_holidays.py::main` | `tools/test_make_holidays.py::MakeHolidaysTest.test_a_year_line_is_sorted_unique_and_of_that_year`, `tools/test_make_holidays.py::MakeHolidaysTest.test_render_lists_every_country_in_order`, `tools/test_make_holidays.py::MakeHolidaysTest.test_an_unknown_country_is_refused`, `tools/test_make_holidays.py::MakeHolidaysTest.test_check_ignores_the_source_version_only`, `tools/test_make_holidays.py::MakeHolidaysTest.test_the_committed_table_has_every_country_and_year` |

### Decisions and pitfalls

- **Kairos's code moved as it is** (2026-12-18): same names (`Workdays`, `addBusinessDays`, `businessDaysBetween`),
  same behaviour, comments in English; the callers of Kairos's `Workdays` then change no line (a wrapper,
  "Adoption"). Rejected:
  HERMES's names (`isWorkingDay`, `addWorkingDays`), which would rename some 20 call sites in Kairos for no change of
  behaviour; HERMES maps its fixture names instead (table above).
- **Every snapshot-free function of `Workdays` moves, `weekday` and `endOfWeek` included** (2026-12-18): `isWorkday`
  is written with `weekday`, and Kairos calls both. Rejected: keeping them in Kairos, which would rewrite
  `isWorkday` and split one object in two places.
- **The snapshot functions stay in Kairos** (2026-12-18): they read Kairos's settings and its calendars "counted as
  holidays", which no other tool has.
- **A table of dates, not rules** (Kairos, owner's decision of 2026-11-21, kept): exact for substitute and bridge
  days. Rejected again for HERMES: its French rule as the shared source, which would lose the 12 other countries and
  the bridge days. Consequence: HERMES's France differs on Whit Monday 2005–2007 and outside 2000–2050 (Interfaces).
- **The table is checked at each tool's release, from the submodule** (2026-12-18, proposal to be confirmed by the
  owner in the pull request): the tool's gate already runs at the moment Kairos's rule names, and it needs the network
  only there. Rejected: the check in wip's release workflow, a second gate that would make every wip release depend on
  PyPI while the tools' gates are still needed for a python-holidays release that comes between two wip releases;
  and a workflow that opens the refresh pull request, as Kairos's did: wip takes direct pushes (`CLAUDE.md`), and a
  tool's workflow cannot write to wip.
- **A refresh is a patch of wip** (2026-12-18): it changes data, never the API; a tool that moves its pin changes
  nothing (decision 0005, point 1).
- **HERMES's fixtures are encoded in Kotlin, not copied** (2026-12-18): common tests read no file on wasmJs and
  linuxX64 without a new dependency, and the suite copies only its templates and Claude Code files between
  repositories (decision 0003). Each case keeps its fixture's file and id in the test, so a later export that changes
  a case is found by its id.
- **Kairos's golden calendar cases, extracted once** (2026-12-18): `KairosCalendarGolden.kt` holds the holiday set,
  the 151 Easter Sundays and the 300 working-day cases of Kairos's frozen golden file (`calendar.json` of its `core`
  JVM tests, at `db677b7b`), only the fields of the moved functions, so that the same expectations run on the four
  targets. The recurrence, snooze and block cases of that file test Kairos's own code and stay in Kairos's
  `DifferentialTest`.
- **`api` for kotlinx-datetime** (2026-12-18): `LocalDate` is in every signature; a tool gets it without declaring it.
  Kairos declares it anyway, at the same version.
- **The table was refreshed to python-holidays 0.111 on 2026-12-21** (wip 1.6.0), before Kairos takes the module
  (SKOHscripts/Kairos#317): Kairos refreshed its own table to 0.111 at its 4.8.0 release, so the shared table at
  0.109 would have taken its two Irish dates back. The two tables are now the same lines.
- **The table stayed at python-holidays 0.109 when it moved** (2026-12-18): Kairos's version then, so that wip gave
  Kairos's results.
  python-holidays 0.111, the latest on that day, already changes Ireland (adds 2001-09-14, removes 2011-09-14): the
  first tool release that runs the check refreshes the table, as "Refresh" says. Rejected: refreshing in this change,
  which would mix a move with a change of data.
- **Kairos probe** (2026-12-18): Kairos at `db677b7b` copied, this tree copied at its `wip/`, Kairos steps 2 to 5 of
  "Adoption" applied, Kairos's generator and its test deleted, and Kairos's `PublicHolidaysTest` kept with one import
  of the shared `PublicHolidays`. `:core:jvmTest` passes (1017 tests, among them `PublicHolidaysTest`,
  `ImportedHolidaysTest`, `HolidayCountrySettingsTest` and `DifferentialTest` with its golden calendar),
  `:data:jvmTest` passes `CalendarHolidaysTest`, and `:ui:compileKotlinJvm`, `:core:compileAndroidMain` and
  `:core:compileKotlinWasmJs` compile: `implementation` is enough, no other Kairos module reads the shared types. Not
  run: Kairos's Android, desktop and web applications, its wasm tests in a browser, its F-Droid build, and the
  missing-submodule stop.
- **Pitfall: `--check` compares dates only**: the header and `SOURCE` name the python-holidays version, and a new
  version that changes no date must not fail a release.
- **Pitfall: kotlinx-datetime pulls an npm package on wasmJs** (2026-12-18): `@js-joda/core`, fetched by the wasmJs
  tests from the Yarn registry (`shared-kotlin.md`, Errors). Kairos's web build already fetches it; F-Droid builds
  Android only and HERMES no wasm target, so neither is affected.
- **Pitfall: `UK` is not ISO 3166-1**: some systems report it for the United Kingdom; R4 reads it as `GB`.

### Open questions

None. The owner confirms the refresh procedure (Business rules, "Refresh" and "When") in the pull request that brings
this module.

