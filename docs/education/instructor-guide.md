# Instructor Start Guide

Use this ARM-P01 teaching pack to assess local defensive observation,
authentication analysis and evidence-based reporting. The required path is
Labs 01 and 02. Offer Lab 03 as an optional extension after the core assessment.

## Prepare the Class

1. Give students the [learner start guide](learner-guide.md) and publish the private
   submission channel, due dates and rubric before class.
2. Reserve setup time before the labs. Check that every learner has an authorized
   Apple Silicon/UTM ARM64 VM, Shared/NAT networking, a regular lab account, a
   correct clock and permission to read the logs used in Lab 02. Review the
   [safety rules](../safety.md) before evidence collection.
3. Check the journal, active authentication log, Python 3.10+ and repository copy
   on the teaching image. Provide both UTC bounds for an assigned window or have
   learners select a window using the Lab 02 directions. A quiet VM is a valid
   investigation subject.
   Ask students to explain evidence gaps without generating new failures or
   changing logging or SSH settings.
4. For the optional lab, check Python and the separate installation path in
   [Lab 03](../labs/lab-03-sentinellite-dashboard.md). Plan for CLI review and
   HTML export on headless guests. A browser review can use the documented local
   workflow and should identify the viewing host.

## Suggested Sessions

| Session | Briefing | Practical | Debrief |
| --- | --- | --- | --- |
| Setup readiness | Review authorized scope and host/guest roles | Follow the setup guides and confirm architecture, networking and clock | Check the recovery point and evidence workspace |
| [Lab 01 · Required](../labs/lab-01-linux-baseline.md) | 10 min on baselines and evidence IDs | 30–40 min to collect a system baseline | 5–10 min to justify a conclusion and identify what needs follow-up |
| [Lab 02 · Required](../labs/lab-02-auth-log-analysis.md) | 10 min on log source, time range and event types | 30–40 min to classify available events and compare with Lab 01 | 5–10 min to discuss quiet logs and collection limits |
| [Lab 03 · Optional](../labs/lab-03-sentinellite-dashboard.md) | 10 min on artifact provenance and synthetic data | 30–40 min to check readiness, generate and review JSON, and export HTML | 5–10 min to compare the JSON and the static snapshot |

The lab times are estimates for prepared guests. Allow extra time for software
installation or VM troubleshooting.

## Assess the Core

Use the [assessment rubric](templates/assessment-rubric.md) separately for Labs 01
and 02. Review each worksheet alongside the report. Mark each criterion, cite
evidence IDs in feedback, and give a specific correction for each criterion below
the completion level. Check each required lab's checklist alongside the rubric.
An open gate blocks completion even when the numeric score reaches 8/10. A
documented fallback or unavailable result can meet a gate under the rubric's
rule. Record the optional lab separately.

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
