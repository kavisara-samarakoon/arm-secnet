"""Check required teaching pages and local Markdown destinations."""

import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import subprocess
import sys
import unicodedata
from urllib.parse import unquote, urlsplit

try:
    from markdown_it import MarkdownIt
except ImportError:
    sys.exit("Install scripts/validation-requirements.txt in a Python 3.10+ virtual environment.")

PAGES = (
    "docs/roadmap.md",
    "docs/education/learner-guide.md",
    "docs/education/instructor-guide.md",
    "docs/education/templates/assessment-rubric.md",
    "docs/education/templates/evidence-checklist.md",
    "docs/education/templates/investigation-report.md",
    "docs/education/templates/lab-authoring.md",
    "docs/education/templates/student-worksheet.md",
)
LABS = tuple(PurePosixPath("docs/labs", name) for name in (
    "lab-04-linux-process-service-investigation.md",
    "lab-05-network-visibility-investigation.md",
    "lab-06-linux-firewall-fundamentals.md",
    "lab-07-defensive-packet-analysis.md",
    "lab-08-guided-incident-investigation.md",
))
REQUIRED_LABS = (
    PurePosixPath("docs/labs/lab-01-linux-baseline.md"),
    PurePosixPath("docs/labs/lab-02-auth-log-analysis.md"),
    *LABS,
)
OPTIONAL_LAB = PurePosixPath("docs/labs/lab-03-sentinellite-dashboard.md")
TEACHING_SEQUENCE = (*REQUIRED_LABS, OPTIONAL_LAB)
TASK_MARKER = re.compile(r"^\[[ xX]\](?=\s|$)")
LAB_SECTIONS = (
    "Learning Outcomes",
    "Prerequisites",
    "Authorized Scope",
    "Practical Procedures",
    "Evidence and Completion",
    "Troubleshooting and Compatibility",
)


def inline_text(tokens):
    return "".join(
        " " if token.type in {"softbreak", "hardbreak"} else token.content
        for token in tokens
        if token.type in {"softbreak", "hardbreak", "text", "code_inline"}
    )


def headings(tokens):
    anchors = set()
    for index, token in enumerate(tokens[:-1]):
        if token.type != "heading_open":
            continue
        title = inline_text(tokens[index + 1].children or []).strip().lower()
        stem = "".join(
            "-" if char == " " else char
            for char in title
            if char in " -_" or unicodedata.category(char)[0] in "LMN"
        )
        slug, suffix = stem, 1
        while slug in anchors:
            slug = f"{stem}-{suffix}"
            suffix += 1
        anchors.add(slug)
    return anchors


def has_body_text(tokens):
    return any(
        any(char.isalnum() for char in inline_text(token.children or []))
        for before, token in zip(tokens, tokens[1:])
        if token.type == "inline" and before.type != "heading_open"
    )


