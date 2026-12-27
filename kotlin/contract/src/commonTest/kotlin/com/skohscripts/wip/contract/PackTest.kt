package com.skohscripts.wip.contract

import com.skohscripts.wip.contract.Disclosure.COLLEAGUES
import com.skohscripts.wip.contract.Disclosure.DESCRIPTIONS
import com.skohscripts.wip.contract.Disclosure.NAMES
import com.skohscripts.wip.contract.Disclosure.NOTES
import com.skohscripts.wip.contract.Disclosure.PROGRESS
import com.skohscripts.wip.contract.Disclosure.WORK_ITEMS
import kotlinx.datetime.LocalDate
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonObject
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.time.Instant

/** The places of the values of a file, lists written `tasks[]`. */
internal fun fieldsOf(text: String): Set<String> {
    fun fields(json: JsonElement, path: String): List<String> = when (json) {
        is JsonObject -> json.flatMap { (name, value) -> fields(value, if (path.isEmpty()) name else "$path.$name") }
        is JsonArray -> json.flatMap { fields(it, "$path[]") }
        else -> listOf(path)
    }
    return fields(Json.parseToJsonElement(text), "").toSet()
}

class PackTest {
    private val first = EXAMPLES.getValue("first-pack.json")
    private val second = EXAMPLES.getValue("second-pack.json")

    /** exchange-contract R1: each value of the file is in the pack, and the pack gives the file back. */
    @Test
    fun everyFieldOfAPackIsReadAndWritten() {
        fun web(number: Int) = WorkItemRef("$number", "web", "harbour/web", "https://gitlab.example.org/harbour/web/-/issues/$number")
        val pack = TeamPack(
            packId = "harbour-2026-12-14-sacha",
            exportedAt = Instant.parse("2026-12-14T08:00:00Z"),
            team = PackTeam("7c0e5a52-6f0b-4f0e-9a53-0d5f6c1b2a10", "Harbour", "Robin Vale"),
            member = PackMember("1f6f8f0a-93d4-4a43-8f43-5b1f4f7f2c01", "Sacha Lund"),
            tasks = listOf(
                PackTask(
                    uid = "web:harbour/web#73", title = "Move the sign-in page to the new form",
                    description = "Keep the old address working.\n\n- [ ] The error messages\n- [ ] The phone",
                    priority = 0, fibonacciPoints = 5, taskType = "Feature", deadline = LocalDate(2026, 12, 18), estimatedMinutes = 480,
                    progressPercent = 40, note = "Start with the error messages.", workItem = web(73),
                ),
                PackTask("web:harbour/web#74", "web:harbour/web#73", "Translate the error messages", priority = 0, workItem = web(74)),
                PackTask(
                    uid = "ops:OPS#OPS-12", title = "Renew the certificate of the test server", priority = 1,
                    deadline = LocalDate(2026, 12, 21),
                    workItem = WorkItemRef("OPS-12", "ops", "OPS", "https://jira.example.org/browse/OPS-12"),
                ),
                PackTask(
                    uid = "lib:harbour/lib#73", title = "Write the release note", priority = 2, fibonacciPoints = 2, taskType = "Documentation",
                    workItem = WorkItemRef("73", "lib", "harbour/lib", "https://github.example.org/harbour/lib/issues/73"),
                ),
            ),
            dependencies = listOf(PackDependency("lib:harbour/lib#73", "web:harbour/web#73")),
            externalBlockers = listOf(ExternalBlocker("ops:OPS#OPS-12", "Open the port of the test server", "Noor Ibsen")),
            appVersion = "HERMES 1.1.0",
        )
        assertEquals(pack, ExchangeCodec.decodePack(first))
        assertEquals(first, ExchangeCodec.encodePack(pack))
    }

    /** exchange-contract R1: the order of the list is the order of the work, whatever the priorities and the parents. */
    @Test
    fun theOrderOfTheTasksIsKept() {
        val pack = ExchangeCodec.decodePack(second)
        assertEquals(listOf(0, 1, 1, 2, 2), pack.tasks.map { it.priority })
        val turned = pack.copy(tasks = pack.tasks.reversed())
        assertEquals(turned, ExchangeCodec.decodePack(ExchangeCodec.encodePack(turned)))
    }

