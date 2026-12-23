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
OPTIONAL_STATUS = r"optional(?: extension)?(?: after the core| \(after the core\))?"
DURATION = r"(?:, \d+(?:[-–]\d+)? min)?"
MARKDOWN_COMMENT = re.compile(r"<!--.*?-->", re.S)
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


def heading_stem(title):
    return "".join(
        "-" if char == " " else char
        for char in title.strip().lower()
        if char in " -_" or unicodedata.category(char)[0] in "LMN"
    )


def heading_anchors(tokens):
    anchors = {}
    for index, token in enumerate(tokens[:-1]):
        if token.type != "heading_open":
            continue
        stem = heading_stem(inline_text(tokens[index + 1].children or []))
        slug, suffix = stem, 1
        while slug in anchors:
            slug = f"{stem}-{suffix}"
            suffix += 1
        anchors[slug] = token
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


def without_blockquotes(tokens):
    depth = 0
    for token in tokens:
        if token.type == "blockquote_open":
            depth += 1
        elif token.type == "blockquote_close":
            depth -= 1
        elif not depth:
            yield token


def normalized_text(tokens):
    return " ".join(inline_text(tokens).casefold().split())


def level_two_sections(tokens, required, path, problems, *, anchors=None):
    """Select curriculum sections and verify their entry fragments when supplied."""
    expected = {title.casefold(): title for title in required}
    stems = {heading_stem(title): title for title in required}
    sections = {}
    seen = set()
    current = None
    for index, token in enumerate(tokens):
        if token.type != "heading_open" or token.level != 0:
            continue
        if current and token.tag in {"h1", "h2"}:
            sections[current] = tokens[start:index]
            current = None
        children = tokens[index + 1].children or []
        matching_title = expected.get(normalized_text(children))
        title = matching_title or stems.get(heading_stem(inline_text(children)))
        if title is None:
            continue
        if title in seen:
            problems.append(f"Duplicate curriculum heading in {path}: {title}")
            continue
        seen.add(title)
        if not matching_title or token.tag != "h2" or any(
            child.type in {"s_open", "s_close", "image"}
            or (child.type == "html_inline" and not MARKDOWN_COMMENT.fullmatch(child.content))
            for child in children
        ):
            problems.append(f"Expected a live H2 with the curriculum title in {path}: {title}")
            continue
        if anchors is not None:
            fragment = heading_stem(title)
            if anchors.get(fragment) is not token:
                problems.append(f"Progression fragment #{fragment} does not resolve to the live H2 in {path}")
        current, start = title, index + 3
    if current:
        sections[current] = tokens[start:]
    return sections


def local_target(path, local):
    if local.startswith("/"):
        return PurePosixPath(posixpath.normpath(local.lstrip("/")))
    if local:
        return PurePosixPath(posixpath.normpath(path.parent / local))
    return path


def linked_destinations(path, tokens):
    for token in tokens:
        for child in token.children or []:
            if child.type == "link_open":
                link = urlsplit(child.attrGet("href"))
                if not (link.scheme or link.netloc or not link.path):
                    yield local_target(path, unquote(link.path)), unquote(link.fragment)


def table_rows(tokens):
    cells = []
    for index, token in enumerate(tokens):
        # table (0), tbody (1), tr (2), td (3), inline (4)
        if token.type == "tr_close" and token.level == 2:
            if cells:
                yield cells
            cells = []
        elif token.type == "inline" and token.level == 4 and tokens[index - 1].type == "td_open":
            cells.append(token)


def has_raw_html_blocks(tokens):
    # A blank line can terminate an HTML block token without closing the tag.
    # Keep the structural teaching contract in Markdown, with comments allowed.
    return any(token.type == "html_block" and MARKDOWN_COMMENT.sub("", token.content).strip()
               for token in tokens)


def status_cell_text(cell):
    children = cell.children or []
    if any(token.type not in {
        "text", "em_open", "em_close", "strong_open", "strong_close", "link_open", "link_close",
    } for token in children):
        return ""
    return normalized_text(children)


def session_label(number, status, caption):
    return bool(re.fullmatch(rf"lab {number}(?: [·—-] {status}| \({status}\))", caption))


def lab_is_optional(row, learner):
    if not row:
        return False
    caption = status_cell_text(row[0])
    if learner:
        return (len(row) > 1 and caption in {"03", "lab 03", "03 · sentinellite ai local cli and static dashboard"}
                and bool(re.fullmatch(OPTIONAL_STATUS + DURATION, status_cell_text(row[1]))))
    return session_label("03", OPTIONAL_STATUS, caption)


