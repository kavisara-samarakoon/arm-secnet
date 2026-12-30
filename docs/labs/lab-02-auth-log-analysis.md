# Lab 02 — Authentication Log Analysis

**Required · 45–60 minutes after Lab 01**

Use the [learner guide](../education/learner-guide.md) for the core learning path and submission instructions.

## Lab Purpose

This lab introduces defensive authentication log analysis on your ARM-SecNet Linux VM. Authentication records help an analyst understand who accessed a system, when access occurred, whether attempts failed, and when administrative privileges were used.

The goal is to review existing evidence and report what it shows. Do not create suspicious activity or change the system to produce events.

## Learning Objectives

After completing this lab, the learner should be able to:

- locate authentication records on Ubuntu or Debian
- record an investigation period and distinguish retained coverage from evidence reviewed
- distinguish attempts, authentication outcomes and session activity
- review recorded `sudo` usage
- compare usernames in logs with known local accounts
- identify patterns that require further defensive investigation
- preserve important context in a short findings report

## Prerequisites

You need:

- an Apple Silicon Mac with UTM installed
- one ARM64 Linux Security VM
- Ubuntu Server ARM64 or Debian ARM64
- UTM Shared/NAT networking
- a lab account with permission to read system logs using `sudo`
- a Bash terminal, Python 3.10 or newer, and a copy of this repository inside the VM
- completed baseline and report from [Lab 01](lab-01-linux-baseline.md)
- a text file or notebook for recording evidence

Log contents depend on the distribution, installed services, and activity that has occurred. It is normal for a new VM to contain only a small number of authentication events.

## Safety Scope

This is a read-only defensive review of authentication evidence on your own ARM-SecNet VM.

You may:

- read local authentication logs
- review existing login history and current sessions
- compare recorded usernames with local accounts
- document relevant events and observations

Do not attempt passwords, create failed logins for testing, collect credentials, scan public targets, exploit systems, install malware, create persistence, or inspect a system without authorization. Keep the VM on UTM Shared/NAT networking.

## Investigation Scenario

You are reviewing the ARM-SecNet Linux Security VM after its baseline was recorded. Your task is to determine whether the available authentication activity is consistent with expected lab use.

You need to establish:

1. which log source contains authentication events
2. whether recent logins belong to expected users
3. whether failed attempts form a concerning pattern
4. whether administrative commands were run by the expected user
5. which evidence must be preserved for follow-up

Keep the VM configuration and source logs intact while collecting evidence.

## Step 1: Fix the Review Window and Check Log Coverage

For an **assigned** window, enter both UTC bounds from your instructor. For a
**self-selected** window, start at the time recorded in your Lab 01 baseline.
If that time or its zone is unknown, choose a start within the preceding 24 hours
and record the baseline uncertainty. Enter your chosen end, or leave it blank
to use the collection start time as the cutoff for a self-selected window.
Convert a local bound to UTC with its original offset. For example,
`date -u -d '2026-12-23 10:00:00 +0100' +%Y-%m-%dT%H:%M:%SZ` gives
`2026-12-23T09:00:00Z`. Use a start earlier than the end.

From the ARM-SecNet repository root inside the VM, run this block. The start is
included and the end is excluded. Record the selected bounds and the collection
start time separately. To repeat a review, enter both recorded bounds explicitly,
including a self-selected end that originally defaulted to the clock.