    /** exchange-contract R1: nothing left to do is a pack too. */
    @Test
    fun anEmptyPackIsAPack() {
        val text = EXAMPLES.getValue("empty-pack.json")
        val pack = ExchangeCodec.decodePack(text)
        assertEquals(emptyList(), pack.tasks)
        assertEquals(text, ExchangeCodec.encodePack(pack))
    }

    /** exchange-contract R3: the fields of the table "The pack". A field added to the file is added there and here. */
    @Test
    fun aPackHasTheseFieldsAndNoOther() {
        val fields = setOf(
            "format", "formatVersion", "appVersion", "packId", "exportedAt", "team.uid", "team.name", "team.manager", "member.uid",
            "member.name", "tasks[].uid", "tasks[].parentUid", "tasks[].title", "tasks[].description", "tasks[].priority",
            "tasks[].fibonacciPoints", "tasks[].taskType", "tasks[].deadline", "tasks[].estimatedMinutes", "tasks[].progressPercent",
            "tasks[].note", "tasks[].workItem.tracker", "tasks[].workItem.project", "tasks[].workItem.number",
            "tasks[].workItem.address", "dependencies[].taskUid", "dependencies[].blockerUid", "externalBlockers[].taskUid",
            "externalBlockers[].title", "externalBlockers[].assignee",
        )
        assertEquals(fields, fieldsOf(ExchangeCodec.encodePack(ExchangeCodec.decodePack(first))))
    }

    /** exchange-contract R4: two trackers can have the same number, one tracker needs no name, a key is a name. */
    @Test
    fun aWorkItemHasTheNamePeopleRead() {
        assertEquals(listOf("web#73", "web#74", "OPS-12", "lib#73"), ExchangeCodec.decodePack(first).tasks.map { it.workItem?.name })
        assertEquals("#73", WorkItemRef("73").name)
    }

    /**
     * exchange-contract R4: between the two packs of the examples, one work item went to another tracker. Its task has the
     * same `uid`, and so have the subtask and the proposal that came with the report.
     */
    @Test
    fun aTaskKeepsItsUidWhenItsWorkItemMoves() {
        fun name(pack: String) = ExchangeCodec.decodePack(pack).tasks.single { it.uid == "ops:OPS#OPS-12" }.workItem?.name
        assertEquals(listOf("OPS-12", "web#90"), listOf(name(first), name(second)))

        val report = ExchangeCodec.decodeReport(EXAMPLES.getValue("report.json"))
        val added = report.newSubtasks.map { it.uid } + report.proposals.map { it.uid }
        assertEquals(added, ExchangeCodec.decodePack(second).tasks.map { it.uid }.filter { it in added })
    }

    /** exchange-contract R6: each field that says something of people, alone; then the first pack, which has them all. */
    @Test
    fun whatAPackTellsAboutPeople() {
        val bare = TeamPack("p", Instant.parse("2026-12-14T08:00:00Z"), PackTeam("t", "Harbour"), PackMember("m"), listOf(PackTask("a", title = "A")))
        fun told(task: PackTask) = bare.copy(tasks = listOf(task)).disclosures()
        val task = bare.tasks.single()
        assertEquals(emptySet(), bare.disclosures())
        assertEquals(setOf(NAMES), bare.copy(member = PackMember("m", "Sacha Lund")).disclosures())
        assertEquals(setOf(NAMES), bare.copy(team = PackTeam("t", manager = "Robin Vale")).disclosures())
        assertEquals(emptySet(), bare.copy(externalBlockers = listOf(ExternalBlocker("a", "B"))).disclosures())
        assertEquals(setOf(COLLEAGUES), bare.copy(externalBlockers = listOf(ExternalBlocker("a", "B", "Noor Ibsen"))).disclosures())
        assertEquals(setOf(DESCRIPTIONS), told(task.copy(description = "…")))
        assertEquals(setOf(NOTES), told(task.copy(note = "…")))
        assertEquals(setOf(WORK_ITEMS), told(task.copy(workItem = WorkItemRef("73"))))
        assertEquals(setOf(PROGRESS), told(task.copy(progressPercent = 0)))

        assertEquals(setOf(NAMES, COLLEAGUES, DESCRIPTIONS, NOTES, WORK_ITEMS, PROGRESS), ExchangeCodec.decodePack(first).disclosures())
    }
}
