package com.skohscripts.wip.contract

import com.skohscripts.wip.contract.ExchangeException.Reason
import kotlinx.datetime.LocalDate
import kotlinx.serialization.json.Json
import kotlinx.serialization.json.JsonArray
import kotlinx.serialization.json.JsonElement
import kotlinx.serialization.json.JsonNull
import kotlinx.serialization.json.JsonObject
import kotlinx.serialization.json.JsonObjectBuilder
import kotlinx.serialization.json.JsonPrimitive
import kotlinx.serialization.json.addJsonObject
import kotlinx.serialization.json.buildJsonObject
import kotlinx.serialization.json.put
import kotlinx.serialization.json.putJsonArray
import kotlinx.serialization.json.putJsonObject
import kotlin.time.Instant

/**
 * Reads and writes the files that HERMES and Kairos exchange (docs/spec/exchange-contract.md). A file comes from someone
 * else: it is read whole or refused with an [ExchangeException].
 */
object ExchangeCodec {
    /** The version written, and the last one read (R8). */
    const val VERSION = 1

    /** The limits (R9); a length is a number of UTF-16 units. A tool checks the size of a file before it loads it. */
    const val MAX_CHARACTERS = 4_194_304
    const val MAX_LEVELS = 32
    const val MAX_VALUES = 200_000
    const val MAX_ENTRIES = 5_000
    const val MAX_IDENTIFIER = 255
    const val MAX_TEXT = 10_000
    const val MAX_LONG_TEXT = 1_048_576
    const val MAX_NOTE = 500
    const val MAX_ADDRESS = 2_000
    const val MAX_MINUTES = 600_000

    private const val PACK = "kairos-team-pack"
    private const val REPORT = "kairos-team-report"
    private val KINDS = mapOf(PACK to "a pack of work", REPORT to "a report of progress")
    private const val DONE = "done"
    private val PRIORITIES = listOf(0, 1, 2)
    private val POINTS = listOf(1, 2, 3, 5, 8, 13, 21)

    /** http or https, the host at once, a port, then the characters of RFC 3986: no user name, no space, ASCII only. */
    private val ADDRESS = Regex("https?://([A-Za-z0-9._-]+|\\[[0-9A-Fa-f:.]+\\])(:[0-9]{1,5})?([/?#][A-Za-z0-9._~:/?#\\[\\]@!$&'()*+,;=%-]*)?")

    /** Four spaces for each level, as Kairos writes its files (R7). */
    private val PRINTER = Json { prettyPrint = true }

    /** @throws ExchangeException when [text] is not a pack that can be read whole (R7 to R12) */
    fun decodePack(text: String): TeamPack {
        val file = open(text, PACK)
        val pack = TeamPack(
            packId = file["packId"].needed { identifier() },
            exportedAt = file["exportedAt"].needed { moment() },
            team = file["team"].let { PackTeam(it["uid"].needed { identifier() }, it["name"].text().orEmpty(), it["manager"].text().orEmpty()) },
            member = member(file["member"]),
            tasks = file["tasks"].needed {
                list { task ->
                    PackTask(
                        uid = task["uid"].needed { identifier() },
                        parentUid = task["parentUid"].identifier(),
                        title = task["title"].needed { text() },
                        description = task["description"].text(MAX_LONG_TEXT).orEmpty(),
                        priority = task["priority"].oneOf(PRIORITIES),
                        fibonacciPoints = task["fibonacciPoints"].oneOf(POINTS),
                        taskType = task["taskType"].text().orEmpty(),
                        deadline = task["deadline"].day(),
                        estimatedMinutes = task["estimatedMinutes"].estimate(),
                        progressPercent = task["progressPercent"].number(0..100),
                        note = task["note"].text(MAX_NOTE)?.ifEmpty { null },
                        workItem = task["workItem"].ifGiven {
                            WorkItemRef(
                                number = get("number").needed { identifier() },
                                tracker = get("tracker").identifier(),
                                project = get("project").identifier(),
                                address = get("address").address(),
                            )
                        },
                    )
                }
            },
            dependencies = file["dependencies"].list {
                PackDependency(it["taskUid"].needed { identifier() }, it["blockerUid"].needed { identifier() })
            }.orEmpty(),
            externalBlockers = file["externalBlockers"].list {
                ExternalBlocker(it["taskUid"].needed { identifier() }, it["title"].needed { text() }, it["assignee"].text()?.ifEmpty { null })
            }.orEmpty(),
            appVersion = file["appVersion"].text().orEmpty(),
        )
        checkLinks(pack)
        return pack
    }

