# Clean guest qualification

Use this checklist once per approved candidate and image. Both UTM runs are
**pending**. Work through the linked lab instructions as written. This page
defines the evidence to collect and the stop conditions. Keep a private
[worksheet](../education/templates/student-worksheet.md) per lab. Use one run
ID per attempt, UTC timestamps, exact commands, exit codes, observations,
deviations and cleanup results. Label each result observed, simulated,
historical or pending. Identify the operator and any independent review by role.

## Prepare one clean guest

- [ ] Obtain authorization for media, new storage, guest setup and the lab
  privilege boundary. Use one fresh installation at a time on Apple Silicon.
  Record Mac model, OS, UTM version, actual backend and acceleration from host
  settings or run information. Record unknowns explicitly.
- [ ] Verify the ISO against authenticated distribution checksums. Record URL,
  filename, digest and verification method. Use the standard
  [Ubuntu Server 22.04.5 ARM64 live server ISO](https://cdimage.ubuntu.com/releases/22.04/release/)
  for the distribution Python 3.10 run. For the second run use
  [Debian stable ARM64 netinst](https://www.debian.org/distrib/netinst)
  with standard utilities and no desktop. Record exact installed versions
  after updates. Desktop, minimized, cloud, container and standalone QEMU
  results have separate scopes.
- [ ] Follow [guest setup](arm64-linux-vm-setup.md) with UTM Virtualize,
  2 vCPUs, 4 GB RAM, a new 20 GB or larger disk and one Shared/NAT interface.
  No forwarding, bridging or writable host shares. Record installation profile,
  updates and prior changes. Confirm two local terminals. Follow the setup
  guide for a recovery point after dependency preparation, subject to
  storage approval.
- [ ] For qualification, include Git for provenance and use a clean checkout
  of the approved candidate in the guest. For an
  unpublished candidate, obtain the reviewed revision from the instructor.
  Compare both IDs below with the approved revision. A dirty checkout, unknown
  tree or substituted helper leaves candidate provenance pending.

Run as the regular lab user from the repository root. Keep identifying
output private. Record the version lines and whether the UID is nonzero.

```bash
date -u '+%Y-%m-%dT%H:%M:%SZ'
git rev-parse HEAD 'HEAD^{tree}'
git status --short --untracked-files=all
cat /etc/os-release
uname -mr
cat /proc/1/comm
systemctl --version
id -u
command -v python3
python3 -V
dpkg-query -W python3 systemd iproute2 util-linux curl sudo nftables tcpdump 'libpcap*'
```

## Check readiness and recovery

- [ ] Record the first [readiness run](arm64-linux-vm-setup.md#check-environment-readiness)
  before installing missing lab tools. If Python is absent, record that first.
  Distinguish a shell error from a checker exit. Follow the
  [package procedure](../education/learner-guide.md#prepare-missing-tools)
  for approved missing packages only. Record transaction and version changes,
  then repeat the inventory and checker. Do not remove working tools to force
  a failure.
- [ ] On a prepared guest run the controls below. The first simulates missing
  learner tools for one process only. Expect FAIL and 1. The invalid option
  should return 2. The regular run should return 0 with PASS and UNVERIFIED.
  Optional checks must leave the core exit unchanged. Expect a Lab 03 WARN
  on Python 3.10. Record any journal-only WARN. Never alter logging to force
  a result. Check output for disclosure and resolve blocking issues first.

```bash
PATH=/nonexistent /usr/bin/python3 -B scripts/check-readiness.py
printf 'Restricted PATH exit: %s\n' "$?"
python3 -B scripts/check-readiness.py --invalid
printf 'Invalid argument exit: %s\n' "$?"
python3 -B scripts/check-readiness.py
printf 'Core exit: %s\n' "$?"
python3 -B scripts/check-readiness.py --with-sentinellite
printf 'Optional check exit: %s\n' "$?"
```

## Run the core in order

Use an ordinary interactive Bash shell. For an individual command, run
`printf 'Exit: %s\n' "$?"` immediately afterwards. A block's final status
can belong to a print command. Record the diagnostic and the relevant inner
status printed by each procedure. Keep original failures when retrying.

| Lab | Required observation and decision |
| --- | --- |
| [01](../labs/lab-01-linux-baseline.md) | Record UTC baseline, ARM64 identity, users, processes, services, resources, packages, interfaces, routes, resolver source and listener associations. Explain uncertainty. |
| [02](../labs/lab-02-auth-log-analysis.md) | Fix both UTC bounds. Record boot coverage, rotations, permissions, collection time, each read and classifier outcome, usable counts, observed extent and gaps. Reuse the bounds in a fresh folder. Compare with 01. Keep console sessions, authentication, sudo and current sessions distinct. Never generate failures. |
| [04](../labs/lab-04-linux-process-service-investigation.md) | Capture the child then its disappearance, unit state and MainPID correlation, failed units and current-boot journal visibility. Record any race or access limit. |
| [05](../labs/lab-05-network-visibility-investigation.md) | Check the port first. Confirm loopback, PID, UID and unique directory before requests. Record the established pair, body with 200 and missing resource with 404. Verify listener and directory removal. |
| [06](../labs/lab-06-linux-firewall-fundamentals.md) | Apply the boundary checks below. Require the same listener and target, HTTP 200, curl 7 with HTTP 000 and positive reject counter, table removal, empty isolated ruleset and restored 200. |
| [07](../labs/lab-07-defensive-packet-analysis.md) | Repeat the boundary checks in a separate run. Record filter, 96-byte limit, four rows, 30-second timeout and drop summary. Pair SYN and SYN+ACK on 18080 with HTTP 200, SYN and RST+ACK on verified closed 18081 with curl 7. Explain timing and omissions. |
| [08](../labs/lab-08-guided-incident-investigation.md) | Trace a UTC timeline to all six prior worksheets. Label the intake time unknown. Compare two hypotheses and write two findings with confidence, gaps and a bounded follow-up. Keep replay and control separate. Trace a finding back to the reviewed evidence. |

## Verify each privileged exercise

With explicit instructor permission, run the following read-only check from
the ordinary guest shell **before and after every attempt** at Labs 06 and 07.
Include successful runs, failures, interruptions, timeouts and retries.
Preserve both observations under the same run ID even when the helper fails.
Use it alongside the lab's namespace, link, route and listener snapshots.
Keep the output private. The pipeline suppresses a digest on a failed read.

```bash
(
  set -o pipefail
  if digest=$(sudo nft -n -s list ruleset | sha256sum); then
    printf 'Guest nftables comparison: %s\n' "${digest%% *}"
  else
    printf 'Guest ruleset unverified (exit %s)\n' "$?" >&2
    exit 1
  fi
)
```

- [ ] Confirm the instructor can use `lsns`, `env` and `ls` for teardown
  and `sha256sum` for this comparison. If a check fails, record the error
  and keep that observation unverified. Stop before starting another attempt.
- [ ] Compare successful readings from the same guest namespace. The
  [stateless listing](https://manpages.ubuntu.com/manpages/jammy/man8/nft.8.html)
  omits changing counter state. Equal digests cover the visible nftables
  configuration at those times only. Record any other firewall backend
  separately. Use the instructor's approved read-only comparison for that
  backend or keep that part pending. If policy cannot be inspected, keep preservation unverified.
- [ ] For each mode, arrange a separate controlled interruption or timeout
  where appropriate and explicitly authorized. Use the unchanged helper in
  the disposable guest. For example, with approval, press Ctrl+C at the
  foreground console after the exercise namespace ID appears. Record the
  point reached, signals, elapsed time and exit result. If the exercise
  finished first, record an ordinary completion. Never weaken isolation or
  change guest policy to induce a failure.
- [ ] Require distinct guest and exercise namespace IDs within each run, only
  active `lo`, no IPv4 or IPv6 default route inside, and unchanged ordinary
  guest observations apart from explained time-dependent fields.
- [ ] Check the printed status, namespace and private directory for each run
  using the [instructor teardown checks](../labs/lab-06-linux-firewall-fundamentals.md#instructor-check-after-an-interrupted-run).
  After interruption or timeout, wait at least 33 seconds before checking.
  Record the namespace listing, absence of associated processes and absence
  of the exact scratch directory, including any capture. Missing identifiers,
  a partial listing or an access error leave the affected checks unverified.
  Record whether the stage was reached if the launch failed early.
  Inventory every untested negative path by image and mode, including the
  authorization or environment constraint, and leave it pending. Synthetic
  shell tests check decisions and status handling only. Real guest policy
  preservation and teardown require observations in that guest.
  Stop on unexpected differences, missing isolation or unresolved cleanup.
  Do not flush rules, kill unrelated processes or retry in the ordinary namespace.

## Close the run

- [ ] Review the [evidence checklist](../education/templates/evidence-checklist.md)
  and [rubric](../education/templates/assessment-rubric.md). Keep only reviewed
  excerpts and necessary private records. Exclude raw logs, packet files,
  rulesets, personal identifiers and secrets from shared evidence.
- [ ] Recheck revision and worktree, shut down the guest normally and record
  its state. Record each open gate and the affected image. Keep instructor
  assessment and independent participant feedback separate from engineering
  walkthroughs. A fallback can support a student assessment while the missing
  runtime capability stays pending for release.
