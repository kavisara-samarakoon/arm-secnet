#!/usr/bin/env bash
# Run only from a trusted checkout in an authorized Linux lab VM.
set -euo pipefail
export LC_ALL=C TZ=UTC PATH=/usr/sbin:/usr/bin:/sbin:/bin
umask 077

fail() {
  printf 'Lab stopped: %s\n' "$*" >&2
  exit 1
}

request() {
  curl -q --noproxy '*' --connect-timeout 2 --max-time 4 --fail \
    --silent --show-error --write-out 'HTTP %{http_code}' "http://127.0.0.1:$1/"
}

expect_success() {
  local response
  response=$(request 18080) || fail 'the lab HTTP request failed'
  [[ "$response" == $'ARM-SecNet synthetic response\nHTTP 200' ]] ||
    fail 'the lab HTTP response did not match the synthetic fixture'
  printf 'Port 18080: %s\n' "$response"
}

expect_connect_failure() {
  local port="$1" status=0 response
  response=$(request "$port") || status=$?
  [[ "$status" == 7 && "$response" == 'HTTP 000' ]] ||
    fail "port $port did not produce the expected connection failure (curl exit $status)"
  printf 'Port %s: connection failed (curl exit 7)\n' "$port"
}

firewall_exercise() {
  local rules listing
  rules=$(cat <<'NFT'
table ip arm_secnet_lab06 {
    chain input {
        type filter hook input priority 0; policy accept;
        iifname "lo" ip daddr 127.0.0.1 tcp dport 18080 counter reject with tcp reset
    }
}
NFT
  )
  printf '\nBefore the rule\n'
  expect_success
  printf '%s\n' "$rules" | nft --check --file -
  printf '%s\n' "$rules" | nft --file -
  printf '\nWith the rule\n'
  expect_connect_failure 18080
  listing=$(nft -n list table ip arm_secnet_lab06)
  printf '%s\n' "$listing"
  [[ "$listing" =~ counter\ packets\ [1-9][0-9]* ]] ||
    fail 'the reject rule did not count a matching packet'

  nft delete table ip arm_secnet_lab06
  listing=$(nft list tables)
  [[ -z "$listing" ]] || fail 'the isolated ruleset is not empty after cleanup'
  printf '\nAfter removing the table\n'
  expect_success
  printf 'Isolated ruleset empty.\n'
}

capture_exercise() {
  local scratch="$1" capture_pid filter attempt
  filter='ip and tcp and src host 127.0.0.1 and dst host 127.0.0.1 and (port 18080 or port 18081) and (tcp[13] & 0x06 != 0)'
  tcpdump -i lo -p -nn --immediate-mode -s 96 -c 4 -w - "$filter" \
    > "$scratch/traffic.pcap" 2> "$scratch/tcpdump.log" &
  capture_pid=$!
  # Wait for libpcap to activate the filter before sending either request.
  for ((attempt = 0; attempt < 50; attempt++)); do
    grep -q 'listening on lo,' "$scratch/tcpdump.log" && break
    kill -0 "$capture_pid" 2>/dev/null || break
    sleep 0.1
  done
  grep -q 'listening on lo,' "$scratch/tcpdump.log" ||
    { cat "$scratch/tcpdump.log" >&2; fail 'loopback capture did not become ready'; }

  expect_success
  expect_connect_failure 18081
  wait "$capture_pid" ||
    { cat "$scratch/tcpdump.log" >&2; fail 'packet capture failed'; }
  cat "$scratch/tcpdump.log"
  printf '\nCaptured IPv4/TCP headers (UTC)\n'
  tcpdump -nn -tttt -r - < "$scratch/traffic.pcap"
}

