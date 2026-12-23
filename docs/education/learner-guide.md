# Learner Start Guide

ARM-SecNet teaches defensive investigation in a single local ARM64 Linux VM.
You will record a system baseline, review authentication and service activity,
investigate local network behavior, and write findings that another person can
verify. Optional Lab 03 demonstrates a local CLI and static dashboard with
synthetic data.

[V1.1 release notes](../release-notes-v1.1.0-sentinellite-dashboard-lab.md) describe
the published lab toolkit. This guide covers the V2.0 development curriculum.
See the [V2.0 roadmap](../roadmap.md) for the qualification and release gates.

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
- For Labs 04–07, prepare Bash, GNU coreutils, procps, iproute2, Python 3, curl,
  util-linux, nftables and tcpdump.
- Labs 06 and 07 require the VM console, approved sudo and kernel support for
  the labs' network, PID and mount namespaces. Lab 06 also needs nftables
  support and Lab 07 needs packet capture and libpcap immediate mode.

### Prepare Missing Tools

Learner package preparation is for a fresh, disposable Ubuntu or Debian
teaching guest without an active firewall policy. For an existing guest with
active firewall policies, leave package preparation to the instructor and use
the image they approve. Package installation happens outside the exercise
namespace. Installing a missing package can run maintainer scripts and change
services or dependencies in the ordinary guest.

Check the required packages with the read-only command below. In the output,
`ii` indicates an installed package. An unknown package or one with only
configuration files remaining is absent. Ask the instructor to resolve any
partial installation or uncertainty. For iproute2 check both `ip` and `ss`,
and for util-linux check `unshare` and `lsns` using `command -v`. If a package
is installed and its tool is unavailable, ask the instructor to check the
image or command path.

```bash
dpkg -l bash coreutils procps iproute2 python3 curl util-linux nftables tcpdump
```

If tools and their packages are missing, refresh the package lists with
`sudo apt-get update` on the fresh guest. Use
`sudo apt-get --no-upgrade install tcpdump` only if `tcpdump` is missing.
Substitute only the package names confirmed missing on your guest. Review the
transaction summary and decline it if it proposes any upgrades or removals.
Skip installation when all tools are available. Leave existing firewall
packages in place and leave any firewall service activation to the instructor.

Use the VM setup guide for package access. After setup the core path runs in
one guest without a cloud account, paid service, external target or
SentinelLite AI installation. The optional lab has its own prerequisites.

## Set Up the Lab

1. Read the [safety rules](../safety.md). Use only your own or explicitly
   authorized VM, keep Shared/NAT with no port forwarding, and review only
   local lab state, logs and synthetic traffic.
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
| Guest reports `x86_64` or `amd64` | Return to the VM setup guide and use ARM64 media in Virtualize mode before starting the investigation. |
| No VM address or default route | Check the UTM Shared/NAT setting and the VM first-boot checklist before continuing. |
| A tool or log source is unavailable | Use the documented fallback. Record the command, failure or empty result, and what the alternative covers. |
| Namespace or capture setup is denied | Keep the privilege boundary. Record the failure and ask the instructor to identify an approved full Linux guest. |
| A result is unexpected or contains private data | Keep the original local, document the observation and its context, and share only a reviewed, redacted excerpt. |