```bash
capture=
validated=
window_ready() {
  [[ -d "$capture" && "$validated" == "validated $start $end" ]]
}

save_snapshot() {
  python3 -I - "$capture" "$@" <<'PY'
import os
import stat
import subprocess
import sys

folder, name, *reader = sys.argv[1:]
if name not in ("journal.jsonl", "auth.log"):
    sys.exit("Unexpected snapshot name")
try:
    directory = os.open(folder, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    info = os.fstat(directory)
    if info.st_uid != os.getuid() or stat.S_IMODE(info.st_mode) != 0o700:
        sys.exit("Expected a private lab directory owned by this user")
    fd = os.open(name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, dir_fd=directory)
    os.close(directory)
    with os.fdopen(fd, "wb") as output:
        result = subprocess.run(reader, stdout=output)
except OSError as error:
    sys.exit(f"Snapshot unavailable: {error}")
sys.exit(result.returncode)
PY
}

if IFS= read -r -p 'Window type (assigned or self-selected): ' window_type &&
   IFS= read -r -p 'Review start in UTC (YYYY-MM-DDTHH:MM:SSZ): ' start &&
   IFS= read -r -p 'Review end in UTC (blank for self-selected clock cutoff only): ' end &&
   collected_at=$(date -u +%Y-%m-%dT%H:%M:%SZ); then
  case "$window_type" in
    assigned) ;;
    self-selected) end=${end:-$collected_at} ;;
    *) printf 'Choose assigned or self-selected.\n' >&2; window_type= ;;
  esac
  if [[ -n "$window_type" ]] &&
     validated=$(python3 scripts/review-auth-logs.py window "$start" "$end") &&
     [[ "$validated" == "validated $start $end" ]] &&
     capture=$(mktemp -d "$HOME/.arm-secnet-lab02.XXXXXX"); then
    printf 'Window: %s\nStart: %s (included)\nEnd: %s (excluded)\nCollection started: %s\nPrivate folder: %s\n' \
      "$window_type" "$start" "$end" "$collected_at" "$capture"
  fi
fi
```

Keep the same terminal for Steps 1–2 so the variables remain set.
Start again at Step 1 with the original bounds for any repeat collection.
The setup checks the validator's exact reply. The inventory and both readers
require those same bounds. Leave the shell variables and private folder alone.
Each reader starts only after exclusive creation of a new private file (0600
under a normal umask) in your own 0700 directory. An existing name of any
type stops that read. If the block does not print a private folder,
fix the input or folder error and rerun it before
reading logs. Record the guest time zone from Lab 01 or Step 8. Report any clock
change or uncertainty that affects comparison. If a source read finishes before
the requested end, record the later period as unreviewed for that source. Use
both original bounds if you collect again later.

Inventory the system journal and authentication log files. Keep the boot IDs and
file listing private. Record the first and last timestamps for each relevant
journal boot, along with errors and any rotations you can see.

```bash
if window_ready; then
  sudo journalctl --system --list-boots --utc --no-pager
  sudo ls -ld -- /var/log/auth.log*
else
  printf 'Coverage inventory skipped. Complete the window setup first.\n'
fi
```

- The journal's boot list gives earliest and latest retained **system messages per
  listed boot**. It can show that a prior boot or part of the requested period is
  unavailable. These endpoints alone cannot establish continuous logging or
  coverage of every authentication component. The journal can be volatile and
  lose earlier boots. Its permissions, retention, rate limits and logging
  configuration affect what is visible.
- Some guests write authentication messages to `/var/log/auth.log` through a
  syslog service. Rotation can leave earlier records in separate files. A
  filename or modification time does not establish its content range. The file
  example reviews the active file only. List rotated files as unreviewed when
  they exist and use the journal if it retains their period.
- Use `sudo` for these reads only with the VM owner's or instructor's
  authorization. A normal-user journal query can see a restricted view even if it
  prints records. If permission is denied, keep the diagnostic and ask the
  instructor or VM owner for authorized access. Use any available source and
  record the remaining gap. A missing file can be normal on a journal-only VM.

## Step 2: Capture and Review Available Records

Start with a separate snapshot of users currently signed in. Record the time you
run these commands. Current sessions may have started before the review window.

```bash
who
w
```

### Compatibility Note

On some newer systems, including Ubuntu 26.04 ARM64, `last` and the older `lastlog` command may not be installed by default. If `last` is available, run:

```bash
last
```

If it is not available, record the limitation and use the log collection below
for historical session evidence. On systems that provide it, use `lastlog2`
instead of the older `lastlog` command:

```bash
lastlog2
```

Expected observations:

- `who` shows current login sessions.
- `w` adds session activity and basic system load information.
- `last` shows recorded login and logout history, including reboots on many systems.
- `lastlog2` shows the most recent recorded login for local accounts; many service accounts may show that they have never logged in.
- A command may show little or no output on a newly installed VM.

Record expected usernames, session times and relevant terminal or source
fields. Treat `last` and `lastlog2` as supplementary records with their own
retention and permissions. Check timestamps against the requested bounds before
using an entry as historical evidence for this review.

### Read the system journal

