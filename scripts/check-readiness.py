"""Report observable ARM-SecNet prerequisites without running lab commands."""

import argparse
from contextlib import contextmanager
from importlib.util import find_spec
import os
from pathlib import Path
import re
import shutil
import stat
import sys


ARM64 = {"aarch64", "arm64"}
CORE_COMMANDS = (
    ("Labs 01–02", "hostname id whoami getent uptime df free head dpkg who w groups ls"),
    ("Labs 01–02 and 04–08", "bash date uname cat ps python3 sudo"),
    ("Labs 01 and 05–07", "ip ss"),
    ("Labs 02 and 04–07", "sleep sed curl mktemp timeout readlink rm rmdir"),
)
# Keep this path aligned with isolated-network-lab.sh. A regular user's
# PATH may omit sbin, or contain tools the privileged helper cannot see.
HELPER_PATH = "/usr/sbin:/usr/bin:/sbin:/bin"
HELPER_COMMANDS = (
    ("Labs 06–07", "bash unshare cat mkdir rm uname ip ss python3 curl timeout readlink mktemp date sleep"),
    ("Lab 06", "nft"),
    ("Lab 07", "tcpdump grep"),
)
CORE_FILES = ("review-auth-logs.py", "isolated-network-lab.sh")
CONTAINER_MARKERS = (".dockerenv", "run/.containerenv", "run/systemd/container")
OS_RELEASE_LIMIT = 64 * 1024
PID_COMM_LIMIT = 256
RELEASE_ASSIGNMENT = re.compile(
    r'''([A-Za-z_][A-Za-z0-9_]*)=("(?:[^"\\]|\\.)*"|'[^']*'|(?:[^\s"'\\]|\\.)*)'''
)
RELEASE_ID = re.compile(r'''(['"]?)([a-z0-9._-]+)\1''')


def report(status, message):
    print(f"[{status}] {message}")


def check_host(with_sentinellite):
    report("PASS", "Apple Silicon macOS host environment detected.")
    report("UNVERIFIED", "Open UTM and check free storage, memory, ARM64 Virtualize and Shared/NAT "
           "with no port forwarding. Run this checker again inside the booted Linux guest.")
    if with_sentinellite:
        report("UNVERIFIED", "Optional Lab 03 prerequisites are checked inside the Linux guest.")
    return 0


def stat_if_present(path):
    try:
        return path.stat()
    except FileNotFoundError:
        try:
            path.lstat()
        except FileNotFoundError:
            return None
        # An entry whose target could not be inspected is still present.
        raise


def probe_path(path, matches=None):
    """Return True for a match, False for absence or wrong type, None for an inspection error."""
    try:
        info = stat_if_present(path)
    except OSError:
        return None
    return info is not None and (matches is None or matches(info.st_mode))


@contextmanager
def open_regular_file(path, info):
    if not stat.S_ISREG(info.st_mode):
        raise ValueError("expected a regular file")
    # Follow symlinks to regular files. Recheck the opened descriptor in case
    # the target changed after the initial stat, and avoid blocking on a FIFO.
    fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK | os.O_NOCTTY)
    try:
        opened = os.fstat(fd)
        if not stat.S_ISREG(opened.st_mode):
            raise ValueError("expected a regular file")
        yield fd, opened
    finally:
        os.close(fd)


def read_metadata(path, limit, encoding):
    info = stat_if_present(path)
    if info is None:
        return None
    with open_regular_file(path, info) as (fd, opened):
        if opened.st_size > limit:
            raise ValueError("unsuitable metadata file")
        with os.fdopen(fd, "rb", closefd=False) as source:
            data = source.read(limit + 1)
    if len(data) > limit:
        raise ValueError("oversized metadata")
    return data.decode(encoding)


def probe_helper(path):
    try:
        info = stat_if_present(path)
        if info is None:
            return False
        # A read-only open checks the invoking user's permissions without reading the helper.
        with open_regular_file(path, info) as (_, opened):
            if (opened.st_dev, opened.st_ino) == (info.st_dev, info.st_ino):
                return True
    except (OSError, ValueError):
        return None
    return None


