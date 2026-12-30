#!/usr/bin/env bash

set -euo pipefail

root="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
cd -- "$root"
bash_bin=$BASH
scratch=$(mktemp -d "${TMPDIR:-/tmp}/arm-secnet-validation.XXXXXX")
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 1' HUP INT TERM

passed=0
failed=0
run_case() {
  local label="$1" expected_status="$2" expected_output="$3" status=0
  shift 3
  "$@" > "$scratch/output" 2>&1 || status=$?
  if [[ "$status" -eq "$expected_status" ]] &&
    grep -Fq -- "$expected_output" "$scratch/output"; then
    printf '[PASS] %s (exit %s)\n' "$label" "$status"
    passed=$((passed + 1))
  else
    printf '[FAIL] %s (exit %s, expected %s; required output: %s)\n' \
      "$label" "$status" "$expected_status" "$expected_output"
    cat "$scratch/output"
    failed=$((failed + 1))
  fi
}

copy="$scratch/validator"
mkdir -p "$copy/scripts"
cp -R README.md LICENSE CONTRIBUTING.md docs "$copy/"
cp scripts/validate-lab.sh "$copy/scripts/"
validator="$copy/scripts/validate-lab.sh"
screenshot=docs/evidence/screenshots/01-arm64-hostnamectl.png
manifest=docs/evidence/historical-screenshot-sha256.txt

cd -- "$scratch"
run_case 'Clean copy from another working directory' 0 'documentation and evidence validation passed' "$bash_bin" "$validator"
run_case 'All 29 required files' 0 'Passed:  29' "$bash_bin" "$validator"
run_case 'All 13 historical hashes' 0 'SHA-256 verified: 13/13' "$bash_bin" "$validator"

rm -- "$copy/$screenshot"
run_case 'Missing screenshot' 1 'Cannot verify missing, empty or non-regular screenshot' "$bash_bin" "$validator"
: > "$copy/$screenshot"
run_case 'Empty screenshot' 1 'Cannot verify missing, empty or non-regular screenshot' "$bash_bin" "$validator"
printf 'changed bytes\n' >> "$copy/$screenshot"
run_case 'Modified screenshot' 1 'SHA-256 mismatch' "$bash_bin" "$validator"
cp -- "$root/$screenshot" "$copy/$screenshot"

rm -- "$copy/$manifest"
run_case 'Missing manifest' 1 'missing, empty or unreadable' "$bash_bin" "$validator"
: > "$copy/$manifest"
run_case 'Empty manifest' 1 'missing, empty or unreadable' "$bash_bin" "$validator"
printf 'invalid entry\n' > "$copy/$manifest"
run_case 'Malformed manifest' 1 'Malformed SHA-256 entry' "$bash_bin" "$validator"
sed '1d' "$root/$manifest" > "$copy/$manifest"
run_case 'Incomplete manifest' 1 'Missing SHA-256 entry' "$bash_bin" "$validator"
cp -- "$root/$manifest" "$copy/$manifest"
sed -n '1p' "$root/$manifest" >> "$copy/$manifest"
run_case 'Duplicate manifest entry' 1 'Duplicate SHA-256 entry' "$bash_bin" "$validator"
sed '1s@  docs/.*@  ../unexpected.png@' "$root/$manifest" > "$copy/$manifest"
run_case 'Unexpected manifest path' 1 'Unexpected screenshot path' "$bash_bin" "$validator"
cp -- "$root/$manifest" "$copy/$manifest"
printf '\000' >> "$copy/$manifest"
run_case 'NUL in manifest' 1 'contains invalid bytes' "$bash_bin" "$validator"
cp -- "$root/$manifest" "$copy/$manifest"

bin="$scratch/bin"
mkdir "$bin"
for utility in dirname cmp tr; do
  ln -s "$(command -v "$utility")" "$bin/$utility"
done
run_case 'Missing SHA-256 tools' 1 'requires sha256sum or shasum' env PATH="$bin" "$bash_bin" "$validator"
if command -v shasum >/dev/null 2>&1; then
  ln -s "$(command -v shasum)" "$bin/shasum"
  run_case 'shasum fallback' 0 'SHA-256 verified: 13/13' env PATH="$bin" "$bash_bin" "$validator"
fi
if command -v sha256sum >/dev/null 2>&1; then
  ln -s "$(command -v sha256sum)" "$bin/sha256sum"
  run_case 'sha256sum primary' 0 'SHA-256 verified: 13/13' env PATH="$bin" "$bash_bin" "$validator"
fi

mkdir "$scratch/git"
cd -- "$scratch/git"
git init -q --object-format=sha1 .
export GIT_AUTHOR_NAME='ARM-SecNet Test' GIT_AUTHOR_EMAIL='test@example.invalid'
export GIT_COMMITTER_NAME=$GIT_AUTHOR_NAME GIT_COMMITTER_EMAIL=$GIT_AUTHOR_EMAIL

make_commit() {
  git add -- .
  git commit-tree "$(git write-tree)" "$@" -m 'Disposable validation fixture'
}

printf 'baseline\n' > baseline.txt
initial=$(make_commit)
printf 'clean change\n' > clean.txt
clean=$(make_commit -p "$initial")
printf 'trailing space \n' > bad.txt
bad=$(make_commit -p "$clean")
printf 'last commit is clean\n' > final.txt
last=$(make_commit -p "$bad")

checker="$root/scripts/check-committed-whitespace.sh"
push_check() {
  GITHUB_EVENT_NAME=push PUSH_BEFORE_SHA="$1" PUSH_AFTER_SHA="$2" "$bash_bin" "$checker"
}
pr_check() {
  GITHUB_EVENT_NAME=pull_request PR_BASE_SHA="$1" PR_HEAD_SHA="$2" "$bash_bin" "$checker"
}

run_case 'Clean committed push' 0 'Committed whitespace validation passed' push_check "$initial" "$clean"
run_case 'Committed trailing whitespace' 1 'bad.txt:1: trailing whitespace' push_check "$clean" "$bad"
run_case 'Final commit alone is clean' 0 'Committed whitespace validation passed' push_check "$bad" "$last"
run_case 'Multi-commit push catches earlier whitespace' 1 'bad.txt:1: trailing whitespace' push_check "$initial" "$last"