Use the same start and end from Step 1. The journal query expresses those instants
as `YYYY-MM-DD HH:MM:SS UTC`, which Ubuntu 22.04's systemd 249 accepts. Keep the
original `T` and `Z` form in the worksheet and when calling the
[local helper](../../scripts/review-auth-logs.py). The helper runs only after a
successful read and applies the exclusive end to the journal's recorded UTC
receipt time, since `journalctl --until` includes the endpoint. The private
snapshot contains system messages beyond authentication within the query.
Use only an authorized window and check free space before collecting it.

```bash
if ! window_ready; then
  printf 'Journal read skipped. Complete the window setup first.\n'
elif save_snapshot journal.jsonl sudo journalctl --system --no-pager \
     --since="${start:0:10} ${start:11:8} UTC" --until="${end:0:10} ${end:11:8} UTC" \
     --output=json --output-fields=SYSLOG_IDENTIFIER,_COMM,_PID,SYSLOG_PID,MESSAGE; then
  printf 'Journal read exit: 0\n'
  python3 scripts/review-auth-logs.py journal "$start" "$end" "$capture/journal.jsonl"
  printf 'Journal classifier exit: %s\n' "$?"
else
  printf 'Journal evidence unavailable (read exit %s). Record the diagnostic.\n' "$?"
fi
```

### Read the active authentication log when present

Use this as a second source or when the system journal is unavailable.
The active-file read copies the whole file, including records outside your
window. Check available space and authorization first. Proceed only if the
Step 1 inventory shows an ordinary active file. Skip a missing file and
refer any unexpected file type to the instructor. The helper
finds the first and last parseable timestamps in the captured active file and
then applies the same UTC window. The reader expects a date, `T`, hours,
minutes and seconds, an optional
fraction of one to six digits, and `Z` or a signed `HH:MM` offset, as in
`2026-12-23T10:05:01.5+01:00`. It flags unsupported precision, invalid
offsets, hours outside 00–23 (including `24:00:00`) and legacy lines that
omit the year or zone. Use the journal for those times when available.
Do not infer a date
or zone for a legacy line from this file alone.

```bash
if ! window_ready; then
  printf 'Active auth.log read skipped. Complete the window setup first.\n'
elif save_snapshot auth.log sudo cat -- /var/log/auth.log; then
  printf 'Active auth.log read exit: 0\n'
  python3 scripts/review-auth-logs.py auth-log "$start" "$end" "$capture/auth.log"
  printf 'Active auth.log classifier exit: %s\n' "$?"
else
  printf 'Active auth.log evidence unavailable (read exit %s). Record the diagnostic.\n' "$?"
fi
```

Keep raw snapshots in the private folder and out of submissions and Git.
Classifier exit 0 means the helper finished. Check its unusable counts and
observed extent before judging coverage.
A warning during a read can indicate partial access or missing data even if
records were returned. Record it and describe what remains unknown. If either
the read or classifier fails, record the diagnostic and exclude that result from
reviewed evidence. A failed or interrupted read may leave a partial file.
Mark it unusable and start again in a fresh folder. Follow the course's
retention rules for the private copies.
Once retention ends, verify the recorded path and remove only the two lab
snapshots that exist and their empty folder. Leave source logs intact.

### Record coverage before counting events

| Record in your worksheet | Where to find it |
| --- | --- |
| Requested investigation period | Window type and the same explicit UTC start and end for both sources. Record collection start time separately. |
| Available coverage | Journal boot extents and active-file observed extent. Flag requested times outside those extents, missing boots or rotations, unknown continuity and access restrictions. |
| Actual evidence reviewed | Source and command, successful read and classifier result, the number and earliest/latest timestamps of usable records inside the window, and any excerpt IDs. |
| Missing or inaccessible evidence | Read failures, missing files/boots, unreviewed rotations, skipped formats, warnings and time outside retained bounds. If the window has no usable records, activity remains unknown. |
| No matching events | Limit this finding to usable, identified records and the patterns reviewed. Unreadable records, unknown sources and missing scoped messages leave activity unknown in those gaps. |

The first and last matched authentication events describe those events only.
Use the coverage checks above to explain what was available between the requested
bounds. If both sources contain the same message, cite both as corroboration or
count it once. Counts are message counts. One login can emit several messages.

## Step 3: Classify Login Attempts and Outcomes

