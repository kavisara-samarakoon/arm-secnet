"""Summarize a private Lab 02 snapshot without changing or reading live logs."""

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import re
from pathlib import Path

UTC = timezone.utc
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
AUTH_LOG_LINE = re.compile(r"^(\S+)\s+\S+\s+([\w-]+)(?:\[(\d+)\])?:\s*(.*)$")
PAM_SESSION = re.compile(
    r"^pam_\w+\((login|sshd|sudo|sudo-i):session\): session (opened|closed)\b"
)
PAM_AUTH = re.compile(
    r"^pam_\w+\((?:login|sshd|sudo|sudo-i):auth\): authentication (failure|success)\b"
)
SSH_PROGRAMS = {"sshd", "sshd-session", "sshd-auth"}
PROGRAMS = SSH_PROGRAMS | {"login", "sudo", "sudo-i"}


def utc_argument(value):
    try:
        stamp = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        if stamp.strftime("%Y-%m-%dT%H:%M:%SZ") == value:
            return stamp.replace(tzinfo=UTC)
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("use a UTC timestamp like 2026-12-23T09:00:00Z")


def journal_record(line):
    row = json.loads(line)
    if not isinstance(row, dict):
        raise ValueError("expected a journal JSON object")
    stamp = EPOCH + timedelta(microseconds=int(row["__REALTIME_TIMESTAMP"]))
    program = row.get("SYSLOG_IDENTIFIER") or row.get("_COMM")
    return stamp, program, row.get("_PID") or row.get("SYSLOG_PID"), row.get("MESSAGE")


def file_record(line):
    match = AUTH_LOG_LINE.fullmatch(line.rstrip("\n"))
    if not match:
        raise ValueError("unrecognized auth.log line")
    timestamp, program, pid, message = match.groups()
    stamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
    if stamp.tzinfo is None:
        raise ValueError("timestamp has no UTC offset")
    return stamp.astimezone(UTC), program, pid, message


def classify(program, message):
    # A sudo denial can include COMMAND=. Read the result before that field.
    header = message.partition("COMMAND=")[0] if program in {"sudo", "sudo-i"} else message
    session = PAM_SESSION.match(header)
    if session:
        service, action = session.groups()
        kind = "sudo-session" if service in {"sudo", "sudo-i"} else "session"
        return f"{kind}-{action}"

    auth = PAM_AUTH.match(header)
    if auth:
        kind = "sudo-auth" if program in {"sudo", "sudo-i"} else "auth"
        return f"{kind}-{auth[1]}"

    if program in SSH_PROGRAMS:
        if re.match(r"Accepted \S+ for ", message):
            return "auth-success"
        if re.match(r"Failed \S+ for ", message):
            return "auth-failure"
        if message.startswith("Invalid user "):
            return "attempt"
    elif program == "login":
        if message.startswith("FAILED LOGIN"):
            return "auth-failure"
    else:
        if re.search(
            r"incorrect password attempt|not in sudoers|not authorized on host|"
            r"command not allowed|password is required|authentication failure|"
            r"not allowed to set the following environment variables",
            header,
            re.IGNORECASE,
        ):
            return "sudo-denied"
        if re.match(
            r"^\s*[^:\s;]+\s*:\s*(?:TTY|CHROOT|PWD|USER|GROUP|TSID|ENV|COMMAND)=",
            message,
        ) and re.search(r"\sCOMMAND=", message):
            return "sudo-command"
    return "review"


def utc_text(stamp):
    return stamp.isoformat().replace("+00:00", "Z")


def extent(first, last):
    return f"{utc_text(first)} to {utc_text(last)}" if first is not None else "none"


def review(lines, source, start, end):
    read_record = journal_record if source == "journal" else file_record
    first = last = reviewed_first = reviewed_last = None
    unreadable = unclassified = reviewed = timestamped = 0
    counts = Counter()
    for line in lines:
        if not line.strip() or (source == "journal" and line.strip() == "-- No entries --"):
            continue
        try:
            stamp, program, pid, message = read_record(line)
        except (ValueError, TypeError, KeyError, OverflowError):
            unreadable += 1
            continue
        timestamped += 1
        first = min(first, stamp) if first is not None else stamp
        last = max(last, stamp) if last is not None else stamp
        if not start <= stamp < end:
            continue
        reviewed += 1
        reviewed_first = min(reviewed_first, stamp) if reviewed_first is not None else stamp
        reviewed_last = max(reviewed_last, stamp) if reviewed_last is not None else stamp
        if not isinstance(program, str) or program not in PROGRAMS:
            continue
        if not isinstance(message, str):
            unclassified += 1
            continue
        category = classify(program, message)
        counts[category] += 1
        process = program
        if isinstance(pid, str) and pid.isascii() and pid.isdecimal():
            process = f"{program}[{pid}]"
        print(f"{utc_text(stamp)} [{category}] {process}: {json.dumps(message)}")

    print(f"Source: {source}")
    print(f"Requested UTC interval: {utc_text(start)} inclusive to {utc_text(end)} exclusive")
    print(f"Timestamped input records: {timestamped}; observed extent: {extent(first, last)}")
    print(f"Window records: {reviewed}; observed extent: {extent(reviewed_first, reviewed_last)}")
    print(f"Unusable input records: {unreadable}; scoped records without text: {unclassified}")
    if unreadable or unclassified:
        print("Partial evidence: unusable records could not be reviewed.")
    if not reviewed:
        print("No usable timestamped records in the requested window; activity is unknown.")
    elif not counts:
        print("No scoped messages matched in the usable window records.")
    else:
        print("Scoped message counts (records, not distinct events):")
        for category, count in sorted(counts.items()):
            print(f"  {category}: {count}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", choices=("journal", "auth-log", "window"),
                        help="review a snapshot or use window to validate only the UTC bounds")
    parser.add_argument("start", type=utc_argument)
    parser.add_argument("end", type=utc_argument)
    parser.add_argument("snapshot", type=Path, nargs="?")
    args = parser.parse_args()
    if args.start >= args.end:
        parser.error("start must be earlier than end")
    if args.source == "window":
        if args.snapshot is not None:
            parser.error("window does not take a snapshot")
        return
    if args.snapshot is None:
        parser.error("a snapshot is required for journal and auth-log review")
    try:
        with args.snapshot.open(encoding="utf-8", errors="replace") as lines:
            review(lines, args.source, args.start, args.end)
    except OSError as error:
        parser.exit(1, f"Snapshot unavailable: {error}\n")


if __name__ == "__main__":
    main()