# Branch from the initial tree and add whitespace only to the base side.
git read-tree "$initial"
printf 'baseline with trailing space \n' > baseline.txt
git add -- baseline.txt
base_only=$(git commit-tree "$(git write-tree)" -p "$initial" -m 'Diverged base fixture')
# The PR contributes only clean.txt. The merge-base range must exclude base-only changes.
run_case 'PR with a diverged base uses the common ancestor' 0 "from $initial to $clean" pr_check "$base_only" "$clean"
run_case 'PR with a diverged base detects PR whitespace' 1 'bad.txt:1: trailing whitespace' pr_check "$base_only" "$bad"

run_case 'Missing before SHA' 1 'base must be a full, nonzero commit SHA' push_check '' "$clean"
run_case 'Invalid PR head SHA' 1 'head must be a full, nonzero commit SHA' pr_check "$initial" '--help'
run_case 'All-zero push SHA' 1 'base must be a full, nonzero commit SHA' push_check '0000000000000000000000000000000000000000' "$clean"
run_case 'Unavailable commit SHA' 1 'could not fetch base commit' push_check '1111111111111111111111111111111111111111' "$clean"
blob=$(git rev-parse "$initial:baseline.txt")
run_case 'Existing SHA for a non-commit object' 1 'is not a commit' push_check "$blob" "$clean"

# Exercise the missing-object fetch path with a local origin.
git update-ref refs/heads/main "$last"
mkdir "$scratch/fetch"
git -C "$scratch/fetch" init -q --object-format=sha1 .
git -C "$scratch/fetch" remote add origin "$scratch/git"
cd -- "$scratch/fetch"
run_case 'Fetch missing event commits from origin' 0 'Committed whitespace validation passed' push_check "$initial" "$clean"

education_check="$root/scripts/validate-education.py"
run_case 'ARM-P01 roadmap and education pages' 0 'seven education pages have body content' python3 "$education_check"
run_case 'ARM-P02 lab structure and navigation' 0 '5 lab pages and 3 navigation entry points checked' python3 "$education_check"
run_case 'Candidate Markdown links and headings' 0 ', 0 broken' python3 "$education_check"
cat "$scratch/output"

fixture="$scratch/education"
mkdir "$fixture"
cp -R "$root/docs" "$root/scripts" "$root/.github" "$root/README.md" \
  "$root/CONTRIBUTING.md" "$root/LICENSE" "$fixture/"
git -C "$fixture" init -q --object-format=sha1 .
git -C "$fixture" add -- .
guide=docs/education/learner-guide.md
probe="$fixture/docs/education/audit-probe.md"

education_fixture() {
  python3 "$education_check" "$fixture"
}

run_case 'Clean tracked education fixture' 0 ', 0 broken' education_fixture
rm -- "$fixture/$guide"
run_case 'Missing learner guide' 1 "Missing ARM-P01 body content: $guide" education_fixture
: > "$fixture/$guide"
run_case 'Zero-byte learner guide' 1 "Missing ARM-P01 body content: $guide" education_fixture
printf ' \n\t\n' > "$fixture/$guide"
run_case 'Whitespace-only learner guide' 1 "Missing ARM-P01 body content: $guide" education_fixture
printf '# Title only\n\n<!-- draft -->\n' > "$fixture/$guide"
run_case 'Heading and comment without learner guide body' 1 "Missing ARM-P01 body content: $guide" education_fixture
cp -- "$root/$guide" "$fixture/$guide"
: > "$fixture/docs/roadmap.md"
run_case 'Zero-byte approved roadmap' 1 'Missing ARM-P01 body content: docs/roadmap.md' education_fixture
cp -- "$root/docs/roadmap.md" "$fixture/docs/roadmap.md"

lab04=docs/labs/lab-04-linux-process-service-investigation.md
rm -- "$fixture/$lab04"
run_case 'Missing required lab page' 1 "Missing ARM-P02 lab body content: $lab04" education_fixture
awk '/^## Authorized Scope$/{omit=1; print; next} /^## /{omit=0} !omit' \
  "$root/$lab04" > "$fixture/$lab04"
run_case 'Authorized scope heading without body is incomplete' 1 "Missing ARM-P02 section content in $lab04: Authorized Scope" education_fixture
sed 's/^```bash$/```text/' "$root/$lab04" > "$fixture/$lab04"
run_case 'Required lab procedure without a Bash command is incomplete' 1 "Missing ARM-P02 procedure command in $lab04" education_fixture
cp -- "$root/$lab04" "$fixture/$lab04"

sed '/^| \[04 · /d' "$root/$guide" > "$fixture/$guide"
run_case 'Learner sequence omits a required lab' 1 "Incorrect ARM-P02 lab sequence in $guide" education_fixture
awk '/^\| \[04 · /{lab04_row=$0; next} {print} /^\| \[05 · /{print lab04_row}' \
  "$root/$guide" > "$fixture/$guide"
run_case 'Learner sequence puts a prerequisite after its lab' 1 "Incorrect ARM-P02 lab sequence in $guide" education_fixture
cp -- "$root/$guide" "$fixture/$guide"
sed '/lab-08-guided-incident-investigation.md/d' "$root/README.md" > "$fixture/README.md"
run_case 'README navigation omits the capstone' 1 'Missing ARM-P02 lab navigation in README.md' education_fixture
cp -- "$root/README.md" "$fixture/README.md"

# ARM-P02 review corrections
instructor=docs/education/instructor-guide.md
run_case 'Optional Lab 03 and required completion checklists are valid' 0 'ARM-P02 curriculum:' education_fixture
sed 's/Optional after the core, 45–60/Required after Lab 08, 45–60/' \
  "$root/$guide" > "$fixture/$guide"
run_case 'Learner guide makes Lab 03 required' 1 "Lab 03 must be marked optional in $guide" education_fixture
sed 's/Lab 03 · Optional/Lab 03 · Required/' "$root/$instructor" > "$fixture/$instructor"
both_guides_rejected() {
  local result code=0
  result=$(education_fixture) || code=$?
  printf '%s\n' "$result"
  [[ "$code" == 1 && "$result" == *"Lab 03 must be marked optional in $guide"* &&
    "$result" == *"Lab 03 must be marked optional in $instructor"* ]]
}
run_case 'Both guides make Lab 03 required without changing link order' 0 'Lab 03 must be marked optional' both_guides_rejected
cp -- "$root/$guide" "$fixture/$guide"
run_case 'Instructor guide makes Lab 03 required' 1 "Lab 03 must be marked optional in $instructor" education_fixture
cp -- "$root/$instructor" "$fixture/$instructor"

