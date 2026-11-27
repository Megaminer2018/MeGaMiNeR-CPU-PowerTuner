# MeGaMiNeR CPU PowerTuner™

**v1.0-rc4 — release candidate, not a production release** | MeGaMiNeR2018 | 2026-11-27

A pool-neutral, CPU-only XMRig supervisor derived from the c3xmrig 0.5 source. It learns stable CPU thread profiles per algorithm, saves native calibration and validated profiles, and restores compatible settings on restart. No pool, payout wallet or developer session is selected automatically. There is no guaranteed performance increase.

**Important:** RC4 primarily optimizes stable hashrate. Where CPU package energy counters are available, it can record a separately validated efficiency candidate; it does not automatically apply that alternative or optimize net profit. It does not change CPU voltage, frequency, package power limits, BIOS or fans. The final power-optimization release is gated on calibrated watt telemetry, thermal limits, native OS testing and accepted-share checks. Do not run unattended or deploy fleet-wide until those tests pass. All diagrams are schematic instructions, not screenshots of tested OS interfaces.

![Lifecycle from configured pool through calibration, tuning, validation, restart and switching](docs/cycle.svg)

## What's new in RC4

- Automatic eligible retuning after 24 hours and RandomX sustained-loss recovery: at least 5% loss for 15 minutes triggers a CPU-only restart; recurrence can trigger retuning subject to the two-hour retry gate.
- Manual status, retune and cancel commands; bounded pool reconnect and baseline-drift retries; preserve previously validated profiles when trials are inconclusive.
- NUMA-aware candidate search and memory-placement diagnostics, adaptive new 2 MiB huge-page reservations, detailed trial and prefetch progress.
- Optional CPU package watts, temperature and hash-per-watt measurements; alternate efficiency candidate requires at least 95% of selected hashrate and more than 3% measured package efficiency improvement. The alternative is recorded, not automatically applied.
- GhostRider continues mining with its native profile; forced tuning is deferred until rotation-aware validation is proven.
- 61/61 local regression tests passed (40 inherited, 21 new). The suite uses simulations and historical rig data; actual engine benchmarks were blocked by DNS. Live RC4 acceptance is still pending.