def git_paths(root):
    result = subprocess.check_output(
        ["git", "-C", root, "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
    )
    return {
        PurePosixPath(os.fsdecode(item))
        for item in result.split(b"\0")
        if item and (root / os.fsdecode(item)).is_file()
    }


def level_two_sections(tokens):
    sections = {}
    title = None
    for index, token in enumerate(tokens):
        if token.type == "heading_open" and token.tag == "h2":
            title = inline_text(tokens[index + 1].children or [])
            sections[title] = []
        if title is not None:
            sections[title].append(token)
    return sections


def linked_paths(path, tokens):
    for token in tokens:
        for child in token.children or []:
            if child.type == "link_open":
                link = urlsplit(child.attrGet("href"))
                if not (link.scheme or link.netloc or not link.path):
                    local = unquote(link.path)
                    target = local.lstrip("/") if local.startswith("/") else path.parent / local
                    yield PurePosixPath(posixpath.normpath(target))


def optional_lab_row(path, tokens):
    cells = []
    for index, token in enumerate(tokens):
        if token.type == "tr_close":
            if cells and OPTIONAL_LAB in linked_paths(path, cells[:1]):
                return [inline_text(cell.children or []) for cell in cells]
        elif token.type == "tr_open":
            cells = []
        elif token.type == "inline" and tokens[index - 1].type == "td_open":
            cells.append(token)
    return []


def has_completion_checklist(tokens):
    items = []
    for index, token in enumerate(tokens[:-2]):
        if (token.type == "list_item_open" and tokens[index + 1].type == "paragraph_open"
                and tokens[index + 2].type == "inline"):
            text = inline_text(tokens[index + 2].children or [])
            if TASK_MARKER.match(text):
                items.append(TASK_MARKER.sub("", text, count=1).strip())
    return bool(items) and all(any(char.isalnum() for char in item) for item in items)


def check_curriculum(documents):
    problems = []
    for lab in REQUIRED_LABS:
        section = "Evidence and Completion" if lab in LABS else "Completion Checklist"
        sections = level_two_sections(documents.get(lab, []))
        if not has_completion_checklist(sections.get(section, [])):
            problems.append(f"Missing or empty required lab completion checklist: {lab}")

    for lab in LABS:
        tokens = documents.get(lab, [])
        if not has_body_text(tokens):
            problems.append(f"Missing ARM-P02 lab body content: {lab}")
            continue
        sections = level_two_sections(tokens)
        for section in LAB_SECTIONS:
            if not has_body_text(sections.get(section, [])):
                problems.append(f"Missing ARM-P02 section content in {lab}: {section}")
        if not any(token.type == "fence" and token.info.strip() == "bash" and token.content.strip()
                   for token in sections.get("Practical Procedures", [])):
            problems.append(f"Missing ARM-P02 procedure command in {lab}")

    readme = PurePosixPath("README.md")
    if not set(TEACHING_SEQUENCE).issubset(linked_paths(readme, documents.get(readme, []))):
        problems.append("Missing ARM-P02 lab navigation in README.md")
    for name, section in (
        ("docs/education/learner-guide.md", "Complete the Labs in Order"),
        ("docs/education/instructor-guide.md", "Suggested Sessions"),
    ):
        page = PurePosixPath(name)
        tokens = level_two_sections(documents.get(page, [])).get(section, [])
        sequence = tuple(target for target in linked_paths(page, tokens) if target in TEACHING_SEQUENCE)
        if sequence != TEACHING_SEQUENCE:
            problems.append(f"Incorrect ARM-P02 lab sequence in {name}")
        row = optional_lab_row(page, tokens)
        if section == "Complete the Labs in Order":
            marked_optional = len(row) > 1 and row[1].partition(",")[0] == "Optional after the core"
        else:
            marked_optional = bool(row) and row[0] == "Lab 03 · Optional"
        if not marked_optional:
            problems.append(f"Lab 03 must be marked optional in {name}")

    for problem in problems:
        print(problem)
    if not problems:
        print(f"ARM-P02 curriculum: {len(LABS)} lab pages and 3 navigation entry points checked")
    return not problems


def check_links(documents, paths):
    anchors = {path: headings(tokens) for path, tokens in documents.items()}
    directories = {parent for path in paths for parent in path.parents}
    files = fragments = broken = 0
    for path, tokens in documents.items():
        line = 1
        for token in tokens:
            if token.map:
                line = token.map[0] + 1
            if token.type != "inline":
                continue
            for child in token.children or []:
                attribute = {"link_open": "href", "image": "src"}.get(child.type)
                if not attribute:
                    continue
                destination = child.attrGet(attribute)
                link = urlsplit(destination)
                if link.scheme or link.netloc:
                    continue
                local = unquote(link.path)
                if local.startswith("/"):
                    target = PurePosixPath(posixpath.normpath(local.lstrip("/")))
                elif local:
                    target = PurePosixPath(posixpath.normpath(path.parent / local))
                else:
                    target = path
                fragment = unquote(link.fragment)
                files += bool(local)
                check_heading = bool(fragment) and (target in documents or not local)
                fragments += check_heading
                if target not in paths and target not in directories:
                    problem = "missing repository target"
                elif check_heading and fragment not in anchors[target]:
                    problem = "missing Markdown heading"
                else:
                    continue
                broken += 1
                print(f"Broken link in {path}:{line}: {destination} ({problem})")
    print(f"Markdown targets: {files} local paths and {fragments} heading fragments checked, {broken} broken")
    return broken == 0


def main():
    if len(sys.argv) > 2:
        sys.exit("Usage: validate-education.py [repository-directory]")
    root = Path(sys.argv[1]).resolve() if len(sys.argv) == 2 else Path(__file__).resolve().parents[1]
    parser = MarkdownIt("commonmark").enable(["table", "strikethrough"])
    try:
        paths = git_paths(root)
        documents = {
            path: parser.parse((root / path).read_text(encoding="utf-8"))
            for path in sorted(paths)
            if path.suffix.lower() == ".md"
        }
    except (OSError, UnicodeError, subprocess.CalledProcessError) as error:
        sys.exit(f"Cannot read repository Markdown: {error}")
    invalid = [page for page in PAGES if not has_body_text(documents.get(PurePosixPath(page), []))]
    for page in invalid:
        print(f"Missing ARM-P01 body content: {page}")
    if not invalid:
        print("ARM-P01 roadmap and seven education pages have body content")
    curriculum_ok = check_curriculum(documents)
    links_ok = check_links(documents, paths)
    return 0 if not invalid and curriculum_ok and links_ok else 1


if __name__ == "__main__":
    sys.exit(main())
