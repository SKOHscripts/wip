package com.skohscripts.wip.contract

import com.skohscripts.wip.contract.ExchangeException.Reason
import kotlinx.datetime.LocalDate
import kotlin.test.Test
import kotlin.test.assertEquals
import kotlin.test.assertFailsWith
import kotlin.test.assertFalse
import kotlin.test.assertNull
import kotlin.test.assertTrue

/** A file comes from someone else: what is refused, where, and in which words (exchange-contract R9 to R14). */
class UntrustedFileTest {
    private val pack = EXAMPLES.getValue("first-pack.json")
    private val report = EXAMPLES.getValue("kairos-4.11-report.json")

    private fun refusal(read: () -> Any?): ExchangeException = assertFailsWith<ExchangeException> { read() }

    /** The refusal of [file] once [old] is replaced by [new] in it. */
    private fun refusal(file: String, old: String, new: String): ExchangeException {
        assertTrue(old in file, "not in the file: $old")
        val text = file.replaceFirst(old, new)
        return refusal { if (file == pack) ExchangeCodec.decodePack(text) else ExchangeCodec.decodeReport(text) }
    }

    /** A pack of these tasks and links, written by hand: the module would not write a wrong one. */
    private fun packOf(tasks: String, dependencies: String = "", more: String = "") =
        """{"format": "kairos-team-pack", "packId": "p", "exportedAt": "2026-12-14T08:00:00Z", "team": {"uid": "t"}, "member": {"uid": "m"},
            "tasks": [$tasks], "dependencies": [$dependencies]$more}"""

