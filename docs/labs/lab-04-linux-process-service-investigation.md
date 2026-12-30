# Lab 04 — Defensive Linux Process and Service Investigation

## Learning Outcomes

- Identify a process by its PID, parent PID, owner, state and command name.
- Relate a systemd unit's load and runtime states to its main process and journal.
- Explain what a point-in-time observation supports and what remains unknown.

## Prerequisites

Required after [Lab 02](lab-02-auth-log-analysis.md). Allow 35–45 minutes. Use
an authorized ARM64 Linux guest and the dated [Lab 01](lab-01-linux-baseline.md)
baseline. You need Bash,
`ps` from procps, and `sleep`. The service exercise expects systemd and
`journalctl`. Start as your regular lab user.

## Authorized Scope

Follow the [safety rules](../safety.md). Observe only this VM, its systemd
metadata and the selected unit's current-boot logs. The only new process for
inspection is a short-lived `sleep` started by your own shell. Leave existing
services, logging, users and access permissions unchanged.

## Practical Procedures

### 1. Observe a process come and go

Run the whole block in the guest. It takes about 12 seconds.

```bash
(
  date -u '+%Y-%m-%dT%H:%M:%SZ'
  sleep 12 &
  lab_pid=$!
  ps -p "$lab_pid" -o pid,ppid,user,stat,comm
  wait "$lab_pid" || exit
  date -u '+%Y-%m-%dT%H:%M:%SZ'
  if ps -p "$lab_pid" -o pid,ppid,user,stat,comm; then
    printf 'PID still visible. Compare the rows and consider PID reuse.\n'
  else
    printf 'Inspect the ps output. A header alone means no row matched.\n'
  fi
)
```

`$!` is the PID of the last background job. The first `ps` should show
`sleep`, your user and a parent PID. The state commonly begins with `S` for
interruptible sleep. `wait` waits for that child to finish. The second `ps`
usually prints just the header and returns a nonzero status. Record both UTC times
and exactly what you saw. If `ps` itself reports an error, record the observation
as unavailable.

### 2. Inspect a service and its journal

```bash
date -u '+%Y-%m-%dT%H:%M:%SZ'
systemctl --no-pager show systemd-journald.service \
  --property=Id,LoadState,ActiveState,SubState,MainPID
journalctl --no-pager --utc -b -u systemd-journald.service -n 6
systemctl --failed --type=service --no-pager
```

`LoadState` describes whether the unit definition loaded. `ActiveState` is
the broad runtime state and `SubState` adds detail. On a typical systemd guest,
journald is loaded and running with a positive `MainPID`. Copy that number
in place of the example `123` below. If the PID is zero or missing, record it
and skip this lookup.

```bash
ps -p 123 -o pid,ppid,user,stat,comm
```

Compare this row with the unit's main PID. `journalctl -b -u … -n 6` shows at
most six recent records associated with that unit in the current boot. Record
whether the read worked, was empty or was restricted. Read an already authorized
journal with `sudo` only if the VM owner explicitly permits that read.
`systemctl --failed` reports currently failed service units. An empty list is
a current-state observation. If systemd is unavailable, use the process
snapshot below and document which service observations you could not make.

```bash
ps -eo pid,ppid,user,stat,comm --sort=pid | sed -n '1,16p'
```

### 3. Investigate the difference between a unit and a process

Compare your short-lived process and the selected unit with Lab 01. In your
worksheet, explain why a command name alone cannot identify a unit and why an
active unit may have a main PID of zero, for example after a oneshot service
configured to remain active exits. Explain why an empty or restricted journal
cannot establish uptime or health.

## Evidence and Completion

Use the [worksheet](../education/templates/student-worksheet.md),
[evidence checklist](../education/templates/evidence-checklist.md), and
[report](../education/templates/investigation-report.md). Record the guest OS,
architecture, timestamps and relevant tool versions. Keep the minimum excerpts
needed to connect the PIDs and unit. Redact user names, private paths, machine
IDs in journal paths and unrelated journal messages before sharing. Apply the
[assessment rubric](../education/templates/assessment-rubric.md).

- [ ] Record both process observations and explain the owner, parent and state.
- [ ] Cite the unit state, process correlation and journal read outcome, or document the applicable fallback and gap.
- [ ] Cite the dated Lab 01 baseline and explain one limitation of live process or service evidence.

## Troubleshooting and Compatibility

- If the first process has already exited, repeat the short block and retain the
  original observation as an expired sample. The test process exits on its own
  even if you stop watching.
- If the service PID changes during collection, repeat the unit query once and
  record both observations with their times. Leave existing processes alone.
- If systemd or its journal is unavailable, keep the process evidence and record
  the service or log gap. Restricted images can hide process or journal details.

The target environment is Ubuntu Server ARM64 with systemd. Debian ARM64 with
the same tools can use the procedure, with unit states, journal retention and
permissions varying by image. Process and unit snapshots describe only the times
observed. See [validation scope](../../README.md#validation) for qualification.

Continue with [Lab 05](lab-05-network-visibility-investigation.md).
