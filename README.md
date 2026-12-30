# ARM-SecNet

**Defensive security labs for Apple Silicon — from zero setup to first investigation.**

ARM-SecNet is an ARM64-first defensive cybersecurity and networking lab toolkit for Apple Silicon students, lecturers, and security learners.

The project helps learners build a small, repeatable security lab using UTM, ARM64 Linux, safe investigation exercises, setup documentation, screenshot-backed evidence, and simple validation checks.

Latest published release: [ARM-SecNet V1.1.0 SentinelLite Dashboard Lab](https://github.com/kavisara-samarakoon/arm-secnet/releases/tag/v1.1.0-sentinellite-dashboard-lab)  
Published: `2026-09-13`  

---

## Start Learning or Teaching

The V2.0 development curriculum leads from VM setup and a Linux baseline
through authentication, process and network investigation, firewall and packet
analysis, and a findings report. Follow the required sequence in the
[learner guide](docs/education/learner-guide.md) or use the lab links below.
The core uses one local guest. Follow **01 → 02 → 04 → 05 → 06 → 07 → 08**.
Lab 03 is an optional SentinelLite AI extension.

**V2.0 qualification is pending.** Use the development curriculum for the
seven-lab path. V1.1 contains Labs 01–03. See the
[draft release notes](docs/release-notes-v2.0-draft.md) and
[clean guest checklist](docs/setup/qualification.md).

Use the [instructor guide](docs/education/instructor-guide.md) to plan sessions,
review evidence and assess student work with the
[reusable rubric](docs/education/templates/assessment-rubric.md).

---

## Project Purpose

Many cybersecurity and networking learning resources are still designed around x86 systems, VirtualBox, VMware, and older lab setups. Students using Apple Silicon Macs often face ARM64 compatibility issues when building cybersecurity labs.

ARM-SecNet addresses this by providing a small, repeatable, ARM64-first defensive security lab toolkit using:

- Apple Silicon macOS
- UTM virtualization
- ARM64 Linux
- safe defensive investigation exercises
- evidence-based lab documentation
- simple validation checks

The goal is to make cybersecurity lab learning practical for students using modern MacBooks.

---

## Current Scope

ARM-SecNet is a **lab toolkit**.

It is not:

- a custom operating system
- a production EDR
- an antivirus
- a SIEM or SOC platform
- a malware analysis platform
- an offensive security toolkit
- a replacement for professional cybersecurity tools

The published V1.1 release focuses on:

- setting up UTM on Apple Silicon
- creating an ARM64 Linux VM
- understanding the lab network topology
- running safe Linux baseline checks
- analyzing authentication logs
- writing a basic security findings report
- optionally running SentinelLite AI inside the ARM64 VM
- exporting a local static SentinelLite dashboard
- recording evidence and validating documentation structure

---

## Latest Release: V1.1.0 SentinelLite Dashboard Lab

[ARM-SecNet V1.1.0 SentinelLite Dashboard Lab](https://github.com/kavisara-samarakoon/arm-secnet/releases/tag/v1.1.0-sentinellite-dashboard-lab) was published on `2026-09-13` under tag:

```text
v1.1.0-sentinellite-dashboard-lab
```

V1.1 includes three documented labs:

1. Lab 01 — Linux Baseline Investigation
2. Lab 02 — Authentication Log Analysis
3. Lab 03 — SentinelLite AI Local CLI and Static Dashboard

V1.1 also includes:

- screenshot-backed Lab 03 evidence
- GitHub Actions documentation validation
- local validation using `scripts/validate-lab.sh`
- release notes for the V1.1 milestone

Read the release notes:

```text
docs/release-notes-v1.1.0-sentinellite-dashboard-lab.md
```

---

## How ARM-SecNet and SentinelLite AI Work Together

ARM-SecNet and SentinelLite AI are separate projects.

```text
ARM-SecNet = ARM64 lab environment and learning framework
SentinelLite AI = optional defensive Linux observation and report-review CLI
```

ARM-SecNet provides the Apple Silicon / UTM / ARM64 Linux lab environment.

SentinelLite AI can be installed inside the ARM64 Linux VM for the optional Lab 03 workflow. In that workflow, SentinelLite is used to run safe local commands such as:

- `sentinellite doctor`
- `sentinellite demo`
- `sentinellite dashboard export`

The SentinelLite dashboard is static local HTML. It does not start a server, make network requests, provide live monitoring, or perform automatic remediation.

For new Lab 03 runs, use the published [SentinelLite AI v1.2.0-beta GitHub pre-release](https://github.com/kavisara-samarakoon/sentinellite-ai/releases/tag/v1.2.0-beta) wheel or the `v1.2.0-beta` release tag.

---

## Important Evidence Limitation

The historical Lab 03 run covered the synthetic CLI and static dashboard on
one Ubuntu 26.04 LTS aarch64 VM using a pre-release source commit. For the exact
source, published artifact limitations and scope of other runtime checks, see
the [compatibility reference](docs/setup/compatibility.md).

---

## Target Users

- Computer Networks students
- Cybersecurity students
- University lecturers
- Apple Silicon Mac users
- ARM64 Linux learners
- beginner Blue Team / SOC learners
- individual learners and small cybersecurity clubs

---

## Full Setup Path

1. Read the [safety rules](docs/safety.md), prepare [UTM on Apple Silicon macOS](docs/setup/macos-utm-setup.md)
   and boot an [ARM64 Linux guest](docs/setup/arm64-linux-vm-setup.md) on Shared/NAT.
2. In the guest, [prepare the repository](docs/setup/arm64-linux-vm-setup.md#prepare-the-repository)
   and run the [readiness checker](docs/setup/arm64-linux-vm-setup.md#check-environment-readiness)
   and follow the learner guide to [prepare any missing tools](docs/education/learner-guide.md#prepare-missing-tools).
3. Complete the [required labs in order](docs/education/learner-guide.md#complete-the-labs-in-order)
   and [record and submit evidence](docs/education/learner-guide.md#submit-your-work).
   Use the learner guide's [troubleshooting table](docs/education/learner-guide.md#if-you-get-stuck) if a step is blocked.
4. After the core, try [optional Lab 03](docs/labs/lab-03-sentinellite-dashboard.md)
   for synthetic JSON review and a local static HTML export. Follow that lab for
   artifact verification, installation and cleanup.

---

## Quick Navigation

### Education Pack

- [Learner Start Guide](docs/education/learner-guide.md)
- [Instructor Start Guide](docs/education/instructor-guide.md)
- [Student Worksheet](docs/education/templates/student-worksheet.md)
- [Investigation Report](docs/education/templates/investigation-report.md)
- [Evidence Checklist](docs/education/templates/evidence-checklist.md)
- [Assessment Rubric](docs/education/templates/assessment-rubric.md)
- [Lab Authoring Template](docs/education/templates/lab-authoring.md)

### Core Documentation

- [Project Overview](docs/overview.md)
- [Safety Rules](docs/safety.md)
- [V1 Topology](docs/topology.md)
- [V2.0 Roadmap](docs/roadmap.md)

### Setup Guides

- [macOS UTM Setup Guide](docs/setup/macos-utm-setup.md)
- [ARM64 Linux VM Setup Guide](docs/setup/arm64-linux-vm-setup.md)
- [Compatibility and Runtime Evidence](docs/setup/compatibility.md)

### Labs

- [Lab 01 — Linux Baseline Investigation](docs/labs/lab-01-linux-baseline.md)
- [Lab 02 — Authentication Log Analysis](docs/labs/lab-02-auth-log-analysis.md)
- [Lab 04 — Defensive Linux Process and Service Investigation](docs/labs/lab-04-linux-process-service-investigation.md)
- [Lab 05 — Network Visibility and Investigation](docs/labs/lab-05-network-visibility-investigation.md)
- [Lab 06 — Linux Firewall Fundamentals](docs/labs/lab-06-linux-firewall-fundamentals.md)
- [Lab 07 — Defensive Packet Analysis](docs/labs/lab-07-defensive-packet-analysis.md)
- [Lab 08 — Guided Incident Investigation and Findings Report](docs/labs/lab-08-guided-incident-investigation.md)
- [Lab 03 — SentinelLite AI Local CLI and Static Dashboard (optional)](docs/labs/lab-03-sentinellite-dashboard.md)

### Evidence and Demo

- [V1 Screenshot Evidence](docs/evidence/v1-screenshots.md)
- [Recorded SentinelLite Dashboard Evidence](docs/evidence/v1.1-sentinellite-dashboard.md)
- [V1 Demo Script](docs/demo/v1-demo-script.md)
- [V1 Test Notes](docs/v1-test-notes.md)
- [Lecturer Summary](docs/lecturer-summary.md)

### Release Notes

- [V1.1.0 SentinelLite Dashboard Lab Release Notes](docs/release-notes-v1.1.0-sentinellite-dashboard-lab.md)
- [V1.0.0 Documentation MVP Release](https://github.com/kavisara-samarakoon/arm-secnet/releases/tag/v1.0.0-docs-mvp)

---

## Validation

- **Guest readiness.** From the repository root, run
  `python3 -B scripts/check-readiness.py`. This reports observable prerequisites
  and points to manual checks for privileges, isolation and capture.
- **Repository validation.** Run `bash scripts/validate-lab.sh` for 29 required
  file checks and the 13 historical screenshot hashes. The education checks
  cover curriculum structure and Markdown links. The regression suite tests
  readiness and validation with disposable fixtures and checks lab command
  syntax. GitHub Actions runs these checks and committed whitespace validation
  on pull requests and pushes to `main`. See
  [Testing Before Commit](CONTRIBUTING.md#testing-before-commit).
- **Lab execution.** Follow the lab procedures and record evidence in the guest.
  See the [compatibility reference](docs/setup/compatibility.md) for the exact
  environments and scope of prior runtime checks.

---

## V1 Lab Topology

```text
MacBook Apple Silicon Host
macOS + UTM
        │
        │ UTM Shared/NAT Network
        │
        ▼
ARM64 Linux Security VM
        │
        ├── system baseline checks
        ├── network interface checks
        ├── open port/service checks
        ├── authentication log analysis
        └── basic security findings report
```

Optional V1.1 Lab 03 workflow:

```text
MacBook Apple Silicon Host
        │
        ▼
UTM Shared/NAT
        │
        ▼
Ubuntu ARM64 VM
        │
        ▼
SentinelLite AI
        │
        ├── doctor
        ├── demo using synthetic data
        ├── JSON report output
        └── static dashboard export
```

---

## Security Scope

ARM-SecNet is a defensive cybersecurity learning project.

It is intended for:

- Linux security learning
- safe local lab testing
- defensive investigation practice
- network visibility practice
- authentication log analysis
- system baseline review
- structured security reporting
- portfolio demonstration

It is not intended for:

- malware
- credential theft
- phishing
- backdoors
- unauthorized exploitation
- persistence payloads
- destructive automation
- public target scanning
- harmful offensive activity

All activities should remain inside the local authorized lab environment.

Use UTM Shared/NAT without port forwarding. Keep privileged exercises in the supplied isolated helper.

---

## Repository Structure

```text
arm-secnet/
├── README.md
├── docs/
│   ├── overview.md
│   ├── safety.md
│   ├── topology.md
│   ├── lecturer-summary.md
│   ├── v1-test-notes.md
│   ├── roadmap.md
│   ├── release-notes-v2.0-draft.md
│   ├── education/
│   │   ├── learner-guide.md
│   │   ├── instructor-guide.md
│   │   └── templates/
│   ├── demo/
│   │   └── v1-demo-script.md
│   ├── evidence/
│   │   ├── v1-screenshots.md
│   │   ├── v1.1-sentinellite-dashboard.md
│   │   └── screenshots/
│   │       ├── 01-arm64-hostnamectl.png
│   │       ├── 02-network-shared-nat.png
│   │       ├── 03-lab01-system-baseline.png
│   │       ├── 04-lab01-users-processes.png
│   │       ├── 05-auth-log-sudo-activity.png
│   │       └── v1.1-sentinellite/
│   │           ├── 01-vm-prerequisites.png
│   │           ├── 02-sentinellite-source.png
│   │           ├── 03-doctor.png
│   │           ├── 04-synthetic-demo.png
│   │           ├── 05-json-report-review.png
│   │           ├── 06-static-dashboard-terminal.png
│   │           ├── 07-static-dashboard-browser-summary.png
│   │           └── 08-static-dashboard-browser-alerts.png
│   ├── setup/
│   │   ├── macos-utm-setup.md
│   │   ├── arm64-linux-vm-setup.md
│   │   ├── compatibility.md
│   │   └── qualification.md
│   └── labs/
│       ├── lab-01-linux-baseline.md
│       ├── lab-02-auth-log-analysis.md
│       ├── lab-03-sentinellite-dashboard.md
│       ├── lab-04-linux-process-service-investigation.md
│       ├── lab-05-network-visibility-investigation.md
│       ├── lab-06-linux-firewall-fundamentals.md
│       ├── lab-07-defensive-packet-analysis.md
│       └── lab-08-guided-incident-investigation.md
├── scripts/
│   ├── check-readiness.py
│   ├── review-auth-logs.py
│   ├── isolated-network-lab.sh
│   ├── test-validation.sh
│   ├── validate-education.py
│   └── validate-lab.sh
├── .github/
│   └── workflows/
│       └── validate.yml
├── LICENSE
└── CONTRIBUTING.md
```

---

## Historical Release: V1.0.0 Documentation MVP

The historical `v1.0.0-docs-mvp` release includes:

- UTM setup guide for Apple Silicon macOS
- ARM64 Linux VM setup guide
- one concrete V1 lab topology
- safety rules for defensive lab work
- Lab 01: Linux baseline investigation
- Lab 02: authentication log analysis
- lecturer summary
- V1 test notes
- screenshot evidence from a real ARM64 VM test
- V1 demo script
- validation script with V1 documentation and evidence checks

The V1.0 release remains available here:

```text
https://github.com/kavisara-samarakoon/arm-secnet/releases/tag/v1.0.0-docs-mvp
```

---

## Project Direction

V2.0 is planned as a complete local-first defensive cybersecurity and networking
training product for Apple Silicon and ARM64 Linux. SentinelLite AI remains an
optional integration, and the core learning path requires no paid cloud services.

ARM-C0, the Azure/Terraform extension, is paused. See the [V2.0 roadmap](docs/roadmap.md)
for development batches and acceptance criteria.

---

## Safety Notice

ARM-SecNet follows a defensive-first approach.

Do not scan public targets, attack external systems, collect real credentials, run malware, create persistence, or expose the VM unnecessarily to the local network.

Use only local, authorized lab environments.

---

## Author

Kavisara Samarakoon  
Computer Networks Student, NSBM Green University  
External BIT Student, University of Moratuwa  
Career Direction: Cybersecurity Analyst and Network Engineer