def distribution_id(release):
    if any(not char.isprintable() and char not in "\r\n\t" for char in release):
        return None
    identifier = ""
    for line in release.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        assignment = RELEASE_ASSIGNMENT.fullmatch(line)
        if not assignment:
            return None
        if assignment[1] == "ID":
            # os-release readers use the last assignment if a key repeats.
            identifier = assignment[2]
    match = RELEASE_ID.fullmatch(identifier)
    return match[2] if match else None


def check_distribution(root):
    distribution = None
    try:
        release = read_metadata(root / "etc/os-release", OS_RELEASE_LIMIT, "utf-8")
        if release is None:
            release = read_metadata(root / "usr/lib/os-release", OS_RELEASE_LIMIT, "utf-8")
        if release is not None:
            distribution = distribution_id(release)
    except (OSError, ValueError):
        pass
    if distribution in {"ubuntu", "debian"}:
        report("PASS", f"{distribution.capitalize()} userspace identified. See the compatibility reference for test scope.")
    elif distribution is None:
        report("UNVERIFIED", "Linux distribution metadata is unavailable or invalid. "
               "Confirm the guest image with the instructor.")
    else:
        report("WARN", "Linux distribution is outside the setup guide targets. Use an instructor-approved image.")


def executable(command, path=None):
    """Check the discovered target without opening or running it."""
    try:
        target = shutil.which(command, path=path)
        return (target is not None and stat.S_ISREG(os.stat(target).st_mode)
                and os.access(target, os.X_OK))
    except (OSError, ValueError):
        return False


def check_core(root, scripts):
    failed = False
    for groups, path, label in ((CORE_COMMANDS, None, "user PATH"),
                                (HELPER_COMMANDS, HELPER_PATH, "helper PATH")):
        for labs, commands in groups:
            missing = [command for command in commands.split() if not executable(command, path)]
            if missing:
                report("FAIL", f"{labs}: missing from {label}: {', '.join(missing)}.")
                failed = True
            else:
                report("PASS", f"{labs}: found on {label}: {commands}.")
    for purpose, path, commands in (
        ("Lab 01 systemd identity (hostname fallback)", None, "hostnamectl"),
        ("Instructor teardown before Labs 06–07", HELPER_PATH, "lsns env ls"),
        ("Archive verification and guest policy comparison", None, "sha256sum"),
        ("Clean guest provenance and inventory", None, "git dpkg-query"),
    ):
        missing = [command for command in commands.split() if not executable(command, path)]
        if missing:
            label = "system PATH" if path else "user PATH"
            report("WARN", f"{purpose}: missing from {label}: {', '.join(missing)}.")
    if sys.version_info < (3, 10):
        report("FAIL", "Lab 02: use Python 3.10+ in the guest and rerun with that python3.")
        failed = True
    else:
        report("PASS", "Lab 02: the invoking Python meets the 3.10 minimum.")

    helpers = {name: probe_helper(scripts / name) for name in CORE_FILES}
    missing = [name for name, present in helpers.items() if present is False]
    unverified = [name for name, present in helpers.items() if present is None]
    if missing:
        report("FAIL", f"Missing lab helper files: {', '.join(missing)}. "
               "Use a complete trusted copy of the repository inside the guest.")
        failed = True
    if unverified:
        report("UNVERIFIED", f"Could not inspect lab helper files: {', '.join(unverified)}. "
               "Use a trusted repository copy and check that the regular lab user can read the files.")
        failed = True
    if not (missing or unverified):
        report("PASS", "Authentication review and isolated networking helper files are readable.")

    try:
        init = (read_metadata(root / "proc/1/comm", PID_COMM_LIMIT, "ascii") or "").removesuffix("\n")
    except (OSError, ValueError):
        init = None
    systemd = init == "systemd" and probe_path(root / "run/systemd/system", stat.S_ISDIR)
    journal = executable("journalctl")
    if systemd and executable("systemctl") and journal:
        report("PASS", "systemd PID 1, its runtime directory, systemctl and journalctl were observed.")
    elif not init or not init.isprintable():
        report("UNVERIFIED", "Could not inspect PID 1. Confirm systemd and journal access in the VM for Lab 04.")
    elif systemd is None:
        report("UNVERIFIED", "Could not inspect the systemd runtime directory. "
               "Confirm systemd and journal access in the VM for Lab 04.")
    else:
        report("WARN", "The expected systemd setup or tools for Lab 04 were not observed. "
               "Use the documented process fallback or an instructor-approved systemd guest.")

    # Use metadata only. Never open, read or print anything from the log.
    auth_log = probe_path(root / "var/log/auth.log", stat.S_ISREG)
    if auth_log:
        report("PASS", "Lab 02: an active auth.log file path was observed.")
    elif auth_log is False:
        report("WARN", "Lab 02: an active auth.log file was not observed. "
               "Use the documented journal path if available.")
    else:
        report("UNVERIFIED", "Lab 02: auth.log metadata is unavailable. Confirm the log sources in the VM.")
    if not journal and auth_log is False:
        report("FAIL", "Lab 02: neither journalctl nor an active auth.log file was found. "
               "Ask the instructor for a guest with a supported log source.")
        failed = True
    elif not journal and auth_log is None:
        report("FAIL", "Lab 02: journalctl is absent and auth.log could not be verified. "
               "Confirm a supported log source with the instructor.")
        failed = True

    if failed:
        report("FAIL", "Core prerequisites are incomplete. See Prepare Missing Tools in the learner guide.")
    report("UNVERIFIED", "Confirm this is the authorized teaching VM and check the regular lab user, "
           "console, Shared/NAT without forwarding, clock and recovery point using the setup guides.")
    report("UNVERIFIED", "Confirm Lab 02 log access and coverage, Lab 04 unit and journal access, "
           "and Lab 05 loopback behavior in the documented procedures.")
    report("UNVERIFIED", "For Labs 06–07, have the instructor verify approved sudo, private namespaces, "
           "nftables, libpcap immediate-mode capture, isolation and cleanup from the VM console.")
    return failed


