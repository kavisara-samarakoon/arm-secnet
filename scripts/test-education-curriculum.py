"""Exercise curriculum section and status checks using Markdown fixtures."""

from contextlib import redirect_stdout
import importlib.util
import io
from pathlib import Path, PurePosixPath
import re
import unittest

from markdown_it import MarkdownIt


ROOT = Path(__file__).resolve().parents[1]
LEARNER = PurePosixPath("docs/education/learner-guide.md")
INSTRUCTOR = PurePosixPath("docs/education/instructor-guide.md")
VM_SETUP = PurePosixPath("docs/setup/arm64-linux-vm-setup.md")
LAB06 = PurePosixPath("docs/labs/lab-06-linux-firewall-fundamentals.md")
PROGRESSION = "Complete the Labs in Order"
SESSIONS = "Suggested Sessions"
COMPLETION = "Evidence and Completion"
SPEC = importlib.util.spec_from_file_location("validate_education", ROOT / "scripts/validate-education.py")
education = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(education)


class CurriculumTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.parser = MarkdownIt("commonmark").enable(["table", "strikethrough"])
        paths = (PurePosixPath("README.md"), VM_SETUP, LEARNER, INSTRUCTOR, *education.REQUIRED_LABS)
        cls.source = {path: (ROOT / path).read_text(encoding="utf-8") for path in paths}
        cls.documents = {path: cls.parser.parse(source) for path, source in cls.source.items()}

    def check(self, page=None, fixture=None, expected_problem=None):
        documents = self.documents.copy()
        if page is not None:
            self.assertNotEqual(fixture, self.source[page])
            documents[page] = self.parser.parse(fixture)
        output = io.StringIO()
        with redirect_stdout(output):
            valid = education.check_curriculum(documents)
        self.assertEqual(valid, expected_problem is None, output.getvalue())
        if expected_problem:
            self.assertIn(expected_problem, output.getvalue())

    def split_section(self, page, title):
        before, heading, body = self.source[page].partition(f"\n## {title}\n")
        self.assertTrue(heading)
        section, boundary, after = body.partition("\n## ")
        self.assertTrue(boundary)
        return before + heading, section, boundary + after

    def duplicate_progression(self, page, title, optional, required):
        before, section, after = self.split_section(page, title)
        self.assertIn(optional, section)
        invalid = section.replace(optional, required)
        self.check(page, f"{before}{invalid}\n## {title}\n{section}{after}",
                   f"Duplicate curriculum heading in {page}: {title}")

    def test_current_curriculum(self):
        self.check()

    def test_duplicate_learner_progression_cannot_hide_required_lab03(self):
        self.duplicate_progression(LEARNER, PROGRESSION, "Optional after the core", "Required after Lab 08")

    def test_duplicate_instructor_sessions_cannot_hide_required_lab03(self):
        self.duplicate_progression(INSTRUCTOR, SESSIONS, "Lab 03 · Optional", "Lab 03 · Required")

    def test_duplicate_completion_cannot_hide_quoted_checklist(self):
        before, section, after = self.split_section(LAB06, COMPLETION)
        quoted = re.sub(r"^- \[ \]", "> - [ ]", section, flags=re.M)
        self.assertNotEqual(quoted, section)
        self.check(LAB06, f"{before}{quoted}\n## {COMPLETION}\n{section}{after}",
                   f"Duplicate curriculum heading in {LAB06}: {COMPLETION}")

    def test_unrelated_h1_ends_learner_progression(self):
        before, section, after = self.split_section(LEARNER, PROGRESSION)
        prose, table, rows = section.partition("\n| Lab |")
        self.assertTrue(table)
        self.check(LEARNER, f"{before}{prose}\n# Unrelated heading\n{table}{rows}{after}",
                   f"Incorrect ARM-P02 lab sequence in {LEARNER}")

    def test_second_live_heading_with_different_markup_is_ambiguous(self):
        before, section, after = self.split_section(LEARNER, PROGRESSION)
        self.check(LEARNER, f"{before}{section}\n### **complete the labs in order**\n{after}",
                   f"Duplicate curriculum heading in {LEARNER}: {PROGRESSION}")

    def test_heading_cannot_shadow_the_progression_fragment(self):
        before, section, after = self.split_section(INSTRUCTOR, SESSIONS)
        preceding = before.replace(f"## {SESSIONS}", f"## {SESSIONS}!\n\nExample.\n\n## {SESSIONS}")
        self.check(INSTRUCTOR, f"{preceding}{section}{after}", f"Duplicate curriculum heading in {INSTRUCTOR}: {SESSIONS}")

    def test_earlier_nested_examples_cannot_claim_the_progression_fragment(self):
        for page, title in ((LEARNER, PROGRESSION), (INSTRUCTOR, SESSIONS)):
            for marker in ("> ", "- "):
                with self.subTest(page=page, marker=marker):
                    heading = f"## {title}"
                    fixture = self.source[page].replace(heading, f"{marker}{heading}\n\n{heading}", 1)
                    self.check(page, fixture, f"Progression fragment #{education.heading_stem(title)} "
                                              f"does not resolve to the live H2 in {page}")

    def test_later_nested_examples_preserve_the_progression_fragment(self):
        for page, title in ((LEARNER, PROGRESSION), (INSTRUCTOR, SESSIONS)):
            with self.subTest(page=page):
                fixture = self.source[page] + f"\n> ## {title}\n\n- ## {title}\n"
                self.check(page, fixture)

    def test_readme_and_vm_setup_link_to_the_live_progression(self):
        for page in (PurePosixPath("README.md"), VM_SETUP):
            with self.subTest(page=page):
                fixture = self.source[page].replace("#complete-the-labs-in-order", "#submit-your-work", 1)
                self.check(page, fixture, f"Missing link to learner progression in {page}")

    def test_navigation_still_recognizes_quoted_and_duplicate_heading_fragments(self):
        page = PurePosixPath("navigation-fixture.md")
        tokens = self.parser.parse(
            "> ## Example!\n\n## Example\n\n[quoted](#example) and [live][target].\n\n[target]: #example-1\n"
        )
        output = io.StringIO()
        with redirect_stdout(output):
            valid = education.check_links({page: tokens}, {page})
        self.assertTrue(valid, output.getvalue())
        self.assertIn("2 heading fragments checked, 0 broken", output.getvalue())

    def test_non_live_progression_cannot_supply_a_table(self):
        before, section, after = self.split_section(INSTRUCTOR, SESSIONS)
        for name, wrap in (
            ("quote", lambda content: "\n".join(f"> {line}" for line in content.splitlines())),
            ("comment", lambda content: f"<!--\n{content}\n-->"),
            ("fence", lambda content: f"```markdown\n{content}\n```"),
        ):
            with self.subTest(name=name):
                example = wrap(f"## {SESSIONS}\n{section}")
                prefix = before.removesuffix(f"## {SESSIONS}\n")
                self.check(INSTRUCTOR, f"{prefix}{example}\n{after}",
                           f"Incorrect ARM-P02 lab sequence in {INSTRUCTOR}")

    def test_quoted_lab_prose_and_commands_do_not_supply_required_content(self):
        title = "Practical Procedures"
        before, section, after = self.split_section(LAB06, title)
        quoted = "\n".join(f"> {line}" for line in section.splitlines())
        self.check(LAB06, f"{before}\n{quoted}\n{after}", f"Missing ARM-P02 section content in {LAB06}: {title}")

    def test_supported_heading_and_list_formatting_alongside_quotes(self):
        before, section, after = self.split_section(LAB06, COMPLETION)
        before = before.replace(f"## {COMPLETION}", f"  ## **{COMPLETION}** ##")
        section = section.replace("- [ ]", "+ [x]")
        quoted = f"> ## {COMPLETION}\n> - [ ] An example\n"
        self.check(LAB06, f"{before}\n{quoted}\n{section}{after}")
        before, section, after = self.split_section(LEARNER, PROGRESSION)
        before = before.replace(f"## {PROGRESSION}", f"**{PROGRESSION}**\n---")
        self.check(LEARNER, f"{before}{section}{after}")

    def test_learner_required_status_and_caption_reject_contradictions(self):
        for old, new in (
            ("Required after Lab 02, 35–45 min", "Optional, 35–45 min"),
            ("Required after Lab 02, 35–45 min", "Required, but optional for completion"),
            ("Required after Lab 02, 35–45 min", "Required after Lab 03, 35–45 min"),
            ("04 · Defensive Linux Process and Service Investigation]", "04 · Optional]"),
        ):
            with self.subTest(status=new):
                self.check(LEARNER, self.source[LEARNER].replace(old, new),
                           f"Lab 04 must be marked required in {LEARNER}")

    def test_instructor_required_status_rejects_contradictions(self):
        for label in ("Lab 04 · Optional", "Lab 04 · Required except for completion", "Lab 03 · Required"):
            with self.subTest(label=label):
                fixture = self.source[INSTRUCTOR].replace("Lab 04 · Required", label)
                self.check(INSTRUCTOR, fixture, f"Lab 04 must be marked required in {INSTRUCTOR}")

    def test_required_rows_allow_supported_formatting(self):
        learner = self.source[LEARNER].replace("Required, 45–60 min", "**REQUIRED**", 1)
        learner = learner.replace("Required after Lab 01, 45–60 min", "*Required* (after Lab 01), 45-60 min")
        self.check(LEARNER, learner)
        instructor = self.source[INSTRUCTOR].replace("Lab 01 · Required", "Lab 01 (**Required**)")
        instructor = instructor.replace("Lab 02 · Required", "Lab 02 — *required*")
        self.check(INSTRUCTOR, instructor)


if __name__ == "__main__":
    unittest.main()