    /** @throws ExchangeException when [text] is not a report that can be read whole (R7 to R12) */
    fun decodeReport(text: String): TeamReport {
        val file = open(text, REPORT)
        val report = TeamReport(
            reportedAt = file["reportedAt"].needed { moment() },
            teamUid = file["team"]["uid"].needed { identifier() },
            member = member(file["member"]),
            tasks = file["tasks"].needed {
                list { task ->
                    ReportTask(
                        uid = task["uid"].needed { identifier() },
                        done = task["status"].text() == DONE,
                        doneOn = task["doneOn"].day(),
                        startedOn = task["startedOn"].day(),
                        progressPercent = task["progressPercent"].number(0..100),
                        spentMinutes = task["spentMinutes"].number(0..MAX_MINUTES),
                        note = task["note"].text(MAX_NOTE)?.ifEmpty { null },
                    )
                }
            },
            newSubtasks = file["newSubtasks"].list { task ->
                ReportSubtask(
                    uid = task["uid"].needed { identifier() },
                    parentUid = task["parentUid"].needed { identifier() },
                    title = task["title"].needed { text() },
                    done = task["status"].text() == DONE,
                )
            }.orEmpty(),
            proposals = file["proposals"].list { task ->
                ReportProposal(
                    uid = task["uid"].needed { identifier() },
                    title = task["title"].needed { text() },
                    description = task["description"].text(MAX_LONG_TEXT).orEmpty(),
                    estimatedMinutes = task["estimatedMinutes"].estimate(),
                    taskType = task["taskType"].text().orEmpty(),
                )
            }.orEmpty(),
            appVersion = file["appVersion"].text().orEmpty(),
        )
        checkLinks(report)
        return report
    }

    /**
     * The file of [pack], read back before it is given: what the other tool would refuse is never written (R13).
     * @throws ExchangeException when it would be refused
     */
    fun encodePack(pack: TeamPack): String = write(PACK, pack.appVersion) {
        put("packId", pack.packId)
        put("exportedAt", pack.exportedAt.toString())
        putJsonObject("team") {
            put("uid", pack.team.uid)
            put("name", pack.team.name)
            put("manager", pack.team.manager)
        }
        member(pack.member)
        list("tasks", pack.tasks) { task ->
            put("uid", task.uid)
            given("parentUid", task.parentUid)
            put("title", task.title)
            given("description", task.description)
            given("priority", task.priority)
            given("fibonacciPoints", task.fibonacciPoints)
            given("taskType", task.taskType)
            given("deadline", task.deadline?.toString())
            given("estimatedMinutes", task.estimatedMinutes)
            given("progressPercent", task.progressPercent)
            given("note", task.note)
            task.workItem?.let { item ->
                putJsonObject("workItem") {
                    given("tracker", item.tracker)
                    given("project", item.project)
                    put("number", item.number)
                    given("address", item.address)
                }
            }
        }
        list("dependencies", pack.dependencies) {
            put("taskUid", it.taskUid)
            put("blockerUid", it.blockerUid)
        }
        list("externalBlockers", pack.externalBlockers) {
            put("taskUid", it.taskUid)
            put("title", it.title)
            given("assignee", it.assignee)
        }
    }.also { decodePack(it) }

