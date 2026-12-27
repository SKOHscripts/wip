# Exchange contract between HERMES and Kairos

_Role: the two files that HERMES and Kairos exchange, the pack of work and the report of progress: their fields, their
limits, their versions and what each tool does with them, with the code that reads and writes them, in one shared
Kotlin Multiplatform module, `contract`. Files covered: `kotlin/contract/build.gradle.kts`,
`kotlin/contract/src/commonMain/kotlin/com/skohscripts/wip/contract/ExchangeModels.kt`,
`kotlin/contract/src/commonMain/kotlin/com/skohscripts/wip/contract/ExchangeCodec.kt`, and the example files of
`kotlin/contract/examples/`. Tests:
`kotlin/contract/src/commonTest/kotlin/com/skohscripts/wip/contract/PackTest.kt`,
`kotlin/contract/src/commonTest/kotlin/com/skohscripts/wip/contract/ReportTest.kt`,
`kotlin/contract/src/commonTest/kotlin/com/skohscripts/wip/contract/KairosFilesTest.kt`,
`kotlin/contract/src/commonTest/kotlin/com/skohscripts/wip/contract/UntrustedFileTest.kt`._

Status: implemented on 2026-12-27. Ticket: [#25](https://github.com/SKOHscripts/wip/issues/25).

## 1. Business need

### Problem and goal

HERMES knows what a team should do next. The person who does the work has a day of their own, in Kairos if they want
one. Decision 0007 of HERMES settles how the two meet: HERMES gives a person their work as a file, a **pack**, and
their Kairos gives back their progress as another file, a **report**. Each file leaves with the agreement of the person
who sends it, and neither tool needs the other.

Kairos has exchanged such files between the person who steers a team and its members since 3.1.0 (2026-10-02), and
people keep them. Goal: one public contract, with the code that reads and writes it, compiled by both tools. **The
format of Kairos is good enough: the contract is that format, in its version 1, named, bounded and tested.** It gains
two things, which a Kairos of today ignores or reads: the work item behind a task (R4), and a report that does not tell
the time spent (R5).

### Users and roles

- **The person who steers** sends packs and reads reports, in HERMES or in the Team space of Kairos: "the sender" below.
- **The person who does the work** receives packs, and sends reports when they choose.
- **Whoever holds a file** can read it: a colleague, a mail server, a shared folder.
- **HERMES and Kairos** read and write the files through the module. **Another tool** can do it from this spec and the
  example files.

### Requirements

- **R1. The pack.** When a tool sends a person their work, the file is a pack: who sends it, whom it is for, the tasks
  in the order in which the sender asks for them, the dependencies between these tasks and, for a task that waits for
  one outside the pack, the title of that one. The table "The pack" gives its fields.
- **R2. The report.** When a person sends back their progress, the file is a report: whom it is from, which sender it
  answers and, for each task received, its state, its days, its progress and a note; then the subtasks that the person
  added and the tasks they propose. The table "The report" gives its fields. What a report leaves out is not said: it
  is neither zero nor empty.
- **R3. One owner for each field.** A pack has no field for what the person decides (the state, the days of work, the
  time spent). A report has none, on a task received, for what the sender decides (the title, the description, the
  priority, the points, the type, the deadline, the estimate, the dependencies). The two tables are the whole of the
  files: the module writes no other field.
- **R4. The work item.** When a task comes from a tracker, the pack can name its work item: the tracker, the project,
  the number and the address. The module gives the name that people read: `wip#73`, `#73` when the tracker is not
  named, or the key itself for a number such as `ABC-12`. This is for showing and opening: a task is recognised by its
  `uid` alone, which it keeps when its work item moves to another project or another tracker.
- **R5. The time spent belongs to the person.** When the person does not share it, the report has no `spentMinutes`,
  and the module gives "not said", never 0.
- **R6. What a file tells.** When a tool is about to send a file, the module lists what this very file tells about
  people, so that the tool says it in its own words: their names, the names of colleagues, descriptions, notes, the work
  items behind the tasks, progress, time spent, tasks of the person's own. It does not look into the identifiers: a tool
  that puts a project or a name in a `uid` says it itself.
- **R7. The files of Kairos.** When a file comes from any Kairos since 3.1.0 and stays within the limits (R9), it is
  read, with nothing lost; written again, it is the same file, byte for byte. So are read a file that starts with a byte
  order mark, a file without `formatVersion`, a child task listed before its parent, and an empty title.
- **R8. Versions.** This is version 1, and a file that gives no version is of version 1. A file of a later version is
  refused, whatever else it holds. A field that this spec does not name is ignored, at any level. A `status` other
  than `done` means that the task is not done. Any other value that the tables do not allow is refused (R10).
- **R9. Limits.** When a file passes a limit of the table "Limits", it is refused. Its size, its depth and the number of
  its values are checked before anything in it is read.
- **R10. Values.** When a needed field is missing, or a value does not have the type, the range or the form that the
  tables give, the file is refused.
- **R11. Links.** When two lines have the same `uid`, when a line names a task that the file does not hold, when a
  dependency is listed twice, or when a task is its own ancestor or waits for itself, directly or through others, the
  file is refused.
- **R12. Refusals.** A file is read whole or not at all. When it is refused, the module gives a reason among five, the
  place in the file, the limit if there is one, and a sentence in English that says what is wrong. None of them repeats
  what the file holds.
- **R13. Writing.** When a tool writes a file, the module applies the rules of reading to it: a file that the other
  tool would refuse is never written.
- **R14. Texts.** A text is plain text. The module gives it exactly as the file has it, even when it looks like markup,
  a link or a command of a tracker.

### Business rules and data

#### The pack

`format` is `kairos-team-pack`. The forms ("identifier", "text", "day"…) are those of the table "Limits". A field that
is `null` is a field left out. "Needed" says whether the file is refused without it.

| Field | Form | Needed | What it says |
|---|---|---|---|
| `format` | `kairos-team-pack` | yes | what the file is |
| `formatVersion` | whole number | no | the version of the format: 1 when left out (R8) |
| `appVersion` | text | no | the program that wrote the file; no rule reads it |
| `packId` | identifier | yes | this very pack |
| `exportedAt` | moment | yes | when it was written |
| `team.uid` | identifier | yes | the sender, for good: one for each team or product |
| `team.name`, `team.manager` | text | no | the name of the team or product, the name of the person who steers |
| `member.uid` | identifier | yes | the person whom the pack is for, for good |
| `member.name` | text | no | their name |
| `tasks` | list | yes | their work, in the order in which the sender asks for it; empty when nothing is left |
| `tasks[].uid` | identifier | yes | the task, for good |
| `tasks[].parentUid` | `uid` of a task of the pack | no | the task that it is a part of |
| `tasks[].title` | text | yes | the title, which may be empty |
| `tasks[].description` | long text | no | the description |
| `tasks[].priority` | 0, 1 or 2 | no | the priority, 0 the most urgent |
| `tasks[].fibonacciPoints` | 1, 2, 3, 5, 8, 13 or 21 | no | the size in points |
| `tasks[].taskType` | text | no | the kind of work, in the sender's words |
| `tasks[].deadline` | day | no | the day it is due |
| `tasks[].estimatedMinutes` | minutes | no | the estimate; 0 is none |
| `tasks[].progressPercent` | 0 to 100 | no | the progress that the sender knows |
| `tasks[].note` | note | no | a word from the person who steers |
| `tasks[].workItem.tracker` | identifier | no | the short name of its tracker, the one that the sender's pages show |
| `tasks[].workItem.project` | identifier | no | its project, as the tracker writes it: `group/project`, `owner/repository`, `ABC` |
| `tasks[].workItem.number` | identifier | yes, in a `workItem` | the number or the key of the work item, as text: `73`, `ABC-12` |
| `tasks[].workItem.address` | address | no | the page of the work item |
| `dependencies[].taskUid`, `dependencies[].blockerUid` | `uid` of two tasks of the pack | yes | the first task waits for the second |
| `externalBlockers[].taskUid` | `uid` of a task of the pack | yes | a task that waits for one outside the pack |
| `externalBlockers[].title` | text | yes | the title of the one outside |
| `externalBlockers[].assignee` | text | no | the name of the person who has it |

#### The report

`format` is `kairos-team-report`; `formatVersion` and `appVersion` are those of the pack.

| Field | Form | Needed | What it says |
|---|---|---|---|
| `reportedAt` | moment | yes | when it was written |
| `team.uid` | identifier | yes | the `team.uid` of the packs it answers |
| `member.uid`, `member.name` | identifier, text | `uid` | the person, as the packs name them |
| `tasks` | list | yes | the tasks received that the person still has |
| `tasks[].uid` | identifier | yes | the `uid` that the pack gave |
| `tasks[].status` | `done`, or `todo` | no | whether the task is done (R8) |
| `tasks[].doneOn` | day | no | the day it was finished; for a task done without it, the day of the report |
| `tasks[].startedOn` | day | no | the day it was begun |
| `tasks[].progressPercent` | 0 to 100 | no | the progress; 100 does not mean done, `status` does |
| `tasks[].spentMinutes` | minutes | no | all the time spent on the task so far (R5) |
| `tasks[].note` | note | no | a word from the person |
| `newSubtasks[].uid` | identifier | yes | a subtask that the person added, for good |
| `newSubtasks[].parentUid` | `uid` of a task or of a new subtask of the report | yes | the task that it is a part of |
| `newSubtasks[].title`, `newSubtasks[].status` | text, as above | `title` | its title, whether it is done |
| `proposals[].uid` | identifier | yes | a task that the person proposes, for good |
| `proposals[].title`, `proposals[].description`, `proposals[].estimatedMinutes`, `proposals[].taskType` | as in the pack | `title` | the task proposed |

#### Limits

Lengths are counted in UTF-16 units, as Kotlin does: an emoji often counts for two.

| Form | Limit |
|---|---|
| The file | 4,194,304 characters; 32 levels of objects and lists; 200,000 values, counted by the commas, the opening brackets and the opening braces that are not in a text; fields to ignore included |
| A list | 5,000 entries |
| An identifier | a text of 1 to 255 characters, not blank, without a control character |
| A text | 10,000 characters |
| A long text | 1,048,576 characters |
| A note | 500 characters |
| A day | `YYYY-MM-DD`, a day that exists |
| A moment | a date, a time and its offset from UTC, as ISO 8601 writes them: `2026-12-14T08:00:00Z`; a year of four digits |
| Minutes | a whole number from 0 to 600,000, which is 10,000 hours |
| An address | 2,000 characters of those that RFC 3986 allows; `http://` or `https://`, then the host at once: no user name, no password |

A number is a JSON number, without quotes and without decimals.

#### What raises the version

A new field that a reader can ignore without being misled keeps version 1: `note`, `proposals` (Kairos 3.9.0) and
`workItem` came that way. Anything else raises it: a field that goes, changes its name, its meaning or its unit, a new
needed field, a new value in a closed list (`priority`, `fibonacciPoints`, `status`), a limit that moves. A module that
reads version N reads every version before it, and keeps their example files in its tests.

#### What each tool does with a file

The module reads and writes files; it changes nobody's data. These rules bind the tool that receives one. The tests
named are those of Kairos, where most of these rules already live; "to come" is work for the connectors.

1. **Nothing without agreement.** The tool shows what the file would change, then waits for the person's agreement. It
   applies all of it or nothing (`TeamExchangeTest.previewWritesNothingAndReceiveCreatesPersonalTasks`,
   `TeamExchangeTest.receivePackIsAtomic`).
2. **A line is recognised by its `uid`**, among those of the same `team.uid`; never by its title, its number or its
   address. The same pack received twice changes nothing (`PackMergeTest.matchingIsByUidAndOriginTeam`,
   `TeamExchangeTest.receivingTwiceTheSamePackCreatesNoDuplicate`).
3. **A pack is the whole of the person's work for this sender.** A task received before and absent from the new pack is
   marked as withdrawn, never deleted, and comes back if a later pack has it. An empty pack withdraws them all
   (`PackMergeTest.removedTasksAreFlaggedNotDeleted`, `PackMergeTest.aRemovedTaskReceivedAgainIsRestored`,
   `TeamExchangeTest.anEmptyPackIsPreparedAndMarksEveryReceivedTaskAsRemoved`).
4. **A new pack replaces the sender's fields and never touches the person's.** Replaced, and emptied when the pack
   leaves them out: the title, the description, the priority, the points, the type, the deadline, the estimate, the
   parent, the note, the work item, and the dependencies between tasks of this sender. Never touched: the state, the
   progress, the time spent, the hours and days that the person planned, their notes, and the dependencies with tasks
   of their own. The `progressPercent` of a pack counts only when the task is new to the person
   (`PackMergeTest.anUpdateOverwritesTheManagersFieldsAndKeepsTheMembers`,
   `PackMergeTest.theDependenciesOfThePackReplaceThoseBetweenReceivedTasksAndKeepTheMembers`).
5. **A report changes only what it says.** A task that it does not list stays as it is. The time spent is a total, which
   replaces the one before: two reports are never added up. Without `progressPercent`, `startedOn` or `spentMinutes`,
   what the sender knew stays; of two first days, the earlier one stays. A note left out is a note withdrawn
   (`ReportMergeTest.onlyTheMembersFieldsAreApplied`,
   `ReportMergeTest.theReportedTimeIsATotalThatReplacesThePreviousOne`,
   `ReportMergeTest.aManagerStartDateIsNeverPushedLaterByTheReport`; time left out: to come).
6. **What the person adds keeps its `uid`.** When the sender takes a new subtask or a proposal, their next pack has it
   under the `uid` that the report gave, and the person's tool recognises it instead of making a second one. That first
   time, a field that the pack leaves out keeps what the person had written
   (`TeamExchangeTest.subtasksAreReportedOnceAndAdoptedByTheNextPack`,
   `ProposalsTest.aProposalReachesTheBacklogOnceAndIsAdoptedByTheNextPackage`).
7. **An old file never wins.** A report whose `reportedAt` is not later than that of the last report applied for this
   person is refused. A pack whose `exportedAt` is earlier than that of the last one received from this sender is
   refused. So is either, more than one day ahead of the reader's clock: accepted, it would block the true ones that
   follow (`ReportMergeTest.anOlderOrEqualReportIsRefused`,
   `ReportMergeTest.aReportFromTheFutureIsRefusedSoItNeverBlocksTheRealOnes`; for a pack: to come).
8. **A file for someone else is refused**: a pack of one's own team, a report for an unknown `team.uid` or from an
   unknown `member.uid` (`PackMergeTest.ownTeamPackIsRefused`, `ReportMergeTest.aReportForAnotherTeamIsRefused`,
   `ReportMergeTest.anUnknownMemberIsRefused`). A line whose task no longer exists is left out, and the preview lists it
   (`ReportMergeTest.anUnknownTaskIsIgnoredAndListed`).
9. **The person knows what leaves.** Before a file is saved or sent, the tool says what it tells (R6), and that whoever
   holds it can read it, since it is neither encrypted nor signed. The time spent goes to HERMES only when the person
   chose to share it: its decision 0007 wants it private by default. Both are to come. Between two Kairos, see "Open
   questions".
10. **A file proves nothing about who wrote it.** The names in it are what it says of itself. The tool shows them so,
    and never skips rule 1 because of them.
11. **A text stays a text where it lands.** A page shows it without interpreting it. A tool that writes it in a tracker
    makes sure that it notifies nobody and commands nothing: a mention, a reference, or a line such as `/close` (to
    come).

### Errors and edge cases

- **Another file**: a file that is empty, is not JSON or has another `format` is refused. When a report is given for a
  pack, or a pack for a report, the sentence says which one it is (R12).
- **A pack without `tasks`** is refused: a list that is missing must not withdraw all the work of a person, as an empty
  one does (rule 3).
- **A list left out**, `dependencies`, `externalBlockers`, `newSubtasks` or `proposals`: none.
- **An empty text** where the field is not needed: the same as the field left out. Kairos writes empty names, and leaves
  out the other empty texts. An identifier is never empty: it is refused, needed or not.
- **The same key twice in an object**: the last one counts, as in Kairos.
- **Two tasks with the same title or the same work item**: accepted, only the `uid` counts.
- **A task done without `doneOn`, or `doneOn` on a task that is not done**: read as it is.
- **A cycle in the tracker**: trackers allow two items to block each other, a pack does not. The sender leaves one of
  the links out and says so, else the pack is not written (R11, R13).

### Non-functional requirements

- **Pure**: no clock, no file, no network, no setting. The tools give the text and the moments.
- **The same answer on the four targets** (`shared-kotlin.md` R1).
- **A hostile file costs little**: its size, its depth and the number of its values are known before it is interpreted,
  and the checks of the links walk each link once, without recursion. The heaviest files tried (5,000 tasks in one chain
  with 3.5 million characters, 200,000 values, one text of 4 million characters) are read, or refused when they are
  over, in less than 0.1 s with a heap of 55 MB at most, on the JVM of a computer (2026-12-27).
- **A tool checks the size of a file before it loads it**: a file of more than 12,582,912 bytes, three for each
  character, is over the limit.
- **One library**: kotlinx-serialization-json, at the version that both tools have (`shared-kotlin.md` R4), for its
  parser and its printer. No compiler plugin.
- **Licence**: AGPL-3.0-or-later, like the rest of wip and both tools. The example files hold invented people, products
  and addresses.

### Success criteria

- R1: every field of a pack is read, and written back (`PackTest.kt::everyFieldOfAPackIsReadAndWritten`); the order of
  the tasks is kept, a child before its parent included (`PackTest.kt::theOrderOfTheTasksIsKept`); a pack without a task
  is a pack (`PackTest.kt::anEmptyPackIsAPack`).
- R2: every field of a report is read, and written back (`ReportTest.kt::everyFieldOfAReportIsReadAndWritten`); what it
  leaves out is not said (`ReportTest.kt::whatAReportLeavesOutIsNotSaid`).
- R3: the fields of a full pack and of a full report are those of the tables, and no other
  (`PackTest.kt::aPackHasTheseFieldsAndNoOther`, `ReportTest.kt::aReportHasTheseFieldsAndNoOther`).
- R4: the names of the work items (`PackTest.kt::aWorkItemHasTheNamePeopleRead`); a task whose work item moved keeps its
  `uid` (`PackTest.kt::aTaskKeepsItsUidWhenItsWorkItemMoves`).
- R5: a report without time, and one that says 0 (`ReportTest.kt::timeNotSharedIsNotZero`).
- R6: what each example tells, field by field (`PackTest.kt::whatAPackTellsAboutPeople`,
  `ReportTest.kt::whatAReportTellsAboutPeople`).
- R7: the files of Kairos 3.1.0 and 4.11.0 come back byte for byte
  (`KairosFilesTest.kt::theFilesOfKairosComeBackByteForByte`), with their values
  (`KairosFilesTest.kt::whatKairosWroteIsReadInFull`); the four tolerances
  (`KairosFilesTest.kt::theTolerancesOfKairosAreKept`).
- R8: the versions (`KairosFilesTest.kt::aLaterVersionIsRefused`), the unknown fields
  (`KairosFilesTest.kt::anUnknownFieldIsIgnored`), the unknown state (`KairosFilesTest.kt::onlyDoneMeansDone`).
- R9: every limit, at its value and one over (`UntrustedFileTest.kt::aFileIsReadUpToItsLimitsAndRefusedOverThem`).
- R10: the wrong values, each with its place (`UntrustedFileTest.kt::aWrongValueIsRefused`); the addresses
  (`UntrustedFileTest.kt::onlyAnAddressOfTheWebIsAccepted`).
- R11: the wrong links, each with its place (`UntrustedFileTest.kt::aWrongLinkIsRefused`).
- R12: the sentences, which never repeat the file (`UntrustedFileTest.kt::aRefusalSaysWhereAndRepeatsNothing`); the
  other files (`UntrustedFileTest.kt::anotherFileIsRefused`).
- R13: a file with a wrong value, over a limit or with a wrong link is not written
  (`UntrustedFileTest.kt::aFileThatWouldBeRefusedIsNotWritten`).
- R14: texts that look like markup, links and commands (`UntrustedFileTest.kt::aTextIsGivenAsItIs`).
- Every test above runs on the JVM, the Android host, wasmJs and linuxX64 (`./gradlew build` in `kotlin/`).

### Out of scope / deferred

- **The Team space of Kairos for the person who steers** with HERMES: step 2 of decision 0007 of HERMES, decided after
  this one is in use.
- **"Open in Kairos"**: a link from HERMES to a task of Kairos needs each tool to know where the other runs, on which
  device. The file needs none of that.
- **A server between the tools**: decision 0007 excludes it. A file goes through whatever the two people already use.
- **Encryption and signature**: they need keys, and people who look after them. Until then rules 9 and 10 say what a
  file is worth.
- **What the receiving tool does with a file**, beyond the rules above: the merge, the preview, the settings and the
  mapping of progress to the states of a tracker belong to each tool.
- **The state of the work item in its tracker**: the tracker owns it, through HERMES. A task that is closed there leaves
  the next pack.
- **The work item of a task outside the pack**: its title is enough to know what one waits for.
- **A field that names the producer**: `team.uid` says who sends, and `appVersion` which program wrote. One answer to
  the open question below would need it.
- **The adoption by the tools** (SKOHscripts/hermes#200, SKOHscripts/Kairos#318): written in "Adoption by the tools"
  below, done by their own pull requests, each with its own spec.

## 2. Technical solution

### Design

- `kotlin/contract/`: a Kotlin Multiplatform module of the shared build (`shared-kotlin.md` R6), package
  `com.skohscripts.wip.contract`, the four targets.
- `ExchangeModels.kt`: a class for each object of the two files, with the names that Kairos gives them, and
  `Disclosure`, what a file can tell about people (R6). A tool that lists its sentences with a `when` no longer compiles
  when an entry is added: nothing new is told in silence.
- `ExchangeCodec.kt::ExchangeCodec`: the limits, and the four functions. Reading goes in this order: the size,
  then the depth and the number of values in one pass over the characters, the JSON, the `format`, the version, the
  fields, the links. It stops at the first thing wrong.
- **Fields** are read from the JSON tree by a small private class that knows the place of each value, so that every
  refusal names it: `tasks[3].deadline`, counted from 0.
- **Links** (R11): the cycles are found by taking away, again and again, the tasks that wait for nothing. What remains
  is a cycle.
- **Writing** builds the JSON tree in the order of the tables, prints it as Kairos does, four spaces for each level,
  then reads it back (R13).
- **Example files**, in `kotlin/contract/examples/`: the build turns them into a Kotlin source for the tests, since a
  test on Android, wasmJs or linuxX64 cannot open a folder of the repository. The tools read them from their `wip`
  submodule.

### Data model and migrations

None: no stored data. The files are the tables above.

### Interfaces

Package `com.skohscripts.wip.contract`. `Instant` is Kotlin's own, `LocalDate` that of kotlinx-datetime.

| Declaration | Requirement |
|---|---|
| `TeamPack`, `PackTeam`, `PackMember`, `PackTask`, `PackDependency`, `ExternalBlocker` | R1 |
| `WorkItemRef(number: String, tracker: String?, project: String?, address: String?)`, `WorkItemRef.name: String` | R4 |
| `TeamReport`, `ReportTask` (`done: Boolean`, `spentMinutes: Int?`), `ReportSubtask`, `ReportProposal` | R2, R5 |
| `Disclosure`, `TeamPack.disclosures(): Set<Disclosure>`, `TeamReport.disclosures(): Set<Disclosure>` | R6 |
| `ExchangeCodec.decodePack(text: String): TeamPack`, `ExchangeCodec.decodeReport(text: String): TeamReport` | R7 to R12, R14 |
| `ExchangeCodec.encodePack(pack: TeamPack): String`, `ExchangeCodec.encodeReport(report: TeamReport): String` | R3, R7, R13 |
| `ExchangeCodec.MAX_CHARACTERS`, `MAX_LEVELS`, `MAX_VALUES`, `MAX_ENTRIES`, `MAX_IDENTIFIER`, `MAX_TEXT`, `MAX_LONG_TEXT`, `MAX_NOTE`, `MAX_ADDRESS`, `MAX_MINUTES` | R9 |
| `ExchangeException(reason, path, limit, message)` | R12 |

The five reasons: `NOT_AN_EXCHANGE` (not JSON, or another `format`), `TOO_NEW` (a later version), `TOO_LARGE` (a limit
of size, depth, values, entries or length; `limit` gives it), `WRONG_VALUE` (R10), `WRONG_LINK` (R11). A tool translates
the reason, and shows the place as it is.

### Where the expected values come from

| File | Written by | Holds |
|---|---|---|
| `kairos-3.1-pack.json`, `kairos-3.1-report.json` | the encoder of Kairos 3.1.0, run on the contents of the two below | what Kairos wrote before notes and proposals |
| `kairos-4.11-pack.json`, `kairos-4.11-report.json` | Kairos 4.11.0: a team set up, its pack received, work done, a report built, by its own code | every field that Kairos writes |
| `first-pack.json`, `report.json`, `second-pack.json`, `empty-pack.json` | hand, from the tables | one exchange between HERMES and a person: a product over three trackers, a report without the time spent, then a pack where a task is gone, one has moved to another tracker, and a subtask and a proposal of the person are taken |

They have no line end after the last brace, as Kairos writes them.

### Adoption by the tools

Each tool does this in its own pull request, with its own spec; nothing here changes them. One order matters: Kairos has
its setting for the time spent (step 4) before HERMES sends a first pack, since a Kairos up to 4.11 puts the time in
every report without asking.

**HERMES** (SKOHscripts/hermes#200):

1. Move the `wip` pin; core/build.gradle.kts: add the folder wip/kotlin/contract/src/commonMain/kotlin to the sources of
   `commonMain`. Its two libraries are there already. In suite.json, replace the `*` of Kairos by the range it exchanges
   with, and replay the example files in a contract test (decision 0005).
2. **Three stable identities, stored with the data of HERMES**: `team.uid`, one for each product, which is not the name
   of its profile; `member.uid`, one for each person, whatever the number of their accounts; `tasks[].uid`, one for each
   work item, which it keeps when it moves. The simplest: build the last one from the tracker, the project and the
   number the first time, then keep it. After a loss of the data, an item that never moved gets the same one again. Such
   a `uid` names the work item in every report too (R6).
3. **The whole of the person's open work**, in the order of the queues: also what the page does not show, the lines over
   the display limit of a queue and the items that wait for another. What is left out is marked as withdrawn (rule 3).
   When nothing is left, an empty pack.
4. **The mapping of the values**: priorities to 0, 1 and 2, weights to points of the scale or to nothing, due dates.
   Dependencies inside the pack in `dependencies`, the others in `externalBlockers`, with the name of a colleague only
   if the person who sends wants it. One link of a cycle left out, and said.
5. **Reading a report**: rules 1, 5, 7 and 8, the changes written by the usual guarded paths, after a preview. A subtask
   or a proposal that is taken keeps its `uid` (rule 6). Without `spentMinutes`, the time known stays.
6. **Texts of a report in a tracker** (rule 11): notes, titles and descriptions come from a file. Before they are
   written in a comment or an item, mentions, references and quick actions are made harmless.

**Kairos** (SKOHscripts/Kairos#318), the paths under kmp:

1. Move the `wip` pin; data/build.gradle.kts, where the codec is, `commonMain` dependencies:
   `implementation("com.skohscripts.wip:contract")`. In suite.json, replace the `*` of HERMES by a range.
2. `TeamExchangeCodec` calls the module for its four functions, and its private file classes go. The refusals become
   sentences in the six languages: `TOO_LARGE`, `WRONG_VALUE` and `WRONG_LINK` say more than today's `CORRUPTED`.
   They can also come when a file is written (R13), where nothing fails today.
3. **Read a report without time as "not shared"**, no later than the version that can leave the time out. Up to 4.11, a
   missing `spentMinutes` is read as 0 and erases the total known. The merge already has the case: `apply` of
   `ReportMerge` changes nothing when `spent` is `null`.
4. **A setting for each sender, "share the time spent"** (rule 9). What it says at first waits for the owner ("Open
   questions"): until then, the reports of Kairos stay as they are, time included.
5. **Refuse a pack older than the last one** (rule 7): keep the `exportedAt` of the last pack for each `team.uid`. Today
   an older pack brings back former titles and priorities, and withdraws the tasks added since.
6. **`detect` stops building the tree of a file that it does not know**: 5,000 nested lists in a file overflow the stack
   today, which no `catch` of the import sees. Kairos already reads past 100,000 of them where it uses a generated
   class, as in `decodePack`: one with the only field `format` is enough here.
7. **New subtasks in any order**: `ReportMerge` leaves out a subtask that is listed before its new parent. No Kairos
   writes one, another tool may.
8. **Show the work item** (`WorkItemRef.name`) on a received task, and open its address with the usual question.
9. **Say what the file holds** before a pack or a report leaves (rule 9), from `disclosures()`.
10. Its spec `equipe-echanges.md` is rewritten in English, in the format of the suite, and refers to this one.

### Traceability

| Req. | Code | Tests |
|------|------|-------|
| R1 | `ExchangeModels.kt::TeamPack`, `ExchangeCodec.kt::decodePack`, `ExchangeCodec.kt::encodePack` | `PackTest.kt::everyFieldOfAPackIsReadAndWritten`, `PackTest.kt::theOrderOfTheTasksIsKept`, `PackTest.kt::anEmptyPackIsAPack` |
| R2 | `ExchangeModels.kt::TeamReport`, `ExchangeCodec.kt::decodeReport`, `ExchangeCodec.kt::encodeReport` | `ReportTest.kt::everyFieldOfAReportIsReadAndWritten`, `ReportTest.kt::whatAReportLeavesOutIsNotSaid` |
| R3 | `ExchangeCodec.kt::encodePack`, `ExchangeCodec.kt::encodeReport` | `PackTest.kt::aPackHasTheseFieldsAndNoOther`, `ReportTest.kt::aReportHasTheseFieldsAndNoOther` |
| R4 | `ExchangeModels.kt::WorkItemRef` | `PackTest.kt::aWorkItemHasTheNamePeopleRead`, `PackTest.kt::aTaskKeepsItsUidWhenItsWorkItemMoves` |
| R5 | `ExchangeModels.kt::ReportTask` | `ReportTest.kt::timeNotSharedIsNotZero` |
| R6 | `ExchangeModels.kt::Disclosure`, `ExchangeModels.kt::disclosures` | `PackTest.kt::whatAPackTellsAboutPeople`, `ReportTest.kt::whatAReportTellsAboutPeople` |
| R7 | `ExchangeCodec.kt::ExchangeCodec` | `KairosFilesTest.kt::theFilesOfKairosComeBackByteForByte`, `KairosFilesTest.kt::whatKairosWroteIsReadInFull`, `KairosFilesTest.kt::theTolerancesOfKairosAreKept` |
| R8 | `ExchangeCodec.kt::VERSION` | `KairosFilesTest.kt::aLaterVersionIsRefused`, `KairosFilesTest.kt::anUnknownFieldIsIgnored`, `KairosFilesTest.kt::onlyDoneMeansDone` |
| R9 | `ExchangeCodec.kt::ExchangeCodec`, `ExchangeCodec.kt::checkShape` | `UntrustedFileTest.kt::aFileIsReadUpToItsLimitsAndRefusedOverThem` |
| R10 | `ExchangeCodec.kt::Node` | `UntrustedFileTest.kt::aWrongValueIsRefused`, `UntrustedFileTest.kt::onlyAnAddressOfTheWebIsAccepted` |
| R11 | `ExchangeCodec.kt::checkLinks` | `UntrustedFileTest.kt::aWrongLinkIsRefused` |
| R12 | `ExchangeCodec.kt::ExchangeException` | `UntrustedFileTest.kt::aRefusalSaysWhereAndRepeatsNothing`, `UntrustedFileTest.kt::anotherFileIsRefused` |
| R13 | `ExchangeCodec.kt::encodePack`, `ExchangeCodec.kt::encodeReport` | `UntrustedFileTest.kt::aFileThatWouldBeRefusedIsNotWritten` |
| R14 | `ExchangeCodec.kt::Node` | `UntrustedFileTest.kt::aTextIsGivenAsItIs` |

### Decisions and pitfalls

- **The format of Kairos, not a new one** (2026-12-27): its version 1 has every field that the first real use needs, one
  person's queue and their progress back, and files of it exist. A new one would have made two formats to read for
  years. So the names stay, `kairos-team-pack` included, though HERMES writes packs too: a Kairos of today reads them.
- **One rule to refuse or to accept: could a released Kairos have written it?** (2026-12-27). If it could, the file is
  read as Kairos reads it; if it could not, it is refused. Kairos itself is more lenient: it keeps the first of two
  equal `uid`s, puts a task whose parent is unknown at the top level, skips the link that closes a cycle, empties a
  priority that is not of its scale. No Kairos writes any of these: its screens and its import prevent them. A lenient
  reader would hide the defect of another producer from the only person who can repair it.
- **A `status` that is unknown stays "not done"** (2026-12-27): Kairos says so and tests it
  (`TeamExchangeCodecTest.anUnknownStatusReadsAsTodo`), and nothing is lost: the question is whether the task is done.
- **What a released Kairos can write and the contract refuses** (2026-12-27): a title over 10,000 characters, which
  Kairos accepted until 4.0; a name, a type or a description over its limit, for which Kairos has none; a file over
  4,194,304 characters or 5,000 tasks. None is the work of one person written by hand. A title that long already does
  harm: received by Kairos 4.11, it makes the person's own export unreadable (checked), and the web version, which reads
  its data back as an export at each launch, no longer opens (read in its code).
- **The limits** (2026-12-27). 500 for a note, 10,000 for a title and 600,000 minutes are Kairos's own. 1,048,576 for a
  description is the most that GitLab accepts, so HERMES copies any description. 4,194,304 characters hold four such
  descriptions, or 5,000 tasks of 800 characters each. 200,000 values: the fields of this version make 120,000 at most,
  which leaves room for those to come; without that limit, a list of 2 million zeros, short enough for the size, took a
  heap of 268 MB, more than many phones give to an application. 5,000 entries: Kairos 4.11 prepares a pack of 5,000
  tasks in one chain of dependencies in 0.8 s on a computer, and that time grows with the square of their number. 32
  levels: the contract needs 4, and the parser goes down one call for each list.
- **The time spent may be left out, without a new version** (2026-12-27): `spentMinutes` always had a default, so the
  field was never needed. What changes is the meaning of its absence, which no Kairos ever wrote. Kairos up to 4.11
  reads it as 0, so its reader changes no later than its writer ("Adoption by the tools"). HERMES reads it well from its
  first version. Rejected: version 2, which every Kairos of today would refuse for the sake of one field.
- **`uid` is the only identity** (2026-12-27): a work item can move, and a tracker can change its address. If the `uid`
  followed, the person's tool would withdraw the task and make another, without its time and its notes. Rejected:
  finding a task by its tracker, its project and its number.
- **The number of a work item is a text** (2026-12-27): Jira has `ABC-12`. Its name follows decision 0019 of HERMES.
- **An address starts with `http://` or `https://`** (2026-12-27): a person clicks on it, so nothing that starts a
  program or reads a file. Without user name nor password: `https://example.org@example.net/` leads to the second, and a
  password must not travel in a file. ASCII only, so that a host written with look-alike letters shows itself.
- **The order of the tasks is the order of the list** (2026-12-27): no field for the rank, which could contradict it.
- **A refusal does not repeat the file** (2026-12-27): its sentence can end in a log or a message. The parser's own
  message quotes the text it reads, so it is dropped.
- **The writer reads back what it wrote** (2026-12-27): one set of rules, and reading back the largest pack
  tried takes 0.06 s. Rejected: the same checks written a second time on the classes.
- **The tree of the parser, not generated classes** (2026-12-27): the messages of the generated code quote the file and
  say neither the place nor the limit, and its compiler plugin would join the shared build.
- **Consumer probes** (2026-12-27), on copies of both tools, not on their branches. Kairos at `c7d4dc26`, unchanged,
  reads the three packs of the HERMES example: after the second one the person keeps their progress, their time and
  their note; received again, it changes nothing; the report that it writes is read by the module and comes back byte
  for byte. Kairos with the module under its codec (step 1 and the calls of step 2 of "Adoption by the tools"): the 345
  tests of its `data` pass, 46 of them about the exchange, and `data` compiles for Android and the browser
  (`:data:jvmTest`, `:data:compileAndroidMain`, `:data:compileKotlinWasmJs`). HERMES at `da387d0`, with the sources of
  the module in its core: all the tests of its core pass on the JVM (`:core:jvmTest`), those of the module on linuxX64
  too (`:core:linuxX64Test`). Not run: the screens of both tools, Kairos's F-Droid build, its tests in Chrome.
- **Pitfall: sums** (2026-12-27): 5,000 lines of 600,000 minutes make 3,000,000,000, over a 32-bit number. A tool adds
  them up as `Long`.

### Open questions

One, for the owner; this module does not wait for it.

- **Between two Kairos, does a report carry the time spent unless the person says otherwise, as today, or only when they
  choose to?** HERMES needs it private by default (rule 9), and a pack does not say which tool sent it. So each answer
  has its cost:
  - *only when they choose to*, for every new sender, and as today for the senders whose packs a person already
    receives: nothing to add to the contract. Recommended;
  - *as today*, for every Kairos: a pack then has to name the tool that sends it, one more optional field, without a new
    version.

  Until the answer, Kairos stays as it is (SKOHscripts/Kairos#318), and HERMES sends no pack ("Adoption by the tools").

This spec is new: the owner approves it in the pull request that brings the module.

### Impacts on existing specs

- `shared-kotlin.md`: the shared build holds a third module, `contract`, and a second library,
  kotlinx-serialization-json: the files covered, the goal, the requirement and the test of the versions, the design, the
  modules' own specs and the traceability name them.
