# Lab 03 — SentinelLite AI Local CLI and Static Dashboard

**Optional · 45–60 minutes after the core, with prerequisites prepared**

See the [learner guide](../education/learner-guide.md) for the core path and submission
instructions.

## 1. Purpose and Learning Objectives

After completing this lab, you should be able to:

- record the provenance of a local SentinelLite install and interpret readiness results
- review the generated JSON and identify its synthetic inputs and example alerts
- export static HTML and explain how its displayed results relate to the saved report

This ARM-SecNet V1.1 documentation addition describes an optional SentinelLite AI demo
inside the Ubuntu ARM64 lab VM. ARM-SecNet provides the Apple Silicon / UTM / ARM64 lab
environment. SentinelLite AI provides the optional local defensive observation,
report-review, and dashboard CLI. They remain separate repositories with no runtime
dependency between them.

ARM-SecNet V1.0 remains the historical documentation MVP with two tested labs. This guide
is included in the published
[ARM-SecNet V1.1.0 SentinelLite Dashboard Lab release](https://github.com/kavisara-samarakoon/arm-secnet/releases/tag/v1.1.0-sentinellite-dashboard-lab).
Runtime evidence for one Ubuntu ARM64 VM run is recorded in
[docs/evidence/v1.1-sentinellite-dashboard.md](../evidence/v1.1-sentinellite-dashboard.md).
That result applies only to the recorded VM and source commit, not all ARM64 environments.

SentinelLite AI `v1.2.0-beta` is now the published dashboard milestone, released as a
[GitHub pre-release](https://github.com/kavisara-samarakoon/sentinellite-ai/releases/tag/v1.2.0-beta)
at `2026-09-12T05:37:29Z`. Its wheel includes `doctor`, `demo`, and `dashboard export`.
Use that wheel or the `v1.2.0-beta` release tag for new runs.

The existing screenshots were recorded before publication using source commit
`d1775f0ca09d714f5ed9d681af90f216c1c39e8e` on one Ubuntu 26.04 LTS aarch64 VM. That source
already contained the exporter, while its CLI version showed `SentinelLite AI v1.1.0-beta`.
The screenshots do not validate the exact v1.2.0-beta release wheel. Record new runs separately.

## 2. Safety Scope

- Work only inside your local, authorized Ubuntu ARM64 lab VM using UTM Shared/NAT.
- Use a normal user account. Do not run SentinelLite with root privileges for this lab.
- `doctor` checks local installation readiness; it does not assess endpoint security.
- `demo` processes bundled synthetic fixture data only. It does not read real logs,
  observe processes, network connections or files, or send network traffic.
- `dashboard export` reads existing local JSON reports only and writes a static HTML
  snapshot. It does not modify the source reports, start a server, open a browser,
  make network requests, or provide live monitoring. The HTML uses embedded CSS, with
  no external scripts, styles, fonts, tracking or other resources. Report-derived text
  is escaped and raw evidence is omitted.
- This workflow performs no endpoint observation, scanning, exploitation, firewall
  changes, process killing, or automatic remediation. Do not substitute observation
  commands or real host logs for the synthetic demo.
- Neither this lab nor its dashboard provides production monitoring, EDR, antivirus,
  a SIEM, a SOC platform, a malware remover, or enterprise security protection.
  Explanations are deterministic local templates, not real AI/LLM execution.

Source downloads and package installation need network access. The SentinelLite demo and
dashboard workflow itself does not send network traffic. Follow the existing
[ARM-SecNet safety rules](../safety.md).

## 3. Prerequisites

- Apple Silicon Mac with UTM
- An authorized Ubuntu ARM64 VM prepared using the
  [VM setup guide](../setup/arm64-linux-vm-setup.md)
- Python 3.11 or newer and virtual-environment support with pip inside the VM. Git is needed for the tagged-source path
- A writable home directory and temporary directory
- Network access for downloading the release wheel or trusted source and Python dependencies
- A graphical browser for manually viewing local HTML, if a dashboard screenshot is needed

Run inside the Ubuntu VM terminal:

```bash
uname -m
python3 --version
git --version  # Only for the tagged-source path
```

Expect `aarch64` and Python 3.11 or newer. Correct the VM architecture or Python setup
before proceeding if those requirements are not met. Architecture output alone is not
proof of successful application validation.

## 4. Install SentinelLite v1.2.0-beta

Choose one path inside the VM. Use a separate installation directory outside ARM-SecNet.
If a directory below already exists, review its contents and use a fresh directory name
if needed; do not overwrite an existing environment or reset someone else's checkout.

### A) Published Wheel for Repeat Validation

Create a dedicated virtual environment and install the published GitHub release asset.
The URL pins the wheel's SHA256 digest so pip checks the downloaded artifact:

```bash
mkdir -p "$HOME/lab-tools/sentinellite-v1.2.0-beta-wheel"
cd "$HOME/lab-tools/sentinellite-v1.2.0-beta-wheel"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install 'https://github.com/kavisara-samarakoon/sentinellite-ai/releases/download/v1.2.0-beta/sentinellite_ai-1.2.0b0-py3-none-any.whl#sha256=fc8c647921d1d2575cb0ac25e1a7f32191e8ea8e0363a90a4728bf59dae4ba15'
python -m pip check
python -m pip show sentinellite-ai
```

Save the release URL, wheel filename, SHA256 digest, and install output with the new run's
evidence. The package version is `1.2.0b0`, the Python packaging form of `v1.2.0-beta`.
This pins the SentinelLite wheel, not every dependency or the VM environment.

### B) Release-Tag Source for Development and Provenance

Create a separate checkout at the published tag:

```bash
mkdir -p "$HOME/lab-tools"
cd "$HOME/lab-tools"
git clone --branch v1.2.0-beta --single-branch https://github.com/kavisara-samarakoon/sentinellite-ai.git sentinellite-v1.2.0-beta-source
cd sentinellite-v1.2.0-beta-source
git rev-parse refs/tags/v1.2.0-beta
git rev-parse HEAD
```

Expect tag object `548c4ce46de9dbbf52cf43fd9f5cb541224fa03f` and target commit
`d60813350cbb2b1e09ed99c6afa15442f280e043`, respectively. Stop and resolve any mismatch
before installation. A detached HEAD at the tag is expected. Save both hashes with your
evidence, then install the tagged source:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
python -m pip check
```

`pip install -e .` installs the local tagged source and its Python dependencies; it does
not install ARM-SecNet as a dependency. Record `git status --short` as well as the tag and
commit. Development edits change the installed code and must be disclosed in the new
run's evidence; an edited checkout is not validation of the unmodified release tag.

### Verify Either Installation

```bash
command -v python
command -v sentinellite
sentinellite --version
sentinellite dashboard export --help
```

Both commands should resolve inside the selected `.venv`, the CLI should report
`SentinelLite AI v1.2.0-beta`, and dashboard help should be available. Keep this virtual
environment active in the same terminal for the remaining steps. Version output alone
does not establish exact artifact provenance; retain the wheel/hash or tag/commit record.

## 5. Run the Safe CLI and Dashboard Demo

Create a fresh output directory so existing reports cannot enter the demonstration:

```bash
lab_output="$(mktemp -d /tmp/arm-secnet-sentinellite.XXXXXX)"
cd "$lab_output"
printf 'Lab output directory: %s\n' "$lab_output"
```

Keep the printed path. The following commands use default paths relative to this directory:

```bash
sentinellite doctor
sentinellite demo
sentinellite dashboard export
```

`doctor` reports versions, platform, architecture, default configuration, dependency
imports, and report-directory write access. Its temporary write probe is removed after
the check. Review every PASS/WARNING/FAIL result; a failure means the installation needs
attention, not that the VM is compromised. Exit code 0 allows passes or warnings, while
failures return code 1.

`demo` should report three synthetic authentication events and three example alerts with
v1.2.0-beta, then print the saved JSON path and report-review commands. These
records describe fixture activity, not real events observed on the VM.

`dashboard export` reads the existing JSON files in `reports` and writes
`reports/dashboard.html`. It does not collect events, rescan the host, or regenerate alert
explanations. By default it displays at most 25 reports and 25 combined alerts, sorted
newest first when timestamps are available. Invalid reports are skipped. The fresh demo
directory should contain one valid report with three alerts.

The explicit equivalent is:

```bash
sentinellite dashboard export --reports-dir reports --output reports/dashboard.html --limit 25
```

Review the same saved report in the terminal:

```bash
sentinellite reports list
sentinellite reports show "<REPORT_PATH>"
```

Replace `<REPORT_PATH>` with the actual JSON path printed by `demo`. Do not pass the HTML
file to `reports show`; that command reviews JSON reports.

## 6. View the Static HTML Manually

Print the full dashboard path:

```bash
printf '%s\n' "$lab_output/reports/dashboard.html"
```

Use the VM browser's **Open File** action to open that HTML file manually. No local web
server, port forwarding, or browser launch command is needed. The page should show:

- Title: **SentinelLite AI Local Dashboard**
- Banner: **Local static report viewer. No live monitoring, no network activity, no automatic remediation.**
- One loaded report and three displayed synthetic alerts for a fresh run
- Highest displayed severity, latest report time, and severity/rule/module counts
- A latest-alerts table and the saved-report list
- Footer: **Generated from local SentinelLite AI JSON reports.**

The dashboard is a snapshot. It does not refresh itself; exporting again creates a new
snapshot from stored reports. Alert counts and breakdowns describe the displayed selection;
the loaded-report count includes all compatible reports in the selected directory.

On an Ubuntu Server VM without a graphical browser, retain the CLI evidence. If an
authorized local shared folder is already configured, you may copy only the synthetic
`dashboard.html` there and open it manually on the Mac. Record that screenshot as a host
view of VM-generated output; it does not demonstrate browser rendering inside the VM.
Do not start a server or expose the VM to obtain a screenshot.

## 7. Evidence and Completion

Record the run in the [student worksheet](../education/templates/student-worksheet.md)
and summarize it in the [investigation report](../education/templates/investigation-report.md).
Apply the [evidence checklist](../education/templates/evidence-checklist.md) before sharing.

Complete one installation path, review readiness and any warnings, generate and review
the synthetic JSON, and export local HTML. If the installed version or number of
reports or alerts differs from the expected result, document the difference and
investigate it using the troubleshooting section. Record any skipped browser view
separately. The [assessment rubric](../education/templates/assessment-rubric.md)
can be used for optional feedback.

- [ ] Record date, VM OS, architecture, Python version, and UTM Shared/NAT setup.
- [ ] Record the ARM-SecNet branch/commit and the chosen SentinelLite installation path:
  wheel URL/filename/SHA256, or release tag/tag object/source commit and checkout changes.
- [ ] Capture `sentinellite --version` and `dashboard export --help` output.
- [ ] Capture `doctor` results, including any warnings or failures.
- [ ] Capture `demo` output and identify the report as synthetic.
- [ ] Capture `reports list` and `reports show` for that generated JSON report.
- [ ] Capture dashboard export success and, if viewed, the local HTML view and viewing host.
- [ ] Record command outcomes and any limitations; do not mark skipped steps as passed.
- [ ] Review evidence before sharing and redact personal paths or host identifiers.

Use the [V1.1 runtime evidence record](../evidence/v1.1-sentinellite-dashboard.md) as a
reference when recording results for additional runs. Save new evidence separately;
do not replace the historical screenshots or relabel them as v1.2.0-beta wheel validation.
Run `git branch --show-current` and `git rev-parse HEAD` from each repository's own checkout
when recording its provenance. The source-tag path has a detached HEAD; the wheel path
has no SentinelLite checkout and uses the artifact provenance instead.
Do not copy real host reports into either repository.

## 8. Reflection Questions

1. Which evidence identifies your exact installation? Which details identify the VM?
2. What did `doctor` check, and what did any warning mean for this run?
3. How do the synthetic JSON results relate to the static HTML? What can you conclude
   from the CLI and export if you could not view the dashboard in a browser?

### Screenshots for a Repeat Runtime Evidence Record

For a full repeat runtime evidence record, use the following eight reference captures.
The historical evidence record links all eight screenshots from the recorded run.

1. VM prerequisites
2. SentinelLite installation and command availability
3. Doctor results
4. Synthetic demo output
5. JSON report review
6. Terminal dashboard export
7. Browser summary
8. Browser alerts and report table

## 9. Troubleshooting

| Symptom | Action |
|---|---|
| Architecture is not `aarch64` | Check that these commands are running inside the Ubuntu ARM64 VM. |
| Python is older than 3.11, or `venv` is unavailable | Complete Python and virtual-environment prerequisites using the VM's normal setup process, then recreate the lab environment. |
| `dashboard` is an unknown command | You may be using v1.1.0-beta or older, the wrong virtual environment, or a stale install. Check `command -v python`, `command -v sentinellite`, and `sentinellite --version`. Activate the selected v1.2.0-beta environment and reinstall: rerun Path A's pinned wheel install with `--force-reinstall`, or run `python -m pip install --force-reinstall -e .` from Path B's verified tag checkout. Then repeat `python -m pip check` and dashboard help. |
| `sentinellite` is not found | Reactivate the chosen environment in the current shell: `source "$HOME/lab-tools/sentinellite-v1.2.0-beta-wheel/.venv/bin/activate"` for Path A, or `source "$HOME/lab-tools/sentinellite-v1.2.0-beta-source/.venv/bin/activate"` for Path B. Use your actual directory if you chose another name. |
| Doctor reports an import failure | Run `python -m pip check` in the active environment and repair the chosen wheel or tagged-source installation. Typer and Rich must be installed for the CLI to start at all. |
| Doctor or export reports a write error | Use a fresh writable lab output directory. Do not use root privileges or change host file permissions to force the demo. |
| Dashboard says no reports were found | Check `pwd` and `sentinellite reports list`; run the synthetic demo from the same isolated output directory before exporting. |
| Export reports skipped files | Review the selected report directory. A fresh synthetic demo avoids unrelated, incompatible or malformed JSON. Do not edit real reports to make them load. |
| Dashboard does not change | It is static HTML. Export again after creating a new synthetic report, then reopen or reload the local file manually. |
| No VM graphical browser | Use the documented local shared-folder option or record the browser step as not performed. |
| `lab_output` is unset after reopening the terminal | Use the exact temporary path recorded earlier; do not guess a path for cleanup. Reactivate the chosen virtual environment before running more commands. |

## 10. Cleanup Commands

After saving any intended evidence, review and remove only the generated demo output.
Run this in the original VM terminal where `lab_output` was set. Each `rm -i` prompts
before deleting a file; `rmdir` removes only empty directories. This does not remove the
SentinelLite checkout, its virtual environment, or ARM-SecNet files.

```bash
cd "$HOME"
case "${lab_output:-}" in
  /tmp/arm-secnet-sentinellite.??????)
    printf 'Reviewing generated output in: %s\n' "$lab_output"
    ls -la -- "$lab_output/reports"
    rm -i -- "$lab_output/reports/dashboard.html"
    rm -i -- "$lab_output"/reports/alerts-*.json
    rmdir -- "$lab_output/reports" "$lab_output"
    ;;
  *)
    printf 'Cleanup skipped: use the exact lab output directory recorded earlier.\n'
    ;;
esac
deactivate
unset lab_output
```

If a file is absent or you decline deletion, a cleanup command may report an error. Review
the remaining files manually; do not replace these commands with recursive forced deletion.

## 11. What This Proves for ARM-SecNet

The recorded run demonstrates local readiness checks, synthetic fixture processing, JSON
review, standalone static dashboard export and browser viewing on one Ubuntu ARM64 VM
with the recorded SentinelLite source. Repeat runs on other environments need their own evidence.

It connects ARM-SecNet's lab environment to an optional tool workflow without merging
repositories or adding a runtime dependency. It does not prove live endpoint protection,
threat detection effectiveness, production readiness, real AI/LLM capability, or universal
ARM64 compatibility. Adding this guide and passing repository file checks alone does not
prove the VM workflow has run; record actual results separately before claiming validation.
