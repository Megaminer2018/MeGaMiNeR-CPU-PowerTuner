# Manual settings — 1.0-rc1

All wrapper keys accepted by `configure.py` are below. For HiveOS use JSON members or a complete JSON object in Extra config arguments; for portable use a JSON object file passed to `--extra`. Unknown top-level keys are rejected. Native options are engine/version-dependent; do not assume a flag from another fork works. See https://xmrig.com/docs/miner/config/cpu and https://xmrig.com/docs/miner/config/randomx, and run the verified executable with `--help` for its exhaustive command-line reference. Raw miner command-line flags are **not** passed through by this wrapper.

| Key | Type/default | Meaning |
|---|---|---|
| `pool-mode` | `direct` / `switch` / `c3`; default `direct` | Explicit mode; generic switch disables wrapper trials |
| `algorithm` | string, required direct; unset otherwise | Exact engine algorithm identifier e.g. `rx/0`, `ghostrider` |
| `tls-fingerprint` | 64 hexadecimal chars, unset | Optional independently verified pool certificate SHA256; TLS only |
| `autotune` | bool, true on eligible Linux mode | Enables automatic wrapper tests, false runs native settings |
| `rebenchmark` | bool, false | One-shot discard cached state; remove after setup; native calibration may rerun |
| `developer-fee` | object `{"accept":false}` | Only `accept` is allowed; true only explicitly selected C3/Linux |
| `algo-min-time` | integer 1–86400 seconds, engine default | Switching fork minimum algorithm time; not direct |
| `bench-algo-time` | integer 1–86400 seconds, engine default | Switching fork native calibration duration; not direct |
| `retries` | integer 1–3600, 5 | Engine retry count |
| `retry-pause` | integer 1–3600, 5 | Engine retry pause seconds |
| `print-time` | integer 1–3600, 30 | Engine report interval seconds |
| `cpu` | nested object | Engine CPU settings; CPU `enabled` must stay true |
| `randomx` | nested object | Engine RandomX settings; explicit prefetch prevents auto testing of prefetch |

Nested CPU examples: `huge-pages` (true default), `huge-pages-jit`, `hw-aes` (null auto), `priority`, `memory-pool`, `yield` (true), `asm` (true), `max-threads-hint`, `argon2-impl`, `rx`, `rx/0`, `rx/wow`, `ghostrider`, `cn`, `cn-heavy`, `cn-pico`, `cn/gpu`, `argon2`, `*`. Exact profile arrays or aliases override auto trials for matching profile families; use valid logical CPU IDs for your machine. Native `max-threads-hint` affects generated profiles, not a hard wrapper thread cap. For hard manual restrictions, disable AutoTune and use explicit engine profile. No guaranteed CPU cap or temperature limit in RC1.

Nested RandomX examples: `1gb-pages` and `numa` default true on Linux, false elsewhere; `rdmsr` and `wrmsr` default false (privileged MSR writes only after deliberate user decision); `mode`, `init`, `init-avx2`, `cache_qos`, `scratchpad_prefetch_mode` (0–3 if supported). Consult exact engine docs; nested objects are passed to the engine, not exhaustively validated by wrapper. Hardware tuning can affect stability. Do not set an unsafe CPU affinity or privileged setting without testing. No frequency, voltage, PPT/TDC/EDC, RAPL or wall-power controls are implemented. API port fixed 18083, localhost, restricted. TLS default true for bare host:port; plaintext only explicit stratum+tcp. One pool per instance. GPU disabled.

## Examples

Direct conservative baseline:
```json
{"pool-mode":"direct","algorithm":"rx/0","autotune":false,"cpu":{"huge-pages":true},"randomx":{"numa":true,"rdmsr":false,"wrmsr":false},"developer-fee":{"accept":false}}
```
Manual affinity (example only; CPU IDs must be allowed):
```json
{"pool-mode":"direct","algorithm":"rx/0","autotune":false,"cpu":{"rx/0":[0,2,4,6]},"randomx":{"scratchpad_prefetch_mode":1}}
```
Generic compatible switching:
```json
{"pool-mode":"switch","bench-algo-time":10,"algo-min-time":300,"autotune":false}
```
Explicit C3 switching with wrapper trials (operator must enter appropriate URL and wallet separately):
```json
{"pool-mode":"c3","autotune":true,"bench-algo-time":10,"algo-min-time":300,"developer-fee":{"accept":false}}
```

## Command reference

`python3 portable.py [--state-dir DIR] setup --engine ABSOLUTE_PATH --sha256 VERIFIED_EXECUTABLE_HASH --pool URL --wallet PUBLIC_ADDRESS_OR_USER [--password PASS] --extra JSON_FILE` ; `python3 portable.py [--state-dir DIR] run` ; `python3 portable.py [--state-dir DIR] paths`. Windows use `py -3` instead of `python3`. `--help` for subcommands. `run.sh` and `run.ps1` pass these arguments through. Re-run setup only after changing options or engine. The Linux diagnostics `python3 diagnostics.py topology` is read-only; `memory` runs an optional bounded C probe and `compare --engine /path --control /path [--node node0] [--numa-compare]` requires a local `config.json` beside the scripts and verified benchmark-compatible engines. Stop CPU mining before running workload diagnostics; these are Linux-only and do not modify mining configuration.

To enable native tuning fork options not exposed here, edit upstream config separately outside the wrapper; do not patch the supervisor runtime files mid-run. Upstream options `--rebench-algo`, `--bench-algo-time`, `--algo-min-time`, `--randomx-no-numa`, `--bench`, `--submit`, `--verify`, `--seed` and `--hash` are engine CLI options (not wrapper flags; support varies by fork). Wrapper equivalent for deliberate recalibration is `rebenchmark:true` at setup. No public benchmark submission from this wrapper.
