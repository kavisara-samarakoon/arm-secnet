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
checks and Lab 02 review with disposable fixtures. It also checks Labs 04–08
for required sections and navigation, checks the syntax of learner procedures,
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

These checks cover repository files, screenshot bytes and committed whitespace.
Use an authorized ARM64 Linux guest for runtime validation of Labs 04–08.
Review the [safety rules](docs/safety.md) and follow the isolated firewall and
packet procedures in those labs.
Lab 03 runtime evidence is limited to the recorded Ubuntu 26.04 LTS aarch64 VM
and SentinelLite source commit `d1775f0ca09d714f5ed9d681af90f216c1c39e8e`.
The evidence does not validate the exact SentinelLite v1.2.0-beta wheel or
establish broad ARM64 compatibility.