sed 's/Optional after the core, 45–60 min/Optional after the core, but required for completion/' \
  "$root/$guide" > "$fixture/$guide"
run_case 'Learner optional prefix cannot hide mandatory suffix' 1 "Lab 03 must be marked optional in $guide" education_fixture
sed 's/Optional after the core, 45–60 min/**OPTIONAL extension**/' \
  "$root/$guide" > "$fixture/$guide"
run_case 'Learner accepts emphasized optional extension without time' 0 'ARM-P02 curriculum:' education_fixture
sed 's/Optional after the core, 45–60 min/Optional (after the core), 45-60 min/' \
  "$root/$guide" > "$fixture/$guide"
run_case 'Learner accepts alternate optional punctuation and duration' 0 'ARM-P02 curriculum:' education_fixture
sed '/^| \[03 · /s/Static Dashboard]/Static Dashboard · Required]/' \
  "$root/$guide" > "$fixture/$guide"
run_case 'Learner caption cannot contradict the optional status' 1 "Lab 03 must be marked optional in $guide" education_fixture
cp -- "$root/$guide" "$fixture/$guide"
sed 's/Lab 03 · Optional/Lab 03 (Optional extension)/' "$root/$instructor" > "$fixture/$instructor"
run_case 'Instructor accepts parenthetical optional extension' 0 'ARM-P02 curriculum:' education_fixture
sed 's/Lab 03 · Optional/Lab 03 · Optional, mandatory to pass/' "$root/$instructor" > "$fixture/$instructor"
run_case 'Instructor optional caption cannot hide mandatory suffix' 1 "Lab 03 must be marked optional in $instructor" education_fixture
sed '/^| \[Lab 03 · /s/^/> /' "$root/$instructor" > "$fixture/$instructor"
run_case 'A quoted optional row cannot supply a live teaching row' 1 "Lab 03 must be marked optional in $instructor" education_fixture
cp -- "$root/$instructor" "$fixture/$instructor"

lab06=docs/labs/lab-06-linux-firewall-fundamentals.md
sed '/^- \[ \]/d' "$root/$lab06" > "$fixture/$lab06"
run_case 'Required completion checklist is removed' 1 "Missing or empty required lab completion checklist: $lab06" education_fixture
sed 's/^- \[ \].*/- [ ]/' "$root/$lab06" > "$fixture/$lab06"
run_case 'Required completion checklist has empty task markers' 1 "Missing or empty required lab completion checklist: $lab06" education_fixture

replace_lab06_checklist() {
  ARM_SECNET_CHECKLIST="$1" awk '/^- \[ \]/{if (!seen++) print ENVIRON["ARM_SECNET_CHECKLIST"]; next} {print}' \
    "$root/$lab06" > "$fixture/$lab06"
}

completion_error="Missing or empty required lab completion checklist: $lab06"
replace_lab06_checklist $'> - [ ] Example task\n> - [x] Example task'
run_case 'Quoted task examples cannot complete a lab' 1 "$completion_error" education_fixture
replace_lab06_checklist $'~~~markdown\n- [ ] Example task\n~~~'
run_case 'Fenced task examples cannot complete a lab' 1 "$completion_error" education_fixture
replace_lab06_checklist $'<!--\n- [ ] Example task\n-->'
run_case 'Commented task examples cannot complete a lab' 1 "$completion_error" education_fixture
replace_lab06_checklist $'<!-- example --> <div hidden> <!-- wrapper -->\n\n- [ ] Example task\n\n</div>'
run_case 'HTML-hidden task examples cannot complete a lab' 1 "$completion_error" education_fixture
replace_lab06_checklist $'    - [ ] Example task'
run_case 'Indented code task examples cannot complete a lab' 1 "$completion_error" education_fixture
replace_lab06_checklist $'### Example\n\n- [ ] Example task'
run_case 'Task examples in a subsection cannot supply the main checklist' 1 "$completion_error" education_fixture
replace_lab06_checklist $'- \\[ ] An escaped marker\n- An ordinary item\n  - [ ] Nested task'
run_case 'Escaped or nested task examples cannot complete a lab' 1 "$completion_error" education_fixture
replace_lab06_checklist $'- [ ] <!-- example only -->'
run_case 'Comment-only task text is empty' 1 "$completion_error" education_fixture
replace_lab06_checklist $'> - [ ] Example task\n\n- [x] A live task with **emphasis** and an inline command.'
run_case 'A live task counts alongside an example' 0 'ARM-P02 curriculum:' education_fixture
replace_lab06_checklist $'- [ ]\n- [x] A live task'
run_case 'A live task does not excuse an empty task on the checklist' 1 "$completion_error" education_fixture
cp -- "$root/$lab06" "$fixture/$lab06"

lab01=docs/labs/lab-01-linux-baseline.md
sed '/^- \[ \]/d' "$root/$lab01" > "$fixture/$lab01"
run_case 'Existing required lab also needs its completion checklist' 1 "Missing or empty required lab completion checklist: $lab01" education_fixture
cp -- "$root/$lab01" "$fixture/$lab01"
# End ARM-P02 review corrections

