#!/usr/bin/env bash
set -euo pipefail
cd /hive/miners/custom/megaminer-powertuner
[[ -x ./xmrig && -s ./xmrig.sha256 ]] && sha256sum -c ./xmrig.sha256 || { echo 'Engine missing or changed; reapply flight sheet' >&2; exit 1; }
[[ -s config.json && -s wrapper.json && -s baseline.json ]] || { echo 'Missing configuration; reapply flight sheet' >&2; exit 1; }
mkdir -p /var/log/miner/megaminer-powertuner
export MEGAMINER_LOG=/var/log/miner/megaminer-powertuner/megaminer-powertuner.log
exec python3 -u ./supervise.py
