# Compatibility and Runtime Evidence

ARM-SecNet's V2.0 development curriculum uses one authorized ARM64 Linux VM.
The required path is Labs 01, 02 and 04–08. [Lab 03](../labs/lab-03-sentinellite-dashboard.md)
is optional. The latest published release is
[V1.1.0](../release-notes-v1.1.0-sentinellite-dashboard-lab.md), which documents
Labs 01–03.

## Recorded Environments

| Record | Exact environment | Scope |
| --- | --- | --- |
| Historical Lab 03 | One Ubuntu 26.04 LTS aarch64 VM, Python 3.14.4, Git 2.53.0 and Shared/NAT-style networking | Readiness, synthetic JSON report review, static HTML export and local Firefox viewing were recorded on 2026-09-12 UTC. The Mac model and UTM version were unrecorded. [Historical Lab 03 evidence](../evidence/v1.1-sentinellite-dashboard.md) |
| ARM-P01 targeted Lab 02 replay | Offline ARM64 QEMU guest with Ubuntu 22.04.5 LTS userspace, kernel 5.15.0-208-generic and systemd 249.11-0ubuntu3.23 | The ARM-P01 follow-up and independent replay checked journal timestamp parsing, fixed UTC bounds, and synthetic console PAM classification through the journal and active-file readers. This was a targeted run with a custom bootstrap. [ARM-P01 integration](https://github.com/kavisara-samarakoon/arm-secnet/pull/10) |
| ARM-P02 representative Labs 04–08 | Disposable Ubuntu Base 24.04.5 LTS aarch64 LinuxKit guest, kernel 7.0.12, QEMU 10.0.2 with Apple Hypervisor Framework (HVF), systemd 255, nftables 1.0.9, tcpdump 4.99.4 and libpcap 1.10.4 | The implementation recorded 13 live checks spanning process and service observation, loopback HTTP, isolated firewall and capture, cleanup and the capstone. Independent review exercised rejection and timeout cleanup paths in a separate LinuxKit QEMU/HVF guest with no NIC. [ARM-P02 integration](https://github.com/kavisara-samarakoon/arm-secnet/pull/11) |
| Automated repository validation | GitHub Actions `ubuntu-latest` for pull requests and pushes to `main`. Local testing also runs on macOS with Bash, Git, a SHA-256 utility and pinned Python validation dependencies. | File presence, historical screenshot integrity, Markdown navigation, syntax, whitespace and regressions. Readiness fixtures simulate host and guest observations. [Validation workflow](../../.github/workflows/validate.yml) and [local validation](../../CONTRIBUTING.md#testing-before-commit) |

ARM-P03 exercised the readiness checker on Apple Silicon macOS 27.3. Independent
review reproduced the macOS host checks.

The ARM-P03 implementation reported an unprivileged missing-prerequisite run on
a minimal, offline, RAM-only Ubuntu 22.04.5 LTS aarch64 QEMU guest with kernel
5.15.0-208-generic and Python 3.10.12. The original guest console output was
unavailable to the independent reviewer. The all-prerequisites-present guest
case was simulated in fixtures. These records cover targeted readiness checks.

## Setup Targets and Qualification

| Qualification target | Current evidence and outstanding gate |
| --- | --- |
| Standard Ubuntu Server 22.04.5 ARM64 under UTM | Pending clean installation, stock Python 3.10, regular-user readiness and all seven required labs. |
| Debian stable ARM64 under UTM | Pending clean installation, exact release and Python, systemd and log-source review, tool paths and all seven required labs. |
| Local Python compatibility | Host execution and synthetic records can test the interpreter and parser. Stock guest versions, access and kernel behavior require separate evidence. |

Use the [clean guest checklist](qualification.md) for each run. A journal-only
guest can support Lab 02 when the system journal has usable records. An
active file can contain yearless timestamps. Record the actual source and
coverage on each image. The isolated helper checks a fixed tool path that
includes `/usr/sbin`, where [Debian packages nft](https://packages.debian.org/trixie/arm64/nftables/filelist).
The learner shell must still find the ordinary investigation commands.

The setup guides document standard Ubuntu Server ARM64 under UTM as the
recommended target and Debian ARM64 as an alternative. Clean-VM qualification
of the full required sequence on those environments belongs to
[ARM-P04](../roadmap.md). Other ARM64 images can differ in services, log
sources, package tools, namespace policy and packet capture support.
Use [guest readiness](arm64-linux-vm-setup.md#check-environment-readiness) to
identify missing prerequisites and run the labs to establish runtime results
for the selected image.

## Optional SentinelLite AI

New Lab 03 runs use Python 3.11 or newer, a dedicated virtual environment
with pip, and the SentinelLite AI `v1.2.0-beta` wheel or tagged source. Git
is required for the tagged-source path. Initial artifact and dependency
downloads require network access. The synthetic demo and static HTML review
run locally. A headless guest can complete the CLI workflow and export HTML.
Record how the HTML was viewed or why viewing was skipped.

The historical run used source commit
`d1775f0ca09d714f5ed9d681af90f216c1c39e8e` with CLI version
`v1.1.0-beta` and an existing dashboard exporter. It predates publication of
the `v1.2.0-beta` wheel and tag. Record artifact provenance and separate
runtime evidence for either current path. [Lab 03 installation instructions](../labs/lab-03-sentinellite-dashboard.md#4-install-sentinellite-v120-beta)
