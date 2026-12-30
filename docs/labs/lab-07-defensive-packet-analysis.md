# Lab 07 — Defensive Packet Analysis

## Learning Outcomes

- Define and verify a narrow capture scope before generating test traffic.
- Read TCP endpoints and flags to compare a successful connection setup with a
  refused connection.
- Explain how capture filters and limits constrain a finding.

## Prerequisites

Required after [Lab 06](lab-06-linux-firewall-fundamentals.md). Allow
40–50 minutes. Use the same authorized ARM64 Linux guest, a trusted repository
copy, and approved `sudo`. Use Bash, GNU coreutils, util-linux `unshare`,
iproute2, Python 3, curl and tcpdump with libpcap immediate-mode support.
The guest must permit private namespaces and packet capture. See the
[learner guide](../education/learner-guide.md#prepare-missing-tools) for package setup.

## Authorized Scope

Follow the [safety rules](../safety.md). Use the supplied helper and only its
synthetic HTTP test traffic in a fresh namespace whose only active link is
loopback. Never capture on the guest's normal loopback, its network adapter,
a shared network, or the host. Upload only reviewed header excerpts.
Keep any raw capture private.

## Practical Procedures

### 1. Review and record the capture boundary

Read `capture_exercise` in the [helper](../../scripts/isolated-network-lab.sh).
Write down the interface, addresses, ports, flags and limits before running it.

| Control | What it does |
| --- | --- |
| Separate PID and network namespaces | Start the same bounded environment used in Lab 06. The helper verifies that its network namespace differs from the caller's, that loopback is the only active link, and that there are no default IPv4 or IPv6 routes. |
| `-i lo -p -nn` | Read the isolated loopback interface without requesting promiscuous mode. Keep addresses and port numbers numeric. |
| IPv4/TCP filter | Require both endpoints to be `127.0.0.1`, one port to be `18080` or `18081`, and the SYN or RST bit to be set. The mask `0x06` checks those two bits in TCP header byte 13. |
| `--immediate-mode -s 96 -c 4` | Deliver matching packets promptly, limit each saved packet to 96 bytes, and stop after four packets. The exercise has a 30-second outer timeout if fewer arrive. |
| `-w -` then `-r -` | Write pcap to a private temporary file via standard output, then read it from standard input to display decoded headers with UTC timestamps. The helper removes the pcap during teardown. |

A byte limit bounds collection size. It does not guarantee that packet data
would be safe to publish. Here the isolated traffic and SYN/RST filter constrain
what is available to capture. The procedure requests no raw-payload display.

### 2. Generate and read the controlled traffic

From the repository root in the guest, record any pre-existing listeners on
the two ports before starting the exercise. Record the ordinary namespace,
interfaces and routes for comparison after the run.

```bash
date -u '+%Y-%m-%dT%H:%M:%SZ'
readlink /proc/self/ns/net
ip -br link show
ip -4 route show
ip -6 route show
ss -H -ltn '( sport = :18080 or sport = :18081 )'
```

Run the next block. The helper checks
that the server owns the expected listener, that port `18081` has no listener,
and that tcpdump reports readiness before making the two requests.

```bash
if sudo -v; then
  helper_status=0
  sudo bash -p scripts/isolated-network-lab.sh capture || helper_status=$?
  printf 'Helper exit: %s\n' "$helper_status"
else
  printf 'Authorization check failed (exit %s). Helper skipped.\n' "$?"
fi
```

The request to `18080` should return HTTP 200 and the synthetic body. The
request to closed port `18081` should fail to connect. Record the capture
summary, status and the decoded headers. Use the saved packet count for this
exercise. The kernel's separate count of packets received by the filter can
be higher on loopback. Use the following as an illustration
of directions and flags. Your actual ephemeral ports and timestamps will vary.

```text
127.0.0.1.41020 > 127.0.0.1.18080: Flags [S]
127.0.0.1.18080 > 127.0.0.1.41020: Flags [S.]
127.0.0.1.41034 > 127.0.0.1.18081: Flags [S]
127.0.0.1.18081 > 127.0.0.1.41034: Flags [R.]
```

`[S]` is SYN, `[S.]` is SYN+ACK, and `[R.]` is RST+ACK. The dot denotes
ACK. The filter omits the standalone ACK that would finish the handshake. Use
the separate curl outcome to support the HTTP finding. A reset can have other
causes. Here the closed-port check and the request result support the
closed-port interpretation.

### 3. Check scope and teardown

Save the relevant text before closing the terminal. Confirm four packets were
captured, both endpoints of every printed row are loopback, each row contains a
lab port and a SYN or RST flag, and the helper confirms teardown. Record the
printed command status or skipped result. A sudo refusal leaves execution
pending. The helper checks the decoder exit and requires four nonblank,
newline-terminated rows. Pair the addresses, ports and flags yourself to
confirm the two expected flows. Leave missing or ambiguous pairs unresolved.
Compare the following with your pre-run snapshot even on failure.

```bash
date -u '+%Y-%m-%dT%H:%M:%SZ'
readlink /proc/self/ns/net
ip -br link show
ip -4 route show
ip -6 route show
ss -H -ltn '( sport = :18080 or sport = :18081 )'
```

The final `ss` runs back in the guest namespace. It should show only the
pre-existing guest listeners recorded before Step 2, if any. Leave existing
listeners intact. This comparison checks ordinary guest state. After a timeout,
interruption or uncertain cleanup, have the instructor check the reported private namespace and
temporary directory using the
[interrupted-run procedure](lab-06-linux-firewall-fundamentals.md#instructor-check-after-an-interrupted-run).
For [guest qualification](../setup/qualification.md#verify-each-privileged-exercise),
repeat the instructor policy comparison and private teardown checks for
each successful or failed capture attempt.

## Evidence and Completion

Pair each packet with its flow using the client port. Estimate the delay from
SYN to response in one flow and label it as a measurement from this local
capture. Explain which missing packets the filter accounts for. Compare the
closed-port result with the similar client failure caused by Lab 06's reject
rule and identify what additional evidence distinguishes the cases.

Use the [worksheet](../education/templates/student-worksheet.md),
[evidence checklist](../education/templates/evidence-checklist.md),
[report](../education/templates/investigation-report.md), and
[assessment rubric](../education/templates/assessment-rubric.md). Record UTC,
tool versions, capture scope and limits, request outcomes and the relevant
decoded rows. Share the minimum reviewed text, with private terminal context
removed.

- [ ] Document the interface, filter, size and time bounds and confirm the namespace boundary.
- [ ] Explain both flows and support the interpretation with packet flags and application outcomes.
- [ ] Verify teardown, and distinguish a partial or absent capture from a verified result.

## Troubleshooting and Compatibility

If initialization fails, record the error and stop. If the helper times out or
outputs fewer than four packets, treat it as incomplete and keep the failure
as evidence. Verify package versions and use a fresh isolated run. Keep the
filter and interface unchanged. If the approved live environment is
unavailable, use the illustrated rows for interpretation practice and label
them as examples. The live capture, timing, boundary and cleanup checks remain
unverified in that case.

The target is Ubuntu Server ARM64 with Linux namespaces, tcpdump and libpcap.
Output formatting and timestamp precision vary by version. The exercise covers
selected IPv4/TCP flags on isolated loopback. See
[validation scope](../../README.md#validation) for qualification.

Continue with [Lab 08](lab-08-guided-incident-investigation.md).
