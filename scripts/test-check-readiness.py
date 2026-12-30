"""Exercise the readiness CLI with disposable filesystem and platform fixtures."""

from contextlib import redirect_stderr, redirect_stdout
import importlib.util
import io
import os
from pathlib import Path
import signal
import socket
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("check_readiness", Path(__file__).with_name("check-readiness.py"))
readiness = importlib.util.module_from_spec(spec)
spec.loader.exec_module(readiness)


def probe_deadline(signum, frame):
    raise AssertionError("Readiness fixture exceeded its 5-second deadline")


class ReadinessTests(unittest.TestCase):
    def setUp(self):
        fixture = tempfile.TemporaryDirectory()
        self.addCleanup(fixture.cleanup)
        self.root = Path(fixture.name)
        self.user_bin = self.root / "bin"
        self.helper_bin = self.root / "sbin"
        self.user_bin.mkdir()
        self.helper_bin.mkdir()
        self.target = self.root / "tool"
        self.target.write_text(f'#!/bin/sh\n: > "{self.root}/executed"\n')
        self.target.chmod(0o700)
        names = {name for _, group in readiness.CORE_COMMANDS + readiness.HELPER_COMMANDS
                 for name in group.split()}
        names.update("journalctl systemctl git hostnamectl sha256sum dpkg-query lsns env".split())
        for directory in (self.user_bin, self.helper_bin):
            for name in names:
                (directory / name).symlink_to(self.target)
        self.modules = {"venv", "ensurepip"}
        self.put("etc/os-release", "ID=ubuntu\nPRETTY_NAME=private-fixture-name\n")
        self.put("proc/1/comm", "systemd\n")
        self.put("run/systemd/system/.keep")
        self.put("var/log/auth.log", "Private fixture: learner-secret 192.0.2.5\n")
        for helper in readiness.CORE_FILES:
            self.put(f"scripts/{helper}")

    def put(self, name, content=""):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def block_directory(self, name):
        if os.geteuid() == 0:
            self.skipTest("Filesystem permission fixture requires a regular user")
        path = self.root / name
        path.chmod(0)
        self.addCleanup(path.chmod, 0o700)
        with self.assertRaises(PermissionError):
            (path / "permission-probe").stat()

    def check(self, *args, platform="linux", arch="aarch64", version=(3, 11), module_error=None, uid=1000):
        output = io.StringIO()
        with (
            patch.object(readiness.sys, "platform", platform),
            patch.object(readiness.sys, "version_info", version),
            patch.object(readiness.os, "uname", return_value=SimpleNamespace(machine=arch)),
            patch.object(readiness.os, "geteuid", return_value=uid),
            patch.dict(os.environ, PATH=str(self.user_bin)),
            patch.object(readiness, "HELPER_PATH", str(self.helper_bin)),
            patch.object(readiness, "find_spec", side_effect=module_error or (lambda name: name in self.modules)),
            redirect_stdout(output),
            redirect_stderr(output),
        ):
            previous = signal.signal(signal.SIGALRM, probe_deadline)
            signal.alarm(5)
            try:
                status = readiness.main(list(args), self.root, self.root / "scripts")
            except SystemExit as exit_result:
                status = exit_result.code
            finally:
                signal.alarm(0)
                signal.signal(signal.SIGALRM, previous)
        self.assertFalse((self.root / "executed").exists())
        return status, output.getvalue()

    def test_guest_prerequisites_pass_with_manual_checks(self):
        self.assertEqual(readiness.HELPER_PATH, "/usr/sbin:/usr/bin:/sbin:/bin")
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("[PASS] ARM64 Linux", output)
        self.assertIn("Ubuntu userspace identified", output)
        self.assertIn("[PASS] systemd PID 1", output)
        self.assertIn("[UNVERIFIED] For Labs 06–07", output)
        self.assertNotIn("Optional Lab 03", output)

    def test_command_targets_on_both_paths(self):
        fifo = self.root / "pipe"
        os.mkfifo(fifo)
        fifo.chmod(0o700)
        for directory, name, label in ((self.user_bin, "sudo", "user"), (self.helper_bin, "nft", "helper")):
            path = directory / name
            path.unlink()
            for kind in ("fifo", "fifo-link", "socket", "directory", "dangling", "loop", "nonexec", "device"):
                with self.subTest(command=name, kind=kind):
                    if kind == "fifo":
                        os.mkfifo(path)
                        path.chmod(0o700)
                    elif kind == "socket":
                        with socket.socket(socket.AF_UNIX) as sock:
                            sock.bind(str(path))
                        path.chmod(0o700)
                    elif kind == "directory":
                        path.mkdir()
                    elif kind == "nonexec":
                        path.touch(mode=0o600)
                    else:
                        path.symlink_to({"fifo-link": fifo, "dangling": "missing",
                                         "loop": path, "device": "/dev/null"}[kind])
                    status, output = self.check()
                    self.assertEqual(status, 1)
                    self.assertIn(f"missing from {label} PATH: {name}", output)
                    if kind == "directory":
                        path.rmdir()
                    else:
                        path.unlink()
            path.write_bytes(self.target.read_bytes())
            path.chmod(0o700)
            self.assertEqual(self.check()[0], 0)

    def test_uninspectable_commands(self):
        self.put("restricted/tool")
        (self.root / "restricted/tool").chmod(0o700)
        for path in (self.user_bin / "sudo", self.helper_bin / "nft"):
            path.unlink()
            path.symlink_to(self.root / "restricted/tool")
        self.block_directory("restricted")
        status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("missing from user PATH: sudo", output)
        self.assertIn("missing from helper PATH: nft", output)
        self.assertNotIn(str(self.root), output)

    def test_lookup_errors_and_invalid_paths(self):
        self.assertFalse(readiness.executable("test", "bad\x00path"))
        with patch.object(readiness.shutil, "which", return_value=str(self.root / "vanished")):
            self.assertFalse(readiness.executable("test"))

    def test_support_tools_are_separate_from_core_execution(self):
        for name in ("hostnamectl", "sha256sum", "git", "dpkg-query"):
            (self.user_bin / name).unlink()
        for name in ("lsns", "env", "ls"):
            (self.helper_bin / name).unlink()
        status, output = self.check()
        self.assertEqual(status, 0)
        for warning in ("user PATH: hostnamectl", "system PATH: lsns, env, ls",
                        "user PATH: sha256sum", "user PATH: git, dpkg-query"):
            self.assertIn(warning, output)

    def test_unsuitable_journal_tool_cannot_supply_missing_log_source(self):
        (self.root / "var/log/auth.log").unlink()
        journal = self.user_bin / "journalctl"
        journal.unlink()
        os.mkfifo(journal)
        journal.chmod(0o700)
        status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("neither journalctl nor an active auth.log", output)
        self.assertNotIn("[PASS] systemd PID 1", output)

    def test_pid_one_record_has_at_most_one_trailing_newline(self):
        for record in ("systemd", "systemd\n", "systemd\n\n", "systemd\r\n", "systemd\nother\n"):
            with self.subTest(record=record):
                self.put("proc/1/comm", record)
                status, output = self.check()
                self.assertEqual(status, 0)
                if record in ("systemd", "systemd\n"):
                    self.assertIn("[PASS] systemd PID 1", output)
                else:
                    self.assertIn("[UNVERIFIED] Could not inspect PID 1", output)
                    self.assertNotIn("[PASS] systemd PID 1", output)

    def test_host_does_not_try_guest_checks(self):
        self.user_bin.rename(self.root / "absent")
        status, output = self.check("--with-sentinellite", platform="darwin", arch="arm64")
        self.assertEqual(status, 0)
        self.assertIn("Apple Silicon macOS host", output)
        self.assertIn("checked inside the Linux guest", output)
        self.assertNotIn("Core curriculum", output)

    def test_unsupported_platform_and_architecture(self):
        for platform, arch in (("linux", "x86_64"), ("darwin", "x86_64"), ("win32", "arm64")):
            with self.subTest(platform=platform, arch=arch):
                status, output = self.check(platform=platform, arch=arch)
                self.assertEqual(status, 2)
                self.assertIn("[FAIL] Unsupported OS or architecture", output)
                self.assertNotIn("Core curriculum", output)

    def test_container_is_not_treated_as_a_guest(self):
        self.put("run/.containerenv")
        status, output = self.check()
        self.assertEqual(status, 2)
        self.assertIn("[FAIL] A Linux container marker", output)

    def test_inaccessible_container_marker_blocks_guest_check(self):
        self.put("restricted/container")
        marker = self.root / ".dockerenv"
        marker.symlink_to("restricted/container")
        self.block_directory("restricted")
        with self.assertRaises(PermissionError):
            marker.stat()
        status, output = self.check()
        self.assertEqual(status, 2)
        self.assertIn("[UNVERIFIED] Could not inspect Linux container markers", output)
        self.assertNotIn("Core curriculum", output)
        self.assertNotIn(str(self.root), output)

    def test_inaccessible_systemd_runtime_directory_is_unverified(self):
        self.put("restricted/system/.keep")
        runtime = self.root / "run/systemd/system"
        runtime.rename(self.root / "unused-system")
        runtime.symlink_to("../../restricted/system", target_is_directory=True)
        self.block_directory("restricted")
        with self.assertRaises(PermissionError):
            runtime.stat()
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("[UNVERIFIED] Could not inspect the systemd runtime directory", output)
        self.assertNotIn("[PASS] systemd PID 1", output)
        self.assertNotIn(str(self.root), output)

    def test_inaccessible_helper_directory_blocks_core_check(self):
        self.block_directory("scripts")
        status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("[UNVERIFIED] Could not inspect lab helper files: review-auth-logs.py, isolated-network-lab.sh", output)
        self.assertNotIn("Missing lab helper files", output)
        self.assertNotIn(str(self.root), output)

    def test_unreadable_helper_file_blocks_core_check(self):
        if os.geteuid() == 0:
            self.skipTest("Filesystem permission fixture requires a regular user")
        helper = self.root / "scripts/review-auth-logs.py"
        helper.chmod(0)
        self.addCleanup(helper.chmod, 0o600)
        with self.assertRaises(PermissionError):
            helper.read_bytes()
        status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("[UNVERIFIED] Could not inspect lab helper files: review-auth-logs.py", output)
        self.assertNotIn(str(self.root), output)

    def test_readable_helper_symlink_needs_no_execute_permission(self):
        self.put("helpers/copied-helper.py", "private-helper-contents\n")
        target = self.root / "helpers/copied-helper.py"
        target.chmod(0o400)
        helper = self.root / "scripts/review-auth-logs.py"
        helper.unlink()
        helper.symlink_to("../helpers/copied-helper.py")
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("helper files are readable", output)
        self.assertNotIn("private-helper-contents", output)

    def test_nonregular_helper_is_rejected_without_opening_it(self):
        helper = self.root / "scripts/review-auth-logs.py"
        helper.unlink()
        os.mkfifo(helper)
        with patch.object(readiness.os, "open", wraps=os.open) as opened:
            status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("Could not inspect lab helper files: review-auth-logs.py", output)
        self.assertNotIn(helper, [call.args[0] for call in opened.call_args_list])

    def test_helper_changed_before_open_blocks_core_check(self):
        helper = self.root / "scripts/review-auth-logs.py"
        replacement = helper.with_suffix(".replacement")
        real_open = os.open

        def replace_then_open(path, flags, *args, **kwargs):
            if path == helper:
                replacement.replace(helper)
            return real_open(path, flags, *args, **kwargs)

        for kind in ("regular file", "FIFO"):
            with self.subTest(kind=kind):
                self.put("scripts/review-auth-logs.py")
                if kind == "FIFO":
                    os.mkfifo(replacement)
                else:
                    replacement.touch()
                with patch.object(readiness.os, "open", side_effect=replace_then_open):
                    status, output = self.check()
                self.assertEqual(status, 1)
                self.assertIn("Could not inspect lab helper files: review-auth-logs.py", output)
                helper.unlink()

    def test_missing_core_commands_and_helper(self):
        (self.user_bin / "sudo").unlink()
        (self.helper_bin / "nft").unlink()
        (self.helper_bin / "tcpdump").unlink()
        (self.root / "scripts/review-auth-logs.py").unlink()
        status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("missing from user PATH: sudo", output)
        for tool in ("nft", "tcpdump"):
            self.assertIn(f"missing from helper PATH: {tool}", output)
        self.assertIn("Missing lab helper files: review-auth-logs.py", output)
        self.assertIn("Prepare Missing Tools", output)

    def test_missing_rm_blocks_isolated_labs(self):
        (self.helper_bin / "rm").unlink()
        status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("[FAIL] Labs 06–07: missing from helper PATH: rm", output)

    def test_root_cannot_qualify_regular_user_access(self):
        status, output = self.check("--with-sentinellite", uid=0)
        self.assertEqual(status, 1)
        self.assertIn("regular lab user without sudo", output)
        self.assertNotIn("helper files are readable", output)

    def test_debian_sbin_and_journal_only_guest(self):
        self.put("etc/os-release", "ID=debian\n")
        (self.user_bin / "nft").unlink()
        (self.user_bin / "tcpdump").unlink()
        (self.root / "var/log/auth.log").unlink()
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("found on helper PATH: nft", output)
        self.assertIn("[WARN] Lab 02", output)
        self.assertNotIn("[FAIL]", output)

    def test_user_path_cannot_supply_missing_helper_dependencies(self):
        for name in ("python3", "nft"):
            (self.helper_bin / name).unlink()
        status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("missing from helper PATH: python3", output)
        self.assertIn("missing from helper PATH: nft", output)
        for name in ("python3", "nft"):
            (self.helper_bin / name).symlink_to(self.target)
        self.assertEqual(self.check()[0], 0)

    def test_missing_learner_tools_are_reported(self):
        missing = ("ip", "getent", "rmdir")
        for name in missing:
            (self.user_bin / name).unlink()
        status, output = self.check()
        self.assertEqual(status, 1)
        for command in missing:
            self.assertIn(f"missing from user PATH: {command}", output)

    def test_core_python_minimum(self):
        status, output = self.check(version=(3, 9))
        self.assertEqual(status, 1)
        self.assertIn("[FAIL] Lab 02: use Python 3.10+", output)

    def test_log_file_fallback_in_non_systemd_environment(self):
        self.put("proc/1/comm", "private-init-name\n")
        (self.user_bin / "journalctl").unlink()
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("[WARN] The expected systemd setup", output)
        self.assertIn("[PASS] Lab 02: an active auth.log file path", output)
        self.assertNotIn("private-init-name", output)

    def test_journal_fallback_and_no_observable_log_source(self):
        (self.root / "var/log/auth.log").unlink()
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("Use the documented journal path", output)
        (self.user_bin / "journalctl").unlink()
        status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("[FAIL] Lab 02: neither journalctl nor an active auth.log", output)

    def test_missing_pid_and_unavailable_log_metadata(self):
        (self.root / "proc/1/comm").unlink()
        log = self.root / "var/log/auth.log"
        log.unlink()
        log.symlink_to(log)  # A failed stat, distinct from an absent file.
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("[UNVERIFIED] Could not inspect PID 1", output)
        self.assertIn("[UNVERIFIED] Lab 02: auth.log metadata is unavailable", output)
        (self.user_bin / "journalctl").unlink()
        status, output = self.check()
        self.assertEqual(status, 1)
        self.assertIn("[FAIL] Lab 02: journalctl is absent and auth.log could not be verified", output)

    def test_distribution_fallback_and_unavailable_metadata(self):
        (self.root / "etc/os-release").unlink()
        self.put("usr/lib/os-release", 'ID="debian"\n')
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("Debian userspace identified", output)
        (self.root / "usr/lib/os-release").unlink()
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("[UNVERIFIED] Linux distribution metadata is unavailable", output)

    def test_distribution_symlink_and_primary_file_precedence(self):
        self.put("usr/lib/os-release", "ID=debian\n")
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("Ubuntu userspace identified", output)
        primary = self.root / "etc/os-release"
        primary.unlink()
        primary.symlink_to("../usr/lib/os-release")
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("Debian userspace identified", output)

    def test_distribution_duplicate_id_uses_last_value(self):
        for release, expected in (
            ('ID=ubuntu\nID="debian"\n', "[PASS] Debian userspace identified"),
            ("ID=ubuntu\nID=other\n", "[WARN] Linux distribution is outside"),
            ("ID=other\nID='ubuntu'\n", "[PASS] Ubuntu userspace identified"),
            ('ID=ubuntu\nID=""\n', "[UNVERIFIED] Linux distribution metadata"),
        ):
            with self.subTest(release=release):
                self.put("etc/os-release", release)
                status, output = self.check()
                self.assertEqual(status, 0)
                self.assertIn(expected, output)
                if not expected.startswith("[PASS]"):
                    self.assertNotIn("userspace identified", output)

    def test_fifos_at_metadata_paths_do_not_block(self):
        self.put("usr/lib/os-release", "ID=debian\n")
        for name in ("etc/os-release", "proc/1/comm"):
            path = self.root / name
            path.unlink()
            os.mkfifo(path)
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("[UNVERIFIED] Linux distribution metadata", output)
        self.assertIn("[UNVERIFIED] Could not inspect PID 1", output)
        self.assertNotIn("userspace identified", output)

    def test_metadata_replaced_by_fifo_after_stat_does_not_block(self):
        primary = self.root / "etc/os-release"
        real_open = os.open

        def replace_then_open(path, flags, *args, **kwargs):
            if path == primary:
                primary.unlink()
                os.mkfifo(primary)
            return real_open(path, flags, *args, **kwargs)

        with patch.object(readiness.os, "open", side_effect=replace_then_open):
            status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("[UNVERIFIED] Linux distribution metadata", output)

    def test_invalid_or_oversized_release_does_not_use_vendor_fallback(self):
        self.put("usr/lib/os-release", "ID=debian\n")
        for case, data in (
            ("missing ID", b"NAME=fixture\n"),
            ("unterminated quote", b'ID="ubuntu\n'),
            ("invalid UTF-8", b"ID=ubuntu\nNAME=\xff\n"),
            ("NUL byte", b"ID=ubuntu\n\x00"),
            ("oversized", b"ID=ubuntu\n#" + b"x" * readiness.OS_RELEASE_LIMIT),
        ):
            with self.subTest(case=case):
                (self.root / "etc/os-release").write_bytes(data)
                status, output = self.check()
                self.assertEqual(status, 0)
                self.assertIn("[UNVERIFIED] Linux distribution metadata", output)
                self.assertNotIn("userspace identified", output)

    def test_unreadable_release_does_not_use_vendor_fallback(self):
        if os.geteuid() == 0:
            self.skipTest("Filesystem permission fixture requires a regular user")
        self.put("usr/lib/os-release", "ID=debian\n")
        primary = self.root / "etc/os-release"
        primary.chmod(0)
        self.addCleanup(primary.chmod, 0o600)
        status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("[UNVERIFIED] Linux distribution metadata", output)
        self.assertNotIn("userspace identified", output)

    def test_optional_prerequisites_do_not_block_the_core(self):
        status, output = self.check("--with-sentinellite")
        self.assertEqual(status, 0)
        self.assertIn("Optional Lab 03", output)
        self.assertIn("[PASS] Git was found", output)
        self.assertIn("exposes venv and ensurepip", output)
        self.modules.remove("ensurepip")
        (self.user_bin / "git").unlink()
        status, output = self.check("--with-sentinellite", version=(3, 10))
        self.assertEqual(status, 0)
        self.assertIn("[WARN] Git is absent", output)
        self.assertIn("[WARN] Optional prerequisites missing: Python 3.11+, venv", output)

    def test_optional_discovery_error_preserves_core_result(self):
        for expected in (0, 1):
            with self.subTest(core_status=expected):
                if expected:
                    (self.helper_bin / "nft").unlink()
                status, output = self.check("--with-sentinellite", module_error=ImportError("private finder details"))
                self.assertEqual(status, expected)
                self.assertIn("[UNVERIFIED] Could not inspect the optional venv and ensurepip modules", output)
                self.assertNotIn("exposes venv and ensurepip", output)
                self.assertNotIn("private finder details", output)

    def test_private_metadata_and_log_content_are_not_printed(self):
        self.put("etc/os-release", "ID=private-fixture-name\n")
        with (
            patch.object(Path, "open", autospec=True, side_effect=Path.open) as opened,
            patch.object(readiness.os, "open", wraps=os.open) as os_opened,
        ):
            status, output = self.check()
        self.assertEqual(status, 0)
        self.assertIn("[WARN] Linux distribution is outside", output)
        for private in (str(self.root), "private-fixture-name", "learner-secret", "192.0.2.5"):
            self.assertNotIn(private, output)
        paths = [call.args[0] for call in opened.call_args_list + os_opened.call_args_list]
        self.assertNotIn(self.root / "var/log/auth.log", paths)

    def test_cli_help_and_invalid_argument(self):
        status, output = self.check("--help")
        self.assertEqual(status, 0)
        self.assertIn("--with-sentinellite", output)
        status, output = self.check("--unknown")
        self.assertEqual(status, 2)
        self.assertIn("unrecognized arguments", output)


if __name__ == "__main__":
    unittest.main()