def lab_is_required(row, lab, previous, lab_tokens, learner):
    number = lab.name.split("-")[1]
    caption = status_cell_text(row[0])
    if not learner:
        return session_label(number, "required", caption)

    captions = {number, f"lab {number}"}
    for index, token in enumerate(lab_tokens[:-1]):
        if token.type == "heading_open" and token.level == 0 and token.tag == "h1":
            title = normalized_text(lab_tokens[index + 1].children or [])
            match = re.fullmatch(rf"lab {number} [·—-] (.+)", title)
            if match:
                captions.update(f"{label} {separator} {match[1]}"
                                for label in (number, f"lab {number}") for separator in "·—-")
            break
    prerequisite = ""
    if previous:
        earlier = previous.name.split("-")[1]
        prerequisite = rf"(?: after lab {earlier}| \(after lab {earlier}\))?"
    return (len(row) > 1 and caption in captions
            and bool(re.fullmatch("required" + prerequisite + DURATION, status_cell_text(row[1]))))


def has_completion_checklist(tokens):
    items = []
    for index, token in enumerate(tokens[:-2]):
        if token.type == "heading_open" and token.level == 0:
            break
        if (token.type == "list_item_open" and token.level == 1 and token.markup in "-+*"
                and tokens[index + 1].type == "paragraph_open"
                and tokens[index + 2].type == "inline"):
            item = tokens[index + 2]
            if TASK_MARKER.match(item.content):
                children = item.children or []
                if any(child.type in {"s_open", "s_close"} or
                       (child.type == "html_inline" and not MARKDOWN_COMMENT.fullmatch(child.content))
                       for child in children):
                    return False
                items.append(TASK_MARKER.sub("", inline_text(children), count=1).strip())
    return bool(items) and all(any(char.isalnum() for char in item) for item in items)


def check_curriculum(documents):
    problems = []
    lab_tokens = {lab: list(without_blockquotes(documents.get(lab, []))) for lab in REQUIRED_LABS}
    for lab in REQUIRED_LABS:
        section = "Evidence and Completion" if lab in LABS else "Completion Checklist"
        tokens = lab_tokens[lab]
        required = LAB_SECTIONS if lab in LABS else (section,)
        sections = level_two_sections(tokens, required, lab, problems)
        if has_raw_html_blocks(documents.get(lab, [])) or not has_completion_checklist(sections.get(section, [])):
            problems.append(f"Missing or empty required lab completion checklist: {lab}")
        if lab not in LABS:
            continue
        if not has_body_text(tokens):
            problems.append(f"Missing ARM-P02 lab body content: {lab}")
            continue
        for section in LAB_SECTIONS:
            if not has_body_text(sections.get(section, [])):
                problems.append(f"Missing ARM-P02 section content in {lab}: {section}")
        if not any(token.type == "fence" and token.info.strip() == "bash" and token.content.strip()
                   for token in sections.get("Practical Procedures", [])):
            problems.append(f"Missing ARM-P02 procedure command in {lab}")

    readme = PurePosixPath("README.md")
    readme_links = set(linked_destinations(readme, without_blockquotes(documents.get(readme, []))))
    if not set(TEACHING_SEQUENCE).issubset(target for target, _ in readme_links):
        problems.append("Missing ARM-P02 lab navigation in README.md")
    for name, section in (
        ("docs/education/learner-guide.md", "Complete the Labs in Order"),
        ("docs/education/instructor-guide.md", "Suggested Sessions"),
    ):
        page = PurePosixPath(name)
        guide = documents.get(page, [])
        sections = level_two_sections(list(without_blockquotes(guide)), (section,), page, problems,
                                      anchors=heading_anchors(guide))
        tokens = sections.get(section, [])
        learner = section == "Complete the Labs in Order"
        if learner:
            vm_setup = PurePosixPath("docs/setup/arm64-linux-vm-setup.md")
            progression = (page, heading_stem(section))
            for source, links in (
                (readme, readme_links),
                (vm_setup, linked_destinations(vm_setup, without_blockquotes(documents.get(vm_setup, [])))),
            ):
                if progression not in links:
                    problems.append(f"Missing link to learner progression in {source}")
        sequence = tuple(target for target, _ in linked_destinations(page, tokens) if target in TEACHING_SEQUENCE)
        lab_rows = [(target, row) for row in table_rows(tokens) for target, _ in linked_destinations(page, row[:1])
                    if target in TEACHING_SEQUENCE]
        if sequence != TEACHING_SEQUENCE or tuple(target for target, _ in lab_rows) != TEACHING_SEQUENCE:
            problems.append(f"Incorrect ARM-P02 lab sequence in {name}")
        rows_by_lab = dict(lab_rows)
        previous = None
        for lab in REQUIRED_LABS:
            row = rows_by_lab.get(lab)
            if row and not lab_is_required(row, lab, previous, lab_tokens[lab], learner):
                problems.append(f"Lab {lab.name.split('-')[1]} must be marked required in {name}")
            previous = lab
        if has_raw_html_blocks(guide) or not lab_is_optional(rows_by_lab.get(OPTIONAL_LAB, []), learner):
            problems.append(f"Lab 03 must be marked optional in {name}")

    for problem in problems:
        print(problem)
    if not problems:
        print(f"ARM-P02 curriculum: {len(LABS)} lab pages and 3 navigation entry points checked")
    return not problems


def check_links(documents, paths):
    anchors = {path: heading_anchors(tokens) for path, tokens in documents.items()}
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
                target = local_target(path, local)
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
