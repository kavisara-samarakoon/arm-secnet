# ARM-SecNet V2.0 Roadmap

ARM-P01 through ARM-P03 have merged. ARM-P04 is in progress.
The [draft release notes](release-notes-v2.0-draft.md) list the remaining
acceptance gates. Both [clean UTM runs](setup/qualification.md) are pending.
See the [compatibility reference](setup/compatibility.md) for prior evidence. **ARM-C0 is paused**
until the project owner explicitly resumes the Azure/Terraform extension.
Existing approval gates continue to apply.

V2.0 will give learners a complete local path from Apple Silicon and ARM64 Linux
setup through defensive investigation and reporting. The core curriculum must be
usable without a paid cloud service or a SentinelLite AI installation. SentinelLite
AI remains an optional local workflow.

## Development batches

| Batch | Scope | Acceptance evidence |
| --- | --- | --- |
| **ARM-P01 · Education Pack and Product Foundation** | Learner and instructor start guides, learning objectives, recommended lab sequence, reusable lab and report templates, and evidence guidance. Map the existing labs into the learning path and mark Lab 03 as optional. | A learner and an instructor can follow their entry points through the existing labs and identify prerequisites, expected outputs, and assessment criteria. Repository validation and the historical evidence integrity checks pass. |
| **ARM-P02 · Complete Defensive Lab Curriculum** | Extend the existing curriculum with local process and service observation, network visibility, firewall fundamentals, packet analysis using lab-generated traffic or fixtures, and a guided investigation that ends in a findings report. | Each lab documents its prerequisites, authorized lab boundary, expected observations, assessment criteria, and any cleanup. Representative ARM64 runs establish that the core curriculum can be completed without SentinelLite AI. |
| **ARM-P03 · Automation, Compatibility and Product Experience** | Automate repeatable setup checks and validation, improve learner navigation and troubleshooting, and document compatibility by environment. | Automated checks cover supported workflows and common failures. Compatibility claims cite specific tested environments, and the required components are documented separately from the optional SentinelLite workflow. |
| **ARM-P04 · End-to-End Qualification and V2.0 Release Readiness** | Qualify the full learning path on clean standard Ubuntu Server and Debian ARM64 guests under UTM, verify instructor materials, and prepare the V2.0 release candidate and notes. | Record clean-VM results for the core path, exact versions and results for any optional integration claims, and limitations for untested configurations. Submit the release candidate for explicit release approval. |

## Review and approval

- Deliver each milestone as one coherent implementation batch. Run applicable
  automated checks throughout development and in CI. Use one consolidated audit
  by a reviewer independent of implementation for each batch. Limit follow-up
  reviews to material findings and changes that warrant rechecking.
- Keep the existing Git and pull request process, CI requirements, defensive lab
  boundaries, evidence privacy rules, and release approval gates. Batch
  authorization covers implementation. Merge, evidence acceptance, and release
  decisions follow their existing approvals.
- Plan V2.0 as the next public release. Keep working batches and qualification
  candidates in the development workflow until release approval is granted.

## Accepted baseline

- V1.1 is the completed public release at tag
  `v1.1.0-sentinellite-dashboard-lab`. Its [release notes](release-notes-v1.1.0-sentinellite-dashboard-lab.md)
  record the published scope.
- ARM-M01 remains accepted. Its evidence and CI hardening was merged in PR #9
  at `126799b643707928c735c785265fd6909e04d274`.
- Preserve the [historical evidence](evidence/v1-screenshots.md), the
  [Lab 03 runtime record](evidence/v1.1-sentinellite-dashboard.md), and the
  [historical screenshot manifest](evidence/historical-screenshot-sha256.txt).
  Record new runs separately with the tested environment, version, and outcome.
