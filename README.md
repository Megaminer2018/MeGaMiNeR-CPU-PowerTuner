# MeGaMiNeR CPU PowerTuner

**v1.0-rc1 — release candidate, not a production release** | MeGaMiNeR2018 | 2026-11-26

A pool-neutral, CPU-only XMRig supervisor derived from the c3xmrig 0.5 source. It learns stable CPU thread profiles per algorithm, saves native calibration and validated profiles, and restores compatible settings on restart. No pool, payout wallet or developer session is selected automatically. There is no guaranteed performance increase.

**Important:** AutoTune currently optimizes stable hashrate, not measured H/W or net profit; it does not change CPU voltage, frequency, package power limits, BIOS or fans. The final power-optimization release is gated on calibrated watt telemetry, thermal limits, native OS testing and accepted-share checks. Do not run unattended or deploy fleet-wide until those tests pass. All diagrams are schematic instructions, not screenshots of tested OS interfaces.

![Lifecycle from configured pool through calibration, tuning, validation, restart and switching](docs/cycle.svg)

## 1. Choose a build

| Build | Functionality in this candidate | Requirements |
|---|---|---|
| Linux x86-64 | Full Linux supervisor, direct pool trials and explicit C3 protocol trials | Python 3.9+, verified compatible XMRig executable, Linux sysfs |
| Linux ARM64 | Same source launcher; engine and topology compatibility untested | Python 3.9+, matching engine |
| HiveOS x86-64 | Native custom-miner scripts; downloads pinned C3 engine with GitHub asset digest verification | Python 3, jq, curl, sha256sum; persistent /var/lib |
| Windows x64/ARM64 | Native XMRig launch + native autosave only; no wrapper tuning, fee or recovery | Python 3.9+, matching verified engine; ARM64 engine availability unverified |
| macOS Intel/Apple Silicon | Native XMRig launch + native autosave only; no wrapper tuning, fee or recovery | Python 3.9+, matching verified engine |
| mmpOS, RabidOS, other Linux mining OS | Generic CLI package, **not** a certified dashboard integration | SSH/terminal, Linux prerequisites and persistent storage |

