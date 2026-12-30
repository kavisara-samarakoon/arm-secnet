# Safety Rules

ARM-SecNet is a defensive cybersecurity and networking lab toolkit.

The project is designed for safe learning, local lab testing, and defensive investigation practice only.

## Allowed Activities

ARM-SecNet may be used for:

- setting up an ARM64 Linux lab VM
- learning Linux system visibility
- checking local users, services, ports, and logs
- reviewing authentication logs
- practicing defensive investigation
- writing security findings reports
- testing inside a controlled local lab environment
- documenting lab evidence safely

## Not Allowed

ARM-SecNet must not be used for:

- scanning public targets
- attacking real systems
- exploiting unauthorized machines
- collecting real credentials
- phishing
- malware development
- persistence payloads
- destructive automation
- bypassing security controls
- illegal or harmful activity

## Lab Boundary

All activities should stay inside the local lab environment.

Use this setup for the core curriculum.

```text
MacBook Apple Silicon Host
        ↓
UTM Shared/NAT Network
        ↓
ARM64 Linux Security VM
```

Keep port forwarding disabled. Shared/NAT still permits outbound traffic. Restrict exercise traffic to the documented loopback endpoints.

## Firewall and Packet Exercises

- For Labs 04–08, use one authorized ARM64 Linux VM with Shared/NAT and no
  port forwarding or bridged interfaces. Prepare packages before generating
  traffic. Use the VM console for privileged exercises.
- Lab 05 serves a single synthetic file on `127.0.0.1`. Only connect to the
  listener after confirming it belongs to your lab process.
- Use the trusted repository helper for Labs 06 and 07. It confines firewall
  rules and packet capture to a disposable Linux network namespace whose
  only active link is loopback. If prerequisite or isolation checks fail, stop the exercise.
  Leave the Mac, guest-wide firewall, guest network adapters and ordinary
  guest loopback outside the privileged exercises.
- Keep packet capture scoped to the lab's synthetic endpoints, ports and
  duration. Share reviewed header excerpts from this exercise. Keep captures
  and unrelated socket, process and route details private.

## Evidence and Privacy

When collecting screenshots, logs, or test notes:

- avoid exposing passwords, tokens, private keys, or real credentials
- avoid publishing sensitive personal information
- review screenshots before uploading them to a public repository
- use lab-generated data where possible
- clearly separate lab evidence from real production system data

## If Unsure

If an activity could affect a system that is not owned, authorized, or clearly part of the local lab, stop and do not continue.

ARM-SecNet should remain a safe defensive learning project.
