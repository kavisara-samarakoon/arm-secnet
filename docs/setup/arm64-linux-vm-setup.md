# ARM64 Linux VM Setup Guide

**Defensive security labs for Apple Silicon — from zero setup to first investigation.**

Prepare one ARM64 Linux VM in UTM on an Apple Silicon Mac. Use Shared/NAT
without port forwarding. The [compatibility reference](compatibility.md)
describes runtime evidence for the V2.0 development curriculum.

## Learning Outcome

After completing this guide, the learner should be able to:

- create an ARM64 Linux virtual machine in UTM
- install Ubuntu Server ARM64 or Debian ARM64
- configure suitable CPU, memory, disk, and network settings
- confirm the operating system architecture and network access
- prepare a clean VM for the first defensive investigation lab

## Lab VM Topology

```text
Apple Silicon Mac
        │
        │ UTM Shared/NAT Network
        │
        ▼
ARM64 Linux Security VM
```

Keep this first environment small. Only one VM is required.

## Recommended Linux Image

Use one of these images:

- [Ubuntu Server for ARM](https://ubuntu.com/download/server/arm) — recommended for most beginners
- [Debian ARM64 network installer](https://www.debian.org/distrib/netinst) — a lightweight alternative

Download the current stable or long-term support release from the distribution's official website. Select an image labelled **ARM64** or **AArch64**. Do not download an `amd64`, `x86_64`, or Intel image.

Verify the ISO against the distribution's authenticated checksum list before
booting. For a release qualification run, use the [specified images and
installation profiles](qualification.md#prepare-one-clean-guest). Keep the
installer until installation is complete.

## Recommended VM Resources

| Resource | Minimum | Recommended |
|---|---:|---:|
| CPU | 2 cores | 2 cores |
| RAM | 2 GB | 4 GB |
| Disk | 20 GB | 25 GB |
| Network | Shared/NAT | Shared/NAT |

If the Mac has only 8 GB of memory, start with 2 GB for the VM. Do not assign most of the Mac's CPU or memory to this beginner lab.

## Create a New VM in UTM

1. Open UTM.
2. Select the **+** button to create a new virtual machine.
3. Select **Virtualize**.
4. Select **Linux**.
5. Select **Browse** and choose the downloaded ARM64 Linux ISO.
6. Continue to the hardware settings.

Use **Virtualize**, not **Emulate**, because both the Apple Silicon host and the selected Linux image use ARM64 architecture.

## Configure CPU, RAM, Disk, and Network

Configure the VM using the following settings.

1. Set CPU cores to **2**.
2. Set memory to **4096 MB** when the Mac has enough RAM. Use **2048 MB** on a lower-memory host.
3. Create a virtual disk of at least **20 GB**. A **25 GB** disk gives more room for updates and lab files.
4. Skip directory sharing unless it is needed for normal document transfer.
5. Name the VM `ARM-SecNet-Linux`.
6. Save the VM.
7. Open the VM settings and confirm that its network mode is **Shared Network** or **Shared/NAT**.

Leave other hardware options at their UTM defaults and use one network adapter.
Keep port forwarding disabled.

## Install ARM64 Linux

Start the VM and follow the Ubuntu Server or Debian installer.

1. Choose the standard Ubuntu Server installation or the Debian installer.
   On Ubuntu, skip the minimized profile. For Debian headless labs, select
   standard system utilities and deselect the desktop. Neither needs SSH.
2. Select the preferred language, keyboard layout, and time zone.
3. Keep automatic network configuration enabled. UTM Shared/NAT should provide an address using DHCP.
4. Set the hostname to a clear name such as `arm-secnet-vm`.
5. On Ubuntu Server, create the initial administrator account with a strong,
   unique password. On Debian, leave both root-password fields blank and create
   a regular user with a strong, unique password. Debian disables direct root
   login on this installer path, installs `sudo` and authorizes the first user.
   See the [Debian ARM64 installer guide](https://www.debian.org/releases/stable/arm64/ch06s03.en.html#di-user-setup).
6. Choose guided partitioning with the entire **virtual disk**.
7. Confirm that the installer is changing the VM's virtual disk, not a host or external disk.
8. Install the standard system utilities when the installer offers software choices.
9. Complete the installation and reboot the VM.
10. If the installer starts again after reboot, stop the VM, eject or remove the installer ISO from its removable drive, and start the VM again.

## First Boot Checklist

1. Sign in as the regular lab user after rebooting from the virtual disk.
2. Check `uname -m` for `aarch64` or `arm64` and check the UTC clock with
   `date -u`. When `ip` is available, check `ip addr` and `ip route` locally
   for a guest address and default route. Check UTM for Shared/NAT with port
   forwarding disabled. Keep addresses and routing details private.
3. [Prepare a trusted repository copy](#prepare-the-repository) inside the guest. Use Python
   3.10 or newer for the core labs. If `python3` is missing or too old,
   follow the learner guide's [missing-tool procedure](../education/learner-guide.md#prepare-missing-tools)
   or use an instructor-approved image with the required Python.
4. Use the regular account approved by the instructor. If a separate account
   is needed, ask the VM owner or instructor to provision it and the authorized
   `sudo` path described in the labs.

## Prepare the Repository

For a fresh guest without Git, follow the [package preparation rules](../education/learner-guide.md#prepare-missing-tools)
for `git` and `ca-certificates` if needed for HTTPS cloning. Check them
with `dpkg -l git ca-certificates`. A course copy can skip this download.

Use the complete copy supplied by your instructor, or use the commands below
in the guest if Git and trusted HTTPS access are available. For self-study
this fetches the current development branch. For assessment, compare the
commit and tree with the instructor's approved revision. If they differ or
the status shows local files or changes, stop and resolve the discrepancy
before running scripts. Use a fresh directory for each copy.

```bash
cd "$HOME" &&
git clone --single-branch --branch main https://github.com/kavisara-samarakoon/arm-secnet.git arm-secnet &&
cd arm-secnet &&
git rev-parse HEAD 'HEAD^{tree}' &&
git status --short --untracked-files=all
```

Git is optional for a trusted course copy. Record its supplied revision
and how the instructor verified it. With an archive, the instructor should
provide the approved digest separately. Check it with `sha256sum` before
extracting. Use a private guest directory. Do not run the privileged helper
from a writable host share. In a new terminal, return to the folder containing
`README.md`, `docs` and `scripts` before running repository commands.

## Check Environment Readiness

Run from the repository root inside the booted guest as the regular lab user.

```bash
python3 -B scripts/check-readiness.py
printf 'Readiness exit: %s\n' "$?"
```

An optional host run of the same command identifies an Apple Silicon macOS
environment and points to the UTM checklist. Run it again inside the VM to
check guest prerequisites. Add `--with-sentinellite` inside the guest to
include Lab 03 Python, virtual environment and tagged-source Git checks.

| Result | Meaning |
| --- | --- |
| `PASS` | The specific prerequisite was observed. Tool checks use the regular user’s `PATH` or the fixed system path used by the network helper, as labelled. |
| `WARN` | A fallback, an environment difference or an optional prerequisite needs attention. |
| `FAIL` | A required prerequisite is missing or cannot be verified, or the execution environment is unsupported. |
| `UNVERIFIED` | Verify the capability manually in the documented setup or lab procedure. |

| Exit code | Meaning |
| --- | --- |
| `0` | Host detected or guest checks found no blocking issue. Review warnings and pending manual checks, including any unverified distribution or systemd metadata. |
| `1` | The guest check ran as root, a required guest prerequisite is missing, a required helper is unreadable or cannot be verified as a regular file, or no supported log source can be observed. |
| `2` | Unsupported OS or architecture, detected container, unverified container markers, or invalid arguments. |

Record the printed status. For a root run, sign in as the regular lab user.
For missing tools, use the learner guide's
[missing-tool procedure](../education/learner-guide.md#prepare-missing-tools)
and rerun the checker. Use an instructor-prepared image when an existing
guest has active firewall policies. Internet access is needed for initial
downloads and any package preparation. The checker runs offline, starts no
subprocesses and uses no elevated privileges. It reports fixed tool and
environment categories without hostnames, account names, addresses, routes or
log contents.

Discovery checks for a regular executable target, including through a symlink.
It cannot establish runtime behavior, which path sudo selects or what sudo
permits. A missing or unsuitable core tool on the indicated path blocks
readiness. A missing support tool can leave the relevant procedure pending
even with exit 0.

- In Lab 01, use `hostname` and `uname` if `hostnamectl` is unavailable.
  The resolver and package alternatives allow you to proceed without
  `resolvectl` or `apt`. In Lab 02, `last` and `lastlog2` are supplementary.
  At least one supported log source must be observable.
- Before Labs 06–07 the instructor needs `lsns`, `env` and `ls` for teardown.
  Resolve any system-path warning and confirm actual authorized access.
- Check `sha256sum` before verifying a course archive. Clean guest qualification
  also needs it for policy comparisons, plus Git and `dpkg-query` for provenance
  and inventory. These checks are separate from ordinary lab execution.

Before starting the relevant labs, verify the Lab 02 log source, permissions
and window coverage, and the Lab 04 systemd and journal observations or fallback.
Verify the loopback-only listener in Lab 05. For Labs 06–07 the instructor
should confirm the approved sudo path and isolated firewall and capture
procedures from the VM console, including cleanup. A readiness pass leaves
these runtime checks pending. [Repository validation](../../README.md#validation)
checks repository content, fixtures and syntax.

## Snapshot Recommendation

Create a clean recovery point after the VM is installed and the initial
readiness checks and package preparation are complete.

1. Shut down Linux normally.
2. Confirm that the VM is fully stopped in UTM.
3. Use UTM's snapshot option if it is available for the selected configuration. Otherwise, make a backup copy or clone of the stopped VM.
4. Name the recovery point `ARM-SecNet-Clean` and record the date.

Keep the recovery copy powered off. It is a backup, not a second active lab VM.

## ARM64-Specific Notes

- Apple Silicon uses ARM64 architecture.
- Linux commonly reports ARM64 as `aarch64`.
- Always choose ARM64 or AArch64 installation media and packages.
- Software built only for `amd64` or `x86_64` may not run natively in this VM.
- Prefer packages from the Ubuntu or Debian ARM64 repositories.
- Virtualizing an ARM64 guest provides better performance than emulating an x86 guest on Apple Silicon.

## Common Issues

### The VM shows no bootable device

Stop the VM and confirm that the ARM64 Linux ISO is attached to a removable drive. Start the VM again after saving the setting.

### The installer starts after every reboot

Shut down the VM and eject or remove the installer ISO. The virtual disk should remain attached.

### The architecture is incorrect

If `uname -m` reports `x86_64`, create the VM again with an ARM64 or AArch64 ISO and select **Virtualize**.

### The VM has no IP address

Stop the VM, open its UTM settings, and confirm that the network device is enabled and set to **Shared Network** or **Shared/NAT**. Start the VM and check `ip addr` and `ip route` again.

### Internet access does not work

Confirm that the Mac itself has internet access. Then check for a VM address and default route. Restart the VM after correcting the UTM Shared/NAT setting.

### Package installation fails

On a fresh disposable guest, review the error and check package repository
access and free disk space before retrying the missing-tool procedure.
For an existing guest with active firewall policies, ask the instructor to
review the installation failure.

### The VM is slow

Shut it down before changing resources. Confirm that it uses **Virtualize**, then use the recommended RAM and CPU values without allocating most of the host's resources.

## Safety Note

ARM-SecNet is a defensive cybersecurity and networking lab toolkit. Use this VM only for local learning, system review, log analysis, and other authorized defensive exercises.

Do not scan public targets, attack systems, collect real credentials, or expose the VM unnecessarily. Keep the VM on UTM Shared/NAT without port forwarding.

## Next Step

Return to the [learner guide](../education/learner-guide.md#complete-the-labs-in-order)
to start Lab 01, then follow the required lab sequence and record evidence.
