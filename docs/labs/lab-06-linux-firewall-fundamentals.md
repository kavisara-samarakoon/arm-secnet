# Lab 06 — Linux Firewall Fundamentals

## Learning Outcomes

- Explain how an nftables table, input chain, match, counter and verdict work together.
- Use a local before, during and after comparison to attribute a connection
  failure to a single rule.
- Verify that a firewall exercise stays isolated and that removal restores the
  expected behavior.

## Prerequisites

Required after [Lab 05](lab-05-network-visibility-investigation.md). Allow
40–50 minutes. Use the console of an authorized ARM64 Linux VM, a trusted copy
of this repository, and explicit permission to use `sudo` for the lab helper.
Use Bash, GNU coreutils, util-linux `unshare`, iproute2, Python 3, curl and
nftables. The guest kernel and security policy must permit network, PID and
mount namespaces and nftables. See the
[learner guide](../education/learner-guide.md#prepare-missing-tools) for package setup.

## Authorized Scope

Follow the [safety rules](../safety.md). Run the helper from the guest's
console, with its network kept on Shared/NAT and without forwarding or bridged
adapters. The helper works in a fresh, unnamed namespace with loopback as its
only active link and no default route. It changes only that namespace's
temporary nftables table.
Keep host and guest-wide firewall services, policies and rules intact. Use the
helper as written. Treat failed isolation checks as a stop condition.

## Practical Procedures

### 1. Observe the guest network before the exercise

From the repository root in the guest, as your regular user, run the following.
Record the timestamp, namespace and selected interface and route rows. The
empty-port check is a guest snapshot. Lab 06 uses a separate namespace, so an
existing guest listener is outside the exercise and should be left alone.

```bash
date -u '+%Y-%m-%dT%H:%M:%SZ'
readlink /proc/self/ns/net
ip -br link show
ip -4 route show
ip -6 route show
ss -H -ltn 'sport = :18080'
```

### 2. Run and explain the controlled rule

Read the [helper](../../scripts/isolated-network-lab.sh) before granting it
privileges. Run the block below and record whether both commands succeed.

```bash
if sudo -v; then
  helper_status=0
  sudo bash -p scripts/isolated-network-lab.sh firewall || helper_status=$?
  printf 'Helper exit: %s\n' "$helper_status"
else
  printf 'Authorization check failed (exit %s). Helper skipped.\n' "$?"
fi
```

`sudo -v` checks your approved administrative access. Bash privileged mode
ignores Bash startup environment hooks. The helper uses `unshare` to give the
exercise its own network and process namespaces and a private `/proc`. It
checks namespace identity and requires all links to be down and without
addresses at entry. It brings up only loopback and verifies that neither IP
family has a default route. Some kernels list built-in tunnel links. These must
stay down. Loopback can show `UNKNOWN` as its operational state even when
administratively up. Use the helper's `Only active link: lo` line to confirm that
check. If a check fails, the helper stops before starting the service or
applying the rule.

| Phase | What the helper does | Expected observation |
| --- | --- | --- |
| Before | Start a synthetic HTTP service on `127.0.0.1:18080` and request its test page directly. | Loopback listener belonging to the test process and HTTP 200 with the synthetic response. |
| With the rule | Check the proposed ruleset with `nft --check`, then load the IPv4 table `arm_secnet_lab06`. Its input chain has an accept policy. The rule matches loopback IPv4 TCP traffic to `127.0.0.1:18080`, counts it and rejects it with a TCP reset. Repeat the same request. | Curl exit 7 with no HTTP response. The reject rule's packet count is positive. Exit 7 alone cannot identify the cause. |
| After | Delete the named exercise table, check that the isolated ruleset is empty, and repeat the same request. | HTTP 200 and the original synthetic response return. |

A table groups rules and chains. An input base chain sees packets delivered to
local sockets in its namespace. The counter reports packets and bytes matching
the rule, and the reject verdict sends an explicit TCP reset. There is no
default drop policy and no netfilter service is enabled by the procedure.

### 3. Verify the guest boundary and cleanup

Record the printed helper command status or skipped result even on failure.
If sudo itself refuses the command, record the refusal and leave execution pending.
Use the printed status because later commands overwrite `$?`. Repeat Step 1 from the same
guest shell and compare namespace identity, interfaces, routes and the
filtered listener with your before snapshot.

```bash
date -u '+%Y-%m-%dT%H:%M:%SZ'
readlink /proc/self/ns/net
ip -br link show
ip -4 route show
ip -6 route show
ss -H -ltn 'sport = :18080'
```

The guest namespace must differ from the exercise namespace. Expect guest
interfaces, routes and the selected listener to be unaffected by the exercise.
Route expiry countdowns can change with time. Compare route destinations,
interfaces and next hops, and investigate any unexpected differences using
timings and the known VM state. The helper
bounds the run to 30 seconds before termination and allows up to three
additional seconds for forced termination. When the private PID namespace's
initial process exits, its service processes are stopped. The unpinned network
namespace and its remaining rules expire with their last reference. The helper
removes its private temporary directory on normal exit and handled failures.
The guest commands above check ordinary network state. They cannot see a
listener still running inside the exercise namespace. For an interrupted or
timed-out run, or a failure without confirmed cleanup, use the instructor procedure below to check private teardown.
For [guest qualification](../setup/qualification.md#verify-each-privileged-exercise),
the instructor must also compare guest policy before and after every attempt,
including failures, and verify private teardown even after success.

### Instructor check after an interrupted run

Save the helper's `Private temporary directory:` and `Exercise network
namespace:` lines from that run if they appeared. The helper prints the
directory before launching the exercise and prints the namespace only after
the isolation checks at entry. Keep identifiers from the same run. Wait at
least 33 seconds after the interruption or timeout before checking, allowing
for the helper's 30-second limit and three-second termination grace period.
Check at the ordinary guest console before retrying.

```bash
sudo lsns --type net --noheadings --output NS,PID
```

If the listing succeeds, look for the number inside `net:[…]` from
`Exercise network namespace:`, which differs from the guest's namespace
number. Absence shows that the listing found no live process in that
namespace. The helper does not name or pin its namespace. A matching row
needs investigation because Linux can reuse namespace numbers. An error,
incomplete listing, or missing exercise namespace identifier leaves this
check unverified. Keep the run evidence private.

If the helper printed a temporary path, replace the placeholder below with
that exact path, preserving the quotes.

```bash
sudo env LC_ALL=C ls -ld -- '/tmp/arm-secnet-network.REPLACE_ME'
```

For the recorded path, `No such file or directory` confirms the directory is
absent. A directory entry means cleanup is incomplete, and any other error
or missing path leaves the check unverified. The helper only prints its
success cleanup message on successful runs, so the message can be absent
even when failure cleanup worked. If either check is unresolved, hold the
retry and have the instructor inspect the disposable guest or replace it.
Avoid terminating processes or deleting paths based on guessed identifiers.

## Evidence and Completion

Explain the difference between a reject verdict and a silent drop. Identify
the listener and what stayed constant across the three requests. Pick the
observations that distinguish the temporary rule from a crashed HTTP server or
a request to the wrong port. Explain why this rule has no effect on SSH or the
Mac's firewall.

Use the [worksheet](../education/templates/student-worksheet.md),
[evidence checklist](../education/templates/evidence-checklist.md), and
[report](../education/templates/investigation-report.md). Save timestamped
excerpts of the namespace check, request outcomes, matched counter and cleanup.
Redact unrelated guest network details and avoid publishing full guest
rulesets. Apply the [assessment rubric](../education/templates/assessment-rubric.md).

- [ ] Demonstrate separate namespace identity, loopback as the only active link, and no default route, or document where isolation failed and stop.
- [ ] Explain the rule and cite the before, reject with counter, and recovery outcomes.
- [ ] Verify guest observations after the run and account for teardown and any failure.

## Troubleshooting and Compatibility

- `Operation not permitted` during `unshare` means the VM or execution
  environment denied a needed capability. Use an instructor-approved full
  Linux VM and record the blocked step. Avoid applying the rules in the guest
  namespace or loosening an existing security policy.
- If nftables fails its check or load, verify with the instructor that the guest
  kernel provides nftables. Preserve the actual error. A connection failure
  without a matching rule counter is insufficient evidence of filtering.
- If the helper times out or is interrupted, verify ordinary guest state and
  use the instructor teardown check before retrying. A forced kill of the
  outer helper or guest crash can leave its root-owned temporary directory.

The target is Ubuntu Server ARM64 with util-linux namespaces and kernel
nftables support. Debian ARM64 compatibility depends on its tools, kernel and
permissions. macOS and restricted containers are outside the lab procedure.
The loopback example covers a narrow input rule with an explicit rejection.
See [validation scope](../../README.md#validation) for qualification.

Continue with [Lab 07](lab-07-defensive-packet-analysis.md).