printf '[missing](missing-audit-file.md)\n' > "$probe"
run_case 'Untracked broken inline link' 1 'missing-audit-file.md (missing repository target)' education_fixture
printf '[missing][ref]\n\n[ref]: missing-audit-file.md\n' > "$probe"
run_case 'Untracked broken reference link' 1 'missing-audit-file.md (missing repository target)' education_fixture
printf '[missing](missing-audit-file.md "A title")\n' > "$probe"
run_case 'Untracked broken titled link' 1 'missing-audit-file.md (missing repository target)' education_fixture
printf '[missing](\nmissing-audit-file.md\n)\n' > "$probe"
run_case 'Untracked broken multiline link' 1 'missing-audit-file.md (missing repository target)' education_fixture
printf '[missing](#no-such-heading)\n' > "$probe"
run_case 'Untracked broken same-page fragment' 1 '#no-such-heading (missing Markdown heading)' education_fixture
printf '[missing](learner-guide.md#no-such-heading)\n' > "$probe"
run_case 'Untracked broken cross-page fragment' 1 'learner-guide.md#no-such-heading (missing Markdown heading)' education_fixture
git -C "$fixture" add -- docs/education/audit-probe.md
printf '| Link |\n| --- |\n| [missing](missing-audit-file.md) |\n' > "$probe"
run_case 'Tracked broken link in a table' 1 'missing-audit-file.md (missing repository target)' education_fixture
printf '![missing](no-image.png)\n' > "$probe"
run_case 'Tracked broken image' 1 'no-image.png (missing repository target)' education_fixture
printf '[wrong case](Learner-Guide.md)\n' > "$probe"
run_case 'Tracked link with wrong case' 1 'Learner-Guide.md (missing repository target)' education_fixture
printf '[wrong case](learner-guide.md#Submit-Your-Work)\n' > "$probe"
run_case 'Tracked fragment with wrong case' 1 'learner-guide.md#Submit-Your-Work (missing Markdown heading)' education_fixture
cat > "$probe" <<'MARKDOWN'
# Repeat!

# Repeat!

## Café with `code`