run_isolated() {
  local mode="$1" scratch="$2" original_ns current_ns links addresses listeners server_pid attempt
  [[ "$(uname -s)" == Linux && "$EUID" == 0 && "$$" == 1 ]] ||
    fail 'the private PID and network namespace checks failed'
  original_ns=$(readlink /proc/self/fd/9) ||
    fail 'the launcher did not pass the original network namespace descriptor'
  exec 9<&-
  current_ns=$(readlink /proc/self/ns/net)
  [[ "$original_ns" =~ ^net:\[[0-9]+\]$ &&
    "$current_ns" =~ ^net:\[[0-9]+\]$ && "$current_ns" != "$original_ns" ]] ||
    fail 'the private PID and network namespace checks failed'
  links=$(ip -o link show up)
  addresses=$(ip -o address show)
  [[ -z "$links" && -z "$addresses" ]] ||
    fail 'the new namespace already has an active link or an assigned address'

  printf 'Guest network namespace: %s\nExercise network namespace: %s\n' "$original_ns" "$current_ns"
  ip link set dev lo up
  links=$(ip -o link show up)
  [[ "$links" =~ ^[0-9]+:\ lo:\  && "$links" != *$'\n'* ]] ||
    fail 'loopback must be the only active link in the exercise namespace'
  printf 'Only active link: lo\n'
  ip -br address show
  links=$(ip -4 route show default)
  [[ -z "$links" ]] || fail 'the exercise namespace has an IPv4 default route'
  links=$(ip -6 route show default)
  [[ -z "$links" ]] || fail 'the exercise namespace has an IPv6 default route'
  printf 'No IPv4 or IPv6 default route in the exercise namespace.\n'

  mkdir -- "$scratch/site"
  printf 'ARM-SecNet synthetic response\n' > "$scratch/site/index.html"
  python3 -I -u -m http.server 18080 --bind 127.0.0.1 --directory "$scratch/site" \
    > "$scratch/http.log" 2>&1 &
  server_pid=$!
  for ((attempt = 0; attempt < 50; attempt++)); do
    listeners=$(ss -H -ltnp 'sport = :18080')
    [[ "$listeners" == *"127.0.0.1:18080"* && "$listeners" == *"pid=$server_pid,"* ]] && break
    kill -0 "$server_pid" 2>/dev/null || break
    sleep 0.1
  done
  [[ "$listeners" == *"127.0.0.1:18080"* && "$listeners" == *"pid=$server_pid,"* ]] ||
    { cat "$scratch/http.log" >&2; fail 'the expected loopback listener did not become ready'; }
  printf 'Lab listener: %s\n' "$listeners"

  case "$mode" in
    firewall) firewall_exercise ;;
    capture)
      listeners=$(ss -H -ltn 'sport = :18081')
      [[ -z "$listeners" ]] || fail 'the closed-port control already has a listener'
      printf 'Port 18081: no listener before the control request.\n'
      capture_exercise "$scratch"
      ;;
    *) fail 'unknown exercise' ;;
  esac
  # This shell is PID 1 in a disposable PID namespace. Exiting also stops
  # the HTTP child and any capture process on both successful and failed runs.
}

if [[ "${1:-}" == --inside && "$#" == 3 ]]; then
  run_isolated "$2" "$3"
  exit
fi

[[ "$#" == 1 && ( "$1" == firewall || "$1" == capture ) ]] ||
  fail 'usage: sudo bash -p scripts/isolated-network-lab.sh {firewall|capture}'
[[ "$(uname -s)" == Linux && "$EUID" == 0 ]] ||
  fail 'run with approved sudo from inside the authorized Linux lab VM'
mode="$1"
tool=nft
[[ "$mode" == capture ]] && tool=tcpdump
for dependency in unshare timeout ip ss python3 curl "$tool"; do
  command -v "$dependency" >/dev/null || fail "missing dependency: $dependency"
done

script=$(readlink -f -- "${BASH_SOURCE[0]}")
scratch=$(mktemp -d /tmp/arm-secnet-network.XXXXXXXX)
trap 'rm -rf -- "$scratch"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP
printf 'Private temporary directory: %s\n' "$scratch"
date -u '+Started at %Y-%m-%dT%H:%M:%SZ'

status=0
# Pass a kernel reference to the original network namespace.
timeout --kill-after=3s 30s unshare --net --pid --mount-proc --fork --kill-child \
  -- bash -p "$script" --inside "$mode" "$scratch" 9< /proc/self/ns/net || status=$?
rm -rf -- "$scratch"
trap - EXIT
((status == 0)) ||
  fail "isolated $mode run failed (exit $status). Check the error above and VM capabilities."
date -u '+Finished at %Y-%m-%dT%H:%M:%SZ'
printf 'Exercise exited and its temporary files were removed.\n'
