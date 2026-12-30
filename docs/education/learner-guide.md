# Learner Start Guide

ARM-SecNet teaches defensive investigation in a single local ARM64 Linux VM.
You will record a system baseline, review authentication and service activity,
investigate local network behavior, and write findings that another person can
verify. Optional Lab 03 demonstrates a local CLI and static dashboard with
synthetic data.

[V1.1 release notes](../release-notes-v1.1.0-sentinellite-dashboard-lab.md) describe
the published lab toolkit. This guide covers the V2.0 development curriculum.
See the [V2.0 roadmap](../roadmap.md) for the qualification and release gates.

## Set Up the Lab

1. Read the [safety rules](../safety.md). Use an authorized VM on Shared/NAT
   without port forwarding. Keep public targets, production data and password
   testing out of the lab.
2. Follow the [macOS host setup](../setup/macos-utm-setup.md) and
   [ARM64 Linux VM setup](../setup/arm64-linux-vm-setup.md). The
   [compatibility reference](../setup/compatibility.md) describes the evidence
   for each environment.
3. From the repository root inside the VM, run
   `python3 -B scripts/check-readiness.py`. Follow the
   [readiness instructions](../setup/arm64-linux-vm-setup.md#check-environment-readiness)
   for the exit status and manual checks. Use the procedure below if tools
   are missing, then rerun the checker and create the clean recovery point.
4. Copy a [student worksheet](templates/student-worksheet.md) for each lab.
   Keep your private notes outside the repository. Use the setup and Lab 01
   examples to practice running a command and recognizing its output.

### Prepare Missing Tools

Learner package preparation is for a fresh, disposable Ubuntu or Debian
teaching guest without an active firewall policy. For an existing guest with
active firewall policies, leave package preparation to the instructor and use
the image they approve. Package installation happens outside the exercise
namespace. Installing a missing package can run maintainer scripts and change
services or dependencies in the ordinary guest.

If `python3` is missing, start with the package check below and prepare
`python3` first. If the distribution supplies an older interpreter than 3.10,
use a suitable teaching image. Leave the system interpreter in place.

Use the checker to identify missing commands. Check their packages with the
read-only command below. In the output,
`ii` indicates an installed package. An unknown package or one with only
configuration files remaining is absent. Ask the instructor to resolve any
partial installation or uncertainty. For iproute2 check both `ip` and `ss`,
and for util-linux check `unshare` and `lsns` using `command -v`. If a package
is installed and its tool is unavailable, ask the instructor to check the
image or command path.

```bash
dpkg -l bash coreutils hostname procps iproute2 python3 curl util-linux sudo nftables tcpdump libc-bin grep sed dpkg systemd
```

| Missing command | Package to check |
| --- | --- |
| `getent` | `libc-bin` |
| `ps`, `free`, `w`, `uptime` | `procps` |
| `ip`, `ss` | `iproute2` |
| `unshare`, `lsns` | `util-linux` |
| `nft` | `nftables` |
| `timeout`, `mktemp`, `readlink`, `who`, `groups`, `env`, `sha256sum` and basic file utilities | `coreutils` |
| `hostnamectl`, `systemctl`, `journalctl` | `systemd` |
| `dpkg-query` | `dpkg` |

Use the [readiness guidance](../setup/arm64-linux-vm-setup.md#check-environment-readiness)
to distinguish required commands from fallback and instructor checks. Ask the
instructor to resolve teardown warnings before Labs 06–07. Git is needed for
checkout-based qualification and the optional tagged-source route.

For other commands, check the same-named package in the list. For an
unexpectedly missing base utility, ask the instructor to check the image.
The helper uses `/usr/sbin:/usr/bin:/sbin:/bin`. A tool such as `nft` can be
available there even if the regular shell cannot find it. To check that
path without changing your login settings, run
`(export PATH=/usr/sbin:/usr/bin:/sbin:/bin && command -v nft)`.

If tools and their packages are missing, refresh the package lists with
`sudo apt-get update` on the fresh guest. Use
`sudo apt-get --no-upgrade install tcpdump` only if `tcpdump` is missing.
Substitute only the package names confirmed missing on your guest. Review the
transaction summary and decline it if it proposes any upgrades or removals.
Skip installation when all tools are available. Leave firewall settings
intact. If package preparation would require
changing policy, stop and ask the instructor. Rerun readiness as the
regular lab user and compare the two results before Lab 01.

Ask the instructor to resolve a missing or denied administrative path or log
source. After initial downloads and tool preparation, the core runs locally
without a cloud account, paid service, external investigation target or
SentinelLite AI installation.

## Complete the Labs in Order

Times are planning estimates after VM setup.

| Lab | Status and time | Expected output |
| --- | --- | --- |
| [01 · Linux Baseline Investigation](../labs/lab-01-linux-baseline.md) | Required, 45–60 min | ARM64 identity, users and privileges, processes and services, network and listeners, and a baseline report with an evidence-backed follow-up or decision. |
| [02 · Authentication Log Analysis](../labs/lab-02-auth-log-analysis.md) | Required after Lab 01, 45–60 min | A report that identifies the log source and review period, classifies available login and privilege-use evidence, and compares it with the Lab 01 baseline. |
| [04 · Defensive Linux Process and Service Investigation](../labs/lab-04-linux-process-service-investigation.md) | Required after Lab 02, 35–45 min | Timestamped process, unit and journal observations with limits. |
| [05 · Network Visibility and Investigation](../labs/lab-05-network-visibility-investigation.md) | Required after Lab 04, 35–45 min | A network snapshot, a socket-to-process correlation, two local HTTP outcomes and cleanup. |
| [06 · Linux Firewall Fundamentals](../labs/lab-06-linux-firewall-fundamentals.md) | Required after Lab 05, 40–50 min | Isolated before, reject with counter, and recovery evidence with guest boundary and teardown checks. |
| [07 · Defensive Packet Analysis](../labs/lab-07-defensive-packet-analysis.md) | Required after Lab 06, 40–50 min | A bounded capture and an interpretation of successful and refused connection evidence. |
| [08 · Guided Incident Investigation and Findings Report](../labs/lab-08-guided-incident-investigation.md) | Required after Lab 07, 60–75 min | A UTC timeline and report that cite earlier evidence and distinguish simulated replay findings from unanswered intake questions. |
| [03 · SentinelLite AI Local CLI and Static Dashboard](../labs/lab-03-sentinellite-dashboard.md) | Optional after the core, 45–60 min | A provenance record, CLI readiness output, a synthetic JSON report and a local HTML export. Record where the HTML was viewed or why viewing was skipped. |

## Submit Your Work

1. Record commands, relevant output, timestamps with time zone, and limitations
   in your worksheet as you work. Follow each lab's completion checklist and
   answer its investigation or reflection questions.
2. Write one [investigation report](templates/investigation-report.md) per lab.
   Cite worksheet evidence IDs, explain what supports each conclusion, and
   document missing data or skipped steps. Lab 02 should cite your Lab 01
   baseline. Bring the earlier worksheets to Lab 08 and identify their separate
   collection times, windows and run scopes in your capstone report.
3. Apply the [evidence checklist](templates/evidence-checklist.md). Keep originals
   private and submit the redacted worksheet, report, and any requested evidence
   through the instructor's designated private channel. Self-study learners can
   keep the same package locally and score it with the
   [assessment rubric](templates/assessment-rubric.md).

## If You Get Stuck

| Symptom | What to check |
| --- | --- |
| Readiness rejects a root session | Sign in with the regular lab account and run the checker without `sudo`. |
| Checker reports a macOS host | Open the VM console and run the checker from the repository copy inside the guest. |
| Guest reports `x86_64` or `amd64`, or a container marker | Use an authorized ARM64 Linux VM with ARM64 media in UTM Virtualize mode. |
| Python or a core tool is missing | Follow the missing-tool procedure on a fresh disposable guest or use the instructor's prepared image. |
| No VM address or default route | Check the UTM Shared/NAT setting and the VM first-boot checklist before continuing. |
| A lab tool or log source is unavailable at runtime | Use the documented fallback. Record the command, failure or empty result, and what the alternative covers. |
| Namespace or capture setup is denied | Keep the privilege boundary. Record the failure and ask the instructor to identify an approved full Linux guest. |
| A result is unexpected or contains private data | Keep the original local, document the observation and its context, and share only a reviewed, redacted excerpt. |

## Optional SentinelLite AI

After the core, use `python3 -B scripts/check-readiness.py --with-sentinellite`
in the guest for an optional prerequisite check. Follow
[Lab 03](../labs/lab-03-sentinellite-dashboard.md) to verify the artifact,
prepare a dedicated virtual environment, review synthetic JSON and export
local HTML. Record where you viewed the export or why you skipped viewing.
