# CPU mining coin coverage and liquidity — 2026-11-26

Research snapshot, not a live price feed or automatic switching signal. Reported 24-hour volume from CoinGecko (aggregate; may include non-spot venues). A proposed screen is ≥ US$100,000 daily reported volume plus verified accessible spot order-book depth, deposits/withdrawals and sustained volume over seven days. The screen is a suggested threshold, not user-specified. No seven-day depth audit or exchange API execution has been completed. Market volume alone does not imply profitable mining. CPU-mining tracker totals differ substantially from CoinGecko and should not be mixed as though they were identical.

| Coin | Algorithm | Reported 24h volume | Candidate status |
|---|---|---:|---|
| [Monero XMR](https://www.coingecko.com/en/coins/monero) | RandomX `rx/0` (verify current fork) | ~ $143.2M | Primary XMRig target; single-coin or compatible switching pool |
| [Qubic QUBIC](https://www.coingecko.com/en/coins/qubic) | Useful PoW / Aigarth | ~$787.6K | Priority separate-engine adapter; NOT XMRig; see [official mining](https://qubic.org/mining) and [Ant Colony update](https://qubic.org/blog-detail/qubic-ant-colony-mining-live-epoch-228) |
| [Zephyr ZEPH](https://www.coingecko.com/en/coins/zephyr-protocol) | RandomX | ~$121.6K | Direct pool candidate; confirm variant and accepted shares |
| [Salvium SAL](https://www.coingecko.com/en/coins/salvium) | RandomX family | ~$39.7K | Watchlist; confirm variant/pool |
| [QRL](https://www.coingecko.com/en/coins/quantum-resistant-ledger) | RandomX `rx/0` | ~$20.9K | [Official XMRig pool instructions](https://docs.theqrl.org/use/mining/pool-mining/); watchlist |
| [MinoTari XTM](https://www.coingecko.com/en/coins/minotari-tari) | RandomX merge mining | ~$6.1K | Requires appropriate merge-mining infrastructure, not a separate arbitrary XMRig pool switch |
| [Verus VRSC](https://www.coingecko.com/en/coins/verus-coin) | VerusHash | ~$1.8K | Separate engine; watchlist |
| [Raptoreum RTM](https://www.coingecko.com/en/coins/raptoreum) | GhostRider `ghostrider` | ~$84 | Engine capability retained; thin liquidity |

Newly listed CPU algorithm watchlist: RandomX2b (ConnectCoin), yespower variants (Veco/Korsh), Towerwalk (Jetsam), RandomGNR (Genoryn). Recent announcements are not sufficient proof of liquid exchange listings, supported engine, verified payouts or production readiness. Do not automatically enable. Sources: https://www.minerlist.com/coins/new and https://www.youtube.com/watch?v=C2_bhWs1PgE (community leads only), https://cpu-mining.info/ (independent tracker), https://xmrig.com/docs/algorithms (native algorithm IDs). XMRig/C3 engine support for RandomX variants, CryptoNight, GhostRider, Argon2, Panthera and Flex depends on exact binary. `yespower`, `yescrypt`, VerusHash, Qubic, newer variants and alternative engines require their own verified adapter; naming an algorithm in the README does not implement it. Do not force unsupported IDs.

Future admission: confirm official project consensus/miner, active pool and deposit-enabled exchanges; calculate conservative realizable daily revenue per coin using accepted-work measurements, payout fees, exchange depth/slippage, conversion fees, electricity and switching overhead. Compare net $/day and energy per unit of accepted work, not raw H/s across different algorithms. Never switch solely on reported volume. No automatic independent coin selector in RC3. This is the retained RC1 research snapshot, not refreshed or independently revalidated for RC3.