    /** exchange-contract R9: each limit of the table, at its value, then one over. */
    @Test
    fun aFileIsReadUpToItsLimitsAndRefusedOverThem() {
        fun check(path: String, limit: Int, text: (Int) -> String) {
            ExchangeCodec.decodePack(text(limit))
            val refusal = refusal { ExchangeCodec.decodePack(text(limit + 1)) }
            assertEquals(Triple(Reason.TOO_LARGE, path, limit), Triple(refusal.reason, refusal.path, refusal.limit))
        }
        fun task(fields: String) = packOf("""{"uid": "a", "title": "A", $fields}""")
        fun chain(size: Int) = (0 until size).joinToString { """{"uid": "t$it", "title": ""${if (it > 0) ", \"parentUid\": \"t${it - 1}\"" else ""}}""" }
        fun waits(size: Int) = (1 until size).joinToString { """{"taskUid": "t$it", "blockerUid": "t${it - 1}"}""" }

        check("", 4_194_304) { pack.padEnd(it) }
        check("", 32) { """{"x": ${"[".repeat(it - 1)}${"]".repeat(it - 1)}, ${pack.drop(1)}""" }
        check("", 200_000) { values ->
            val rest = packOf("").drop(1)
            """{"x": [${"0,".repeat(values - 3 - rest.count { it in "{[," })}0], $rest"""
        }
        // A backslash outside a text hides no comma from the count.
        assertEquals(Reason.TOO_LARGE, refusal { ExchangeCodec.decodePack("""{"x": [${"\\,".repeat(200_001)}0], ${packOf("").drop(1)}""") }.reason)
        check("tasks", 5_000) { packOf(chain(it), waits(it)) }
        check("tasks[0].uid", 255) { packOf("""{"uid": "${"x".repeat(it)}", "title": "A"}""") }
        check("tasks[0].title", 10_000) { packOf("""{"uid": "a", "title": "${"x".repeat(it)}"}""") }
        check("tasks[0].description", 1_048_576) { task("\"description\": \"${"x".repeat(it)}\"") }
        check("tasks[0].note", 500) { task("\"note\": \"${"x".repeat(it)}\"") }
        check("tasks[0].workItem.address", 2_000) { task("\"workItem\": {\"number\": \"1\", \"address\": \"${"https://example.org/".padEnd(it, 'x')}\"}") }
        // Brackets and commas in a text are neither levels nor values, and an escaped quote does not end it.
        ExchangeCodec.decodePack(packOf("""{"uid": "a", "title": "\"${"[{".repeat(40)}", "description": "${",".repeat(200_001)}"}"""))
    }

    /** exchange-contract R10: a field missing, or a value of another type, out of its range or of another form. */
    @Test
    fun aWrongValueIsRefused() {
        fun check(file: String, path: String, old: String, vararg wrong: String) = wrong.forEach {
            val refusal = refusal(file, old, it)
            assertEquals(Reason.WRONG_VALUE to path, refusal.reason to refusal.path, it)
        }
        check(pack, "formatVersion", "\"formatVersion\": 1", "\"formatVersion\": 0", "\"formatVersion\": \"1\"", "\"formatVersion\": 1.0")
        check(pack, "packId", "\"harbour-2026-12-14-sacha\"", "null", "\"\"", "\" \"", "\"a\\u001Fb\"", "12")
        check(
            pack, "exportedAt", "\"2026-12-14T08:00:00Z\"",
            "null", "\"2026-12-14\"", "\"2026-12-14T08:00:00\"", "\"+12026-12-14T08:00:00Z\"", "1797235200",
        )
        check(pack, "team", "\"team\": {", "\"team\": [], \"x\": {", "\"x\": {")
        check(pack, "team.name", "\"Harbour\"", "7", "true", "{}")
        check(pack, "member.uid", "\"uid\": \"1f6f8f0a", "\"x\": \"1f6f8f0a")
        check(pack, "tasks", "\"tasks\": [", "\"x\": [", "\"tasks\": {}, \"x\": [")
        check(pack, "tasks[0]", "\"tasks\": [", "\"tasks\": [null, ", "\"tasks\": [\"a\", ")
        check(pack, "tasks[0].uid", "\"uid\": \"web:harbour/web#73\"", "\"uid\": \"\"", "\"uid\": 73", "\"x\": 1")
        check(pack, "tasks[1].title", "\"Translate the error messages\"", "null", "[]")
        check(pack, "tasks[0].priority", "\"priority\": 0", "\"priority\": 3", "\"priority\": -1", "\"priority\": \"0\"", "\"priority\": 0.5", "\"priority\": +1", "\"priority\": 01", "\"priority\": false")
        check(pack, "tasks[0].fibonacciPoints", "\"fibonacciPoints\": 5", "\"fibonacciPoints\": 4", "\"fibonacciPoints\": 0")
        check(pack, "tasks[0].deadline", "\"2026-12-18\"", "\"2026-02-30\"", "\"18/12/2026\"", "\"+12026-12-18\"", "\"2026-12-18T00:00:00Z\"", "20261218")
        check(
            pack, "tasks[0].estimatedMinutes", "\"estimatedMinutes\": 480",
            "\"estimatedMinutes\": -1", "\"estimatedMinutes\": 600001", "\"estimatedMinutes\": 99999999999", "\"estimatedMinutes\": \"480\"",
        )
        check(pack, "tasks[0].progressPercent", "\"progressPercent\": 40", "\"progressPercent\": 101", "\"progressPercent\": -1")
        check(pack, "tasks[0].workItem", "\"workItem\": {", "\"workItem\": \"web#73\", \"x\": {")
        check(pack, "tasks[0].workItem.number", "\"number\": \"73\"", "\"number\": 73", "\"x\": 73")
        check(pack, "dependencies[0]", "\"dependencies\": [", "\"dependencies\": [[], ")
        check(pack, "externalBlockers[0].title", "\"Open the port of the test server\"", "null")
        check(report, "reportedAt", "\"2026-12-16T16:30:00Z\"", "\"yesterday\"")
        check(report, "tasks[0].spentMinutes", "\"spentMinutes\": 120", "\"spentMinutes\": -120", "\"spentMinutes\": 600001", "\"spentMinutes\": \"120\"")
        check(report, "tasks[1].status", "\"done\"", "true")
        check(report, "tasks[1].doneOn", "\"doneOn\": \"2026-12-15\"", "\"doneOn\": \"2026-13-15\"")
        check(report, "proposals[0].estimatedMinutes", "\"estimatedMinutes\": 45", "\"estimatedMinutes\": 600001")
    }

    /** exchange-contract R10: what a browser opens as a page, and nothing that hides where it leads. */
    @Test
    fun onlyAnAddressOfTheWebIsAccepted() {
        fun read(address: String) = ExchangeCodec.decodePack(pack.replace("https://jira.example.org/browse/OPS-12", address)).tasks[2].workItem?.address
        for (address in listOf(
            "https://example.org", "http://localhost:8140/issues/3", "http://my_server/issues/3", "https://[2001:db8::1]:8443/issues/3",
            "https://example.org/?q=a%20b&s=(x)#note_12", "https://example.org/@robin/web",
        )) assertEquals(address, read(address))
        for (address in listOf(
            "javascript:alert(1)", "file:///etc/hosts", "ftp://example.org/", "intent://x#Intent;end", "example.org/issues/3", "//example.org/",
            "https://", "https:///issues/3", "https://example.org:port/", "HTTPS://example.org/", " https://example.org/",
            "https://robin@example.org/", "https://robin:pass@example.org/", "https://example.org@example.net/",
            "https://example.org\\\\@example.net/", "https://example.org/a b", "https://example.org/\\n", "https://exämple.org/",
            "https://example.org/<b>", "https://example.org/\\\"onclick=",
        )) {
            val refusal = refusal { read(address) }
            assertEquals(Reason.WRONG_VALUE to "tasks[2].workItem.address", refusal.reason to refusal.path, address)
        }
    }

    /** exchange-contract R11: a `uid` twice, a task that the file does not hold, a task that waits for itself. */
    @Test
    fun aWrongLinkIsRefused() {
        fun check(path: String, refusal: ExchangeException) = assertEquals(Reason.WRONG_LINK to path, refusal.reason to refusal.path)
        check("tasks[2].uid", refusal(pack, "\"uid\": \"ops:OPS#OPS-12\"", "\"uid\": \"web:harbour/web#73\""))
        check("tasks[1].parentUid", refusal(pack, "\"parentUid\": \"web:harbour/web#73\"", "\"parentUid\": \"gone\""))
        check("tasks", refusal(pack, "\"parentUid\": \"web:harbour/web#73\"", "\"parentUid\": \"web:harbour/web#74\""))
        check("dependencies[0].taskUid", refusal(pack, "\"taskUid\": \"lib:harbour/lib#73\"", "\"taskUid\": \"gone\""))
        check("dependencies[0].blockerUid", refusal(pack, "\"blockerUid\": \"web:harbour/web#73\"", "\"blockerUid\": \"gone\""))
        check("dependencies", refusal(pack, "\"blockerUid\": \"web:harbour/web#73\"", "\"blockerUid\": \"lib:harbour/lib#73\""))
        check("externalBlockers[0].taskUid", refusal(pack, "\"taskUid\": \"ops:OPS#OPS-12\"", "\"taskUid\": \"gone\""))

        fun task(uid: String, parent: String) = """{"uid": "$uid", "title": "", "parentUid": "$parent"}"""
        fun wait(task: String, blocker: String) = """{"taskUid": "$task", "blockerUid": "$blocker"}"""
        val four = "abcd".toList().joinToString { """{"uid": "$it", "title": ""}""" }
        check("tasks", refusal { ExchangeCodec.decodePack(packOf(listOf(task("a", "c"), task("b", "a"), task("c", "b")).joinToString())) })
        check("dependencies", refusal { ExchangeCodec.decodePack(packOf(four, listOf(wait("a", "b"), wait("b", "c"), wait("c", "a"), wait("d", "a")).joinToString())) })
        check("dependencies[1]", refusal { ExchangeCodec.decodePack(packOf(four, listOf(wait("a", "b"), wait("a", "b")).joinToString())) })
        // Two ways to the same task are not a cycle.
        ExchangeCodec.decodePack(packOf(four, listOf(wait("a", "b"), wait("a", "c"), wait("b", "d"), wait("c", "d")).joinToString()))

        val subtask = "b4ee5162-63ef-4570-b4dc-aa2ac48dc299"
        val proposal = "3c95fb6a-fc16-4e7d-8cad-198308cd04be"
        val received = "3334bc11-c650-4add-9d0d-feffafe40525"
        check("newSubtasks[0].uid", refusal(report, subtask, received))
        check("proposals[0].uid", refusal(report, proposal, received))
        check("newSubtasks[0].parentUid", refusal(report, "\"parentUid\": \"$received\"", "\"parentUid\": \"$proposal\""))
        check("newSubtasks", refusal(report, "\"parentUid\": \"$received\"", "\"parentUid\": \"$subtask\""))
    }

    /** exchange-contract R12: a sentence for each reason, with the place; and no word of the file, wherever it is wrong. */
    @Test
    fun aRefusalSaysWhereAndRepeatsNothing() {
        fun said(old: String, new: String) = refusal(pack, old, new).message
        assertEquals("The file has more than 4194304 characters.", refusal { ExchangeCodec.decodePack(" ".repeat(4_194_305)) }.message)
        assertEquals("tasks[0].note has more than 500 characters.", said("Start with", "x".repeat(500)))
        assertEquals("tasks[0].title is missing.", said("\"Move the sign-in page to the new form\"", "null"))
        assertEquals("tasks[0].priority must be one of 0, 1, 2.", said("\"priority\": 0", "\"priority\": 3"))
        assertEquals("tasks[0].progressPercent must be a whole number from 0 to 100.", said("40", "140"))
        assertEquals("tasks[0].deadline must be a day, written YYYY-MM-DD.", said("2026-12-18", "tomorrow"))
        assertEquals("tasks[1].parentUid names a task that the file does not hold.", said("\"parentUid\": \"web", "\"parentUid\": \"gone"))
        assertEquals("tasks[2].uid is the uid of an earlier line.", said("ops:OPS#OPS-12", "web:harbour/web#73"))
        assertEquals("formatVersion is later than 1, the last version that this program reads: update the program.", said("\"formatVersion\": 1", "\"formatVersion\": 7"))

        val secret = "s3cret"
        for ((old, new) in listOf(
            "\"format\": \"kairos-team-pack\"" to "\"format\": \"$secret\"", "\"packId\": \"" to "\"packId\": \"$secret\\u0000",
            "\"exportedAt\": \"" to "\"exportedAt\": \"$secret", "\"team\": {" to "\"team\": \"$secret\", \"x\": {", "\"priority\": 0" to "\"priority\": \"$secret\"",
            "\"deadline\": \"" to "\"deadline\": \"$secret", "\"address\": \"" to "\"address\": \"$secret", "\"parentUid\": \"" to "\"parentUid\": \"$secret",
            "\"tasks\": [" to "\"tasks\": [$secret, ", "\"note\": \"" to "\"note\": \"$secret\" \"", "\"note\": \"" to "\"note\": \"${secret.repeat(100)}",
        )) {
            val refusal = refusal(pack, old, new)
            assertFalse(secret in refusal.toString() + refusal.path, refusal.toString())
            assertNull(refusal.cause)
        }
    }

    /** exchange-contract R12: what is not a pack, and a report given for a pack or the other way round. */
    @Test
    fun anotherFileIsRefused() {
        for (text in listOf("", " ", "null", "[]", "42", "Dear Sacha", "{}", """{"format": 1}""", """{"format": "kairos-export", "formatVersion": 2}""", pack.dropLast(1), "$pack}")) {
            val refusal = refusal { ExchangeCodec.decodePack(text) }
            assertEquals(Reason.NOT_AN_EXCHANGE to "The file is not a pack of work.", refusal.reason to refusal.message, text)
        }
        assertEquals("The file is a report of progress, not a pack of work.", refusal { ExchangeCodec.decodePack(report) }.message)
        assertEquals("The file is a pack of work, not a report of progress.", refusal { ExchangeCodec.decodeReport(pack) }.message)
    }

    /** exchange-contract R13: the rules of reading, applied to what a tool is about to write. */
    @Test
    fun aFileThatWouldBeRefusedIsNotWritten() {
        val good = ExchangeCodec.decodePack(pack)
        fun written(path: String, change: (PackTask) -> PackTask) =
            assertEquals(path, refusal { ExchangeCodec.encodePack(good.copy(tasks = listOf(change(good.tasks.first())) + good.tasks.drop(1))) }.path)
        written("tasks[0].note") { it.copy(note = "x".repeat(501)) }
        written("tasks[0].priority") { it.copy(priority = 3) }
        written("tasks[0].deadline") { it.copy(deadline = LocalDate(12026, 12, 18)) }
        written("tasks[0].workItem.address") { it.copy(workItem = WorkItemRef("73", address = "file:///etc/hosts")) }
        written("tasks[0].parentUid") { it.copy(parentUid = "gone") }
        written("tasks") { it.copy(parentUid = "web:harbour/web#74") }

        val done = ExchangeCodec.decodeReport(report)
        assertEquals("tasks[0].spentMinutes", refusal { ExchangeCodec.encodeReport(done.copy(tasks = listOf(ReportTask("a", spentMinutes = -1)))) }.path)
    }

    /** exchange-contract R14: what a page, a terminal, a spreadsheet or a tracker would interpret comes back untouched. */
    @Test
    fun aTextIsGivenAsItIs() {
        val good = ExchangeCodec.decodePack(pack)
        for (text in listOf(
            "<img src=x onerror=alert(1)>", "[here](javascript:alert(1))", "/close", "@all #12 !3", "=1+1", "a \"quote\", a \\ and a /", "  two  spaces  ",
            "two\nlines and a\ttab", "🚀 é", "null", Char(0x202E) + "gpj.exe", "a" + Char(0x1B) + "[2Jb",
        )) {
            val task = PackTask("a", title = text, description = text, taskType = text, note = text)
            val sent = good.copy(team = PackTeam("t", text, text), member = PackMember("m", text), tasks = listOf(task), dependencies = emptyList(), externalBlockers = listOf(ExternalBlocker("a", text, text)))
            assertEquals(sent, ExchangeCodec.decodePack(ExchangeCodec.encodePack(sent)))
        }
    }
}
