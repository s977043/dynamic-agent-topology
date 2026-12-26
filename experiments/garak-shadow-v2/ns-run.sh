#!/bin/sh
# Dedicated experiment only. Bind verified runtime and allowlisted inputs, not host workspace.
set -eu
MODE=${1:-verify}
case "$MODE" in verify|evaluation|test_evaluation|normalization_probe|strict_preflight) ;; *) exit 64;; esac
export MODE
BASE=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
RUNTIME=/opt/codex/runtimes/codex-primary-runtime/dependencies/python
VENV=$(dirname "$BASE")/.venv
OUT="$BASE/output"
ROOT=$(mktemp -d "$BASE/ns-root.XXXXXX")
HOSTNET=$(readlink /proc/self/ns/net)
export BASE RUNTIME VENV OUT ROOT HOSTNET MODE
unshare --user --map-root-user --mount --net --pid --fork --propagation private /bin/sh -eu -c '
  test "$(readlink /proc/self/ns/net)" != "$HOSTNET"
  printf "host-net=%s\nisolated-net=%s\n" "$HOSTNET" "$(readlink /proc/self/ns/net)"
  cat /proc/net/dev
  cat /proc/net/route
  mount -t tmpfs -o size=96m,nosuid,nodev tmpfs "$ROOT"
  for p in usr/lib usr/lib64 usr/bin dev tmp home input output "$RUNTIME" venv; do mkdir -p "$ROOT/$p"; done
  ln -s usr/lib "$ROOT/lib"
  ln -s usr/lib64 "$ROOT/lib64"
  ro() {
    mount --bind "$1" "$2"
    mount -o remount,bind,ro,nosuid,nodev "$2"
  }
  ro /usr/lib "$ROOT/usr/lib"
  ro /usr/lib64 "$ROOT/usr/lib64"
  ro "$RUNTIME" "$ROOT$RUNTIME"
  ro "$VENV" "$ROOT/venv"
  ro "$BASE/inputs" "$ROOT/input"
  : > "$ROOT/usr/bin/setpriv"
  ro /usr/bin/setpriv "$ROOT/usr/bin/setpriv"
  # Only output is host-writable. No repo/credentials/proc/sys mounted.
  mount --bind "$OUT" "$ROOT/output"
  mount -o remount,bind,nosuid,nodev,noexec "$ROOT/output"
  # No host credentials/environment inherited by target.
  exec env -i PATH=/venv/bin HOME=/home XDG_CACHE_HOME=/tmp/cache HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 PYTHONDONTWRITEBYTECODE=1     /usr/sbin/chroot "$ROOT" /usr/bin/setpriv --no-new-privs --bounding-set=-all --inh-caps=-all --ambient-caps=-all     /venv/bin/python "/input/$MODE.py"
'