[same page](#repeat-1), [encoded heading](#caf%C3%A9-with-code),
[valid angle](<learner-guide.md>), [cross-page][target],
[root](/docs/education/learner-guide.md#submit-your-work)

[target]: learner-guide.md#submit-your-work "Title"

```text
[example](missing-audit-file.md)
```

<!-- [comment](missing-audit-file.md) -->

`[inline example](missing-audit-file.md)`
MARKDOWN
run_case 'Valid anchors, angle and reference links; code and comments ignored' 0 ', 0 broken' education_fixture

cd -- "$root"
run_case 'Journal coverage, timestamps and sudo event structure' 0 OK python3 -B scripts/test-review-auth-logs.py
cat "$scratch/output"
review="$root/scripts/review-auth-logs.py"
start=2026-12-23T09:00:00Z
end=2026-12-23T09:30:00Z
auth="$scratch/auth.log"
journal="$scratch/journal.jsonl"
cat > "$auth" <<'LOG'
2026-12-23T08:59:59Z vm-A sshd[1]: Accepted publickey for earlier
2026-12-23T10:00:00+01:00 vm-A login[101]: pam_unix(login:session): session opened for user learner(uid=1000) by LOGIN(uid=0)
2026-12-23T09:12:00Z vm-A systemd[1]: Optional example service failed.
2026-12-23T09:14:00Z vm-A sshd-auth[103]: Invalid user sample
2026-12-23T09:14:01Z vm-A sshd-auth[103]: Failed password for invalid user sample
2026-12-23T09:15:00Z vm-A sshd-session[104]: Accepted publickey for user-A
2026-12-23T09:15:01Z vm-A sshd-session[104]: pam_unix(sshd:session): session opened for user user-A
2026-12-23T09:17:00Z vm-A login[101]: pam_unix(login:session): session closed for user learner
2026-12-23T09:18:00Z vm-A sudo[105]: user-A : TTY=tty1 ; USER=root ; COMMAND=/usr/bin/printf 'authentication failure'
2026-12-23T09:19:00Z vm-A sudo[106]: user-A : user NOT in sudoers ; TTY=tty1 ; USER=root ; COMMAND=/usr/bin/true
2026-12-23T09:20:00Z vm-A sudo[105]: pam_unix(sudo:session): session opened for user root
2026-12-23T09:21:00Z vm-A sshd[107]: Connection closed [preauth]
2026-12-23T09:22:00Z vm-A sudo[108]: user-A : policy plugin error ; TTY=tty1 ; USER=root ; COMMAND=/usr/bin/true
2026-12-23T09:23:00Z vm-A sudo[109]: user-A : user NOT authorized on host ; TTY=tty1 ; USER=root ; COMMAND=/usr/bin/true
2026-12-23T09:30:00Z vm-A sshd[2]: Accepted publickey for outside
LOG
python3 - "$auth" "$journal" <<'PY'
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

source, destination = map(Path, sys.argv[1:])
with destination.open("w") as output:
    for line in source.read_text().splitlines():
        stamp, _, record = line.split(" ", 2)
        process, message = record.split(": ", 1)
        program, pid = process.rstrip("]").split("[")
        instant = datetime.fromisoformat(stamp.replace("Z", "+00:00")).astimezone(timezone.utc)
        data = {"__REALTIME_TIMESTAMP": str(int(instant.timestamp()) * 1_000_000), "_PID": pid, "MESSAGE": message}
        data["_COMM" if program == "login" else "SYSLOG_IDENTIFIER"] = program
        print(json.dumps(data), file=output)
PY

check_event_rows() {
  local source="$1" snapshot="$2"
  python3 "$review" "$source" "$start" "$end" "$snapshot" > "$scratch/review-result" || return
  sed -n 's/^.*\[\([a-z-]*\)\] \([a-z-]*\[[0-9]*\]\): .*/\1 \2/p' \
    "$scratch/review-result" > "$scratch/actual-rows"
  diff -u "$scratch/expected-rows" "$scratch/actual-rows" || return
  cat "$scratch/review-result"
}
cat > "$scratch/expected-rows" <<'ROWS'
session-opened login[101]
attempt sshd-auth[103]
auth-failure sshd-auth[103]
auth-success sshd-session[104]
session-opened sshd-session[104]
session-closed login[101]
sudo-command sudo[105]
sudo-denied sudo[106]
sudo-session-opened sudo[105]
review sshd[107]
review sudo[108]
sudo-denied sudo[109]
ROWS
run_case 'Authentication file: offset, bounds, console, SSH and sudo classes' 0 'Window records: 13; observed extent: 2026-12-23T09:00:00Z to 2026-12-23T09:23:00Z' check_event_rows auth-log "$auth"
run_case 'Structured journal: console without SSH wording, source fallback and outcomes' 0 'Window records: 13; observed extent: 2026-12-23T09:00:00Z to 2026-12-23T09:23:00Z' check_event_rows journal "$journal"
cat "$scratch/output"

console="$scratch/audit-console.jsonl"
cat > "$console" <<'JSON'
{"__REALTIME_TIMESTAMP":"1798017000000000","SYSLOG_IDENTIFIER":"login","_PID":"101","MESSAGE":"pam_unix(login:session): session opened for user learner(uid=1000) by LOGIN(uid=0)"}
{"__REALTIME_TIMESTAMP":"1798017120000000","SYSLOG_IDENTIFIER":"systemd","MESSAGE":"Optional example service failed."}
JSON
printf 'session-opened login[101]\n' > "$scratch/expected-rows"
run_case 'Original audit console-only fixture without login history or SSH' 0 '2026-12-23T09:10:00Z [session-opened] login[101]' check_event_rows journal "$console"
cat "$scratch/output"

sed -n '3p' "$auth" > "$scratch/service-only"
run_case 'Usable window with no scoped matches' 0 'No scoped messages matched in the usable window records.' python3 "$review" auth-log "$start" "$end" "$scratch/service-only"
sed -n '1p' "$auth" > "$scratch/older-only"
run_case 'Retained file evidence outside the requested window' 0 'No usable timestamped records in the requested window; activity is unknown.' python3 "$review" auth-log "$start" "$end" "$scratch/older-only"
: > "$scratch/empty-journal"
run_case 'Empty journal read is an unknown activity window' 0 'activity is unknown' python3 "$review" journal "$start" "$end" "$scratch/empty-journal"
printf 'Dec 23 09:10:00 vm-A login[101]: pam_unix(login:session): session opened for user learner\n' > "$scratch/legacy-log"
run_case 'Yearless auth.log is reported as unusable' 0 'Unusable input records: 1' python3 "$review" auth-log "$start" "$end" "$scratch/legacy-log"
cat > "$scratch/fractional" <<'LOG'
2026-12-23T10:00:00.1+01:00 vm login[1]: first
2026-12-23T08:29:59.99999-01:00 vm login[2]: last
2026-12-23T09:30:00.0Z vm login[3]: end
2026-12-23T10:00:00+00:60 vm login[4]: bad offset
2026-12-23T09:00:00.1234567Z vm login[5]: unsupported precision
2026-12-23T09:00:01 vm login[6]: missing zone
LOG
run_case 'Fractional seconds with offsets and exclusive end on Python 3.10+' 0 \
  'Window records: 2; observed extent: 2026-12-23T09:00:00.100000Z to 2026-12-23T09:29:59.999990Z' \
  python3 "$review" auth-log "$start" "$end" "$scratch/fractional"
run_case 'Invalid offset, unsupported precision and missing zone are gaps' 0 'Unusable input records: 3' \
  python3 "$review" auth-log "$start" "$end" "$scratch/fractional"
printf '%s\n' '{"__REALTIME_TIMESTAMP":1798017000000000.5,"_COMM":"login","MESSAGE":"sample"}' > "$scratch/bad-stamp"
run_case 'Invalid journal receipt time cannot become usable evidence' 0 'activity is unknown' \
  python3 "$review" journal "$start" "$end" "$scratch/bad-stamp"
printf '%s\n' '{"__REALTIME_TIMESTAMP":"1798017000000000","_COMM":"login","MESSAGE":[1,2]}' '{' > "$scratch/partial-journal"
run_case 'Malformed journal line and non-text message are reported' 0 'Unusable input records: 1; scoped records without text: 1' python3 "$review" journal "$start" "$end" "$scratch/partial-journal"
run_case 'Non-text scoped messages are unknown outcomes' 0 'their outcomes are unknown' \
  python3 "$review" journal "$start" "$end" "$scratch/partial-journal"
run_case 'Missing snapshot is unavailable' 1 'Snapshot unavailable:' python3 "$review" journal "$start" "$end" "$scratch/missing.jsonl"
run_case 'Ill-formed requested time is rejected' 2 'use a UTC timestamp' python3 "$review" journal '2026-12-23 09:00' "$end" "$console"
run_case 'Non-increasing review window is rejected' 2 'start must be earlier than end' python3 "$review" journal "$end" "$start" "$console"
run_case 'Missing bound fails validation' 2 'required' python3 "$review" window "$start"
run_case 'Hour 24 is invalid for review bounds' 2 'use a UTC timestamp' python3 "$review" window '2026-12-22T24:00:00Z' "$end"
for opt in -h --help; do
  run_case "Standalone $opt shows help" 0 'usage:' python3 "$review" "$opt"
  for source in journal auth-log; do
    run_case "$source rejects $opt as a bound" 2 'use a UTC timestamp' python3 "$review" "$source" "$start" "$opt" "$auth"
  done
done

# Exercise the actual lab fences. The fake reader can emit partial output before
# failing so the test can verify that the classifier never reviews it.
lab="$root/docs/labs/lab-02-auth-log-analysis.md"
for title in '## Step 1: Fix the Review Window and Check Log Coverage' \
  '### Read the system journal' '### Read the active authentication log when present'; do
  case "$title" in
    '## Step 1:'*) snippet=window ;;
    *journal) snippet=journal ;;
    *) snippet=auth-log ;;
  esac
  awk -v heading="$title" -v opening='```bash' -v closing='```' '
    $0 == heading { found = 1; next }
    found && $0 == opening { code = 1; next }
    code && $0 == closing { exit }
    code { print }
  ' "$lab" > "$scratch/$snippet.sh"
  [[ -s "$scratch/$snippet.sh" ]]
done

mkdir "$scratch/mock"
cat > "$scratch/mock/sudo" <<'SHIM'
#!/usr/bin/env bash
if [[ -n "${reader_trace:-}" ]]; then
  printf '%s\n' "$1" >> "$reader_trace"
fi
case "$1" in
  journalctl)
    [[ "$#" == 7 && "$2" == --system && "$3" == --no-pager &&
      "$4" == '--since=2026-12-23 09:00:00 UTC' && "$5" == '--until=2026-12-23 09:30:00 UTC' &&
      "$6" == --output=json && "$7" == --output-fields=SYSLOG_IDENTIFIER,_COMM,_PID,SYSLOG_PID,MESSAGE ]] || exit 64
    cat "$console" ;;
  cat)
    [[ "$2 $3" == "-- /var/log/auth.log" ]] || exit 64
    cat "$auth" ;;
  *) exit 64 ;;
