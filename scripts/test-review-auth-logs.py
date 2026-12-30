"""Regression tests using synthetic Lab 02 records only."""

from contextlib import redirect_stdout
from datetime import datetime, timezone
import importlib.util
import io
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location("review", Path(__file__).with_name("review-auth-logs.py"))
review = importlib.util.module_from_spec(spec)
spec.loader.exec_module(review)

START = review.utc_argument("2026-12-23T09:00:00Z")
END = review.utc_argument("2026-12-23T09:30:00Z")
STAMP = str(int(START.timestamp()) * 1_000_000)


def record(**fields):
    return json.dumps({"__REALTIME_TIMESTAMP": STAMP, "MESSAGE": "Accepted publickey for sample", **fields})


def summary(*lines):
    output = io.StringIO()
    with redirect_stdout(output):
        review.review(lines, "journal", START, END)
    return output.getvalue()


class ReviewTests(unittest.TestCase):
    def test_agreeing_identifiers_and_fallback(self):
        for fields in ({"SYSLOG_IDENTIFIER": ["sshd", "sshd"]}, {"_COMM": "sshd"},
                       {"SYSLOG_IDENTIFIER": "sshd", "_COMM": ["sshd"]}):
            with self.subTest(fields=fields):
                result = summary(record(**fields))
                self.assertIn("auth-success: 1", result)
                self.assertNotIn("Partial evidence", result)

    def test_unknown_source_cannot_support_absence(self):
        for fields in ({}, {"SYSLOG_IDENTIFIER": ["sshd", "other"]},
                       {"SYSLOG_IDENTIFIER": "other", "_COMM": "sshd"},
                       {"SYSLOG_IDENTIFIER": "sshd", "_COMM": "sudo"},
                       {"_COMM": ["sshd", "other"]}, {"_COMM": [1, 2]}):
            with self.subTest(fields=fields):
                self.assert_gap(record(**fields))

    def test_invalid_values_cannot_be_hidden_by_another_field(self):
        for value in (None, "", " ", " sshd", 0, True, {}, [], ["sshd", None], [["sshd"]]):
            with self.subTest(value=value):
                self.assert_gap(record(SYSLOG_IDENTIFIER=value, _COMM="sshd"))
                self.assert_gap(record(SYSLOG_IDENTIFIER="other", _COMM=value))

    def assert_gap(self, line):
        result = summary(line)
        self.assertIn("unknown or ambiguous source: 1", result)
        self.assertIn("Usable window records: 0; observed extent: none", result)
        self.assertIn("activity is unknown", result)
        self.assertNotIn("No scoped messages", result)
        self.assertNotIn("[auth-success]", result)

    def test_duplicate_json_keys(self):
        line = record(_COMM="sshd")[:-1]
        self.assert_gap(line + ', "_COMM":"other"}')
        self.assertIn("auth-success: 1", summary(line + ', "_COMM":"sshd"}'))

    def test_message_gaps_and_mixed_evidence(self):
        gaps = [record(_COMM="sshd", MESSAGE=value) for value in (None, "", " \t", 7, [], {})]
        gaps.append(json.dumps({"__REALTIME_TIMESTAMP": STAMP, "_COMM": "sshd"}))
        self.assertIn("their outcomes are unknown", summary(*gaps))
        result = summary(*gaps, record(), record(_COMM="sshd"), record(_COMM="systemd"))
        for expected in ("scoped records without text: 7", "unknown or ambiguous source: 1",
                         "Partial evidence", "auth-success: 1"):
            self.assertIn(expected, result)
        self.assertNotIn("review:", result)

    def test_gaps_do_not_extend_usable_coverage(self):
        middle = record(_COMM="sshd", __REALTIME_TIMESTAMP=str(int(STAMP) + 60_000_000))
        last = record(_COMM="login", MESSAGE=None, __REALTIME_TIMESTAMP=str(int(STAMP) + 120_000_000))
        result = summary(last, middle, record())
        self.assertIn("Window records: 3; observed extent: 2026-12-23T09:00:00Z to 2026-12-23T09:02:00Z", result)
        self.assertIn("Usable window records: 1; observed extent: 2026-12-23T09:01:00Z to 2026-12-23T09:01:00Z", result)

    def test_negative_finding_needs_identified_records(self):
        other = record(_COMM="systemd")
        self.assertIn("No scoped messages", summary(other))
        for gap in ("{", record(), record(_COMM="login", MESSAGE="")):
            self.assertNotIn("No scoped messages", summary(other, gap))
        outside = record(__REALTIME_TIMESTAMP=str(int(END.timestamp()) * 1_000_000))
        self.assertIn("No scoped messages", summary(other, outside))

    def test_sudo_field_contents_are_data(self):
        for phrase in ("authentication failure", "command not allowed", "user NOT in sudoers"):
            for body in (f"PWD=/tmp/{phrase} ; USER=root ; COMMAND=/bin/true",
                         f"TTY=pts/0 ; COMMAND=/bin/echo {phrase}"):
                with self.subTest(body=body):
                    self.assertEqual(review.classify("sudo", "learner : " + body), "sudo-command")

    def test_sudo_result_before_fields(self):
        for result in ("user NOT in sudoers", "user NOT authorized on host", "authentication failure",
                       "command not allowed", "a password is required", "3 incorrect password attempts"):
            with self.subTest(result=result):
                message = f"learner : {result} ; PWD=/tmp ; COMMAND=/bin/true"
                self.assertEqual(review.classify("sudo-i", message), "sudo-denied")

    def test_unclear_sudo_records(self):
        for message in ("authentication failure", "learner : policy error command not allowed",
                        "learner : PWD=/tmp ; command not allowed ; COMMAND=x",
                        "learner : TTY=x ; COMMAND= ", "learner : TTY=one ; TTY=two ; COMMAND=x",
                        "learner : PWD=/tmp COMMAND=x", "learner : COMMAND not allowed here"):
            with self.subTest(message=message):
                self.assertEqual(review.classify("sudo", message), "review")

    def test_midnight_and_fractions(self):
        for time in ("24:00:00Z", "24:00:00.0+00:00", "24:00:00-01:00"):
            with self.assertRaises(ValueError):
                review.file_record(f"2026-12-23T{time} vm login: sample")
        for digits in range(1, 7):
            stamp = "2026-12-23T00:00:00." + "1" * digits + "Z"
            self.assertEqual(review.file_record(f"{stamp} vm login: sample")[0],
                             datetime(2026, 12, 23, microsecond=int(("1" * digits).ljust(6, "0")),
                                      tzinfo=timezone.utc))


if __name__ == "__main__":
    unittest.main()
