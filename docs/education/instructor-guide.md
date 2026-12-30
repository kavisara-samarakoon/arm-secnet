# Instructor Start Guide

Use this guide to assess local defensive investigation and evidence-based
reporting. The required path is Labs 01, 02 and 04–08. Offer Lab 03 as an
optional extension after the core assessment.

This guide covers the V2.0 development curriculum. See the
[V1.1.0 release notes](../release-notes-v1.1.0-sentinellite-dashboard-lab.md)
for the published lab scope.

## Prepare the Class

1. Give students the [learner start guide](learner-guide.md) and publish the private
   submission channel, due dates and rubric before class.
2. Reserve setup time before the labs. Follow the [host and guest setup path](learner-guide.md#set-up-the-lab).
   Run the [readiness checker](../setup/arm64-linux-vm-setup.md#check-environment-readiness)
   as a regular user on the teaching image and have learners rerun it in their
   own guest. Confirm authorization, Shared/NAT without forwarding, the regular
   account, guest clock and recovery point. Review the [safety rules](../safety.md)
   before evidence collection.
3. Check the journal, any active authentication log, Python 3.10+ and repository copy
   on the teaching image. Provide both UTC bounds for an assigned window or have
   learners select a window using the Lab 02 directions. A quiet VM is a valid
   investigation subject.
   Ask students to explain evidence gaps without generating new failures or
   changing logging or SSH settings.
4. Prepare the [core packages](learner-guide.md#prepare-missing-tools) on the
   teaching image. Manage package preparation yourself for any existing guest
   with active firewall policies, or provide a fresh disposable image.
   At the VM console, verify that Labs 06 and 07 can create
   their namespaces with the documented sudo path and that the firewall and
   capture runs complete. Check guest policy and network state before and
   after every attempt, including failures. Verify private namespace,
   process and scratch-directory cleanup. Follow the qualification checklist
   for authorized interruption testing and record untested paths. Keep the guest on
   Shared/NAT without port forwarding.
5. Review the [compatibility reference](../setup/compatibility.md) before
   relying on an environment for assessment. For the optional lab, use
   the checker's `--with-sentinellite` flag and verify the separate installation
   path in [Lab 03](../labs/lab-03-sentinellite-dashboard.md). Plan for CLI review and
   HTML export on headless guests. A browser review can use the documented local
   workflow and should identify the viewing host.

For a new teaching image, use the [qualification checklist](../setup/qualification.md)
to rehearse the full sequence. Confirm two local terminals for Lab 05 before
class. Record any command substitutions separately. Provide a system with
the missing capability when live work is blocked. Keep engineering results,
independent student work and instructor review separately attributed.

## Suggested Sessions

| Session | Briefing | Practical | Debrief |
| --- | --- | --- | --- |
| Setup readiness | Review authorized scope and host/guest roles | Follow the setup guides and confirm architecture, networking and clock | Check the recovery point and evidence workspace |
| [Lab 01 · Required](../labs/lab-01-linux-baseline.md) | 10 min on baselines and evidence IDs | 30–40 min to collect a system baseline | 5–10 min to justify a conclusion and identify what needs follow-up |
| [Lab 02 · Required](../labs/lab-02-auth-log-analysis.md) | 10 min on log source, time range and event types | 30–40 min to classify available events and compare with Lab 01 | 5–10 min to discuss quiet logs and collection limits |
| [Lab 04 · Required](../labs/lab-04-linux-process-service-investigation.md) | 5–10 min on PIDs and unit state | 25 min to observe a transient process and correlate a unit and journal | 5–10 min on races and access limits |
| [Lab 05 · Required](../labs/lab-05-network-visibility-investigation.md) | 5–10 min on interfaces, routes and sockets | 25 min to observe loopback sockets and generate HTTP 200 and 404 | 5–10 min on application status versus TCP connectivity |
| [Lab 06 · Required](../labs/lab-06-linux-firewall-fundamentals.md) | 10 min on namespace isolation and rule evaluation | 25–30 min to compare requests, counter and cleanup | 5–10 min to discuss attribution and reject versus drop |
| [Lab 07 · Required](../labs/lab-07-defensive-packet-analysis.md) | 10 min on capture authorization, scope and flags | 25–30 min to collect and interpret the two test flows | 5–10 min on capture limits and what a reset can establish |
| [Lab 08 · Required](../labs/lab-08-guided-incident-investigation.md) | 10 min on the intake and hypotheses | 40–50 min to build a timeline and write findings | 10–15 min to trace findings to evidence and review confidence |
| [Lab 03 · Optional](../labs/lab-03-sentinellite-dashboard.md) | 10 min on artifact provenance and synthetic data | 30–40 min to check readiness, generate and review JSON, and export HTML | 5–10 min to compare the JSON and the static snapshot |

The lab times are estimates for prepared guests. Allow extra time for software
installation or VM troubleshooting.

## Assess the Core

Use the [assessment rubric](templates/assessment-rubric.md) separately for each
required lab. Review each worksheet alongside the report. Mark each criterion, cite
evidence IDs in feedback, and give a specific correction for each criterion below
the completion level. Check each required lab's checklist alongside the rubric.
An open gate blocks completion even when the numeric score reaches 8/10. A
documented fallback or unavailable result can meet an observation gate under
the rubric's rule. Firewall and capture execution require separate live
evidence. If the environment blocks either run, give feedback on interpretation
and mark the corresponding execution and boundary checks pending. Record the
optional lab separately.

- **Lab 01.** Expect timestamped architecture and OS evidence, selected users
  and privileges, process and service observations, and an explanation of
  listening addresses and ports. Spot-check a listener against the service
  evidence. Accept an unresolved association when the student explains the
  gap and suggests a bounded follow-up.
- **Lab 02.** Check the fixed UTC bounds, separate collection start time and each
  source's coverage, read and filter status, actual record span and gaps. Look
  for the console/PAM session path even if `last` or SSH is absent. Ask for a
  redacted classification or a documented account of an unavailable category.
  Check that “no matches” is limited to usable records, current sessions are
  separate, and the comparison
  labels pre-baseline and collection activity. Sparse logs can meet the
  practical gates when the student shows the checks and explains the limits.
- **Lab 04.** Check both observations of the learner's transient process and
  the time-bounded unit-to-PID association. Assess the distinction between a
  current failed-unit list, journal access and service health.
- **Lab 05.** Check that the live request followed a verified loopback listener
  owned by the test process. Ask how the learner distinguished listening from
  established sockets, interpreted the 404 and verified teardown.
- **Lab 06.** Check the isolated namespace and the guest before and after
  observations. Require the same target across HTTP success, a counted reject
  and recovery. Check table removal and ask what rules and processes are scoped
  to the disposable namespace.
- **Lab 07.** Check interface, both addresses, ports, flag mask, packet and
  time limits. Expect four scoped header rows and explanations for both
  flows. Check how the learner distinguished a closed port from the separate
  firewall replay and demonstrated cleanup.
- **Lab 08.** Trace two findings to worksheet IDs. Check hypotheses, chronological
  order and separation of runs, confidence, the missing intake timestamp and a
  bounded follow-up. Prior authentication evidence needs usable source coverage
  and a comparable time before it can support an attribution.
- **Optional Lab 03.** Check exact artifact provenance, `doctor` results, synthetic
  report review and the static export. Ask the student to explain the relationship
  between JSON and HTML. Record browser viewing separately when it was possible.
  The historical screenshots cover the recorded source commit and environment.
  Require separate evidence for a new wheel or tagged-source run.

## Review Evidence Safely

Use the [evidence checklist](templates/evidence-checklist.md). Verify the lab,
environment, command, timestamp, result and redaction for a sample from each
submission. Follow the report's citations back to the worksheet. Ask for a
sanitized excerpt or a local walkthrough if an observation needs clarification.
Collect the minimum evidence needed for assessment and follow the course's
retention rules. Pause assessment if scope or evidence safety needs review.