esac
if [[ "$read_status" != 0 ]]; then
  printf 'Fixture reader: Permission denied\n' >&2
fi
exit "$read_status"
SHIM
cat > "$scratch/mock/date" <<'SHIM'
#!/usr/bin/env bash
[[ "$#" == 2 && "$1" == -u && "$2" == '+%Y-%m-%dT%H:%M:%SZ' ]] || exit 64
printf '%s\n' "$collection_clock"
SHIM
chmod +x "$scratch/mock/sudo" "$scratch/mock/date"
for utility in bash cat mktemp python3 ln mkdir mkfifo chmod; do
  ln -s "$(command -v "$utility")" "$scratch/mock/$utility"
done
sed -n '/^if window_ready; then$/,/^fi$/p' "$lab" > "$scratch/inventory.sh"
[[ -s "$scratch/inventory.sh" ]]

replay_window() {
  local kind="$1" requested_start="$2" requested_end="$3" clock="$4" read_sources="$5"
  local learner_home
  learner_home=$(mktemp -d "$scratch/learner.XXXXXX") || return
  mkdir "$learner_home/prior-capture" || return
  printf '%s\n' "$kind" "$requested_start" "$requested_end" |
    env PATH="$scratch/mock" TZ=Pacific/Honolulu HOME="$learner_home" collection_clock="$clock" \
      capture="$learner_home/prior-capture" reader_trace="$learner_home/readers" read_status=0 \
      auth="$auth" console="$journal" "$bash_bin" -c '
        if [[ "$6" == unrelated ]]; then python3() { echo usage; }; fi
        source "$1"
        if [[ "$6" == changed ]]; then end=--help; fi
        if [[ "$6" != normal ]]; then source "$5"; fi
        if [[ "$4" == read ]]; then
          source "$2"
          source "$3"
        fi
        if [[ -d "$capture" ]]; then
          printf "Capture ready.\n"
        fi
      ' lab02 "$scratch/window.sh" "$scratch/journal.sh" "$scratch/auth-log.sh" "$read_sources" \
        "$scratch/inventory.sh" "${6:-normal}" || return
  if [[ "${6:-normal}" != normal ]]; then
    local created=("$learner_home"/.arm-secnet-lab02.*)
    [[ ! -e "${created[0]}" || "$6" == changed ]] || return 1
    [[ ! -e "${created[0]}/journal.jsonl" && ! -e "${created[0]}/auth.log" ]] || return 1
  fi
  if [[ -f "$learner_home/readers" ]]; then
    printf 'Readers invoked: %s\n' "$(paste -sd ',' "$learner_home/readers")"
  fi
}

check_assigned_replay() {
  local clock result
  for clock in 2026-12-23T09:35:00Z 2026-12-23T10:10:00Z; do
    result=$(replay_window assigned "$start" "$end" "$clock" read) || return
    printf '%s\n' "$result"
    [[ "$result" == *"Window: assigned"* && "$result" == *"End: $end (excluded)"* &&
      "$result" == *"Collection started: $clock"* && "$result" == *'Readers invoked: journalctl,cat'* ]] || return 1
    [[ "$(printf '%s\n' "$result" | grep -Fc "Requested UTC interval: $start inclusive to $end exclusive")" == 2 &&
      "$(printf '%s\n' "$result" | grep -Fc '[session-opened] login[101]')" == 2 &&
      "$result" != *'outside'* ]] || return 1
  done
}

check_rejected_window() {
  local result
  result=$(replay_window "$1" "$2" "$3" 2026-12-23T09:35:00Z read "${4:-invalid}" 2>&1) || return
  printf '%s\n' "$result"
  [[ "$result" == *'Journal read skipped.'* && "$result" == *'Active auth.log read skipped.'* &&
    "$result" == *'Coverage inventory skipped.'* && "$result" != *'Readers invoked:'* ]]
}

run_case 'Assigned window survives two clocks and both documented readers' 0 'Collection started: 2026-12-23T10:10:00Z' check_assigned_replay
run_case 'Self-selected window accepts a recorded explicit end' 0 "End: $end (excluded)" replay_window self-selected "$start" "$end" 2026-12-23T09:35:00Z skip
run_case 'Only a self-selected blank end uses the UTC collection clock' 0 'End: 2026-12-23T09:35:00Z (excluded)' replay_window self-selected "$start" '' 2026-12-23T09:35:00Z skip
run_case 'Assigned blank end stops both readers' 0 'use a UTC timestamp' check_rejected_window assigned "$start" ''
run_case 'Blank start stops both readers' 0 'use a UTC timestamp' check_rejected_window assigned '' "$end"
for opt in --help -h -- --other; do
  run_case "Window validation rejects $opt" 2 'use a UTC timestamp' python3 "$review" window "$opt" "$end"
  run_case "Start $opt stops both readers" 0 'use a UTC timestamp' check_rejected_window assigned "$opt" "$end"
  run_case "End $opt stops both readers" 0 'use a UTC timestamp' check_rejected_window assigned "$start" "$opt"
done
run_case 'Unrelated successful output cannot authorize reads' 0 'read skipped' check_rejected_window assigned "$start" "$end" unrelated
run_case 'Changed bounds invalidate collection' 0 'read skipped' check_rejected_window assigned "$start" "$end" changed
run_case 'Impossible calendar date stops both readers' 0 'use a UTC timestamp' check_rejected_window assigned 2026-02-30T09:00:00Z "$end"
run_case 'Offset spelling stops both readers until converted to canonical UTC' 0 'use a UTC timestamp' check_rejected_window assigned "$start" '2026-12-23T10:30:00+01:00'
run_case 'Equal bounds stop both readers' 0 'start must be earlier than end' check_rejected_window assigned "$start" "$start"
run_case 'Reversed bounds stop both readers' 0 'start must be earlier than end' check_rejected_window self-selected "$end" "$start"
run_case 'Unknown window type stops both readers' 0 'Choose assigned or self-selected.' check_rejected_window other "$start" "$end"

