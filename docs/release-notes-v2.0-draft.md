# ARM-SecNet V2.0 release notes

**Unpublished draft · Qualification pending**

V2.0 brings the local ARM64 learning path from setup through a guided
investigation. Begin with the [learner guide](education/learner-guide.md)
or the [instructor guide](education/instructor-guide.md). The published
[V1.1 release](release-notes-v1.1.0-sentinellite-dashboard-lab.md) remains
available with its own evidence and scope.

## Changes since V1.1

- Seven required labs in order **01 → 02 → 04 → 05 → 06 → 07 → 08**.
  Build a baseline, review authentication evidence in a fixed UTC window,
  investigate processes and services, and correlate sockets with local HTTP.
  Compare a counted firewall rejection with a separate closed-port capture,
  then write a findings report that distinguishes replay from attribution.
- Regular-user prerequisite checks, source coverage guidance, troubleshooting,
  private evidence handling and explicit teardown checks.
- Reusable worksheets, reporting templates, an assessment rubric and
  instructor verification steps. Repository tests cover curriculum navigation,
  readiness, log handling, procedure syntax and historical screenshot integrity.

## Getting started and upgrading

Follow the [setup path](../README.md#full-setup-path) with an authorized ARM64
Linux guest and Python 3.10 or newer. Use the distribution's maintained
interpreter. Prepare dependencies before the exercises. Labs 06 and 07
require approved guest privileges and private Linux namespaces. The core
requires no cloud account, paid service or SentinelLite installation.

Existing learners should keep old evidence with its original version. Use a
separate trusted copy of the new materials, check readiness again and collect
a fresh dated baseline. Keep [Lab 03](labs/lab-03-sentinellite-dashboard.md)
optional and separate. Its historical screenshots cover an earlier source
revision. New wheel or tagged-source results require their own evidence.

## Known limitations

- [Compatibility records](setup/compatibility.md) distinguish prior targeted
  checks from the two pending clean UTM installations. Other images can differ
  in package availability, service state, log retention and namespace policy.
- An available command does not establish runtime privileges or log coverage.
  Yearless file timestamps and unsupported formats leave evidence gaps.
- The local HTTP service and isolated capture cover the exercise endpoints
  only. Neither identifies the cause of an undated incident.

## Before publication

- [ ] Record the reviewed candidate commit and tree and resolve material
  findings from the independent batch audit.
- [ ] Complete the [clean guest checklist](setup/qualification.md) on both
  target installations. Record exact versions, deviations, outcomes and
  remaining limitations. Verify instructor assessment against reviewed work.
- [ ] Confirm [local validation](../CONTRIBUTING.md#testing-before-commit),
  pull request CI and the corresponding main push CI for the approved changes.
  Recheck affected gates after any candidate changes.
- [ ] Obtain explicit acceptance of evidence and release approval. Finalize
  these notes against the approved revision before publication.