    /**
     * The file of [report], read back before it is given (R13).
     * @throws ExchangeException when it would be refused
     */
    fun encodeReport(report: TeamReport): String = write(REPORT, report.appVersion) {
        put("reportedAt", report.reportedAt.toString())
        putJsonObject("team") { put("uid", report.teamUid) }
        member(report.member)
        list("tasks", report.tasks) { task ->
            put("uid", task.uid)
            put("status", status(task.done))
            given("doneOn", task.doneOn?.toString())
            given("startedOn", task.startedOn?.toString())
            given("progressPercent", task.progressPercent)
            given("spentMinutes", task.spentMinutes)
            given("note", task.note)
        }
        list("newSubtasks", report.newSubtasks) { task ->
            put("uid", task.uid)
            put("parentUid", task.parentUid)
            put("title", task.title)
            put("status", status(task.done))
        }
        // Left out when there is none, as Kairos does: a report without proposals is the one of before 3.9.0.
        if (report.proposals.isNotEmpty()) list("proposals", report.proposals) { task ->
            put("uid", task.uid)
            put("title", task.title)
            given("description", task.description)
            given("estimatedMinutes", task.estimatedMinutes)
            given("taskType", task.taskType)
        }
    }.also { decodeReport(it) }

    /** The file as an object of the right [format] and version (R8, R9, R12). */
    private fun open(raw: String, format: String): Node {
        if (raw.length > MAX_CHARACTERS) refuse(Reason.TOO_LARGE, "", "has more than $MAX_CHARACTERS characters", MAX_CHARACTERS)
        // Windows Notepad starts a file with a byte order mark.
        val text = raw.removePrefix("\uFEFF")
        checkShape(text)
        // The parser quotes the file in its message, which is dropped.
        val json = try { Json.parseToJsonElement(text) } catch (_: Exception) { null }
        val file = json as? JsonObject
        val found = (file?.get("format") as? JsonPrimitive)?.takeIf { it.isString }?.content
        if (found != format) {
            refuse(Reason.NOT_AN_EXCHANGE, "", KINDS[found]?.let { "is $it, not ${KINDS[format]}" } ?: "is not ${KINDS[format]}")
        }
        val root = Node(file, "")
        if ((root["formatVersion"].number(1..Int.MAX_VALUE) ?: 1) > VERSION) {
            refuse(Reason.TOO_NEW, "formatVersion", "is later than $VERSION, the last version that this program reads: update the program", VERSION)
        }
        return root
    }

    /** Depth and number of values, checked before the parser: it goes down one call for each list and keeps every value. */
    private fun checkShape(text: String) {
        var level = 0
        var values = 0
        var quoted = false
        var index = 0
        while (index < text.length) {
            when (text[index]) {
                '\\' -> if (quoted) index++
                '"' -> quoted = !quoted
                '{', '[' -> if (!quoted) { level++; values++ }
                '}', ']' -> if (!quoted) level--
                ',' -> if (!quoted) values++
            }
            if (level > MAX_LEVELS) refuse(Reason.TOO_LARGE, "", "has more than $MAX_LEVELS levels of objects and lists", MAX_LEVELS)
            if (values > MAX_VALUES) refuse(Reason.TOO_LARGE, "", "has more than $MAX_VALUES values", MAX_VALUES)
            index++
        }
    }

    private fun member(node: Node) = PackMember(node["uid"].needed { identifier() }, node["name"].text().orEmpty())

    /** A value of the file and its place; [value] is `null` for a field that is left out, or `null`. */
    private class Node(private val value: JsonElement?, private val path: String) {
        operator fun get(name: String): Node {
            val fields = value ?: wrong("is missing")
            if (fields !is JsonObject) wrong("must be an object")
            return Node(fields[name].takeIf { it != JsonNull }, if (path.isEmpty()) name else "$path.$name")
        }

        fun <T : Any> needed(read: Node.() -> T?): T = read() ?: wrong("is missing")

