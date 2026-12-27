package com.skohscripts.wip.contract

import com.skohscripts.wip.contract.Disclosure.DESCRIPTIONS
import com.skohscripts.wip.contract.Disclosure.NAMES
import com.skohscripts.wip.contract.Disclosure.NOTES
import com.skohscripts.wip.contract.Disclosure.OWN_TASKS
import com.skohscripts.wip.contract.Disclosure.PROGRESS
import com.skohscripts.wip.contract.Disclosure.TIME_SPENT
import kotlinx.datetime.LocalDate
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.time.Instant

class ReportTest {
    private val withoutTime = EXAMPLES.getValue("report.json")

    /** Every field of a report is in this one, the time spent included. */
    private val full = EXAMPLES.getValue("kairos-4.11-report.json")

    /** exchange-contract R2: each value of the file is in the report, and the report gives the file back. */
    @Test
    fun everyFieldOfAReportIsReadAndWritten() {
        val form = "3334bc11-c650-4add-9d0d-feffafe40525"
        val report = TeamReport(
            reportedAt = Instant.parse("2026-12-16T16:30:00Z"),
            teamUid = "ba86e7be-60bc-42be-bada-9ece76899045",
            member = PackMember("5edab32e-8384-4155-bb45-d28390e1a8a9", "Sacha Lund"),
            tasks = listOf(
                ReportTask(
                    uid = form, startedOn = LocalDate(2026, 12, 15), progressPercent = 70, spentMinutes = 120,
                    note = "The colour of the error state is missing.",
                ),
                ReportTask("284672bf-a00a-4af5-bbc3-35ad407d05db", done = true, doneOn = LocalDate(2026, 12, 15), progressPercent = 100, spentMinutes = 0),
                ReportTask("26a84354-29c6-4658-ae05-09bf8322646c", spentMinutes = 0),
            ),
            newSubtasks = listOf(ReportSubtask("b4ee5162-63ef-4570-b4dc-aa2ac48dc299", form, "Check the form on a phone", done = true)),
            proposals = listOf(
                ReportProposal(
                    uid = "3c95fb6a-fc16-4e7d-8cad-198308cd04be", title = "Repair the broken link of the footer",
                    description = "It leads to the former help page.", estimatedMinutes = 45, taskType = "Bug",
                ),
            ),
            appVersion = "4.11.0",
        )
        assertEquals(report, ExchangeCodec.decodeReport(full))
        assertEquals(full, ExchangeCodec.encodeReport(report))
    }

    /** exchange-contract R2: a line that has only a `uid` and a state says nothing of the rest, and stays so once written. */
    @Test
    fun whatAReportLeavesOutIsNotSaid() {
        val report = ExchangeCodec.decodeReport(withoutTime)
        assertEquals(ReportTask("ops:OPS#OPS-12"), report.tasks[2])
        assertEquals(withoutTime, ExchangeCodec.encodeReport(report))
    }

    /**
     * exchange-contract R3: the fields of the table "The report". None of them is a title, a priority or a day due of a task
     * received. A field added to the file is added there and here.
     */
    @Test
    fun aReportHasTheseFieldsAndNoOther() {
        val fields = setOf(
            "format", "formatVersion", "appVersion", "reportedAt", "team.uid", "member.uid", "member.name", "tasks[].uid",
            "tasks[].status", "tasks[].doneOn", "tasks[].startedOn", "tasks[].progressPercent", "tasks[].spentMinutes", "tasks[].note",
            "newSubtasks[].uid", "newSubtasks[].parentUid", "newSubtasks[].title", "newSubtasks[].status", "proposals[].uid",
            "proposals[].title", "proposals[].description", "proposals[].estimatedMinutes", "proposals[].taskType",
        )
        assertEquals(fields, fieldsOf(ExchangeCodec.encodeReport(ExchangeCodec.decodeReport(full))))
    }

    /** exchange-contract R5: a report without the time says nothing of it; one that shares it says 0 when it is 0. */
    @Test
    fun timeNotSharedIsNotZero() {
        assertEquals(listOf(null, null, null, null), ExchangeCodec.decodeReport(withoutTime).tasks.map { it.spentMinutes })
        val shared = ExchangeCodec.decodeReport(full)
        assertEquals(listOf(120, 0, 0), shared.tasks.map { it.spentMinutes })
        val kept = shared.copy(tasks = shared.tasks.map { it.copy(spentMinutes = null) })
        assertEquals(fieldsOf(full) - "tasks[].spentMinutes", fieldsOf(ExchangeCodec.encodeReport(kept)))
    }

    /** exchange-contract R6: each field that says something of the person, alone; then a full report, with and without the time. */
    @Test
    fun whatAReportTellsAboutPeople() {
        val bare = TeamReport(Instant.parse("2026-12-15T16:30:00Z"), "t", PackMember("m"), emptyList())
        assertEquals(emptySet(), bare.disclosures())
        assertEquals(setOf(NAMES), bare.copy(member = PackMember("m", "Sacha Lund")).disclosures())
        assertEquals(setOf(PROGRESS), bare.copy(tasks = listOf(ReportTask("a"))).disclosures())
        assertEquals(setOf(PROGRESS, TIME_SPENT), bare.copy(tasks = listOf(ReportTask("a", spentMinutes = 0))).disclosures())
        assertEquals(setOf(PROGRESS, NOTES), bare.copy(tasks = listOf(ReportTask("a", note = "…"))).disclosures())
        assertEquals(setOf(OWN_TASKS), bare.copy(proposals = listOf(ReportProposal("b", "B"))).disclosures())
        assertEquals(setOf(OWN_TASKS, DESCRIPTIONS), bare.copy(proposals = listOf(ReportProposal("b", "B", "…"))).disclosures())
        assertEquals(setOf(PROGRESS, OWN_TASKS), bare.copy(tasks = listOf(ReportTask("a")), newSubtasks = listOf(ReportSubtask("b", "a", "B"))).disclosures())

        val all = setOf(NAMES, DESCRIPTIONS, NOTES, PROGRESS, TIME_SPENT, OWN_TASKS)
        assertEquals(all, ExchangeCodec.decodeReport(full).disclosures())
        assertEquals(all - TIME_SPENT, ExchangeCodec.decodeReport(withoutTime).disclosures())
    }
}
