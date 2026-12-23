# Lab 08 — Guided Incident Investigation and Findings Report

## Learning Outcomes

- Form and test competing explanations for a reported local service failure.
- Build a UTC timeline that distinguishes guest history from controlled replays.
- Write evidence-backed findings with confidence, limitations and a proportionate
  follow-up that another analyst can verify.

## Prerequisites

Required after [Lab 07](lab-07-defensive-packet-analysis.md). Allow
60–75 minutes. Bring the ARM64 guest, your worksheets and findings from Labs 01,
02 and 04–07, and the [investigation report template](../education/templates/investigation-report.md).
Use the same tools and privileges as the earlier labs if you need to repeat
a controlled run.

## Authorized Scope

Follow the [safety rules](../safety.md). This is a simulated incident using the
local guest, selected learner evidence and the synthetic traffic from Labs 05–07.
Use read-only observation and the documented isolated tests. Escalate any real
unexpected observation to the instructor or VM owner after recording it. Leave
credentials, service configuration, access policy and existing logs intact.

## Practical Procedures

### 1. Open the case and state your hypotheses

**Simulated intake.** A learner reports that a known local HTTP check on
`127.0.0.1:18080` briefly failed during a firewall class. They give only the
destination and symptom, with no timestamp. Determine what your isolated
replay can establish. Record the missing intake timestamp and request the time,
zone, exact command, output and execution context as your first follow-up.
Use this lab's controlled results as evidence for the simulated case.

Start with a private worksheet. Record the guest alias, environment, scope and
review start. Write two plausible explanations, such as a missing listener or
a rejecting input rule. For each, predict what a listener snapshot, firewall
counter and packet trace might show. A reset or curl exit 7 can be consistent
with either explanation, depending on the context.

```bash
date -u '+%Y-%m-%dT%H:%M:%SZ'
uname -m
```

### 2. Build the timeline

Use the [worksheet](../education/templates/student-worksheet.md) to cite your
actual notes with an ID for each observation. Where a field is unavailable,
record its status and impact.

| Evidence | What to establish |
| --- | --- |
| Lab 01 baseline | Identify the dated guest baseline and one relevant service or listener observation. The temporary exercise service may be absent from this snapshot. |
| Lab 02 authentication review | Record the source, reviewed UTC window, collection activity and gaps. State whether the window can be compared with any case evidence. The undated intake cannot be placed inside the log window. |
| Labs 04 and 05 local observation | Use the PID and service context together with the Lab 05 socket and response results to explain what each tool can and cannot attribute. |
| Lab 06 firewall replay | Cite the isolated namespace, bound listener, HTTP success, reject with a matching counter, restored HTTP response and cleanup. |
| Lab 07 packet control | Cite the separate isolated run, the two destination ports and packet flags, the app and closed-port results, and the capture limits. |

Order observations by their recorded UTC time and identify each run by lab
and evidence ID. Include its namespace ID where reported. Linux can reuse an
ID after a namespace exits. Place the undated intake in its own row with time
unknown. If a required live observation is missing, repeat only the relevant
documented
exercise and label it as a new replay. A disabled runtime or a reference
example leaves the corresponding live observation unverified. Never align PIDs,
port numbers or timestamps across separate namespaces as proof of a shared
connection.

### 3. Write and peer-check the findings

Complete the [investigation report](../education/templates/investigation-report.md).
Use the following prompts for at least two findings.

1. Explain what the Lab 06 before, reject and recovery observations support about
   the replay. Point to the rule counter and explain how the three outcomes
   help distinguish a rejecting rule from a missing listener.
2. Explain what the Lab 07 control supports about a connection to a closed
   port. Describe why the packet evidence comes from a different run and
   cannot prove the cause of the reported event.

For each finding give the observation, interpretation, confidence and evidence
IDs. Explain what the available evidence says about the original report and
what remains unknown. Correlation with Lab 02 requires a known comparable time,
scope and usable records. Keep any authentication or compromise claim within
the evidence you reviewed. Recommend one read-only or isolated verification
step and name the observation that would change your conclusion.

Ask a peer or instructor to trace one finding from the report to the worksheet
without seeing raw logs. For self-study, repeat that trace from a reviewed copy
and record any correction.

## Evidence and Completion

Submit the timeline in your [worksheet](../education/templates/student-worksheet.md)
and the findings report through the venue specified in the
[learner guide](../education/learner-guide.md#submit-your-work). Apply the
[evidence checklist](../education/templates/evidence-checklist.md) and
[assessment rubric](../education/templates/assessment-rubric.md). Use a consistent
guest alias and redact account names, private paths, unrelated network details
and raw log or capture data.

- [ ] Record both hypotheses and build a timeline with UTC times, source coverage and gaps.
- [ ] Cite at least two findings and distinguish the firewall replay, closed-port control and undated intake.
- [ ] Give a confidence level and bounded follow-up and verify that the findings trace to reviewed evidence.
- [ ] Confirm cleanup for any reruns and document missing live observations.

## Troubleshooting and Compatibility

- If timestamps or time zones disagree, keep the source timestamps and state
  which order cannot be established. Use the fixed-window guidance in
  [Lab 02](lab-02-auth-log-analysis.md) for any authorized log review.
- If the report lacks direct support for a hypothesis, lower its confidence
  and identify the missing evidence. Use the documented procedure for any
  replay and follow that lab's cleanup.
- The report and worksheet are plain Markdown. Runtime observations inherit
  the environment and tool limitations of their originating lab. A completed
  write-up cannot substitute for blocked runtime validation. See
  [validation scope](../../README.md#validation) for qualification.

Review the [core submission instructions](../education/learner-guide.md#submit-your-work).
You can then explore [optional Lab 03](lab-03-sentinellite-dashboard.md) for a
separate synthetic reporting workflow.