Read the process and message in the saved output before assigning a category. The
helper selects common messages from local `login`, OpenSSH (`sshd`,
`sshd-session`, `sshd-auth`) and `sudo`. A line marked `review` comes from one
of those processes and needs a manual interpretation. Other services, login
managers and alternate messages can use different identifiers or patterns.

For journal records, the helper uses `SYSLOG_IDENTIFIER` or, when absent,
`_COMM`. All supplied identifiers must be simple text names and agree exactly,
including repeated values. A missing identity, a conflict or an unusable value
adds to the unknown-source count. A known unrelated process is outside scope.
Blank, missing or non-text messages from scoped processes count as missing text.
`Window records` includes these gaps. `Usable window records` excludes them
and includes records identified as outside scope. Use the latter count and
extent in the worksheet. Check the gaps even when matches are shown.

| Result | What the evidence supports |
| --- | --- |
| `attempt` | An SSH invalid-user message shows an attempted identity. Look for a separate outcome and avoid counting the same attempt twice. |
| `auth-failure` | A failure message from PAM, console `login` or OpenSSH. Group related records by process, account and time before counting attempts. An unrelated service failure does not qualify. |
| `auth-success` | An explicit success such as SSH accepting a credential. A later session record is separate evidence that a session opened. |
| No matching outcome in usable records | State which category you searched for and what was available. An attempt can have an unknown outcome. |

A single explained failure can be ordinary. Note repeated or unexplained failures
with times and source context. Use existing records and leave password testing out
of the lab.

## Step 4: Review Opened and Closed Sessions

Look for `session-opened` and `session-closed` under `login` or OpenSSH.
A console line such as `pam_unix(login:session): session opened for user …` is
evidence the local session opened, even without SSH, an explicit credential
success message, or `last`. Record a session close as session activity and label
a session underlying an explicit success separately. A session-opening record
alone does not identify the credential method, and a close may refer to a
session opened outside the window.

Compare recorded sessions with known users, expected access methods, and
available `who`, `w` or `last` context. Label the time and limitations of
each source.

## Step 5: Review Sudo Usage

Review `sudo-command` as a record with a command field. Check the invoking user,
target user and command context. The pattern alone cannot prove authorization
or successful execution. `sudo-denied` requires a recognized refusal or failure
in the result after the invoking user. Wording inside a directory or command
argument does not establish denial. Check incomplete or unfamiliar records
manually and leave uncertain outcomes unknown. Some logs separately record `sudo-auth-failure`,
`sudo-auth-success` and the opening or closing of a privileged command session.
Keep these separate from interactive login outcomes.

The collection commands that use `sudo` can generate log records. A cutoff at
collection start normally excludes those records. If the requested window
includes any review actions, label them as evidence collection using their
timestamps and commands. Keep command arguments private unless a sanitized
detail is necessary to explain a finding.

## Step 6: Review User Accounts

List accounts known to the system:

```bash
getent passwd
```

Confirm the current user and group membership:

```bash
id
groups
```

Treat log text as data. To check a name, type only the account name at the
prompt. Never paste a log line into a shell command.

```bash
if IFS= read -r -p 'Account name: ' account && [[ -n "$account" ]]; then
  id -- "$account"
  groups -- "$account"
fi
```

Expected observations:

- `getent passwd` includes human users and service accounts.
- Human login accounts commonly have home directories under `/home`.
- Service accounts commonly use non-login shells.
- `id` and `groups` show whether an account exists locally and which groups it belongs to.
- An unknown username in a failed remote event may not exist as a local account.

Do not create, remove, disable, or change an account during evidence collection.

## Step 7: Identify Suspicious Patterns

Compare the events with the Lab 01 baseline and expected use of the VM. Use the
baseline as a point-in-time record of accounts and privileges. Label events
before the baseline as earlier context. Evaluate events at or after the baseline
against expected lab use, separating earlier evidence-collection commands. If
the baseline time is unknown, describe the comparison you can make without
assigning events to either side. Look for patterns such as:

- repeated failed attempts close together in time
- failures involving several unfamiliar usernames
- successful logins at unexplained times
- successful activity for an account that is not part of the known baseline
- `sudo` usage by an unexpected user
- administrative commands that do not match documented lab work
- authentication events associated with an unfamiliar source or session
- gaps or inconsistencies between log sources that need explanation

A single unfamiliar line is not proof of compromise. Confirm its meaning using timestamps, usernames, service names, login history, and the known purpose of the VM.

