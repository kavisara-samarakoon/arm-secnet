# Lab 05 — Network Visibility and Investigation

## Learning Outcomes

- Read local IPv4 and IPv6 addresses, routes and TCP/UDP socket snapshots.
- Distinguish a TCP listener from an established connection and correlate a
  listener with its owning test process.
- Explain how a loopback bind limits reachability and why a route display alone
  cannot prove connectivity or exposure.

## Prerequisites

Required after [Lab 04](lab-04-linux-process-service-investigation.md). Allow
35–45 minutes. Use the same authorized ARM64 Linux VM, a regular lab account,
Bash, Python 3, `ip` and `ss` from iproute2, GNU `timeout`, and `curl`.
Open two Bash terminals as the same user in the guest. On a text console,
send Ctrl+Alt+F2 and Ctrl+Alt+F3 if the guest provides virtual consoles.
Sign in separately and verify you can switch back before the timed step.
For a serial-only console, use two panes in an available terminal multiplexer
or ask the instructor for a second local console. Leave SSH settings alone.
Keep the dated
[Lab 01 network notes](lab-01-linux-baseline.md).

## Authorized Scope

Use the [safety rules](../safety.md). View this VM's settings and use a synthetic
HTTP server on IPv4 loopback `127.0.0.1:18080`. Leave VM routes, adapters,
firewalls and services unchanged. Use Shared/NAT for setup with no port
forwarding. The exercise makes requests only to its own loopback listener.

## Practical Procedures

### 1. Collect a guest network snapshot

```bash
date -u '+%Y-%m-%dT%H:%M:%SZ'
ip -br address show
ip -4 route show
ip -6 route show
ss -ltn
ss -lun
ss -H -ltn 'sport = :18080'
```

`ip -br address` summarizes interfaces, their states and assigned addresses.
Identify `lo` and any Shared/NAT interface. Route rows show where the kernel
would send traffic. A default route can be missing, especially for IPv6.
`ss -ltn` lists TCP listeners numerically and `ss -lun` lists local
connectionless UDP sockets. Look for a specific address, a wildcard such as
`0.0.0.0`, or a loopback address. `-H` hides the header. The last command
should return no rows. If it prints a listener or errors, stop the live
exercise and ask the VM owner to resolve it. Leave the other listener alone.

### 2. Start the synthetic listener

In terminal A run the whole block and wait for Python's serving message. It
should name `127.0.0.1` and port `18080`. If the server reports a bind error,
stop here.

```bash
(
  set -eu
  umask 077
  site=$(mktemp -d /tmp/arm-secnet-lab05.XXXXXXXX)
  trap 'rm -f -- "$site/index.html"; rmdir -- "$site"' EXIT
  printf 'ARM-SecNet synthetic response\n' > "$site/index.html"
  printf 'Temporary site: %s\n' "$site"
  timeout --foreground --kill-after=2s 180s \
    python3 -I -u -m http.server 18080 --bind 127.0.0.1 --directory "$site"
)
```

The private directory contains one synthetic file. Python serves just that
directory, and the explicit bind keeps it on guest loopback. The foreground
server runs for up to three minutes.

### 3. Correlate sockets and application results

In terminal B require one `LISTEN` row. After the two queue counts the local
endpoint must be exactly `127.0.0.1:18080`. Ignore matches in the peer field.
Require a single owner, for example `users:(("python3",pid=123,fd=3))`.
Use the complete numeric `pid=` field outside the quoted name to replace
`123` below. Skip the requests if the structure is unclear, the name contains
misleading field text or several owners appear.
In the `ps` output, verify that the user is your lab account and that the
command's `--directory` matches the unique path printed in terminal A.
Use `-ww` so a narrow console does not hide the directory. Compare the UID
with `id -u`. If the lookup fails, ownership is hidden, there is more than
one listener, or the path differs, skip the requests and go to cleanup.

```bash
date -u '+%Y-%m-%dT%H:%M:%SZ'
ss -H -ltnp 'sport = :18080'
```

```bash
id -u
ps -ww -p 123 -o pid,uid,user,args
```

With the server still running, use the commands below. The Python block holds
a TCP connection open while `ss` runs. It closes the socket when the block ends.
Look for an established connection, with that port on one side and an
ephemeral client port on the other. The guest can show both directions because
both endpoints are local.

```bash
python3 -I - <<'PY'
import socket
import subprocess

with socket.create_connection(("127.0.0.1", 18080), timeout=2):
    subprocess.run(["ss", "-tn", "state", "established",
                    "( sport = :18080 or dport = :18080 )"], check=True)
PY
curl -q --noproxy '*' --max-time 4 --silent --show-error --fail \
  --write-out 'HTTP %{http_code}\n' http://127.0.0.1:18080/
curl -q --noproxy '*' --max-time 4 --silent --show-error --output /dev/null \
  --write-out 'HTTP %{http_code}\n' http://127.0.0.1:18080/missing
```

The established-state filter can omit the state column because all returned
rows already match that state. The first `curl` should show the synthetic
response and HTTP 200. The second asks the same server for a missing file, so
HTTP 404 shows that the server answered but the resource was unavailable.
`-q` ignores curl's startup file and `--noproxy '*'` sends both requests
directly. HTTP 000 indicates that curl received no HTTP status. Use its error
and the listener check to investigate.

### 4. Verify cleanup

Press **Ctrl+C** in terminal A if it is still running. The timeout also stops
the server if you forget. In terminal B rerun the filtered listener check and
record the outcome. The temporary directory from terminal A should be gone.
Use `ls -ld -- /tmp/arm-secnet-lab05.REPLACE_ME` with the exact printed path.
Record a missing-path diagnostic separately from permission or other errors.
An expired timeout typically returns 124. Keep any failed or expired attempt
separate from a retry.

```bash
date -u '+%Y-%m-%dT%H:%M:%SZ'
ss -H -ltn 'sport = :18080'
```

## Evidence and Completion

Compare the guest's snapshot with Lab 01. Explain the difference between a bind
address and a route. Use the 200 and 404 responses to explain the difference
between TCP connectivity and application status. Describe which check you would
repeat first if port 18080 stopped responding.

Record timestamps, tool versions, selected address and route rows, the socket
states, port and test process, HTTP outcomes and cleanup in the
[worksheet](../education/templates/student-worksheet.md). Redact unrelated
addresses, gateways and process details. Cite the observations in the
[report](../education/templates/investigation-report.md) and apply the
[evidence checklist](../education/templates/evidence-checklist.md) and
[assessment rubric](../education/templates/assessment-rubric.md).

- [ ] Identify an interface, route and socket observation with their scope and limits.
- [ ] Correlate the lab listener, an established connection, and the two HTTP outcomes.
- [ ] Show the post-run listener check and record the temporary-directory outcome.

## Troubleshooting and Compatibility

Restart the exercise from the port check if the short-lived server expires
before terminal B is ready. If the terminal was killed forcibly, check that the
listener is gone and remove only the recorded temporary directory's
`index.html` and the empty directory. Ask the VM owner for help if the listener
is still present. Avoid killing a process by port number.

The target is Ubuntu Server ARM64 with standard iproute2 and Python 3. Debian
ARM64 versions can differ in socket formatting, IPv6 setup and ownership
visibility. In a restricted guest, record unavailable observations and follow
the instructor's bounded procedure for a supported guest. The snapshot and the
loopback session provide no evidence of reachability from another machine. See
[validation scope](../../README.md#validation) for qualification.

Continue with [Lab 06](lab-06-linux-firewall-fundamentals.md).
