package com.skohscripts.wip.contract

import kotlinx.datetime.LocalDate
import kotlin.time.Instant

/** The work of one person (exchange-contract R1): [tasks] is in the order in which the sender asks for them. */
data class TeamPack(
    val packId: String,
    val exportedAt: Instant,
    val team: PackTeam,
    val member: PackMember,
    val tasks: List<PackTask>,
    val dependencies: List<PackDependency> = emptyList(),
    val externalBlockers: List<ExternalBlocker> = emptyList(),
    /** The program that wrote the file; no rule reads it. */
    val appVersion: String = "",
)

/** The sender, for good by its [uid]; [manager] is the name of the person who steers. */
data class PackTeam(val uid: String, val name: String = "", val manager: String = "")

/** The person who does the work, as the sender names them. */
data class PackMember(val uid: String, val name: String = "")

/** A task of a pack, recognised by its [uid] alone, whatever happens to its [workItem]. */
data class PackTask(
    val uid: String,
    val parentUid: String? = null,
    val title: String,
    val description: String = "",
    val priority: Int? = null,
    val fibonacciPoints: Int? = null,
    val taskType: String = "",
    val deadline: LocalDate? = null,
    val estimatedMinutes: Int? = null,
    val progressPercent: Int? = null,
    val note: String? = null,
    val workItem: WorkItemRef? = null,
)

/** The work item behind a task (R4), to show and to open: [number] is a number or a key, `73` or `ABC-12`. */
data class WorkItemRef(val number: String, val tracker: String? = null, val project: String? = null, val address: String? = null) {
    /** What people read: `wip#73`, `#73` when the tracker is not named, or the key itself. */
    val name: String get() = if (number.all { it in '0'..'9' }) "${tracker.orEmpty()}#$number" else number
}

/** The task [taskUid] waits for the task [blockerUid], both in the pack. */
data class PackDependency(val taskUid: String, val blockerUid: String)

/** The task [taskUid] waits for one outside the pack, known by its [title] and by who has it. */
data class ExternalBlocker(val taskUid: String, val title: String, val assignee: String? = null)

/** The progress of one person (R2), for the sender [teamUid]. */
data class TeamReport(
    val reportedAt: Instant,
    val teamUid: String,
    val member: PackMember,
    val tasks: List<ReportTask>,
    val newSubtasks: List<ReportSubtask> = emptyList(),
    val proposals: List<ReportProposal> = emptyList(),
    /** The program that wrote the file; no rule reads it. */
    val appVersion: String = "",
)

/** The progress on a task received; what is `null` is not said, which is neither zero nor empty. */
data class ReportTask(
    val uid: String,
    val done: Boolean = false,
    val doneOn: LocalDate? = null,
    val startedOn: LocalDate? = null,
    val progressPercent: Int? = null,
    /** All the time spent so far; `null` when the person does not share it (R5). */
    val spentMinutes: Int? = null,
    val note: String? = null,
)

/** A subtask that the person added under a task received, or under another new subtask. */
data class ReportSubtask(val uid: String, val parentUid: String, val title: String, val done: Boolean = false)

/** A task that the person proposes. */
data class ReportProposal(
    val uid: String,
    val title: String,
    val description: String = "",
    val estimatedMinutes: Int? = null,
    val taskType: String = "",
)

/**
 * What a file tells about people to whoever holds it (R6). A tool has a sentence for each entry, in a `when` without
 * `else`: with an entry more, it no longer compiles until it says it.
 */
enum class Disclosure {
    /** The name of the person, or of the one who steers. */
    NAMES,

    /** The name of a colleague who has a task that one waits for. */
    COLLEAGUES,
    DESCRIPTIONS,
    NOTES,

    /** The work items behind the tasks: their tracker, their project, their address. */
    WORK_ITEMS,

    /** Which tasks are done, when, and how far the others are. */
    PROGRESS,
    TIME_SPENT,

    /** Subtasks and tasks that the person thought of. */
    OWN_TASKS,
}

/** What this pack tells about people (R6). Titles, days and estimates are about the work: every pack has them. */
fun TeamPack.disclosures(): Set<Disclosure> = buildSet {
    if (member.name.isNotEmpty() || team.manager.isNotEmpty()) add(Disclosure.NAMES)
    if (externalBlockers.any { it.assignee != null }) add(Disclosure.COLLEAGUES)
    if (tasks.any { it.description.isNotEmpty() }) add(Disclosure.DESCRIPTIONS)
    if (tasks.any { it.note != null }) add(Disclosure.NOTES)
    if (tasks.any { it.workItem != null }) add(Disclosure.WORK_ITEMS)
    if (tasks.any { it.progressPercent != null }) add(Disclosure.PROGRESS)
}

/** What this report tells about people (R6). */
fun TeamReport.disclosures(): Set<Disclosure> = buildSet {
    if (member.name.isNotEmpty()) add(Disclosure.NAMES)
    if (proposals.any { it.description.isNotEmpty() }) add(Disclosure.DESCRIPTIONS)
    if (tasks.any { it.note != null }) add(Disclosure.NOTES)
    if (tasks.isNotEmpty()) add(Disclosure.PROGRESS)
    if (tasks.any { it.spentMinutes != null }) add(Disclosure.TIME_SPENT)
    if (newSubtasks.isNotEmpty() || proposals.isNotEmpty()) add(Disclosure.OWN_TASKS)
}
