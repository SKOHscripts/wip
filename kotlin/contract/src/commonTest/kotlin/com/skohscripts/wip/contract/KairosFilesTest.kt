package com.skohscripts.wip.contract

import kotlinx.datetime.LocalDate
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.time.Instant

/** The files that Kairos 3.1.0 and 4.11.0 wrote themselves, and what Kairos accepts besides (exchange-contract R7, R8). */
class KairosFilesTest {
    private val pack = EXAMPLES.getValue("kairos-4.11-pack.json")
    private val report = EXAMPLES.getValue("kairos-4.11-report.json")
    private val olderPack = EXAMPLES.getValue("kairos-3.1-pack.json")
    private val olderReport = EXAMPLES.getValue("kairos-3.1-report.json")

    /** exchange-contract R7: read, then written again, a file of Kairos has the same bytes. */
    @Test
    fun theFilesOfKairosComeBackByteForByte() {
        for (text in listOf(olderPack, pack)) assertEquals(text, ExchangeCodec.encodePack(ExchangeCodec.decodePack(text)))
        for (text in listOf(olderReport, report)) assertEquals(text, ExchangeCodec.encodeReport(ExchangeCodec.decodeReport(text)))
    }

    /** exchange-contract R7: the values of the pack; Kairos 3.1.0 wrote the same, without notes nor proposals. */
    @Test
    fun whatKairosWroteIsReadInFull() {
        val form = "3334bc11-c650-4add-9d0d-feffafe40525"
        val messages = "26a84354-29c6-4658-ae05-09bf8322646c"
        val releaseNote = "284672bf-a00a-4af5-bbc3-35ad407d05db"
        val expected = TeamPack(
            packId = "158038ba-7df3-4557-9f5e-ab6025a5a755",
            exportedAt = Instant.parse("2026-12-14T08:00:00Z"),
            team = PackTeam("ba86e7be-60bc-42be-bada-9ece76899045", "Harbour", "Robin Vale"),
            member = PackMember("5edab32e-8384-4155-bb45-d28390e1a8a9", "Sacha Lund"),
            tasks = listOf(
                PackTask(
                    uid = form, title = "Move the sign-in page to the new form",
                    description = "Keep the old address working.\nThe names of the fields are in \"Form, second draft\".",
                    priority = 1, fibonacciPoints = 5, taskType = "Development", deadline = LocalDate(2026, 12, 18), estimatedMinutes = 480,
                    progressPercent = 40, note = "Start with the error messages.",
                ),
                PackTask(messages, form, "Translate the error messages", priority = 1),
                PackTask(releaseNote, title = "Write the release note", priority = 2, fibonacciPoints = 2, taskType = "Documentation"),
            ),
            dependencies = listOf(PackDependency(releaseNote, form)),
            externalBlockers = listOf(ExternalBlocker(messages, "Choose the icon set"), ExternalBlocker(releaseNote, "Publish the new form", "Noor Ibsen")),
            appVersion = "4.11.0",
        )
        assertEquals(expected, ExchangeCodec.decodePack(pack))
        assertEquals(expected.copy(appVersion = "3.1.0", tasks = expected.tasks.map { it.copy(note = null) }), ExchangeCodec.decodePack(olderPack))

        val newer = ExchangeCodec.decodeReport(report)
        val older = newer.copy(appVersion = "3.1.0", tasks = newer.tasks.map { it.copy(note = null) }, proposals = emptyList())
        assertEquals(older, ExchangeCodec.decodeReport(olderReport))
    }

    /**
     * exchange-contract R7: a byte order mark, as Windows Notepad writes it, no version, a child before its parent, an empty
     * title; what Kairos reads as nothing: `null`, an empty text, an estimate of 0, a list left out; and the last of two
     * equal keys.
     */
    @Test
    fun theTolerancesOfKairosAreKept() {
        val read = ExchangeCodec.decodePack(pack)
        assertEquals(read, ExchangeCodec.decodePack(Char(0xFEFF) + pack))
        assertEquals(read, ExchangeCodec.decodePack(pack.replace("\"formatVersion\": 1,", "")))
        val turned = read.copy(tasks = read.tasks.reversed())
        assertEquals(turned, ExchangeCodec.decodePack(ExchangeCodec.encodePack(turned)))
        assertEquals("", ExchangeCodec.decodePack(pack.replace("Write the release note", "")).tasks.last().title)

        val bare = """{"format": "kairos-team-pack", "packId": "p", "exportedAt": "2026-12-14T08:00:00Z", "team": {"uid": "t"}, "member": {"uid": "m"}, "tasks": ["""
        val nothing = "\"note\": \"\", \"taskType\": \"\", \"description\": null, \"deadline\": null, \"estimatedMinutes\": 0, \"workItem\": null"
        assertEquals(listOf(PackTask("a", title = "A")), ExchangeCodec.decodePack("""$bare{"uid": "a", "title": "A", $nothing}]}""").tasks)
        assertEquals("B", ExchangeCodec.decodePack("""$bare{"uid": "a", "title": "A", "title": "B"}]}""").tasks.single().title)
    }

    /** exchange-contract R8: whatever else the file holds, since a later version may have changed all of it. */
    @Test
    fun aLaterVersionIsRefused() {
        for (format in listOf("kairos-team-pack", "kairos-team-report")) {
            val refusal = assertFailsWith<ExchangeException> {
                val text = """{"format": "$format", "formatVersion": 2, "tasks": "elsewhere"}"""
                if (format == "kairos-team-pack") ExchangeCodec.decodePack(text) else ExchangeCodec.decodeReport(text)
            }
            assertEquals(ExchangeException.Reason.TOO_NEW, refusal.reason)
            assertEquals(1, refusal.limit)
        }
    }

    /** exchange-contract R8: a field that the contract does not name, in every object of the files. */
    @Test
    fun anUnknownFieldIsIgnored() {
        val later = """{"later": [{"a": null}, 1.5, "b"], """
        val first = EXAMPLES.getValue("first-pack.json")
        assertEquals(ExchangeCodec.decodePack(first), ExchangeCodec.decodePack(first.replace("{", later)))
        assertEquals(ExchangeCodec.decodeReport(report), ExchangeCodec.decodeReport(report.replace("{", later)))
    }

    /** exchange-contract R8: any other state, or none, is a task that is not done. */
    @Test
    fun onlyDoneMeansDone() {
        fun done(status: String) = ExchangeCodec.decodeReport(report.replace("\"status\": \"done\",", status)).tasks[1].done
        assertEquals(listOf(true, false, false, false), listOf("\"status\": \"done\",", "\"status\": \"todo\",", "\"status\": \"waiting\",", "").map(::done))
    }
}
