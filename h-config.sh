#!/usr/bin/env bash
meg_config() {
  local dir=/hive/miners/custom/megaminer-powertuner
  [[ -n "${CUSTOM_URL:-}" && -n "${CUSTOM_TEMPLATE:-}" ]] || { echo 'Explicit pool and wallet required' >&2; return 1; }
  bash "$dir/ensure-engine.sh" || return 1
  python3 "$dir/configure.py" "$dir/config.json" "$CUSTOM_TEMPLATE" "${CUSTOM_PASS:-x}" "$CUSTOM_URL" "${CUSTOM_USER_CONFIG:-}"
}
meg_config
