"""Summarize a private Lab 02 snapshot without changing or reading live logs."""

import argparse
from collections import Counter
from datetime import datetime, timedelta, timezone
import json
import re
import sys
from pathlib import Path

UTC = timezone.utc
EPOCH = datetime(1970, 1, 1, tzinfo=UTC)
AUTH_LOG_LINE = re.compile(r"^(\S+)\s+\S+\s+([\w-]+)(?:\[(\d+)\])?:\s*(.*)$")
FILE_TIME = re.compile(
    r"(\d{4}-\d\d-\d\dT(?:[01]\d|2[0-3]):\d\d:\d\d)(?:\.(\d{1,6}))?"
    r"(Z|[+-](?:[01]\d|2[0-3]):[0-5]\d)", re.ASCII
)
PAM_SESSION = re.compile(
    r"^pam_\w+\((login|sshd|sudo|sudo-i):session\): session (opened|closed)\b"
)
PAM_AUTH = re.compile(
    r"^pam_\w+\((?:login|sshd|sudo|sudo-i):auth\): authentication (failure|success)\b"
)
SSH_PROGRAMS = {"sshd", "sshd-session", "sshd-auth"}
PROGRAMS = SSH_PROGRAMS | {"login", "sudo", "sudo-i"}
SUDO_DENIAL = re.compile(
    r"(?:[1-9][0-9]* )?incorrect password attempts?|(?:user )?not in sudoers|"
    r"(?:user )?not authorized on host|command not allowed|(?:a )?password is required|"
    r"authentication failure|not allowed to set the following environment variables(?:: .+)?",
    re.IGNORECASE,
)
SUDO_FIELDS = {"TTY", "CHROOT", "PWD", "USER", "GROUP", "TSID", "ENV"}


def utc_argument(value):
    try:
        stamp = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        if stamp.strftime("%Y-%m-%dT%H:%M:%SZ") == value:
            return stamp.replace(tzinfo=UTC)
    except ValueError:
        pass
    raise argparse.ArgumentTypeError("use a UTC timestamp like 2026-12-23T09:00:00Z")


def journal_fields(pairs):
    # Keep duplicate JSON keys visible instead of silently keeping the last.
    fields = {}
    for key, value in pairs:
        fields.setdefault(key, []).append(value)
    return {key: values[0] if len(values) == 1 else values for key, values in fields.items()}


def journal_program(row):
    names = set()
    for key in ("SYSLOG_IDENTIFIER", "_COMM"):
        if key not in row:
            continue
        values = row[key] if isinstance(row[key], list) else [row[key]]
        if not values:
            return None
        for name in values:
            if not isinstance(name, str) or not re.fullmatch(r"[\w.@:+-]+", name, re.ASCII):
                return None
            names.add(name)
    return names.pop() if len(names) == 1 else None


def journal_record(line):
    row = json.loads(line, object_pairs_hook=journal_fields)
    if not isinstance(row, dict):
        raise ValueError("expected a journal JSON object")
    micros = row["__REALTIME_TIMESTAMP"]
    if not isinstance(micros, str) or not re.fullmatch(r"[0-9]{1,20}", micros):
        raise ValueError("invalid journal receipt time")
    stamp = EPOCH + timedelta(microseconds=int(micros))
    return stamp, journal_program(row), row.get("_PID") or row.get("SYSLOG_PID"), row.get("MESSAGE")


def file_record(line):
    match = AUTH_LOG_LINE.fullmatch(line.rstrip("\n"))
    if not match:
        raise ValueError("unrecognized auth.log line")
    timestamp, program, pid, message = match.groups()
    parts = FILE_TIME.fullmatch(timestamp)
    if not parts:
        raise ValueError("unsupported or ambiguous file timestamp")
    # Python 3.10 only accepts fractions of exactly three or six digits.
    # Validate the offset first, since some versions normalize invalid minutes.
    seconds, fraction, zone = parts.groups("")
    stamp = datetime.fromisoformat(f"{seconds}.{fraction:0<6}{'+00:00' if zone == 'Z' else zone}")
    return stamp.astimezone(UTC), program, pid, message


def sudo_event(message):
    event = re.fullmatch(r"\s*[^:\s;=]+\s*:\s*(.+)", message)
    if not event:
        return "review"
    # Only the result immediately after the actor can express a refusal.
    body = event[1]
    if SUDO_DENIAL.fullmatch(body.partition(";")[0].strip()):
        return "sudo-denied"
    seen = set()
    for field in body.split(";"):
        key, _, value = field.strip().partition("=")
        if not value.strip():
            return "review"
        if key == "COMMAND":
            return "sudo-command"
        if key not in SUDO_FIELDS or key in seen:
            return "review"
        seen.add(key)
    return "review"


def classify(program, message):
    session = PAM_SESSION.match(message)
    if session:
        service, action = session.groups()
        kind = "sudo-session" if service in {"sudo", "sudo-i"} else "session"
        return f"{kind}-{action}"

    auth = PAM_AUTH.match(message)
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
    elif program in {"sudo", "sudo-i"}:
        return sudo_event(message)
    return "review"


def utc_text(stamp):
    return stamp.isoformat().replace("+00:00", "Z")


def extent(first, last):
    return f"{utc_text(first)} to {utc_text(last)}" if first is not None else "none"


def review(lines, source, start, end):
    read_record = journal_record if source == "journal" else file_record
    first = last = reviewed_first = reviewed_last = usable_first = usable_last = None
    unreadable = unclassified = unknown_source = reviewed = timestamped = 0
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
        if program is None:
            unknown_source += 1
            continue
        if program in PROGRAMS and (not isinstance(message, str) or not message.strip()):
            unclassified += 1
            continue
        usable_first = min(usable_first, stamp) if usable_first is not None else stamp
        usable_last = max(usable_last, stamp) if usable_last is not None else stamp
        if program not in PROGRAMS:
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
    usable = reviewed - unclassified - unknown_source
    print(f"Usable window records: {usable}; observed extent: {extent(usable_first, usable_last)}")
    print(f"Unusable input records: {unreadable}; scoped records without text: {unclassified}")
    print(f"Window records with unknown or ambiguous source: {unknown_source}")
    if unreadable or unclassified or unknown_source:
        print("Partial evidence: unusable records could not be reviewed.")
    if not reviewed:
        print("No usable timestamped records in the requested window; activity is unknown.")
    elif not counts and unclassified:
        print("Scoped records lack usable message text; their outcomes are unknown.")
    elif not counts and (unknown_source or unreadable):
        print("Incomplete evidence; scoped activity is unknown.")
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
    # Help is a standalone request. Reject option tokens before argparse
    # can exit for help or consume a literal "--" as a separator.
    argv = sys.argv[1:]
    if argv not in (["-h"], ["--help"]) and any(arg.startswith("-") for arg in argv):
        parser.error("use a UTC timestamp for each bound and prefix dash-leading filenames with ./")
    args = parser.parse_args(argv)
    if args.start >= args.end:
        parser.error("start must be earlier than end")
    if args.source == "window":
        if args.snapshot is not None:
            parser.error("window does not take a snapshot")
        print(f"validated {utc_text(args.start)} {utc_text(args.end)}")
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
