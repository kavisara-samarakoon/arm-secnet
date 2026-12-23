# Learner Start Guide

ARM-SecNet teaches defensive investigation in a single local ARM64 Linux VM.
You will record a system baseline, review existing authentication activity,
and write findings that another person can verify. An optional third lab
demonstrates a local CLI and static dashboard with synthetic data.

[V1.1 release notes](../release-notes-v1.1.0-sentinellite-dashboard-lab.md) describe
the published lab toolkit. This guide is part of the ARM-P01 development pack.
See the [V2.0 roadmap](../roadmap.md) for future curriculum and qualification work.

## Before You Start

- Use an Apple Silicon Mac with macOS, UTM and at least 30 GB free for the
  installer and VM. The [host setup guide](../setup/macos-utm-setup.md) recommends
  8 GB host RAM minimum and 16 GB when available.
- Use one Ubuntu Server ARM64 guest in UTM **Virtualize** mode with Shared/NAT.
  Plan for 2 vCPUs, 2 GB guest RAM and a 20 GB virtual disk, with 4 GB RAM and
  25 GB disk recommended when the host has room. The
  [VM setup guide](../setup/arm64-linux-vm-setup.md) also documents Debian ARM64
  as an alternative. Tool and log availability vary by image and configuration.
- Have internet access for initial downloads and updates, a terminal in the
  guest, and a text editor for notes. Use a regular lab account with permission
  to read system authentication logs via `sudo` for Lab 02. Have Python 3.10 or
  newer and the ARM-SecNet repository files available inside the guest for its
  local log review helper.
- Be able to sign in to the guest, run a command, distinguish output from an
  error, and identify a file path. You should know the basic roles of a user,
  process, service, IP address and port. Use the setup guide and Lab 01 command
  explanations to practice before attempting Lab 02.

Labs 01 and 02 run locally. The core path requires no paid service,
cloud account or SentinelLite AI installation. The Lab 02 helper uses Python's
standard library. The optional lab has its own installation prerequisites.

## Set Up the Lab

1. Read the [safety rules](../safety.md). Use only your own or explicitly
   authorized VM, keep Shared/NAT, and review only local lab state and logs.
   Leave public targets, production data and password testing out of the lab.
2. Follow the [UTM setup](../setup/macos-utm-setup.md) and
   [ARM64 VM setup](../setup/arm64-linux-vm-setup.md) guides in order.
3. In the VM, confirm that `uname -m` reports `aarch64` or `arm64`. Check
   `ip addr` and `ip route` against the setup guide, verify the VM clock, and
   create the clean recovery point before collecting evidence.
4. Keep private notes outside the repository. Copy a
   [student worksheet](templates/student-worksheet.md) for each lab.

## Complete the Labs in Order

Times are planning estimates after VM setup.

| Lab | Status and time | Expected output |
| --- | --- | --- |
| [01 · Linux Baseline Investigation](../labs/lab-01-linux-baseline.md) | Required, 45–60 min | ARM64 identity, users and privileges, processes and services, network and listeners, and a baseline report with an evidence-backed follow-up or decision. |
| [02 · Authentication Log Analysis](../labs/lab-02-auth-log-analysis.md) | Required after Lab 01, 45–60 min | A report that identifies the log source and review period, classifies available login and privilege-use evidence, and compares it with the Lab 01 baseline. |
| [03 · SentinelLite AI Local CLI and Static Dashboard](../labs/lab-03-sentinellite-dashboard.md) | Optional after the core, 45–60 min | A provenance record, CLI readiness output, a synthetic JSON report and a local HTML export. Record where the HTML was viewed or why viewing was skipped. |

## Submit Your Work

1. Record commands, relevant output, timestamps with time zone, and limitations
   in your worksheet as you work. Follow each lab's completion checklist and
   answer its investigation or reflection questions.
2. Write one [investigation report](templates/investigation-report.md) per lab.
   Cite worksheet evidence IDs, explain what supports each conclusion, and
   document missing data or skipped steps. Lab 02 should cite your Lab 01 baseline.
3. Apply the [evidence checklist](templates/evidence-checklist.md). Keep originals
   private and submit the redacted worksheet, report, and any requested evidence
   through the instructor's designated private channel. Self-study learners can
   keep the same package locally and score it with the
   [assessment rubric](templates/assessment-rubric.md).

## If You Get Stuck

| Symptom | What to check |
| --- | --- |
| Guest reports `x86_64` or `amd64` | Return to the VM setup guide and use ARM64 media in Virtualize mode before starting the investigation. |
| No VM address or default route | Check the UTM Shared/NAT setting and the VM first-boot checklist before continuing. |
| A tool or log source is unavailable | Use the documented fallback. Record the command, failure or empty result, and what the alternative covers. |
| A result is unexpected or contains private data | Keep the original local, document the observation and its context, and share only a reviewed, redacted excerpt. |