mock_collection() {
  local source="$1" status="$2" kind="${3:-new}" result home file_name=auth.log
  [[ "$source" != journal ]] || file_name=journal.jsonl
  local launcher=(env)
  if command -v timeout >/dev/null; then launcher=(timeout 10 env); fi
  home=$(mktemp -d "$scratch/home.XXXXXX") || return
  result=$(printf '%s\n' assigned "$start" "$end" |
    "${launcher[@]}" PATH="$scratch/mock" HOME="$home" collection_clock="$end" reader_trace="$home/readers" \
      auth="$auth" console="$console" read_status="$status" "$bash_bin" -c '
        umask 022
        source "$1"
        [[ -d "$capture" ]] || exit 1
        path="$capture/$3"
        case "$4" in
          regular) echo original > "$path" ;;
          directory) mkdir "$path" ;;
          fifo) mkfifo "$path" ;;
          device-link) ln -s /dev/null "$path" ;;
          dangling) ln -s missing "$path" ;;
          symlink) echo original > "$capture/original" && ln -s original "$path" ;;
          public) chmod 755 "$capture" ;;
        esac || exit 1
        if [[ "$4" == race ]]; then
          source "$2" &
          first=$!
          source "$2"
          wait "$first"
        else
          source "$2"
        fi
      ' lab02 "$scratch/window.sh" "$scratch/$source.sh" "$file_name" "$kind" 2>&1) || return
  printf '%s\n' "$result"
  local folders=("$home"/.arm-secnet-lab02.*)
  local folder="${folders[0]}"
  [[ "${#folders[@]}" == 1 && -d "$folder" ]] || return 1
  if [[ "$kind" != new && "$kind" != race ]]; then
    [[ ! -e "$home/readers" && ! -e "$folder/missing" && "$result" != *'Window records:'* ]] || return 1
    if [[ "$kind" == regular || "$kind" == symlink ]]; then
      [[ "$(cat "$folder/$file_name")" == original ]] || return 1
    fi
    return 0
  fi
  [[ "$(wc -l < "$home/readers")" -eq 1 ]] || return 1
  if [[ "$status" -ne 0 ]]; then
    [[ "$result" != *'Window records:'* && "$result" != *'classifier exit:'* ]]
    return
  fi
  if [[ "$kind" == race ]]; then
    [[ "$result" == *'evidence unavailable'* && "$result" == *'classifier exit: 0'* ]] || return 1
  fi
  python3 - "$folder" <<'PY'
from pathlib import Path
import stat
import sys

folder = Path(sys.argv[1])
snapshot, = folder.iterdir()
if folder.stat().st_mode != stat.S_IFDIR | 0o700 or snapshot.lstat().st_mode != stat.S_IFREG | 0o600:
    sys.exit("Expected a private directory and regular snapshot")
PY
}

for source in journal auth-log; do
  for kind in regular directory fifo device-link dangling symlink public; do
    run_case "$source refuses $kind destination before invoking reader" 0 'evidence unavailable' mock_collection "$source" 0 "$kind"
  done
  run_case "$source concurrent collection creates one private snapshot" 0 'classifier exit: 0' mock_collection "$source" 0 race
done
run_case 'Lab command collects and classifies the console journal fixture' 0 '[session-opened] login[101]' mock_collection journal 0
run_case 'Lab command collects and classifies the active file fixture' 0 '[sudo-denied] sudo[106]' mock_collection auth-log 0
run_case 'Failed journal read cannot become a no-match result' 0 'Journal evidence unavailable (read exit 13)' mock_collection journal 13
run_case 'Failed active-file read cannot become a no-match result' 0 'Active auth.log evidence unavailable (read exit 13)' mock_collection auth-log 13

check_curriculum_syntax() {
  python3 - "$root" "$bash_bin" <<'PY'
from pathlib import Path
import re
import subprocess
import sys

from markdown_it import MarkdownIt

root, bash = Path(sys.argv[1]), sys.argv[2]
parser = MarkdownIt("commonmark")
bash_blocks = python_blocks = 0
for path in sorted((root / "docs").glob("*/*.md")):
    if path.parent.name not in {"labs", "education", "setup"}:
        continue
    for token in parser.parse(path.read_text(encoding="utf-8")):
        if token.type != "fence" or token.info != "bash":
            continue
        location = f"{path.name}:{token.map[0] + 2}"
        result = subprocess.run([bash, "-n"], input=token.content, text=True)
        if result.returncode:
            sys.exit(f"Invalid Bash at {location}")
        bash_blocks += 1
        for block in re.findall(r"<<'PY'\n(.*?)\nPY(?:\n|$)", token.content, re.S):
            compile(block, location, "exec")
            python_blocks += 1
if not (bash_blocks and python_blocks):
    sys.exit("Missing Bash or embedded Python procedure examples")
print(f"Procedure syntax: {bash_blocks} Bash blocks and {python_blocks} embedded Python blocks")
PY
}

network_lab="$root/scripts/isolated-network-lab.sh"
run_case 'Setup, education and all lab procedure syntax' 0 'Procedure syntax:' check_curriculum_syntax
cat "$scratch/output"
run_case 'Isolated network helper rejects an unknown mode' 1 'usage: sudo bash -p' "$bash_bin" -p "$network_lab" other
run_case 'Isolated network helper rejects direct entry outside its PID namespace' 1 'the private PID and network namespace checks failed' \
  "$bash_bin" -p "$network_lab" --inside firewall "$scratch"

# Exercise only discovery and output checks. No privilege, network access or capture.
sed -n -e '/^set -euo pipefail$/p' -e '/^fail() {/,/^}/p' -e '/^owns_listener() {/,/^}/p' -e '/^show_headers() {/,/^}/p' \
  -e '/^decode_headers() {/,/^}/p' -e '/^executable_dependency() {/,/^}/p' \
  "$network_lab" > "$scratch/observations.sh"