Classify each notable observation as:

- expected and explained
- unusual but not yet confirmed as a security issue
- suspicious and requiring follow-up

## Step 8: Record Evidence

Capture basic context first:

```bash
hostname
date
uname -m
whoami
```

Then record:

- the requested UTC window, available log coverage, evidence actually reviewed and gaps
- the command used to retrieve each relevant event
- the complete timestamp and the VM alias or event hostname
- the username and service or process involved
- whether the record shows an attempt, an outcome, session activity or privilege use
- the surrounding context needed to interpret the event
- why the activity is expected, unusual, or suspicious

Preserve the original wording of important log entries in private lab notes. Redact unnecessary personal information before sharing a report. Do not edit, delete, rotate, or clear the original logs.

## Reflection Questions

Answer these questions using the collected evidence:

1. Which authentication log source is available on this VM?
2. Are there repeated failed login attempts?
3. Can the failed attempts be explained by normal lab activity?
4. Are successful logins expected for the recorded users and times?
5. Are any usernames unfamiliar?
6. Do unfamiliar usernames exist as local accounts?
7. Was `sudo` used by the expected user?
8. Do the recorded administrative commands match authorized setup or lab work?
9. What would make this activity suspicious?
10. Which event has the highest priority for follow-up, and why?
11. What evidence should be captured before changing anything?
12. How does the activity compare with the Lab 01 baseline?

## Evidence and Findings Report

Use the [student worksheet](../education/templates/student-worksheet.md) to
record the commands, results and timestamps. Cite evidence IDs in the
[investigation report](../education/templates/investigation-report.md).

Include the requested UTC interval, coverage and actual reviewed records for
each source. Cite evidence for sessions, attempts, outcomes and privilege use
when available. Explain which times or records were unavailable and which
categories had no matches in usable evidence. Compare with the dated Lab 01
baseline and account for evidence-collection activity. See the synthetic console
example in the [worksheet](../education/templates/student-worksheet.md).

Review the [evidence checklist](../education/templates/evidence-checklist.md)
before sharing. The [assessment rubric](../education/templates/assessment-rubric.md)
explains how the worksheet, interpretation and report are evaluated.

## ARM64-Specific Note

Authentication log formats and commands are generally the same on ARM64 and x86 Linux systems. Confirm the lab architecture with:

```bash
uname -m
```

The expected result is `aarch64` or `arm64`. Differences in available logs are usually caused by the Linux distribution, installed logging services, or system configuration rather than the ARM64 processor architecture.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| `/var/log/auth.log` is missing or has unparseable timestamps | Use the journal path in Step 2 and record the gap in file coverage. |
| Access to logs is denied | Check with the instructor or VM owner for authorized read access. Record the limitation if access cannot be granted. |
| A read succeeds but no scoped records or no usable window records are returned | Use the Step 2 coverage table to distinguish a category with no matches from an interval without usable evidence. |
| `last` or `lastlog2` is unavailable | Use the current-session and authentication sources described in Step 2. Record which historical data you could review. |

## Completion Checklist

Each item is a completion gate. For a source or category you cannot review,
document the attempt, result, available fallback and limits as described in the
[assessment rubric](../education/templates/assessment-rubric.md).

- [ ] System name, collection time, and architecture recorded
- [ ] Requested UTC review window, source coverage, records reviewed and gaps documented
- [ ] Current sessions checked separately from historical records
- [ ] Login attempts, failure/success outcomes, session opens/closes and `sudo` activity accounted for separately
- [ ] Usernames compared with known local accounts
- [ ] Patterns assessed using context from Lab 01 and coverage limits recorded
- [ ] Important evidence recorded before any changes
- [ ] Investigation questions answered
- [ ] Findings report completed
- [ ] No logs, accounts, services, or network settings changed

## Next Step

Save the completed report with the Lab 01 baseline and other ARM-SecNet notes. The two reports together provide a dated reference for the Lab 08 investigation.

Review any unexplained event using trusted operating system documentation and the evidence already collected. Do not change the VM until the relevant timestamps, usernames, commands, and log entries have been recorded.

Use the [submission instructions](../education/learner-guide.md#submit-your-work)
to review both reports. Continue the core path with
[Lab 04 — Defensive Linux Process and Service Investigation](lab-04-linux-process-service-investigation.md).