def check_optional():
    print("\nOptional Lab 03 (SentinelLite AI)")
    missing = []
    if sys.version_info < (3, 11):
        missing.append("Python 3.11+")
    try:
        venv_available = all(find_spec(module) for module in ("venv", "ensurepip"))
    except (ImportError, OSError, ValueError):
        venv_available = None
        report("UNVERIFIED", "Could not inspect the optional venv and ensurepip modules. See Lab 03 prerequisites.")
    if venv_available is False:
        missing.append("venv with pip bootstrap modules")
    if not executable("git"):
        report("WARN", "Git is absent from PATH. Lab 03 uses it for the tagged-source path.")
    else:
        report("PASS", "Git was found on PATH for the tagged-source path.")
    if missing:
        report("WARN", f"Optional prerequisites missing: {', '.join(missing)}. See Lab 03 prerequisites.")
    elif venv_available:
        report("PASS", "The invoking Python meets the 3.11 minimum and exposes venv and ensurepip modules.")
    report("UNVERIFIED", "Follow Lab 03 to create a dedicated venv, verify artifact provenance, "
           "install dependencies and run doctor and the synthetic demo. This check does not run SentinelLite.")


def main(argv=None, root=Path("/"), scripts=Path(__file__).resolve().parent):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-sentinellite", action="store_true",
                        help="also report optional Lab 03 prerequisites inside an ARM64 Linux guest")
    args = parser.parse_args(argv)
    print("ARM-SecNet environment readiness")

    if sys.platform == "darwin" and os.uname().machine in ARM64:
        return check_host(args.with_sentinellite)
    if sys.platform not in {"darwin", "linux"} or os.uname().machine not in ARM64:
        report("FAIL", "Unsupported OS or architecture for this run. Use native Apple Silicon macOS "
               "for host preparation or an ARM64 Linux VM for the labs.")
        return 2
    markers = [probe_path(root / marker) for marker in CONTAINER_MARKERS]
    if any(markers):
        report("FAIL", "A Linux container marker was detected. Run from the authorized ARM64 VM console.")
        return 2
    if None in markers:
        report("UNVERIFIED", "Could not inspect Linux container markers. Confirm the environment from the "
               "authorized ARM64 VM console and rerun the checker.")
        return 2

    report("PASS", "ARM64 Linux detected.")
    if os.geteuid() == 0:
        report("FAIL", "Run readiness as the regular lab user without sudo. Root can mask missing access.")
        return 1
    check_distribution(root)
    print("\nCore curriculum")
    failed = check_core(root, scripts)
    if args.with_sentinellite:
        check_optional()
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