Download the appropriate archive from the repository Releases page after the maintainer uploads it. Verify against `SHA256SUMS.txt`. Until the repository exists, use the supplied local archive; no GitHub release link is assumed to exist. A binary engine is not bundled; download from [XMRig](https://github.com/xmrig/xmrig/releases), [C3Pool fork](https://github.com/C3Pool/xmrig-C3/releases) or a compatible [MoneroOcean fork](https://github.com/MoneroOcean/xmrig/releases). Check publisher signatures/checksums for the archive, then extract and compute the executable hash for `--sha256`. The HiveOS package installs C3 v6.26.0-C7 only, from its explicit GitHub release; no arbitrary archive paths are extracted. The archive digest must be present or installation fails. Upstream engine donation behavior remains as published by that engine; check its license and fee before running.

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

## 5. HiveOS flight sheet (candidate)

Use one rig first. Upload `megaminer-powertuner-1.0-rc1-hiveos.tar.gz` to a GitHub prerelease or another trusted HTTPS location, then copy its actual asset URL. Stop only the previous CPU miner; leave GPU mining intact. HiveOS requires the custom miner name to match the archive root.

1. In HiveOS Flight Sheets add the desired coin and its correct wallet. Pool: **Configure in miner**. Miner: **Custom** → Setup Miner Config.
2. Set miner name `megaminer-powertuner`; installation URL = the actual uploaded archive URL. Wallet and worker template `%WAL%`; pool URL your selected `stratum+ssl://HOST:PORT` or explicit plaintext URL. Password `x` or `%WORKER_NAME%` according to pool documentation. Keep GUI algorithm field blank; use the JSON algorithm below. Use Extra config arguments as JSON object members (no outer braces required).
3. Initially use `"pool-mode":"direct", "algorithm":"rx/0", "autotune":false, "developer-fee":{"accept":false}`. Change algorithm to match coin. For explicit C3 use `"pool-mode":"c3", "autotune":true, "developer-fee":{"accept":false}` and the operator-selected compatible endpoint. Do not combine modes.
4. Save, apply on one worker and inspect `miner`, `curl -fsS http://127.0.0.1:18083/2/summary`, logs and the pool dashboard for accepted shares. Verify actual hashrate/algorithm and zero GPU usage. Once verified, enable tuning for compatible direct/C3 modes and reapply. Preserve the old flight sheet for rollback.

![Schematic HiveOS custom miner configuration fields](docs/hive.svg)

## 6. mmpOS / RabidOS / other mining distributions

The distribution-specific ZIP/TAR contains the portable Linux launcher; it is **not a native Magic Sheet or mmpOS custom-miner archive**. A correct native adapter requires the platform's official custom miner contract and live worker stats. Do not enter the HiveOS archive in either OS. In a terminal/SSH session, stop the current CPU miner using the OS controls, confirm Python 3 and persistent storage, extract the archive there, and use the Linux instructions with `--state-dir /your/persistent/mount/megaminer`. Run manually only until the OS supervisor and restart behavior are verified. [RabidOS documentation](https://rabidmining.com/rabidos/). Do not run a second CPU miner beside the wrapper.

![Generic mining OS terminal integration](docs/mining-os.svg)

## 7. Tuning and switching cycle

Linux reads CPU affinity, SMT siblings, NUMA and L3 cache layout; it creates a signature using hardware, binary hash, mode and manual tuning choices. On match, compatible calibration/profile state is reused. On mismatch, native discovery and tuning start over. v0.5 cache is not automatically imported (new engine fingerprint/mode schema). Native profile is learned from XMRig autosave. In direct or explicit C3 mode, after 60 seconds of stable mining, the tuner screens the native profile and distinct 25/50/75/100% physical-core counts, partial/full SMT and up to two nearby counts. It uses the owner wallet for every trial, verifies fresh READY worker counts, warms up for 20 seconds, samples 30 seconds, and then compares baseline/candidate/baseline for 120 seconds each. The final candidate must sustain more than 3% improvement and pass a five-minute validation with accepted shares and at most 5% rejection. Baseline drift above 10% or sample spread above 20% rejects the trial. A tuning attempt is limited to 45 minutes with at least 30 minutes between attempts; startup/reconnect can consume the budget. RandomX prefetch 0–3 is evaluated when time permits; global changes require checks against advertised affected variants. Unsupported/manual profiles are skipped. A failed trial rolls back. Known profiles are reapplied when the compatible switching pool selects an algorithm; actual coin identity may not be reported by the pool. State is checkpointed approximately every 30 seconds while owner hashing is active. Sudden power loss before checkpoint can lose the latest observations. Stop normally before changing settings.

## 8. Saved files and paths

![Persistent file layout and restart restoration](docs/state.svg)

| OS | Default durable state |
|---|---|
| Windows | `%LOCALAPPDATA%\MeGaMiNeR\CPUPowerTuner\` |
| Linux | `$XDG_STATE_HOME/megaminer-powertuner/` or `~/.local/state/megaminer-powertuner/` |
| macOS | `~/Library/Application Support/MeGaMiNeR/CPUPowerTuner/` |
| HiveOS | `/var/lib/megaminer-powertuner/optimization/validated.json` (validated state); `/hive/miners/custom/megaminer-powertuner/` (runtime and configuration); `/var/log/miner/megaminer-powertuner/` (logs) |
| mmpOS / RabidOS / other | Explicit persistent `--state-dir` path; verify it survives a reboot or OS upgrade |

Portable `paths` prints the resolved directory. Linux state contains `optimization/validated.json` (signature, CPU/RX/native calibration and records), `profiles.json` (status), `optimized.json` (settings), `tuning-signature.json`, `baseline.json`, `config.json` (owner settings), `wrapper.json`, `runtime.json`, `phase.json`, `miner.log`, `supervisor.log` and `installation.json` (engine path/hash). `fee-clock.json` exists only with explicit eligible consent. Windows/macOS native-only mode keeps `config.json` with native autosave, plus setup metadata and logs; Linux-only records are not produced. Wallet/pool/password are never copied into validated settings, but the owner/runtime configs contain them: keep those files private, including backups. Linux directories use restricted permissions where supported; Windows ACL inheritance is controlled by the OS. Back up the full state directory securely before OS updates. Keep engine binary in its original location. Do not restore old fee consent or a profile to unrelated hardware.

## 9. Manual settings and scripts

See [MANUAL-SETTINGS.md](MANUAL-SETTINGS.md) for every accepted wrapper key, launcher option and flight sheet examples. See [COINS.md](COINS.md) for market/liquidity research and engine requirements. See [RELEASE-GATES.md](RELEASE-GATES.md) for actual tests and production blockers.

### Developer fee transparency

Default wrapper fee OFF. Prior opt-in fee retained for the explicit C3 mode on Linux only, using the same operator-selected C3 pool. It uses up to 120 seconds of developer time per 5,880 seconds of observed owner mining (approximately 2% time allocation, not a payout fee). No fee on generic or direct pools; requesting it there is an error. No hidden fallback pool. Ledger persists; no catch-up during offline time or tuning. Developer shares are excluded from HiveOS owner stats. Upstream miner donation policy is separate. Developer payout credit has not been independently verified. No automatic privilege escalation, reboot, GPU mining or background persistence installation.

### Source and attribution

Derived from MeGaMiNeR c3xmrig v0.5. XMRig and C3Pool's fork are separate GPL-3.0 projects; the engine source and license are available at [XMRig](https://github.com/xmrig/xmrig) and [C3Pool](https://github.com/C3Pool/xmrig-C3). No engine binaries are redistributed in these archives. The maintainer must select/confirm the wrapper's license and any redistribution obligations before public release. No claim of affiliation with upstream miners or OS vendors.
