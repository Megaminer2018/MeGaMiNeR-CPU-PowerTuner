#!/usr/bin/env bash
set -euo pipefail
cd /hive/miners/custom/megaminer-powertuner
release=v6.26.0-C7
asset=xmrig-v6.26.0-C7-linux-Static.tar.gz
base=https://github.com/C3Pool/xmrig-C3/releases/download/$release
api=https://api.github.com/repos/C3Pool/xmrig-C3/releases/tags/$release
if [[ ! -x ./xmrig || ! -s ./xmrig.sha256 ]] || ! sha256sum -c ./xmrig.sha256 >/dev/null 2>&1; then
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  curl -fsSL --retry 2 --connect-timeout 15 --max-time 60 "$api" -o "$tmp/release.json"
  digest=$(jq -er --arg asset "$asset" '.assets[] | select(.name==$asset) | .digest | select(type=="string")' "$tmp/release.json") || { echo 'No GitHub asset digest; refusing unverified install' >&2; exit 1; }
  [[ "$digest" =~ ^sha256:[a-fA-F0-9]{64}$ ]] || { echo 'Invalid upstream asset digest' >&2; exit 1; }
  curl -fsSL --retry 2 --connect-timeout 15 --max-time 180 "$base/$asset" -o "$tmp/release.tar.gz"
  printf '%s  %s\n' "${digest#sha256:}" "$tmp/release.tar.gz" | sha256sum -c -
  # Extract only the regular file named xmrig, never arbitrary archive paths.
  python3 - "$tmp/release.tar.gz" "$tmp/xmrig" <<'PY'
import sys, tarfile, shutil, pathlib
with tarfile.open(sys.argv[1], 'r:gz') as t:
    members=[m for m in t.getmembers() if m.isfile() and pathlib.PurePosixPath(m.name).name=='xmrig']
    if len(members)!=1: raise SystemExit('Expected exactly one regular xmrig file')
    with t.extractfile(members[0]) as src, open(sys.argv[2],'wb') as dst: shutil.copyfileobj(src,dst)
PY
  install -m 0755 "$tmp/xmrig" ./xmrig.new
  mv -f ./xmrig.new ./xmrig
  sha256sum ./xmrig > ./xmrig.sha256.tmp
  mv -f ./xmrig.sha256.tmp ./xmrig.sha256
  rm -rf "$tmp"
  trap - EXIT
fi
