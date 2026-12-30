# Student Worksheet

Copy once per lab. Keep the working copy private and submit a reviewed copy.

- Lab and student identifier
- Collection date and time zone. For Lab 02, record the collection start in UTC
- Lab 02 window type (assigned or self-selected), requested UTC start (inclusive),
  requested UTC end (exclusive), and Lab 01 baseline timestamp with its zone
- VM OS and version, architecture, network mode and relevant tool versions
- ARM-SecNet revision if available and any local edits affecting the instructions
- Authorized scope and investigation question

## Observation Log

Use a unique ID per entry. Prefix IDs with the lab and run when combining
worksheets, for example `L06-R1-E01`. Record empty output, errors and exit
codes. Capture `$?` immediately after the command of interest in Bash.
For Labs 05–07, include before and after checks, helper status if applicable
and cleanup evidence. Separate failed attempts from retries.

| ID | Time and zone | Step, command and source | Relevant output or artifact | Observation and limitation |
| --- | --- | --- | --- | --- |
| | | | | |

## Lab 02 Source Coverage

Copy one row per source. Record the actual read and filter outcomes separately.
Mark present-session snapshots and any additional login-history tools separately
from the historical window.

| Source and collection command | Available coverage and how you checked it | Actual records reviewed in the window | Missing, inaccessible or unreviewed records | Categories with no matches in usable evidence |
| --- | --- | --- | --- | --- |
| | | | | |

Use “unknown” if the source or requested interval lacks usable records. Use “no
matches” only for a completed check on usable records. An event's timestamp
does not establish the source's retention.

**Synthetic example.** The requested window is 09:00–09:30 UTC on 23 December.
The visible journal boot starts at 09:05. The journal query read timestamped
records from 09:05 through 09:29. The earlier five minutes are unavailable from
that boot. No SSH successes matched in the reviewed journal records.

| ID | Time and zone | Step, command and source | Relevant output or artifact | Observation and limitation |
| --- | --- | --- | --- | --- |
| E01 | 2026-12-23 09:10 UTC | Lab 02 Step 2 journal snapshot and classifier | `[session-opened] login[101]: pam_unix(login:session): session opened for user user-A` (VM `vm-A`, consistent aliases) | Local console session opened. Credential method unknown. This message follows the 09:00 UTC Lab 01 baseline. |

## Lab 08 Timeline

Use evidence IDs from the observation log or earlier worksheets. Preserve the
source scope and time zone, and record unavailable times explicitly.

| Time in UTC or unknown | Evidence ID and source | Guest, replay or control scope | Observation and gap |
| --- | --- | --- | --- |
| | | | |

## Reflection and Handoff

- Answer the lab questions using evidence IDs.
- List steps completed, skipped or blocked and describe any fallback.
- List the observations that support your conclusion and those needing follow-up.
- Review the [evidence checklist](evidence-checklist.md) before completing the
  [investigation report](investigation-report.md).
