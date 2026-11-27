RC4 status: see RC4-AUDIT.md and TEST-RESULTS.txt for current results. The original release gate list below remains applicable; older references are historical.

# Release gate report — 1.0-rc2

## Actual verification

Recovered v0.5 archive and modified its source. Prior user-side evidence on MeGaMiNeRAi-02 recorded 60 workers, approximately 12,764 H/s, 100% huge pages and return after three developer sessions; these observations apply to v0.5, not this candidate. No live pool, hardware, Windows/macOS, HiveOS, mmpOS or RabidOS worker was available here. No upstream engine binary was executed. Local tests mock pool/engine lifecycle; they are not live shares or payout evidence.

- 13 original offline tests (configuration, topology including 192 logical CPUs, fee clock, thread profile, simulated tuning/recovery/fee return and persistence) pass after explicit mode updates.
- 5 new tests cover empty pool rejection, direct mode config and saved-state restoration, generic switch + fee guard, expected connection guard, wrong engine checksum rejection. Run `python3 -m unittest -v test_offline test_lifecycle test_release` on Linux. See `TEST-RESULTS.txt` for recorded output.
- Compile Python and parse shell scripts; verify archives and SHA256 manifest. No live OS installer test. Native-only Windows/macOS builds require Python and a separately verified engine, not signed executables. Generic mining OS builds are not certified dashboard integrations.

## Required before v1.0 Production

- [ ] Verify XMRig C3 release engine checksum/download and exact algorithm list; test upstream XMRig direct and MoneroOcean/C3 switching protocols separately.
- [ ] Validate on one Ryzen, EPYC (including multi-NUMA/192-thread), Intel Xeon and representative ARM CPU. Verify accepted shares, fresh affinity, huge pages, MSR state, temperature, actual wall watts and rejected share rate. No automatic BIOS changes.
- [ ] Add explicit wall/RAPL telemetry provider with measurement provenance, per-algorithm H/W (or accepted work/W), temperature cutoff, bounded trial power and stable baseline/candidate/baseline comparison. Missing telemetry must not be reported as zero power. Validate hardware controls only on supported models, opt-in, with rollback. RC4 has optional package-energy and temperature readouts plus a non-applied efficiency candidate; actual wall power, calibrated sensors, thermal limits and hardware-specific controls remain unvalidated.
- [ ] Implement native Windows processor groups and macOS topology/affinity where meaningful; test stop/crash/restart and cache, Windows permissions, signed packaging, macOS security/signing. Do not label native-only launchers full AutoTune.
- [ ] Test HiveOS custom package install, h-config/h-run/h-stats, 24h watchdog behavior and log permissions, multi-algorithm switches, reboot/power interruption and upgrade persistence. Confirm fee consent, actual payout and no default redirect; no fee route for other pools.
- [ ] Implement and live-test official mmpOS and RabidOS native adapters, dashboard statistics, supervisor compatibility and state preservation.
- [ ] Develop separate Qubic adapter (accepted it/s or appropriate work metric, not raw RandomX H/s); optional other engine adapters; liquidity and profitability gate with verified real market depth; no automatic trading.
- [ ] Test manual overrides, invalid inputs, malformed cache, concurrent starts, API errors, engine update and crash loops. Run 24–72h one-rig soak tests on representative hardware. Test physical power cut and clean shutdown. Record baseline, wattmeter calibration and measured accepted work. Verify rollback to previous working flight sheet before broad rollout.
- [ ] Confirm wrapper license and publish source, checksums, change notes, supported matrix, reproducible archives and actual installation screenshots after native tests. Do not publish as v1.0 stable until all advertised functionality is validated.
