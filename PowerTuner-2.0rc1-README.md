# MeGaMiNeR CPU PowerTuner 2.0 RC1 — HiveOS C3 edition

**Private hardware-test candidate. Not production-ready or cleared for public redistribution.** Built from the recovered RC5 source with the supplied C3Pool XMRig 6.27.0-C3 Linux x86-64 static archive. Previous releases are unchanged.

## Disclosed developer fee
The wrapper uses a mandatory 5% CPU mining-time allocation: up to 180 seconds (including connection/reconnect) per 3,420 seconds of observed active owner mining. Actual developer mining time can be lower. This is not a payout percentage. The upstream miner's own donation policy is separate; the upstream example config specifies `donate-level: 1`, but actual donation behavior was not verified. The fixed recipient is in `fee.py`. No GPU rewards are redirected. No catch-up for downtime, calibration or tuning; the fee ledger resets on migration from the older fee policy. Fee sessions are explicitly logged. Failed ledger or GPU checks may suspend fees in favor of owner mining. The code does not conceal the fee.

## Test flight sheet

Use a private test asset and one worker, not a farm-wide rollout. Keep the existing working flight sheet for rollback. Replace the existing CPU miner rather than running two CPU miners together. Leave the separate built-in SRBMiner GPU configuration unchanged.

| Field | Value |
|---|---|
| Coin | XMR |
| Wallet | Your own Monero payout wallet |
| Pool | Configure in miner |
| Miner | Custom |
| Miner name | megaminer-powertuner |
| Installation URL | Private test asset `megaminer-powertuner-2.0rc1.tar.gz` |
| Hash algorithm | Leave blank (native C3 switching) |
| Wallet template | %WAL% |
| Pass | %WORKER_NAME% |
| Pool URL | auto.c3pool.org:19999 (TCP), or stratum+ssl://auto.c3pool.org:33333 (TLS) |

For first startup, use Extra config arguments (object members):

```json
"pool-mode": "c3",
"autotune": false
```

After verifying baseline mining and coexistence, enable adaptive CPU tuning:

```json
"pool-mode": "c3",
"autotune": true
```

No hardcoded pool default. The selected C3 endpoint is validated. User CPU profiles are respected. Autosave is always on. Native algorithm calibration is checkpointed to a hardware/engine-specific persistent profile. Engine upgrade invalidates old incompatible profiles.

## Implemented in this candidate
- Bundled upstream binary archive with SHA-256 verification on extraction; no GitHub download required at startup.
- Native C3 calibration and existing RC5 supervisor, persistent profile validation, bounded recovery, and CPU-only managed child lifecycle.
- 5% disclosed fee scheduler; owner restoration and accounting regression tests.
- TCP/TLS C3 endpoint handling; no GPU mining or GPU setting changes.
- Sparse-NUMA local-memory physical-core candidate for RandomX, alongside native and other physical-core candidates.
- Read-only storage/memory pressure gate (Linux PSI, 5% I/O avg10 and 2% memory avg10), and at least 1 GiB free on miner and log filesystems before/during tuning. Missing telemetry defers tuning. Existing healthy CPU mining is not automatically stopped by this gate.
- Existing GPU recovery/Xid/compute-context guard, with previous profile restoration during a fault. No GPU reset or SRBMiner termination.
- Unchanged JSON writes skipped in shared atomic persistence helper; three prior validated profile snapshots retained.

## Not implemented or validated in RC1
- Automatic CPU package power-cap writes, hybrid net-profit profile selection, GPU algorithm-aware hashrate loss tracking, renewed automatic prefetch sweep, and comprehensive log rotation are not implemented. The prior RC5 hashrate-first selection and read-only package energy telemetry remain. No automatic host-wide power controls are enabled.
- Existing conservative mixed-GPU policy disables native MSR changes and 1 GiB pages and sets CPU priority/yield; this can cost hashrate. No live benchmark proves optimal settings. Existing health trigger is 10% RandomX loss for 30 minutes, with a bounded recovery restart rather than repeated automatic retuning. Manual retune remains available.
- Storage gate is host pressure monitoring, not a Chia lookup latency or plotting throughput test. Does not guarantee absence of storage conflict.
- No physical GPU, pool-credit, 24/72-hour soak, package power-cap, or physical dual-EPYC test has been executed in the build environment.
- Historical documents under `history/` and older RC audit files are not current operating instructions.

## Manual controls
```sh
cd /hive/miners/custom/megaminer-powertuner
./powertuner status
./powertuner retune current
./powertuner cancel
```

## Validation and rollback
Start with B450-01 with tuning disabled, compare CPU/GPU rates, accepted shares, temperatures and measured wall power. Verify one developer session and return to owner wallet. Enable tuning only after establishing baseline. Verify native calibration reuse across restart/reapply/reboot. Then test Ai-10 sparse NUMA, Ai-01/Ai-02, and a storage-intensive worker. Stop testing on GPU faults, sustained GPU regression or storage workload degradation. Roll back by reapplying the original working C3 flight sheet. Do not use global miner restart commands solely to retune CPU.

See TEST-RESULTS.txt for actual local test output and ENGINE-VERIFICATION.txt for digest/version/dry-run evidence. Tests simulate HiveOS and pool APIs; they do not mine or verify payout. GPL corresponding source and notices must be obtained and redistribution obligations satisfied before public release; see UPSTREAM-NOTICE.txt.