dependency_check() (
  source "$scratch/observations.sh"
  PATH="$scratch/dependencies"
  if executable_dependency "$1"; then echo suitable; else echo rejected; return 1; fi
)
mkdir "$scratch/dependencies"
mkfifo "$scratch/dependencies/pipe"
chmod 700 "$scratch/dependencies/pipe"
ln -s pipe "$scratch/dependencies/pipe-link"
printf '#!/bin/sh\nexit 1\n' > "$scratch/dependencies/regular"
chmod 700 "$scratch/dependencies/regular"
ln -s regular "$scratch/dependencies/tool"
run_case 'Helper discovers a regular executable without running it' 0 suitable dependency_check regular
run_case 'Helper accepts a symlink to a regular executable' 0 suitable dependency_check tool
run_case 'Helper refuses an executable FIFO' 1 rejected dependency_check pipe
run_case 'Helper refuses a symlink to a FIFO' 1 rejected dependency_check pipe-link
listener_check() (
  source "$scratch/observations.sh"
  if owns_listener "$1" 123; then echo owned; else echo rejected; return 1; fi
)
row='LISTEN 0 5 127.0.0.1:18080 0.0.0.0:* users:(("python3",pid=123,fd=3))'
run_case 'Isolated listener address and owner agree' 0 owned listener_check "$row"
run_case 'Padded listener with versioned Python name' 0 owned listener_check \
  $' LISTEN  0\t128  127.0.0.1:18080   0.0.0.0:*  users:(("python3.10",pid=123,fd=12))  '
run_case 'Loopback in peer field only' 1 rejected listener_check \
  'LISTEN 0 5 0.0.0.0:18080 127.0.0.1:18080 users:(("python3",pid=123,fd=3))'
run_case 'Process name cannot supply owner PID' 1 rejected listener_check \
  'LISTEN 0 5 127.0.0.1:18080 0.0.0.0:* users:(("pid=123,",pid=321,fd=3))'
run_case 'Multiple process owners' 1 rejected listener_check \
  'LISTEN 0 5 127.0.0.1:18080 0.0.0.0:* users:(("python3",pid=123,fd=3),("other",pid=4,fd=5))'
run_case 'Missing ownership tuple' 1 rejected listener_check "${row%%users:*}"
run_case 'Malformed ownership tuple' 1 rejected listener_check "${row/fd=3/fd=}"
run_case 'Unexpected ownership suffix' 1 rejected listener_check "$row pid=123,"
run_case 'Wrong socket state' 1 rejected listener_check "${row/LISTEN/ESTAB}"
run_case 'Different PID with a common prefix' 1 rejected listener_check "${row/123/1234}"
run_case 'Non-loopback suffix cannot match loopback' 1 rejected listener_check "${row/127/1127}"
run_case 'Separate listener rows cannot establish ownership' 1 rejected listener_check \
  "${row/123/321}"$'\n'"${row/127.0.0.1/0.0.0.0}"
header_check() (
  local status="$1" rows="$2"
  tcpdump() {
    [[ "$*" == '-nn -tttt -r -' ]] || return 64
    printf '%s' "$rows"
    return "$status"
  }
  set +o pipefail
  source "$scratch/observations.sh"
  PATH="$scratch/empty-path"
  decode_headers
)
rows=$'first\nsecond\nthird\nfourth\n'
run_case 'Four decoded rows still require learner interpretation' 0 fourth header_check 0 "$rows"
run_case 'Short decode cannot report successful capture' 1 'expected four decoded packet rows, got 3' \
  header_check 0 $'first\nsecond\nthird\n'
run_case 'Four blank rows' 1 'blank decoded' header_check 0 $'\n\n\n\n'
run_case 'Whitespace row in otherwise complete output' 1 'blank decoded' header_check 0 $'1\n \t\n3\n4\n'
run_case 'Partial final row' 1 'unterminated' header_check 0 $'1\n2\n3\n4'
run_case 'Trailing partial data after four rows' 1 'unterminated' header_check 0 "${rows}partial"
run_case 'Extra full row' 1 'got 5' header_check 0 "$rows"$'fifth\n'
run_case 'Decoder failure after four rows propagates' 17 fourth header_check 17 "$rows"

# Run the documented privilege and policy checks against shell functions
# with an empty command path. No real sudo or lab helper can be invoked.
for mode in firewall capture; do
  case "$mode" in
    firewall) page="$root/$lab06" ;;
    capture) page="$root/docs/labs/lab-07-defensive-packet-analysis.md" ;;
  esac
  sed -n '/^if sudo -v; then$/,/^fi$/p' "$page" > "$scratch/$mode.sh"
done
sed -n '/^($/,/^)$/p' "$root/docs/setup/qualification.md" > "$scratch/policy.sh"
mkdir "$scratch/empty-path"
probe_privilege() (
  local mode="$1" authorization="$2" helper="$3" calls=
  sudo() {
    if [[ "$*" == -v ]]; then
      calls=v
      return "$authorization"
    fi
    calls="$calls $*"
    return "$helper"
  }
  PATH="$scratch/empty-path"
  source "$scratch/$mode.sh"
  if [[ "$authorization" == 0 ]]; then
    [[ "$calls" == "v bash -p scripts/isolated-network-lab.sh $mode" ]]
  else
    [[ "$calls" == v ]]
  fi
)
for mode in firewall capture; do
  run_case "$mode skips helper on denied authorization" 0 'exit 13). Helper skipped.' probe_privilege "$mode" 13 0
  run_case "$mode preserves failure status" 0 'Helper exit: 1' probe_privilege "$mode" 0 1
done
probe_policy() (
  local read_status="$1" output status=0
  sudo() {
    [[ "$*" == 'nft -n -s list ruleset' ]] || return 64
    printf 'private fixture\n'
    return "$read_status"
  }
  sha256sum() { read -r line && printf 'fixture-digest  -\n'; }
  PATH="$scratch/empty-path"
  output=$(source "$scratch/policy.sh" 2>&1) || status=$?
  printf '%s\n' "$output"
  [[ "$output" != *'private fixture'* ]] || return 1
  if [[ "$read_status" == 0 ]]; then
    [[ "$status" == 0 && "$output" == *fixture-digest* ]]
  else
    [[ "$status" == 1 && "$output" != *fixture-digest* ]]
  fi
)
run_case 'Guest policy comparison with a complete read' 0 'comparison: fixture-digest' probe_policy 0
run_case 'Failed policy read cannot produce comparison evidence' 0 'unverified (exit 13)' probe_policy 13

run_case 'Readiness checker fixture suite' 0 'OK' python3 -B "$root/scripts/test-check-readiness.py"
cat "$scratch/output"
run_case 'Curriculum section and status fixture suite' 0 'OK' python3 -B "$root/scripts/test-education-curriculum.py"
cat "$scratch/output"

printf 'Regression cases: %s passed, %s failed\n' "$passed" "$failed"
[[ "$failed" -eq 0 ]]
