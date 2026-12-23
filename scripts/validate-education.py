"""Check required teaching pages and local Markdown destinations."""

import os
from pathlib import Path, PurePosixPath
import posixpath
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
    links_ok = check_links(documents, paths)
    return 0 if not invalid and links_ok else 1


if __name__ == "__main__":
    sys.exit(main())