        fun <T : Any> ifGiven(read: Node.() -> T): T? = if (value == null) null else read()

        fun <T> list(read: (Node) -> T): List<T>? {
            if (value == null) return null
            if (value !is JsonArray) wrong("must be a list")
            if (value.size > MAX_ENTRIES) refuse(Reason.TOO_LARGE, path, "has more than $MAX_ENTRIES entries", MAX_ENTRIES)
            return value.mapIndexed { index, line -> read(Node(line.takeIf { it != JsonNull }, "$path[$index]")) }
        }

        /** The text as the file has it, never interpreted (R14). */
        fun text(limit: Int = MAX_TEXT): String? {
            if (value == null) return null
            if (value !is JsonPrimitive || !value.isString) wrong("must be a text")
            if (value.content.length > limit) refuse(Reason.TOO_LARGE, path, "has more than $limit characters", limit)
            return value.content
        }

        fun identifier(): String? = text(MAX_IDENTIFIER)?.also { text ->
            if (text.isBlank() || text.any { it.isISOControl() }) wrong("must be a text that is not blank and has no control character")
        }

        fun number(range: IntRange): Int? =
            if (value == null) null else whole()?.takeIf { it in range } ?: wrong("must be a whole number from ${range.first} to ${range.last}")

        fun oneOf(values: List<Int>): Int? =
            if (value == null) null else whole()?.takeIf { it in values } ?: wrong("must be one of ${values.joinToString()}")

        fun estimate(): Int? = number(0..MAX_MINUTES)?.takeIf { it > 0 }

        fun day(): LocalDate? = text()?.let { dated(it, LocalDate.Formats.ISO::parseOrNull) ?: wrong("must be a day, written YYYY-MM-DD") }

        fun moment(): Instant? =
            text()?.let { dated(it, Instant::parseOrNull) ?: wrong("must be a date, a time and its offset, such as 2026-12-14T08:00:00Z") }

        fun address(): String? = text(MAX_ADDRESS)?.ifEmpty { null }?.also {
            if (!ADDRESS.matches(it)) wrong("must be an address that starts with http:// or https://, without a user name")
        }

        private fun whole(): Int? = (value as? JsonPrimitive)?.takeIf { !it.isString }?.content?.let { text ->
            // Kotlin also reads +1 and 01, which are not JSON.
            text.toIntOrNull()?.takeIf { it.toString() == text }
        }

        /** ISO 8601 puts a sign before a year that has not four digits: no tool shows such a year. */
        private fun <T> dated(text: String, parse: (String) -> T?): T? = if (text.firstOrNull() in '0'..'9') parse(text) else null

        private fun wrong(problem: String): Nothing = refuse(Reason.WRONG_VALUE, path, problem)
    }

    private fun checkLinks(pack: TeamPack) {
        val uids = HashSet<String>()
        pack.tasks.forEachIndexed { index, task -> checkNew(uids, task.uid, "tasks[$index].uid") }
        pack.tasks.forEachIndexed { index, task -> task.parentUid?.let { checkKnown(uids, it, "tasks[$index].parentUid") } }
        checkNoCycle("tasks", pack.tasks.mapNotNull { task -> task.parentUid?.let { task.uid to it } })
        val links = HashSet<PackDependency>()
        pack.dependencies.forEachIndexed { index, link ->
            checkKnown(uids, link.taskUid, "dependencies[$index].taskUid")
            checkKnown(uids, link.blockerUid, "dependencies[$index].blockerUid")
            if (!links.add(link)) refuse(Reason.WRONG_LINK, "dependencies[$index]", "is listed twice")
        }
        checkNoCycle("dependencies", pack.dependencies.map { it.taskUid to it.blockerUid })
        pack.externalBlockers.forEachIndexed { index, blocker -> checkKnown(uids, blocker.taskUid, "externalBlockers[$index].taskUid") }
    }