**Quick start:** [HiveOS flight sheet](#5-hiveos-flight-sheet-rc4) · [Manual settings](#9-manual-settings-and-scripts) · [Local commands and diagnostics](#10-rc4-local-control-and-diagnostics) · [Release limitations](#11-release-validation-and-upgrade-notes)

## 1. Choose a build

| Build | Functionality in this candidate | Requirements |
|---|---|---|
| Linux x86-64 | Full Linux supervisor, direct pool trials and explicit C3 protocol trials | Python 3.9+, verified compatible XMRig executable, Linux sysfs |
| Linux ARM64 | Same source launcher; engine and topology compatibility untested | Python 3.9+, matching engine |
| HiveOS x86-64 | Native custom-miner scripts; downloads pinned C3 engine with GitHub asset digest verification | Python 3, jq, curl, sha256sum; persistent /var/lib |
| Windows x64/ARM64 | Native XMRig launch + native autosave only; no wrapper tuning, fee or recovery | Python 3.9+, matching verified engine; ARM64 engine availability unverified |
| macOS Intel/Apple Silicon | Native XMRig launch + native autosave only; no wrapper tuning, fee or recovery | Python 3.9+, matching verified engine |
| mmpOS, RabidOS, other Linux mining OS | Generic CLI package, **not** a certified dashboard integration | SSH/terminal, Linux prerequisites and persistent storage |

Download the appropriate archive from the repository Releases page after the maintainer uploads it. RC4 is a HiveOS-only test archive; verify its SHA256 against the separately communicated checksum. Other platform notes are historical design documentation, not RC4 builds. The [GitHub repository](https://github.com/Megaminer2018/MeGaMiNeR-CPU-PowerTuner) hosts the project. The example asset URL in section 5 assumes the archive is uploaded to the existing `v1.0-rc1` release tag; availability has not been verified in this documentation update. A binary engine is not bundled; download from [XMRig](https://github.com/xmrig/xmrig/releases), [C3Pool fork](https://github.com/C3Pool/xmrig-C3/releases) or a compatible [MoneroOcean fork](https://github.com/MoneroOcean/xmrig/releases). Check publisher signatures/checksums for the archive, then extract and compute the executable hash for `--sha256`. The HiveOS package installs C3 v6.26.0-C7 only, from its explicit GitHub release; no arbitrary archive paths are extracted. The archive digest must be present or installation fails. Upstream engine donation behavior remains as published by that engine; check its license and fee before running.

## 2. Set your own pool

Choose a pool supporting the coin, wallet format, port and algorithm. Only public payout addresses or pool usernames, never private keys or wallet seeds. Bare `host:port` means TLS; use `stratum+tcp://` only when the operator knowingly selects plaintext. TLS alone does not guarantee server authentication; use independently confirmed `tls-fingerprint` when supported. Do not put secrets in screenshots, GitHub or shell history.

| Mode | Behavior |
|---|---|
| `direct` | One explicitly chosen algorithm and one pool. Linux wrapper may tune that algorithm. No automatic coin switching. |
| `switch` | Compatible engine/pool negotiates algorithm and native calibration. Wrapper AutoTune is disabled because pinning is not yet verified for generic pools. |
| `c3` | Explicitly selected `auto.c3pool.org:33333` TLS plus documented C3 `worker~algorithm` pinning. Linux wrapper learns profiles as the pool changes work. |

`direct.example.json`, `switching.example.json` and `c3.example.json` are editable examples, not live pool configurations. Direct example starts with AutoTune OFF for one-worker verification. Change `algorithm` to the exact engine algorithm for the selected coin. C3 mode requires the C3 engine and endpoint; generic switching requires a fork that supports the pool's protocol. No direct-pool profitability ranking or alternate-engine switching is implemented.

![Choose direct, generic switching or explicit C3 mode](docs/pool.svg)

## 3. Windows

1. Download/extract Windows ZIP. Install Python 3 from https://www.python.org/downloads/windows/ if `py -3 --version` fails. Keep extracted engine DLLs beside the executable.
2. Open PowerShell in the extracted project directory. Run `Get-FileHash C:\Mining\xmrig\xmrig.exe -Algorithm SHA256` after independently verifying the engine archive. Replace placeholders below with your actual pool and public wallet. Edit `direct.example.json` first if using a different algorithm.
3. Configure once, then run (no administrator privileges required by the wrapper):

```powershell
py -3 portable.py setup --engine 'C:\Mining\xmrig\xmrig.exe' --sha256 'VERIFIED_EXE_SHA256' --pool 'stratum+ssl://YOUR_POOL:PORT' --wallet 'YOUR_PUBLIC_WALLET' --password 'x' --extra direct.example.json
py -3 portable.py run
py -3 portable.py paths
```

Stop with Ctrl+C. On restart run only `py -3 portable.py run`. Windows is native-only in this candidate. Do not create a persistent Windows service or scheduled task until live verification. No signing or SmartScreen bypass is provided.

![Windows PowerShell walkthrough](docs/windows.svg)

## 4. Linux, Ubuntu, Debian and macOS

1. Extract Linux or macOS archive; install Python 3 from your OS provider if needed. Select and verify the correct engine for your architecture (`uname -m`). On macOS verify publisher security requirements; do not bypass Gatekeeper. The macOS build runs the native engine only.
2. Open Terminal in the extracted directory. Verify the engine archive independently, then compute executable digest using `sha256sum /path/to/xmrig` (Linux) or `shasum -a 256 /path/to/xmrig` (macOS). Replace placeholders and edit the example file before setup.

```bash
python3 portable.py setup --engine /absolute/path/to/xmrig --sha256 VERIFIED_EXE_SHA256 --pool stratum+ssl://YOUR_POOL:PORT --wallet YOUR_PUBLIC_WALLET --password x --extra direct.example.json
python3 portable.py run
python3 portable.py paths
```

Stop with Ctrl+C. On Linux, once baseline mining and accepted shares are confirmed, stop the process, set `"autotune":true`, repeat setup with the same engine/pool, then run. On subsequent boots run only `python3 portable.py run`. To use a different persistent mount, insert `--state-dir /persistent/path` **before** `setup`, `run` or `paths` each time. Do not run two instances on one worker; Linux checks lock and local port 18083. Do not start beside another CPU miner. GPU miners are not managed.

![Linux and macOS terminal walkthrough](docs/unix.svg)

## 5. HiveOS flight sheet (RC4)

### 5.1 Install or upgrade on one test rig

Keep a copy of the previous working flight sheet and securely back up `/var/lib/megaminer-powertuner/optimization/` before upgrading. In HiveOS, open **Flight Sheets → Custom → Setup Miner Config**. Edit or duplicate the existing CPU flight sheet entry; retain your GPU miner configuration unchanged. HiveOS may restart flight-sheet miners when applying a change, so verify that GPU mining resumes. The RC4 supervisor itself only manages its CPU engine.

### 5.2 Sample flight sheet — C3Pool automatic algorithm switching

This example uses the same C3 protocol settings as the project test rigs, with the developer fee **off by default**. Select your own public XMR payout wallet in HiveOS. C3Pool is an example explicitly selected by the operator, not a built-in operator pool.

| HiveOS field | Enter this value |
|---|---|
| Flight sheet name | `MeGaMiNeR CPU PowerTuner RC4` |
| Coin | `XMR` |
| Wallet | Select your own Monero payout wallet |
| Pool | `Configure in miner` |
| Miner | `Custom` |
| Miner name | `megaminer-powertuner` |
| Installation URL | Copy the exact RC4 URL below |
| Hash algorithm | Leave blank |
| Wallet and worker template | `%WAL%` |
| Pool URL | `stratum+ssl://auto.c3pool.org:33333` |
| Pass | `%WORKER_NAME%` |
| Extra config arguments | Copy one of the JSON examples below |

**Installation URL** (existing `v1.0-rc1` tag, RC4 asset):

```text
https://github.com/Megaminer2018/MeGaMiNeR-CPU-PowerTuner/releases/download/v1.0-rc1/megaminer-powertuner-1.0rc4.tar.gz
```

Use this URL only if the maintainer uploaded the RC4 asset to that release. Confirm it downloads before applying the flight sheet. Do not rename the archive: the internal miner name is `megaminer-powertuner` and manifest version is `1.0rc4`.

**RC4 archive SHA-256:** `4541f2f894356f4c53efd73a6360ae71a56a8200b7b4cfcf3464537417dd58f1`.

**Extra config arguments — automatic tuning, no developer fee (recommended for acceptance):**

```json
{"pool-mode":"c3","autotune":true,"developer-fee":{"accept":false}}
```

**Extra config arguments — automatic tuning, explicit opt-in to 2% developer mining time:**

```json
{"pool-mode":"c3","autotune":true,"developer-fee":{"accept":true}}
```

The second example matches the existing project test flight sheet. Use it only if you accept the disclosed time fee. Paste **one** example, not both. Complete JSON objects or comma-separated object members without outer braces are accepted. Leave the HiveOS algorithm field blank in either case. Do not add an `algorithm` key in C3 mode.

![Schematic HiveOS custom miner configuration fields](docs/hive.svg)

### 5.3 Other supported flight sheet examples

For direct RandomX mining, change Pool URL to your chosen compatible TLS pool and Pass to the pool-required value (`x` if applicable). Keep the GUI algorithm field blank and set the exact algorithm in JSON. The following example disables tuning for baseline verification; change `autotune` to `true` only after accepted shares are confirmed.

```json
{"pool-mode":"direct","algorithm":"rx/0","autotune":false,"developer-fee":{"accept":false}}
```

For generic compatible switching pools, use the actual pool URL and required worker password. Native engine switching may work with compatible protocols, but wrapper tuning is disabled in this mode.

```json
{"pool-mode":"switch","autotune":false,"developer-fee":{"accept":false}}
```

Optional C3 native calibration timing overrides (not required for ordinary RC4 operation):

```json
{"pool-mode":"c3","autotune":true,"bench-algo-time":10,"algo-min-time":300,"developer-fee":{"accept":false}}
```

### 5.4 Verify the first rig

Save and apply the flight sheet on one worker. Watch native calibration, the 60-second stable mining qualification, AutoTune trials, final selection and production verification. During initial native calibration, HiveOS can display `n/a`; do not restart solely for this reason.

```bash
cd /hive/miners/custom/megaminer-powertuner
cat h-manifest.conf
./powertuner status
curl -fsS http://127.0.0.1:18083/2/summary | jq '{uptime, algo, hashrate: .hashrate.total, shares_good: .results.shares_good, shares_total: .results.shares_total}'
tail -f /var/log/miner/megaminer-powertuner/supervisor.log
```

Press Ctrl+C to exit `tail -f` (this does not stop mining). Verify `CUSTOM_VERSION=1.0rc4`, accepted owner shares in the pool dashboard, appropriate algorithm/profile, huge-page allocation, MSR status, CPU temperature and uninterrupted or resumed GPU production. Compare sustained hashrate and actual measured watts against the previous version. Do not deploy farm-wide on the strength of simulated tests alone.

## 6. mmpOS / RabidOS / other mining distributions

The distribution-specific ZIP/TAR contains the portable Linux launcher; it is **not a native Magic Sheet or mmpOS custom-miner archive**. A correct native adapter requires the platform's official custom miner contract and live worker stats. Do not enter the HiveOS archive in either OS. In a terminal/SSH session, stop the current CPU miner using the OS controls, confirm Python 3 and persistent storage, extract the archive there, and use the Linux instructions with `--state-dir /your/persistent/mount/megaminer`. Run manually only until the OS supervisor and restart behavior are verified. [RabidOS documentation](https://rabidmining.com/rabidos/). Do not run a second CPU miner beside the wrapper.

![Generic mining OS terminal integration](docs/mining-os.svg)

## 7. Tuning and switching cycle

Linux reads CPU affinity, SMT siblings, NUMA and L3 cache layout; it creates a signature using hardware, binary hash, mode and manual tuning choices. On match, compatible calibration/profile state is reused. On mismatch, native discovery and tuning start over. v0.5 cache is not automatically imported (new engine fingerprint/mode schema). Native profile is learned from XMRig autosave. In direct or explicit C3 mode, after 60 seconds of stable mining, the tuner screens the native profile and distinct 25/50/75/100% physical-core counts, partial/full SMT and up to two nearby counts. It uses the owner wallet for every trial, verifies fresh READY worker counts, warms up for 20 seconds, samples 30 seconds, and then normally compares baseline/candidate/baseline for 120 seconds each. If screening shows no meaningful gain, RC4 can skip the redundant candidate comparison while retaining baseline checks and final validation. A changed worker profile must meet the 3% gain criterion; the selected profile must pass a five-minute validation with accepted shares and at most 5% rejection. Baseline drift above 10% or sample spread above 20% rejects the trial. A tuning attempt has a 45-minute budget with 30-minute first-time and two-hour retune cooldowns (manual eligible retune may bypass the latter); startup/reconnect can consume the budget. RandomX prefetch 0–3 is evaluated when time permits; global changes require checks against advertised affected variants. Unsupported/manual profiles are skipped. An inconclusive trial restores the last known configuration, records the reason and becomes eligible for retry after two hours. Known profiles are reapplied when the compatible switching pool selects an algorithm; actual coin identity may not be reported by the pool. State is checkpointed approximately every 30 seconds while owner hashing is active. Sudden power loss before checkpoint can lose the latest observations. Stop normally before changing settings.

## 8. Saved files and paths

![Persistent file layout and restart restoration](docs/state.svg)

| OS | Default durable state |
|---|---|
| Windows | `%LOCALAPPDATA%\MeGaMiNeR\CPUPowerTuner\` |
| Linux | `$XDG_STATE_HOME/megaminer-powertuner/` or `~/.local/state/megaminer-powertuner/` |
| macOS | `~/Library/Application Support/MeGaMiNeR/CPUPowerTuner/` |
| HiveOS | `/var/lib/megaminer-powertuner/optimization/validated.json` (validated state); `/hive/miners/custom/megaminer-powertuner/` (runtime and configuration); `/var/log/miner/megaminer-powertuner/` (logs) |
| mmpOS / RabidOS / other | Explicit persistent `--state-dir` path; verify it survives a reboot or OS upgrade |

Portable `paths` prints the resolved directory. Linux state contains `optimization/validated.json` (signature, CPU/RX/native calibration and records), `profiles.json` (status), `optimized.json` (settings), `tuning-signature.json`, `baseline.json`, `config.json` (owner settings), `wrapper.json`, `runtime.json`, `phase.json`, `miner.log`, `supervisor.log` and `installation.json` (engine path/hash). RC4 additionally uses `trial-progress.json` and `memory-status.json` in the miner directory, and `optimization/history/` and the local control request file under durable state. `fee-clock.json` exists only with explicit eligible consent. Windows/macOS native-only mode keeps `config.json` with native autosave, plus setup metadata and logs; Linux-only records are not produced. Wallet/pool/password are never copied into validated settings, but the owner/runtime configs contain them: keep those files private, including backups. Linux directories use restricted permissions where supported; Windows ACL inheritance is controlled by the OS. Back up the full state directory securely before OS updates. Keep engine binary in its original location. Do not restore old fee consent or a profile to unrelated hardware.

## 9. Manual settings and scripts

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

Nested CPU examples: `huge-pages` (true default), `huge-pages-jit`, `hw-aes` (null auto), `priority`, `memory-pool`, `yield` (true), `asm` (true), `max-threads-hint`, `argon2-impl`, `rx`, `rx/0`, `rx/wow`, `ghostrider`, `cn`, `cn-heavy`, `cn-pico`, `cn/gpu`, `argon2`, `*`. Exact profile arrays or aliases override auto trials for matching profile families; use valid logical CPU IDs for your machine. Native `max-threads-hint` affects generated profiles, not a hard wrapper thread cap. For hard manual restrictions, disable AutoTune and use explicit engine profile. No guaranteed CPU cap or temperature limit in RC4.

Nested RandomX examples: `1gb-pages` and `numa` default true on Linux, false elsewhere; `rdmsr` and `wrmsr` default true on detected AMD families 23 and 25 on Linux, false otherwise; use explicit false for both to opt out. MSR writes require rdmsr=true for graceful restoration; forced termination cannot guarantee restoration; `mode`, `init`, `init-avx2`, `cache_qos`, `scratchpad_prefetch_mode` (0–3 if supported). Consult exact engine docs; nested objects are passed to the engine, not exhaustively validated by wrapper. Hardware tuning can affect stability. Do not set an unsafe CPU affinity or privileged setting without testing. No frequency, voltage, PPT/TDC/EDC, RAPL or wall-power controls are implemented. API port fixed 18083, localhost, restricted. TLS default true for bare host:port; plaintext only explicit stratum+tcp. One pool per instance. GPU disabled.


**Important:** The new daily retune, 5%/15-minute recovery, two-hour retry and efficiency thresholds are built-in RC4 policy, not new flight-sheet keys. Unsupported keys are rejected. Use local commands for on-demand retuning. `rebenchmark:true` clears saved state at setup; prefer `retune` when preserving the previous validated profile. Remove `rebenchmark` after deliberate recalibration.

See [MANUAL-SETTINGS.md](MANUAL-SETTINGS.md) for every accepted wrapper key, launcher option and flight sheet examples. See [COINS.md](COINS.md) for market/liquidity research and engine requirements. See [RELEASE-GATES.md](RELEASE-GATES.md) for actual tests and production blockers.

### Developer fee transparency

Default wrapper fee OFF. Prior opt-in fee retained for the explicit C3 mode on Linux only, using the same operator-selected C3 pool. It uses up to 120 seconds of developer time per 5,880 seconds of observed owner mining (approximately 2% time allocation, not a payout fee). No fee on generic or direct pools; requesting it there is an error. No hidden fallback pool. Ledger persists; no catch-up during offline time or tuning. Developer shares are excluded from HiveOS owner stats. Upstream miner donation policy is separate. Developer payout credit has not been independently verified. No automatic privilege escalation, reboot, GPU mining or background persistence installation.

### Source and attribution

Derived from MeGaMiNeR c3xmrig v0.5. XMRig and C3Pool's fork are separate GPL-3.0 projects; the engine source and license are available at [XMRig](https://github.com/xmrig/xmrig) and [C3Pool](https://github.com/C3Pool/xmrig-C3). No engine binaries are redistributed in these archives. The maintainer must select/confirm the wrapper's license and any redistribution obligations before public release. No claim of affiliation with upstream miners or OS vendors.

## 10. RC4 local control and diagnostics

On HiveOS, enter the miner directory once:

```bash
cd /hive/miners/custom/megaminer-powertuner
```

Run **one command at a time** as needed:

| Command | Purpose |
|---|---|
| `./powertuner status` | Read phase, current tuning state, trial progress, profiles and memory status |
| `./powertuner retune` | Request a new tuning cycle for the current eligible algorithm |
| `./powertuner retune current` | Explicit equivalent of the preceding command |
| `./powertuner retune rx/0` | Request RandomX optimization when eligible and naturally selected |
| `./powertuner retune all` | Queue current and recorded eligible algorithms for retuning as naturally selected |
| `./powertuner cancel` | Request cancellation of active optimization and restoration of owner mining, or clear pending requests |

Retune requests are processed by the running CPU supervisor; they are not direct kill commands. Manual retune bypasses the time cooldown but not eligibility or stable-mining requirements. AutoTune must be enabled; manual profiles remain respected. `all` does not force algorithm switches. A request sent during a trial other than cancel must be resubmitted; the latest unconsumed request wins, and the consumed queue is in memory. No GPU restart is initiated by these commands.

### Automatic behavior and telemetry

| Built-in policy | RC4 behavior |
|---|---|
| Scheduled retune | Eligible validated algorithm becomes due again after 24 hours |
| RandomX health | At least 5% sustained loss for 15 minutes against validated same-algorithm reference |
| Recovery | Restart CPU child with validated configuration first; retune on recurrence subject to retry gate |
| Failed trial | Bounded retries; retain prior profile and defer an inconclusive trial, normally for two hours |
| GhostRider | Native profile only; no forced rotation benchmark or raw-hash health trigger |
| Efficiency | Optional measured CPU package H/W candidate; not automatically applied |
| Huge pages | Bounded new 2 MiB reservations; reduced new headroom where three free 1 GiB pages already exist; never shrink existing reservations or reserve 1 GiB pages |

```bash
# Read-only monitoring on the selected rig
./powertuner status
cat trial-progress.json
cat profiles.json
cat memory-status.json
tail -60 /var/log/miner/megaminer-powertuner/supervisor.log
```

Some files are created only after the corresponding stage has run. Trial progress includes stage, worker count, prefetch and timing; package watts and temperature are included where exposed by hardware. CPU package watts are not whole-rig or wall power. Missing sensor readings are not estimated. The supervisor does not provide voltage/frequency control or an automatic temperature cutoff.

## 11. Release validation and upgrade notes

See [RC4-AUDIT.md](RC4-AUDIT.md), [HISTORY-CROSSCHECK.md](HISTORY-CROSSCHECK.md) and [TEST-RESULTS.txt](TEST-RESULTS.txt) for exact scope and actual test outcomes. RC4 deliberately starts fresh calibration because the signature and tuning policy changed. Earlier incompatible saved state is archived at the first new checkpoint; older c3xmrig state is not modified. Compatible replaced profiles are also archived under `optimization/history/`. Native XMRig MSR restoration is requested when automatic MSR is enabled; forced kill or a crash may require a reboot for restoration.

Local results: 61/61 tests passed, including isolated HiveOS installer/API simulation. The actual engine download was blocked by DNS; no physical RC4 hardware results, live pool payout, wall power, production soak or remote asset verification are claimed. This is a HiveOS test candidate, not a new Windows, macOS or other mining OS release. Keep prior versions for rollback. If RC4 fails on a test rig, restore the prior flight sheet and archive rather than editing runtime files while mining.
