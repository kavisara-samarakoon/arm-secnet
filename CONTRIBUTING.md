# Contributing to ARM-SecNet

Thank you for considering contributing to ARM-SecNet.

ARM-SecNet is a defensive cybersecurity and networking lab toolkit for Apple Silicon and ARM64 learners.

## Contribution Scope

Good contributions include:

- improving setup documentation
- testing instructions on Apple Silicon
- improving ARM64 Linux compatibility notes
- fixing unclear lab steps
- adding screenshots or evidence from safe lab testing
- improving validation scripts
- improving learning outcomes and investigation questions
- correcting mistakes in documentation

## Safety Rules

Contributions must stay defensive and educational.

Do not contribute:

- malware
- credential theft code
- phishing content
- unauthorized exploitation steps
- persistence payloads
- destructive automation
- public target scanning instructions
- harmful offensive activity

## Documentation Style

Documentation should be:

- clear
- beginner-friendly
- practical
- tested where possible
- written in simple English
- focused on Apple Silicon / ARM64 compatibility when relevant

Start with the [lab authoring template](docs/education/templates/lab-authoring.md).
Each lab should include:

- learning outcome
- required environment
- commands
- expected observations
- investigation questions
- short findings/reporting task
- ARM64-specific note where useful

## Testing Before Commit

From the repository root, use Python 3.10 or newer for the education checks. The
example keeps the regression environment outside the working tree.

```bash
git status
bash -n scripts/validate-lab.sh
bash scripts/validate-lab.sh
python3 -m venv "${TMPDIR:-/tmp}/arm-secnet-validation-venv"
source "${TMPDIR:-/tmp}/arm-secnet-validation-venv/bin/activate"
python3 -m pip install -r scripts/validation-requirements.txt
bash scripts/test-validation.sh
git diff --check
```

The validator reports the 29 historical file-presence checks and the 13
screenshot SHA-256 checks separately. It resolves paths relative to the repository
and runs with Bash 3.2 or newer on macOS and Ubuntu. It uses `sha256sum` when
available and falls back to `shasum -a 256`. Keep the historical screenshots and
manifest intact.

GitHub Actions checks committed changes on pull requests and pushes to `main`.
Pull requests compare the merge base with the event's head commit. Pushes compare
the event's before and after commits, covering the net changes across the push.
An invalid or unavailable comparison fails the check. The local `git diff --check`
above checks unstaged changes. Use `git diff --cached --check` for staged changes.

The regression suite exercises the validator, CI comparison script, education
checks, Lab 02 review and environment readiness with disposable fixtures.
It checks the required sections and navigation for Labs 04–08, the syntax of learner procedures,
and tests rejection of invalid entry to the isolated network helper. Its case
count is separate from the 29 file checks and 13 screenshot hashes in the original validator.
It runs locally and in GitHub Actions with Git, Bash, standard shell utilities,
a supported SHA-256 utility and the pinned Markdown parser dependency.

`python3 scripts/validate-education.py` checks for body text in the seven ARM-P01
education pages and the approved roadmap. It also checks the five ARM-P02 pages
and README, learner and instructor navigation. It parses Markdown links and images in
tracked and unignored untracked `.md` files, including reference, titled and
multiline destinations. It checks exact repository paths and generated Markdown
heading fragments. Raw HTML links and custom anchors, non-Markdown fragments,
and external URLs are outside the check's scope.

Run the [environment readiness checker](docs/setup/arm64-linux-vm-setup.md#check-environment-readiness)
in an authorized guest. Use the [compatibility reference](docs/setup/compatibility.md)
for the scope of prior live lab and integration results.

### Curriculum Markdown Contract

- Give each checked section one live, top-level H2. It ends at the next
  top-level H1 or H2. The validator treats headings that differ only in case,
  whitespace or Markdown emphasis as the same title and rejects live headings
  that share the section's heading fragment. Headings inside quotes, code
  blocks or comments cannot define a checked section. Quoted content cannot
  fulfill a section's requirements.
  In each guide, the progression section must own its unsuffixed heading
  fragment. Quoted and list-contained headings can claim fragments too. Keep
  the README and VM setup links pointed at the learner progression section.
- In both guides, link each lab from the first column of a top-level Markdown
  table in the existing progression section. Use the order 01, 02, 04, 05, 06,
  07, 08, then optional 03.
- In the learner table, use the required lab number (`04` or `Lab 04`),
  optionally followed by a spaced middle dot, em dash or hyphen and the title
  from that lab's H1. Use `Required` in the status cell. You can add `after Lab 02`
  or `(after Lab 02)` for the preceding required lab and a comma followed by a
  duration such as `35–45 min`. In the instructor table, use `Lab 04 · Required`
  or `Lab 04 (Required)`, with the same separator and emphasis options as Lab 03.
- In the learner table, keep the Lab 03 caption as shown, `03`, or `Lab 03`.
  Use `Optional` or `Optional extension` in the status cell, optionally
  followed by `after the core` or `(after the core)`. A comma followed by a
  duration such as `45–60 min` or `45 min` is allowed.
- In the instructor table, combine `Lab 03` and the same optional wording
  without a duration. Use a spaced middle dot, em dash or hyphen, or put the
  status in parentheses. Examples include `Lab 03 · Optional` and
  `Lab 03 (Optional extension)`. Case, ordinary spacing and Markdown emphasis
  are flexible. Extra wording in either guide's Lab 03 status field fails
  validation. Review surrounding prose for consistency with the table.
- Use a top-level Markdown bullet task list in each required lab's existing
  completion section, before any subsection. Give every checkbox visible
  text. Quotes, code blocks, comments, nested lists and escaped markers are
  for examples. Keep the progression guides and required lab pages free of
  raw HTML blocks other than comments. Use ordinary Markdown for task text and
  leave out raw HTML and strikethrough in checklist items.