    private fun checkLinks(report: TeamReport) {
        val uids = HashSet<String>()
        report.tasks.forEachIndexed { index, task -> checkNew(uids, task.uid, "tasks[$index].uid") }
        report.newSubtasks.forEachIndexed { index, task -> checkNew(uids, task.uid, "newSubtasks[$index].uid") }
        report.newSubtasks.forEachIndexed { index, task -> checkKnown(uids, task.parentUid, "newSubtasks[$index].parentUid") }
        checkNoCycle("newSubtasks", report.newSubtasks.map { it.uid to it.parentUid })
        // After the parents: a subtask is never under a proposal.
        report.proposals.forEachIndexed { index, task -> checkNew(uids, task.uid, "proposals[$index].uid") }
    }

    private fun checkNew(uids: MutableSet<String>, uid: String, path: String) {
        if (!uids.add(uid)) refuse(Reason.WRONG_LINK, path, "is the uid of an earlier line")
    }

    private fun checkKnown(uids: Set<String>, uid: String, path: String) {
        if (uid !in uids) refuse(Reason.WRONG_LINK, path, "names a task that the file does not hold")
    }

    /** [links]: a task and the one it leads to. The tasks that lead nowhere are taken away, again and again: a cycle stays. */
    private fun checkNoCycle(path: String, links: List<Pair<String, String>>) {
        val left = links.groupingBy { it.first }.eachCount().toMutableMap()
        val sources = links.groupBy({ it.second }, { it.first })
        val free = ArrayDeque(sources.keys.filter { it !in left })
        var taken = 0
        while (free.isNotEmpty()) {
            for (task in sources[free.removeLast()].orEmpty()) {
                taken++
                val count = left.getValue(task) - 1
                left[task] = count
                if (count == 0) free += task
            }
        }
        if (taken < links.size) refuse(Reason.WRONG_LINK, path, "has a cycle, a task that leads back to itself")
    }

    private fun write(format: String, appVersion: String, fields: JsonObjectBuilder.() -> Unit): String {
        val file = buildJsonObject {
            put("format", format)
            put("formatVersion", VERSION)
            put("appVersion", appVersion)
            fields()
        }
        return PRINTER.encodeToString(JsonElement.serializer(), file)
    }

    private fun JsonObjectBuilder.member(member: PackMember) = putJsonObject("member") {
        put("uid", member.uid)
        put("name", member.name)
    }

    private fun <T> JsonObjectBuilder.list(name: String, lines: List<T>, fields: JsonObjectBuilder.(T) -> Unit) =
        putJsonArray(name) { lines.forEach { line -> addJsonObject { fields(line) } } }

    /** A field without a value is left out, as Kairos does. */
    private fun JsonObjectBuilder.given(name: String, value: String?) {
        if (!value.isNullOrEmpty()) put(name, value)
    }

    private fun JsonObjectBuilder.given(name: String, value: Int?) {
        if (value != null) put(name, value)
    }

    private fun status(done: Boolean) = if (done) DONE else "todo"

    private fun refuse(reason: Reason, path: String, problem: String, limit: Int? = null): Nothing =
        throw ExchangeException(reason, path, limit, "${path.ifEmpty { "The file" }} $problem.")
}

/**
 * Why a file is refused (R12): the place in it, such as `tasks[3].deadline`, empty for the whole file, and the limit that it
 * passes. Neither they nor the sentence repeat what the file holds.
 */
class ExchangeException(val reason: Reason, val path: String, val limit: Int?, message: String) : Exception(message) {
    enum class Reason {
        /** Not JSON, or another format. */
        NOT_AN_EXCHANGE,

        /** Written in a later version of the format. */
        TOO_NEW,

        /** Over a limit of size, depth, entries or length. */
        TOO_LARGE,

        /** A field that is missing, or a value of another type, range or form. */
        WRONG_VALUE,

        /** A `uid` twice, a task that the file does not hold, a cycle. */
        WRONG_LINK,
    }
}
